"""Requisitos de SIE-HGSVP-2026-06 a partir de las fichas tecnicas oficiales DNES/MSP
(columna SOLICITADO; filas numeradas = unidad atomica oficial). Fuente: ficha reproducida por
FIRST MEDICAL; el texto SOLICITADO es el mismo para todos los oferentes.
Salida: data/annotations/requirements_hgsvp.csv y pairs_hgsvp_template.csv (sin etiquetas)."""
import csv, glob, re, sys
from pathlib import Path
import pdfplumber
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tendervision.requirements import parse_ficha_requirement  # noqa: E402
from tendervision.textnorm import norm  # noqa: E402

RAW = ROOT / "data/raw/SIE-HGSVP-2026-06/FIRTS"
ITEMS = {1: ("1-Electrobisturi monopolar-bipolar", "ELE-01-R16"), 2: ("2-Lampara cielitica dos cupulas", "LAM-11-R13"),
         3: ("3-Mesa cirugia general", "MES-22-R14"), 4: ("4-Mesa cirugia traumatologia", "MES-76-R09")}
rows = []
for k, (item, code) in ITEMS.items():
    f = next(p for p in RAW.glob("*FICHA TECNICA COMPARATIVA*") if f"ITEM {k}" in p.name)
    atr, sec = "", ""
    with pdfplumber.open(f) as pdf:
        for pg in pdf.pages:
            for t in pg.extract_tables():
                for r in t:
                    c = [re.sub(r"\s+", " ", (x or "").replace("\n", " ")).strip() for x in r]
                    if not c or not c[0]:
                        continue
                    if not c[0].isdigit():
                        if len(c) > 1 and not any(c[1:]) and not re.search(r"MARCA|MODELO|PROCEDENCIA|ITEM", c[0]):
                            sec = c[0]
                        continue
                    if len(c) < 3 or not c[2]:
                        continue
                    if c[1]:
                        atr = c[1]
                    typ, op, val, unit = parse_ficha_requirement(atr, c[2], sec)
                    rows.append(dict(req_id=f"V{k}-{int(c[0]):02d}", expediente="SIE-HGSVP-2026-06", familia="Centro quirurgico",
                                     item=item, seccion=sec, texto=f"{atr}: {c[2]}", feature="dyn:" + norm(atr)[:60],
                                     type=typ, operator=op, value=val, unit=unit, source_doc=code, atributo=atr, solicitado=c[2], ref_no=int(c[0])))
out = ROOT / "data/annotations"
with open(out / "requirements_hgsvp.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
offers = ["HGSVP-ALEM", "HGSVP-DT-MEDICAL", "HGSVP-FIRTS", "HGSVP-MEDICORSA"]
pairs = [dict(pair_id=f"V{i:04d}", expediente="SIE-HGSVP-2026-06", req_id=r["req_id"], item=r["item"], offer_id=o)
         for i, (r, o) in enumerate(((r, o) for r in rows for o in offers), 1)]
with open(out / "pairs_hgsvp_template.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(pairs[0])); w.writeheader(); w.writerows(pairs)
from collections import Counter
print(len(rows), "requisitos", Counter(r["item"] for r in rows), Counter(r["type"] for r in rows), len(pairs), "pares")
