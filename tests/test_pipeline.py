# >>> STORY-GUIDE  US-PRE-BASE-S00 - tests
# Purpose:       Criterion tests for US-PRE-BASE-S00, US-PRE-E00-S06.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_pipeline.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_run_returns_valid_output_with_fake_backend(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_invalid_output_retried_once_then_error(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_each_step_writes_decision_record(): ...


@pytest.mark.skip(reason="US-PRE-E00-S06: not implemented")
def test_retry_only_on_validation_error(): ...
