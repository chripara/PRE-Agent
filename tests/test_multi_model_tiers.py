"""Criterion tests for multi-model tiers (US-PRE-E13-S06).

C1 config: three tiers, each {name, digest} (tests/test_config.py, tests/concepts/test_tiering.py).
C2 the chosen tier's model generates: Tier 0 qwen3:4b, Tier 1 qwen3:8b for a partial KB entry,
Tier 2 qwen3:14b for an unknown name; token counting uses the same model; meta carries that
model's fingerprint and the tier.
C3 fail closed: a higher tier whose digest is not pinned or differs stops the run with
MODEL_INCOMPATIBLE before any generation; the rejection is logged with the tier.
C4 an unconfigured tier still falls back to the highest configured one below it.
C5 health reports each configured higher tier (fingerprint or error) without failing.
C6 the real three-model demo is opt-in (``pytest -m model``) and needs all three digests.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from pre.config import ModelSettings, Settings, load_settings
from pre.constants import MODEL_INCOMPATIBLE
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.health import health
from pre.llm.backend import FakeBackend, ModelInfo, OllamaBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import DIGEST, MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[1]
SMALL, MID, LARGE = "qwen3:4b", "qwen3:8b", "qwen3:14b"
MID_DIGEST, LARGE_DIGEST = "b" * 64, "c" * 64
PARTIAL_ENTRY = """  - canonical_id: pegasus
    aliases: [Pegasus]
    category: greek_creature
    is: [winged horse, white]
    is_NOT: [unicorn]
    confidence: 0.7
"""


class CountingBackend(FakeBackend):
    """Fake backend that also records the model of every token count."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.counted_models: list[str | None] = []

    def count_tokens(self, system: str, user: str, model: str | None = None) -> int:
        self.counted_models.append(model)
        return super().count_tokens(system, user, model)


@pytest.fixture
def tiered(settings: Settings) -> Settings:
    """Three tiers (small / mid / large) and a KB with one partial entry (Tier 1)."""
    settings.kb_path.write_text(
        settings.kb_path.read_text(encoding="utf-8") + PARTIAL_ENTRY, encoding="utf-8"
    )
    return replace(
        settings,
        model=ModelSettings(SMALL, DIGEST),
        tiers={1: ModelSettings(MID, MID_DIGEST), 2: ModelSettings(LARGE, LARGE_DIGEST)},
    )


def installed() -> dict[str, ModelInfo]:
    return {
        SMALL: ModelInfo(DIGEST, "Q4_K_M"),
        MID: ModelInfo(MID_DIGEST, "Q4_K_M"),
        LARGE: ModelInfo(LARGE_DIGEST, "Q4_K_M"),
    }


@pytest.mark.parametrize(
    ("text", "tier", "model", "digest"),
    [
        ("Zeus at dawn", 0, SMALL, DIGEST),
        ("Pegasus over the sea", 1, MID, MID_DIGEST),
        ("Athena in a temple", 2, LARGE, LARGE_DIGEST),
    ],
)
def test_chosen_tier_model_generates(tiered, log, text, tier, model, digest):
    backend = CountingBackend([VALID_REPLY], models=installed())

    output = run(RefineRequest(text=text), tiered, backend, log)

    assert output.meta.model_tier == tier
    assert output.meta.fingerprint.model_name == model
    assert output.meta.fingerprint.model_sha256 == digest
    assert backend.used_models == [model]
    assert set(backend.counted_models) == {model}
    assert all(entity.model_tier == tier for entity in output.entities)
    returned = next(r for r in log.records if r["step"] == "output")
    assert returned["data"] == {"model": model, "tier": tier}


def test_higher_tier_verified_and_logged(tiered, log):
    run(
        RefineRequest(text="Athena in a temple"),
        tiered,
        FakeBackend([VALID_REPLY], models=installed()),
        log,
    )

    verified = [
        r["data"] for r in log.records if (r["step"], r["decision"]) == ("integrity", "verified")
    ]
    assert [(v.get("tier"), v["model_name"]) for v in verified] == [(None, SMALL), (2, LARGE)]


