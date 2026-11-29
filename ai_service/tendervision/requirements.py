"""Fase 2 - Extraccion y estructuracion de requisitos atomicos.

Ri = (Caracteristica, Operador, Valor, Unidad) + Tipo in {Numeric, Categorical, Functional, Documentary}

1. Se seleccionan filas de tabla / parrafos de los documentos de requisitos (PLIEGO, ET) con
   densidad tecnica (>= 2 caracteristicas de la ontologia).
2. Se identifica el item (producto) de cada fila; la columna de "apoyo tecnologico" / equipo
   minimo se asigna al item de bombas.
3. Cada texto se divide en clausulas (; . , y saltos) y en cada clausula se detectan las
   caracteristicas con los patrones de la ontologia.
4. Para requisitos numericos se infiere operador y valores: rangos, "al menos/minimo" (>=),
   "maximo/hasta/menos de" (<=), tolerancias "+/-" (<=) y conjuntos de valores (contains_all).
"""
import re

from . import units
from .ontology import F
from .textnorm import norm

REQ_ROLES = {"PLIEGO", "ESPECIFICACION_TECNICA"}
PUMP_CUES = r"(equipo minimo|bombas? de infusion|apoyo tecnologico|bateria|alarma|flujo de infusion|flujos de infusion|standby|purgado|oclusion|mantenimiento|parada total|perfusores|torres de monitoreo|peristaltic|soporte tecnico|back ?up)"
RANGE_DIMS_INCLUDE = {"frecuencia", "frecuencia_resp", "porcentaje", "temperatura", "caudal"}


def _clauses(text):
    t = norm(text)
    parts = re.split(r"(?<!\d)[.;](?!\d)|\s-(?=[a-z])|\n|\|", t)
    out = []
    for p in parts:
        p = p.strip(" ,:-")
        if len(p) < 3:
            continue
        # dividir por comas solo si cada fragmento contiene su propia caracteristica
        sub = [s.strip() for s in re.split(r",\s*(?![\d])", p) if s.strip()]
        out.extend(sub if len(sub) > 1 else [p])
    return out


def _numeric_spec(clause, m, dim):
    after = clause[m.start():]
    rngs = [r for r in units.find_ranges(after) if r["dim"] == dim]
    qts = [q for q in units.find_quantities(after) if q["dim"] == dim]
    if dim == "ganancia":
        vals = re.findall(r"x\s*(\d+(?:\.\d+)?)", after)
        if vals:
            return "contains_all", ";".join(units.fmt(float(v)) for v in vals), "x"
    if len(qts) >= 3 and not rngs:  # conjunto de valores (p.ej. velocidades)
        return "contains_all", ";".join(units.fmt(q["canon_value"]) for q in qts), units.CANONICAL[dim]
    if re.search(r"\+/-", after) and qts and not rngs:
        return "le", units.fmt(qts[0]["canon_value"]), units.CANONICAL[dim]
    if rngs:
        r = rngs[0]
        op = "range_includes" if dim in RANGE_DIMS_INCLUDE or "rango" in clause else "range_within"
        return op, f"{units.fmt(r['lo'])};{units.fmt(r['hi'])}", r["canon_unit"]
    if qts:
        q = qts[0]
        before = clause[max(0, q["start"] + m.start() - 40):q["start"] + m.start()]
        if re.search(r"(maximo|max\.|hasta|menos de|menor a|no mayor|<=)", before + clause[:m.start()]):
            op = "le"
        else:
            op = "ge"
        return op, units.fmt(q["canon_value"]), q["canon_unit"]
    return None


def extract_from_text(text):
    reqs = []
    for cl in _clauses(text):
        for name, f in F.items():
            m = None
            for p in f["patterns"]:
                m = re.search(p, cl)
                if m:
                    break
            if not m:
                continue
            if any(re.search(e, cl) for e in f["excl"]):
                continue
            r = dict(feature=name, type=f["type"], clause=cl, operator="required", value="", unit="")
            if f["type"] == "Numeric" and f["dim"]:
                spec = _numeric_spec(cl, m, f["dim"])
                if spec is None:
                    continue  # mencion sin valor -> no es requisito numerico
                r["operator"], r["value"], r["unit"] = spec
            elif re.search(r"\bsin\s+(?:\w+\s+){0,2}$", cl[:m.start()]):
                r["operator"] = "absent"
            reqs.append(r)
    return reqs


def _technical(text):
    t = norm(text)
    n = sum(1 for f in F.values() if any(re.search(p, t) for p in f["patterns"]))
    return n >= 2


def extract_requirements(chunks):
    """chunks: chunks estructurados de un expediente. Devuelve requisitos con item provisional."""
    out = []
    for c in chunks:
        if c["role"] not in REQ_ROLES or not _technical(c["text"]):
            continue
        if c["kind"] == "table_row" and c.get("cells"):
            cells = [x for x in c["cells"] if x]
            name = next((x for x in cells if re.search(r"^(equipo|bolsa|monitor|bomba|desfibrilador)", norm(x)) and len(x) < 120), "")
            for cell in cells:
                if len(cell) < 25:
                    continue
                is_pump = bool(re.search(PUMP_CUES, norm(cell))) and cell != name and len(cell) > 300
                item = "B" if is_pump else name
                for r in extract_from_text(cell):
                    r.update(item_text=item, chunk_id=c["chunk_id"], doc_id=c["doc_id"], page=c["page"])
                    out.append(r)
        else:
            item = "B" if re.search(PUMP_CUES, norm(c["text"])) else ""
            for r in extract_from_text(c["text"]):
                r.update(item_text=item, chunk_id=c["chunk_id"], doc_id=c["doc_id"], page=c["page"])
                out.append(r)
    return out


