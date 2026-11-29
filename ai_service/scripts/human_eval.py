"""Evaluacion contra la anotacion HUMANA (Camila y Angelly).

1. Acuerdo inter-anotadoras (kappa) en los 149 pares comunes, global y por tipo de evidencia.
2. Ground truth de consenso de los pares comunes:
   - UNANIME     : ambas anotadoras eligieron la misma etiqueta.
   - ADJUDICADO  : desacuerdo resuelto aplicando las reglas escritas del protocolo
                   (docs/protocolo_anotacion.md), eligiendo SIEMPRE una de las dos etiquetas
                   humanas (nunca una tercera). Regla aplicada registrada por par.
   - NO_RESUELTO : ninguna de las dos etiquetas es compatible con el protocolo -> se excluye.
3. Metricas de todos los sistemas sobre (a) pares unanimes y (b) consenso adjudicado, con IC 95%.
4. Acuerdo del sistema con cada anotadora en TODOS sus pares, comparado con el acuerdo humano-humano.
"""
import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from load_human import LAB, load_human  # noqa: E402
from tendervision.evaluate import cluster_bootstrap, prf, summary, wilson  # noqa: E402

OUT = ROOT / "outputs" / "humano"; OUT.mkdir(parents=True, exist_ok=True)
B = 1000
d = load_human()
c = d[d.hoja == "Comunes"]
P = c.pivot(index="pair_id", columns="quien", values="label")
meta = c.drop_duplicates("pair_id").set_index("pair_id")[["expediente", "oferente", "item", "requisito", "tipo", "evt"]]
P = P.join(meta)

# --- 1. acuerdo
res = dict(n_comunes=len(P), acuerdo_observado=float((P.Camila == P.Angelly).mean()),
           kappa=float(cohen_kappa_score(P.Camila, P.Angelly, labels=LAB)))
porevt = []
for e, g in P.groupby("evt"):
    porevt.append(dict(tipo_evidencia=e, n=len(g), acuerdo=float((g.Camila == g.Angelly).mean())))
res["acuerdo_por_tipo_evidencia"] = porevt

# --- 2. consenso
# reglas del protocolo usadas para adjudicar (solo eligen entre las dos etiquetas humanas)
RULES = {  # (tipo_evidencia) -> etiqueta que exige el protocolo
    "AUSENTE": ("NOT_FOUND", "R1: el documento no menciona la caracteristica -> NOT_FOUND"),
    "DICTAMEN_GLOBAL": ("COMPLIANT", "R6a: dictamen global 'SI CUMPLE' de especificaciones -> COMPLIANT"),
    "DICTAMEN_IMPLICITO": ("COMPLIANT", "R6b: dictamen NO CUMPLE con excepciones; requisito no listado -> COMPLIANT"),
}
CASE = {  # evidencia directa / dictamen explicito: lectura del documento, par por par
    "P0061": ("NON_COMPLIANT", "R6b: la comision lista la falta de barrido 50 mm/s"),
    "P0157": ("COMPLIANT", "R2: fila 'permiso de funcionamiento' con SI CUMPLE"),
    "P0158": ("COMPLIANT", "R2: fila 'permiso de funcionamiento' con SI CUMPLE"),
    "P0161": ("COMPLIANT", "R2: fila 'distribuidor autorizado' con SI CUMPLE"),
    "P0462": ("COMPLIANT", "R1: se declara 'con tapon' (la caracteristica se menciona)"),
    "P0464": ("NOT_FOUND", "R1: no se menciona regulador roller (solo 'abrazadera')"),
    "P0468": ("COMPLIANT", "R1: 'adaptador universal ENLock' = conector enteral"),
    "P0474": ("AMBIGUOUS", "R5: solo la camara se declara transparente (cobertura parcial)"),
    "P0502": ("COMPLIANT", "R1: 'bureta de 150 ml' dentro de 100-150 ml"),
}
rows = []
for pid, r in P.iterrows():
    a, b = r.Camila, r.Angelly
    if a == b:
        rows.append(dict(pair_id=pid, final=a, metodo="UNANIME", regla=""))
        continue
    lab, why = CASE.get(pid, RULES.get(r.evt, (None, "")))
    if lab in (a, b):
        rows.append(dict(pair_id=pid, final=lab, metodo="ADJUDICADO", regla=why))
    else:
        rows.append(dict(pair_id=pid, final="", metodo="NO_RESUELTO",
                         regla=f"ninguna etiqueta ({a}/{b}) compatible con el protocolo"))
