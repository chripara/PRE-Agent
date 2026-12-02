# >>> STORY-GUIDE  US-PRE-E12-S01 - Deterministic output content guardrail
# Purpose:       Filter banned terms from the generated prompts.
# Build:         load_terms(path).
#                apply(output, settings) -> output (remove) or PreError (reject); no-op when disabled.
# Contract:      apply(output: PreOutput, settings: GuardrailSettings, terms, log) -> PreOutput.
# Pattern:       Pure function.
# Collaborates:  config.py, pipeline.py.
# Tests:         tests/test_guardrail.py
# Assumptions:   A-17.
# <<< STORY-GUIDE


def apply(output, settings, terms, log):
    raise NotImplementedError("US-PRE-E12-S01")
