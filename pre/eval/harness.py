# >>> STORY-GUIDE  US-PRE-E11-S01 - Expansion-quality evaluation harness
# Purpose:       Run fixtures offline and compare the aggregate with the baseline.
# Build:         run_eval(fixtures_dir, backend) -> Report; exit non-zero below eval/baseline.json.
# Contract:      Report(per_fixture, aggregate, baseline, passed).
# Pattern:       Service function.
# Collaborates:  eval/rubric.py, pipeline.py, api.py (POST /v1/eval/run).
# Tests:         tests/eval/test_rubric.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E11-S03 - Reproducibility envelope
# Purpose:       Hash checks in-envelope, semantic checks across.
# Build:         mode: 'hash' | 'semantic'.
# Contract:      —
# Pattern:       Parameter.
# Collaborates:  eval/envelope.py.
# Tests:         tests/eval/test_envelope.py
# Assumptions:   A-15.
# <<< STORY-GUIDE


def run_eval(fixtures_dir, backend):
    raise NotImplementedError("US-PRE-E11-S01")
