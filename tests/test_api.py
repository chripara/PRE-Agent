# >>> STORY-GUIDE  US-PRE-BASE-S00 - tests
# Purpose:       Criterion tests for US-PRE-BASE-S00, US-PRE-E11-S01, US-PRE-E11-S02 (HTTP layer).
# Build:         One test per criterion; implement with the story (TestClient needs httpx, A-02).
# Contract:      names state the behaviour.
# Pattern:       pytest; fake backend fixture.
# Collaborates:  see story-breakdown.md
# Tests:         tests/test_api.py
# Assumptions:   Q-30.
# <<< STORY-GUIDE

import pytest


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_refine_returns_output_json(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_pre_error_mapped_to_status_and_error_body(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_health_endpoint(): ...


@pytest.mark.skip(reason="US-PRE-BASE-S00: not implemented")
def test_requests_processed_one_at_a_time(): ...


@pytest.mark.skip(reason="US-PRE-E11-S01: not implemented")
def test_eval_run_endpoint(): ...


@pytest.mark.skip(reason="US-PRE-E11-S02: not implemented")
def test_golden_endpoints(): ...
