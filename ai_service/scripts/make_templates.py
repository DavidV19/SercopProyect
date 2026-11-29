"""Genera plantillas ciegas de anotacion (2 evaluadoras) y el cronograma aleatorizado del estudio humano-IA."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/annotations/plantillas"; P.mkdir(parents=True, exist_ok=True)
req = pd.read_csv(ROOT / "data/annotations/requirements_gold.csv", dtype=str, keep_default_na=False)
pairs = pd.read_csv(ROOT / "data/annotations/pairs_gold.csv", dtype=str, keep_default_na=False)
man = __import__("json").loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
docs = {d.get("offer_id"): d["file"] for e in man["expedientes"] for d in e["documentos"] if d.get("offer_id")}
t = pairs.merge(req[["req_id", "texto", "type", "operator", "value", "unit"]], on="req_id")
t = t.sample(frac=1, random_state=2026)  # orden aleatorio, sin etiquetas ni predicciones
blind = pd.DataFrame(dict(pair_id=t.pair_id, expediente=t.expediente, oferente=t.offer_id, documento_oferente=t.offer_id.map(docs),
                          item=t["item"], requisito=t.texto, tipo_sugerido=t.type,
                          label="", tipo_corregido="", evidencia_documento="", evidencia_pagina="", evidencia_fragmento="",
                          valor_encontrado="", valor_normalizado="", comentario=""))
for who in ("anotadora_1_Camila", "anotadora_2_Angelly"):
    blind.to_csv(P / f"anotacion_{who}.csv", index=False, encoding="utf-8-sig")
# estudio humano-IA: 2 evaluadoras x expedientes, contrabalanceado
rng = np.random.default_rng(42)
exps = sorted(pairs.expediente.unique())
rows = []
for k, e in enumerate(exps):
    first = ["Manual", "Asistida_IA"] if (k + rng.integers(0, 2)) % 2 == 0 else ["Asistida_IA", "Manual"]
    rows.append(dict(expediente=e, evaluadora="Camila", condicion=first[0], orden=k + 1))
    rows.append(dict(expediente=e, evaluadora="Angelly", condicion=first[1], orden=k + 1))
sch = pd.DataFrame(rows)
sch.to_csv(P / "estudio_humano_IA_cronograma.csv", index=False, encoding="utf-8-sig")
reg = sch.assign(hora_inicio="", hora_fin="", minutos="", n_requisitos_revisados="", n_incumplimientos_detectados="",
                 ids_incumplimientos_detectados="", observaciones="")
reg.to_csv(P / "estudio_humano_IA_registro.csv", index=False, encoding="utf-8-sig")
print("plantillas:", sorted(x.name for x in P.iterdir()))
