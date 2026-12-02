# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Error codes shared by all stories.
# Build:         Error code constants.
# Contract:      INVALID_INPUT, MODEL_INCOMPATIBLE, LLM_OUTPUT_INVALID, RESOURCE_NOT_FOUND (spec);
#                BUSY, LLM_TIMEOUT, INTERNAL (R4, Q-30); ERROR_STATUS: code -> HTTP status.
# Pattern:       Constants module.
# Collaborates:  errors.py, pipeline.py, catalog.py, budget.py.
# Tests:         covered by users' tests
# Assumptions:   none.
# <<< STORY-GUIDE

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

