# Cómo ampliar el dataset (de 3 a ≥ 60 expedientes)

1. **Descargar documentos** del portal de SERCOP para cada proceso de `data/sercop/TenderVision_procesos_prioritarios.csv` (89 procesos de prioridad alta ya filtrados en el avance 1): pliego, especificaciones técnicas, informes/actas de la comisión y, si existen, ofertas o proformas.
2. Crear `data/raw/<CODIGO-PROCESO>/` y copiar ahí los archivos (PDF, DOC/DOCX o TXT; los escaneados pasan por OCR).
3. Agregar el expediente a `data/manifest.json` indicando el `role` de cada documento y, para los documentos de evidencia, `offer_id` y `supplier`.
4. Generar la matriz preliminar: `python -m tendervision.cli --expediente <CODIGO> --requisitos auto --out outputs/<CODIGO>`.
5. Revisar/corregir los requisitos extraídos y anotar los pares siguiendo `docs/protocolo_anotacion.md`; agregarlos a `requirements_gold.csv` y `pairs_gold.csv`.
6. Re-ejecutar `python scripts/run_experiments.py` y `python scripts/make_figures.py`.

**Importante para la validez**: los nuevos expedientes deben tratarse como **conjunto de prueba ciego**: no modificar la ontología ni las reglas mirando sus etiquetas. Si se necesitan ajustes, hacerlos con un conjunto de desarrollo separado (división por expediente completo).

## Ampliar la ontología
Las características técnicas están en `tendervision/ontology.py`. Para un desfibrilador, por ejemplo:
```python
feat("energia_maxima", "Numeric", [r"energia maxima", r"\bjoules?\b"], dim="energia", expand="energia joules descarga")
```
y agregar la unidad en `tendervision/units.py` (`"j": ("energia", 1.0)`, `CANONICAL["energia"] = "j"`).

## Activar el baseline 4 (RAG genérico)
`pip install anthropic` y definir `ANTHROPIC_API_KEY`; `run_experiments.py` lo ejecuta automáticamente.
Para usar embeddings densos reales (en lugar de LSA): `pip install sentence-transformers`.
