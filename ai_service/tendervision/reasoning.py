"""Fases 4 y 5 - Normalizacion, razonamiento de restricciones e inferencia de cumplimiento.

Estrategia dependiente del tipo de requisito:
  Numeric     -> extraccion de cantidades -> normalizacion de unidades -> regla deterministica
  Categorical -> mencion de la caracteristica + negacion + alternativas en conflicto
  Functional  -> mencion de la capacidad + negacion
  Documentary -> mencion del documento/compromiso + dictamenes de comision
Dictamenes de comision (informes/actas): veredicto explicito por fila, veredicto global de
especificaciones y lista de excepciones (un requisito no listado se considera aceptado).

Salida estructurada: Requirement -> Evidence -> Normalization -> Decision (+ confianza).
"""
import re

from .ontology import F, NEGATION, UNCERTAIN
from .textnorm import norm
from . import units

LABELS = ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"]
VERDICT_ROLES = {"INFORME_EVALUACION", "ACTA_EVALUACION"}

DEFAULT_CFG = dict(numeric=True, type_reasoning=True, abstention=True, tau=0.6)


def _find(patterns, text, excl=()):
    for p in patterns:
        for m in re.finditer(p, text):
            if any(re.search(e, text[max(0, m.start() - 10):m.end() + 30]) for e in excl):
                continue
            return m
    return None


def _negated(text, m):
    before = text[max(0, m.start() - 45):m.start()]
    if re.search(UNCERTAIN + r"[^.;]{0,25}$", before):
        return "UNCERTAIN"
    if re.search(NEGATION + r"\s+(?:\w+\s+){0,3}$", before):
        return "NEG"
    return None


def _decision(label, conf, evidence="", norm_txt="", chunk=None, rule=""):
    return dict(pred=label, confidence=round(conf, 3), evidence_text=evidence, normalization=norm_txt,
                evidence_chunk=chunk["chunk_id"] if chunk else "", evidence_doc=chunk["doc_id"] if chunk else "",
                evidence_page=chunk["page"] if chunk else "", rule=rule)


def _req_values(req):
    vals = [float(v) for v in str(req.get("value", "")).split(";") if v.strip()]
    unit = req.get("unit", "")
    canon = [units.to_canonical(v, unit) for v in vals]
    if canon and all(c is not None for c in canon):
        return [c[0] for c in canon], canon[0][1], canon[0][2]
    return vals, unit, None


def check_numeric(req, text, m):
    """Busca cantidades de la dimension requerida alrededor de la mencion y aplica la regla."""
    rv, runit, rdim = _req_values(req)
    op = req["operator"]
    # 1) valores DESPUES de la mencion ("segmento de silicona de 8 a 10 cm")
    # 2) si no hay, valores ANTES dentro de la misma clausula ("285cm longitud")
    after = text[m.start():min(len(text), m.end() + 90)]
    before_full = text[max(0, m.start() - 45):m.start()]
    before = before_full.split(",")[-1]

    def cands(win):
        rngs = [r for r in units.find_ranges(win) if r["dim"] == rdim]
        qts = [q for q in units.find_quantities(win) if q["dim"] == rdim]
        # descartar valores que el propio documento marca como solicitados
        qts = [q for q in qts if not re.match(r"[^.;,]{0,12}solicitad", win[q["end"]:q["end"] + 20])]
        return rngs, qts

    sel = None
    for win, nearest in ((after, min), (before, max)):
        rngs, qts = cands(win)
        qts = [q for q in qts if not any(r["start"] <= q["start"] < r["end"] for r in rngs)]
        allc = [(r["start"], (r["lo"], r["hi"], r["raw"])) for r in rngs] + \
               [(q["start"], (q["canon_value"], q["canon_value"], q["raw"])) for q in qts]
        if allc:
            sel = nearest(allc, key=lambda x: x[0])[1]; break
    if sel is None:
        return None
    off_lo, off_hi, raw = sel
    cu = units.CANONICAL.get(rdim, runit)
    shown = f"{raw} = {units.fmt(off_lo)}" + (f"-{units.fmt(off_hi)}" if off_hi != off_lo else "") + f" {cu}"
    eps = 1e-6
    if op == "ge":
        ok = off_lo >= rv[0] - eps; cond = f">= {units.fmt(rv[0])} {cu}"
    elif op == "le":
        ok = off_hi <= rv[0] + eps; cond = f"<= {units.fmt(rv[0])} {cu}"
    elif op == "gt":
        ok = off_lo > rv[0] + eps; cond = f"> {units.fmt(rv[0])} {cu}"
    elif op == "lt":
        ok = off_hi < rv[0] - eps; cond = f"< {units.fmt(rv[0])} {cu}"
    elif op == "range_within":
        ok = off_lo >= rv[0] - eps and off_hi <= rv[-1] + eps; cond = f"en [{units.fmt(rv[0])}, {units.fmt(rv[-1])}] {cu}"
    elif op == "range_includes":
        ok = off_lo <= rv[0] + eps and off_hi >= rv[-1] - eps; cond = f"cubre [{units.fmt(rv[0])}, {units.fmt(rv[-1])}] {cu}"
    else:
        return None
    return ok, f"{shown} ; requerido {cond} ; {'cumple' if ok else 'NO cumple'}"


