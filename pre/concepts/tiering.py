"""Confidence-based model tiering (US-PRE-E13-S04): pick the model tier from how well the KB
covers the named entities of the request, as a pure function (same input, same tier).

Rules (A-20, Q-20; thresholds in ``HIGH`` and ``PARTIAL``):
- no entity, or every entity resolved with confidence >= 0.9 -> Tier 0 (small, render-only);
- an entity resolved with confidence below 0.9 (thin or partial entry) -> Tier 1 (mid);
- an unknown proper noun (no KB concept) -> Tier 2 (large); its span is also flagged as a
  candidate for a KB addition.
The wanted tier is the highest any entity asks for. When it is not configured, the router uses
the highest configured tier below it and reports ``escalation_available = False``; the
pipeline logs that. Which tiers are configured comes from ``config/pre.yaml`` (US-PRE-E13-S06:
qwen3:4b / 8b / 14b for Tier 0 / 1 / 2).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from pre.concepts.resolver import Resolution

HIGH = 0.9
PARTIAL = 0.6
TIERS = (0, 1, 2)


@dataclass(frozen=True)
class TierChoice:
    """The tier to run (``tier``), the tier the entities asked for (``wanted``), why, whether
    that tier was configured, and the unknown spans to consider for the KB."""

    tier: int
    wanted: int
    reason: str
    escalation_available: bool
    kb_candidates: tuple[str, ...] = ()


def _wanted(resolution: Resolution) -> int:
    if resolution.canonical_id is None:
        return 2
    return 0 if resolution.confidence >= HIGH else 1


REASONS = {0: "all_high_confidence", 1: "partial_kb_entry", 2: "unknown_entity"}


def choose_tier(resolutions: Sequence[Resolution], available_tiers: Iterable[int]) -> TierChoice:
    """Choose the model tier for one request.

    Takes: the resolutions of ``resolver.resolve`` and the configured tiers (0 must be one).
    Returns: ``TierChoice``; depends only on the resolutions' canonical_id and confidence and on
    the configured tiers.
    """
    available = set(available_tiers)
    wanted = max((_wanted(r) for r in resolutions), default=0)
    tier = max(t for t in available if t <= wanted)
    reason = REASONS[wanted] if resolutions else "no_entities"
    candidates = tuple(dict.fromkeys(r.span for r in resolutions if r.canonical_id is None))
    return TierChoice(tier, wanted, reason, wanted in available, candidates)
