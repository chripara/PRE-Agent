# >>> STORY-GUIDE  US-PRE-E00-S08 - tests
# Purpose:       Criterion tests for US-PRE-E00-S08.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_config.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-E00-S08: not implemented")
def test_inference_lock_loaded(): ...


@pytest.mark.skip(reason="US-PRE-E00-S08: not implemented")
def test_inference_lock_rejects_unknown_keys(): ...


@pytest.mark.skip(reason="US-PRE-E00-S08: not implemented")
def test_lock_values_logged_per_run(): ...