def _verdict_rows(offer_chunks):
    rows = []
    for c in offer_chunks:
        t = norm(c["text"])
        if c["role"] in VERDICT_ROLES and re.search(r"\b(si |no )?cumple\b", t):
            rows.append(c)
    return rows


def attestation_decision(req, offer_chunks, cfg):
    """Razonamiento sobre dictamenes de comision presentes en la evidencia del oferente."""
    f = F.get(req["feature"], {})
    pats, excl = f.get("patterns", []), f.get("excl", [])
    verdicts = _verdict_rows(offer_chunks)
    if not verdicts and not any(c["role"] in VERDICT_ROLES for c in offer_chunks):
        return None
    # 1) fila de dictamen especifica del requisito (documentales: garantia, permiso, ...)
    if req["type"] == "Documentary" or req["feature"] in ("garantia_tecnica", "repuestos_disponibilidad"):
        for c in offer_chunks:
            if c["role"] not in VERDICT_ROLES:
                continue
            t = norm(c["text"])
            head = t[:260]
            m = _find(pats, head, excl)
            if m and not re.search(r"especificaciones tecnicas", head[:40]):
                v = re.search(r"\b(si|no) cumple\b", t)
                if v:
                    lab = "COMPLIANT" if v.group(1) == "si" else "NON_COMPLIANT"
                    return _decision(lab, 0.9, c["text"][:300], f"dictamen explicito: {v.group(0).upper()}", c, "dictamen_explicito")
                return _decision("AMBIGUOUS", 0.5, c["text"][:300], "fila del requisito sin veredicto explicito", c, "dictamen_sin_veredicto")
    # 2) dictamen global de especificaciones tecnicas con lista de excepciones
    for c in offer_chunks:
        t = norm(c["text"])
        g = re.search(r"especificaciones tecnicas", t)
        v = re.search(r"\b(si|no) cumple\b", t)
        if not (g and v and c["role"] in VERDICT_ROLES):
            continue
        if v.group(1) == "si":
            return _decision("COMPLIANT", 0.8, c["text"][:300], "dictamen global de especificaciones: SI CUMPLE", c, "dictamen_global")
        exc_text = t[v.end():]
        segs = [s.strip() for s in re.split(r"(?=\b(?:no cuenta con|no cumple|no presenta|no incluye|bateria)\b)", exc_text) if s.strip()]
        for s in segs:
            mm = _find(pats, s, excl)
            if not mm:
                continue
            if req["type"] == "Numeric" and req["operator"] in ("ge", "le", "range_within", "range_includes") and cfg["numeric"]:
                r = check_numeric(req, s, mm)
                if r is not None:
                    ok, nt = r
                    return _decision("COMPLIANT" if ok else "NON_COMPLIANT", 0.9, s, "excepcion de la comision; " + nt, c, "dictamen_excepcion_numerica")
            return _decision("NON_COMPLIANT", 0.9, s, "excepcion listada por la comision", c, "dictamen_excepcion")
        return _decision("COMPLIANT", 0.7, c["text"][:300], "dictamen NO CUMPLE pero el requisito no figura entre las excepciones", c, "dictamen_implicito")
    return None


