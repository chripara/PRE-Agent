"""Expansion-quality rubric (US-PRE-E11-S01): deterministic rule checks for one fixture.

Six checks, each pass or fail; the fixture score is the share that pass (0..1):
- ``subject_present``: every ``must_contain`` term of the fixture, and every KB concept named
  in the input (by its id or one of its aliases), appears in ``positive_prompt``;
- ``no_contradiction`` (A-13): ``positive_prompt`` holds none of the fixture's
  ``must_not_contain`` terms and no ``is_NOT`` term of a concept named in the input, unless the
  input itself names that term (the user's words win, A-24);
- ``entity_interpretation`` (US-PRE-E11-S04, rubric 1.1.0): every KB concept named in the input
  is given its meaning: at least two of its ``is`` attributes (``pre.eval.entity_check``, A-16);
  the name alone fails. Its ``is_NOT`` half is the same rule as ``no_contradiction``, so it is
  reported there only;
- ``required_fields``: ``camera``, ``lighting``, ``color`` and ``composition`` are not blank;
- ``negatives_present``: ``negative_prompt`` is not blank;
- ``no_banned_or_duplicates``: no banned term in ``positive_prompt`` and no comma-separated
  part of it repeated (case and spacing ignored).
Terms match case-insensitively as substrings; ``a|b`` means either term is enough (the shared
fixture contract, tests/fixtures/README.guide.md). No model is involved (Q-21: no LLM judge).
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pre.concepts.kb import KnowledgeBase
from pre.concepts.resolver import resolve
from pre.eval.entity_check import check as check_entities
from pre.schema import LlmExpansion

RUBRIC_VERSION = "1.1.0"
CHECKS = (
    "subject_present",
    "no_contradiction",
    "entity_interpretation",
    "required_fields",
    "negatives_present",
    "no_banned_or_duplicates",
)
REQUIRED_FIELDS = ("camera", "lighting", "color", "composition")


@dataclass(frozen=True)
class RubricResult:
    """Pass/fail per check (``CHECKS`` order), the score, and why each failed check failed."""

    checks: dict[str, bool]
    score: float
    problems: dict[str, list[str]]


def _has(term: str, text: str) -> bool:
    low = text.lower()
    return any(option.strip().lower() in low for option in term.split("|"))


def _parts(prompt: str) -> list[str]:
    return [" ".join(p.lower().split()) for p in prompt.split(",") if p.strip()]


def score(
    output: LlmExpansion,
    fixture: Mapping[str, Any],
    kb: KnowledgeBase,
    banned: Iterable[str] = (),
) -> RubricResult:
    """Score one expansion against the rubric.

    Takes: the model expansion, the fixture (``input``, ``must_contain``,
    ``must_not_contain``), the KB used to find the concepts named in the input, and the
    banned terms.
    Returns: ``RubricResult``; the same input always gives the same result.
    """
    text: str = fixture["input"]
    prompt = output.positive_prompt
    resolutions = resolve(text, kb)
    concepts = list(
        dict.fromkeys(r.canonical_id for r in resolutions if r.canonical_id is not None)
    )
    problems: dict[str, list[str]] = {name: [] for name in CHECKS}

    subjects: Sequence[str] = fixture.get("must_contain", [])
    problems["subject_present"] = [t for t in subjects if not _has(t, prompt)]
    for cid in concepts:
        names = [cid.replace("_", " "), *kb.concepts[cid].aliases]
        if not _has("|".join(names), prompt):
            problems["subject_present"].append(cid)

    forbidden = list(fixture.get("must_not_contain", []))
    for cid in concepts:
        forbidden += [t for t in kb.concepts[cid].is_not if not _has(t, text)]
    problems["no_contradiction"] = [t for t in dict.fromkeys(forbidden) if _has(t, prompt)]

    entity = check_entities(output, resolutions, kb, text)
    problems["entity_interpretation"] = [
        f"{cid} missing {', '.join(terms)}" for cid, terms in entity.missing.items()
    ]

    problems["required_fields"] = [f for f in REQUIRED_FIELDS if not getattr(output, f).strip()]
    problems["negatives_present"] = [] if output.negative_prompt.strip() else ["negative_prompt"]

    parts = _parts(prompt)
    repeated = sorted({p for p in parts if parts.count(p) > 1})
    problems["no_banned_or_duplicates"] = [t for t in banned if _has(t, prompt)] + repeated

    checks = {name: not problems[name] for name in CHECKS}
    value = round(sum(checks.values()) / len(CHECKS), 4)
    return RubricResult(checks, value, {k: v for k, v in problems.items() if v})
