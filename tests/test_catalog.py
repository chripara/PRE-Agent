"""Tests for catalog grounding (US-PRE-E07-S03)."""

import json
from pathlib import Path

import pytest

from pre.catalog import Catalog, check_requested, ground, load_catalog
from pre.constants import INVALID_INPUT, RESOURCE_NOT_FOUND
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import Controls, RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[1]
FIXTURES = sorted((REPO / "tests" / "fixtures" / "catalog").glob("*.json"))


def reply(**resources: object) -> str:
    data = json.loads(VALID_REPLY)
    data.update(resources)
    return json.dumps(data)


def grounded(log: DecisionLog) -> dict:
    return next(
        r["data"] for r in log.records if (r["step"], r["decision"]) == ("catalog", "grounded")
    )


def test_project_catalog_loads():
    catalog = load_catalog(REPO / "data" / "catalog.yaml")

    assert catalog.version
    assert catalog.loras and catalog.controlnet_types and catalog.style_presets


@pytest.mark.parametrize(
    "bad",
    [
        "catalog_version: 1\nloras: []\ncontrolnet_types: []\nstyle_presets: []\n",
        "catalog_version: '1'\nloras: [x]\ncontrolnet_types: []\nstyle_presets: []\n",
        "catalog_version: '1'\nloras: [{id: ''}]\ncontrolnet_types: []\nstyle_presets: []\n",
        "catalog_version: '1'\nloras: []\ncontrolnet_types: []\n",
        "catalog_version: '1'\nloras: []\ncontrolnet_types: [3]\nstyle_presets: []\n",
    ],
)
def test_malformed_catalog_rejected(tmp_path, bad):
    (tmp_path / "catalog.yaml").write_text(bad, encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_catalog(tmp_path / "catalog.yaml")

    assert caught.value.code == INVALID_INPUT


def test_unknown_lora_is_dropped_and_logged(settings, log):
    backend = FakeBackend(
        [reply(lora=[{"id": "made_up", "weight": 1.0}, {"id": "film_grain", "weight": 0.5}])],
        models=MODELS,
    )

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert [ref.id for ref in output.lora] == ["film_grain"]
    assert grounded(log) == {"catalog_version": "test-1", "dropped": {"lora": ["made_up"]}}


def test_unknown_controlnet_and_preset_dropped_order_kept(settings, log):
    backend = FakeBackend(
        [
            reply(
                controlnet=[{"type": "depth"}, {"type": "xray"}, {"type": "canny"}],
                style_presets=["vapor", "cinematic"],
            )
        ],
        models=MODELS,
    )

    output = run(RefineRequest(text="a fox"), settings, backend, log)

    assert [ref.type for ref in output.controlnet] == ["depth", "canny"]
    assert output.style_presets == ["cinematic"]
    assert grounded(log)["dropped"] == {"controlnet": ["xray"], "style_presets": ["vapor"]}


def test_clean_output_logs_empty_dropped(settings, log):
    run(RefineRequest(text="a fox"), settings, FakeBackend([VALID_REPLY], models=MODELS), log)

    assert grounded(log) == {"catalog_version": "test-1", "dropped": {}}


def test_user_requested_unknown_raises_resource_not_found(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)
    request = RefineRequest(text="a fox", controls={"lora": ["ink_v1", "ghost_v2"]})

    with pytest.raises(PreError) as caught:
        run(request, settings, backend, log)

    assert caught.value.code == RESOURCE_NOT_FOUND
    assert caught.value.details == {"unknown": {"lora": ["ghost_v2"]}, "catalog_version": "test-1"}
    assert backend.calls == []
    assert log.records[-1]["step"] == "catalog" and log.records[-1]["decision"] == "rejected"


def test_user_requested_known_resources_pass(settings, log):
    request = RefineRequest(
        text="a fox",
        controls={"lora": ["ink_v1"], "controlnet": ["canny"], "style_presets": ["cinematic"]},
    )
    backend = FakeBackend([reply(lora=[{"id": "ink_v1", "weight": 0.7}])], models=MODELS)

    output = run(request, settings, backend, log)

    assert [ref.id for ref in output.lora] == ["ink_v1"]


def test_ground_stays_authoritative_for_requested_unknown(settings):
    catalog = Catalog("v", frozenset(), frozenset(), frozenset({"cinematic"}))
    output = run(
        RefineRequest(text="a fox"),
        settings,
        FakeBackend([VALID_REPLY], models=MODELS),
        DecisionLog(),
    )

    with pytest.raises(PreError) as caught:
        ground(output, catalog, Controls(style_presets=["noir"]), DecisionLog())

    assert caught.value.details["unknown"] == {"style_presets": ["noir"]}
    check_requested(Controls(style_presets=["cinematic"]), catalog, DecisionLog())


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_cyberpunk_v9_fixture(path, settings, log):
    case = json.loads(path.read_text(encoding="utf-8"))
    backend = FakeBackend([case["fake_output"]], models=MODELS)

    output = run(RefineRequest(text=case["input"]), settings, backend, log)

    kept = {
        "lora": [ref.id for ref in output.lora],
        "controlnet": [ref.type for ref in output.controlnet],
        "style_presets": output.style_presets,
    }
    assert {k: v for k, v in kept.items() if v} == case["kept"]
    assert grounded(log)["dropped"] == case["dropped"]
    for word in case["must_contain"]:
        assert word in output.positive_prompt
