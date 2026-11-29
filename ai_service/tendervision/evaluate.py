"""Metricas: clasificacion (P, R, F1, Macro-F1, matriz de confusion, Recall NC, FN NC),
seleccion con abstencion, recuperacion (Recall@k, MRR) e IC 95% por cluster bootstrap."""
import math

import numpy as np
import pandas as pd

LABELS = ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"]


def prf(gold, pred, labels=LABELS):
    gold, pred = np.asarray(gold), np.asarray(pred)
    out = {}
    for l in labels:
        tp = int(((gold == l) & (pred == l)).sum()); fp = int(((gold != l) & (pred == l)).sum())
        fn = int(((gold == l) & (pred != l)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        out[l] = dict(precision=p, recall=r, f1=f, support=int((gold == l).sum()))
    present = [l for l in labels if out[l]["support"] > 0]
    out["macro_f1"] = float(np.mean([out[l]["f1"] for l in present])) if present else 0.0
    out["accuracy"] = float((gold == pred).mean()) if len(gold) else 0.0
    return out


def summary(df, pred_col="pred"):
    m = prf(df["gold"], df[pred_col])
    nc = df["gold"] == "NON_COMPLIANT"
    res = dict(n=len(df), accuracy=m["accuracy"], macro_f1=m["macro_f1"],
               precision_macro=float(np.mean([m[l]["precision"] for l in LABELS if m[l]["support"]])),
               recall_macro=float(np.mean([m[l]["recall"] for l in LABELS if m[l]["support"]])),
               recall_nc=m["NON_COMPLIANT"]["recall"], precision_nc=m["NON_COMPLIANT"]["precision"],
               fn_nc=int((nc & (df[pred_col] != "NON_COMPLIANT")).sum()), n_nc=int(nc.sum()))
    if "final" in df:
        auto = df["final"] != "HUMAN_REVIEW"
        res.update(coverage=float(auto.mean()),
                   accuracy_auto=float((df.loc[auto, "gold"] == df.loc[auto, "final"]).mean()) if auto.any() else float("nan"),
                   human_review=int((~auto).sum()),
                   nc_safety_recall=float(df.loc[nc, "final"].isin(["NON_COMPLIANT", "HUMAN_REVIEW"]).mean()) if nc.any() else float("nan"),
                   false_alarms=int(((df["gold"] != "NON_COMPLIANT") & (df["final"] == "NON_COMPLIANT")).sum()))
    return res


def cluster_bootstrap(df, metric_fn, cluster="offer_id", B=2000, seed=7):
    rng = np.random.default_rng(seed)
    groups = {g: d for g, d in df.groupby(cluster)}
    keys = list(groups)
    vals = []
    for _ in range(B):
        samp = rng.choice(keys, size=len(keys), replace=True)
        d = pd.concat([groups[k] for k in samp], ignore_index=True)
        v = metric_fn(d)
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            vals.append(v)
    if not vals:
        return (float("nan"), float("nan"))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def retrieval_metrics(ranks):
    r = ranks["rank"]
    out = {f"Recall@{k}": float((r.notna() & (r <= k)).mean()) for k in (1, 3, 5)}
    out["MRR"] = float(np.mean([1 / x if x == x and x is not None else 0 for x in r]))
    out["n"] = len(ranks)
    return out


def confusion(df, pred_col="pred"):
    cols = LABELS + (["HUMAN_REVIEW"] if pred_col == "final" else [])
    return pd.crosstab(pd.Categorical(df["gold"], LABELS), pd.Categorical(df[pred_col], cols),
                       rownames=["gold"], colnames=[pred_col], dropna=False)
