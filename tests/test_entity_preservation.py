"""Tests for named-entity iconic-attribute preservation (US-PRE-E01-S06).

The system prompt carries the rule (C1); the fixtures in tests/fixtures/entities/ check the
expanded ``positive_prompt`` by keyword presence (A-10): Hercules and Zeus keep their iconic
attributes, and a generic stand-in expansion fails (C2). KB authority (C4) is delivered by
US-PRE-E13-S03 (Q-9): see tests/concepts/test_grounding.py.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from pre.config import Settings, load_settings
from pre.decision_log import DecisionLog
from pre.llm.backend import FakeBackend, OllamaBackend
from pre.llm.prompts import load_prompts
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS

REPO = Path(__file__).resolve().parents[1]
CASES = {
    path.stem: json.loads(path.read_text(encoding="utf-8"))
    for path in sorted((REPO / "tests" / "fixtures" / "entities").glob("*.json"))
}
PASSING = sorted(name for name, case in CASES.items() if case["expect"] == "pass")


def entity_problems(text: str, case: dict[str, Any]) -> list[str]:
    """Return the missing ``must_contain`` and present ``must_not_contain`` terms (lowercase)."""
    lowered = text.lower()
    missing = [
        f"missing: {term}"
        for term in case["must_contain"]
        if not any(alt in lowered for alt in term.lower().split("|"))
    ]
    banned = [
        f"present: {term}"
        for term in case["must_not_contain"]
        if any(alt in lowered for alt in term.lower().split("|"))
    ]
    return missing + banned


def expand(case: dict[str, Any], settings: Settings) -> str:
    """Run the pipeline with the fixture's fake reply and return ``positive_prompt``."""
    backend = FakeBackend([case["fake_output"]], models=MODELS)
    output = run(RefineRequest(text=case["input"]), settings, backend, DecisionLog())
    return output.positive_prompt


def test_system_prompt_has_entity_rule():
    text = load_prompts(REPO / "prompts" / "system.yaml").text.lower()

    assert "character, deity or other known figure" in text
    assert "iconic attributes (weapons, appearance, powers," in text
    assert "never reduce a named figure to a generic descriptor" in text


def test_hercules_fixture(settings):
    assert entity_problems(expand(CASES["hercules"], settings), CASES["hercules"]) == []


def test_zeus_fixture(settings):
    assert entity_problems(expand(CASES["zeus"], settings), CASES["zeus"]) == []


def test_generic_expansion_fails(settings):
    case = CASES["generic_warrior"]

    problems = entity_problems(expand(case, settings), case)

    assert case["expect"] == "fail"
    assert "missing: zeus" in problems and "present: generic warrior" in problems


def test_every_fixture_matches_its_expectation(settings):
    for name, case in CASES.items():
        passed = entity_problems(expand(case, settings), case) == []
        assert passed == (case["expect"] == "pass"), name


@pytest.mark.model
@pytest.mark.parametrize("name", PASSING)
def test_entity_fixture_with_real_model(name):
    case = CASES[name]
    settings = load_settings(REPO / "config" / "pre.yaml")

    output = run(
        RefineRequest(text=case["input"]), settings, OllamaBackend(settings), DecisionLog()
    )

    assert entity_problems(output.positive_prompt, case) == []
