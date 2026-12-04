"""Tests for settings loading (US-PRE-BASE-S00, model digest US-PRE-E00-S07, inference lock
US-PRE-E00-S08, reply cap num_predict US-PRE-E00-S09, tiers US-PRE-E13-S04, hardware_class US-PRE-E11-S03)."""

from pathlib import Path

import pytest

from pre.config import InferenceLock, load_settings
from pre.constants import INVALID_INPUT
from pre.errors import PreError

REPO = Path(__file__).resolve().parents[1]
GOOD = """
ollama: {base_url: "http://127.0.0.1:11434", timeout_s: 30}
model: {name: "qwen3:14b", digest: "sha256:abc"}
inference:
  num_thread: 8
  num_batch: 512
  num_ctx: 8192
  num_predict: 1024
  num_gpu: 999
  seed: 42
  temperature: 0
  top_k: 1
  top_p: 1.0
  repeat_penalty: 1.0
  think: false
prompts_path: prompts/system.yaml
catalog_path: data/catalog.yaml
kb_path: data/kb/concepts.yaml
decision_log_path: null
tiers: {1: null, 2: null}
"""


def test_project_config_loads():
    settings = load_settings(REPO / "config" / "pre.yaml")

    assert settings.model.name == "qwen3:4b"
    assert settings.prompts_path == REPO / "prompts" / "system.yaml"
    assert settings.catalog_path == REPO / "data" / "catalog.yaml"
    assert settings.kb_path == REPO / "data" / "kb" / "concepts.yaml"
    assert settings.inference.temperature == 0


def test_model_digest_loaded_and_null_means_not_set(tmp_path):
    (tmp_path / "pre.yaml").write_text(GOOD, encoding="utf-8")
    (tmp_path / "unset.yaml").write_text(GOOD.replace('"sha256:abc"', "null"), encoding="utf-8")

    assert load_settings(tmp_path / "pre.yaml").model.digest == "sha256:abc"
    assert load_settings(tmp_path / "unset.yaml").model.digest is None


def test_relative_paths_resolved_against_config_folder(tmp_path):
    (tmp_path / "pre.yaml").write_text(GOOD, encoding="utf-8")

    settings = load_settings(tmp_path / "pre.yaml")

    assert settings.prompts_path == (tmp_path / "prompts" / "system.yaml").resolve()
    assert settings.catalog_path == (tmp_path / "data" / "catalog.yaml").resolve()
    assert settings.decision_log_path is None


@pytest.mark.parametrize(
    "bad",
    [
        GOOD + "extra: 1\n",
        GOOD.replace("timeout_s: 30", "timeout: 30"),
        GOOD.replace(', digest: "sha256:abc"', ""),
    ],
)
def test_unknown_or_missing_keys_rejected(tmp_path, bad):
    (tmp_path / "pre.yaml").write_text(bad, encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_settings(tmp_path / "pre.yaml")

    assert caught.value.code == INVALID_INPUT


@pytest.mark.parametrize(
    "bad",
    [
        GOOD.replace("  think: false\n", "  think: false\n  mirostat: 0\n"),
        GOOD.replace("  num_batch: 512\n", ""),
        GOOD.replace("num_ctx: 8192", "num_ctx: big"),
    ],
)
def test_inference_lock_rejects_unknown_keys(tmp_path, bad):
    (tmp_path / "pre.yaml").write_text(bad, encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_settings(tmp_path / "pre.yaml")

    assert caught.value.code == INVALID_INPUT


def test_inference_lock_loaded_and_options_exclude_think(tmp_path):
    (tmp_path / "pre.yaml").write_text(GOOD, encoding="utf-8")

    lock = load_settings(tmp_path / "pre.yaml").inference

    assert lock == InferenceLock(8, 512, 8192, 1024, 999, 42, 0.0, 1, 1.0, 1.0, False)
    assert "think" not in lock.as_ollama_options()
    assert lock.as_ollama_options()["num_ctx"] == 8192
    assert lock.as_ollama_options()["num_predict"] == 1024


def test_hardware_class_is_optional(tmp_path):
    (tmp_path / "none.yaml").write_text(GOOD, encoding="utf-8")
    (tmp_path / "set.yaml").write_text(
        GOOD + 'hardware_class: "rtx5070ti-16g/driver-576.02"\n', encoding="utf-8"
    )

    assert load_settings(tmp_path / "none.yaml").hardware_class is None
    assert load_settings(tmp_path / "set.yaml").hardware_class == "rtx5070ti-16g/driver-576.02"


@pytest.mark.parametrize("bad", ['""', "42", "[gpu]"])
def test_bad_hardware_class_rejected(tmp_path, bad):
    (tmp_path / "pre.yaml").write_text(GOOD + f"hardware_class: {bad}\n", encoding="utf-8")

    with pytest.raises(PreError) as caught:
        load_settings(tmp_path / "pre.yaml")

    assert caught.value.code == INVALID_INPUT


def test_tiers_loaded_with_name_and_digest(tmp_path):
    tiers = 'tiers: {1: {name: "qwen3:8b", digest: "sha256:def"}, 2: null}'
    (tmp_path / "pre.yaml").write_text(
        GOOD.replace("tiers: {1: null, 2: null}", tiers), encoding="utf-8"
    )

    settings = load_settings(tmp_path / "pre.yaml")

    assert settings.available_tiers() == (0, 1)
    assert settings.model_for(1).name == "qwen3:8b"
    assert settings.model_for(1).digest == "sha256:def"


@pytest.mark.parametrize(
    "tiers",
    [
        'tiers: {1: {name: "qwen3:8b"}, 2: null}',
        'tiers: {1: {name: "", digest: null}, 2: null}',
        'tiers: {1: "qwen3:8b", 2: null}',
    ],
)
def test_malformed_tier_rejected(tmp_path, tiers):
    (tmp_path / "pre.yaml").write_text(
        GOOD.replace("tiers: {1: null, 2: null}", tiers), encoding="utf-8"
    )

    with pytest.raises(PreError) as caught:
        load_settings(tmp_path / "pre.yaml")

    assert caught.value.code == INVALID_INPUT
