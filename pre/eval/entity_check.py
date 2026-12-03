"""Entity-interpretation check (US-PRE-E11-S04): was each named entity given its KB meaning?

For every entity the resolver mapped to a KB concept, ``positive_prompt`` must hold at least two
of the concept's ``is`` attributes (all of them when it has fewer than two) and none of its
``is_NOT`` attributes (A-16, Q-19). Naming the entity is not enough: "Zeus, a warrior on a
mountain" fails because no ``is`` attribute appears. An ``is_NOT`` term the user's own text
names is not a violation (the user's words win, A-24). Terms match case-insensitively as
substrings. Offline and deterministic: it reads only the output, the resolutions and the
versioned KB.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from pre.concepts.kb import KnowledgeBase
from pre.concepts.resolver import Resolution
from pre.schema import LlmExpansion

MIN_IS = 2


@dataclass(frozen=True)
class EntityCheck:
    """Per concept: the ``is`` attributes missing below the minimum, and the ``is_NOT``
    attributes present. ``passed`` when no concept has a problem."""

    missing: dict[str, list[str]] = field(default_factory=dict)
    violating: dict[str, list[str]] = field(default_factory=dict)
    passed: bool = True


def _has(term: str, text: str) -> bool:
    return term.lower() in text.lower()


def check(
    output: LlmExpansion, resolutions: Sequence[Resolution], kb: KnowledgeBase, text: str = ""
) -> EntityCheck:
    """Check the interpretation of every KB-resolved entity in ``positive_prompt``.

    Takes: the model expansion, the resolutions of the user text (US-PRE-E13-S02), the KB, and
    the user text (its own words may name an ``is_NOT`` term).
    Returns: ``EntityCheck``. ``missing[cid]`` lists the absent ``is`` attributes when fewer
    than ``min(2, len(is))`` are present; ``violating[cid]`` lists the ``is_NOT`` attributes
    present that the user did not name. Unknown spans are not checked.
    """
    prompt = output.positive_prompt
    missing: dict[str, list[str]] = {}
    violating: dict[str, list[str]] = {}
    for cid in dict.fromkeys(r.canonical_id for r in resolutions if r.canonical_id):
        concept = kb.concepts[cid]
        present = [t for t in concept.is_ if _has(t, prompt)]
        if len(present) < min(MIN_IS, len(concept.is_)):
            missing[cid] = [t for t in concept.is_ if t not in present]
        bad = [t for t in concept.is_not if _has(t, prompt) and not _has(t, text)]
        if bad:
            violating[cid] = bad
    return EntityCheck(missing, violating, not missing and not violating)
