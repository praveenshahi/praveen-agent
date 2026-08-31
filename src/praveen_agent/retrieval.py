"""Lightweight lexical retrieval.

Deliberately dependency-free: a TF-scoring index over Record.text. Good
enough for a corpus of ~30 records. Swap for embeddings once the corpus
grows past a few hundred records or the miss-rate becomes measurable.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from .knowledge import KnowledgeBase, Record


_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-\.]*")

# Kind-level priors: when the router says "answer with evidence", we still
# want capabilities and projects surfaced over source metadata.
_KIND_WEIGHT = {
    "identity": 1.0,
    "capability": 1.15,
    "project": 1.25,
    "experience": 1.1,
    "amoris": 1.35,   # amoris.yaml is canonical for anything Amoris-related
    "sku": 1.2,
    "thinking": 0.9,
    "education": 0.6,
    "source": 0.4,
}


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


@dataclass
class Index:
    records: list[Record]
    doc_freq: Counter
    doc_tokens: list[Counter]

    @classmethod
    def build(cls, kb: KnowledgeBase) -> "Index":
        docs = [Counter(_tokenize(r.text)) for r in kb.records]
        df: Counter = Counter()
        for d in docs:
            for term in d:
                df[term] += 1
        return cls(records=kb.records, doc_freq=df, doc_tokens=docs)

    def _idf(self, term: str) -> float:
        n = max(len(self.records), 1)
        return math.log(1 + n / (1 + self.doc_freq.get(term, 0)))

    def search(
        self,
        query: str,
        top_k: int = 6,
        kinds: Iterable[str] | None = None,
    ) -> list[tuple[Record, float]]:
        q_tokens = _tokenize(query)
        if not q_tokens:
            return []
        kinds_set = set(kinds) if kinds else None
        scores: list[tuple[Record, float]] = []
        for record, doc in zip(self.records, self.doc_tokens):
            if kinds_set and record.kind not in kinds_set:
                continue
            s = 0.0
            for t in q_tokens:
                tf = doc.get(t, 0)
                if tf:
                    s += (1 + math.log(tf)) * self._idf(t)
            if s <= 0:
                continue
            s *= _KIND_WEIGHT.get(record.kind, 1.0)
            scores.append((record, s))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
