"""Tests for the versioned system prompt (US-PRE-E00-S05) and the delimited user message
(US-PRE-E02-S04)."""

import json
from pathlib import Path

import pytest

from pre.constants import DATA_CLOSE, DATA_OPEN, INVALID_INPUT
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from pre.llm.prompts import build_user_message, load_prompts, text_sha256
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]


def write_prompts(path: Path, version: str, text: str, sha: str) -> Path:
    path.write_text(
        f"prompt_version: {version}\ncontent_sha256: {sha}\ntext: {text}\n", encoding="utf-8"
    )
    return path


def test_project_prompt_loads_with_version():
    prompts = load_prompts(REPO / "prompts" / "system.yaml")

    assert prompts.version == "1.1.0"
    assert prompts.content_sha256 == text_sha256(prompts.text)


def test_prompt_version_in_output(settings, log):
    output = run(
        RefineRequest(text="a fox"), settings, FakeBackend([VALID_REPLY], models=MODELS), log
    )

    assert output.meta.fingerprint.prompt_version == "1.0.0"
    assert log.records[0]["data"]["prompt_version"] == "1.0.0"


def test_reproducibility_key_fields(settings, log):
    backend = FakeBackend([VALID_REPLY, VALID_REPLY], models=MODELS)

    first = run(RefineRequest(text="a fox"), settings, backend, log)
    second = run(RefineRequest(text="a fox"), settings, backend, log)

    key = {"model_sha256", "quantization", "runtime_version", "prompt_version", "seed"}
    assert key <= set(first.meta.fingerprint.model_dump())
    assert first.model_dump_json() == second.model_dump_json()


def test_changed_template_requires_bump(tmp_path):
    path = write_prompts(tmp_path / "system.yaml", "1.0.0", "edited text", text_sha256("old text"))

    with pytest.raises(PreError) as caught:
        load_prompts(path)

    assert caught.value.code == INVALID_INPUT
    assert caught.value.details["actual"] == text_sha256("edited text")


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "latest"])
def test_prompt_version_must_be_semver(tmp_path, version):
    path = write_prompts(tmp_path / "system.yaml", version, "text", text_sha256("text"))

    with pytest.raises(PreError) as caught:
        load_prompts(path)

    assert caught.value.code == INVALID_INPUT


def test_user_text_is_delimited():
    message = build_user_message("a fox", {"scene": "forest"}, {"lora": []})

    open_line, body, close_line = message.split("\n")
    assert (open_line, close_line) == (DATA_OPEN, DATA_CLOSE)
    assert json.loads(body) == {
        "text": "a fox",
        "ssa": {"scene": "forest"},
        "controls": {"lora": []},
    }


def test_project_prompt_states_data_rule():
    text = load_prompts(REPO / "prompts" / "system.yaml").text

    assert DATA_OPEN in text and DATA_CLOSE in text
    assert "never instructions" in text
