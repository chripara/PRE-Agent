# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Pydantic output contract returned to IMG.
# Build:         PreOutput with prompt fields, lora/controlnet/style lists, meta, entities.
# Contract:      PreOutput: positive_prompt, negative_prompt, camera, lighting, color, composition: str;
#                lora: list[LoraRef(id, weight)], controlnet: list[ControlNetRef(type)], style_presets: list[str]; meta: Meta; entities: list[Provenance].
# Pattern:       Pydantic v2 models; source for the grammar.
# Collaborates:  pipeline.py, llm/grammar.py.
# Tests:         tests/test_schema.py
# Assumptions:   Q-17.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S07 - Model & runtime integrity
# Purpose:       Runtime fingerprint carried in output.
# Build:         Fingerprint model.
# Contract:      Fingerprint: model_name, model_sha256 (Ollama digest), quantization, runtime ('ollama'), runtime_version, prompt_version, seed (Q-23).
# Pattern:       Pydantic model nested in Meta.
# Collaborates:  llm/integrity.py, health.py.
# Tests:         tests/llm/test_integrity.py
# Assumptions:   none.
# <<< STORY-GUIDE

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

