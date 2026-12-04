"""Criterion tests for the entity-interpretation check (US-PRE-E11-S04).

C1 is / is_NOT check. C2 the name alone fails. C3 a failure is logged with the missing and
violating attributes and routed to tier escalation (logged as not run when a higher tier is
configured, US-PRE-E13-S06).
C4 offline against the versioned KB.
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from pre.concepts.kb import load_kb
from pre.concepts.resolver import resolve
from pre.config import ModelSettings
from pre.eval.entity_check import check
from pre.llm.backend import FakeBackend, ModelInfo
from pre.pipeline import run
from pre.schema import LlmExpansion, RefineRequest
from tests.conftest import DIGEST, MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
KB = load_kb(REPO / "data" / "kb" / "concepts.yaml")
BASE = json.loads(VALID_REPLY)


def expansion(prompt: str) -> LlmExpansion:
    return LlmExpansion.model_validate(BASE | {"positive_prompt": prompt})


def test_is_attributes_present():
    text = "Zeus on Mount Olympus at dawn"
    output = expansion("Zeus, bearded god of thunder, on Mount Olympus at dawn")

    result = check(output, resolve(text, KB), KB, text)

    assert result.passed
    assert (result.missing, result.violating) == ({}, {})


def test_name_alone_fails():
    text = "Zeus on a mountain"
    output = expansion("Zeus, a warrior on a mountain")

    result = check(output, resolve(text, KB), KB, text)

    assert not result.passed
    assert result.missing == {"zeus": list(KB.concepts["zeus"].is_)}


def test_one_is_attribute_is_not_enough():
    text = "Zeus at dawn"

    result = check(expansion("Zeus, regal, at dawn"), resolve(text, KB), KB, text)

    assert "regal" not in result.missing["zeus"]
    assert not result.passed


def test_is_not_attribute_violates():
    text = "Hercules resting"
    output = expansion("Hercules, muscular demigod as a gladiator, resting")

    result = check(output, resolve(text, KB), KB, text)

    assert result.violating == {"hercules": ["gladiator"]}
    assert result.missing == {}


def test_is_not_named_by_user_is_allowed():
    text = "Hercules as a gladiator"
    output = expansion("Hercules as a gladiator, muscular demigod, wooden club")

    assert check(output, resolve(text, KB), KB, text).passed


@pytest.mark.parametrize("text", ["a red fox in the snow", ""])
def test_no_known_entity_passes(text):
    assert check(expansion("a red fox in the snow"), resolve(text, KB), KB, text).passed


def test_entry_with_fewer_than_two_is_needs_all(settings):
    kb = load_kb(settings.kb_path)
    text = "Zeus at dawn"
    single = kb.concepts["zeus"].__class__(
        **{**kb.concepts["zeus"].__dict__, "is_": ("god of thunder",)}
    )
    small = kb.__class__(**{**kb.__dict__, "concepts": {"zeus": single}})

    passed = check(expansion("Zeus, god of thunder"), resolve(text, small), small, text)
    failed = check(expansion("Zeus at dawn"), resolve(text, small), small, text)

    assert passed.passed
    assert failed.missing == {"zeus": ["god of thunder"]}


def test_failure_logged(settings, log):
    reply = json.dumps(BASE | {"positive_prompt": "Zeus, a generic warrior on a mountain"})

    output = run(
        RefineRequest(text="Zeus on a mountain"), settings, FakeBackend([reply], models=MODELS), log
    )

    failed = next(r for r in log.records if r["step"] == "entity_check")
    escalation = [r for r in log.records if r["step"] == "entity_check"][1]
    assert failed["decision"] == "failed"
    assert failed["data"]["missing"] == {"zeus": ["god of thunder", "lightning bolt", "bearded"]}
    assert failed["data"]["violating"] == {"zeus": ["generic warrior"]}
    assert (escalation["decision"], escalation["data"]) == ("escalation_unavailable", {"tier": 0})
    assert output.positive_prompt == "Zeus, a generic warrior on a mountain"


def test_pass_logged(settings, log):
    run(
        RefineRequest(text="Zeus at dawn"), settings, FakeBackend([VALID_REPLY], models=MODELS), log
    )

    record = next(r for r in log.records if r["step"] == "entity_check")
    assert (record["decision"], record["data"]) == ("passed", {"concepts": 1})


def test_failure_names_next_tier_when_configured(settings, log):
    reply = json.dumps(BASE | {"positive_prompt": "Zeus, a generic warrior on a mountain"})
    tier1 = ModelSettings(name="qwen3:8b", digest=DIGEST)
    models = MODELS | {"qwen3:8b": ModelInfo(digest=DIGEST, quantization="Q4_K_M")}

    run(
        RefineRequest(text="Zeus on a mountain"),
        replace(settings, tiers={1: tier1}),
        FakeBackend([reply], models=models),
        log,
    )

    escalation = [r for r in log.records if r["step"] == "entity_check"][1]
    assert (escalation["decision"], escalation["data"]) == (
        "escalation_not_run",
        {"tier": 0, "next_tier": 1},
    )
