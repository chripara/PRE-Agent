"""Golden-output regeneration and approval (US-PRE-E11-S02).

Two steps, never one:
1. ``regenerate`` runs every golden fixture (``tests/golden/*.json``) through the pipeline and
   writes the results as candidates into a separate folder, with a unified diff against the
   approved fixtures. The approved fixtures are never touched.
2. ``approve`` (a person's explicit call, ``POST /v1/golden/approve``, A-14) copies the candidates
   over the approved fixtures and records the approver.

Every candidate header records what changed in the run's identity since the approved fixture
(``changes``: ``model_sha256``, ``quantization``, ``runtime_version``, ``prompt_version``,
``envelope_key``, each ``{"from", "to"}``). ``approve`` refuses (GOLDEN_UNRECORDED, 409) when a
candidate's recorded changes do not match its fingerprint, or when its output differs from the
approved one with no recorded change: an output shift nobody can explain is not approved.
"""

import difflib
import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pre import pipeline
from pre.config import Settings
from pre.constants import GOLDEN_UNRECORDED, INVALID_INPUT, RESOURCE_NOT_FOUND
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.eval.envelope import envelope_key
from pre.llm.backend import LlmBackend
from pre.llm.prompts import load_prompts
from pre.schema import LlmExpansion, RefineRequest

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "tests" / "golden"
CANDIDATES = REPO / ".golden-candidates"
TRACKED = ("model_sha256", "quantization", "runtime_version", "prompt_version")


@dataclass(frozen=True)
class Regeneration:
    """Where the candidates are, the diff against the approved fixtures, and the recorded
    changes per fixture."""

    candidates_dir: Path
    diff: str
    changes: dict[str, dict[str, dict[str, Any]]]


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def recorded_changes(old: dict[str, Any], new: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the identity fields that differ between two golden headers, as ``{from, to}``."""
    before = {
        **{k: old["fingerprint"].get(k) for k in TRACKED},
        "envelope_key": old.get("envelope_key"),
    }
    after = {
        **{k: new["fingerprint"].get(k) for k in TRACKED},
        "envelope_key": new.get("envelope_key"),
    }
    return {k: {"from": before[k], "to": after[k]} for k in before if before[k] != after[k]}


def regenerate(
    golden_dir: Path,
    settings: Settings,
    backend: LlmBackend,
    candidates_root: Path,
    names: Iterable[str] | None = None,
) -> Regeneration:
    """Run the golden fixtures and write candidates plus a diff; never overwrite a fixture.

    Takes: the approved fixtures folder, the settings and backend of the run, the folder that
    holds candidate runs, and optionally the fixture names (file stems) to regenerate.
    Returns: ``Regeneration``. The candidates go to ``candidates_root/<12 hex>`` (a hash of
    their content, so the same run gives the same folder); ``diff`` is a unified diff per file.
    Fails with: RESOURCE_NOT_FOUND for an unknown fixture name, INVALID_INPUT when the
    candidates folder is inside the golden folder; the pipeline's errors.
    """
    golden_dir, candidates_root = golden_dir.resolve(), candidates_root.resolve()
    if candidates_root == golden_dir or candidates_root.is_relative_to(golden_dir):
        raise PreError(INVALID_INPUT, "candidates must be written outside the golden folder")
    paths = {p.stem: p for p in sorted(golden_dir.glob("*.json"))}
    wanted = list(names) if names is not None else list(paths)
    unknown = [n for n in wanted if n not in paths]
    if unknown:
        raise PreError(RESOURCE_NOT_FOUND, "unknown golden fixture", {"fixtures": unknown})
    prompt_sha = load_prompts(settings.prompts_path).content_sha256
    candidates: dict[str, dict[str, Any]] = {}
    for name in wanted:
        old = _load(paths[name])
        output = pipeline.run(
            RefineRequest(text=old["input"]["text"]), settings, backend, DecisionLog()
        )
        header: dict[str, Any] = {
            "fingerprint": output.meta.fingerprint.model_dump(),
            "prompt_sha256": prompt_sha,
            "envelope_key": envelope_key(
                output.meta.fingerprint, settings.inference, settings.hardware_class
            ),
            "approved_by": None,
        }
        header["changes"] = recorded_changes(old["header"], header)
        expected = output.model_dump(include=set(LlmExpansion.model_fields))
        candidates[name] = {"header": header, "input": old["input"], "expected": expected}
    run_id = hashlib.sha256(_dump(candidates).encode("utf-8")).hexdigest()[:12]
    out = candidates_root / run_id
    out.mkdir(parents=True, exist_ok=True)
    diffs: list[str] = []
    for name, case in candidates.items():
        (out / f"{name}.json").write_text(_dump(case), encoding="utf-8")
        diffs += difflib.unified_diff(
            paths[name].read_text(encoding="utf-8").splitlines(keepends=True),
            _dump(case).splitlines(keepends=True),
            f"golden/{name}.json",
            f"candidate/{name}.json",
        )
    changes = {name: case["header"]["changes"] for name, case in candidates.items()}
    return Regeneration(out, "".join(diffs), changes)


def approve(candidates_dir: Path, golden_dir: Path, approver: str) -> int:
    """Replace the approved fixtures with the candidates of one run.

    Takes: the candidates folder from ``regenerate``, the golden folder, the approver's name.
    Returns: the number of fixtures replaced (each header gets ``approved_by``).
    Fails with: INVALID_INPUT (blank approver, no candidates), RESOURCE_NOT_FOUND (a candidate
    with no approved fixture), GOLDEN_UNRECORDED (recorded changes do not match the
    fingerprint, or the output changed with no recorded change). Nothing is written unless
    every candidate passes.
    """
    if not approver.strip():
        raise PreError(INVALID_INPUT, "approver must name a person")
    files = sorted(candidates_dir.glob("*.json"))
    if not files:
        raise PreError(INVALID_INPUT, "no candidates in the folder")
    approved: dict[Path, dict[str, Any]] = {}
    for path in files:
        target = golden_dir / path.name
        if not target.exists():
            raise PreError(
                RESOURCE_NOT_FOUND, "candidate has no golden fixture", {"file": path.name}
            )
        old, new = _load(target), _load(path)
        actual = recorded_changes(old["header"], new["header"])
        if new["header"].get("changes") != actual:
            raise PreError(
                GOLDEN_UNRECORDED,
                "candidate header does not record its fingerprint changes",
                {"file": path.name, "changes": actual},
            )
        if new["expected"] != old["expected"] and not actual:
            raise PreError(
                GOLDEN_UNRECORDED,
                "output changed but no model, quantization, runtime, prompt or envelope change "
                "is recorded",
                {"file": path.name},
            )
        new["header"]["approved_by"] = approver.strip()
        approved[target] = new
    for target, case in approved.items():
        target.write_text(_dump(case), encoding="utf-8")
    return len(approved)
