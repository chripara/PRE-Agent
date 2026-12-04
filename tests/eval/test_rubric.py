"""Tests for the expansion-quality rubric and harness (US-PRE-E11-S01)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pre.api import create_app
from pre.concepts.kb import load_kb
from pre.eval import harness
from pre.eval.rubric import CHECKS, RUBRIC_VERSION, score
from pre.llm.backend import FakeBackend
from pre.schema import LlmExpansion
from tests.conftest import MODELS

REPO = Path(__file__).resolve().parents[2]
KB = load_kb(REPO / "data" / "kb" / "concepts.yaml")
GOOD = {
    "positive_prompt": "Zeus, bearded god of thunder, lightning bolt, on Mount Olympus at dawn",
    "negative_prompt": "blurry",
    "camera": "wide shot",
    "lighting": "golden hour",
    "color": "warm",
    "composition": "rule of thirds",
    "lora": [],
    "controlnet": [],
    "style_presets": [],
}
FIXTURE = {"input": "Zeus at dawn", "must_contain": ["lightning|thunderbolt"]}


def expansion(**changes: str) -> LlmExpansion:
    return LlmExpansion.model_validate(GOOD | changes)


def test_rubric_checks():
    result = score(expansion(), FIXTURE, KB)

    assert result.checks == dict.fromkeys(CHECKS, True)
    assert (result.score, result.problems) == (1.0, {})


@pytest.mark.parametrize(
    ("changes", "fixture", "banned", "check", "problem"),
    [
        (
            {"positive_prompt": "a bearded, regal god of thunder with a thunderbolt"},
            FIXTURE,
            (),
            "subject_present",
            "zeus",
        ),
        ({}, FIXTURE | {"must_contain": ["eagle"]}, (), "subject_present", "eagle"),
        (
            {"positive_prompt": "Zeus as a hiker, bearded god of thunder, lightning"},
            FIXTURE,
            (),
            "no_contradiction",
            "hiker",
        ),
        ({"lighting": "  "}, FIXTURE, (), "required_fields", "lighting"),
        ({"negative_prompt": ""}, FIXTURE, (), "negatives_present", "negative_prompt"),
        ({}, FIXTURE, ("thunder",), "no_banned_or_duplicates", "thunder"),
        (
            {"positive_prompt": "Zeus, bearded god of thunder, lightning, Zeus"},
            FIXTURE,
            (),
            "no_banned_or_duplicates",
            "zeus",
        ),
    ],
)
def test_each_check_fails_on_its_rule(changes, fixture, banned, check, problem):
    result = score(expansion(**changes), fixture, KB, banned)

    assert not result.checks[check]
    assert problem in result.problems[check]
    assert result.score == 0.8333


def test_contradiction_allowed_when_user_names_it():
    fixture = {"input": "Zeus as a weary hiker", "must_contain": []}

    assert (
        score(
            expansion(positive_prompt="Zeus as a weary hiker, bearded god of thunder"), fixture, KB
        ).score
        == 1.0
    )


def test_project_fixtures_meet_pinned_baseline():
    report = harness.run_eval(
        harness.FIXTURES,
        KB,
        harness.load_baseline(harness.BASELINE),
        banned=harness.load_banned(harness.BANNED),
    )

    assert report.source == "replay"
    assert report.baseline is not None
    assert report.passed, report.reason


def test_aggregate_below_baseline_fails(tmp_path):
    case = json.loads((harness.FIXTURES / "zeus_dawn.json").read_text(encoding="utf-8"))
    weak = json.loads(case["fake_output"]) | {"negative_prompt": "", "camera": ""}
    (tmp_path / "weak.json").write_text(json.dumps(case | {"fake_output": json.dumps(weak)}))
    baseline = {"rubric_version": RUBRIC_VERSION, "aggregate": 1.0, "per_fixture": {}}

    report = harness.run_eval(tmp_path, KB, baseline)

    assert (report.aggregate, report.passed) == (0.6667, False)
    assert report.reason == "aggregate below baseline"
    assert harness.main(["--check-baseline", "--fixtures", str(tmp_path)]) == 1


def test_rubric_version_change_fails():
    baseline = {"rubric_version": "0.9.0", "aggregate": 0.0, "per_fixture": {}}

    report = harness.run_eval(harness.FIXTURES, KB, baseline)

    assert not report.passed
    assert "rubric version" in report.reason


def test_live_run_scores_pipeline_output(settings, log):
    cases = harness.load_fixtures(harness.FIXTURES)
    replies = [case["fake_output"] for case in cases.values()]
    backend = FakeBackend(replies, models=MODELS)

    report = harness.run_eval(harness.FIXTURES, KB, None, backend, settings)

    assert report.source == "live"
    assert len(backend.calls) == len(cases)
    assert set(report.per_fixture) == set(cases)


def test_eval_run_endpoint(settings, log):
    client = TestClient(create_app(settings, FakeBackend([], models=MODELS), log))

    response = client.post("/v1/eval/run", json={"live": False})

    assert response.status_code == 200
    body = response.json()
    assert (body["source"], body["passed"], body["baseline"]) == ("replay", True, 1.0)
    assert set(body["per_fixture"]) == set(harness.load_fixtures(harness.FIXTURES))


@pytest.mark.model
def test_live_quality_with_real_model():
    assert harness.main(["--check-baseline", "--live"]) == 0
