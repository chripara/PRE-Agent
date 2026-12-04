"""Concept resolution (US-PRE-E13-S02): find named entities in the input and map them to KB
concepts before any LLM call.

How it works (deterministic, no model):
1. Gazetteer: every canonical_id (underscores read as spaces) and alias of the KB is searched in
   the text, case-insensitively, on word boundaries, longest name first.
2. Capitalized spans: runs of capitalized words that the gazetteer did not cover (leading and
   trailing function words such as "The" or "On" are trimmed) are entity candidates (A-19).
3. Each span gets a ``Resolution``: ``exact`` when it is the concept's canonical_id, ``alias``
   when it is one of its aliases, ``embedding`` when the optional offline embedder finds a KB
   name similar enough, otherwise ``unknown`` (no canonical_id, confidence 0).
Confidence = the concept's KB confidence times the method weight (``METHOD_WEIGHT``); for the
embedding fallback, times the cosine similarity. The embedding fallback stays off until an
embedding model is chosen (Q-8, Q-26): with no embedder, unmatched spans are ``unknown``.
"""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from pre.concepts.kb import KnowledgeBase, normalize

Method = Literal["exact", "alias", "embedding", "unknown"]
METHOD_WEIGHT: dict[str, float] = {"exact": 1.0, "alias": 0.95}
EMBEDDING_THRESHOLD = 0.85
FUNCTION_WORDS = frozenset(
    "a an the and or but of in on at to from with by for into onto over under near as is are "
    "this that these those his her its their my our your he she it they we you i".split()
)
_WORD = re.compile(r"[^\W\d_][\w'-]*")


@dataclass(frozen=True)
class Resolution:
    """One entity span and the KB concept it maps to (``canonical_id`` None when unknown)."""

    span: str
    start: int
    end: int
    canonical_id: str | None
    confidence: float
    method: Method


class Embedder(Protocol):
    """Offline text embedder for the fallback (e.g. an Ollama embedding model, Q-26)."""

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


def _gazetteer(kb: KnowledgeBase) -> re.Pattern[str] | None:
    names = sorted(kb.alias_index, key=lambda name: (-len(name), name))
    names += sorted(
        {cid.replace("_", " ") for cid in kb.concepts} - set(kb.alias_index),
        key=lambda name: (-len(name), name),
    )
    if not names:
        return None
    body = "|".join(r"\s+".join(map(re.escape, name.split())) for name in names)
    return re.compile(rf"(?<!\w)(?:{body})(?!\w)", re.IGNORECASE)


def _known(kb: KnowledgeBase, span: str, start: int, end: int) -> Resolution:
    key = normalize(span)
    canonical_id = kb.alias_index.get(key) or kb.alias_index[key.replace(" ", "_")]
    concept = kb.concepts[canonical_id]
    method: Method = "exact" if key.replace(" ", "_") == canonical_id else "alias"
    confidence = round(concept.confidence * METHOD_WEIGHT[method], 4)
    return Resolution(span, start, end, canonical_id, confidence, method)


def _capitalized_runs(text: str, covered: list[tuple[int, int]]) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    current: list[tuple[int, int]] = []

    def close() -> None:
        while current and text[current[0][0] : current[0][1]].lower() in FUNCTION_WORDS:
            current.pop(0)
        while current and text[current[-1][0] : current[-1][1]].lower() in FUNCTION_WORDS:
            current.pop()
        if current:
            runs.append((current[0][0], current[-1][1]))
        current.clear()

    for match in _WORD.finditer(text):
        start, end = match.span()
        inside = any(a <= start < b for a, b in covered)
        joined = not current or text[current[-1][1] : start].isspace()
        if inside or not match.group()[0].isupper() or not joined:
            close()
        if not inside and match.group()[0].isupper():
            current.append((start, end))
    close()
    return runs


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0


def _by_embedding(
    spans: list[tuple[int, int, str]], kb: KnowledgeBase, embedder: Embedder
) -> dict[int, tuple[str, float]]:
    names = sorted(kb.alias_index)
    vectors = embedder.embed([span for _, _, span in spans] + names)
    span_vectors, name_vectors = vectors[: len(spans)], vectors[len(spans) :]
    best: dict[int, tuple[str, float]] = {}
    for (start, _, _), vector in zip(spans, span_vectors, strict=True):
        scored = [
            (_cosine(vector, nv), kb.alias_index[n])
            for n, nv in zip(names, name_vectors, strict=True)
        ]
        similarity, canonical_id = max(
            scored, key=lambda item: (item[0], item[1]), default=(0.0, "")
        )
        if similarity >= EMBEDDING_THRESHOLD:
            best[start] = (canonical_id, similarity)
    return best


def resolve(text: str, kb: KnowledgeBase, embedder: Embedder | None = None) -> list[Resolution]:
    """Find entity spans in ``text`` and map each to a KB concept.

    Does: gazetteer match on ids and aliases, then capitalized spans the gazetteer missed;
    those go to the embedding fallback when an embedder is given, else they are ``unknown``.
    Takes: the (sanitized) user text, the knowledge base, an optional offline embedder.
    Returns: resolutions in text order; the same input always gives the same list.
    """
    pattern = _gazetteer(kb)
    known = [_known(kb, m.group(), *m.span()) for m in pattern.finditer(text)] if pattern else []
    covered = [(r.start, r.end) for r in known]
    spans = [(a, b, text[a:b]) for a, b in _capitalized_runs(text, covered)]
    matched = _by_embedding(spans, kb, embedder) if embedder and spans and kb.alias_index else {}
    others = []
    for start, end, span in spans:
        if start in matched:
            canonical_id, similarity = matched[start]
            confidence = round(kb.concepts[canonical_id].confidence * similarity, 4)
            others.append(Resolution(span, start, end, canonical_id, confidence, "embedding"))
        else:
            others.append(Resolution(span, start, end, None, 0.0, "unknown"))
    return sorted(known + others, key=lambda r: r.start)
