# >>> STORY-GUIDE  US-PRE-E12-S01 - tests
# Purpose:       Criterion tests for US-PRE-E12-S01.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_guardrail.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E12-S01: not implemented")
def test_disabled_by_default(): ...


@pytest.mark.skip(reason="US-PRE-E12-S01: not implemented")
def test_remove_policy(): ...


@pytest.mark.skip(reason="US-PRE-E12-S01: not implemented")
def test_reject_policy(): ...


@pytest.mark.skip(reason="US-PRE-E12-S01: not implemented")
def test_decisions_logged(): ...
