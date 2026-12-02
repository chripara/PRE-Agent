# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Report engine status.
# Build:         health(settings) -> dict(status, version).
# Contract:      health(settings) -> {'status': 'ok'|'error', ...}.
# Pattern:       Function.
# Collaborates:  api.py (GET /v1/health).
# Tests:         tests/test_health.py
# Assumptions:   none (R3: health is an endpoint).
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S07 - Model & runtime integrity
# Purpose:       Expose the runtime fingerprint in health.
# Build:         Add fingerprint of the tier-0 model and gpu_offload (from Ollama /api/ps, expect 100% GPU) to the health dict.
# Contract:      health(...)['fingerprint'] = Fingerprint dict.
# Pattern:       Function.
# Collaborates:  llm/integrity.py.
# Tests:         tests/test_health.py::test_health_exposes_fingerprint
# Assumptions:   none.
# <<< STORY-GUIDE


def health(settings):
    raise NotImplementedError("US-PRE-BASE-S00")
