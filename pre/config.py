"""Engine settings loaded once from ``config/pre.yaml``.

``load_settings`` reads the YAML file into frozen dataclasses and rejects unknown or
missing keys, so a typo in the config fails at start-up instead of being ignored.
"""

# >>> STORY-GUIDE  US-PRE-E00-S08 - Deterministic inference configuration lock
# Purpose:       Pin inference parameters and expose them for logging.
# Build:         InferenceLock (Ollama options): num_thread, num_batch, num_ctx, num_gpu, seed, temperature=0, top_k, top_p, repeat_penalty; think=False.
#                as_ollama_options() -> dict sent with every request.
#                as_log_dict() for the per-run decision record.
# Contract:      InferenceLock (frozen); missing or extra keys rejected.
# Pattern:       Frozen dataclass inside Settings.
# Collaborates:  llm/backend.py, pipeline.py.
# Tests:         tests/test_config.py::test_inference_lock_rejects_unknown_keys
# Assumptions:   A-21 (rope fixed by model), A-23.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S04 - Confidence-based model tiering
# Purpose:       Tier -> model path table.
# Build:         tiers: {0: ModelSpec, 1: ModelSpec | None, 2: ModelSpec | None}.
# Contract:      ModelSpec(name: Ollama tag e.g. 'qwen3:14b', digest: expected sha256 digest). Tier 0 only for now (Q-25).
# Pattern:       Part of Settings.
# Collaborates:  concepts/tiering.py, llm/backend.py.
# Tests:         tests/concepts/test_tiering.py
# Assumptions:   Q-13, Q-20.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E12-S01 - Deterministic output content guardrail
# Purpose:       Guardrail on/off and policy.
# Build:         guardrail: enabled (default False), policy remove|reject, terms_path.
# Contract:      GuardrailSettings.
# Pattern:       Part of Settings.
# Collaborates:  guardrail.py.
# Tests:         tests/test_guardrail.py
# Assumptions:   none.
# <<< STORY-GUIDE

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from pre.constants import INVALID_INPUT
from pre.errors import PreError


@dataclass(frozen=True)
class OllamaSettings:
    base_url: str
    timeout_s: float


@dataclass(frozen=True)
class ModelSettings:
    """The model the engine runs: Ollama tag and its pinned digest (``None`` = not set)."""

    name: str
    digest: str | None


@dataclass(frozen=True)
class Settings:
    ollama: OllamaSettings
    model: ModelSettings
    prompts_path: Path
    decision_log_path: Path | None


def _section(data: dict[str, Any], name: str, keys: set[str]) -> dict[str, Any]:
    section = data.get(name)
    if not isinstance(section, dict) or set(section) != keys:
        raise PreError(INVALID_INPUT, f"config section '{name}' must have keys {sorted(keys)}")
    return section


def load_settings(path: Path) -> Settings:
    """Load and validate the engine configuration.

    Does: reads the YAML file; relative paths inside it are resolved against the file's folder.
    Takes: path to ``pre.yaml``.
    Returns: frozen ``Settings``.
    Fails with: ``PreError(INVALID_INPUT)`` when the file has unknown, missing or malformed keys.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    expected = {"ollama", "model", "prompts_path", "decision_log_path"}
    if not isinstance(data, dict) or set(data) != expected:
        raise PreError(INVALID_INPUT, f"config must have top-level keys {sorted(expected)}")
    base = path.parent
    ollama = _section(data, "ollama", {"base_url", "timeout_s"})
    model = _section(data, "model", {"name", "digest"})
    log_path = data["decision_log_path"]
    return Settings(
        ollama=OllamaSettings(
            base_url=str(ollama["base_url"]), timeout_s=float(ollama["timeout_s"])
        ),
        model=ModelSettings(
            name=str(model["name"]), digest=str(model["digest"]) if model["digest"] else None
        ),
        prompts_path=(base / data["prompts_path"]).resolve(),
        decision_log_path=(base / log_path).resolve() if log_path else None,
    )
