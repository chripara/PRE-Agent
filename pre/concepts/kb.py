"""Concept knowledge base (US-PRE-E13-S01): one authoritative, offline description per entity.

``load_kb`` reads ``data/kb/concepts.yaml``: a ``kb_version`` (semver, versioned apart from the
model) and ``entries``, each with ``canonical_id``, ``aliases``, ``category``, ``is`` (iconic
attributes), ``is_NOT`` (anti-attributes and common confusions) and ``confidence``. Ids and
aliases are matched case-insensitively with spaces collapsed; a name may belong to only one
concept, so a duplicate id or alias fails the load. The pipeline loads the KB on every run and
records ``kb_version`` in the output ``meta`` and the decision log. Resolution of names in user
text is US-PRE-E13-S02.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from pre.constants import INVALID_INPUT
from pre.errors import PreError

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
CANONICAL_ID = re.compile(r"^[a-z][a-z0-9_]*$")
ENTRY_KEYS = {"canonical_id", "aliases", "category", "is", "is_NOT", "confidence"}


@dataclass(frozen=True)
class Concept:
    """One KB entry; ``is_`` and ``is_not`` hold the YAML ``is`` and ``is_NOT`` lists."""

    canonical_id: str
    aliases: tuple[str, ...]
    category: str
    is_: tuple[str, ...]
    is_not: tuple[str, ...]
    confidence: float
    kb_version: str


@dataclass(frozen=True)
class KnowledgeBase:
    """All concepts of one KB version and the name -> canonical_id index."""

    kb_version: str
    concepts: dict[str, Concept]
    alias_index: dict[str, str]

    def lookup(self, name: str) -> Concept | None:
        """Return the concept whose id or alias is ``name`` (case and spacing ignored)."""
        canonical_id = self.alias_index.get(normalize(name))
        return self.concepts[canonical_id] if canonical_id else None


def normalize(name: str) -> str:
    """Lowercase ``name`` and collapse runs of whitespace, for id and alias matching."""
    return " ".join(name.lower().split())


def _strings(entry: dict[str, Any], key: str, where: str) -> tuple[str, ...]:
    values = entry[key]
    if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
        raise PreError(INVALID_INPUT, f"{where}: '{key}' must be a list of non-empty strings")
    return tuple(values)


def _concept(entry: Any, kb_version: str, index: int) -> Concept:
    where = f"kb entry {index}"
    if not isinstance(entry, dict) or set(entry) != ENTRY_KEYS:
        raise PreError(INVALID_INPUT, f"{where} must have keys {sorted(ENTRY_KEYS)}")
    canonical_id, category, confidence = (
        entry["canonical_id"],
        entry["category"],
        entry["confidence"],
    )
    if not isinstance(canonical_id, str) or not CANONICAL_ID.match(canonical_id):
        raise PreError(INVALID_INPUT, f"{where}: canonical_id must be snake_case")
    if not isinstance(category, str) or not category:
        raise PreError(INVALID_INPUT, f"{where}: category must be a non-empty string")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise PreError(INVALID_INPUT, f"{where}: confidence must be a number")
    if not 0.0 <= confidence <= 1.0:
        raise PreError(INVALID_INPUT, f"{where}: confidence must be between 0 and 1")
    return Concept(
        canonical_id=canonical_id,
        aliases=_strings(entry, "aliases", where),
        category=category,
        is_=_strings(entry, "is", where),
        is_not=_strings(entry, "is_NOT", where),
        confidence=float(confidence),
        kb_version=kb_version,
    )


def load_kb(path: Path) -> KnowledgeBase:
    """Load and check the versioned knowledge base.

    Does: reads the YAML file, builds one ``Concept`` per entry and the name index (each
    canonical_id and alias, normalized).
    Takes: path to ``concepts.yaml``.
    Returns: a frozen ``KnowledgeBase``.
    Fails with: INVALID_INPUT when the file shape is wrong, ``kb_version`` is not semver, an
    entry is malformed, or a canonical_id or alias is used twice (``details``: name, concepts).
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or set(data) != {"kb_version", "entries"}:
        raise PreError(INVALID_INPUT, "kb must have keys ['entries', 'kb_version']")
    kb_version, entries = data["kb_version"], data["entries"]
    if not isinstance(kb_version, str) or not SEMVER.match(kb_version):
        raise PreError(INVALID_INPUT, "kb_version must be semver like 1.0.0")
    if not isinstance(entries, list):
        raise PreError(INVALID_INPUT, "kb 'entries' must be a list")
    concepts: dict[str, Concept] = {}
    alias_index: dict[str, str] = {}
    for index, entry in enumerate(entries):
        concept = _concept(entry, kb_version, index)
        if concept.canonical_id in concepts:
            raise PreError(
                INVALID_INPUT,
                "duplicate canonical_id or alias in kb",
                {"name": concept.canonical_id, "concepts": [concept.canonical_id] * 2},
            )
        for name in (concept.canonical_id, *concept.aliases):
            key = normalize(name)
            owner = alias_index.get(key)
            if owner is not None and owner != concept.canonical_id:
                raise PreError(
                    INVALID_INPUT,
                    "duplicate canonical_id or alias in kb",
                    {"name": key, "concepts": [owner, concept.canonical_id]},
                )
            alias_index[key] = concept.canonical_id
        concepts[concept.canonical_id] = concept
    return KnowledgeBase(kb_version=kb_version, concepts=concepts, alias_index=alias_index)
