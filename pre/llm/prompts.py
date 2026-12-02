# >>> STORY-GUIDE  US-PRE-E00-S05 - System-prompt / template versioning
# Purpose:       Load versioned templates and refuse silent edits.
# Build:         load_prompts(path) -> PromptSet(version, text, content_sha256).
#                verify: sha of text must equal content_sha256 recorded with the version.
# Contract:      load_prompts(path) -> PromptSet; mismatch -> PreError(INVALID_INPUT, 'template changed without prompt_version bump').
# Pattern:       Loader returning frozen dataclass.
# Collaborates:  pipeline.py, schema.py.
# Tests:         tests/llm/test_prompts.py
# Assumptions:   A-5, Q-10.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E02-S04 - Prompt-injection resistance
# Purpose:       Wrap user text and SSA in data delimiters.
# Build:         build_user_message(text, ssa, controls) using DATA_OPEN/DATA_CLOSE.
# Contract:      build_user_message(...) -> str.
# Pattern:       Function.
# Collaborates:  constants.py, sanitize.py.
# Tests:         tests/llm/test_prompts.py::test_user_text_is_delimited
# Assumptions:   Q-15.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S03 - Authoritative grounding block
# Purpose:       Insert grounding blocks between system prompt and user data.
# Build:         build_user_message accepts grounding text.
# Contract:      grounding: str | None.
# Pattern:       Function parameter.
# Collaborates:  concepts/grounding.py, llm/budget.py.
# Tests:         tests/concepts/test_grounding.py
# Assumptions:   Q-12.
# <<< STORY-GUIDE


def load_prompts(path):
    raise NotImplementedError("US-PRE-E00-S05")
