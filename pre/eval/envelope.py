# >>> STORY-GUIDE  US-PRE-E11-S03 - Reproducibility-envelope definition
# Purpose:       Single definition of the reproducibility envelope.
# Build:         envelope_key(fingerprint, inference_lock, hardware_class) -> str; hardware_class e.g. 'rtx5070ti-16g/driver-x/ollama-y' (A-15).
# Contract:      Same key -> hash equality expected.
# Pattern:       Pure function.
# Collaborates:  eval/golden.py, eval/harness.py.
# Tests:         tests/eval/test_envelope.py
# Assumptions:   A-15.
# <<< STORY-GUIDE


def envelope_key(fingerprint, inference_lock, hardware_class):
    raise NotImplementedError("US-PRE-E11-S03")
