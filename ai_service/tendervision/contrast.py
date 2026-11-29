"""Conjunto de contraste (stress test) SINTETICO.

Se generan variantes controladas de evidencia real (descripciones ofertadas por Fresenius en
SIE-HGSF-2025-058) y fichas tecnicas sinteticas de monitores, modificando un solo atributo:
  - equivalencia de unidades (debe seguir cumpliendo)
  - violacion del valor (misma unidad y otra unidad)
  - valores en el limite
  - negacion explicita, inversion de polaridad sin negacion ("con DEHP") y omision
La etiqueta se conoce por construccion. Se reporta SEPARADO del piloto real: mide robustez del
razonamiento numerico/normalizacion, no desempeno en expedientes reales.
"""

FRES_DOC = "45038049"

# (req_id, texto_original_a_reemplazar, reemplazo, etiqueta, categoria)
CONSUMABLE_VARIANTS = [
    ("H1-04", "tubuladura de 250cm", "tubuladura de 2500 mm", "COMPLIANT", "unidad_equivalente"),
    ("H1-04", "tubuladura de 250cm", "tubuladura de 2.5 m", "COMPLIANT", "unidad_equivalente"),
    ("H1-04", "tubuladura de 250cm", "tubuladura de 300cm", "NON_COMPLIANT", "violacion_valor"),
    ("H1-04", "tubuladura de 250cm", "tubuladura de 3000 mm", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H1-04", "tubuladura de 250cm", "tubuladura de 200cm", "NON_COMPLIANT", "violacion_valor"),
    ("H1-01", "de 1500ml", "de 1.5 L", "COMPLIANT", "unidad_equivalente"),
    ("H1-01", "de 1500ml", "de 2000ml", "NON_COMPLIANT", "violacion_valor"),
    ("H1-01", "de 1500ml", "de 2 L", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H2-05", "285cm longitud", "2850 mm longitud", "COMPLIANT", "unidad_equivalente"),
    ("H2-05", "285cm longitud", "2.85 m longitud", "COMPLIANT", "unidad_equivalente"),
    ("H2-05", "285cm longitud", "380cm longitud", "NON_COMPLIANT", "violacion_valor"),
    ("H2-05", "285cm longitud", "3800 mm longitud", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H2-05", "285cm longitud", "350cm longitud", "COMPLIANT", "limite"),
    ("H2-06", "silicona de 10cm", "silicona de 100 mm", "COMPLIANT", "unidad_equivalente"),
    ("H2-06", "silicona de 10cm", "silicona de 12cm", "NON_COMPLIANT", "violacion_valor"),
    ("H2-06", "silicona de 10cm", "silicona de 120 mm", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H2-06", "silicona de 10cm", "silicona de 0.1 m", "COMPLIANT", "unidad_equivalente"),
    ("H4-04", "bureta de 150ml", "bureta de 0.15 L", "COMPLIANT", "unidad_equivalente"),
    ("H4-04", "bureta de 150ml", "bureta de 200ml", "NON_COMPLIANT", "violacion_valor"),
    ("H4-04", "bureta de 150ml", "bureta de 60 ml", "NON_COMPLIANT", "violacion_valor"),
    ("H4-07", "300cm longitud", "3 m longitud", "COMPLIANT", "unidad_equivalente"),
    ("H4-07", "300cm longitud", "320cm longitud", "NON_COMPLIANT", "violacion_valor"),
    ("H4-07", "300cm longitud", "3200 mm longitud", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H5-05", "290cm longitud", "2.9 m longitud", "COMPLIANT", "unidad_equivalente"),
    ("H5-05", "290cm longitud", "295cm longitud", "NON_COMPLIANT", "limite"),
    ("H5-05", "290cm longitud", "2950 mm longitud", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("H5-07", "200 micras", "200 µm", "COMPLIANT", "unidad_equivalente"),
    ("H5-07", "200 micras", "170 micras", "NON_COMPLIANT", "violacion_valor"),
    ("H2-09", "regulador de flujo roller", "sin regulador de flujo", "NON_COMPLIANT", "negacion"),
    ("H2-09", "regulador de flujo roller, ", "", "NOT_FOUND", "omision"),
    ("H4-09", "regulador de flujo roller", "no incluye regulador de flujo roller", "NON_COMPLIANT", "negacion"),
    ("H2-10", "protector de espiga clip de seguridad", "protector de espiga sin clip de seguridad", "NON_COMPLIANT", "negacion"),
    ("H2-11", "inyector lateral en Y libre de agujas", "no cuenta con inyector lateral en Y", "NON_COMPLIANT", "negacion"),
    ("H2-11", "inyector lateral en Y libre de agujas, ", "", "NOT_FOUND", "omision"),
    ("H2-02", "libre de DEHP", "con DEHP", "NON_COMPLIANT", "polaridad_sin_negacion"),
    ("H4-03", "libre de látex", "contiene látex", "NON_COMPLIANT", "polaridad_sin_negacion"),
    ("H2-12", "estéril", "no estéril", "NON_COMPLIANT", "negacion"),
]

# fichas tecnicas sinteticas de monitor: (req_id, texto, etiqueta, categoria)
MONITOR_VARIANTS = [
    ("M35", "Bateria de litio recargable con autonomia de 150 min.", "NON_COMPLIANT", "unidad_trampa"),
    ("M35", "Bateria de litio recargable con autonomia de 240 minutos.", "NON_COMPLIANT", "unidad_trampa"),
    ("M35", "Bateria de litio recargable con autonomia de 420 min.", "COMPLIANT", "unidad_equivalente"),
    ("M35", "Bateria de litio recargable con autonomia de 7,5 horas.", "COMPLIANT", "decimal_coma"),
    ("M35", "Bateria de litio recargable con autonomia de 6 h.", "NON_COMPLIANT", "violacion_valor"),
    ("M35", "Bateria de litio recargable con autonomia de 8 hrs.", "COMPLIANT", "unidad_equivalente"),
    ("M35", "Bateria de litio recargable con autonomia de cuatro horas.", "NON_COMPLIANT", "numero_en_palabras"),
    ("M35", "Bateria de litio recargable con autonomia de siete (7) horas.", "COMPLIANT", "numero_en_palabras"),
    ("M01", 'Pantalla LED color de 12".', "COMPLIANT", "limite"),
    ("M01", 'Pantalla LED color de 15".', "NON_COMPLIANT", "violacion_valor"),
    ("M01", "Pantalla LED color de 10.4 pulgadas.", "COMPLIANT", "unidad_equivalente"),
    ("M01", "Pantalla LED color de 8 pulgadas.", "NON_COMPLIANT", "violacion_valor"),
    ("M01", 'Pantalla LED color de 12,1".', "NON_COMPLIANT", "limite"),
    ("M15", "Rango de frecuencia cardiaca: 15 a 300 bpm.", "COMPLIANT", "rango"),
    ("M15", "Rango de frecuencia cardiaca: 20 - 250 lpm.", "NON_COMPLIANT", "rango"),
    ("M15", "Rango de frecuencia cardiaca: 15-350 bpm.", "COMPLIANT", "rango"),
    ("M15", "Rango de frecuencia cardiaca: 30 a 300 bpm.", "NON_COMPLIANT", "rango"),
    ("M28", "SpO2 con precision de +/- 2% (70-100%).", "COMPLIANT", "tolerancia"),
    ("M28", "SpO2 con precision de +/- 3% (70-100%).", "NON_COMPLIANT", "tolerancia"),
    ("M33", "Temperatura de doble canal, precision +/- 0.1 ºC.", "COMPLIANT", "tolerancia"),
    ("M33", "Temperatura de doble canal, precision +/- 0.2 ºC.", "NON_COMPLIANT", "tolerancia"),
    ("M47", "Garantia tecnica de 24 meses.", "COMPLIANT", "limite"),
    ("M47", "Garantia tecnica de 2 años.", "COMPLIANT", "unidad_equivalente"),
    ("M47", "Garantia tecnica de 12 meses.", "NON_COMPLIANT", "violacion_valor"),
    ("M47", "Garantia tecnica de 1 año.", "NON_COMPLIANT", "violacion_otra_unidad"),
    ("M50", "Disponibilidad de repuestos por 10 años.", "COMPLIANT", "violacion_valor"),
    ("M50", "Disponibilidad de repuestos por 5 años.", "NON_COMPLIANT", "violacion_valor"),
    ("M50", "Disponibilidad de repuestos por 72 meses.", "COMPLIANT", "unidad_equivalente"),
    ("M14", "Velocidad de ECG seleccionable: 6.25, 12.5, 25 y 50 mm/s.", "COMPLIANT", "conjunto"),
    ("M14", "Velocidad de ECG seleccionable: 12.5, 25 y 50 mm/s.", "NON_COMPLIANT", "conjunto"),
    ("M12", "Seleccion de ganancia ECG: x0.125, x0.25, x0.5, x1, x2, auto.", "COMPLIANT", "conjunto"),
    ("M12", "Seleccion de ganancia ECG: x0.25, x0.5, x1, x2.", "NON_COMPLIANT", "conjunto"),
    ("M04", "Conectividad: Wi-Fi integrado.", "NOT_FOUND", "omision"),
    ("M04", "Conectividad Wi-Fi integrada, sin puerto LAN.", "NON_COMPLIANT", "negacion"),
    ("M20", "No cuenta con alarma de apnea.", "NON_COMPLIANT", "negacion"),
    ("M20", "Alarma de apnea configurable.", "COMPLIANT", "mencion"),
]


def build(req_df, fres_chunks):
    """Devuelve (extra_chunks, pairs_df) del conjunto de contraste."""
    import pandas as pd
    rmap = req_df.set_index("req_id").to_dict("index")
    base = {c["item"]: c for c in fres_chunks if c.get("sub_role") == "OFERTADO"}
    chunks, pairs = [], []
    n = 0
    for rid, old, new, lab, cat in CONSUMABLE_VARIANTS:
        item = rmap[rid]["item"]
        src = base[item]
        assert old in src["text"], (rid, old)
        n += 1
        oid = f"CS-{n:03d}"
        txt = src["text"].replace(old, new, 1)
        chunks.append(dict(src, offer_id=oid, supplier="SINTETICO", doc_id=f"CS{n:03d}", chunk_id=f"CS|{n:03d}",
                           text=txt, block=f"CS{n:03d}"))
        pairs.append(dict(pair_id=f"CS{n:03d}", expediente="CONTRASTE", req_id=rid, item=item, offer_id=oid,
                          label=lab, evidence_type="SINTETICO", evidence_doc=f"CS{n:03d}", evidence_snippet="",
                          categoria=cat, texto_variante=new or f"[omitido: {old}]"))
    for rid, txt, lab, cat in MONITOR_VARIANTS:
        n += 1
        oid = f"CS-{n:03d}"
        chunks.append(dict(expediente="SIE-MIMG-057-2022", familia="Monitor", doc_id=f"CS{n:03d}", file="sintetico",
                           role="FICHA_TECNICA", offer_id=oid, supplier="SINTETICO", page=1, kind="paragraph",
                           text=txt, sub_role=None, block=None, chunk_id=f"CS|{n:03d}", item="Monitor"))
        pairs.append(dict(pair_id=f"CS{n:03d}", expediente="CONTRASTE", req_id=rid, item="Monitor", offer_id=oid,
                          label=lab, evidence_type="SINTETICO", evidence_doc=f"CS{n:03d}", evidence_snippet="",
                          categoria=cat, texto_variante=txt))
    return chunks, pd.DataFrame(pairs)