@pytest.mark.parametrize(
    "models",
    [
        installed() | {LARGE: ModelInfo("d" * 64, "Q4_K_M")},
        {SMALL: ModelInfo(DIGEST, "Q4_K_M"), MID: ModelInfo(MID_DIGEST, "Q4_K_M")},
    ],
    ids=["digest_differs", "not_pulled"],
)
def test_higher_tier_fails_closed_before_generation(tiered, log, models):
    backend = FakeBackend([VALID_REPLY], models=models)

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="Athena in a temple"), tiered, backend, log)

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert backend.calls == []
    rejected = log.records[-1]
    assert (rejected["step"], rejected["decision"]) == ("integrity", "rejected")
    assert rejected["data"]["tier"] == 2
    assert rejected["data"]["model"] == LARGE


def test_unpinned_tier_fails_closed(tiered, log):
    unpinned = replace(tiered, tiers={**tiered.tiers, 1: ModelSettings(MID, None)})
    backend = FakeBackend([VALID_REPLY], models=installed())

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="Pegasus over the sea"), unpinned, backend, log)

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert backend.calls == []


def test_tier0_request_ignores_unpinned_higher_tiers(tiered, log):
    unpinned = replace(tiered, tiers={1: ModelSettings(MID, None), 2: ModelSettings(LARGE, None)})

    output = run(
        RefineRequest(text="Zeus at dawn"),
        unpinned,
        FakeBackend([VALID_REPLY], models=installed()),
        log,
    )

    assert output.meta.model_tier == 0


def test_missing_tier_falls_back_to_configured_mid(tiered, log):
    mid_only = replace(tiered, tiers={1: tiered.tiers[1]})
    backend = FakeBackend([VALID_REPLY], models=installed())

    output = run(RefineRequest(text="Athena in a temple"), mid_only, backend, log)

    assert output.meta.model_tier == 1
    assert backend.used_models == [MID]
    unavailable = next(r for r in log.records if r["decision"] == "escalation_unavailable")
    assert unavailable["data"] == {"wanted": 2, "used": 1}


def test_health_reports_tiers(tiered):
    models = installed() | {LARGE: ModelInfo("d" * 64, "Q4_K_M")}

    report = health(tiered, FakeBackend([], models=models))

    assert report["status"] == "ok"
    assert report["fingerprint"]["model_name"] == SMALL
    assert report["tiers"]["1"]["fingerprint"]["model_name"] == MID
    assert report["tiers"]["2"]["error"]["code"] == MODEL_INCOMPATIBLE
    assert report["tiers"]["2"]["error"]["details"]["actual"] == "d" * 64


def test_health_without_higher_tiers_has_empty_tiers(settings):
    assert health(settings, FakeBackend([], models=MODELS))["tiers"] == {}


@pytest.mark.model
def test_three_model_demo_with_real_models(tmp_path):
    """Runs one request per tier on the real Ollama: needs qwen3:4b, 8b and 14b pulled and their
    digests set in config/pre.yaml. The partial entry lives in a temporary copy of the KB, so the
    production KB is unchanged."""
    real = load_settings(REPO / "config" / "pre.yaml")
    kb = tmp_path / "concepts.yaml"
    kb.write_text(real.kb_path.read_text(encoding="utf-8") + PARTIAL_ENTRY, encoding="utf-8")
    settings = replace(real, kb_path=kb, decision_log_path=None)
    backend = OllamaBackend(settings)

    for text, tier in [
        ("Zeus at dawn", 0),
        ("Pegasus over the sea", 1),
        ("Athena in a temple", 2),
    ]:
        output = run(RefineRequest(text=text), settings, backend, DecisionLog())
        assert output.meta.model_tier == tier
        assert output.meta.fingerprint.model_name == settings.model_for(tier).name