def direct_decision(req, ranked, cfg):
    """Evidencia directa (fichas, proformas, catalogos)."""
    f = F.get(req["feature"])
    if f is None:
        return _decision("NOT_FOUND", 0.6, "", "caracteristica fuera de la ontologia", None, "sin_ontologia")
    pats, excl = f["patterns"], f["excl"]
    numeric = req["type"] == "Numeric" and cfg["numeric"] and req["operator"] in ("ge", "le", "gt", "lt", "range_within", "range_includes")
    for c, score in ranked:
        t = norm(c["text"])
        m = _find(pats, t, excl)
        if not m:
            continue
        neg = _negated(t, m)
        clause = t[max(0, m.start() - 40):m.end() + 90]
        if req["operator"] == "absent":
            if neg == "NEG" or re.search(r"\bsin\b", t[max(0, m.start() - 5):m.end()]):
                return _decision("COMPLIANT", 0.85, clause, "ausencia declarada explicitamente", c, "absent_ok")
            return _decision("NON_COMPLIANT", 0.7, clause, "se declara presente un elemento que debe estar ausente", c, "absent_violated")
        if neg == "UNCERTAIN":
            return _decision("AMBIGUOUS", 0.5, clause, "mencion con incertidumbre", c, "incierto")
        if neg == "NEG":
            return _decision("NON_COMPLIANT", 0.9, clause, "mencion negada", c, "negacion")
        if numeric:
            r = check_numeric(req, t, m)
            if r is None:
                # mencion sin valor: buscar el valor en el resto del bloque antes de abstenerse
                continue
            ok, nt = r
            return _decision("COMPLIANT" if ok else "NON_COMPLIANT", 0.95, clause, nt, c, "regla_numerica")
        if req["operator"] in ("contains_all", "contains_any") and req.get("value"):
            vals = [norm(v) for v in req["value"].split(";")]
            def _has(v):
                if re.fullmatch(r"\d+(?:\.\d+)?", v):
                    return re.search(r"(?<![\d.])" + re.escape(v) + r"(?![\d]|\.\d)", t)
                return re.search(r"\b" + re.escape(v) + r"\b", t)
            hits = [v for v in vals if _has(v)]
            ok = len(hits) == len(vals) if req["operator"] == "contains_all" else len(hits) > 0
            if not ok and req["operator"] == "contains_all":
                if hits:  # la evidencia enumera valores de la caracteristica pero faltan algunos
                    return _decision("NON_COMPLIANT", 0.65, clause, f"faltan {[v for v in vals if v not in hits]} (declara {hits})", c, "conjunto_incompleto")
                return _decision("AMBIGUOUS", 0.55, clause, f"no se verifican los valores {vals}", c, "conjunto_no_verificado")
        return _decision("COMPLIANT", 0.9, clause, "caracteristica declarada", c, "mencion")
    # sin mencion directa: alternativas o coberturas parciales
    for c, score in ranked:
        t = norm(c["text"])
        for kind, plist, msg in (("conflict", f["conflict"], "se declara una alternativa distinta"),
                                 ("partial", f["partial"], "cobertura parcial de la caracteristica")):
            mm = _find(plist, t)
            if mm:
                return _decision("AMBIGUOUS", 0.5, t[max(0, mm.start() - 40):mm.end() + 60], msg, c, kind)
    if numeric:
        for c, score in ranked:
            t = norm(c["text"])
            if _find(pats, t, excl):
                return _decision("AMBIGUOUS", 0.5, t[:200], "mencion sin valor numerico verificable", c, "sin_valor")
    top = ranked[0][0] if ranked else None
    return _decision("NOT_FOUND", 0.8, "", "no se localizo evidencia de la caracteristica", top, "no_encontrado")


