"""Request and output contracts.

``RefineRequest`` is what a client sends. ``LlmExpansion`` is exactly what the model must
write (later used as the decoding schema, US-PRE-E00-S06). ``PreOutput`` is what the engine
returns: the expansion plus ``meta`` added by the engine. ``Fingerprint`` is the runtime
fingerprint carried in ``meta``, the decision log and health (US-PRE-E00-S07, Q-23). Field
names follow docs/phase-0/data-model.md (Q-17).
"""

# >>> STORY-GUIDE  US-PRE-E00-S05 - System-prompt versioning
# Purpose:       prompt_version visible in output.
# Build:         Meta.fingerprint.prompt_version filled from the template.
# Contract:      Meta(fingerprint, kb_version, model_tier).
# Pattern:       Field on Meta.
# Collaborates:  llm/prompts.py.
# Tests:         tests/llm/test_prompts.py::test_prompt_version_in_output
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S05 - Concept provenance
# Purpose:       Per-entity provenance in output.
# Build:         Provenance model.
# Contract:      Provenance: span, canonical_id|None, source kb|model|user, confidence, kb_version, model_tier, seed.
# Pattern:       Pydantic model list on PreOutput.
# Collaborates:  pipeline.py, concepts/resolver.py.
# Tests:         tests/test_provenance.py
# Assumptions:   none.
# <<< STORY-GUIDE

from pydantic import BaseModel, ConfigDict, Field


class Controls(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lora: list[str] = []
    controlnet: list[str] = []
    style_presets: list[str] = []
    constraints: list[str] = []


class RefineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    ssa: dict[str, str] = {}
    controls: Controls = Controls()


class LoraRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    weight: float = Field(ge=0.0, le=2.0)


class ControlNetRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str


class LlmExpansion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    positive_prompt: str = Field(min_length=1)
    negative_prompt: str
    camera: str
    lighting: str
    color: str
    composition: str
    lora: list[LoraRef] = []
    controlnet: list[ControlNetRef] = []
    style_presets: list[str] = []


class Fingerprint(BaseModel):
    """Everything needed to tell whether two outputs came from the same model and runtime.

    ``model_sha256`` is the Ollama model digest; ``runtime`` is always ``ollama``.
    ``seed`` is the locked seed (US-PRE-E00-S08); ``prompt_version`` stays ``None`` until
    US-PRE-E00-S05.
    """

    model_name: str
    model_sha256: str
    quantization: str
    runtime: str
    runtime_version: str
    prompt_version: str | None = None
    seed: int | None = None


class Meta(BaseModel):
    fingerprint: Fingerprint


class PreOutput(LlmExpansion):
    meta: Meta
