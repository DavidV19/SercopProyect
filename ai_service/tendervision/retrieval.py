"""Fase 3 - Recuperacion de evidencia.

Metodos: BM25 (lexico), TF-IDF coseno (IR tradicional), denso (LSA sobre n-gramas de caracteres o,
si esta instalado, Sentence-Transformers multilingue) e hibrido (Reciprocal Rank Fusion) con
priors estructurales (bloque de producto, sub-rol OFERTADO, filas de dictamen) y reranking
sensible a la caracteristica (patrones de la ontologia).
"""
import math
import re
from collections import Counter

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .ontology import F
from .textnorm import norm, tokens


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.toks = [tokens(d) for d in docs]
        self.N = len(docs)
        self.avg = sum(len(t) for t in self.toks) / max(self.N, 1)
        df = Counter()
        for t in self.toks:
            df.update(set(t))
        self.idf = {w: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for w, n in df.items()}
        self.tf = [Counter(t) for t in self.toks]
        self.k1, self.b = k1, b

    def scores(self, query, idx=None):
        q = tokens(query)
        idx = range(self.N) if idx is None else idx
        out = []
        for i in idx:
            tf, L = self.tf[i], len(self.toks[i])
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf.get(w, 0) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
            out.append(s)
        return np.array(out)


class DenseEncoder:
    """Embeddings densos. Usa Sentence-Transformers si esta disponible; si no, LSA
    (TF-IDF de n-gramas de caracteres 3-5 + SVD truncada) como aproximacion densa."""

    def __init__(self, corpus, dim=128, model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        self.kind = "lsa"
        try:
            from sentence_transformers import SentenceTransformer  # noqa
            self.model = SentenceTransformer(model_name)
            self.kind = "sbert"
        except Exception:
            self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), preprocessor=norm, min_df=1, sublinear_tf=True)
            X = self.vec.fit_transform(corpus)
            k = min(dim, X.shape[1] - 1, X.shape[0] - 1)
            self.svd = TruncatedSVD(n_components=k, random_state=13).fit(X)

    def encode(self, texts):
        if self.kind == "sbert":
            return self.model.encode([norm(t) for t in texts], normalize_embeddings=True)
        Z = self.svd.transform(self.vec.transform(texts))
        n = np.linalg.norm(Z, axis=1, keepdims=True); n[n == 0] = 1
        return Z / n


class Retriever:
    def __init__(self, chunks):
        self.chunks = chunks
        texts = [c["text"] for c in chunks]
        self.bm25 = BM25(texts)
        self.tfidf = TfidfVectorizer(preprocessor=norm, ngram_range=(1, 2), sublinear_tf=True).fit(texts)
        self.T = self.tfidf.transform(texts)
        self.dense = DenseEncoder(texts)
        self.D = self.dense.encode(texts)

    def query_text(self, req, expand=True):
        q = req["texto"]
        if expand and req.get("feature") in F:
            q += " " + F[req["feature"]]["expand"]
        return q

    def candidates(self, offer_id, req=None, structured=True):
        idx = [i for i, c in enumerate(self.chunks) if c.get("offer_id") == offer_id]
        if structured and req is not None:
            keep = []
            for i in idx:
                c = self.chunks[i]
                if c.get("sub_role") == "SOLICITADO":
                    continue  # el texto solicitado copiado en la oferta no es evidencia
                if c.get("item") and req.get("item") and c["item"] != req["item"]:
                    continue
                keep.append(i)
            idx = keep
        return idx

    def search(self, req, offer_id, method="hybrid", structured=True, k=5, rerank=True, expand=True):
        idx = self.candidates(offer_id, req, structured)
        if not idx:
            return []
        q = self.query_text(req, expand=expand)
        if method == "bm25":
            s = self.bm25.scores(q, idx)
        elif method == "tfidf":
            s = cosine_similarity(self.tfidf.transform([q]), self.T[idx]).ravel()
        elif method == "dense":
            s = (self.dense.encode([q]) @ self.D[idx].T).ravel()
        elif method == "hybrid":
            b = self.bm25.scores(q, idx)
            d = (self.dense.encode([q]) @ self.D[idx].T).ravel()
            rb = (-b).argsort().argsort(); rd = (-d).argsort().argsort()
            s = 1 / (60 + rb + 1) + 1 / (60 + rd + 1)
            s = s * 60  # escala ~[0,2]
        elif method == "hybrid_nodense":
            b = self.bm25.scores(q, idx)
            rb = (-b).argsort().argsort()
            s = 2 * 60 / (60 + rb + 1)
        else:
            raise ValueError(method)
        s = np.asarray(s, dtype=float)
        if req.get("solicitado") or req.get("ref_no"):
            from .textnorm import tokens as _tk
            rq = set(_tk(req.get("solicitado") or req["texto"]))
            ra = set(_tk(req.get("atributo", "")))
            for j, i in enumerate(idx):
                c = self.chunks[i]
                if c.get("echo") is not None:  # alineacion de filas de fichas comparativas
                    e = set(_tk(c["echo"]))
                    s[j] += 2.0 * len(rq & e) / max(len(rq | e), 1)
                    if ra and c.get("atributo"):
                        a = set(_tk(c["atributo"]))
                        s[j] += 0.5 * len(ra & a) / max(len(ra | a), 1)
                    if str(c.get("rowno")) == str(req.get("ref_no")):
                        s[j] += 0.5
        if rerank and req.get("feature") in F:
            pats = F[req["feature"]]["patterns"]
            for j, i in enumerate(idx):
                t = norm(self.chunks[i]["text"])
                if any(re.search(p, t) for p in pats):
                    s[j] += 1.0
                if structured and self.chunks[i].get("sub_role") == "OFERTADO":
                    s[j] += 0.25
        order = np.argsort(-s)[:k]
        return [(idx[j], float(s[j])) for j in order]


def assign_items(chunks, requirements):
    """Asigna a cada bloque/chunk de evidencia el item (producto) mas similar del expediente.
    Perfil de item = nombre del item + textos de sus requisitos."""
    by_exp = {}
    for r in requirements:
        by_exp.setdefault(r["expediente"], {}).setdefault(r["item"], []).append(r["texto"])
    for exp, items in by_exp.items():
        names = list(items)
        exp_chunks = [c for c in chunks if c["expediente"] == exp and c.get("offer_id") and not c.get("doc_item")]
        if not exp_chunks:
            continue
        if len(names) == 1:
            for c in exp_chunks:
                c["item"] = names[0]
            continue
        profiles = [n.split("-", 1)[-1] + " " + " ".join(items[n]) for n in names]
        # agrupar por bloque (filas de tabla de un mismo producto) o por chunk individual
        groups = {}
        for c in exp_chunks:
            key = (c["doc_id"], c["block"]) if c.get("block") else ("chunk", c["chunk_id"])
            groups.setdefault(key, []).append(c)
        vec = TfidfVectorizer(preprocessor=norm, ngram_range=(1, 2), sublinear_tf=True)
        vec.fit(profiles + [" ".join(x["text"] for x in g) for g in groups.values()])
        P = vec.transform(profiles)
        for g in groups.values():
            sim = cosine_similarity(vec.transform([" ".join(x["text"] for x in g)]), P).ravel()
            o = np.argsort(-sim)
            best = names[o[0]] if sim[o[0]] >= 0.15 and (len(o) < 2 or sim[o[0]] - sim[o[1]] >= 0.02) else None
            for x in g:
                x["item"] = best
    return chunks
