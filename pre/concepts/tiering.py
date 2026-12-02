# >>> STORY-GUIDE  US-PRE-E13-S04 - Confidence-based model tiering
# Purpose:       Choose the model tier as a pure function of resolution confidence.
# Build:         choose_tier(resolutions, available_tiers) -> TierChoice(tier, reason, escalation_available).
# Contract:      no resolutions or all >= 0.9 -> 0; any partial 0.6-0.9 -> 1; any unknown proper noun -> 2 or flag; missing tier -> highest configured tier, escalation_available=False (only tier 0 now, Q-25).
# Pattern:       Pure function.
# Collaborates:  config.py, pipeline.py.
# Tests:         tests/concepts/test_tiering.py
# Assumptions:   A-20, Q-20.
# <<< STORY-GUIDE


def choose_tier(resolutions, available_tiers):
    raise NotImplementedError("US-PRE-E13-S04")
