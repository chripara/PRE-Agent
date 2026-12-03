"""Criterion tests for golden regeneration and approval (US-PRE-E11-S02).

C1 regenerate writes candidates and a diff and never overwrites. C2 approval is refused unless
the candidate header records the fingerprint changes. Ci1 approval is a separate call
(``POST /v1/golden/approve``). C3 (compare within the envelope) is E11-S03's ``check_golden``.
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pre.api import create_app
from pre.constants import GOLDEN_UNRECORDED, INVALID_INPUT, RESOURCE_NOT_FOUND
from pre.errors import PreError
from pre.eval.golden import approve, regenerate
from pre.llm.backend import FakeBackend
from tests.conftest import MODELS, VALID_REPLY

OLD_PRINT = {
    "model_name": "qwen3:14b",
    "model_sha256": None,
    "quantization": None,
    "runtime": "ollama",
    "runtime_version": None,
    "prompt_version": "1.0.0",
    "seed": 42,
}
NEW_REPLY = VALID_REPLY.replace("wide shot", "low angle wide shot")


@pytest.fixture
def golden(tmp_path: Path) -> Path:
    folder = tmp_path / "golden"
    folder.mkdir()
    header = {
        "fingerprint": OLD_PRINT,
        "prompt_sha256": "",
        "envelope_key": None,
        "approved_by": None,
    }
    case = {"header": header, "input": {"text": "Zeus on Mount Olympus at dawn"}}
    case["expected"] = json.loads(VALID_REPLY)
    (folder / "zeus.json").write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8")
    return folder


def _backend(*replies: str) -> FakeBackend:
    return FakeBackend(list(replies), version="0.40.19", models=MODELS)


def test_regenerate_does_not_overwrite(golden, tmp_path, settings):
    before = (golden / "zeus.json").read_text(encoding="utf-8")

    result = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    assert (golden / "zeus.json").read_text(encoding="utf-8") == before
    candidate = json.loads((result.candidates_dir / "zeus.json").read_text(encoding="utf-8"))
    assert candidate["expected"]["camera"] == "low angle wide shot"
    assert '-    "camera": "wide shot",' in result.diff
    assert '+    "camera": "low angle wide shot",' in result.diff


def test_regenerate_records_fingerprint_changes(golden, tmp_path, settings):
    result = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    changes = result.changes["zeus"]
    assert changes["quantization"] == {"from": None, "to": "Q4_K_M"}
    assert changes["runtime_version"] == {"from": None, "to": "0.40.19"}
    assert set(changes) == {"model_sha256", "quantization", "runtime_version"}


def test_same_run_same_candidates_folder(golden, tmp_path, settings):
    first = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")
    second = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    assert first.candidates_dir == second.candidates_dir


def test_unknown_fixture_name_refused(golden, tmp_path, settings):
    with pytest.raises(PreError) as caught:
        regenerate(golden, settings, _backend(), tmp_path / "cand", ["hera"])

    assert caught.value.code == RESOURCE_NOT_FOUND


def test_candidates_never_inside_golden_folder(golden, settings):
    with pytest.raises(PreError) as caught:
        regenerate(golden, settings, _backend(NEW_REPLY), golden / "cand")

    assert caught.value.code == INVALID_INPUT


def test_approve_replaces_baseline(golden, tmp_path, settings):
    result = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    assert approve(result.candidates_dir, golden, "Maria") == 1

    approved = json.loads((golden / "zeus.json").read_text(encoding="utf-8"))
    assert approved["header"]["approved_by"] == "Maria"
    assert approved["header"]["changes"]["quantization"]["to"] == "Q4_K_M"
    assert approved["expected"]["camera"] == "low angle wide shot"


def test_regenerate_blocked_without_header(golden, tmp_path, settings):
    result = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")
    path = result.candidates_dir / "zeus.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    del case["header"]["changes"]
    path.write_text(json.dumps(case), encoding="utf-8")
    before = (golden / "zeus.json").read_text(encoding="utf-8")

    with pytest.raises(PreError) as caught:
        approve(result.candidates_dir, golden, "Maria")

    assert caught.value.code == GOLDEN_UNRECORDED
    assert (golden / "zeus.json").read_text(encoding="utf-8") == before


def test_output_shift_without_recorded_change_refused(golden, tmp_path, settings):
    first = regenerate(golden, settings, _backend(VALID_REPLY), tmp_path / "cand")
    approve(first.candidates_dir, golden, "Maria")

    drift = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    assert drift.changes["zeus"] == {}
    with pytest.raises(PreError) as caught:
        approve(drift.candidates_dir, golden, "Maria")
    assert caught.value.code == GOLDEN_UNRECORDED


def test_envelope_change_is_recorded(golden, tmp_path, settings):
    first = regenerate(golden, settings, _backend(VALID_REPLY), tmp_path / "cand")
    approve(first.candidates_dir, golden, "Maria")
    gpu = replace(settings, hardware_class="rtx5070ti-16g/driver-576.02")

    moved = regenerate(golden, gpu, _backend(NEW_REPLY), tmp_path / "cand")

    assert set(moved.changes["zeus"]) == {"envelope_key"}
    assert approve(moved.candidates_dir, golden, "Maria") == 1


def test_approve_needs_an_approver(golden, tmp_path, settings):
    result = regenerate(golden, settings, _backend(NEW_REPLY), tmp_path / "cand")

    with pytest.raises(PreError) as caught:
        approve(result.candidates_dir, golden, "  ")

    assert caught.value.code == INVALID_INPUT


def test_golden_endpoints(golden, tmp_path, settings, log):
    root = tmp_path / "cand"
    app = create_app(settings, _backend(NEW_REPLY), log, golden_dir=golden, candidates_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    regenerated = client.post("/v1/golden/regenerate", json={"fixtures": ["zeus"]})
    folder = regenerated.json()["candidates_dir"]
    outside = client.post(
        "/v1/golden/approve", json={"candidates_dir": str(tmp_path), "approver": "M"}
    )
    approved = client.post("/v1/golden/approve", json={"candidates_dir": folder, "approver": "M"})

    assert regenerated.status_code == 200
    assert "low angle wide shot" in regenerated.json()["diff"]
    assert (outside.status_code, outside.json()["error"]["code"]) == (422, INVALID_INPUT)
    assert approved.json() == {"approved": 1}


def test_unrecorded_change_is_409(golden, tmp_path, settings, log):
    root = tmp_path / "cand"
    app = create_app(settings, _backend(NEW_REPLY), log, golden_dir=golden, candidates_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    folder = Path(client.post("/v1/golden/regenerate").json()["candidates_dir"])
    case = json.loads((folder / "zeus.json").read_text(encoding="utf-8"))
    case["header"]["changes"] = {}
    (folder / "zeus.json").write_text(json.dumps(case), encoding="utf-8")

    response = client.post(
        "/v1/golden/approve", json={"candidates_dir": str(folder), "approver": "M"}
    )

    assert (response.status_code, response.json()["error"]["code"]) == (409, GOLDEN_UNRECORDED)
