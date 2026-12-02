# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Shared fixtures.
# Build:         fake_backend fixture with scripted outputs.
#                tmp settings fixture.
# Contract:      fake_backend(outputs: list[str]) -> FakeBackend.
# Pattern:       pytest fixtures.
# Collaborates:  pre/llm/backend.py.
# Tests:         all tests
# Assumptions:   none.
# <<< STORY-GUIDE

import pytest  # noqa: F401
