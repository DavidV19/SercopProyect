"""Ejecuta el protocolo experimental completo del piloto TenderVision AI.

Salidas en outputs/: predicciones por par, tablas de metricas, IC 95%, recuperacion, extraccion,
conjunto de contraste, analisis de errores, figuras y results.json.
Uso:  python scripts/run_experiments.py
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tendervision import baselines, contrast, pipeline  # noqa: E402
from tendervision.evaluate import (LABELS, cluster_bootstrap, confusion, prf, retrieval_metrics,  # noqa: E402
                                   summary, wilson)
from tendervision.ingest import ingest_all  # noqa: E402
from tendervision.requirements import align_items, extract_requirements  # noqa: E402
from tendervision.textnorm import norm, snippet_in  # noqa: E402

OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
FIG = OUT / "figuras"; FIG.mkdir(exist_ok=True)
B = int(os.environ.get("TV_BOOTSTRAP", 1000))

req, pairs = pipeline.load_gold()
rmap = req.set_index("req_id", drop=False).to_dict("index")
results = {}


def macro(d):
    return prf(d["gold"], d["pred"])["macro_f1"]


def acc(d):
    return float((d["gold"] == d["pred"]).mean())


def report(df, name):
    s = summary(df, "pred")
    if "final" in df:
        s.update({k: v for k, v in summary(df, "final").items() if k in
                  ("coverage", "accuracy_auto", "human_review", "nc_safety_recall", "false_alarms")})
    lo, hi = cluster_bootstrap(df, macro, B=B); s["macro_f1_ci"] = [lo, hi]
    lo, hi = cluster_bootstrap(df, acc, B=B); s["accuracy_ci"] = [lo, hi]
    k = int(((df.gold == "NON_COMPLIANT") & (df.pred == "NON_COMPLIANT")).sum())
    s["recall_nc_ci_wilson"] = list(wilson(k, s["n_nc"]))
    s["system"] = name
    return s


# ------------------------------------------------------------------ 1. Sistemas sobre el piloto real
print("== Piloto real: TenderVision y ablaciones")
pilot_preds, rows = {}, []
for name, cfg in pipeline.SYSTEMS.items():
    df = pipeline.run_system(cfg, req, pairs)
    pilot_preds[name] = df
    rows.append(report(df, name))

# ------------------------------------------------------------------ 2. Baselines
print("== Baselines")
_, _, ev_flat, retr_flat = pipeline.get_index(False, req.to_dict("records"))
by_offer_flat = {}
for c in ev_flat:
    by_offer_flat.setdefault(c["offer_id"], []).append(c)


def run_baselines(pairs_df, retr, by_offer, b3_train=None):
    out = {}
    recs = pairs_df.to_dict("records")
    base = [dict(pair_id=p["pair_id"], expediente=p["expediente"], req_id=p["req_id"], offer_id=p["offer_id"],
                 familia=rmap[p["req_id"]]["familia"], type=rmap[p["req_id"]]["type"], gold=p["label"],
                 evidence_type=p["evidence_type"]) for p in recs]
    b1 = [baselines.b1_lexical(rmap[p["req_id"]], by_offer.get(p["offer_id"], [])) for p in recs]
    b2 = [baselines.b2_ir(rmap[p["req_id"]], retr, p["offer_id"]) for p in recs]
    if b3_train is None:  # leave-one-expediente-out
        b3 = baselines.b3_semantic(recs, rmap, retr, lambda g, grp: (g != grp, g == grp))
    else:
        b3 = b3_train(recs)
    out["B1 Lexical + Rule-Based"] = b1
    out["B2 TF-IDF/BM25 + Numeric Rules"] = b2
    out["B3 Dense Retrieval + Classifier"] = b3
    if os.environ.get("ANTHROPIC_API_KEY"):
        out["B4 Generic RAG"] = [baselines.b4_rag(rmap[p["req_id"]], retr, p["offer_id"]) for p in recs]
    dfs = {}
    for k, v in out.items():
        d = pd.DataFrame(base); d["pred"] = [x["pred"] for x in v]; d["confidence"] = [x["confidence"] for x in v]
        d["evidence_chunk"] = [x.get("evidence_chunk", "") for x in v]
        dfs[k] = d
    return dfs


base_pilot = run_baselines(pairs, retr_flat, by_offer_flat)
for k, d in base_pilot.items():
    pilot_preds[k] = d
    rows.append(report(d, k))
if not os.environ.get("ANTHROPIC_API_KEY"):
    rows.append(dict(system="B4 Generic RAG", n=len(pairs), note="NO EJECUTADO: requiere ANTHROPIC_API_KEY (codigo en tendervision/baselines.py)"))

order = list(base_pilot) + ["B4 Generic RAG"] + list(pipeline.SYSTEMS)
tab = pd.DataFrame(rows).set_index("system").reindex([o for o in order if o in {r["system"] for r in rows}])
tab.to_csv(OUT / "tabla_metricas_piloto.csv")
results["piloto"] = tab.reset_index().to_dict("records")
for k, d in pilot_preds.items():
    d.to_csv(OUT / f"pred_piloto__{k.replace('/', '_').replace(' ', '_')}.csv", index=False)

full = pilot_preds["TenderVision (Full)"]
confusion(full, "pred").to_csv(OUT / "matriz_confusion_full_piloto.csv")
confusion(full, "final").to_csv(OUT / "matriz_confusion_full_piloto_con_abstencion.csv")

# ------------------------------------------------------------------ 3. Estratificado
strat = []
for name in ["TenderVision (Full)", "B2 TF-IDF/BM25 + Numeric Rules", "B3 Dense Retrieval + Classifier"]:
    d = pilot_preds[name]
    for col in ["familia", "type", "evidence_type"]:
        for v, g in d.groupby(col):
            s = summary(g, "pred")
            strat.append(dict(system=name, estrato=col, valor=v, n=len(g), accuracy=s["accuracy"],
                              macro_f1=s["macro_f1"], recall_nc=s["recall_nc"] if s["n_nc"] else np.nan))
pd.DataFrame(strat).to_csv(OUT / "tabla_estratificada_piloto.csv", index=False)
results["estratificado"] = strat

# ------------------------------------------------------------------ 4. Conjunto de contraste
print("== Conjunto de contraste")
_, _, ev_s, _ = pipeline.get_index(True, req.to_dict("records"))
xc, cpairs = contrast.build(req, [c for c in ev_s if c["doc_id"] == "45038049"])
cpairs.to_csv(OUT / "conjunto_contraste_pares.csv", index=False)
pipeline._CACHE.clear()
crow, cpreds = [], {}
for name, cfg in pipeline.SYSTEMS.items():
    flat_x = [dict(c, kind="window", block=None, sub_role=None) for c in xc] if not cfg["structured"] else xc
    df = pipeline.run_system(cfg, req, cpairs, extra_chunks=flat_x)
    df = df.merge(cpairs[["pair_id", "categoria", "texto_variante"]], on="pair_id")
    cpreds[name] = df
    crow.append(report(df, name))
    pipeline._CACHE.clear()
# baselines en contraste: indice plano con las variantes; B3 entrenado con todo el piloto real
flat_x = [dict(c, kind="window", block=None, sub_role=None, item=None) for c in xc]
_, _, evf, retr_fx = pipeline.get_index(False, req.to_dict("records"), extra_chunks=flat_x)
byo = {}
for c in evf:
    byo.setdefault(c["offer_id"], []).append(c)


def b3_train_full(recs_test):
    allp = pairs.to_dict("records") + recs_test
    lab = {p["pair_id"]: p for p in allp}
    res = baselines.b3_semantic(allp, rmap, retr_fx,
                                lambda g, grp: (g != "CONTRASTE", g == "CONTRASTE") if grp == "CONTRASTE" else (g == g, g != g))
    return res[len(pairs):]


bc = run_baselines(cpairs, retr_fx, byo, b3_train=b3_train_full)
for k, d in bc.items():
    d = d.merge(cpairs[["pair_id", "categoria", "texto_variante"]], on="pair_id")
    cpreds[k] = d
    crow.append(report(d, k))
ctab = pd.DataFrame(crow).set_index("system")
ctab.to_csv(OUT / "tabla_metricas_contraste.csv")
results["contraste"] = ctab.reset_index().to_dict("records")
cat = []
for k, d in cpreds.items():
    for v, g in d.groupby("categoria"):
        cat.append(dict(system=k, categoria=v, n=len(g), accuracy=float((g.gold == g.pred).mean())))
pd.DataFrame(cat).to_csv(OUT / "tabla_contraste_por_categoria.csv", index=False)
for k, d in cpreds.items():
    d.to_csv(OUT / f"pred_contraste__{k.replace('/', '_').replace(' ', '_')}.csv", index=False)

# ------------------------------------------------------------------ 5. Recuperacion de evidencia
print("== Recuperacion")
ANCHORS = json.loads((ROOT / "data/annotations/item_anchors.json").read_text(encoding="utf-8"))
RCONF = [
    ("R1 BM25 (texto plano)", "bm25", False, False, False),
    ("R2 TF-IDF coseno (texto plano)", "tfidf", False, False, False),
    ("R3 Denso LSA (texto plano)", "dense", False, False, False),
    ("R4 Hibrido RRF + expansion (texto plano)", "hybrid", False, False, True),
    ("R5 Hibrido + estructura documental", "hybrid", True, False, True),
    ("R6 TenderVision: hibrido + estructura + rerank por caracteristica", "hybrid", True, True, True),
    ("R6b sin denso: BM25 + estructura + rerank", "hybrid_nodense", True, True, True),
]
rrows, rdet = [], []
ev_pairs = pairs[(pairs.evidence_snippet != "") & (pairs.evidence_doc != "")]
for name, method, structured, rerank, expand in RCONF:
    _, _, ev, retr = pipeline.get_index(structured, req.to_dict("records"))
    blocks = {}
    for c in ev:
        if c.get("block"):
            blocks.setdefault((c["doc_id"], c["block"]), []).append(c["text"])
    ranks = []
    for p in ev_pairs.to_dict("records"):
        r = rmap[p["req_id"]]
        hits = retr.search(r, p["offer_id"], method=method, structured=structured, k=10, rerank=rerank, expand=expand)
        anchors = ANCHORS.get(p["item"], [])
        rank = None
        for j, (i, s) in enumerate(hits, 1):
            c = retr.chunks[i]
            if c["doc_id"] != p["evidence_doc"] or not snippet_in(p["evidence_snippet"], c["text"]):
                continue
            ctx = " ".join(blocks.get((c["doc_id"], c.get("block")), [c["text"]])) if c.get("block") else c["text"]
            if anchors and not any(a in norm(ctx) for a in anchors):
                continue
            rank = j; break
        ranks.append(dict(pair_id=p["pair_id"], expediente=p["expediente"], evidence_type=p["evidence_type"], rank=rank))
    rk = pd.DataFrame(ranks)
    m = retrieval_metrics(rk); m["config"] = name
    for et, g in rk.groupby("evidence_type"):
        mm = retrieval_metrics(g); rdet.append(dict(config=name, evidence_type=et, **mm))
    rrows.append(m)
rtab = pd.DataFrame(rrows).set_index("config")
rtab.to_csv(OUT / "tabla_recuperacion.csv")
pd.DataFrame(rdet).to_csv(OUT / "tabla_recuperacion_por_tipo_evidencia.csv", index=False)
results["recuperacion"] = rtab.reset_index().to_dict("records")

# ------------------------------------------------------------------ 6. Extraccion de requisitos
print("== Extraccion de requisitos")
from tendervision.ingest import ingest_expediente, load_manifest  # noqa: E402
ch = [c for e in load_manifest(ROOT / "data/manifest.json")["expedientes"] if e["expediente"] in pipeline.PILOT
      for c in ingest_expediente(e, ROOT / "data/raw", ROOT / "data/cache", True)]
ext = []
for exp in req.expediente.unique():
    e = extract_requirements([c for c in ch if c["expediente"] == exp])
    e = align_items(e, sorted(req[req.expediente == exp].item.unique()))
    for r in e:
        r["expediente"] = exp
    ext += e
E = pd.DataFrame(ext).drop_duplicates(["expediente", "item", "feature"])
E.to_csv(OUT / "requisitos_extraidos.csv", index=False)
G = req.drop_duplicates(["expediente", "item", "feature"])
M = E.merge(G, on=["expediente", "item", "feature"], how="outer", indicator=True, suffixes=("_x", "_g"))
erows = []


def _close(a, b):
    try:
        A = [float(x) for x in str(a).split(";")]; Bv = [float(x) for x in str(b).split(";")]
        if len(A) != len(Bv):
            return False
        return all(abs(x - y) <= 1e-3 * max(1, abs(y)) for x, y in zip(A, Bv))
    except Exception:
        return False


from tendervision import units as U  # noqa: E402
for exp, s in list(M.groupby("expediente")) + [("TOTAL", M)]:
    tp = int((s._merge == "both").sum()); fp = int((s._merge == "left_only").sum()); fn = int((s._merge == "right_only").sum())
    nb = s[(s._merge == "both") & (s.type_g == "Numeric")]
    ok = 0
    for r in nb.itertuples():
        gv = r.value_g; gu = r.unit_g
        cg = [U.to_canonical(float(v), gu) for v in gv.split(";")] if gv else []
        gvc = ";".join(U.fmt(c[0]) for c in cg) if cg and all(cg) else gv
        ok += int(r.operator_x == r.operator_g and _close(r.value_x, gvc))
    P = tp / (tp + fp) if tp + fp else 0; R = tp / (tp + fn) if tp + fn else 0
    erows.append(dict(expediente=exp, gold=tp + fn, extraidos=tp + fp, tp=tp, fp=fp, fn=fn, precision=P, recall=R,
                      f1=2 * P * R / (P + R) if P + R else 0, numericos_emparejados=len(nb),
                      exactitud_operador_valor=ok / len(nb) if len(nb) else np.nan))
etab = pd.DataFrame(erows)
etab.to_csv(OUT / "tabla_extraccion_requisitos.csv", index=False)
M[M._merge != "both"][["expediente", "item", "feature", "_merge", "clause"]].to_csv(OUT / "errores_extraccion.csv", index=False)
results["extraccion"] = etab.to_dict("records")

# ------------------------------------------------------------------ 7. Analisis de errores
err = []
for src, d in (("piloto", full), ("contraste", cpreds["TenderVision (Full)"])):
    for r in d[d.gold != d.pred].itertuples():
        err.append(dict(conjunto=src, pair_id=r.pair_id, req_id=r.req_id, offer_id=r.offer_id, gold=r.gold, pred=r.pred,
                        regla=r.rule, normalizacion=r.normalization, evidencia=str(r.evidence_text)[:200],
                        variante=getattr(r, "texto_variante", "")))
pd.DataFrame(err).to_csv(OUT / "analisis_errores_full.csv", index=False)
results["errores_full"] = err

(OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(tab[["accuracy", "macro_f1", "recall_nc", "fn_nc", "coverage", "nc_safety_recall"]].round(3).to_string())
print(ctab[["accuracy", "macro_f1", "recall_nc", "fn_nc"]].round(3).to_string())
print(rtab.round(3).to_string())
print(etab.round(3).to_string())
