"""Normalizacion de valores y unidades tecnicas.

Cada unidad se mapea a (dimension, factor) respecto de una unidad canonica:
  tiempo -> h, longitud -> cm, volumen -> ml, volumen_micro -> ul,
  caudal -> ml/h, velocidad_barrido -> mm/s, frecuencia -> bpm/rpm (por min),
  porcentaje -> %, temperatura -> c, pulgadas -> in, duracion_larga -> meses,
  micras -> um, presion -> mmhg, conteo -> unidades, ganancia -> x
"""
import re

UNIT_TABLE = {
    # tiempo (canonica h)
    "h": ("tiempo", 1.0), "hr": ("tiempo", 1.0), "hrs": ("tiempo", 1.0), "hora": ("tiempo", 1.0),
    "horas": ("tiempo", 1.0), "hour": ("tiempo", 1.0), "hours": ("tiempo", 1.0),
    "min": ("tiempo", 1 / 60), "mins": ("tiempo", 1 / 60), "minuto": ("tiempo", 1 / 60),
    "minutos": ("tiempo", 1 / 60), "minutes": ("tiempo", 1 / 60),
    "s": ("tiempo", 1 / 3600), "seg": ("tiempo", 1 / 3600), "segundos": ("tiempo", 1 / 3600),
    # longitud (canonica cm)
    "mm": ("longitud", 0.1), "cm": ("longitud", 1.0), "m": ("longitud", 100.0),
    "metro": ("longitud", 100.0), "metros": ("longitud", 100.0),
    # volumen (canonica ml)
    "ml": ("volumen", 1.0), "cc": ("volumen", 1.0), "l": ("volumen", 1000.0), "litro": ("volumen", 1000.0),
    "litros": ("volumen", 1000.0),
    "ul": ("volumen_micro", 1.0), "microlitros": ("volumen_micro", 1.0),
    # caudal
    "ml/h": ("caudal", 1.0), "ml/hr": ("caudal", 1.0), "ml/min": ("caudal", 60.0), "l/h": ("caudal", 1000.0),
    # velocidad de barrido
    "mm/s": ("velocidad_barrido", 1.0), "mm/seg": ("velocidad_barrido", 1.0), "cm/s": ("velocidad_barrido", 10.0),
    # frecuencias
    "bpm": ("frecuencia", 1.0), "lpm": ("frecuencia", 1.0), "latidos/min": ("frecuencia", 1.0),
    "rpm": ("frecuencia_resp", 1.0), "resp/min": ("frecuencia_resp", 1.0), "rpm.": ("frecuencia_resp", 1.0),
    # otros
    "%": ("porcentaje", 1.0), "porciento": ("porcentaje", 1.0),
    "c": ("temperatura", 1.0), "deg c": ("temperatura", 1.0), "deg": ("temperatura", 1.0),
    "in": ("pulgadas", 1.0), '"': ("pulgadas", 1.0), "pulgadas": ("pulgadas", 1.0), "pulg": ("pulgadas", 1.0),
    "meses": ("duracion_larga", 1.0), "mes": ("duracion_larga", 1.0),
    "anos": ("duracion_larga", 12.0), "ano": ("duracion_larga", 12.0), "anios": ("duracion_larga", 12.0),
    "um": ("micras", 1.0), "micras": ("micras", 1.0), "micrones": ("micras", 1.0), "micra": ("micras", 1.0),
    "mmhg": ("presion", 1.0), "lmp": ("presion", 1.0),
    "unidades": ("conteo", 1.0), "unidad": ("conteo", 1.0), "u": ("conteo", 1.0),
    "x": ("ganancia", 1.0), "leads": ("conteo_leads", 1.0), "canales": ("canales", 1.0),
    # equipos de centro quirurgico
    "w": ("potencia", 1.0), "vatios": ("potencia", 1.0), "watts": ("potencia", 1.0), "kw": ("potencia", 1000.0),
    "khz": ("frecuencia_electrica", 1.0), "hz": ("frecuencia_electrica", 0.001), "mhz": ("frecuencia_electrica", 1000.0),
    "lux": ("iluminancia", 1.0), "lx": ("iluminancia", 1.0), "klux": ("iluminancia", 1000.0),
    "kelvin": ("temperatura_color", 1.0), "k": ("temperatura_color", 1.0),
    "kg": ("masa", 1.0), "kilogramos": ("masa", 1.0), "lb": ("masa", 0.4536), "lbs": ("masa", 0.4536),
    "grados": ("temperatura", 1.0), "v": ("voltaje", 1.0), "vac": ("voltaje", 1.0), "voltios": ("voltaje", 1.0),
    "ohm": ("resistencia", 1.0), "ohmios": ("resistencia", 1.0),
}

