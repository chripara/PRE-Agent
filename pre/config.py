"""Engine settings loaded once from ``config/pre.yaml``.

``load_settings`` reads the YAML file into frozen dataclasses and rejects unknown or
missing keys, so a typo in the config fails at start-up instead of being ignored.
``catalog_path`` points at the versioned resource catalog (US-PRE-E07-S03), ``kb_path`` at the
concept knowledge base (US-PRE-E13-S01).
``InferenceLock`` is the locked inference profile (US-PRE-E00-S08): every option the backend
sends to Ollama comes from it, and the pipeline logs it per run (docs/reproducibility.md).
``num_predict`` caps the reply and is the output reserve of the token budget (US-PRE-E00-S09).
"""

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

from dataclasses import asdict, dataclass, fields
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
class InferenceLock:
    """Pinned Ollama options; ``think`` is sent as a request field, the rest as ``options``."""

    num_thread: int
    num_batch: int
    num_ctx: int
    num_predict: int
    num_gpu: int
    seed: int
    temperature: float
    top_k: int
    top_p: float
    repeat_penalty: float
    think: bool

    def as_ollama_options(self) -> dict[str, Any]:
        """Return the ``options`` object of an Ollama request (every field except ``think``)."""
        options = asdict(self)
        del options["think"]
        return options


@dataclass(frozen=True)
class Settings:
    ollama: OllamaSettings
    model: ModelSettings
    inference: InferenceLock
    prompts_path: Path
    catalog_path: Path
    kb_path: Path
    decision_log_path: Path | None


def _section(data: dict[str, Any], name: str, keys: set[str]) -> dict[str, Any]:
    section = data.get(name)
    if not isinstance(section, dict) or set(section) != keys:
        raise PreError(INVALID_INPUT, f"config section '{name}' must have keys {sorted(keys)}")
    return section


def _inference_lock(section: dict[str, Any]) -> InferenceLock:
    try:
        return InferenceLock(
            num_thread=int(section["num_thread"]),
            num_batch=int(section["num_batch"]),
            num_ctx=int(section["num_ctx"]),
            num_predict=int(section["num_predict"]),
            num_gpu=int(section["num_gpu"]),
            seed=int(section["seed"]),
            temperature=float(section["temperature"]),
            top_k=int(section["top_k"]),
            top_p=float(section["top_p"]),
            repeat_penalty=float(section["repeat_penalty"]),
            think=section["think"] is True,
        )
    except (TypeError, ValueError) as exc:
        raise PreError(INVALID_INPUT, f"config section 'inference' has a bad value: {exc}") from exc


def load_settings(path: Path) -> Settings:
    """Load and validate the engine configuration.

    Does: reads the YAML file; relative paths inside it are resolved against the file's folder.
    Takes: path to ``pre.yaml``.
    Returns: frozen ``Settings``.
    Fails with: ``PreError(INVALID_INPUT)`` when the file has unknown, missing or malformed keys.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    expected = {
        "ollama",
        "model",
        "inference",
        "prompts_path",
        "catalog_path",
        "kb_path",
        "decision_log_path",
    }
    if not isinstance(data, dict) or set(data) != expected:
        raise PreError(INVALID_INPUT, f"config must have top-level keys {sorted(expected)}")
    base = path.parent
    ollama = _section(data, "ollama", {"base_url", "timeout_s"})
    model = _section(data, "model", {"name", "digest"})
    inference = _section(data, "inference", {f.name for f in fields(InferenceLock)})
    log_path = data["decision_log_path"]
    return Settings(
        ollama=OllamaSettings(
            base_url=str(ollama["base_url"]), timeout_s=float(ollama["timeout_s"])
        ),
        model=ModelSettings(
            name=str(model["name"]), digest=str(model["digest"]) if model["digest"] else None
        ),
        inference=_inference_lock(inference),
        prompts_path=(base / data["prompts_path"]).resolve(),
        catalog_path=(base / data["catalog_path"]).resolve(),
        kb_path=(base / data["kb_path"]).resolve(),
        decision_log_path=(base / log_path).resolve() if log_path else None,
    )
