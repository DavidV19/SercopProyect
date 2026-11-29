"""Construye el ground truth del piloto TenderVision AI (pre-anotacion A).

IMPORTANTE (metodologia):
- Esta anotacion se elaboro leyendo directamente los documentos fuente
  (pliegos, especificaciones tecnicas, informes de comision y proformas),
  ANTES de ejecutar el framework y sin mirar sus predicciones.
- Las etiquetas de los expedientes de monitores provienen de la decision
  documentada de la comision evaluadora (dictamen explicito, global o
  implicito por lista de excepciones).
- Las etiquetas de las proformas provienen de comparar el texto ofertado con
  el requisito atomico.
- Es una PRE-ANOTACION: debe ser revisada de forma independiente por las dos
  evaluadoras del proyecto (protocolo en docs/protocolo_anotacion.md) y luego
  calcularse Cohen's kappa con scripts/kappa.py.

Salidas:
  data/annotations/requirements_gold.csv
  data/annotations/pairs_gold.csv
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "annotations"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. REQUISITOS ATOMICOS
# campos: req_id, item, seccion, texto, feature, type, operator, value, unit
# operator: ge | le | range_within | range_includes | contains_all | required
#           | absent (requisito negativo, p.ej. "sin puerto de inyeccion")
# ---------------------------------------------------------------------------
MIMG = "SIE-MIMG-057-2022"
MIMG_DOC = "28289957"
mimg_reqs = [
    ("M01", "Monitor", "Caracteristicas", 'PANTALLA 10" A 12" LED COLOR', "pantalla_tamano", "Numeric", "range_within", "10;12", "in"),
    ("M02", "Monitor", "Caracteristicas", 'PANTALLA 10" A 12" LED COLOR', "pantalla_tipo", "Categorical", "contains_all", "led;color", ""),
    ("M03", "Monitor", "Caracteristicas", "QUE PUEDA SER UTILIZADOS EN PACIENTES ADULTO, PEDIATRICO Y NEONATAL", "tipo_paciente", "Categorical", "contains_all", "adulto;pediatrico;neonatal", ""),
    ("M04", "Monitor", "Caracteristicas", "DEBE TENER TECNOLOGIA LAN, WI-FI INCORPORADO", "conectividad_lan", "Functional", "required", "", ""),
    ("M05", "Monitor", "Caracteristicas", "DEBE TENER TECNOLOGIA LAN, WI-FI INCORPORADO", "conectividad_wifi", "Functional", "required", "", ""),
    ("M06", "Monitor", "ECG", "ECG DETECCION AUTOMATICA CON CABLE DE 3 O 5 LEADS", "ecg_cable_leads", "Categorical", "contains_all", "3;5", "leads"),
    ("M07", "Monitor", "ECG", "CON PROTECCION DESCARGAS ELECTRO QUIRURGICAS", "ecg_proteccion_electrobisturi", "Functional", "required", "", ""),
    ("M08", "Monitor", "ECG", "CON PROTECCION ... Y DESFIBRINACION", "ecg_proteccion_desfibrilacion", "Functional", "required", "", ""),
    ("M09", "Monitor", "ECG", "PERMITIR REALIZAR AUTOMATICAMENTE EL ANALISIS DEL SEGMENTO ST", "ecg_analisis_st", "Functional", "required", "", ""),
    ("M10", "Monitor", "ECG", "DETECCION DE ARRITMIA PROGRAMABLE (BRADICARDIA, TAQUICARDIA, ASISTOLE, IRREGULARES Y SKIPPED BEAT)", "ecg_arritmias", "Functional", "contains_all", "bradicardia;taquicardia;asistole;irregular;skipped beat", ""),
    ("M11", "Monitor", "ECG", "SELECCION DE LEADS 3 LEADS (I, II, III) 5 LEADS (I, II, III, AVR, AVL, AVF, V1)", "ecg_derivaciones", "Categorical", "contains_all", "i;ii;iii;avr;avl;avf;v1", ""),
    ("M12", "Monitor", "ECG", "SELECCION DE GANANCIA X0.125; X0.25: X0.5; X1; X2", "ecg_ganancia", "Numeric", "contains_all", "0.125;0.25;0.5;1;2", "x"),
    ("M13", "Monitor", "ECG", "SELECCION DE GANANCIA ... AUTO", "ecg_ganancia_auto", "Functional", "required", "", ""),
    ("M14", "Monitor", "ECG", "SELECCION VELOCIDAD 6.25 MM/S; 12.5 MM/S; 25 MM/S, 50 MM/S", "ecg_velocidad_barrido", "Numeric", "contains_all", "6.25;12.5;25;50", "mm/s"),
    ("M15", "Monitor", "ECG", "RANGO FREC. CARDIACA AL MENOS DE 15 A 300 BPM", "fc_rango", "Numeric", "range_includes", "15;300", "bpm"),
    ("M16", "Monitor", "ECG", "ALARMAS AUDIBLES Y VISUALES", "alarmas_audiovisuales", "Functional", "required", "", ""),
    ("M17", "Monitor", "Respiracion", "METODO IMPEDANCIA TRANSTORAXICA", "resp_metodo", "Categorical", "contains_all", "impedancia", ""),
    ("M18", "Monitor", "Respiracion", "RANGO DE MEDIDA 0- 120 RESP/MIN EN ADULTO", "resp_rango_adulto", "Numeric", "range_includes", "0;120", "rpm"),
    ("M19", "Monitor", "Respiracion", "0 - 150 RPM NEONATOS Y PEDIATRICOS", "resp_rango_neonatal", "Numeric", "range_includes", "0;150", "rpm"),
    ("M20", "Monitor", "Respiracion", "DEBE TENER ALARMA DE APNEA", "resp_alarma_apnea", "Functional", "required", "", ""),
    ("M21", "Monitor", "Respiracion", "VELOCIDAD DE BARRIDO 6.25 MM/S; 12.5 MM/S; 25 MM/S, 50 MM/S", "resp_velocidad_barrido", "Numeric", "contains_all", "6.25;12.5;25;50", "mm/s"),
    ("M22", "Monitor", "PANI", "METODO OSCILOMETRICO", "pani_metodo", "Categorical", "contains_all", "oscilometrico", ""),
    ("M23", "Monitor", "PANI", "DEBE MOSTRAR EN PANTALLA LAS PRESIONES (SISTOLICA, DIASTOLICA Y MEDIA)", "pani_presiones", "Functional", "contains_all", "sistolica;diastolica;media", ""),
    ("M24", "Monitor", "PANI", "ALARMAS SISTOLICA / DIASTOLICA / MEDIA PROGRAMABLES", "pani_alarmas", "Functional", "required", "", ""),
    ("M25", "Monitor", "PANI", "PRESICION +/- 3 LMP O 3 % CUAL SEA MAYOR", "pani_precision", "Numeric", "le", "3", "mmhg"),
    ("M26", "Monitor", "SpO2", "RANGO DE MEDIDA 0 - 100%", "spo2_rango", "Numeric", "range_includes", "0;100", "%"),
    ("M27", "Monitor", "SpO2", "MUESTRAR EN PANTALLA EL PULSO Y LA ONDA PLESTIMOGRAFICA Y SUS VALORES DE SPO2", "spo2_pletismografia", "Functional", "required", "", ""),
    ("M28", "Monitor", "SpO2", "PRESICION 100 A 70% (+/-2 DIGITOS)", "spo2_precision", "Numeric", "le", "2", "%"),
    ("M29", "Monitor", "SpO2", "RANGO DE ALARMA 0 - 100%", "spo2_rango_alarma", "Numeric", "range_includes", "0;100", "%"),
    ("M30", "Monitor", "SpO2", "FRECUENCIA DE PULSO AL MENOS 25 - 250 BPM", "pulso_rango", "Numeric", "range_includes", "25;250", "bpm"),
    ("M31", "Monitor", "Temperatura", "TEMPERATURA DOBLE CANAL T1 / T2", "temp_canales", "Numeric", "ge", "2", "canales"),
    ("M32", "Monitor", "Temperatura", "RANGO DE MEDIDA 0 - 50 C", "temp_rango", "Numeric", "range_includes", "0;50", "c"),
    ("M33", "Monitor", "Temperatura", "PRESICION (+/- 0.1 C)", "temp_precision", "Numeric", "le", "0.1", "c"),
    ("M34", "Monitor", "Temperatura", "ALARMAS 0 - 50 C", "temp_rango_alarma", "Numeric", "range_includes", "0;50", "c"),
    ("M35", "Monitor", "Bateria", "BATERIA RECARGABLE: CON CAPACIDAD DE FUNCIONAR AL MENOS 7 HORAS", "bateria_autonomia", "Numeric", "ge", "7", "h"),
    ("M36", "Monitor", "Accesorios", "1 CABLE DE ECG 3/5 LEADS", "acc_cable_ecg", "Categorical", "required", "", ""),
    ("M37", "Monitor", "Accesorios", "1 MANGUERA PARA PANI", "acc_manguera_pani", "Categorical", "required", "", ""),
    ("M38", "Monitor", "Accesorios", "1 BRAZALETE REUTILIZABLE ADULTO", "acc_brazalete_adulto", "Categorical", "required", "", ""),
    ("M39", "Monitor", "Accesorios", "1 BRAZALETE REUTILIZABLE ADULTO GRANDE", "acc_brazalete_adulto_grande", "Categorical", "required", "", ""),
    ("M40", "Monitor", "Accesorios", "1 CABLE EXTENSOR SPO2", "acc_extensor_spo2", "Categorical", "required", "", ""),
    ("M41", "Monitor", "Accesorios", "1 SENSOR DE OXIMETRIA ADULTO REUTILIZABLE", "acc_sensor_spo2", "Categorical", "required", "", ""),
    ("M42", "Monitor", "Accesorios", "1 SENSOR DE TEMPERATURA PIEL REUTILIZABLE", "acc_sensor_temp", "Categorical", "required", "", ""),
    ("M43", "Monitor", "Accesorios", "1 BATERIA LITTIUM", "acc_bateria_litio", "Categorical", "required", "", ""),
    ("M44", "Monitor", "Accesorios", "1 BRAZO DE PARED CON CANASTILLA", "acc_brazo_pared", "Categorical", "required", "", ""),
    ("M45", "Monitor", "Accesorios", "MANUAL DE OPERACION", "acc_manual", "Documentary", "required", "", ""),
    ("M46", "Monitor", "Accesorios", "INSTALACION SIN COSTO EN LOS HOSPITALES DESIGNADOS", "instalacion_sin_costo", "Documentary", "required", "", ""),
    ("M47", "Monitor", "Garantia", "GARANTIA TECNICA 24 MESES A PARTIR DE LA ENTREGA RECEPCION", "garantia_tecnica", "Numeric", "ge", "24", "meses"),
    ("M48", "Monitor", "Garantia", "MANTENIMIENTO PREVENTIVO CUATRIMESTRAL ... SIN COSTO", "mantenimiento_preventivo", "Documentary", "required", "", ""),
    ("M49", "Monitor", "Garantia", "MANTENIMIENTO CORRECTIVO ... REPUESTOS, PARTES, Y PIEZAS INCLUIDAS", "mantenimiento_correctivo", "Documentary", "required", "", ""),
    ("M50", "Monitor", "Garantia", "GARANTIZAR LA DISPONIBILIDAD DE REPUESTOS AL MENOS POR 6 ANOS", "repuestos_disponibilidad", "Numeric", "ge", "6", "anios"),
    ("M51", "Monitor", "Certificaciones", "EL EQUIPO DEBE DE SER APROBADO POR LA FDA O CE", "cert_fda_ce", "Documentary", "required", "", ""),
    ("M52", "Monitor", "Certificaciones", "CERTIFICACION CE, ISO 13485 O EQUIVALENTE O SUPERIOR", "cert_iso13485", "Documentary", "required", "", ""),
    ("M53", "Monitor", "Otros parametros", "SE DEBERA PRESENTAR EL PERMISO DE FUNCIONAMIENTO VIGENTE", "permiso_funcionamiento", "Documentary", "required", "", ""),
    ("M54", "Monitor", "Otros parametros", "COPIA CERTIFICADA ... DE SER DISTRIBUIDOR AUTORIZADO", "distribuidor_autorizado", "Documentary", "required", "", ""),
]

HGSF = "SIE-HGSF-2025-058"
HGSF_DOC = "45038321"
# items: 1 bolsa nutricion enteral, 2 equipo infusion 250-350, 3 fotosensible,
#        4 microgotero, 5 transfusion, B bombas (apoyo tecnologico)
def item_reqs(prefix, item, specs):
    out = []
    for i, s in enumerate(specs, 1):
        out.append((f"{prefix}{i:02d}", item, "Especificacion item") + s)
    return out

hgsf_reqs = []
hgsf_reqs += item_reqs("H1-", "1-Bolsa nutricion enteral", [
    ("Bolsa de 1000 ml - 1500 ml", "capacidad_bolsa", "Numeric", "range_within", "1000;1500", "ml"),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("linea total de infusion de 225 cm a 250 cm", "longitud_linea", "Numeric", "range_within", "225;250", "cm"),
    ("de PVC grado medico", "material", "Categorical", "contains_all", "pvc", ""),
    ("con tapa en extremo superior distal", "tapa_distal", "Categorical", "required", "", ""),
    ("con camara cuentagotas transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("regulador de flujo roller", "regulador_roller", "Categorical", "required", "", ""),
    ("con segmento de silicon de 8 a 9 cm", "segmento_silicona", "Numeric", "range_within", "8;9", "cm"),
    ("clip de seguridad para bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("puerto de inyeccion libre de aguja", "puerto_sin_aguja", "Categorical", "required", "", ""),
    ("conector adaptable a la sonda para alimentacion enteral", "conector_enteral", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgsf_reqs += item_reqs("H2-", "2-Equipo infusion 250-350 cm", [
    ("Poliuretano o PVC grado medico", "material", "Categorical", "contains_any", "poliuretano;pvc", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("transparente", "linea_transparente", "Categorical", "required", "", ""),
    ("linea de 250 cm - 350 cm", "longitud_linea", "Numeric", "range_within", "250;350", "cm"),
    ("segmento de bombeo de silicona de 8 a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("camara de entrada de aire con filtro antibacterial y tapa", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("camara cuentagotas, transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("regulador de flujo", "regulador_flujo", "Categorical", "required", "", ""),
    ("clip de seguridad para la bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("inyector lateral en Y con conector Luer Lock", "inyector_y_luer", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgsf_reqs += item_reqs("H3-", "3-Equipo infusion fotosensible", [
    ("Poliuretano", "material", "Categorical", "contains_all", "poliuretano", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("de color ambar", "color_ambar", "Categorical", "required", "", ""),
    ("linea de 250 cm - 350 cm", "longitud_linea", "Numeric", "range_within", "250;350", "cm"),
    ("segmento de bombeo de silicona de 8 cm a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("camara de entrada de aire con filtro antibacterial y tapa", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("camara cuentagotas, transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("regulador de flujo", "regulador_flujo", "Categorical", "required", "", ""),
    ("clip de seguridad para la bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("sin puerto de inyeccion", "sin_puerto_inyeccion", "Categorical", "absent", "", ""),
    ("conector Luer Lock", "conector_luer", "Categorical", "required", "", ""),
    ("funda fotosensible para cubrir la solucion", "funda_fotosensible", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgsf_reqs += item_reqs("H4-", "4-Equipo microgotero", [
    ("Poliuretano o PVC grado medico", "material", "Categorical", "contains_any", "poliuretano;pvc", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("con bureta de 100 ml a 150 ml", "capacidad_bureta", "Numeric", "range_within", "100;150", "ml"),
    ("camara entrada de aire con filtro", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("cuentagotas transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("linea de 250 a 300 cm de largo", "longitud_linea", "Numeric", "range_within", "250;300", "cm"),
    ("con segmento de silicon de 8 a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("regulador de flujo roller", "regulador_roller", "Categorical", "required", "", ""),
    ("clip de seguridad para bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("inyector lateral en Y con conector Luer- Lock", "inyector_y_luer", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgsf_reqs += item_reqs("H5-", "5-Equipo transfusion sanguinea", [
    ("Poliuretano o PVC grado medico", "material", "Categorical", "contains_any", "poliuretano;pvc", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("transparente", "linea_transparente", "Categorical", "required", "", ""),
    ("linea total de infusion 270 cm (+/- 20 cm)", "longitud_linea", "Numeric", "range_within", "250;290", "cm"),
    ("entrada de aire con filtro antibacteriano y tapa", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("filtro de sangre de 200 micras", "filtro_sangre", "Numeric", "range_within", "200;200", "um"),
    ("abrazadera de seguridad", "abrazadera_seguridad", "Categorical", "required", "", ""),
    ("regulador de flujo roller", "regulador_roller", "Categorical", "required", "", ""),
    ("con segmento de bombeo de silicona", "segmento_silicona_presente", "Categorical", "required", "", ""),
    ("clip de seguridad para bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("conector Luer Lock", "conector_luer", "Categorical", "required", "", ""),
    ("linea de extencion", "linea_extension", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgsf_reqs += item_reqs("HB-", "B-Bombas (apoyo tecnologico)", [
    ("EQUIPO MINIMO: 250 bombas de infusion volumetrica", "bombas_cantidad", "Numeric", "ge", "250", "unidades"),
    ("con 20 torres de monitoreo", "torres_cantidad", "Numeric", "ge", "20", "unidades"),
    ("5 perfusores para la administracion de medicacion", "perfusores_cantidad", "Numeric", "ge", "5", "unidades"),
    ("26 cables cuatro en uno", "cables_4en1_cantidad", "Numeric", "ge", "26", "unidades"),
    ("28 porta sueros con 4 o 5 garruchas y 5 patas", "portasueros_cantidad", "Numeric", "ge", "28", "unidades"),
    ("El equipo estara operativo 24 horas al dia", "operativo_24h", "Functional", "required", "", ""),
    ("mantenimiento preventivo de acuerdo al fabricante", "mantenimiento_preventivo", "Documentary", "required", "", ""),
    ("En caso de parada total la respuesta debera ser en menos de 4 horas", "tiempo_respuesta", "Numeric", "le", "4", "h"),
    ("software flexible a programacion de lista de medicamentos", "biblioteca_farmacos", "Functional", "required", "", ""),
    ("deben realizar todas las terapias parenterales", "terapia_parenteral", "Functional", "required", "", ""),
    ("Deben realizar Terapias enterales", "terapia_enteral", "Functional", "required", "", ""),
    ("Flujos de infusion: >0,1ml/h hasta 2500ml/h", "flujo_rango", "Numeric", "range_includes", "0.1;2500", "ml/h"),
    ("Volumen a infundir: 1ml/h hasta 999ml/h", "volumen_rango", "Numeric", "range_includes", "1;999", "ml"),
    ("porcentaje de error +/-5%", "precision_flujo", "Numeric", "le", "5", "%"),
    ("Seleccion del tiempo para infundir volumen: 00:01 a 99:59h", "tiempo_infusion_rango", "Numeric", "range_includes", "0.0167;99.98", "h"),
    ("Alarmas audiovisuales con iconos", "alarmas_audiovisuales", "Functional", "required", "", ""),
    ("bloqueo de pantalla", "bloqueo_pantalla", "Functional", "required", "", ""),
    ("alarma de aire de precision: <=10 ul", "deteccion_aire", "Numeric", "le", "10", "ul"),
    ("alarma de presion de oclusion", "alarma_oclusion", "Functional", "required", "", ""),
    ("Otras: error de flujo; puerta (clavija) abierta, bateria baja", "alarmas_otras", "Functional", "contains_all", "error de flujo;puerta;bateria baja", ""),
    ("Funcion de standby", "standby", "Functional", "required", "", ""),
    ("Purgado manual o automatico", "purgado", "Functional", "required", "", ""),
    ("Oclusion de libre flujo al retirar el set", "anti_flujo_libre", "Functional", "required", "", ""),
    ("El registro de datos debe tener un minimo de 24 horas", "registro_datos", "Numeric", "ge", "24", "h"),
    ("La bateria de la bomba cargada debe durar como minimo quince (15) horas a una velocidad de 25ml/h", "bateria_autonomia", "Numeric", "ge", "15", "h"),
    ("Peso liviano que permita apilar hasta 16 bombas", "apilamiento", "Numeric", "ge", "16", "unidades"),
    ("Cada bomba ... debera disponer de cable de poder", "cable_poder", "Categorical", "required", "", ""),
    ("Asa de sujecion incorporada", "asa_sujecion", "Categorical", "required", "", ""),
])

HGNGC = "SIE-HGNGC-2023-144"
HGNGC_DOC = "36101926"
hgngc_reqs = []
hgngc_reqs += item_reqs("C1-", "1-Equipo infusion 250-300 cm", [
    ("Poliuretano o PVC grado medico", "material", "Categorical", "contains_any", "poliuretano;pvc", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("transparente", "linea_transparente", "Categorical", "required", "", ""),
    ("linea de 250 cm - 350 cm (titulo del item: 250 cm a 300 cm)", "longitud_linea", "Numeric", "range_within", "250;350", "cm"),
    ("segmento de bombeo de silicona de 8 a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("camara de entrada de aire con filtro antibacterial y tapa", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("camara cuentagotas, transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("regulador de flujo", "regulador_flujo", "Categorical", "required", "", ""),
    ("clip de seguridad para la bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("inyector lateral en Y", "inyector_y_luer", "Categorical", "required", "", ""),
    ("conector Luer Lock", "conector_luer", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgngc_reqs += item_reqs("C2-", "2-Equipo infusion fotosensible", [
    ("Poliuretano", "material", "Categorical", "contains_all", "poliuretano", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("de color ambar", "color_ambar", "Categorical", "required", "", ""),
    ("linea de 250 cm - 350 cm", "longitud_linea", "Numeric", "range_within", "250;350", "cm"),
    ("segmento de bombeo de silicona de 8 cm a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("camara de entrada de aire con filtro antibacterial y tapa", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("camara cuentagotas, transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("regulador de flujo", "regulador_flujo", "Categorical", "required", "", ""),
    ("clip de seguridad para la bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("sin puerto de inyeccion", "sin_puerto_inyeccion", "Categorical", "absent", "", ""),
    ("conector Luer Lock", "conector_luer", "Categorical", "required", "", ""),
    ("funda fotosensible para cubrir la solucion", "funda_fotosensible", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgngc_reqs += item_reqs("C3-", "3-Equipo microgotero", [
    ("PVC grado medico", "material", "Categorical", "contains_all", "pvc", ""),
    ("libre de DEHP", "libre_dehp", "Categorical", "required", "", ""),
    ("libre de latex", "libre_latex", "Categorical", "required", "", ""),
    ("con bureta de 100 ml a 150 ml", "capacidad_bureta", "Numeric", "range_within", "100;150", "ml"),
    ("camara entrada de aire con filtro", "entrada_aire_filtro", "Categorical", "required", "", ""),
    ("cuentagotas transparente", "camara_cuentagotas_transparente", "Categorical", "required", "", ""),
    ("linea de 250 a 300 cm de largo (titulo del item: 300 cm +/- 30 cm)", "longitud_linea", "Numeric", "range_within", "250;300", "cm"),
    ("con segmento de silicon de 8 a 10 cm", "segmento_silicona", "Numeric", "range_within", "8;10", "cm"),
    ("regulador de flujo roller", "regulador_roller", "Categorical", "required", "", ""),
    ("clip de seguridad para bomba", "clip_seguridad", "Categorical", "required", "", ""),
    ("inyector lateral en Y", "inyector_y_luer", "Categorical", "required", "", ""),
    ("esteril", "esteril", "Categorical", "required", "", ""),
    ("descartable", "descartable", "Categorical", "required", "", ""),
])
hgngc_reqs += item_reqs("CB-", "B-Bombas (apoyo tecnologico)", [
    ("aparatos volumetricos con tecnologia de infusion peristaltica autoadaptable", "tecnologia_peristaltica", "Categorical", "required", "", ""),
    ("sistema de conexion entre si ... alimentados con un (1) solo cable", "conexion_un_cable", "Functional", "required", "", ""),
    ("periodo de duracion de bateria 6 horas +/- 2, a 100 - 150ml/h", "bateria_autonomia", "Numeric", "ge", "4", "h"),
    ("un rango de flujo de 0.1-2000 ml/h", "flujo_rango", "Numeric", "range_includes", "0.1;2000", "ml/h"),
    ("Las bombas deben estar operativas en el momento de la entrega", "operativo_entrega", "Functional", "required", "", ""),
    ("Dotacion de un equipo back up en caso de dano o averias", "equipo_backup", "Documentary", "required", "", ""),
    ("Soporte tecnico 24 horas, los 7 dias de la semana, 365 dias del ano", "soporte_24_7", "Documentary", "required", "", ""),
])

req_rows = []
for exp, doc, lst, fam in [(MIMG, MIMG_DOC, mimg_reqs, "Monitor"),
                           (HGSF, HGSF_DOC, hgsf_reqs, "Bomba de infusion"),
                           (HGNGC, HGNGC_DOC, hgngc_reqs, "Bomba de infusion")]:
    for r in lst:
        req_id, item, sec, text, feat, typ, op, val, unit = r
        req_rows.append(dict(req_id=req_id, expediente=exp, familia=fam, item=item,
                             seccion=sec, texto=text, feature=feat, type=typ,
                             operator=op, value=val, unit=unit, source_doc=doc))

# ---------------------------------------------------------------------------
# 2. PARES REQUISITO-OFERTA (ground truth de cumplimiento)
# label: COMPLIANT | NON_COMPLIANT | NOT_FOUND | AMBIGUOUS
# evidence_type: DIRECTA | COPIA_LITERAL | DICTAMEN_EXPLICITO | DICTAMEN_GLOBAL
#                | DICTAMEN_IMPLICITO | AUSENTE
# ---------------------------------------------------------------------------
pairs = []

def add(req_id, offer, label, ev_doc, snippet, ev_type, offered="", note=""):
    pairs.append(dict(req_id=req_id, offer_id=offer, label=label, evidence_doc=ev_doc,
                      evidence_snippet=snippet, evidence_type=ev_type,
                      offered_value=offered, note=note))

mimg_ids = [r[0] for r in mimg_reqs]
doc_reqs = {"M47": "Formulario de Garantia", "M48": "MANTENIMIENTO PREVENTIVO CUATRIMESTRAL",
            "M49": "MANTENIMIENTO CORRECTIVO", "M50": "provision de repuestos",
            "M53": "permiso de funcionamiento vigente", "M54": "distribuidor autorizado"}
biotop_nc = {
    "M12": ("NO CUENTA CON SELECCION DE GANANCIA DE EKG X 0.125", "sin x0.125"),
    "M14": ("NO CUENTA CON SELECCION DE VELOCIDAD DE EKG 6.25", "sin 6.25 mm/s"),
    "M21": ("NO CUENTA CON VELOCIDAD DE BARRIDO DE RESPIRACION DE 50 MM/S", "sin 50 mm/s"),
    "M35": ("BATERIA DE LITIO CON CAPACIDAD DE 90 MINUTOS", "90 min = 1.5 h"),
}
for rid in mimg_ids:
    # BIOTOP: la comision dictamina NO CUMPLE en especificaciones listando 4 excepciones
    if rid in biotop_nc:
        sn, off = biotop_nc[rid]
        add(rid, "MIMG-BIOTOP", "NON_COMPLIANT", "28643458", sn, "DICTAMEN_EXPLICITO", off,
            "Comision reporta incumplimiento explicito")
    elif rid in doc_reqs:
        add(rid, "MIMG-BIOTOP", "COMPLIANT", "28643458", doc_reqs[rid], "DICTAMEN_EXPLICITO", "SI CUMPLE")
    else:
        add(rid, "MIMG-BIOTOP", "COMPLIANT", "28643458", "Especificaciones Tecnicas", "DICTAMEN_IMPLICITO", "",
            "No figura entre las excepciones listadas por la comision")
    for offer, doc in [("MIMG-BIODEVICE", "28643451"), ("MIMG-KIMBERLY", "28547021")]:
        if rid in doc_reqs:
            if offer == "MIMG-KIMBERLY" and rid == "M53":
                add(rid, offer, "AMBIGUOUS", doc, "PERMISO DE FUNCIONAMIENTO VIGENTE HASTA EL", "DICTAMEN_EXPLICITO",
                    "permiso vencido 16/03/2022; ARCSA web vigente 03/06/2023",
                    "Evidencia contradictoria; la comision no registra CUMPLE/NO CUMPLE explicito")
            else:
                add(rid, offer, "COMPLIANT", doc, doc_reqs[rid], "DICTAMEN_EXPLICITO", "SI CUMPLE")
        else:
            add(rid, offer, "COMPLIANT", doc, "Especificaciones Tecnicas", "DICTAMEN_GLOBAL", "SI CUMPLE",
                "Dictamen global SI CUMPLE de especificaciones tecnicas")

# --- HGSF: tres proformas que reproducen literalmente la ET (consumibles)
literal_snip = {  # fragmento que debe localizarse (se busca dentro del item correcto)
    "capacidad_bolsa": "Bolsa de 1000 ml", "libre_dehp": "libre de DEHP", "libre_latex": "latex",
    "longitud_linea": "linea", "material": "grado medico", "tapa_distal": "tapa en extremo superior distal",
    "camara_cuentagotas_transparente": "cuentagotas", "regulador_roller": "regulador de flujo roller",
    "segmento_silicona": "segmento de", "clip_seguridad": "clip de seguridad",
    "puerto_sin_aguja": "puerto de inyeccion libre de aguja", "conector_enteral": "conector adaptable a la sonda",
    "esteril": "esteril", "descartable": "descartable", "linea_transparente": "transparente",
    "entrada_aire_filtro": "entrada de aire con filtro", "regulador_flujo": "regulador de flujo",
    "inyector_y_luer": "inyector lateral en Y", "color_ambar": "ambar", "sin_puerto_inyeccion": "sin puerto de inyeccion",
    "conector_luer": "Luer Lock", "funda_fotosensible": "funda fotosensible", "capacidad_bureta": "bureta de 100 ml a 150 ml",
    "filtro_sangre": "filtro de sangre de 200 micras", "abrazadera_seguridad": "abrazadera de seguridad",
    "segmento_silicona_presente": "segmento de bombeo de silicona", "linea_extension": "linea de extencion",
}
item_of = {r[0]: r[1] for r in hgsf_reqs}
feat_of = {r[0]: r[4] for r in hgsf_reqs}
for offer, doc in [("HGSF-GILSI", "45038035"), ("HGSF-EXPORTNEGOS", "45038040"), ("HGSF-PHARMAHISPANA", "45038043")]:
    for r in hgsf_reqs:
        rid = r[0]
        if rid.startswith("HB-"):
            add(rid, offer, "NOT_FOUND", "", "", "AUSENTE", "",
                "La proforma no describe las bombas del apoyo tecnologico")
        else:
            add(rid, offer, "COMPLIANT", doc, literal_snip[feat_of[rid]], "COPIA_LITERAL", "",
                "La proforma reproduce literalmente la especificacion solicitada")

# --- HGSF: proforma Fresenius con descripcion propia del bien OFERTADO
F = "HGSF-FRESENIUS"; FD = "45038049"
fres = {
    # item 1 bolsa nutricion enteral (Amika Pump Set Bag ENFit)
    "H1-01": ("COMPLIANT", "Bolsa EVA (Etilviniacetato) de 1500ml", "1500 ml"),
    "H1-02": ("COMPLIANT", "libre de latex y DEHP", "libre de DEHP"),
    "H1-03": ("COMPLIANT", "libre de latex y DEHP", "libre de latex"),
    "H1-04": ("COMPLIANT", "tubuladura de 250cm de longitud", "250 cm"),
    "H1-05": ("COMPLIANT", "tubo de PVC grado medico siliconizado", "PVC"),
    "H1-06": ("AMBIGUOUS", "con tapon y sujetador de bolsa", "tapon (no se indica posicion distal)"),
    "H1-07": ("COMPLIANT", "camara cuentagotas transparente", "transparente"),
    "H1-08": ("AMBIGUOUS", "abrazadera", "abrazadera (no se declara roller)"),
    "H1-09": ("NOT_FOUND", "", "no declara segmento de silicona"),
    "H1-10": ("NOT_FOUND", "", "no declara clip de seguridad"),
    "H1-11": ("AMBIGUOUS", "con puerto Luer Lock para medicacion", "puerto Luer Lock (no indica libre de aguja)"),
    "H1-12": ("COMPLIANT", "adaptador universal ENLock", "ENLock / ENFit"),
    "H1-13": ("COMPLIANT", "esteril", ""), "H1-14": ("COMPLIANT", "descartable", ""),
    # item 2 Infusion Set VL ST 02
    "H2-01": ("COMPLIANT", "tubuladura de PVC grado medico", "PVC"),
    "H2-02": ("COMPLIANT", "libre de DEHP", ""), "H2-03": ("COMPLIANT", "libre de latex", ""),
    "H2-04": ("AMBIGUOUS", "camara cuentagotas transparente", "solo la camara se declara transparente"),
    "H2-05": ("COMPLIANT", "de 285cm longitud", "285 cm"),
    "H2-06": ("COMPLIANT", "segmento de bombeo de silicona de 10cm", "10 cm"),
    "H2-07": ("COMPLIANT", "entrada de aire con filtro antibacteriano y tapa", ""),
    "H2-08": ("COMPLIANT", "camara cuentagotas transparente", ""),
    "H2-09": ("COMPLIANT", "regulador de flujo roller", ""),
    "H2-10": ("COMPLIANT", "clip de seguridad", ""),
    "H2-11": ("COMPLIANT", "inyector lateral en Y libre de agujas, conector Luer Lock", ""),
    "H2-12": ("COMPLIANT", "esteril", ""), "H2-13": ("COMPLIANT", "descartable", ""),
    # item 3 Linea Volumat Oncologia VL ON 90
    "H3-01": ("COMPLIANT", "Poliuretano fotosensible", "poliuretano / PUR"),
    "H3-02": ("COMPLIANT", "libre de latex y DEHP", ""), "H3-03": ("COMPLIANT", "libre de latex y DEHP", ""),
    "H3-04": ("AMBIGUOUS", "tubuladura de PUR amarillo", "amarillo (se solicita ambar)"),
    "H3-05": ("COMPLIANT", "de 285cm longitud", "285 cm"),
    "H3-06": ("COMPLIANT", "segmento de bombeo de silicona de 10cm", "10 cm"),
    "H3-07": ("COMPLIANT", "entrada de aire con filtro antibacteriano y tapa", ""),
    "H3-08": ("AMBIGUOUS", "camara cuentagotas fotoprotectora", "fotoprotectora (se solicita transparente)"),
    "H3-09": ("COMPLIANT", "regulador de flujo roller", ""),
    "H3-10": ("COMPLIANT", "clip de seguridad", ""),
    "H3-11": ("NOT_FOUND", "", "no se puede verificar la ausencia de puerto"),
    "H3-12": ("COMPLIANT", "conector Luer Lock macho", ""),
    "H3-13": ("NOT_FOUND", "", "no declara funda fotosensible"),
    "H3-14": ("COMPLIANT", "esteril", ""), "H3-15": ("COMPLIANT", "descartable", ""),
    # item 4 Infusion Set VL PA 92 (microgotero)
    "H4-01": ("COMPLIANT", "tubuladura de PVC grado medico", "PVC"),
    "H4-02": ("COMPLIANT", "libre de DEHP", ""), "H4-03": ("COMPLIANT", "libre de latex", ""),
    "H4-04": ("COMPLIANT", "bureta de 150ml graduada", "150 ml"),
    "H4-05": ("COMPLIANT", "entrada de aire con filtro antibacteriano y tapa", ""),
    "H4-06": ("COMPLIANT", "camara cuentagotas transparente", ""),
    "H4-07": ("COMPLIANT", "de 300cm longitud", "300 cm"),
    "H4-08": ("COMPLIANT", "segmento de bombeo de silicona de 10cm", "10 cm"),
    "H4-09": ("COMPLIANT", "regulador de flujo roller", ""),
    "H4-10": ("AMBIGUOUS", "clamp de seguridad antiflujo libre", "clamp antiflujo (no se declara clip para bomba)"),
    "H4-11": ("COMPLIANT", "acceso en Y sin aguja, conector Luer Lock macho giratorio", ""),
    "H4-12": ("COMPLIANT", "esteril", ""), "H4-13": ("COMPLIANT", "descartable", ""),
    # item 5 Linea VL TR22 200u (transfusion)
    "H5-01": ("COMPLIANT", "tubuladura de PVC grado medico", "PVC"),
    "H5-02": ("COMPLIANT", "libre de DEHP", ""), "H5-03": ("COMPLIANT", "libre de latex", ""),
    "H5-04": ("AMBIGUOUS", "camara cuentagotas transparente", "solo la camara se declara transparente"),
    "H5-05": ("COMPLIANT", "de 290cm longitud", "290 cm (limite superior 270+20)"),
    "H5-06": ("COMPLIANT", "entrada de aire con filtro antibacteriano y tapa", ""),
    "H5-07": ("COMPLIANT", "filtro para sangre de 200 micras", "200 um"),
    "H5-08": ("COMPLIANT", "abrazadera Robson", "abrazadera / clamp de seguridad"),
    "H5-09": ("COMPLIANT", "regulador de flujo roller", ""),
    "H5-10": ("COMPLIANT", "segmento de bombeo de silicona de 10cm", ""),
    "H5-11": ("COMPLIANT", "clip de seguridad", ""),
    "H5-12": ("COMPLIANT", "conector Luer Lock macho giratorio", ""),
    "H5-13": ("NOT_FOUND", "", "no declara linea de extension"),
    "H5-14": ("COMPLIANT", "esteril", ""), "H5-15": ("COMPLIANT", "descartable", ""),
}
for r in hgsf_reqs:
    rid = r[0]
    if rid.startswith("HB-"):
        add(rid, F, "NOT_FOUND", "", "", "AUSENTE", "", "La proforma no describe las bombas")
        continue
    lab, sn, off = fres[rid]
    add(rid, F, lab, FD if sn else "", sn, "DIRECTA" if sn else "AUSENTE", off)

# columna item para facilitar el chequeo de recuperacion
req_item = {r["req_id"]: r["item"] for r in req_rows}
req_exp = {r["req_id"]: r["expediente"] for r in req_rows}
for i, p in enumerate(pairs, 1):
    p["pair_id"] = f"P{i:04d}"
    p["expediente"] = req_exp[p["req_id"]]
    p["item"] = req_item[p["req_id"]]
    p["annotator"] = "A_preanotacion"
    p["validation_status"] = "PENDIENTE_VALIDACION_HUMANA"

def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

cols = ["pair_id", "expediente", "req_id", "item", "offer_id", "label", "evidence_type",
        "evidence_doc", "evidence_snippet", "offered_value", "note", "annotator", "validation_status"]
write(OUT / "requirements_gold.csv", req_rows)
write(OUT / "pairs_gold.csv", [{k: p[k] for k in cols} for p in pairs])

if __name__ == "__main__":
    from collections import Counter
    print("Requisitos:", len(req_rows), Counter(r["expediente"] for r in req_rows))
    print("Tipos:", Counter(r["type"] for r in req_rows))
    print("Pares:", len(pairs), Counter(p["label"] for p in pairs))
    print("Evidencia:", Counter(p["evidence_type"] for p in pairs))
