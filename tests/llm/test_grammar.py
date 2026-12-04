"""Tests for grammar-constrained decoding (US-PRE-E00-S06).

The fake backend cannot decode, so these tests prove what the engine controls: the schema is
derived from the model, checked in without drift, has the contract shape, and is sent on every
call. That the real model then only produces valid JSON is the opt-in ``model`` test.
"""

import json
from pathlib import Path

import pytest

from pre.config import load_settings
from pre.decision_log import DecisionLog
from pre.llm.backend import FakeBackend, OllamaBackend
from pre.llm.grammar import SNAPSHOT, build_format, output_json_schema, schema_text, write_snapshot
from pre.pipeline import run
from pre.schema import LlmExpansion, RefineRequest
from tests.conftest import MODELS, VALID_REPLY

FIXTURES = [
    "Zeus on Mount Olympus at dawn",
    "a red fox in a snowy forest",
    "cyberpunk street market at night, rain",
]


def test_grammar_matches_schema():
    assert json.loads(SNAPSHOT.read_text(encoding="utf-8")) == output_json_schema(), (
        "pre/llm/output.schema.json is stale: run `python -m pre.llm.grammar`"
    )


def test_snapshot_regenerated_byte_identical(tmp_path):
    fresh = tmp_path / "output.schema.json"

    write_snapshot(fresh)

    assert fresh.read_text(encoding="utf-8") == SNAPSHOT.read_text(encoding="utf-8")
    assert fresh.read_text(encoding="utf-8") == schema_text(output_json_schema())


def test_schema_has_contract_shape():
    schema = build_format()

    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == set(LlmExpansion.model_fields)
    assert "meta" not in schema["properties"]
    assert {"positive_prompt", "negative_prompt", "camera"} <= set(schema["required"])
    assert schema["$defs"]["LoraRef"]["additionalProperties"] is False


def test_grammar_supplied_every_call(settings, log):
    backend = FakeBackend(['{"positive_prompt": "x"}', VALID_REPLY], models=MODELS)

    run(RefineRequest(text="a fox"), settings, backend, log)

    assert backend.schemas == [build_format(), build_format()]


@pytest.mark.model
def test_real_model_output_valid_on_fixtures():
    settings = load_settings(Path(__file__).resolve().parents[2] / "config" / "pre.yaml")
    backend = OllamaBackend(settings)

    for text in FIXTURES:
        log = DecisionLog()
        run(RefineRequest(text=text), settings, backend, log)
        rejected = [r for r in log.records if r["decision"] == "rejected"]
        assert rejected == [], text
