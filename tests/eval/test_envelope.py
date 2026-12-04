"""Criterion tests for the reproducibility envelope (US-PRE-E11-S03).

C1 envelope key: same parts give the same key, any changed part another one, no hardware class
no key. C2 across envelopes: schema + rubric, not hash. C3 hash inside one envelope, semantic
across; CI runs both with the fake backend, the real-model hash test is opt-in (``-m model``).
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from pre.concepts.kb import load_kb
from pre.config import load_settings
from pre.eval.envelope import conformance, envelope_key, expansion_sha256
from pre.eval.harness import GOLDEN, check_golden
from pre.llm.backend import FakeBackend, OllamaBackend
from pre.schema import Fingerprint
from tests.conftest import DIGEST, LOCK, MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
PRINT = Fingerprint(
    model_name="qwen3:14b",
    model_sha256=DIGEST,
    quantization="Q4_K_M",
    runtime="ollama",
    runtime_version="0.40.19",
    prompt_version="1.0.0",
    seed=42,
)
GPU = "rtx5070ti-16g/driver-576.02"
EXPECTED = json.loads(VALID_REPLY)
FIXTURE = {"input": "Zeus on Mount Olympus at dawn"}


@pytest.fixture
def kb(settings):
    return load_kb(settings.kb_path)


def test_same_envelope_same_key():
    first = envelope_key(PRINT, LOCK, GPU)
    second = envelope_key(PRINT.model_copy(), replace(LOCK), GPU)

    assert first == second
    assert first is not None and first.startswith(GPU + "/")


@pytest.mark.parametrize(
    "change",
    [
        {"model_sha256": "b" * 64},
        {"quantization": "Q8_0"},
        {"runtime_version": "0.41.0"},
        {"prompt_version": "1.1.0"},
    ],
)
def test_changed_fingerprint_part_changes_key(change):
    assert envelope_key(PRINT.model_copy(update=change), LOCK, GPU) != envelope_key(
        PRINT, LOCK, GPU
    )


@pytest.mark.parametrize("change", [{"seed": 7}, {"num_batch": 256}, {"num_gpu": 20}])
def test_changed_inference_option_changes_key(change):
    assert envelope_key(PRINT, replace(LOCK, **change), GPU) != envelope_key(PRINT, LOCK, GPU)


def test_changed_hardware_class_changes_key():
    assert envelope_key(PRINT, LOCK, "cpu-ryzen9") != envelope_key(PRINT, LOCK, GPU)


@pytest.mark.parametrize(
    ("fingerprint", "hardware"),
    [(PRINT, None), (PRINT, ""), (PRINT.model_copy(update={"runtime_version": ""}), GPU)],
)
def test_no_key_without_hardware_class_or_runtime(fingerprint, hardware):
    assert envelope_key(fingerprint, LOCK, hardware) is None


def test_same_envelope_compares_hash(kb):
    key = envelope_key(PRINT, LOCK, GPU)
    changed = {**EXPECTED, "camera": "close-up"}

    same = conformance(EXPECTED, dict(EXPECTED), key, key, FIXTURE, kb)
    differs = conformance(EXPECTED, changed, key, key, FIXTURE, kb)

    assert (same.mode, same.passed) == ("hash", True)
    assert (differs.mode, differs.passed, differs.problems) == ("hash", False, ["sha256"])


def test_hash_ignores_engine_added_fields():
    output = {**EXPECTED, "meta": {"kb_version": "1.0.0"}, "entities": []}

    assert expansion_sha256(output) == expansion_sha256(EXPECTED)


def test_cross_envelope_semantic_only(kb):
    reworded = {**EXPECTED, "camera": "low angle", "lighting": "first light"}

    result = conformance(
        EXPECTED,
        reworded,
        envelope_key(PRINT, LOCK, GPU),
        envelope_key(PRINT, LOCK, "cpu"),
        FIXTURE,
        kb,
    )

    assert (result.mode, result.passed) == ("semantic", True)
    assert result.reason == "different envelopes: rubric passed"


def test_cross_envelope_fails_on_rubric(kb):
    wrong = {**EXPECTED, "positive_prompt": "Zeus, a generic warrior on a mountain"}

    result = conformance(EXPECTED, wrong, "a/1", "b/2", FIXTURE, kb)

    assert (result.mode, result.passed) == ("semantic", False)
    assert result.problems == [
        "no_contradiction: generic warrior",
        "entity_interpretation: zeus missing god of thunder, lightning bolt, bearded",
    ]


def test_cross_envelope_fails_on_schema(kb):
    broken = {key: value for key, value in EXPECTED.items() if key != "camera"}

    result = conformance(EXPECTED, broken, "a/1", "b/2", FIXTURE, kb)

    assert (result.mode, result.passed, result.problems) == ("semantic", False, ["camera"])


def test_missing_key_is_semantic(kb):
    result = conformance(EXPECTED, dict(EXPECTED), None, None, FIXTURE, kb)

    assert result.mode == "semantic"
    assert result.reason == "no envelope key: rubric passed"


def _golden(folder: Path, key: str | None, expected: dict[str, object]) -> None:
    header = {"fingerprint": {}, "prompt_sha256": "", "envelope_key": key, "approved_by": None}
    case = {"header": header, "input": {"text": FIXTURE["input"]}, "expected": expected}
    (folder / "zeus.json").write_text(json.dumps(case), encoding="utf-8")


def test_golden_check_inside_envelope_uses_hash(tmp_path, settings, kb):
    gpu = replace(settings, hardware_class=GPU)
    backend = FakeBackend([VALID_REPLY], version="0.40.19", models=MODELS)
    run_print = PRINT.model_copy(update={"prompt_version": "1.0.0"})
    _golden(tmp_path, envelope_key(run_print, gpu.inference, GPU), EXPECTED)

    result = check_golden(tmp_path, kb, gpu, backend)["zeus"]

    assert (result.mode, result.passed) == ("hash", True)


def test_golden_check_across_envelopes_uses_rubric(tmp_path, settings, kb):
    backend = FakeBackend([VALID_REPLY], version="0.40.19", models=MODELS)
    _golden(tmp_path, "other-gpu/0000000000000000", {**EXPECTED, "camera": "close-up"})

    result = check_golden(tmp_path, kb, replace(settings, hardware_class=GPU), backend)["zeus"]

    assert (result.mode, result.passed) == ("semantic", True)


def test_project_golden_conforms_across_envelopes(settings):
    """CI's cross-envelope run: the project's golden fixtures, replayed by the fake backend."""
    real = load_settings(REPO / "config" / "pre.yaml")
    cases = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(GOLDEN.glob("*.json"))]
    replies = [json.dumps(case["expected"]) for case in cases]
    backend = FakeBackend(replies, version="0.40.19", models=MODELS)
    run_settings = replace(real, model=settings.model, tiers={}, decision_log_path=None)

    results = check_golden(GOLDEN, load_kb(real.kb_path), run_settings, backend)

    assert results and all(r.passed and r.mode == "semantic" for r in results.values())


@pytest.mark.model
def test_project_golden_hash_inside_envelope_with_real_model():
    """In-envelope hash run on the PC: needs model.digest, hardware_class and approved golden
    fixtures whose envelope_key is this machine's (US-PRE-E11-S02)."""
    settings = load_settings(REPO / "config" / "pre.yaml")
    results = check_golden(GOLDEN, load_kb(settings.kb_path), settings, OllamaBackend(settings))

    hashed = [r for r in results.values() if r.mode == "hash"]
    if not hashed:
        pytest.skip("no golden fixture approved in this machine's envelope yet")
    assert all(r.passed for r in results.values())
