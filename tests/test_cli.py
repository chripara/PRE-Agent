# >>> STORY-GUIDE  US-PRE-BASE-S00 - tests
# Purpose:       Criterion tests for US-PRE-BASE-S00.
# Build:         One test per criterion; implement with the story.
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_cli.py
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_run_prints_output_json(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_error_printed_as_json_exit_1(): ...
