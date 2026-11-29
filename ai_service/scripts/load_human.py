"""Carga las anotaciones humanas (xlsx) en formato largo."""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
LAB = ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"]


def load_human():
    g = pd.read_csv(ROOT / "data/annotations/pairs_gold.csv", dtype=str, keep_default_na=False).set_index("pair_id")
    rows = []
    for f in ["Camila", "Angelly"]:
        for s in ["Comunes", "Solo_tu"]:
            d = pd.read_excel(ROOT / f"data/annotations/humanas/anotacion_{f}.xlsx", s, dtype=str)
            d["quien"] = f; d["hoja"] = s; rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    d["label"] = d.ETIQUETA.fillna("").str.strip().str.upper()
    d["evt"] = d.pair_id.map(g.evidence_type); d["pre"] = d.pair_id.map(g.label)
    return d
