"""Tests for confidence-based model tiering (US-PRE-E13-S04)."""

from pathlib import Path

import pytest

from pre.concepts.resolver import Resolution
from pre.concepts.tiering import TierChoice, choose_tier
from pre.config import load_settings
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
ZEUS = Resolution("Zeus", 0, 4, "zeus", 1.0, "exact")
THIN = Resolution("Herc", 9, 13, "hercules", 0.7, "alias")
ATHENA = Resolution("Athena", 18, 24, None, 0.0, "unknown")
ALL_TIERS = (0, 1, 2)


def test_high_confidence_tier0():
    assert choose_tier([ZEUS], ALL_TIERS) == TierChoice(0, 0, "all_high_confidence", True)
    assert choose_tier([], ALL_TIERS) == TierChoice(0, 0, "no_entities", True)


def test_partial_tier1():
    assert choose_tier([ZEUS, THIN], ALL_TIERS) == TierChoice(1, 1, "partial_kb_entry", True)


def test_unknown_tier2():
    choice = choose_tier([ATHENA, ZEUS, THIN, ATHENA], ALL_TIERS)

    assert choice == TierChoice(2, 2, "unknown_entity", True, ("Athena",))


def test_choice_is_pure():
    resolutions = [ZEUS, THIN]

    assert choose_tier(resolutions, [2, 0, 1]) == choose_tier(list(resolutions), ALL_TIERS)
    assert resolutions == [ZEUS, THIN]


def test_missing_tier_falls_back_to_highest_configured():
    assert choose_tier([ATHENA], (0, 1)) == TierChoice(1, 2, "unknown_entity", False, ("Athena",))
    assert choose_tier([THIN], (0,)) == TierChoice(0, 1, "partial_kb_entry", False)


def test_single_model_fallback_logged(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)

    output = run(RefineRequest(text="Zeus meets Athena"), settings, backend, log)

    assert output.meta.model_tier == 0
    tier = [r for r in log.records if r["step"] == "tier"]
    assert [(r["decision"], r["data"]) for r in tier] == [
        (
            "chosen",
            {
                "tier": 0,
                "wanted": 2,
                "reason": "unknown_entity",
                "model": "qwen3:14b",
                "kb_candidates": ["Athena"],
            },
        ),
        ("escalation_unavailable", {"wanted": 2, "used": 0}),
    ]


def test_no_escalation_record_when_tier_available(settings, log):
    run(
        RefineRequest(text="Zeus at dawn"), settings, FakeBackend([VALID_REPLY], models=MODELS), log
    )

    assert [r["decision"] for r in log.records if r["step"] == "tier"] == ["chosen"]


def test_project_config_has_three_tiers():
    settings = load_settings(REPO / "config" / "pre.yaml")

    assert settings.available_tiers() == (0, 1, 2)
    assert settings.model_for(0) == settings.model
    assert [settings.model_for(t).name for t in (0, 1, 2)] == ["qwen3:4b", "qwen3:8b", "qwen3:14b"]


def test_tier_without_name_rejected(tmp_path):
    text = (REPO / "config" / "pre.yaml").read_text(encoding="utf-8")
    config = tmp_path / "pre.yaml"
    config.write_text(text.replace("    name: qwen3:8b\n", ""), encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_settings(config)

    assert "tiers.1" in caught.value.message
