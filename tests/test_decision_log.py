"""Tests for the decision log (US-PRE-BASE-S00)."""

import json

from pre.decision_log import DecisionLog


def test_records_kept_in_memory_without_path():
    log = DecisionLog()
    run_id = log.start_run()
    log.record("validate", "accepted", attempt=1)

    assert log.records[0]["run_id"] == run_id
    assert log.records[0]["data"] == {"attempt": 1}


def test_records_appended_as_json_lines(tmp_path):
    path = tmp_path / "logs" / "decisions.jsonl"
    log = DecisionLog(path)
    log.start_run()
    log.record("input", "accepted")
    log.record("output", "returned", model="qwen3:14b")

    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [line["step"] for line in lines] == ["input", "output"]
