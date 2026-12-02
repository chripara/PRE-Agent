# >>> STORY-GUIDE  US-PRE-E11-S01 - Expansion-quality evaluation harness
# Purpose:       Rule checks per fixture.
# Build:         score(output, fixture) -> RubricResult(checks, score).
# Contract:      checks: subject_present, no_contradiction, required_fields, negatives_present, no_banned_or_duplicates.
# Pattern:       Pure functions.
# Collaborates:  eval/harness.py.
# Tests:         tests/eval/test_rubric.py
# Assumptions:   A-13, Q-21.
# <<< STORY-GUIDE


def score(output, fixture):
    raise NotImplementedError("US-PRE-E11-S01")
