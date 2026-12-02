# >>> STORY-GUIDE  US-PRE-E00-S07 - Model & runtime integrity / version pinning
# Purpose:       Verify the pinned Ollama model digest and build the runtime fingerprint.
# Build:         actual digest from the backend (Ollama /api/tags 'digest' of the model tag); model missing -> MODEL_INCOMPATIBLE.
#                verify_model(spec, backend) -> raises MODEL_INCOMPATIBLE with expected/actual.
#                fingerprint(spec, prompt_version, seed) -> Fingerprint.
# Contract:      verify_model(spec: ModelSpec, backend: LlmBackend) -> str (actual digest); missing expected digest -> MODEL_INCOMPATIBLE (Q-13).
# Pattern:       Plain functions.
# Collaborates:  llm/backend.py, health.py, pipeline.py, decision_log.py.
# Tests:         tests/llm/test_integrity.py
# Assumptions:   A-7 (quantization from Ollama show), Q-23.
# <<< STORY-GUIDE


def verify_model(spec):
    raise NotImplementedError("US-PRE-E00-S07")
