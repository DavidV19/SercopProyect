"""Analisis del estudio Manual vs Asistida por IA.

Entrada: data/annotations/plantillas/estudio_humano_IA_registro.csv completado
  (minutos y ids_incumplimientos_detectados separados por ';').
Calcula: tiempo medio por condicion, reduccion relativa = (Tm - Tai)/Tm x 100, prueba de Wilcoxon
pareada por expediente, y Recall NC por condicion frente al ground truth consensuado.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
f = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/annotations/plantillas/estudio_humano_IA_registro.csv"
r = pd.read_csv(f, dtype=str, keep_default_na=False)
r = r[r.minutos != ""]; r["minutos"] = r.minutos.astype(float)
gold = pd.read_csv(ROOT / "data/annotations/pairs_gold.csv", dtype=str)
nc = gold[gold.label == "NON_COMPLIANT"]
out = {}
for cond, g in r.groupby("condicion"):
    det, tot = 0, 0
    for row in g.itertuples():
        truth = set(nc[nc.expediente == row.expediente].pair_id)
        found = set(x.strip() for x in str(row.ids_incumplimientos_detectados).split(";") if x.strip())
        det += len(truth & found); tot += len(truth)
    out[cond] = dict(n=len(g), minutos_media=g.minutos.mean(), minutos_sd=g.minutos.std(), recall_nc=det / tot if tot else np.nan)
print(pd.DataFrame(out).T)
if {"Manual", "Asistida_IA"} <= set(out):
    tm, ta = out["Manual"]["minutos_media"], out["Asistida_IA"]["minutos_media"]
    print(f"Reduccion relativa del tiempo: {(tm - ta) / tm * 100:.1f}%")
    p = r.pivot_table(index="expediente", columns="condicion", values="minutos")
    p = p.dropna()
    if len(p) >= 5:
        print("Wilcoxon pareado:", wilcoxon(p["Manual"], p["Asistida_IA"]))
    else:
        print("Se necesitan >= 5 expedientes con ambas condiciones para la prueba de Wilcoxon.")
