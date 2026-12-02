# >>> STORY-GUIDE  US-PRE-E13-S03 - Authoritative grounding-block injection
# Purpose:       Turn resolutions into an authoritative is / is_NOT block.
# Build:         grounding_block(resolutions, kb) -> str | None.
# Contract:      Text: 'AUTHORITATIVE CONCEPT: zeus | is: ... | is_NOT: ...' (format proposal).
# Pattern:       Pure function.
# Collaborates:  llm/prompts.py.
# Tests:         tests/concepts/test_grounding.py
# Assumptions:   Q-9, Q-12.
# <<< STORY-GUIDE


def grounding_block(resolutions, kb):
    raise NotImplementedError("US-PRE-E13-S03")
