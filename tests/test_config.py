"""Tests for settings loading (US-PRE-BASE-S00; inference lock tests belong to US-PRE-E00-S08)."""

from pathlib import Path

import pytest

from pre.config import load_settings
from pre.constants import INVALID_INPUT
from pre.errors import PreError

REPO = Path(__file__).resolve().parents[1]
GOOD = """
ollama: {base_url: "http://127.0.0.1:11434", timeout_s: 30}
model: {name: "qwen3:14b", digest: "sha256:abc"}
prompts_path: prompts/system.yaml
decision_log_path: null
"""


def test_project_config_loads():
    settings = load_settings(REPO / "config" / "pre.yaml")

    assert settings.model.name == "qwen3:14b"
    assert settings.prompts_path == REPO / "prompts" / "system.yaml"


def test_model_digest_loaded_and_null_means_not_set(tmp_path):
    (tmp_path / "pre.yaml").write_text(GOOD, encoding="utf-8")
    (tmp_path / "unset.yaml").write_text(GOOD.replace('"sha256:abc"', "null"), encoding="utf-8")

    assert load_settings(tmp_path / "pre.yaml").model.digest == "sha256:abc"
    assert load_settings(tmp_path / "unset.yaml").model.digest is None


def test_relative_paths_resolved_against_config_folder(tmp_path):
    (tmp_path / "pre.yaml").write_text(GOOD, encoding="utf-8")

    settings = load_settings(tmp_path / "pre.yaml")

    assert settings.prompts_path == (tmp_path / "prompts" / "system.yaml").resolve()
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
