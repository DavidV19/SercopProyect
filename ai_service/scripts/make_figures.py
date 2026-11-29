"""Figuras del informe final a partir de outputs/*.csv."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"; FIG = OUT / "figuras"; FIG.mkdir(exist_ok=True)
BLUE, GRAY, LIGHT, INK, INK2 = "#2a78d6", "#a7a59f", "#d9e6f7", "#0b0b0b", "#52514e"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c9c7c1", "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white", "axes.facecolor": "white", "font.family": "DejaVu Sans"})

pil = pd.read_csv(OUT / "tabla_metricas_piloto.csv").set_index("system")
con = pd.read_csv(OUT / "tabla_metricas_contraste.csv").set_index("system")
SHORT = {"B1 Lexical + Rule-Based": "B1 Léxico + reglas", "B2 TF-IDF/BM25 + Numeric Rules": "B2 BM25/TF-IDF + reglas",
         "B3 Dense Retrieval + Classifier": "B3 Denso + clasificador", "TenderVision (Full)": "TenderVision (completo)",
         "Full - Deterministic Numeric Reasoning": "− Razonamiento numérico", "Full - Dense Retrieval": "− Recuperación densa",
         "Full - Document/Layout Information": "− Estructura documental", "Full - Requirement-Type Reasoning": "− Razonamiento por tipo",
         "Full - Abstention Mechanism": "− Abstención"}
order = [s for s in SHORT if s in pil.index and not np.isnan(pil.loc[s, "macro_f1"])]

# --- Figura 1: Macro-F1 y Recall NC, piloto real vs contraste
fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
for ax, (tab, title) in zip(axes, [(pil, "Piloto real (554 pares, 4 NC)"), (con, "Conjunto de contraste sintético (73 pares, 41 NC)")]):
    y = np.arange(len(order))
    mf = [tab.loc[s, "macro_f1"] for s in order]; nc = [tab.loc[s, "recall_nc"] for s in order]
    cols = [BLUE if s == "TenderVision (Full)" else (LIGHT if s.startswith("Full") else GRAY) for s in order]
    ax.barh(y - 0.2, mf, height=0.36, color=cols, edgecolor="white", linewidth=1)
    ax.barh(y + 0.2, nc, height=0.36, color=cols, edgecolor="white", linewidth=1, hatch="///")
    for yi, a, b in zip(y, mf, nc):
        ax.text(a + 0.01, yi - 0.2, f"{a:.2f}", va="center", fontsize=8, color=INK2)
        ax.text(b + 0.01, yi + 0.2, f"{b:.2f}", va="center", fontsize=8, color=INK2)
    ax.set_xlim(0, 1.12); ax.set_title(title, fontsize=10, color=INK, loc="left")
    ax.set_yticks(y); ax.set_yticklabels([SHORT[s] for s in order]); ax.invert_yaxis()
    ax.grid(axis="x", color="#eeede9"); ax.set_axisbelow(True)
from matplotlib.patches import Patch  # noqa: E402
fig.legend(handles=[Patch(facecolor=GRAY, label="Macro-F1"), Patch(facecolor=GRAY, hatch="///", label="Recall Non-Compliant")],
           loc="lower center", ncol=2, frameon=False)
fig.suptitle("Figura 1. Desempeño de baselines, TenderVision y ablaciones", x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout(rect=(0, 0.06, 1, 0.95)); fig.savefig(FIG / "fig1_desempeno_sistemas.png", dpi=200); plt.close(fig)

# --- Figura 2: exactitud por categoria del conjunto de contraste
cat = pd.read_csv(OUT / "tabla_contraste_por_categoria.csv")
systems = ["TenderVision (Full)", "Full - Deterministic Numeric Reasoning", "Full - Requirement-Type Reasoning",
           "B2 TF-IDF/BM25 + Numeric Rules", "B1 Lexical + Rule-Based"]
piv = cat[cat.system.isin(systems)].pivot(index="categoria", columns="system", values="accuracy")[systems]
nmap = cat.groupby("categoria").n.first()
fig, ax = plt.subplots(figsize=(9, 5.6))
im = ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
ax.set_xticks(range(len(systems))); ax.set_xticklabels([SHORT[s] for s in systems], rotation=20, ha="right")
ax.set_yticks(range(len(piv))); ax.set_yticklabels([f"{c.replace('_', ' ')} (n={nmap[c]})" for c in piv.index])
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        v = piv.values[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if v > 0.6 else INK)
ax.spines[:].set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.7); cb.set_label("Exactitud")
ax.set_title("Figura 2. Exactitud por tipo de perturbación (conjunto de contraste)", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(FIG / "fig2_contraste_categorias.png", dpi=200); plt.close(fig)

# --- Figura 3: recuperacion
rt = pd.read_csv(OUT / "tabla_recuperacion.csv").set_index("config")
lab = ["R1 BM25", "R2 TF-IDF", "R3 Denso (LSA)", "R4 Híbrido RRF", "R5 Híbrido + estructura", "R6 TenderVision", "R6b sin denso"]
fig, ax = plt.subplots(figsize=(9, 4.2))
x = np.arange(len(rt)); w = 0.26
for k, (col, hatch) in enumerate([("Recall@1", None), ("Recall@3", ".."), ("Recall@5", "///")]):
    c = [BLUE if "R6 " in i else GRAY for i in rt.index]
    ax.bar(x + (k - 1) * w, rt[col], width=w - 0.02, color=c, hatch=hatch, edgecolor="white", linewidth=1)
for xi, v in zip(x, rt["Recall@1"]):
    ax.text(xi - w, v + 0.015, f"{v:.2f}", ha="center", fontsize=7.5, color=INK2)
ax.set_xticks(x); ax.set_xticklabels(lab, rotation=15, ha="right"); ax.set_ylim(0, 1.05); ax.set_ylabel("Recall@k")
ax.grid(axis="y", color="#eeede9"); ax.set_axisbelow(True)
ax.legend(handles=[Patch(facecolor=GRAY, label="Recall@1"), Patch(facecolor=GRAY, hatch="..", label="Recall@3"),
                   Patch(facecolor=GRAY, hatch="///", label="Recall@5")], frameon=False, ncol=3, loc="upper left")
ax.set_title(f"Figura 3. Recuperación de evidencia ({int(rt['n'].iloc[0])} pares con evidencia gold)", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(FIG / "fig3_recuperacion.png", dpi=200); plt.close(fig)

# --- Figura 4: matriz de confusion TenderVision con abstencion
cm = pd.read_csv(OUT / "matriz_confusion_full_piloto_con_abstencion.csv", index_col=0)
fig, ax = plt.subplots(figsize=(6.6, 4.2))
im = ax.imshow(np.log1p(cm.values), cmap="Blues", aspect="auto")
for i in range(cm.shape[0]):
    for j in range(cm.shape[1]):
        v = cm.values[i, j]
        ax.text(j, i, str(v), ha="center", va="center", fontsize=9, color="white" if v > 60 else INK)
ax.set_xticks(range(cm.shape[1])); ax.set_xticklabels([c.replace("_", "\n") for c in cm.columns], fontsize=8)
ax.set_yticks(range(cm.shape[0])); ax.set_yticklabels(cm.index, fontsize=8)
ax.set_xlabel("Decisión final de TenderVision"); ax.set_ylabel("Ground truth (pre-anotación)")
ax.spines[:].set_visible(False)
ax.set_title("Figura 4. Matriz de confusión, piloto real", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(FIG / "fig4_confusion_full.png", dpi=200); plt.close(fig)

# --- Figura 5: composicion del dataset
pairs = pd.read_csv(ROOT / "data/annotations/pairs_gold.csv")
ct = pd.crosstab(pairs.evidence_type, pairs.label)
ct = ct[[c for c in ["COMPLIANT", "NON_COMPLIANT", "NOT_FOUND", "AMBIGUOUS"] if c in ct]]
ct = ct.loc[ct.sum(axis=1).sort_values().index]
colors = {"COMPLIANT": "#2a78d6", "NON_COMPLIANT": "#eb6834", "NOT_FOUND": "#a7a59f", "AMBIGUOUS": "#eda100"}
fig, ax = plt.subplots(figsize=(8, 3.8))
left = np.zeros(len(ct))
for c in ct.columns:
    ax.barh(ct.index, ct[c], left=left, color=colors[c], edgecolor="white", linewidth=2, label=c)
    left += ct[c].values
for i, t in enumerate(left):
    ax.text(t + 3, i, str(int(t)), va="center", fontsize=8, color=INK2)
ax.legend(frameon=False, ncol=4, loc="lower right", fontsize=8); ax.set_xlabel("Pares requisito–oferta")
ax.grid(axis="x", color="#eeede9"); ax.set_axisbelow(True)
ax.set_title("Figura 5. Ground truth del piloto por tipo de evidencia y etiqueta", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(FIG / "fig5_dataset.png", dpi=200); plt.close(fig)
print("figuras:", sorted(p.name for p in FIG.iterdir()))

# --- Figura 6: concordancia con el consenso humano
H = OUT / "humano" / "tabla_sistemas_vs_humanos.csv"
if H.exists():
    h = pd.read_csv(H)
    h = h[h.conjunto.str.startswith("Consenso") & h.system.isin(["B1 Lexical + Rule-Based", "B2 TF-IDF/BM25 + Numeric Rules",
                                                                  "B3 Dense Retrieval + Classifier", "TenderVision (Full)"])]
    hh = pd.read_json(OUT / "humano" / "resultados_humanos.json", typ="series")
    fig, ax = plt.subplots(figsize=(9, 3.6))
    y = np.arange(len(h))
    cols = [BLUE if s == "TenderVision (Full)" else GRAY for s in h.system]
    ax.barh(y, h.accuracy, color=cols, height=0.55)
    for yi, a, k in zip(y, h.accuracy, h.kappa_vs_gt):
        ax.text(a + 0.01, yi, f"{a:.1%}  (κ = {k:.2f})", va="center", fontsize=8.5, color=INK2)
    ax.axvline(hh["acuerdo_observado"], color=INK2, lw=1, ls="--")
    ax.text(hh["acuerdo_observado"] - 0.01, -0.55, f"acuerdo entre anotadoras: {hh['acuerdo_observado']:.1%}", fontsize=8, color=INK2, ha="right")
    ax.set_yticks(y); ax.set_yticklabels([SHORT[s] for s in h.system]); ax.invert_yaxis(); ax.set_xlim(0, 1.15)
    ax.set_xlabel("Exactitud frente al consenso humano (145 pares)"); ax.grid(axis="x", color="#eeede9"); ax.set_axisbelow(True)
    ax.set_title("Figura 6. TenderVision coincide con el consenso de las evaluadoras en el 93 % de los pares", loc="left", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "fig6_consenso_humano.png", dpi=200); plt.close(fig)

# --- Figura 7: expediente nuevo SIE-HGSVP-2026-06
G = OUT / "hgsvp" / "tabla_hgsvp_resumen.csv"
if G.exists():
    g = pd.read_csv(G)
    lab = ["TV v1.0\nciego", "TV v1.1\npost-hoc", "B1\nLéxico", "B2\nBM25", "Siempre\nCOMPLIANT"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, col, ttl in ((axes[0], "macro_f1", "Macro-F1 (4 clases)"), (axes[1], "falsas_alarmas_nc", "Falsas alarmas de incumplimiento")):
        cols = [LIGHT, BLUE, GRAY, GRAY, "#d6d4ce"]
        ax.bar(range(len(g)), g[col], color=cols, edgecolor="white")
        for i, v in enumerate(g[col]):
            ax.text(i, v + (0.01 if col == "macro_f1" else 0.3), f"{v:.2f}" if col == "macro_f1" else f"{int(v)}", ha="center", fontsize=8.5, color=INK2)
        ax.set_xticks(range(len(g))); ax.set_xticklabels(lab, fontsize=7.5); ax.set_title(ttl, fontsize=10, loc="left", color=INK)
        ax.grid(axis="y", color="#eeede9"); ax.set_axisbelow(True)
    fig.suptitle("Figura 7. Expediente nuevo SIE-HGSVP-2026-06: muestra ciega de 160 pares (153 COMPLIANT)", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig7_hgsvp.png", dpi=200); plt.close(fig)
