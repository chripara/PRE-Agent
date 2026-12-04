>>> STORY-GUIDE  US-PRE-E11-S02 - golden fixtures
Purpose:       Regenerate golden outputs with the real model and approve them.
Build:         E11-S02: regeneration and approval (the header format and the gate exist since US-PRE-E00-S05, see README.md).
Contract:      {"header": {"fingerprint": {...}, "prompt_sha256": str, "envelope_key": str, "approved_by": str}, "input": {...}, "expected": {...}}.
Pattern:       JSON files, one per fixture.
Collaborates:  pre/eval/golden.py, tests/test_golden_gate.py.
Tests:         tests/eval/test_golden.py.
Assumptions:   Q-10, Q-11.
<<< STORY-GUIDE
