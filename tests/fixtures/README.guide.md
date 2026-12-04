>>> STORY-GUIDE  US-PRE-E01-S06 - fixtures
Purpose:       Input/expected fixtures for entity preservation (entities/).
Build:         entities/: hercules.json, zeus.json, generic_warrior.json (must fail).
Contract:      {"input": str, "must_contain": [..], "must_not_contain": [..], "fake_output": str}.
Pattern:       JSON fixtures read by parametrized tests.
Collaborates:  tests/test_entity_preservation.py.
Tests:         same.
Assumptions:   A-10.
<<< STORY-GUIDE
