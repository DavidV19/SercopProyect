"""Acuerdo entre anotadoras (Cohen's kappa) y generacion del ground truth consensuado.

Uso: python scripts/kappa.py data/annotations/plantillas/anotacion_anotadora_1_Camila.xlsx \
                             data/annotations/plantillas/anotacion_anotadora_2_Angelly.xlsx
Salidas: outputs/kappa.json, outputs/discrepancias_para_consenso.csv
Despues del consenso (o del adjudicador), copiar las etiquetas finales a pairs_gold.csv
(columna label) con annotator=CONSENSO y validation_status=VALIDADO, y re-ejecutar los experimentos.
"""
import json, sys
from pathlib import Path
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
LAB = ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"]
def load(path):
    """Acepta la plantilla .xlsx (hoja 'Comunes', columna ETIQUETA) o un CSV con columna label."""
    if str(path).endswith(".xlsx"):
        d = pd.read_excel(path, sheet_name="Comunes", dtype=str).fillna("")
        d = d.rename(columns={"ETIQUETA": "label", "tipo": "tipo_sugerido"})
    else:
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
    d["label"] = d["label"].str.strip().str.upper()
    return d


a = load(sys.argv[1])
b = load(sys.argv[2])
m = a.merge(b, on="pair_id", suffixes=("_1", "_2"))
m = m[(m.label_1 != "") & (m.label_2 != "")]
bad = m[~m.label_1.isin(LAB) | ~m.label_2.isin(LAB)]
if len(bad):
    print("Etiquetas invalidas en", len(bad), "filas; usar", LAB); sys.exit(1)
k = cohen_kappa_score(m.label_1, m.label_2, labels=LAB)
res = dict(n=len(m), acuerdo_observado=float((m.label_1 == m.label_2).mean()), kappa=float(k),
           objetivo="kappa >= 0.80", cumple_objetivo=bool(k >= 0.8),
           matriz=confusion_matrix(m.label_1, m.label_2, labels=LAB).tolist(), etiquetas=LAB)
for t, g in m.groupby("tipo_sugerido_1"):
    if g.label_1.nunique() > 1 or g.label_2.nunique() > 1:
        res[f"kappa_{t}"] = float(cohen_kappa_score(g.label_1, g.label_2, labels=LAB))
(ROOT / "outputs").mkdir(exist_ok=True)
(ROOT / "outputs/kappa.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
m[m.label_1 != m.label_2].to_csv(ROOT / "outputs/discrepancias_para_consenso.csv", index=False, encoding="utf-8-sig")
print(json.dumps({k: v for k, v in res.items() if k != "matriz"}, indent=2, ensure_ascii=False))
