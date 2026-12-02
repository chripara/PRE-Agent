"""Shared test fixtures: settings pointing at temporary files, a valid model reply, and the
installed models the fake runtime reports (matching the pinned digest)."""

from pathlib import Path

import pytest

from pre.config import ModelSettings, OllamaSettings, Settings
from pre.decision_log import DecisionLog
from pre.llm.backend import ModelInfo

DIGEST = "a" * 64
MODELS = {"qwen3:14b": ModelInfo(digest=DIGEST, quantization="Q4_K_M")}
VALID_REPLY = '{"positive_prompt": "Zeus, bearded god of thunder, on Mount Olympus at dawn", "negative_prompt": "blurry", "camera": "wide shot", "lighting": "golden hour", "color": "warm", "composition": "rule of thirds", "lora": [], "controlnet": [], "style_presets": []}'


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    prompts = tmp_path / "system.yaml"
    prompts.write_text("text: Reply with JSON.\n", encoding="utf-8")
    return Settings(
        ollama=OllamaSettings(base_url="http://127.0.0.1:11434", timeout_s=5),
        model=ModelSettings(name="qwen3:14b", digest=DIGEST),
        prompts_path=prompts,
        decision_log_path=None,
    )


@pytest.fixture
def log() -> DecisionLog:
    return DecisionLog()