def generic_decision(req, ranked, cfg):
    """Ablacion -Requirement-Type Reasoning: misma estrategia lexica para todo tipo de requisito."""
    from .textnorm import tokens
    if not ranked:
        return _decision("NOT_FOUND", 0.8, "", "sin candidatos", None, "generic")
    c, s = ranked[0]
    t = norm(c["text"])
    q = set(tokens(req["texto"]))
    ov = len(q & set(tokens(t))) / max(len(q), 1)
    if ov < 0.5:
        return _decision("NOT_FOUND", 0.7, t[:200], f"solapamiento {ov:.2f}", c, "generic")
    if re.search(NEGATION + r"|no cumple", t):
        return _decision("NON_COMPLIANT", 0.7, t[:200], f"solapamiento {ov:.2f} con negacion", c, "generic")
    return _decision("COMPLIANT", 0.8, t[:200], f"solapamiento {ov:.2f}", c, "generic")


def verify(req, ranked, offer_chunks, cfg=None):
    cfg = dict(DEFAULT_CFG, **(cfg or {}))
    if not cfg["type_reasoning"]:
        d = generic_decision(req, ranked, cfg)
    else:
        d = attestation_decision(req, offer_chunks, cfg)
        if d is None:
            d = direct_decision(req, ranked, cfg)
    d["final"] = d["pred"]
    if cfg["abstention"] and d["confidence"] < cfg["tau"]:
        d["final"] = "HUMAN_REVIEW"
    return d


# --------------------------------------------------------------------------------------------
# Caracteristicas dinamicas y verificacion de filas alineadas (fichas comparativas DNES/MSP)
# --------------------------------------------------------------------------------------------
from .textnorm import tokens as _tokens  # noqa: E402

AFFIRM = r"\b(incluye|incluido|si|cumple|requerido|disponible|cuenta con|posee|adjunto|ok|x)\b"
NEGATE = r"\b(no incluye|no cumple|no aplica|no disponible|no cuenta|no posee|ninguno|n/a)\b|^\s*no\s*$"
OPTIONAL = r"\b(opcional|bajo pedido|a solicitud)\b"


def _jac(a, b):
    a, b = set(_tokens(a)), set(_tokens(b))
    return len(a & b) / max(len(a | b), 1)


def dynamic_feature(req):
    """Caracteristica no presente en la ontologia: patrones a partir de las palabras del atributo."""
    toks = [t for t in _tokens(req.get("atributo") or req["texto"]) if len(t) >= 4 and not t.isdigit()][:4]
    pats = []
    for a, b in zip(toks, toks[1:]):
        pats.append(re.escape(a[:6]) + r"\w*\W+(?:\w+\W+){0,3}" + re.escape(b[:6]))
    if len(toks) == 1:
        pats.append(r"\b" + re.escape(toks[0][:6]) + r"\w*")
    return dict(type=req["type"], dim=None, patterns=pats or [r"$^"], expand="", conflict=[], partial=[], excl=[])


def _count_items(text):
    parts = [p for p in re.split(r",|/|;|\by\b|\|", text) if len(p.strip()) > 2]
    return len(parts)


