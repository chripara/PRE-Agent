"""Tests for the refine pipeline (US-PRE-BASE-S00)."""

import json

import pytest

from pre.constants import LLM_OUTPUT_INVALID
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import VALID_REPLY


def test_run_returns_valid_output_with_fake_backend(settings, log):
    output = run(RefineRequest(text="Zeus on Olympus"), settings, FakeBackend([VALID_REPLY]), log)

    assert output.positive_prompt.startswith("Zeus")
    assert output.meta.model_name == "qwen3:14b"


def test_user_message_carries_text_ssa_and_controls(settings, log):
    backend = FakeBackend([VALID_REPLY])
    request = RefineRequest(text="a fox", ssa={"scene": "forest"}, controls={"lora": ["ink_v1"]})

    run(request, settings, backend, log)

    system, user = backend.calls[0]
    assert system == "Reply with JSON."
    assert json.loads(user)["ssa"] == {"scene": "forest"}
    assert json.loads(user)["controls"]["lora"] == ["ink_v1"]


@pytest.mark.parametrize("bad", ["not json", '{"positive_prompt": "x"}'])
def test_invalid_output_retried_once_then_succeeds(settings, log, bad):
    backend = FakeBackend([bad, VALID_REPLY])

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert len(backend.calls) == 2
    assert output.camera == "wide shot"


def test_invalid_output_retried_once_then_error(settings, log):
    backend = FakeBackend(["not json", "still not json", VALID_REPLY])

    with pytest.raises(PreError) as caught:
        run(RefineRequest(text="a fox"), settings, backend, log)

    assert caught.value.code == LLM_OUTPUT_INVALID
    assert len(backend.calls) == 2


def test_each_step_writes_decision_record(settings, log):
    run(RefineRequest(text="a fox"), settings, FakeBackend(["oops", VALID_REPLY]), log)

    steps = [(r["step"], r["decision"]) for r in log.records]
    assert steps == [
        ("input", "accepted"),
        ("validate", "rejected"),
        ("validate", "accepted"),
        ("output", "returned"),
    ]
    assert len({r["run_id"] for r in log.records}) == 1
