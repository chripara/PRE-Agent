# >>> STORY-GUIDE  US-PRE-E02-S04 - Prompt-injection resistance and input sanitization
# Purpose:       Neutralize known injection patterns before text reaches the model.
# Build:         sanitize(text) -> (clean_text, findings).
#                Strip control characters; escape delimiter look-alikes, fences and matched patterns (keep the text, Q-18 answered: escape).
# Contract:      sanitize(text: str) -> SanitizeResult(text, findings: list[str]).
# Pattern:       Pure function.
# Collaborates:  constants.py, pipeline.py.
# Tests:         tests/test_sanitize.py
# Assumptions:   A-11, Q-18.
# <<< STORY-GUIDE


def sanitize(text):
    raise NotImplementedError("US-PRE-E02-S04")