def align_items(extracted, gold_items):
    """Alinea el item textual extraido con los items gold del expediente (para evaluacion)."""
    from .textnorm import tokens
    out = []
    for r in extracted:
        if len(gold_items) == 1:
            r["item"] = gold_items[0]
        elif r["item_text"] == "B":
            r["item"] = next((g for g in gold_items if g.startswith("B-")), None)
        else:
            tt = set(tokens(r["item_text"]))
            best, bs = None, 0
            for g in gold_items:
                if g.startswith("B-"):
                    continue
                gt = set(tokens(g.split("-", 1)[-1]))
                s = len(tt & gt) / max(len(gt), 1)
                if s > bs:
                    best, bs = g, s
            r["item"] = best if bs > 0 else None
        out.append(r)
    return out


# --------------------------------------------------------------------------------------------
# Requisitos de fichas tecnicas oficiales (formato DNES/MSP: ITEM | ATRIBUTO | SOLICITADO)
# --------------------------------------------------------------------------------------------
DOC_CUES = r"(garantia|certificad|registro sanitario|manual|capacitaci|mantenimiento|repuesto|carta|declaraci|norma|iso|iec|catalogo|protocolo|software|licencia)"
FUNC_CUES = r"(alarma|modo|funci|control|activaci|movimiento|posici|ajuste|regulaci|bloqueo|memoria|bateria|motorizad|electric|mando|panel|pantalla|indicador|sistema)"
COUNT_WORDS = r"(uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|doce|quince|veinte)\s*\((\d+)\)"


def parse_ficha_requirement(atributo, solicitado, seccion=""):
    """Devuelve (type, operator, value, unit) a partir de una fila de ficha tecnica."""
    a, s = norm(atributo), norm(solicitado)
    unit_hint = None
    m = re.search(r"[\[(]\s*(?:deg\s*)?([a-z%/]+)\s*[\])]", a)
    if m:
        u = m.group(1).strip()
        if units.unit_info(u):
            unit_hint = u
    txt = units.replace_number_words(s)
    if unit_hint:  # numeros sin unidad en el texto: se usa la unidad del atributo ("Corte [W]")
        txt = re.sub(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\w.]|\s*(?:" + units._UNIT_RE + r")(?![a-z]))", r"\1 " + unit_hint, txt)
        if re.search(COUNT_WORDS, s):
            txt = units.replace_number_words(s)
    rngs = units.find_ranges(txt)
    qts = units.find_quantities(txt)
    # v1.1: los comparadores explicitos ("mayor (o) igual") prevalecen sobre adjetivos del atributo ("alto maximo")
    exp_ge = re.search(r"(mayor (?:o )?igual|igual o mayor|al menos|no menor|>=|superior o igual)", s)
    exp_le = re.search(r"(menor (?:o )?igual|igual o menor|no mayor|<=|inferior o igual)", s)
    strict_gt = re.search(r"\bmayor (?:a|que)\b", s) and not exp_ge
    strict_lt = re.search(r"\bmenor (?:a|que)\b", s) and not exp_le
    ge = exp_ge or strict_gt or (re.search(r"(minimo|desde)", s) if not (exp_le or strict_lt) else None)
    le = exp_le or strict_lt or (re.search(r"(maximo|hasta)", s) if not (exp_ge or strict_gt) else None)
    if rngs and not (ge and not le):
        r = rngs[0]
        # v1.1: en alimentacion electrica un rango ofertado mas amplio cubre el solicitado
        op = "range_includes" if re.search(r"rango|ajuste|regulable|ajustable|desde|voltaje|alimentacion|frecuencia", a + " " + s) else "range_within"
        return "Numeric", op, f"{units.fmt(r['lo'])};{units.fmt(r['hi'])}", r["canon_unit"]
    if qts:
        q = qts[0]
        op = "le" if (le and not ge) else "ge"
        op = {"ge": "gt", "le": "lt"}[op] if (strict_gt and op == "ge") or (strict_lt and op == "le") else op
        return "Numeric", op, units.fmt(q["canon_value"]), q["canon_unit"]
    nums = re.findall(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\w.])", txt)
    cw = re.search(COUNT_WORDS, s)
    if (ge or le) and nums:
        v = units.to_float(cw.group(2)) if cw else units.to_float(nums[0])
        u = "unidades" if cw else (unit_hint or "unidades")
        c = units.to_canonical(v, u)
        op = "le" if (le and not ge) else "ge"
        op = {"ge": "gt", "le": "lt"}[op] if (strict_gt and op == "ge") or (strict_lt and op == "le") else op
        return "Numeric", op, units.fmt(c[0] if c else v), (c[1] if c else u)
    if cw:  # cantidades de accesorios: "Dos (2) (Verificacion al momento de la entrega)"
        return "Numeric", "ge", cw.group(2), "unidades"
    if re.search(DOC_CUES, a + " " + s):
        return "Documentary", "required", "", ""
    if re.search(FUNC_CUES, a + " " + norm(seccion)):
        return "Functional", "required", "", ""
    return "Categorical", "required", "", ""