CANONICAL = {
    "tiempo": "h", "longitud": "cm", "volumen": "ml", "volumen_micro": "ul", "caudal": "ml/h",
    "velocidad_barrido": "mm/s", "frecuencia": "bpm", "frecuencia_resp": "rpm", "porcentaje": "%",
    "temperatura": "c", "pulgadas": "in", "duracion_larga": "meses", "micras": "um", "presion": "mmhg",
    "conteo": "unidades", "ganancia": "x", "conteo_leads": "leads", "canales": "canales",
    "potencia": "w", "frecuencia_electrica": "khz", "iluminancia": "lux", "temperatura_color": "k", "masa": "kg",
    "voltaje": "v", "resistencia": "ohm",
}

NUM_WORDS = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20,
    "veinticuatro": 24, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "noventa": 90,
    "cien": 100, "ciento": 100,
}

# orden: unidades compuestas primero
_UNIT_ALT = sorted(UNIT_TABLE.keys(), key=len, reverse=True)
_UNIT_RE = "|".join(re.escape(u) for u in _UNIT_ALT)
NUM = r"(?<![\w.])(\d+(?:[.,]\d+)?)"
QTY_RE = re.compile(NUM + r"\s*(" + _UNIT_RE + r")(?![a-z])")


def to_float(s):
    s = str(s).strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):  # 1.007 -> 1007 (separador de miles)
        return float(s.replace(".", ""))
    return float(s.replace(",", "."))


def unit_info(unit):
    u = (unit or "").strip().lower()
    return UNIT_TABLE.get(u)


def to_canonical(value, unit):
    """(valor, unidad) -> (valor_canonico, unidad_canonica, dimension) o None."""
    info = unit_info(unit)
    if info is None:
        return None
    dim, fac = info
    return value * fac, CANONICAL[dim], dim


def replace_number_words(text):
    """'quince (15) horas' -> '15 horas'; 'cuatro horas' -> '4 horas'."""
    t = re.sub(r"\b([a-z]+)\s*\((\d+)\)", r"\2", text)
    def rep(m):
        w = m.group(1)
        return str(NUM_WORDS[w]) + " " + m.group(2)
    words = "|".join(sorted(NUM_WORDS, key=len, reverse=True))
    t = re.sub(r"\b(" + words + r")\s+(horas|hora|minutos|meses|anos|años|dias)\b", rep, t)
    return t


def find_quantities(text):
    """Devuelve lista de dicts {value, unit, canon_value, canon_unit, dim, start, end, raw}.

    Maneja rangos 'a - b unidad', 'a a b unidad', 'de a a b' y tolerancias '270 cm (+/- 20 cm)'.
    """
    t = replace_number_words(text)
    out = []
    for m in QTY_RE.finditer(t):
        v = to_float(m.group(1)); u = m.group(2)
        c = to_canonical(v, u)
        if c is None:
            continue
        out.append(dict(value=v, unit=u, canon_value=c[0], canon_unit=c[1], dim=c[2],
                        start=m.start(), end=m.end(), raw=m.group(0)))
    return out


RANGE_RE = re.compile(
    r"(?:(?:de|desde|entre)\s+)?" + NUM + r"\s*(" + _UNIT_RE + r")?\s*(?:-|a|hasta|al|(?<=\d\s)y|(?<=\w\s)y)\s*" + NUM + r"\s*(" + _UNIT_RE + r")(?![a-z])")
TOL_RE = re.compile(NUM + r"\s*(" + _UNIT_RE + r")\s*\(?\s*\+/-\s*" + NUM + r"\s*(" + _UNIT_RE + r")?\s*\)?")


def find_ranges(text):
    """Rangos explicitos -> lista de dicts {lo, hi, canon_unit, dim, start, end, raw}."""
    t = replace_number_words(text)
    out = []
    for m in RANGE_RE.finditer(t):
        a, ua, b, ub = m.group(1), m.group(2), m.group(3), m.group(4)
        unit = ub
        ca = to_canonical(to_float(a), ua or unit)
        cb = to_canonical(to_float(b), unit)
        if ca is None or cb is None or ca[2] != cb[2]:
            continue
        lo, hi = sorted([ca[0], cb[0]])
        out.append(dict(lo=lo, hi=hi, canon_unit=cb[1], dim=cb[2], start=m.start(), end=m.end(), raw=m.group(0)))
    for m in TOL_RE.finditer(t):
        c = to_canonical(to_float(m.group(1)), m.group(2))
        d = to_canonical(to_float(m.group(3)), m.group(4) or m.group(2))
        if c is None or d is None:
            continue
        out.append(dict(lo=c[0] - d[0], hi=c[0] + d[0], canon_unit=c[1], dim=c[2],
                        start=m.start(), end=m.end(), raw=m.group(0)))
    return out


def fmt(v):
    if v is None:
        return ""
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.3g}"
