# >>> STORY-GUIDE  US-PRE-E11-S02 - Golden-output regeneration and approval workflow
# Purpose:       Regenerate goldens as candidates and replace the baseline only on approval.
# Build:         regenerate(...) -> candidates + diff text.
#                approve(...) replaces baseline; refused unless header records fingerprint changes.
# Contract:      regenerate(fixtures, backend, out_dir) -> Diff; approve(candidates_dir, baseline_dir, approver) -> None.
# Pattern:       Service functions.
# Collaborates:  eval/envelope.py, api.py (golden endpoints).
# Tests:         tests/eval/test_golden.py
# Assumptions:   A-14, Q-10, Q-11.
# <<< STORY-GUIDE


def regenerate(fixtures, backend, out_dir):
    raise NotImplementedError("US-PRE-E11-S02")
