# >>> STORY-GUIDE  US-PRE-E00-S07 - tests
# Purpose:       Criterion tests for US-PRE-E00-S07.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/llm/test_integrity.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_matching_hash_passes(): ...


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_mismatch_raises_model_incompatible_with_hashes(): ...


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_model_not_pulled_raises_model_incompatible(): ...


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_missing_expected_hash_fails_closed(): ...


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_fingerprint_recorded(): ...
