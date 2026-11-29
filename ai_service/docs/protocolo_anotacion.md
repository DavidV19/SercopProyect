# Protocolo de anotación experta — TenderVision AI

Unidad de anotación: **par requisito–oferta** (un requisito técnico atómico frente a la documentación de un oferente).

## 1. Requisito atómico
Cada requisito contiene una sola condición verificable: `Ri = (Característica, Operador, Valor, Unidad)` y un tipo:

| Tipo | Cuándo | Ejemplo |
|---|---|---|
| Numeric | condición con valor y unidad | Batería ≥ 7 h; línea 250–350 cm |
| Categorical | presencia de un atributo, material o accesorio | libre de DEHP; regulador roller |
| Functional | capacidad del equipo | alarma de apnea; análisis ST |
| Documentary | documento, certificado o compromiso | permiso de funcionamiento; ISO 13485 |

Operadores: `ge`, `le`, `range_within` (el valor ofertado debe caer dentro del rango), `range_includes` (el rango ofertado debe cubrir el solicitado), `contains_all`, `contains_any`, `required`, `absent` (p. ej. "sin puerto de inyección").

## 2. Etiquetas de ground truth
| Etiqueta | Regla de decisión |
|---|---|
| **COMPLIANT** | La evidencia del oferente declara la característica o un valor que satisface la condición, o la comisión dictamina "CUMPLE". |
| **NON_COMPLIANT** | La evidencia contradice explícitamente la condición: valor fuera de rango (tras normalizar unidades), negación ("no cuenta con", "sin"), polaridad opuesta ("con DEHP") o dictamen "NO CUMPLE" que menciona el requisito. |
| **NOT_FOUND** | La documentación del oferente no menciona la característica. |
| **AMBIGUOUS** | Hay evidencia, pero no permite decidir: alternativa parecida (ámbar vs amarillo, abrazadera vs roller), cobertura parcial (solo la cámara es transparente) o evidencia contradictoria. |

`HUMAN_REVIEW` **no** es una etiqueta de ground truth: es una decisión operativa del sistema cuando su confianza es menor que τ.

## 3. Tipo de evidencia (se registra en cada par)
`DIRECTA` (ficha/proforma con descripción propia), `COPIA_LITERAL` (la oferta reproduce el texto solicitado), `DICTAMEN_EXPLICITO` (fila de la comisión con CUMPLE/NO CUMPLE para ese requisito), `DICTAMEN_GLOBAL` ("Especificaciones técnicas: SÍ CUMPLE"), `DICTAMEN_IMPLICITO` (dictamen NO CUMPLE cuya lista de excepciones no incluye el requisito), `AUSENTE`.

En proformas que incluyen "DESCRIPCIÓN DEL BIEN SOLICITADO" y "DESCRIPCIÓN DEL BIEN OFERTADO", **solo la parte OFERTADA es evidencia**.

## 4. Procedimiento
1. Cada anotadora trabaja sola sobre su plantilla ciega (`data/annotations/plantillas/anotacion_*.xlsx`: hoja Comunes = ambas, hoja Solo_tu = una sola; orden aleatorio, sin predicciones ni pre-anotación).
2. Para cada par registra: etiqueta, documento, página, fragmento de evidencia, valor encontrado y valor normalizado.
3. **Piloto de calibración**: las primeras ~100 filas; luego se calcula κ y se discuten las reglas.
4. Se completa el resto; se calcula κ final con `python scripts/kappa.py <anotadora1.xlsx> <anotadora2.xlsx>` (objetivo κ ≥ 0.80).
5. Las discrepancias (`outputs/discrepancias_para_consenso.csv`) se resuelven por consenso o por un tercer experto adjudicador.
6. El consenso reemplaza la pre-anotación en `pairs_gold.csv` (`annotator=CONSENSO`, `validation_status=VALIDADO`) y se re-ejecuta `scripts/run_experiments.py`.

## 5. Sobre la pre-anotación incluida
`pairs_gold.csv` contiene una **pre-anotación A** elaborada leyendo los documentos fuente y los dictámenes de las comisiones. Sirve para que el pipeline sea ejecutable de punta a punta, pero **no sustituye** la anotación independiente de dos evaluadoras. No debe usarse para declarar resultados definitivos.
