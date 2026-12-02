# >>> STORY-GUIDE  US-PRE-E10-S02 - tests
# Purpose:       Criterion tests for US-PRE-E10-S02.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/llm/test_extract.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E10-S02: not implemented")
def test_fenced_output(): ...


@pytest.mark.skip(reason="US-PRE-E10-S02: not implemented")
def test_prose_prefixed_output(): ...


@pytest.mark.skip(reason="US-PRE-E10-S02: not implemented")
def test_double_object_first_wins(): ...


@pytest.mark.skip(reason="US-PRE-E10-S02: not implemented")
def test_no_object_raises(): ...
