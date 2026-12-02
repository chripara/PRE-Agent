"""Shared constants: error codes and their HTTP status.

The first four codes come from the stories; BUSY, LLM_TIMEOUT and INTERNAL were added
in Phase 0 round 4 (Q-30). ``ERROR_STATUS`` is the single code-to-status table used by
``pre.api``.
"""

# >>> STORY-GUIDE  US-PRE-E02-S04 - Prompt-injection resistance
# Purpose:       Delimiters and known injection patterns used by sanitize and prompts.
# Build:         DATA_OPEN/DATA_CLOSE delimiter strings.
#                INJECTION_PATTERNS: list of compiled regexes (instruction override, role swap, JSON escape, fence).
# Contract:      DATA_OPEN = '<<<USER_DATA>>>', DATA_CLOSE = '<<<END_USER_DATA>>>' (examples).
# Pattern:       Constants module.
# Collaborates:  sanitize.py, llm/prompts.py.
# Tests:         tests/test_sanitize.py
# Assumptions:   A-11; Q-18.
# <<< STORY-GUIDE

INVALID_INPUT = "INVALID_INPUT"
RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
LLM_OUTPUT_INVALID = "LLM_OUTPUT_INVALID"
MODEL_INCOMPATIBLE = "MODEL_INCOMPATIBLE"
BUSY = "BUSY"
LLM_TIMEOUT = "LLM_TIMEOUT"
INTERNAL = "INTERNAL"

ERROR_STATUS: dict[str, int] = {
    INVALID_INPUT: 422,
    RESOURCE_NOT_FOUND: 422,
    BUSY: 429,
    INTERNAL: 500,
    LLM_OUTPUT_INVALID: 502,
    MODEL_INCOMPATIBLE: 503,
    LLM_TIMEOUT: 504,
}
