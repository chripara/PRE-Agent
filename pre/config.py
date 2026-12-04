"""Engine settings loaded once from ``config/pre.yaml``.

``load_settings`` reads the YAML file into frozen dataclasses and rejects unknown or
missing keys, so a typo in the config fails at start-up instead of being ignored.
``catalog_path`` points at the versioned resource catalog (US-PRE-E07-S03), ``kb_path`` at the
concept knowledge base (US-PRE-E13-S01).
``tiers`` holds the models of Tier 1 and Tier 2 for confidence-based tiering (US-PRE-E13-S04);
Tier 0 is ``model``. Each tier is ``null`` (not configured) or ``{name, digest}`` like ``model``
(US-PRE-E13-S06); a configured tier's digest is checked before that tier runs, so a tier with
``digest: null`` fails closed when a request needs it.
``InferenceLock`` is the locked inference profile (US-PRE-E00-S08): every option the backend
sends to Ollama comes from it, and the pipeline logs it per run (docs/reproducibility.md).
``num_predict`` caps the reply and is the output reserve of the token budget (US-PRE-E00-S09).
``hardware_class`` (optional, US-PRE-E11-S03) names the machine class for the reproducibility
envelope, e.g. ``rtx5070ti-16g/driver-576.02`` (A-15); left out or ``null``, outputs carry no
envelope key and are compared with other runs only semantically (docs/reproducibility.md).
``guardrail`` (optional, US-PRE-E12-S01) turns the output content guardrail on: ``enabled``
(default false), ``policy`` (``remove`` or ``reject``) and ``terms_path`` (the banned-term list,
``data/banned_terms.yaml``). Left out, the guardrail is off.
"""

from dataclasses import asdict, dataclass, field, fields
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
class GuardrailSettings:
    """Output content guardrail (US-PRE-E12-S01); off unless ``enabled``."""

    enabled: bool = False
    policy: str = "remove"
    terms_path: Path | None = None


@dataclass(frozen=True)
class Settings:
    ollama: OllamaSettings
    model: ModelSettings
    inference: InferenceLock
    prompts_path: Path
    catalog_path: Path
    kb_path: Path
    decision_log_path: Path | None
    tiers: dict[int, ModelSettings] = field(default_factory=dict)
    hardware_class: str | None = None
    guardrail: GuardrailSettings = field(default_factory=GuardrailSettings)

    def model_for(self, tier: int) -> ModelSettings:
        """Return the model of a configured tier (Tier 0 is ``model``)."""
        return self.model if tier == 0 else self.tiers[tier]

    def available_tiers(self) -> tuple[int, ...]:
        """Return the configured tiers, Tier 0 first."""
        return (0, *sorted(self.tiers))


def _section(data: dict[str, Any], name: str, keys: set[Any]) -> dict[Any, Any]:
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


def _model(section: Any, name: str) -> ModelSettings:
    data = _section({name: section}, name, {"name", "digest"})
    if not isinstance(data["name"], str) or not data["name"].strip():
        raise PreError(INVALID_INPUT, f"config section '{name}': name must be a non-empty string")
    return ModelSettings(
        name=data["name"].strip(), digest=str(data["digest"]) if data["digest"] else None
    )


def _guardrail(section: Any, base: Path) -> GuardrailSettings:
    data = _section({"guardrail": section}, "guardrail", {"enabled", "policy", "terms_path"})
    if not isinstance(data["enabled"], bool) or data["policy"] not in ("remove", "reject"):
        raise PreError(
            INVALID_INPUT,
            "config section 'guardrail': enabled must be true or false, policy remove or reject",
        )
    if data["enabled"] and not data["terms_path"]:
        raise PreError(INVALID_INPUT, "config section 'guardrail': enabled needs a terms_path")
    terms = (base / str(data["terms_path"])).resolve() if data["terms_path"] else None
    return GuardrailSettings(data["enabled"], data["policy"], terms)


def load_settings(path: Path) -> Settings:
    """Load and validate the engine configuration.

    Does: reads the YAML file; relative paths inside it are resolved against the file's folder.
    Takes: path to ``pre.yaml``.
    Returns: frozen ``Settings``.
    Fails with: ``PreError(INVALID_INPUT)`` when the file has unknown, missing or malformed keys
    (a configured tier must have ``name`` and ``digest``, like ``model``).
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
        "tiers",
    }
    optional = {"hardware_class", "guardrail"}
    if not isinstance(data, dict) or not expected <= set(data) <= expected | optional:
        raise PreError(
            INVALID_INPUT,
            f"config must have top-level keys {sorted(expected)} (optional: {sorted(optional)})",
        )
    hardware_class = data.get("hardware_class")
    if hardware_class is not None and (
        not isinstance(hardware_class, str) or not hardware_class.strip()
    ):
        raise PreError(
            INVALID_INPUT, "config key 'hardware_class' must be a non-empty string or null"
        )
    base = path.parent
    guardrail = _guardrail(data["guardrail"], base) if "guardrail" in data else GuardrailSettings()
    ollama = _section(data, "ollama", {"base_url", "timeout_s"})
    inference = _section(data, "inference", {f.name for f in fields(InferenceLock)})
    tiers = {
        tier: _model(value, f"tiers.{tier}")
        for tier, value in _section(data, "tiers", {1, 2}).items()
        if value is not None
    }
    log_path = data["decision_log_path"]
    return Settings(
        ollama=OllamaSettings(
            base_url=str(ollama["base_url"]), timeout_s=float(ollama["timeout_s"])
        ),
        model=_model(data.get("model"), "model"),
        inference=_inference_lock(inference),
        prompts_path=(base / data["prompts_path"]).resolve(),
        catalog_path=(base / data["catalog_path"]).resolve(),
        kb_path=(base / data["kb_path"]).resolve(),
        decision_log_path=(base / log_path).resolve() if log_path else None,
        tiers=tiers,
        hardware_class=hardware_class.strip() if hardware_class else None,
        guardrail=guardrail,
    )
