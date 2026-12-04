"""Versioned system prompt (US-PRE-E00-S05).

``prompts/system.yaml`` holds ``prompt_version`` (semver), ``content_sha256`` and ``text``.
``load_prompts`` refuses a file whose text does not match its recorded hash, so an edit
cannot slip in silently: it has to come with a new hash, and the golden gate
(tests/test_golden_gate.py) fails until the version is bumped and the fixtures are
regenerated. The version goes into the fingerprint (output, decision log, health).
"""

# >>> STORY-GUIDE  US-PRE-E02-S04 - Prompt-injection resistance
# Purpose:       Wrap user text and SSA in data delimiters.
# Build:         build_user_message(text, ssa, controls) using DATA_OPEN/DATA_CLOSE.
# Contract:      build_user_message(...) -> str.
# Pattern:       Function.
# Collaborates:  constants.py, sanitize.py.
# Tests:         tests/llm/test_prompts.py::test_user_text_is_delimited
# Assumptions:   Q-15.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S03 - Authoritative grounding block
# Purpose:       Insert grounding blocks between system prompt and user data.
# Build:         build_user_message accepts grounding text.
# Contract:      grounding: str | None.
# Pattern:       Function parameter.
# Collaborates:  concepts/grounding.py, llm/budget.py.
# Tests:         tests/concepts/test_grounding.py
# Assumptions:   Q-12.
# <<< STORY-GUIDE

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from pre.constants import INVALID_INPUT
from pre.errors import PreError

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True)
class PromptSet:
    """The active system prompt and its pinned version."""

    version: str
    text: str
    content_sha256: str


def text_sha256(text: str) -> str:
    """Return the sha256 hex digest of the UTF-8 text (the value stored as ``content_sha256``)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_prompts(path: Path) -> PromptSet:
    """Load the versioned system prompt and check that it was not edited silently.

    Takes: path to ``system.yaml``.
    Returns: ``PromptSet(version, text, content_sha256)``.
    Fails with: ``PreError(INVALID_INPUT)`` when ``text`` is empty, ``prompt_version`` is not
    semver, or the text's sha256 differs from ``content_sha256`` (``details``: version,
    expected, actual), meaning the template changed without a version bump.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        data = {}
    text, version, recorded = (
        data.get("text"),
        data.get("prompt_version"),
        data.get("content_sha256"),
    )
    if not isinstance(text, str) or not text.strip():
        raise PreError(INVALID_INPUT, f"no system prompt text in {path}")
    if not isinstance(version, str) or not SEMVER.match(version):
        raise PreError(INVALID_INPUT, f"prompt_version in {path} must be semver like 1.0.0")
    actual = text_sha256(text)
    if actual != recorded:
        raise PreError(
            INVALID_INPUT,
            "template changed without prompt_version bump",
            {"version": version, "expected": recorded, "actual": actual},
        )
    return PromptSet(version=version, text=text, content_sha256=actual)
