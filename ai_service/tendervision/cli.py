"""Prototipo de linea de comandos.

Ejemplos:
  # Piloto con requisitos gold (reproduce el informe)
  python -m tendervision.cli --requisitos gold --out outputs/prototipo

  # Expediente NUEVO: agregarlo a data/manifest.json y a data/raw/<expediente>/,
  # los requisitos se extraen automaticamente de PLIEGO / ESPECIFICACION_TECNICA
  python -m tendervision.cli --expediente SIE-XXXX-2024 --requisitos auto --out outputs/SIE-XXXX-2024
"""
import argparse
from pathlib import Path

import pandas as pd

from . import pipeline
from .ingest import ingest_all
from .report import build_matrix, write_outputs
from .requirements import extract_requirements

ROOT = pipeline.ROOT


def auto_requirements(expediente):
    from .ingest import ingest_expediente, load_manifest
    man = load_manifest(ROOT / "data/manifest.json")
    exp = next(e for e in man["expedientes"] if e["expediente"] == expediente)
    ch = ingest_expediente(exp, ROOT / "data/raw", ROOT / "data/cache", True)
    ext = extract_requirements([c for c in ch if c["expediente"] == expediente])
    rows, seen = [], set()
    for r in ext:
        item = "B-Bombas (apoyo tecnologico)" if r["item_text"] == "B" else (r["item_text"] or exp.get("familia", "Equipo"))
        key = (item, r["feature"])
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(req_id=f"A{len(rows) + 1:03d}", expediente=expediente, familia=exp.get("familia", ""), item=item,
                         seccion="", texto=r["clause"], feature=r["feature"], type=r["type"], operator=r["operator"],
                         value=r["value"], unit=r["unit"], source_doc=r["doc_id"]))
    req = pd.DataFrame(rows)
    offers = [d["offer_id"] for d in exp["documentos"] if d.get("offer_id")]
    pairs = pd.DataFrame([dict(pair_id=f"{a}|{o}", expediente=expediente, req_id=a, item=i, offer_id=o, label="",
                               evidence_type="", evidence_doc="", evidence_snippet="")
                          for a, i in zip(req.req_id, req["item"]) for o in sorted(set(offers))])
    return req, pairs


def main():
    ap = argparse.ArgumentParser(description="TenderVision AI - matriz preliminar de verificacion")
    ap.add_argument("--expediente", default=None)
    ap.add_argument("--requisitos", choices=["gold", "auto"], default="gold")
    ap.add_argument("--out", default=str(ROOT / "outputs" / "prototipo"))
    ap.add_argument("--tau", type=float, default=0.6, help="umbral de confianza para revision humana")
    a = ap.parse_args()
    pipeline.ONLY = None if a.expediente is None else {a.expediente}
    if a.expediente is None:
        pipeline.ONLY = pipeline.PILOT
    if a.requisitos == "gold":
        req, pairs = pipeline.load_gold()
        if a.expediente:
            pairs = pairs[pairs.expediente == a.expediente]
    else:
        if not a.expediente:
            ap.error("--requisitos auto requiere --expediente")
        req, pairs = auto_requirements(a.expediente)
    cfg = dict(pipeline.SYSTEMS["TenderVision (Full)"], tau=a.tau)
    pred = pipeline.run_system(cfg, req, pairs)
    if a.requisitos == "auto":
        pred = pred.drop(columns=["gold"])
    mat = build_matrix(pred, req)
    path = write_outputs(mat, a.out)
    print(mat["final"].value_counts().to_string())
    print("Matriz:", path)


if __name__ == "__main__":
    main()
