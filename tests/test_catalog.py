# >>> STORY-GUIDE  US-PRE-E07-S03 - tests
# Purpose:       Criterion tests for US-PRE-E07-S03.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_catalog.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E07-S03: not implemented")
def test_unknown_lora_is_dropped_and_logged(): ...


@pytest.mark.skip(reason="US-PRE-E07-S03: not implemented")
def test_user_requested_unknown_raises_resource_not_found(): ...


@pytest.mark.skip(reason="US-PRE-E07-S03: not implemented")
def test_cyberpunk_v9_fixture(): ...
