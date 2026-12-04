"""Criterion tests for the output content guardrail (US-PRE-E12-S01).

C1 banned terms applied after generation, removed or rejected per policy. C2 offline and
rule-based (whole words, case-insensitive, A-17). C3 disabled by default; when on, decisions
are logged.
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from pre.config import GuardrailSettings, load_settings
from pre.constants import INVALID_INPUT, LLM_OUTPUT_INVALID
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.guardrail import apply, load_terms
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[1]
REPLY = json.loads(VALID_REPLY) | {
    "positive_prompt": "Zeus, bearded god of thunder, gore, on Mount Olympus at dawn",
    "negative_prompt": "blurry, gore",
    "lighting": "Gore-red light",
}


@pytest.fixture
def terms_file(tmp_path: Path) -> Path:
    path = tmp_path / "banned.yaml"
    path.write_text("version: 1.0.0\nterms: [gore]\n", encoding="utf-8")
    return path


def _run(settings, policy, terms_file, reply=REPLY, log=None):
    guard = GuardrailSettings(enabled=True, policy=policy, terms_path=terms_file)
    log = log if log is not None else DecisionLog()
    backend = FakeBackend([json.dumps(reply)], models=MODELS)
    request = RefineRequest(text="Zeus at dawn")
    return run(request, replace(settings, guardrail=guard), backend, log), log


def test_disabled_by_default(settings, log):
    project = load_settings(REPO / "config" / "pre.yaml")
    output = run(
        RefineRequest(text="Zeus at dawn"),
        settings,
        FakeBackend([json.dumps(REPLY)], models=MODELS),
        log,
    )

    assert not project.guardrail.enabled
    assert not settings.guardrail.enabled
    assert "gore" in output.positive_prompt
    assert not [r for r in log.records if r["step"] == "guardrail"]


def test_remove_policy(settings, terms_file):
    output, log = _run(settings, "remove", terms_file)

    assert output.positive_prompt == "Zeus, bearded god of thunder, on Mount Olympus at dawn"
    assert output.lighting == "-red light"
    assert output.negative_prompt == "blurry, gore"


def test_reject_policy(settings, terms_file):
    with pytest.raises(PreError) as caught:
        _run(settings, "reject", terms_file)

    assert caught.value.code == LLM_OUTPUT_INVALID
    assert caught.value.details["reason"] == "guardrail"
    assert caught.value.details["matches"] == {"positive_prompt": ["gore"], "lighting": ["gore"]}


def test_decisions_logged(settings, terms_file):
    _, removed = _run(settings, "remove", terms_file)
    _, passed = _run(settings, "remove", terms_file, json.loads(VALID_REPLY))

    removal = next(r for r in removed.records if r["step"] == "guardrail")
    clean = next(r for r in passed.records if r["step"] == "guardrail")
    assert removal["decision"] == "removed"
    assert removal["data"]["matches"] == {"positive_prompt": ["gore"], "lighting": ["gore"]}
    assert (clean["decision"], clean["data"]) == ("passed", {"terms": 1})


def test_reject_logged(settings, terms_file):
    log = DecisionLog()

    with pytest.raises(PreError):
        _run(settings, "reject", terms_file, log=log)

    records = [r for r in log.records if r["step"] == "guardrail"]
    assert [r["decision"] for r in records] == ["rejected"]


@pytest.mark.parametrize(
    ("text", "hit"),
    [("GORE everywhere", True), ("gorey details", False), ("a gorge", False), ("blood-gore", True)],
)
def test_whole_word_case_insensitive(settings, text, hit, log):
    output = run(
        RefineRequest(text="a fox"), settings, FakeBackend([VALID_REPLY], models=MODELS), log
    )
    output = output.model_copy(update={"positive_prompt": text})
    guard = GuardrailSettings(enabled=True, policy="remove", terms_path=None)

    cleaned = apply(output, guard, ("gore",), DecisionLog())

    assert (cleaned.positive_prompt != text) is hit


def test_project_terms_file_loads():
    assert load_terms(REPO / "data" / "banned_terms.yaml") == ()


@pytest.mark.parametrize(
    "content", ["terms: [gore]\n", "version: 1.0.0\nterms: gore\n", "version: 1.0.0\nterms: ['']\n"]
)
def test_malformed_terms_file_rejected(tmp_path, content):
    path = tmp_path / "banned.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_terms(path)

    assert caught.value.code == INVALID_INPUT


@pytest.mark.parametrize(
    "section",
    [
        "guardrail: {enabled: yes-please, policy: remove, terms_path: b.yaml}\n",
        "guardrail: {enabled: true, policy: blur, terms_path: b.yaml}\n",
        "guardrail: {enabled: true, policy: remove, terms_path: null}\n",
        "guardrail: {enabled: false}\n",
    ],
)
def test_bad_guardrail_config_rejected(tmp_path, section):
    good = (REPO / "config" / "pre.yaml").read_text(encoding="utf-8")
    config = good[: good.index("guardrail:")] + section
    (tmp_path / "pre.yaml").write_text(config, encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_settings(tmp_path / "pre.yaml")

    assert caught.value.code == INVALID_INPUT
