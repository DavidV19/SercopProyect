# Protocolo del estudio temporal Humano–IA

**Objetivo**: comprobar si la revisión asistida por TenderVision reduce el tiempo de revisión sin disminuir la detección de incumplimientos.

## Diseño
- Condiciones: **Manual** (procedimiento convencional con los PDF) vs **Asistida_IA** (PDF + matriz de verificación de TenderVision: requisito, evidencia, decisión preliminar y ubicación documental).
- Asignación aleatorizada y contrabalanceada (`data/annotations/plantillas/estudio_humano_IA_cronograma.csv`): cada evaluadora revisa cada expediente **una sola vez**, en una de las dos condiciones.
- Recomendado: usar expedientes **nuevos**, que las evaluadoras no hayan anotado antes (para evitar efecto de aprendizaje). Mínimo sugerido: 10 expedientes por condición.
- Se usa la matriz HTML generada por `python -m tendervision.cli --expediente <código> --requisitos auto`.

## Medición (por expediente)
Registrar en `estudio_humano_IA_registro.csv`: hora de inicio y fin, minutos, requisitos revisados, incumplimientos detectados y sus `pair_id` (separados por `;`).

## Análisis
`python scripts/analisis_estudio_temporal.py`
- Reducción = (T_manual − T_IA) / T_manual × 100
- Wilcoxon pareado por expediente (≥ 5 expedientes con ambas condiciones)
- Recall NC manual vs asistido, contra el ground truth consensuado.

**Hipótesis operacional**: T_IA < T_manual y Recall_NC,IA no es significativamente menor que Recall_NC,manual.
