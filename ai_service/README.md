# TenderVision AI

Framework sensible a restricciones para la verificación técnica requisito–evidencia en expedientes de adquisición de equipos médicos (SERCOP, Ecuador). Proyecto de Ingeniería Clínica — Camila Alvarado, Angelly Gómez.

```
Requirement Extraction → Evidence Retrieval → Constraint Reasoning → Compliance Inference (+ abstención)
```

## Estructura
| Ruta | Contenido |
|---|---|
| `tendervision/ingest.py` | Fase 1: PDF/DOC/TXT/OCR → páginas, filas de tabla, bloques de producto, SOLICITADO/OFERTADO |
| `tendervision/requirements.py` | Fase 2: requisitos atómicos (característica, operador, valor, unidad, tipo) |
| `tendervision/retrieval.py` | Fase 3: BM25, TF-IDF, denso (LSA o Sentence-Transformers), híbrido RRF + estructura |
| `tendervision/units.py`, `ontology.py` | Fase 4: normalización de unidades y ontología técnica |
| `tendervision/reasoning.py` | Fases 4–5: reglas determinísticas por tipo, dictámenes de comisión, abstención (τ = 0.6) |
| `tendervision/report.py`, `cli.py` | Fase 6: matriz explicable (CSV/XLSX/HTML) y prototipo |
| `tendervision/baselines.py` | B1 léxico, B2 IR tradicional, B3 denso + clasificador, B4 RAG (requiere API) |
| `tendervision/contrast.py` | Conjunto de contraste sintético (stress test) |
| `data/manifest.json`, `data/raw/` | 3 expedientes piloto y sus documentos |
| `data/annotations/` | Requisitos y pares gold (pre-anotación), plantillas ciegas para 2 anotadoras |
| `data/sercop/` | Filtrado OCDS 2022–2026 del avance 1 (327 candidatos, 89 prioritarios) |
| `scripts/` | `build_gold.py`, `run_experiments.py`, `make_figures.py`, `kappa.py`, `analisis_estudio_temporal.py`, `make_templates.py` |
| `docs/` | Protocolo de anotación, protocolo Humano–IA, guía para ampliar el dataset |
| `outputs/` | Tablas, predicciones, figuras, matriz del prototipo |

## Uso
```bash
pip install -r requirements.txt          # + LibreOffice para .doc
python scripts/build_gold.py
python scripts/run_experiments.py        # ~4 min
python scripts/make_figures.py
python -m tendervision.cli --requisitos gold --out outputs/prototipo
python -m tendervision.cli --expediente SIE-HGSF-2025-058 --requisitos auto --out outputs/demo_auto
```
En Colab: `TenderVision_Final.ipynb`.

## Resultados principales
| Evaluación | TenderVision | Mejor baseline |
|---|---|---|
| Consenso de las 2 evaluadoras humanas (145 pares) | 93.1 % (κ = 0.83) | 69.7 % (B1) |
| Contraste sintético: recall de incumplimientos (41 NC) | 0.93 | 0.32 (B2) |
| Expediente nuevo HGSVP, muestra ciega (160 pares) | v1.0 ciego 76.9 %; v1.1 post-hoc 92.5 %, Macro-F1 0.41, 1/1 NC | 92.5 %, Macro-F1 0.24, 0/1 NC (B2) |

Scripts: `scripts/human_eval.py` (anotación humana), `scripts/run_hgsvp.py` (expediente nuevo). Resultados en `outputs/humano/`, `outputs/hgsvp/` y `outputs/hgsvp_v1.0_ciego/`.

## Advertencias de validez
- Acuerdo entre anotadoras κ = 0.18 (consenso adjudicado por las reglas del protocolo; ver `data/annotations/gt_consenso_comunes.csv`).
- La muestra de HGSVP fue etiquetada por Claude a ciegas (hash en `pairs_hgsvp_muestra_gold.sha256`); falta su validación humana.
- El ground truth es una **pre-anotación** pendiente de validación por dos evaluadoras (κ).
- La ontología y las reglas se escribieron viendo los documentos del piloto: los resultados del piloto son **de desarrollo (in-sample)**. La generalización debe medirse con expedientes nuevos tratados como prueba ciega (`docs/guia_extension.md`).
- El conjunto de contraste es sintético y se reporta por separado.
