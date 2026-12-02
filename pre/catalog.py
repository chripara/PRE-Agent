# >>> STORY-GUIDE  US-PRE-E07-S03 - Hallucinated-resource validation
# Purpose:       Keep only resources that exist in the versioned catalog.
# Build:         load_catalog(path) -> Catalog(version, loras, controlnet_types, style_presets).
#                ground(output, catalog, requested) -> output without unknown items; user-requested unknown -> RESOURCE_NOT_FOUND.
# Contract:      ground(output: PreOutput, catalog: Catalog, requested: Requested, log) -> PreOutput.
# Pattern:       Loader + pure function.
# Collaborates:  pipeline.py, decision_log.py.
# Tests:         tests/test_catalog.py
# Assumptions:   A-12.
# <<< STORY-GUIDE


def ground(output, catalog, requested, log):
    raise NotImplementedError("US-PRE-E07-S03")