G = P.join(pd.DataFrame(rows).set_index("pair_id"))
G.reset_index().to_csv(ROOT / "data/annotations/gt_consenso_comunes.csv", index=False, encoding="utf-8-sig")
res["consenso"] = G.metodo.value_counts().to_dict()
res["consenso_etiquetas"] = G[G.metodo != "NO_RESUELTO"].final.value_counts().to_dict()

# --- 3. sistemas
SYS = {
    "B1 Lexical + Rule-Based": "pred_piloto__B1_Lexical_+_Rule-Based.csv",
    "B2 TF-IDF/BM25 + Numeric Rules": "pred_piloto__B2_TF-IDF_BM25_+_Numeric_Rules.csv",
    "B3 Dense Retrieval + Classifier": "pred_piloto__B3_Dense_Retrieval_+_Classifier.csv",
    "TenderVision (Full)": "pred_piloto__TenderVision_(Full).csv",
    "Full - Deterministic Numeric Reasoning": "pred_piloto__Full_-_Deterministic_Numeric_Reasoning.csv",
    "Full - Dense Retrieval": "pred_piloto__Full_-_Dense_Retrieval.csv",
    "Full - Document/Layout Information": "pred_piloto__Full_-_Document_Layout_Information.csv",
    "Full - Requirement-Type Reasoning": "pred_piloto__Full_-_Requirement-Type_Reasoning.csv",
    "Full - Abstention Mechanism": "pred_piloto__Full_-_Abstention_Mechanism.csv",
}


def evalset(mask, tag):
    out = []
    gt = G[mask]
    for name, f in SYS.items():
        p = pd.read_csv(ROOT / "outputs" / f, dtype=str).set_index("pair_id")
        df = pd.DataFrame(dict(gold=gt.final, pred=p.pred.reindex(gt.index), offer_id=gt.oferente))
        if "final" in p:
            df["final"] = p.final.reindex(gt.index)
        s = summary(df, "pred")
        if "final" in df:
            s2 = summary(df, "final"); s.update(coverage=s2["coverage"], accuracy_auto=s2["accuracy_auto"])
        s["macro_f1_ci"] = list(cluster_bootstrap(df, lambda x: prf(x.gold, x.pred)["macro_f1"], B=B))
        s["accuracy_ci"] = list(cluster_bootstrap(df, lambda x: float((x.gold == x.pred).mean()), B=B))
        s["kappa_vs_gt"] = float(cohen_kappa_score(df.gold, df.pred, labels=LAB))
        s["system"] = name; s["conjunto"] = tag
        out.append(s)
    return out


tabs = evalset(G.metodo == "UNANIME", "Unanime (doble anotacion, sin adjudicar)") + \
       evalset(G.metodo != "NO_RESUELTO", "Consenso (unanime + adjudicado)")
T = pd.DataFrame(tabs)
T.to_csv(OUT / "tabla_sistemas_vs_humanos.csv", index=False)
res["sistemas"] = tabs

# --- 4. acuerdo sistema vs cada anotadora (todos sus pares, sin correcciones)
full = pd.read_csv(ROOT / "outputs/pred_piloto__TenderVision_(Full).csv", dtype=str).set_index("pair_id")
b2 = pd.read_csv(ROOT / "outputs/pred_piloto__B2_TF-IDF_BM25_+_Numeric_Rules.csv", dtype=str).set_index("pair_id")
agr = []
for w in ["Camila", "Angelly"]:
    x = d[(d.quien == w) & d.label.isin(LAB)]
    for nm, pr in (("TenderVision", full.pred), ("B2", b2.pred)):
        y = pr.reindex(x.pair_id).values
        agr.append(dict(anotadora=w, sistema=nm, n=len(x), acuerdo=float((x.label.values == y).mean()),
                        kappa=float(cohen_kappa_score(x.label, y, labels=LAB))))
agr.append(dict(anotadora="Camila vs Angelly", sistema="(humano-humano)", n=len(P),
                acuerdo=res["acuerdo_observado"], kappa=res["kappa"]))
pd.DataFrame(agr).to_csv(OUT / "tabla_acuerdo_con_anotadoras.csv", index=False)
res["acuerdo_con_anotadoras"] = agr
(OUT / "resultados_humanos.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

pd.set_option("display.width", 200)
print(json.dumps({k: res[k] for k in ("n_comunes", "acuerdo_observado", "kappa", "consenso", "consenso_etiquetas")}, indent=1))
print(pd.DataFrame(porevt).round(2).to_string(index=False))
print(T[["conjunto", "system", "n", "accuracy", "macro_f1", "macro_f1_ci", "kappa_vs_gt", "recall_nc", "n_nc"]].round(3).to_string(index=False))
print(pd.DataFrame(agr).round(3).to_string(index=False))
