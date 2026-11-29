"""Plantillas de anotacion en Excel (.xlsx) con listas desplegables.

- Hoja 'Instrucciones'
- Hoja 'Comunes' : 150 pares que AMBAS anotadoras etiquetan (para Cohen's kappa)
- Hoja 'Solo_tu'  : pares restantes repartidos mitad y mitad (una anotadora por par)
El subconjunto comun es estratificado por expediente y tipo de requisito; el orden es aleatorio
y no contiene etiquetas ni predicciones.
"""
import json
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/annotations/plantillas"; P.mkdir(parents=True, exist_ok=True)
req = pd.read_csv(ROOT / "data/annotations/requirements_gold.csv", dtype=str, keep_default_na=False)
pairs = pd.read_csv(ROOT / "data/annotations/pairs_gold.csv", dtype=str, keep_default_na=False)
man = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
docs = {d["offer_id"]: f"data/raw/{e['expediente']}/{d['file']}" for e in man["expedientes"] for d in e["documentos"] if d.get("offer_id")}
t = pairs.merge(req[["req_id", "texto", "type"]], on="req_id")

# subconjunto comun estratificado (expediente x tipo), 150 pares
common = t.groupby(["expediente", "type"]).sample(frac=150 / len(t), random_state=2026)
rest = t[~t.pair_id.isin(common.pair_id)].sample(frac=1, random_state=7)
half = len(rest) // 2
assign = {"anotadora_1_Camila": rest.iloc[:half], "anotadora_2_Angelly": rest.iloc[half:]}

COLS = [("pair_id", 9), ("expediente", 19), ("oferente", 20), ("documento_a_revisar", 42), ("item", 26),
        ("requisito", 55), ("tipo", 12), ("ETIQUETA", 18), ("pagina", 8), ("fragmento_evidencia", 45),
        ("valor_encontrado", 18), ("comentario", 30)]
LABELS = '"COMPLIANT,NON_COMPLIANT,NOT_FOUND,AMBIGUOUS"'
HDR = PatternFill("solid", fgColor="1F4E79"); YEL = PatternFill("solid", fgColor="FFF2CC")

INSTR = [
    "INSTRUCCIONES DE ANOTACION - TenderVision AI",
    "",
    "1. Trabaja SOLA. No mires pairs_gold.csv, la matriz del prototipo ni la hoja de tu compañera hasta terminar.",
    "2. Hoja 'Comunes': la etiquetan las DOS (sirve para calcular el acuerdo, kappa). Empieza por aqui.",
    "3. Hoja 'Solo_tu': pares que solo tu etiquetas.",
    "4. Para cada fila: abre el archivo de la columna 'documento_a_revisar' (dentro de la carpeta del zip),",
    "   busca el requisito y elige la ETIQUETA en la lista desplegable (columna amarilla):",
    "   COMPLIANT      = la oferta declara la caracteristica o un valor que cumple (o la comision dice CUMPLE).",
    "   NON_COMPLIANT  = la oferta la contradice: valor fuera de rango (convierte unidades), 'no cuenta con', 'sin',",
    "                    o la comision dice NO CUMPLE mencionando ese requisito.",
    "   NOT_FOUND      = el documento no menciona la caracteristica.",
    "   AMBIGUOUS      = hay algo parecido pero no permite decidir (ambar vs amarillo, abrazadera vs roller,",
    "                    solo una parte cumple, evidencia contradictoria).",
    "5. En proformas con 'BIEN SOLICITADO' y 'BIEN OFERTADO', SOLO cuenta lo OFERTADO.",
    "6. Informes de comision: si dice 'Especificaciones tecnicas: SI CUMPLE', todos los requisitos tecnicos son COMPLIANT.",
    "   Si dice NO CUMPLE y lista excepciones, solo las excepciones son NON_COMPLIANT; lo demas, COMPLIANT.",
    "7. Opcional pero util: pagina, fragmento de evidencia y valor encontrado. Usa 'comentario' para dudas.",
    "8. Guarda el archivo como .xlsx (no lo conviertas a CSV) y envialo.",
    "",
    "Reglas completas con ejemplos: docs/protocolo_anotacion.md",
]


def sheet(wb, name, df):
    ws = wb.create_sheet(name)
    for j, (c, w) in enumerate(COLS, 1):
        cell = ws.cell(row=1, column=j, value=c)
        cell.font = Font(bold=True, color="FFFFFF"); cell.fill = HDR
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[cell.column_letter].width = w
    for i, r in enumerate(df.itertuples(), 2):
        vals = [r.pair_id, r.expediente, r.offer_id, docs.get(r.offer_id, ""), r.item, r.texto, r.type, "", "", "", "", ""]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=i, column=8).fill = YEL
    dv = DataValidation(type="list", formula1=LABELS, allow_blank=True, showErrorMessage=True,
                        errorTitle="Etiqueta no valida", error="Elige una opcion de la lista")
    ws.add_data_validation(dv); dv.add(f"H2:H{len(df) + 1}")
    ws.freeze_panes = "B2"; ws.auto_filter.ref = f"A1:L{len(df) + 1}"


for who, mine in assign.items():
    wb = Workbook(); ws = wb.active; ws.title = "Instrucciones"
    for i, line in enumerate(INSTR, 1):
        ws.cell(row=i, column=1, value=line).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
    ws.column_dimensions["A"].width = 120
    sheet(wb, "Comunes", common.sample(frac=1, random_state=11 if "1" in who else 22))
    sheet(wb, "Solo_tu", mine)
    wb.save(P / f"anotacion_{who}.xlsx")
    print(who, "comunes:", len(common), "solo_tu:", len(mine))
