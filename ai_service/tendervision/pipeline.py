"""Orquestacion del framework TenderVision AI y de sus variantes (ablaciones)."""
from pathlib import Path

import pandas as pd

from .ingest import ingest_all, ingest_expediente, load_manifest
from .reasoning import verify
from .retrieval import Retriever, assign_items
from .textnorm import snippet_in

ROOT = Path(__file__).resolve().parents[1]

# Configuraciones evaluadas. method = metodo de recuperacion
SYSTEMS = {
    "TenderVision (Full)": dict(method="hybrid", structured=True, numeric=True, type_reasoning=True, abstention=True),
    "Full - Deterministic Numeric Reasoning": dict(method="hybrid", structured=True, numeric=False, type_reasoning=True, abstention=True),
    "Full - Dense Retrieval": dict(method="hybrid_nodense", structured=True, numeric=True, type_reasoning=True, abstention=True),
    "Full - Document/Layout Information": dict(method="hybrid", structured=False, numeric=True, type_reasoning=True, abstention=True),
    "Full - Requirement-Type Reasoning": dict(method="hybrid", structured=True, numeric=True, type_reasoning=False, abstention=True),
    "Full - Abstention Mechanism": dict(method="hybrid", structured=True, numeric=True, type_reasoning=True, abstention=False),
}

_CACHE = {}
# expedientes que se indexan (None = solo los del piloto original, para mantener resultados reproducibles)
PILOT = {"SIE-MIMG-057-2022", "SIE-HGSF-2025-058", "SIE-HGNGC-2023-144"}
ONLY = PILOT


def load_gold(root=ROOT):
    req = pd.read_csv(root / "data/annotations/requirements_gold.csv", dtype=str, keep_default_na=False)
    pairs = pd.read_csv(root / "data/annotations/pairs_gold.csv", dtype=str, keep_default_na=False)
    return req, pairs


def get_index(structured, requirements, root=ROOT, extra_chunks=None):
    key = (structured, id(extra_chunks), tuple(sorted(ONLY)) if ONLY else None)
    if key in _CACHE:
        return _CACHE[key]
    man = load_manifest(root / "data/manifest.json")
    chunks = []
    for e in man["expedientes"]:
        if ONLY is None or e["expediente"] in ONLY:
            chunks.extend(ingest_expediente(e, root / "data/raw", root / "data/cache", structured))
    ev = [c for c in chunks if c.get("offer_id")]
    if extra_chunks:
        ev = ev + extra_chunks
    if structured:
        assign_items(ev, requirements)
    r = Retriever(ev)
    _CACHE[key] = (man, chunks, ev, r)
    return _CACHE[key]


def run_system(cfg, req_df, pairs_df, k=5, root=ROOT, extra_chunks=None):
    reqs = req_df.to_dict("records")
    rmap = {r["req_id"]: r for r in reqs}
    man, chunks, ev, retr = get_index(cfg["structured"], reqs, root, extra_chunks)
    by_offer = {}
    for c in ev:
        by_offer.setdefault(c["offer_id"], []).append(c)
    rows = []
    for p in pairs_df.to_dict("records"):
        req = rmap[p["req_id"]]
        hits = retr.search(req, p["offer_id"], method=cfg["method"], structured=cfg["structured"], k=k)
        ranked = [(retr.chunks[i], s) for i, s in hits]
        d = verify(req, ranked, by_offer.get(p["offer_id"], []), cfg)
        rank = None
        if p.get("evidence_snippet") and p.get("evidence_doc"):
            for j, (c, s) in enumerate(ranked, 1):
                if c["doc_id"] == p["evidence_doc"] and snippet_in(p["evidence_snippet"], c["text"]):
                    rank = j; break
        rows.append(dict(pair_id=p["pair_id"], expediente=p["expediente"], req_id=p["req_id"], offer_id=p["offer_id"],
                         familia=req["familia"], type=req["type"], feature=req["feature"], gold=p["label"],
                         evidence_type=p["evidence_type"], gold_rank=rank, **d))
    return pd.DataFrame(rows)


def retrieval_ranks(method, structured, req_df, pairs_df, k=10, root=ROOT):
    """Rango del primer fragmento correcto (solo pares con evidencia gold)."""
    reqs = req_df.to_dict("records"); rmap = {r["req_id"]: r for r in reqs}
    man, chunks, ev, retr = get_index(structured, reqs, root)
    out = []
    for p in pairs_df.to_dict("records"):
        if not (p.get("evidence_snippet") and p.get("evidence_doc")):
            continue
        req = rmap[p["req_id"]]
        hits = retr.search(req, p["offer_id"], method=method, structured=structured, k=k,
                           rerank=method in ("hybrid", "hybrid_nodense"))
        rank = None
        for j, (i, s) in enumerate(hits, 1):
            c = retr.chunks[i]
            if c["doc_id"] == p["evidence_doc"] and snippet_in(p["evidence_snippet"], c["text"]):
                rank = j; break
        out.append(dict(pair_id=p["pair_id"], expediente=p["expediente"], offer_id=p["offer_id"], type=req["type"],
                        evidence_type=p["evidence_type"], rank=rank))
    return pd.DataFrame(out)
