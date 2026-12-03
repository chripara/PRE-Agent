"""Authoritative grounding block (US-PRE-E13-S03): put what the KB knows about each resolved
entity into the model context, so the model renders the known meaning instead of guessing.

``grounding_block`` turns the resolutions of E13-S02 into one line per resolved concept, in
the order the concepts first appear in the text:

    AUTHORITATIVE CONCEPT: zeus (Zeus) | is: god of thunder, lightning bolt | is_NOT: hiker

Unknown spans get no line. The block goes into the ``grounding`` field of the user data
section (``prompts.build_user_message``); the system prompt marks that field as authoritative
and sets the priority: the user's explicit text > grounding > the model's own memory.
The user's stated scene always wins (C3), in code as well as in the prompt: an ``is_NOT`` item
that the user text itself names (whole words, case-insensitive) is left out of the block and
reported in ``skipped``, so the block never tells the model to avoid what the user asked for.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from pre.concepts.kb import KnowledgeBase
from pre.concepts.resolver import Resolution

PREFIX = "AUTHORITATIVE CONCEPT:"


@dataclass(frozen=True)
class Grounding:
    """The block text (None when no entity resolved), the concepts in it, and the ``is_NOT``
    items left out per concept because the user text names them."""

    text: str | None
    concepts: tuple[str, ...] = ()
    skipped: dict[str, list[str]] = field(default_factory=dict)


def _named_in(phrase: str, text: str) -> bool:
    words = r"\s+".join(map(re.escape, phrase.split()))
    return re.search(rf"(?<!\w){words}(?!\w)", text, re.IGNORECASE) is not None


def grounding_block(resolutions: Sequence[Resolution], kb: KnowledgeBase, text: str) -> Grounding:
    """Build the authoritative grounding block for the resolved entities.

    Takes: the resolutions of ``resolver.resolve``, the KB they came from, and the same
    (sanitized) user text.
    Returns: ``Grounding``; one line per distinct resolved concept, first appearance first;
    the same input always gives the same text.
    """
    ids = list(dict.fromkeys(r.canonical_id for r in resolutions if r.canonical_id))
    lines: list[str] = []
    skipped: dict[str, list[str]] = {}
    for canonical_id in ids:
        concept = kb.concepts[canonical_id]
        kept = [item for item in concept.is_not if not _named_in(item, text)]
        dropped = [item for item in concept.is_not if item not in kept]
        if dropped:
            skipped[canonical_id] = dropped
        names = ", ".join(concept.aliases)
        line = f"{PREFIX} {canonical_id} ({names}) | is: {', '.join(concept.is_)}"
        if kept:
            line += f" | is_NOT: {', '.join(kept)}"
        lines.append(line)
    return Grounding("\n".join(lines) if lines else None, tuple(ids), skipped)
