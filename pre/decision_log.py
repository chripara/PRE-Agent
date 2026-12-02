# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Structured decision log required by many stories ('decisions logged').
# Build:         DecisionLog(path|None) with record(step, decision, **data) appending one JSON line.
#                run_id per pipeline run.
# Contract:      record(step: str, decision: str, **data) -> None; records = {ts, run_id, step, decision, data}.
#                In-memory mode when path is None (tests read .records).
# Pattern:       Plain class, append-only JSONL.
# Collaborates:  pipeline.py and all steps.
# Tests:         tests/test_decision_log.py
# Assumptions:   Q-17.
# <<< STORY-GUIDE


class DecisionLog:
    pass
