# >>> STORY-GUIDE  US-PRE-E00-S07 - Model & runtime integrity / version pinning
# Purpose:       Verify the model file and build the runtime fingerprint.
# Build:         sha256_file(path) in 1 MiB chunks.
#                expected_sha256(spec) from config or sidecar .sha256.
#                verify_model(spec) -> raises MODEL_INCOMPATIBLE with expected/actual.
#                fingerprint(spec, prompt_version, seed) -> Fingerprint.
# Contract:      verify_model(spec: ModelSpec) -> str (actual hash); missing expected hash -> MODEL_INCOMPATIBLE (Q-13).
# Pattern:       Plain functions.
# Collaborates:  llm/backend.py, health.py, pipeline.py, decision_log.py.
# Tests:         tests/llm/test_integrity.py
# Assumptions:   A-7, Q-13.
# <<< STORY-GUIDE


def verify_model(spec):
    raise NotImplementedError("US-PRE-E00-S07")
