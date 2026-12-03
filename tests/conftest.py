"""Shared test fixtures: settings pointing at temporary files (system prompt, catalog, KB), a valid
model reply, and the installed models the fake runtime reports (matching the pinned digest)."""

import hashlib
from pathlib import Path

import pytest

from pre.config import InferenceLock, ModelSettings, OllamaSettings, Settings
from pre.decision_log import DecisionLog
from pre.llm.backend import ModelInfo

DIGEST = "a" * 64
MODELS = {"qwen3:14b": ModelInfo(digest=DIGEST, quantization="Q4_K_M")}
LOCK = InferenceLock(
    num_thread=8,
    num_batch=512,
    num_ctx=8192,
    num_predict=1024,
    num_gpu=999,
    seed=42,
    temperature=0.0,
    top_k=1,
    top_p=1.0,
    repeat_penalty=1.0,
    think=False,
)
CATALOG = """catalog_version: test-1
loras:
  - id: ink_v1
  - id: film_grain
controlnet_types: [canny, depth]
style_presets: [cinematic]
"""
KB = """kb_version: 0.1.0
entries:
  - canonical_id: zeus
    aliases: [Zeus]
    category: greek_deity
    is: [god of thunder, lightning bolt, bearded]
    is_NOT: [generic warrior]
    confidence: 1.0
"""
VALID_REPLY = '{"positive_prompt": "Zeus, bearded god of thunder, on Mount Olympus at dawn", "negative_prompt": "blurry", "camera": "wide shot", "lighting": "golden hour", "color": "warm", "composition": "rule of thirds", "lora": [], "controlnet": [], "style_presets": []}'


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    prompts = tmp_path / "system.yaml"
    sha = hashlib.sha256(b"Reply with JSON.").hexdigest()
    prompts.write_text(
        f"prompt_version: 1.0.0\ncontent_sha256: {sha}\ntext: Reply with JSON.\n",
        encoding="utf-8",
    )
    catalog = tmp_path / "catalog.yaml"
    catalog.write_text(CATALOG, encoding="utf-8")
    kb = tmp_path / "concepts.yaml"
    kb.write_text(KB, encoding="utf-8")
    return Settings(
        ollama=OllamaSettings(base_url="http://127.0.0.1:11434", timeout_s=5),
        model=ModelSettings(name="qwen3:14b", digest=DIGEST),
        inference=LOCK,
        prompts_path=prompts,
        catalog_path=catalog,
        kb_path=kb,
        decision_log_path=None,
    )


@pytest.fixture
def log() -> DecisionLog:
    return DecisionLog()
