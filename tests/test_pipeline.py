"""Tests for the refine pipeline (US-PRE-BASE-S00, integrity US-PRE-E00-S07, lock US-PRE-E00-S08,
retry policy US-PRE-E00-S06, JSON extraction US-PRE-E10-S02, token budget US-PRE-E00-S09,
sanitization US-PRE-E02-S04,
catalog grounding US-PRE-E07-S03, KB version US-PRE-E13-S01,
concept resolution US-PRE-E13-S02, grounding block US-PRE-E13-S03,
model tiering US-PRE-E13-S04)."""

import json

import pytest

from pre.constants import INVALID_INPUT, LLM_OUTPUT_INVALID, MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm.backend import FakeBackend, ModelInfo
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import DIGEST, MODELS, VALID_REPLY


def test_run_returns_valid_output_with_fake_backend(settings, log):
    output = run(
        RefineRequest(text="Zeus on Olympus"),
        settings,
        FakeBackend([VALID_REPLY], models=MODELS),
        log,
    )

    assert output.positive_prompt.startswith("Zeus")
    assert output.meta.fingerprint.model_name == "qwen3:14b"
    assert output.meta.fingerprint.model_sha256 == DIGEST


def test_user_message_carries_text_ssa_and_controls(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)
    request = RefineRequest(text="a fox", ssa={"scene": "forest"}, controls={"lora": ["ink_v1"]})

    run(request, settings, backend, log)

    system, user = backend.calls[0]
    data = json.loads(user.splitlines()[1])
    assert system == "Reply with JSON."
    assert data["ssa"] == {"scene": "forest"}
    assert data["controls"]["lora"] == ["ink_v1"]


INVALID = '{"positive_prompt": "x"}'


def test_invalid_output_retried_once_then_succeeds(settings, log):
    backend = FakeBackend([INVALID, VALID_REPLY], models=MODELS)

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert len(backend.calls) == 2
    assert output.camera == "wide shot"


def test_invalid_output_retried_once_then_error(settings, log):
    backend = FakeBackend([INVALID, INVALID, VALID_REPLY], models=MODELS)

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="a fox"), settings, backend, log)

    assert caught.value.code == LLM_OUTPUT_INVALID
    assert caught.value.details["structural"] is False
    assert len(backend.calls) == 2


def test_no_json_object_retried_once_then_error(settings, log):
    backend = FakeBackend(["not json", "still no object", VALID_REPLY], models=MODELS)

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="a fox"), settings, backend, log)

    assert caught.value.code == LLM_OUTPUT_INVALID
    assert caught.value.details == {"errors": ["NoJsonObject", "NoJsonObject"], "structural": True}
    assert len(backend.calls) == 2


def test_noisy_reply_recovered_without_retry(settings, log):
    backend = FakeBackend([f"Here it is:\n```json\n{VALID_REPLY}\n```", VALID_REPLY], models=MODELS)

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert output.camera == "wide shot"
    assert len(backend.calls) == 1


def test_double_object_logged_first_wins(settings, log):
    backend = FakeBackend([VALID_REPLY + "\n" + INVALID], models=MODELS)

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert output.camera == "wide shot"
    record = next(r for r in log.records if r["step"] == "extract")
    assert (record["decision"], record["data"]["objects"]) == ("first_object_wins", 2)


def test_each_step_writes_decision_record(settings, log):
    run(
        RefineRequest(text="a fox"),
        settings,
        FakeBackend([INVALID, VALID_REPLY], models=MODELS),
        log,
    )

    steps = [(r["step"], r["decision"]) for r in log.records]
    assert steps == [
        ("integrity", "verified"),
        ("inference", "locked"),
        ("input", "accepted"),
        ("kb", "loaded"),
        ("sanitize", "checked"),
        ("resolve", "resolved"),
        ("grounding", "built"),
        ("tier", "chosen"),
        ("budget", "measured"),
        ("validate", "rejected"),
        ("validate", "accepted"),
        ("catalog", "grounded"),
        ("entity_check", "passed"),
        ("output", "returned"),
    ]
    assert len({r["run_id"] for r in log.records}) == 1


def test_fingerprint_logged_with_run(settings, log):
    run(RefineRequest(text="a fox"), settings, FakeBackend([VALID_REPLY], models=MODELS), log)

    data = log.records[0]["data"]
    assert data["model_sha256"] == DIGEST
    assert data["seed"] == 42
    assert set(data) == {
        "model_name",
        "model_sha256",
        "quantization",
        "runtime",
        "runtime_version",
        "prompt_version",
        "seed",
    }


def test_wrong_model_logged_and_stops_before_generation(settings, log):
    other = {"qwen3:14b": ModelInfo(digest="b" * 64, quantization="Q4_K_M")}
    backend = FakeBackend([VALID_REPLY], models=other)

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="a fox"), settings, backend, log)

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert backend.calls == []
    record = log.records[0]
    assert (record["step"], record["decision"]) == ("integrity", "rejected")
    assert (record["data"]["expected"], record["data"]["actual"]) == (DIGEST, "b" * 64)


def test_locked_inference_values_logged_per_run(settings, log):
    run(RefineRequest(text="a fox"), settings, FakeBackend([VALID_REPLY], models=MODELS), log)

    record = log.records[1]
    assert (record["step"], record["decision"]) == ("inference", "locked")
    assert record["data"]["temperature"] == 0.0
    assert record["data"]["num_ctx"] == 8192


def test_overflowing_text_fails_before_generation(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)
    request = RefineRequest(text="word " * 8000)

    with pytest.raises(PreError) as caught:
        run(request, settings, backend, log)

    assert caught.value.code == INVALID_INPUT
    assert caught.value.details["reason"] == "context_overflow"
    assert backend.calls == []
