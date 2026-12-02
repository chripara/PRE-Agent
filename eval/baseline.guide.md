>>> STORY-GUIDE  US-PRE-E11-S01 - Expansion-quality evaluation harness
Purpose:       Pinned aggregate quality baseline the CI gate compares against (eval/baseline.json).
Build:         Create eval/baseline.json from the first approved harness run.
Contract:      {"rubric_version": "1.0.0", "aggregate": <float>, "per_fixture": {...}}.
Pattern:       Data file, changed only by an approved run.
Collaborates:  pre/eval/harness.py.
Tests:         tests/eval/test_rubric.py::test_aggregate_below_baseline_fails
Assumptions:   Q-21.
<<< STORY-GUIDE
