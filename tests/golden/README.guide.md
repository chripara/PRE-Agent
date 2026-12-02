>>> STORY-GUIDE  US-PRE-E00-S05 / US-PRE-E11-S02 - golden fixtures
Purpose:       Approved golden outputs with a header that records the fingerprint.
Build:         E00-S05: header format + gate test. E11-S02: regeneration and approval.
Contract:      {"header": {"fingerprint": {...}, "envelope_key": str, "approved_by": str}, "input": {...}, "expected": {...}}.
Pattern:       JSON files, one per fixture.
Collaborates:  pre/eval/golden.py, tests/test_golden_gate.py.
Tests:         tests/test_golden_gate.py, tests/eval/test_golden.py.
Assumptions:   Q-10, Q-11.
<<< STORY-GUIDE
