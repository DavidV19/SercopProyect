"""Normalizacion de texto comun a todo el framework."""
import re
import unicodedata

_REPL = [
    ("µ", "u"), ("μ", "u"), ("º", " deg "), ("°", " deg "),
    ("”", '"'), ("“", '"'), ("″", '"'), ("–", "-"), ("—", "-"), ("−", "-"),
    ("≥", " >= "), ("≤", " <= "), ("±", " +/- "),
]


def norm(text):
    """Minusculas, sin tildes, simbolos unificados y espacios colapsados."""
    if text is None:
        return ""
    t = str(text)
    for a, b in _REPL:
        t = t.replace(a, b)
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace(" ", " ")
    t = re.sub(r"\s+", " ", t)
    return t.strip()


_STOP = set("""a al ante con de del desde el en entre la las lo los o para por que se sin su sus u un una y e
debe deben debera deberan tener tiene puede pueda ser sea mismo misma como cada todo toda todos
the of and or with""".split())


def tokens(text, keep_stop=False):
    t = norm(text)
    toks = re.findall(r"[a-z0-9]+(?:[.,][0-9]+)?", t)
    if keep_stop:
        return toks
    return [x for x in toks if x not in _STOP and len(x) > 1 or x.isdigit()]


def snippet_in(snippet, text, threshold=0.8):
    """True si el fragmento gold aparece (exacto o por solapamiento de tokens)."""
    s, t = norm(snippet), norm(text)
    if not s:
        return False
    if s in t:
        return True
    st = tokens(s, keep_stop=True)
    tt = set(tokens(t, keep_stop=True))
    if not st:
        return False
    return sum(1 for x in st if x in tt) / len(st) >= threshold
