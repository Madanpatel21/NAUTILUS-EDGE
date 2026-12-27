"""Dependency-free BM25 retrieval over manual chunks.

Pure-python Okapi BM25 — no network, no model downloads, deterministic.
Scores are used both for ranking and for the copilot's abstention/confidence
logic: with no relevant chunk above MIN_SCORE the copilot abstains instead
of fabricating an answer.
"""
from __future__ import annotations
import math, re
from collections import Counter
from dataclasses import dataclass

STOPWORDS = {"a","an","the","is","are","was","were","be","been","of","to","in","on","at","for","and","or",
             "with","by","from","as","it","its","this","that","these","those","i","you","we","my","me",
             "how","what","why","when","should","do","does","did","can","could","will","would","there","their"}

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-]*")

def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]

@dataclass
class Chunk:
    doc_id: str        # manual file stem, e.g. "01-engine-cooling-and-temperature"
    title: str         # document title (# heading)
    section: str       # section heading the chunk belongs to
    text: str
    def citation(self) -> str:
        return f"{self.title} § {self.section}"

class BM25Index:
    """Okapi BM25 over a fixed chunk list."""
    def __init__(self, chunks: list[Chunk], k1=1.5, b=0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self._tf = []
        self._len = []
        df = Counter()
        for c in chunks:
            toks = tokenize(c.text + " " + c.section + " " + c.title)
            tf = Counter(toks)
            self._tf.append(tf); self._len.append(max(len(toks), 1))
            for t in tf: df[t] += 1
        self._n = len(chunks)
        self._avglen = (sum(self._len) / self._n) if self._n else 1.0
        self._idf = {t: math.log(1.0 + (self._n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query: str, top_k=3) -> list[tuple[Chunk, float, int]]:
        """Returns (chunk, bm25_score, distinct_query_terms_matched), best first."""
        q = tokenize(query)
        if not q or self._n == 0:
            return []
        scored = []
        for i, tf in enumerate(self._tf):
            s, matched = 0.0, 0
            for t in q:
                f = tf.get(t, 0)
                if not f: continue
                matched += 1
                denom = f + self.k1 * (1 - self.b + self.b * self._len[i] / self._avglen)
                s += self._idf.get(t, 0.0) * (f * (self.k1 + 1)) / denom
            if s > 0:
                scored.append((self.chunks[i], s, matched))
        scored.sort(key=lambda x: -x[1])
        return scored[:top_k]

def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 1]
