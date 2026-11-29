"""Fase 1 - Recoleccion y preparacion documental.

Estructura jerarquica: Expediente -> Documento -> Pagina -> (Fila de tabla | Parrafo).

Dos modos:
  structured=True  (TenderVision completo): tablas detectadas con pdfplumber, filas logicas
                   (union de filas de continuacion), bloques de producto, sub-rol
                   SOLICITADO/OFERTADO y texto fuera de tablas en ventanas de lineas.
  structured=False (ablacion -Document/Layout): texto plano por pagina en ventanas fijas
                   de palabras, sin tablas, bloques ni sub-roles.

Formatos: PDF digital, PDF escaneado (OCR con Tesseract), DOC/DOCX (convertidos a PDF con
LibreOffice para conservar la paginacion) y TXT (con marcadores <<<PAGE n>>>).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pdfplumber

from .textnorm import norm

WIN_LINES, STRIDE_LINES = 5, 3
WIN_WORDS, STRIDE_WORDS = 60, 30


def _convert_to_pdf(path, cache_dir):
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    out = cache_dir / (path.stem + ".pdf")
    if not out.exists():
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            raise RuntimeError("Se requiere LibreOffice para convertir " + path.name)
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(cache_dir), str(path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    return out


def _ocr_page(page):
    try:
        import pytesseract
        img = page.to_image(resolution=300).original
        return pytesseract.image_to_string(img, lang="spa" if "spa" in pytesseract.get_languages() else "eng")
    except Exception:
        return ""


def _windows(lines, win, stride):
    lines = [l for l in lines if l.strip()]
    if not lines:
        return []
    out, i = [], 0
    while True:
        out.append(" ".join(lines[i:i + win]))
        if i + win >= len(lines):
            break
        i += stride
    return out


def _word_windows(text):
    w = text.split()
    if not w:
        return []
    out, i = [], 0
    while True:
        out.append(" ".join(w[i:i + WIN_WORDS]))
        if i + WIN_WORDS >= len(w):
            break
        i += STRIDE_WORDS
    return out


def _clean_cell(c):
    return re.sub(r"\s+", " ", (c or "").replace("\n", " ")).strip()


def _logical_rows(table_rows):
    """Une filas de continuacion (primeras dos celdas vacias) con la fila anterior."""
    rows = []
    for r in table_rows:
        cells = [_clean_cell(c) for c in r]
        if not any(cells):
            continue
        starts = bool(cells[0]) or (len(cells) > 1 and bool(cells[1]))
        # primera fila de una tabla que continua de la pagina anterior con >=2 celdas: nuevo bloque
        first_of_table = not rows and sum(1 for c in cells if c) >= 2
        if starts or not rows:
            rows.append(dict(cells=cells, first=bool(cells[0]) or first_of_table))
        else:
            prev = rows[-1]["cells"]
            for j, c in enumerate(cells):
                if c:
                    if j < len(prev):
                        prev[j] = (prev[j] + " " + c).strip()
                    else:
                        prev.append(c)
    return rows


def _sub_role(text):
    t = norm(text)
    if "bien solicitado" in t or "descripcion solicitada" in t:
        return "SOLICITADO"
    if "bien ofertado" in t or "descripcion ofertada" in t:
        return "OFERTADO"
    return None


MAX_PAGES = 150
_SOL = re.compile(r"solicitad|requerid", re.I)
_OFE = re.compile(r"ofertad", re.I)


def _is_comparative(pdf):
    t = " ".join((p.extract_text() or "") for p in pdf.pages[:3])
    return bool(_SOL.search(t) and _OFE.search(t))


def _split_echo(cells, hdr_idx):
    """Fila de ficha comparativa: separa el texto SOLICITADO (eco del requisito) del ofertado."""
    k = next((i for i, c in enumerate(cells[:3]) if re.fullmatch(r"\d{1,3}", c or "")), None)
    if k is None:
        return None
    si = hdr_idx if hdr_idx is not None and k < hdr_idx < len(cells) else k + 2  # v1.1: el encabezado debe estar a la derecha del numero
    if si >= len(cells):
        return None
    atr = cells[k + 1] if k + 1 < len(cells) and k + 1 != si else ""
    offered = " | ".join(c for c in cells[si + 1:] if c)
    return dict(rowno=int(cells[k]), atributo=atr, echo=cells[si], offered=offered)


def ingest_pdf(path, meta, structured=True):
    chunks = []
    block = 0
    with pdfplumber.open(str(path)) as pdf:
        comparative = structured and _is_comparative(pdf)
        hdr_idx = None
        for pno, page in enumerate(pdf.pages[:MAX_PAGES], start=1):
            if not structured:
                txt = page.extract_text() or ""
                if not txt.strip():
                    txt = _ocr_page(page)
                for w in _word_windows(txt):
                    chunks.append(dict(meta, page=pno, kind="window", text=w, sub_role=None, block=None))
                continue
            tables = page.find_tables()
            bboxes = []
            for t in tables:
                data = t.extract()
                if not data or max(len(r) for r in data) < 2:
                    continue  # tablas de una sola columna = encabezados/marcos
                bboxes.append(t.bbox)
                for lr in _logical_rows(data):
                    if lr["first"]:
                        block += 1
                    text = " | ".join(c for c in lr["cells"] if c)
                    if len(text) < 3:
                        continue
                    ch = dict(meta, page=pno, kind="table_row", text=text, cells=lr["cells"],
                              sub_role=_sub_role(text), block=f"B{block:03d}")
                    if comparative:
                        cells = lr["cells"]
                        hi = next((i for i, c in enumerate(cells) if _SOL.search(c or "")), None)
                        if hi is not None and any(_OFE.search(c or "") for c in cells):
                            hdr_idx = hi
                            continue
                        e = _split_echo(cells, hdr_idx)
                        if e:  # la evidencia es lo OFERTADO; el eco solo sirve para alinear la fila
                            ch.update(e, text=" | ".join(x for x in (e["atributo"], e["offered"]) if x) or "(vacio)")
                    chunks.append(ch)
            def outside(obj):
                x = (obj.get("x0", 0) + obj.get("x1", 0)) / 2
                y = (obj.get("top", 0) + obj.get("bottom", 0)) / 2
                return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in bboxes)
            rest = page.filter(outside).extract_text() or "" if bboxes else page.extract_text() or ""
            if not rest.strip() and not bboxes:
                rest = _ocr_page(page)
            if comparative and bboxes:
                rest = ""  # en fichas comparativas el texto fuera de tablas repite encabezados
            for w in _windows(rest.splitlines(), WIN_LINES, STRIDE_LINES):
                chunks.append(dict(meta, page=pno, kind="paragraph", text=w, sub_role=_sub_role(w), block=None))
    return chunks


def ingest_txt(path, meta, structured=True):
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    parts = re.split(r"<<<PAGE (\d+)>>>", raw)
    pages = [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)] if len(parts) > 1 else [(1, raw)]
    chunks = []
    for pno, txt in pages:
        if structured:
            lines = [re.sub(r"\s{2,}", "  ", l).strip() for l in txt.splitlines()]
            for w in _windows(lines, WIN_LINES, STRIDE_LINES):
                chunks.append(dict(meta, page=pno, kind="paragraph", text=w, sub_role=None, block=None))
        else:
            for w in _word_windows(txt):
                chunks.append(dict(meta, page=pno, kind="window", text=w, sub_role=None, block=None))
    return chunks


def load_manifest(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ingest_expediente(exp, raw_dir, cache_dir, structured=True):
    """Devuelve la lista de chunks (dicts) de todos los documentos del expediente."""
    raw_dir = Path(raw_dir) / exp["expediente"]
    out = []
    for d in exp["documentos"]:
        path = raw_dir / d["file"]
        meta = dict(expediente=exp["expediente"], familia=exp.get("familia", ""), doc_id=d["doc_id"],
                    file=d["file"], role=d["role"], offer_id=d.get("offer_id"), supplier=d.get("supplier"),
                    doc_item=d.get("item"))
        suf = path.suffix.lower()
        if suf in (".doc", ".docx", ".odt", ".rtf"):
            path = _convert_to_pdf(path, cache_dir)
            suf = ".pdf"
        if suf == ".pdf":
            ch = ingest_pdf(path, meta, structured)
        elif suf == ".txt":
            ch = ingest_txt(path, meta, structured)
        else:
            continue
        out.extend(ch)
    for i, c in enumerate(out):
        c["chunk_id"] = f"{exp['expediente']}|{c['doc_id']}|p{c['page']}|{i:04d}"
        c["item"] = c.get("doc_item")
    return out


def ingest_all(manifest_path, raw_dir, cache_dir, structured=True):
    man = load_manifest(manifest_path)
    chunks = []
    for exp in man["expedientes"]:
        chunks.extend(ingest_expediente(exp, raw_dir, cache_dir, structured))
    return man, chunks
