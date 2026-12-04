"""Request and output contracts.

``RefineRequest`` is what a client sends. ``LlmExpansion`` is exactly what the model must
write (later used as the decoding schema, US-PRE-E00-S06). ``PreOutput`` is what the engine
returns: the expansion plus ``meta`` added by the engine. ``Fingerprint`` is the runtime
fingerprint carried in ``meta``, the decision log and health (US-PRE-E00-S07, Q-23). Field
names follow docs/phase-0/data-model.md (Q-17).
"""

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
    ``seed`` is the locked seed (US-PRE-E00-S08) and ``prompt_version`` the active prompt
    version (US-PRE-E00-S05). Reproducibility key = model_sha256 + quantization +
    runtime_version + prompt_version + seed (docs/reproducibility.md).
    """

    model_name: str
    model_sha256: str
    quantization: str
    runtime: str
    runtime_version: str
    prompt_version: str
    seed: int


class Meta(BaseModel):
    """Engine-added output data: the runtime fingerprint, the KB version (US-PRE-E13-S01) and the
    model tier the request ran on (US-PRE-E13-S04; its model is ``fingerprint.model_name``)."""

    fingerprint: Fingerprint
    kb_version: str
    model_tier: int


class PreOutput(LlmExpansion):
    meta: Meta
