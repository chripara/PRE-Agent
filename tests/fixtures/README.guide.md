>>> STORY-GUIDE  US-PRE-E01-S06 / US-PRE-E02-S04 - fixtures
Purpose:       Input/expected fixtures for entity preservation (entities/) and the adversarial suite (adversarial/).
Build:         entities/: hercules.json, zeus.json, generic_warrior.json (must fail). adversarial/: override.json, role_swap.json, json_escape.json, fence.json.
Contract:      {"input": str, "must_contain": [..], "must_not_contain": [..], "fake_output": str}.
Pattern:       JSON fixtures read by parametrized tests.
Collaborates:  tests/test_entity_preservation.py, tests/test_sanitize.py.
Tests:         same.
Assumptions:   A-10.
<<< STORY-GUIDE
