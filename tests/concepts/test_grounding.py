"""Tests for the authoritative grounding block (US-PRE-E13-S03)."""

import json
from pathlib import Path

from pre.concepts.grounding import Grounding, grounding_block
from pre.concepts.kb import load_kb
from pre.concepts.resolver import resolve
from pre.constants import DATA_CLOSE, DATA_OPEN
from pre.llm.backend import FakeBackend
from pre.llm.prompts import load_prompts
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
KB = load_kb(REPO / "data" / "kb" / "concepts.yaml")
HERCULES = (
    "AUTHORITATIVE CONCEPT: hercules (Hercules, Heracles, Herakles)"
    " | is: demigod, Nemean lion skin, wooden club, muscular, son of Zeus"
    " | is_NOT: generic warrior, gladiator, bodybuilder"
)
ZEUS_IS = (
    "AUTHORITATIVE CONCEPT: zeus (Zeus)"
    " | is: god of thunder, lightning bolt, bearded, regal, Olympian, eagle"
)


def block(text: str) -> Grounding:
    return grounding_block(resolve(text, KB), KB, text)


def data_section(user: str) -> dict:
    head, body, tail = user.split("\n")
    assert (head, tail) == (DATA_OPEN, DATA_CLOSE)
    return json.loads(body)


def test_block_per_entity():
    grounding = block("Herakles fights beside Zeus and Athena, then Hercules rests")

    assert grounding.text == "\n".join(
        [HERCULES, ZEUS_IS + " | is_NOT: generic warrior, hiker, mountaineer"]
    )
    assert grounding.concepts == ("hercules", "zeus")
    assert grounding.skipped == {}


def test_no_block_without_resolved_entity():
    assert block("Athena in a quiet forest") == Grounding(None)


def test_priority_rule_in_prompt():
    prompts = load_prompts(REPO / "prompts" / "system.yaml")

    assert prompts.version == "1.3.0"
    assert "AUTHORITATIVE CONCEPT" in prompts.text
    flat = " ".join(prompts.text.split())
    assert "the user's explicit text wins, then grounding, then your own memory" in flat
    assert "Grounding never changes the subject, scene or anything else the user stated" in flat


def test_user_scene_not_overridden():
    grounding = block("Zeus as a weary hiker on a mountain trail")

    assert grounding.text == ZEUS_IS + " | is_NOT: generic warrior, mountaineer"
    assert grounding.skipped == {"zeus": ["hiker"]}


def test_block_in_context_and_user_text_unchanged(settings, log):
    text = "Zeus as a generic warrior meets Herakles"
    backend = FakeBackend([VALID_REPLY], models=MODELS)

    run(RefineRequest(text=text), settings, backend, log)

    data = data_section(backend.calls[0][1])
    assert data["text"] == text
    assert (
        data["grounding"]
        == "AUTHORITATIVE CONCEPT: zeus (Zeus) | is: god of thunder, lightning bolt, bearded"
    )
    record = next(r for r in log.records if r["step"] == "grounding")
    assert record["decision"] == "built"
    assert record["data"] == {"concepts": ["zeus"], "skipped": {"zeus": ["generic warrior"]}}


def test_no_grounding_field_without_entities(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)

    run(RefineRequest(text="a fox in the snow"), settings, backend, log)

    assert "grounding" not in data_section(backend.calls[0][1])
