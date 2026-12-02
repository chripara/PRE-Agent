# >>> STORY-GUIDE  US-PRE-E11-S04 - Semantic entity-interpretation eval
# Purpose:       Check is / is_NOT attributes of resolved entities in positive_prompt.
# Build:         check(output, resolutions, kb) -> EntityCheck(missing, violating, passed).
# Contract:      passed = >=1 is-term present and no is_NOT term (Q-19).
# Pattern:       Pure function.
# Collaborates:  concepts/kb.py, eval/harness.py.
# Tests:         tests/eval/test_entity_check.py
# Assumptions:   A-16, Q-19.
# <<< STORY-GUIDE


def check(output, resolutions, kb):
    raise NotImplementedError("US-PRE-E11-S04")
