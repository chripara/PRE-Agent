"""Append-only decision log (JSON lines).

Every pipeline step records what it decided as one JSON object:
``{ts, run_id, step, decision, data}``. With no path the log keeps records in memory,
which tests read through ``records``.
"""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class DecisionLog:
    """Structured log of engine decisions.

    State: the current ``run_id`` and, without a file, the in-memory ``records``.
    Use: call ``start_run()`` once per request, then ``record()`` for each decision.
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.run_id = ""
        self.records: list[dict[str, Any]] = []

    def start_run(self) -> str:
        """Start a new run and return its id (a random UUID, used only for log correlation)."""
        self.run_id = uuid.uuid4().hex
        return self.run_id

    def record(self, step: str, decision: str, **data: Any) -> None:
        """Append one decision.

        Does: writes a JSON line to the file, or keeps it in memory when no path is set.
        Takes: step (pipeline step name), decision (short verb such as "generated"), data
        (JSON-serialisable details).
        """
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "run_id": self.run_id,
            "step": step,
            "decision": decision,
            "data": data,
        }
        if self.path is None:
            self.records.append(entry)
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
