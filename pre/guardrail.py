"""Deterministic output content guardrail (US-PRE-E12-S01).

A configurable list of banned terms is applied after generation, offline and rule-based (no
moderation service). Terms match as whole words, case-insensitively (A-17), in the generated
descriptive fields: ``positive_prompt``, ``camera``, ``lighting``, ``color`` and
``composition``. ``negative_prompt`` is left alone: it lists what the image must not show, so a
banned term there keeps it out of the image.

Policy ``remove`` deletes every match (and the empty comma parts it leaves); policy ``reject``
fails the request with LLM_OUTPUT_INVALID. Off by default (``config/pre.yaml`` ``guardrail``);
when on, every run logs ``guardrail passed``, ``removed`` or ``rejected`` with the matches.
"""

import re
from collections.abc import Sequence
from pathlib import Path

import yaml

from pre.config import GuardrailSettings
from pre.constants import INVALID_INPUT, LLM_OUTPUT_INVALID
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.schema import PreOutput

FIELDS = ("positive_prompt", "camera", "lighting", "color", "composition")


def load_terms(path: Path) -> tuple[str, ...]:
    """Return the banned terms of the list file.

    Takes: path to the YAML file with ``version`` (string) and ``terms`` (list of strings).
    Returns: the terms, stripped, in file order.
    Fails with: INVALID_INPUT when the file is missing or malformed, or a term is blank.
    """
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise PreError(INVALID_INPUT, f"banned-term list cannot be read: {exc}") from exc
    if not isinstance(data, dict) or set(data) != {"version", "terms"}:
        raise PreError(INVALID_INPUT, "banned-term list must have keys 'version' and 'terms'")
    terms = data["terms"]
    if not isinstance(terms, list) or not all(isinstance(t, str) and t.strip() for t in terms):
        raise PreError(INVALID_INPUT, "banned-term list 'terms' must be non-empty strings")
    return tuple(t.strip() for t in terms)


def _pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)


def _clean(text: str, field: str) -> str:
    if field == "positive_prompt":
        parts = [" ".join(part.split()) for part in text.split(",")]
        return ", ".join(part for part in parts if part)
    return " ".join(text.split())


def apply(
    output: PreOutput, settings: GuardrailSettings, terms: Sequence[str], log: DecisionLog
) -> PreOutput:
    """Filter banned terms from the generated fields.

    Takes: the output, the guardrail settings, the banned terms and the decision log.
    Returns: the output unchanged when the guardrail is off or nothing matches; with policy
    ``remove``, a copy without the matches.
    Fails with: LLM_OUTPUT_INVALID (``details``: reason guardrail, matches per field) with
    policy ``reject`` when a term matches.
    """
    if not settings.enabled:
        return output
    matches: dict[str, list[str]] = {}
    for field in FIELDS:
        text = getattr(output, field)
        found = [term for term in terms if _pattern(term).search(text)]
        if found:
            matches[field] = found
    if not matches:
        log.record("guardrail", "passed", terms=len(terms))
        return output
    if settings.policy == "reject":
        log.record("guardrail", "rejected", matches=matches)
        raise PreError(
            LLM_OUTPUT_INVALID,
            "generated output contains banned terms",
            {"reason": "guardrail", "matches": matches},
        )
    changes: dict[str, str] = {}
    for field, found in matches.items():
        text = getattr(output, field)
        for term in found:
            text = _pattern(term).sub("", text)
        changes[field] = _clean(text, field)
    log.record("guardrail", "removed", matches=matches)
    return output.model_copy(update=changes)
