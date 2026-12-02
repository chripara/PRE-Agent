"""Tests for the token budget (US-PRE-E00-S09). The fake backend counts words."""

from pathlib import Path

import pytest

from pre.config import load_settings
from pre.constants import INVALID_INPUT
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.llm.backend import FakeBackend, OllamaBackend
from pre.llm.budget import ContextParts, fit

SYSTEM = "one two three four"
FULL = ContextParts(
    system=SYSTEM,
    text="a fox",
    controls={"lora": ["ink_v1"]},
    ssa={"scene": "deep winter forest at night with snow"},
    grounding="fox: red canid, bushy tail",
    preset_notes="ink style notes go here",
)


def tokens(parts: ContextParts) -> int:
    return FakeBackend([]).count_tokens(parts.system, parts.user_message())


def dropped(log: DecisionLog) -> list[str]:
    return [r["data"]["part"] for r in log.records if r["decision"] == "dropped"]


def test_total_counts_all_parts():
    log = DecisionLog()

    result = fit(FULL, n_ctx=1000, reserved=100, backend=FakeBackend([]), log=log)

    assert result == FULL
    record = log.records[0]
    assert (record["step"], record["decision"]) == ("budget", "measured")
    assert record["data"] == {"tokens": tokens(FULL), "limit": 900, "n_ctx": 1000, "reserved": 100}


def test_reduction_order():
    log = DecisionLog()
    bare = ContextParts(system=SYSTEM, text="a fox")

    result = fit(FULL, n_ctx=tokens(bare) + 10, reserved=10, backend=FakeBackend([]), log=log)

    assert dropped(log) == ["preset_notes", "ssa", "grounding", "controls"]
    assert result == bare


def test_stops_dropping_once_it_fits():
    log = DecisionLog()
    without_notes = ContextParts(**{**FULL.__dict__, "preset_notes": None})

    result = fit(FULL, n_ctx=tokens(without_notes), reserved=0, backend=FakeBackend([]), log=log)

    assert dropped(log) == ["preset_notes"]
    assert result == without_notes


def test_system_prompt_never_cut():
    log = DecisionLog()

    result = fit(FULL, n_ctx=tokens(FULL) - 1, reserved=0, backend=FakeBackend([]), log=log)

    assert result.system == SYSTEM
    assert result.text == "a fox"


def test_user_text_overflow_invalid_input():
    log = DecisionLog()
    long = ContextParts(system=SYSTEM, text="word " * 50)

    with pytest.raises(PreError) as caught:
        fit(long, n_ctx=40, reserved=10, backend=FakeBackend([]), log=log)

    assert caught.value.code == INVALID_INPUT
    assert caught.value.details == {
        "reason": "context_overflow",
        "tokens": tokens(long),
        "limit": 30,
    }
    assert log.records[-1]["decision"] == "overflow"


def test_same_parts_same_message():
    assert FULL.user_message() == FULL.user_message()
    assert ContextParts(system=SYSTEM, text="x").user_message() == (
        '<<<USER_DATA>>>\n{"controls": {}, "ssa": {}, "text": "x"}\n<<<END_USER_DATA>>>'
    )


@pytest.mark.model
def test_real_token_count_is_stable():
    """Ollama may reuse a cached prompt prefix; the count must still cover the whole prompt."""
    settings = load_settings(Path(__file__).resolve().parents[2] / "config" / "pre.yaml")
    backend = OllamaBackend(settings)
    user = FULL.user_message()

    first = backend.count_tokens(SYSTEM, user)
    second = backend.count_tokens(SYSTEM, user)

    assert first == second > len(user.split())
