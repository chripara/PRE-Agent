# >>> STORY-GUIDE  US-PRE-BASE-S00 - tests
# Purpose:       Criterion tests for US-PRE-BASE-S00, US-PRE-E00-S07.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_health.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_health_ok(): ...


@pytest.mark.skip(reason="US-PRE-E00-S07: not implemented")
def test_health_exposes_fingerprint(): ...
