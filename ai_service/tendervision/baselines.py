"""Baselines del diseno experimental.

B1 Lexical and Rule-Based : keyword matching + expresiones regulares + reglas numericas ingenuas
                            (compara numeros crudos, sin conversion de unidades ni negacion).
B2 Traditional IR         : BM25 top-1 + similitud coseno TF-IDF + reglas numericas con unidades.
B3 Semantic Retrieval     : recuperacion densa top-1 + clasificador (regresion logistica) entrenado
                            con particion a nivel de expediente (leave-one-expediente-out).
B4 Generic RAG            : retriever + LLM. Requiere API (ANTHROPIC_API_KEY); si no esta disponible
                            se registra como NO EJECUTADO.
Todos usan los mismos documentos (texto plano por ventanas) y los mismos requisitos gold.
"""
import json
import os
import re

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

from . import units
from .ontology import F, NEGATION
from .textnorm import norm, tokens

NUM_RE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)")


def _req_nums(req):
    return [float(v) for v in str(req.get("value", "")).split(";") if re.fullmatch(r"-?\d+(?:\.\d+)?", v.strip())]


def _raw_rule(req, nums):
    """Regla numerica ingenua sobre numeros crudos."""
    rv = _req_nums(req)
    if not rv or not nums:
        return None
    x = nums[0]; op = req["operator"]
    if op == "ge":
        return x >= rv[0]
    if op == "le":
        return x <= rv[0]
    if op == "range_within":
        return rv[0] <= x <= rv[-1]
    if op == "range_includes":
        return len(nums) > 1 and min(nums[:2]) <= rv[0] and max(nums[:2]) >= rv[-1]
    return None


def b1_lexical(req, offer_chunks):
    kw = [t for t in tokens(req["texto"]) if not t[0].isdigit()]
    best, bov = None, 0.0
    for c in offer_chunks:
        tt = set(tokens(c["text"]))
        ov = sum(1 for k in kw if k in tt) / max(len(kw), 1)
        if ov > bov:
            best, bov = c, ov
    if best is None or bov < 0.6:
        return dict(pred="NOT_FOUND", confidence=0.6, evidence_chunk=best["chunk_id"] if best else "")
    if req["type"] == "Numeric":
        t = norm(best["text"])
        pos = min([t.find(k) for k in kw if t.find(k) >= 0] or [0])
        nums = [units.to_float(n) for n in NUM_RE.findall(t[pos:pos + 120])]
        ok = _raw_rule(req, nums)
        if ok is not None:
            return dict(pred="COMPLIANT" if ok else "NON_COMPLIANT", confidence=0.7, evidence_chunk=best["chunk_id"])
    return dict(pred="COMPLIANT", confidence=0.7, evidence_chunk=best["chunk_id"])


def b2_ir(req, retr, offer_id):
    hits = retr.search(req, offer_id, method="bm25", structured=False, k=1, rerank=False, expand=False)
    if not hits:
        return dict(pred="NOT_FOUND", confidence=0.6, evidence_chunk="")
    i, s = hits[0]
    c = retr.chunks[i]
    sim = float(cosine_similarity(retr.tfidf.transform([req["texto"]]), retr.T[i]).ravel()[0])
    if sim < 0.15:
        return dict(pred="NOT_FOUND", confidence=0.6, evidence_chunk=c["chunk_id"])
    if req["type"] == "Numeric" and req["operator"] in ("ge", "le", "range_within", "range_includes"):
        cv = [units.to_canonical(float(v), req["unit"]) for v in _req_nums(req)]
        if cv and all(cv):
            dim = cv[0][2]; rv = [x[0] for x in cv]
            q = [x for x in units.find_quantities(norm(c["text"])) if x["dim"] == dim]
            if q:
                x = q[0]["canon_value"]; op = req["operator"]
                ok = (x >= rv[0]) if op == "ge" else (x <= rv[0]) if op == "le" else (rv[0] <= x <= rv[-1]) if op == "range_within" else None
                if ok is not None:
                    return dict(pred="COMPLIANT" if ok else "NON_COMPLIANT", confidence=0.7, evidence_chunk=c["chunk_id"])
    return dict(pred="COMPLIANT", confidence=0.7, evidence_chunk=c["chunk_id"])


TYPES = ["Numeric", "Categorical", "Functional", "Documentary"]
LBL = ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"]


def b3_features(req, retr, offer_id):
    hits = retr.search(req, offer_id, method="dense", structured=False, k=2, rerank=False, expand=False)
    s1 = hits[0][1] if hits else 0.0
    s2 = hits[1][1] if len(hits) > 1 else 0.0
    t = norm(retr.chunks[hits[0][0]]["text"]) if hits else ""
    feats = [s1, s2, s1 - s2,
             float(bool(re.search(NEGATION, t))), float("no cumple" in t), float(bool(re.search(r"\bsi cumple", t))),
             len(set(tokens(req["texto"])) & set(tokens(t))) / max(len(set(tokens(req["texto"]))), 1)]
    feats += [float(req["type"] == x) for x in TYPES]
    return feats, (retr.chunks[hits[0][0]]["chunk_id"] if hits else "")


def b3_semantic(pairs, rmap, retr, train_mask_fn):
    """Entrena/predice con particion leave-one-expediente-out."""
    X, ch = [], []
    for p in pairs:
        f, c = b3_features(rmap[p["req_id"]], retr, p["offer_id"]); X.append(f); ch.append(c)
    X = np.array(X); y = np.array([p["label"] for p in pairs]); g = np.array([p["expediente"] for p in pairs])
    preds = np.array(["NOT_FOUND"] * len(pairs), dtype=object)
    for grp in sorted(set(g)):
        tr, te = train_mask_fn(g, grp)
        if not te.any():
            continue
        if len(set(y[tr])) < 2:
            preds[te] = pd.Series(y[tr]).mode()[0] if tr.any() else "COMPLIANT"
            continue
        clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X[tr], y[tr])
        preds[te] = clf.predict(X[te])
    return [dict(pred=str(pr), confidence=0.7, evidence_chunk=c) for pr, c in zip(preds, ch)]


RAG_PROMPT = """Eres un ingeniero clinico que verifica cumplimiento tecnico.
Requisito: {req}
Evidencia recuperada del oferente:
{ev}
Responde SOLO un JSON: {{"label": "COMPLIANT|NON_COMPLIANT|NOT_FOUND|AMBIGUOUS", "justificacion": "..."}}"""


def b4_rag(req, retr, offer_id, model="claude-sonnet-5-5"):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    import anthropic  # pip install anthropic
    hits = retr.search(req, offer_id, method="dense", structured=False, k=3, rerank=False, expand=False)
    ev = "\n---\n".join(retr.chunks[i]["text"] for i, _ in hits)
    msg = anthropic.Anthropic(api_key=key).messages.create(
        model=model, max_tokens=300, messages=[{"role": "user", "content": RAG_PROMPT.format(req=req["texto"], ev=ev)}])
    try:
        lab = json.loads(re.search(r"\{.*\}", msg.content[0].text, re.S).group(0))["label"]
    except Exception:
        lab = "AMBIGUOUS"
    return dict(pred=lab, confidence=0.7, evidence_chunk=retr.chunks[hits[0][0]]["chunk_id"] if hits else "")
