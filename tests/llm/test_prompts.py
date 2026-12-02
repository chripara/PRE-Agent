# >>> STORY-GUIDE  US-PRE-E00-S05 - tests
# Purpose:       Criterion tests for US-PRE-E00-S05, US-PRE-E02-S04.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/llm/test_prompts.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E00-S05: not implemented")
def test_prompt_version_in_output(): ...


@pytest.mark.skip(reason="US-PRE-E00-S05: not implemented")
def test_reproducibility_key_fields(): ...


@pytest.mark.skip(reason="US-PRE-E00-S05: not implemented")
def test_changed_template_requires_bump(): ...


@pytest.mark.skip(reason="US-PRE-E02-S04: not implemented")
def test_user_text_is_delimited(): ...
