"""Prueba ciega en el expediente NUEVO SIE-HGSVP-2026-06 (4 oferentes, 4 items, 552 pares).
El sistema se congelo antes de etiquetar la muestra; la muestra (160 pares, 40 por oferente) se
etiqueto antes de ejecutar el sistema (hash en data/annotations/pairs_hgsvp_muestra_gold.sha256)."""
import json, os, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tendervision import baselines, pipeline  # noqa: E402
from tendervision.evaluate import LABELS, cluster_bootstrap, prf, summary, wilson  # noqa: E402
from tendervision.report import build_matrix, write_outputs  # noqa: E402

OUT = ROOT / "outputs" / "hgsvp"; OUT.mkdir(parents=True, exist_ok=True)
pipeline.ONLY = {"SIE-HGSVP-2026-06"}
req = pd.read_csv(ROOT / "data/annotations/requirements_hgsvp.csv", dtype=str, keep_default_na=False)
pairs = pd.read_csv(ROOT / "data/annotations/pairs_hgsvp_template.csv", dtype=str, keep_default_na=False)
gold = pd.read_csv(ROOT / "data/annotations/pairs_hgsvp_muestra_gold.csv", dtype=str, keep_default_na=False)
pairs["label"] = pairs.pair_id.map(gold.set_index("pair_id").label).fillna("")
pairs["evidence_type"] = "FICHA_COMPARATIVA"
rmap = req.set_index("req_id", drop=False).to_dict("index")
CONF = ["TenderVision (Full)", "Full - Deterministic Numeric Reasoning", "Full - Dense Retrieval",
        "Full - Document/Layout Information", "Full - Requirement-Type Reasoning", "Full - Abstention Mechanism"]
preds = {}
for n in CONF:
    preds[n] = pipeline.run_system(pipeline.SYSTEMS[n], req, pairs)
    print("listo", n, flush=True)
# baselines (indice plano)
_, _, ev, retr = pipeline.get_index(False, req.to_dict("records"))
byo = {}
for c in ev:
    byo.setdefault(c["offer_id"], []).append(c)
base = pairs[["pair_id", "expediente", "req_id", "offer_id", "label"]].rename(columns={"label": "gold"}).copy()
base["type"] = base.req_id.map(lambda r: rmap[r]["type"])
recs = pairs.to_dict("records")
b1 = [baselines.b1_lexical(rmap[p["req_id"]], byo.get(p["offer_id"], [])) for p in recs]
b2 = [baselines.b2_ir(rmap[p["req_id"]], retr, p["offer_id"]) for p in recs]
for nm, v in (("B1 Lexical + Rule-Based", b1), ("B2 TF-IDF/BM25 + Numeric Rules", b2)):
    d = base.copy(); d["pred"] = [x["pred"] for x in v]; preds[nm] = d
for n, d in preds.items():
    d.to_csv(OUT / f"pred_hgsvp__{n.replace('/', '_').replace(' ', '_')}.csv", index=False)

rows = []
for n, d in preds.items():
    s = d[d.gold != ""].copy()
    r = summary(s, "pred")
    if "final" in s:
        r2 = summary(s, "final"); r.update(coverage=r2["coverage"], accuracy_auto=r2["accuracy_auto"], human_review=r2["human_review"])
    r["macro_f1_ci"] = list(cluster_bootstrap(s, lambda x: prf(x.gold, x.pred)["macro_f1"], cluster="req_id", B=1000))
    r["accuracy_ci"] = list(cluster_bootstrap(s, lambda x: float((x.gold == x.pred).mean()), cluster="req_id", B=1000))
    r["system"] = n
    rows.append(r)
T = pd.DataFrame(rows).set_index("system")
T.to_csv(OUT / "tabla_hgsvp_muestra.csv")
full = preds["TenderVision (Full)"]
dist = full.groupby("offer_id").final.value_counts().unstack(fill_value=0)
dist.to_csv(OUT / "distribucion_decisiones_552.csv")
err = full[(full.gold != "") & (full.gold != full.pred)]
err[["pair_id", "offer_id", "req_id", "gold", "pred", "rule", "normalization", "evidence_text"]].to_csv(OUT / "errores_hgsvp.csv", index=False)
mat = build_matrix(full, req)
write_outputs(mat, OUT, stem="matriz_hgsvp", title="TenderVision AI — SIE-HGSVP-2026-06 (expediente nuevo)")
(OUT / "resultados_hgsvp.json").write_text(json.dumps(dict(tabla=T.reset_index().to_dict("records"),
     distribucion=dist.reset_index().to_dict("records")), indent=2, ensure_ascii=False, default=str), encoding="utf-8")
pd.set_option("display.width", 220)
print(T[["n", "accuracy", "accuracy_ci", "macro_f1", "macro_f1_ci", "recall_nc", "n_nc", "coverage", "accuracy_auto"]].round(3).to_string())
print(dist)
print(err[["pair_id", "offer_id", "req_id", "gold", "pred", "rule", "normalization"]].to_string(max_colwidth=60))