def aligned_decision(req, c, cfg):
    """La fila de la ficha del oferente esta alineada con el requisito (eco del SOLICITADO)."""
    off = norm(c.get("offered", ""))
    off_main = off.split("|")[0].strip() if off else ""
    ev = f"[fila {c.get('rowno')}] ofertado: {c.get('offered', '')}"[:300]
    if not off_main:
        return _decision("NOT_FOUND", 0.7, ev, "fila alineada sin valor ofertado", c, "fila_vacia")
    if re.search(NEGATE, off_main):
        return _decision("NON_COMPLIANT", 0.9, ev, "el oferente declara que no incluye / no cumple", c, "fila_negada")
    if re.search(OPTIONAL, off_main):
        return _decision("AMBIGUOUS", 0.5, ev, "se oferta como opcional", c, "fila_opcional")
    if req["type"] == "Numeric" and cfg["numeric"] and req["operator"] in ("ge", "le", "gt", "lt", "range_within", "range_includes"):
        rv, cu, rdim = _req_values(req)
        txt = units.replace_number_words(off_main)
        if cu == "unidades":
            m = re.search(r"(?<![\w.])(\d+)(?![\w.])", txt)
            n = float(m.group(1)) if m else (_count_items(off_main) if _count_items(off_main) >= 2 else None)
            if n is None and (re.search(AFFIRM, off) or _jac(off_main, req.get("atributo", "")) >= 0.5) and rv[0] <= 1:
                return _decision("COMPLIANT", 0.75, ev, "declara/nombra el accesorio (al menos una unidad)", c, "fila_incluye")
            if n is None:
                return _decision("AMBIGUOUS", 0.5, ev, "cantidad no verificable", c, "fila_sin_cantidad")
            ok = {"ge": n >= rv[0], "gt": n > rv[0], "le": n <= rv[0], "lt": n < rv[0]}.get(req["operator"], n >= rv[0])
            return _decision("COMPLIANT" if ok else "NON_COMPLIANT", 0.9, ev,
                             f"cantidad ofertada {units.fmt(n)} ; requerido {req['operator']} {units.fmt(rv[0])}", c, "fila_cantidad")
        # numeros sin unidad -> unidad del requisito
        if rdim and not units.find_quantities(txt):
            txt = re.sub(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\w.]|\s*(?:" + units._UNIT_RE + r")(?![a-z]))", r"\1 " + cu, txt)
        fake = re.match(r".?", txt)
        r = check_numeric(req, txt, fake)
        if r is not None:
            ok, nt = r
            return _decision("COMPLIANT" if ok else "NON_COMPLIANT", 0.9, ev, nt, c, "fila_numerica")
        if re.search(AFFIRM, off_main) or _jac(off_main, c.get("echo", "")) >= 0.5:
            return _decision("COMPLIANT", 0.7, ev, "declara cumplimiento sin valor numerico", c, "fila_declarativa")
        return _decision("AMBIGUOUS", 0.5, ev, "valor ofertado no verificable", c, "fila_sin_valor")
    if re.search(AFFIRM, off_main) or _jac(off_main, c.get("echo", "")) >= 0.3 or len(off_main) > 3:
        return _decision("COMPLIANT", 0.85, ev, "caracteristica declarada en la fila de la ficha", c, "fila_declarada")
    return _decision("AMBIGUOUS", 0.5, ev, "declaracion no interpretable", c, "fila_ambigua")


_verify_base = verify


def verify(req, ranked, offer_chunks, cfg=None):  # noqa: F811
    cfg2 = dict(DEFAULT_CFG, **(cfg or {}))
    if cfg2["type_reasoning"] and ranked:
        for c, s in ranked[:3]:
            if c.get("echo") is not None and max(_jac(c["echo"], req.get("solicitado") or req["texto"]),
                                                 _jac(c.get("atributo", "") + " " + c["echo"], req.get("atributo", "") + " " + (req.get("solicitado") or ""))) >= 0.5 \
                    and (not req.get("ref_no") or not c.get("rowno") or abs(int(c["rowno"]) - int(req["ref_no"])) <= 3):
                d = aligned_decision(req, c, cfg2)
                d["final"] = d["pred"]
                if cfg2["abstention"] and d["confidence"] < cfg2["tau"]:
                    d["final"] = "HUMAN_REVIEW"
                return d
    if req.get("feature", "").startswith("dyn:") and req["feature"] not in F:
        F[req["feature"]] = dynamic_feature(req)
    return _verify_base(req, ranked, offer_chunks, cfg)
