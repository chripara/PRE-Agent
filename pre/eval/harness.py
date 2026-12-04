"""Offline quality harness (US-PRE-E11-S01): score every eval fixture with the rubric and
compare the aggregate with the pinned baseline (``eval/baseline.json``).

Fixtures are the JSON files in ``tests/fixtures/eval/`` (shared contract,
tests/fixtures/README.guide.md). Two sources of the expansion to score:
- replay (no backend): the fixture's recorded ``fake_output``. Fully offline and deterministic;
  CI and the baseline use it, so it gates changes to the rubric, the fixtures and the checks.
- live (a backend): the fixture input goes through the real pipeline (``pipeline.run``); run it
  on the PC with Ollama to score the current prompt and model (``--live``,
  ``POST /v1/eval/run``).
The aggregate is the mean fixture score. The check fails when it is below the baseline's
aggregate or when the baseline was pinned with another rubric version.

CLI: ``python -m pre.eval.harness --check-baseline`` (exit 1 when below the baseline);
``--live`` uses ``config/pre.yaml`` and Ollama; ``--write-baseline`` pins a new baseline from
the run (only after the result is approved).

Golden check (US-PRE-E11-S03): ``check_golden`` runs every golden fixture (``tests/golden/``)
through the pipeline and compares the result with the approved ``expected`` under the
reproducibility-envelope policy (``pre.eval.envelope.conformance``): hash inside the envelope
recorded in the fixture header, semantic (schema + rubric) across envelopes.
CLI: ``python -m pre.eval.harness --golden`` (needs Ollama; exit 1 when a fixture fails).
"""

import argparse
import json
import sys
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

from pre import pipeline
from pre.concepts.kb import KnowledgeBase, load_kb
from pre.config import Settings, load_settings
from pre.decision_log import DecisionLog
from pre.eval.envelope import Conformance, conformance, envelope_key
from pre.eval.rubric import RUBRIC_VERSION, RubricResult, score
from pre.llm.backend import LlmBackend, OllamaBackend
from pre.llm.extract import extract_json
from pre.schema import LlmExpansion, RefineRequest

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "eval"
BASELINE = REPO / "eval" / "baseline.json"
GOLDEN = REPO / "tests" / "golden"
BANNED = REPO / "data" / "banned_terms.yaml"
CONFIG = REPO / "config" / "pre.yaml"


@dataclass(frozen=True)
class Report:
    """Per-fixture results, the aggregate, the baseline it was compared with, and the verdict."""

    rubric_version: str
    source: str
    per_fixture: dict[str, RubricResult]
    aggregate: float
    baseline: float | None
    passed: bool
    reason: str

    def as_dict(self) -> dict[str, Any]:
        """Return the report as plain JSON-ready data."""
        return asdict(self)


def load_fixtures(fixtures_dir: Path) -> dict[str, dict[str, Any]]:
    """Return every fixture of the folder by file stem, sorted by name."""
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(fixtures_dir.glob("*.json"))
    }


def load_banned(path: Path) -> tuple[str, ...]:
    """Return the banned terms (``terms`` list of the file; none until US-PRE-E12-S01)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    terms = data.get("terms", []) if isinstance(data, dict) else []
    return tuple(str(t) for t in terms)


def load_baseline(path: Path) -> dict[str, Any] | None:
    """Return the pinned baseline, or ``None`` when there is none yet."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _expansion(
    case: dict[str, Any], settings: Settings | None, backend: LlmBackend | None
) -> LlmExpansion:
    if backend is None:
        data, _ = extract_json(case["fake_output"])
        return LlmExpansion.model_validate(data)
    if settings is None:
        raise ValueError("a live run needs settings")
    request = RefineRequest(text=case["input"])
    return pipeline.run(request, settings, backend, DecisionLog())


def run_eval(
    fixtures_dir: Path,
    kb: KnowledgeBase,
    baseline: dict[str, Any] | None,
    backend: LlmBackend | None = None,
    settings: Settings | None = None,
    banned: Iterable[str] = (),
) -> Report:
    """Score every fixture and compare the aggregate with the baseline.

    Takes: the fixtures folder, the KB, the pinned baseline (``None``: nothing to compare),
    and for a live run a backend and settings; the banned terms.
    Returns: ``Report``. ``passed`` is False when the aggregate is below the baseline, the
    baseline has another rubric version, or there are no fixtures.
    """
    banned = tuple(banned)
    results = {
        name: score(_expansion(case, settings, backend), case, kb, banned)
        for name, case in load_fixtures(fixtures_dir).items()
    }
    aggregate = round(sum(r.score for r in results.values()) / len(results), 4) if results else 0.0
    pinned = baseline["aggregate"] if baseline else None
    if not results:
        passed, reason = False, "no fixtures"
    elif baseline is None:
        passed, reason = True, "no baseline pinned"
    elif baseline.get("rubric_version") != RUBRIC_VERSION:
        passed, reason = False, "baseline was pinned with another rubric version"
    elif aggregate < baseline["aggregate"]:
        passed, reason = False, "aggregate below baseline"
    else:
        passed, reason = True, "aggregate at or above baseline"
    source = "live" if backend is not None else "replay"
    return Report(RUBRIC_VERSION, source, results, aggregate, pinned, passed, reason)


def baseline_data(report: Report) -> dict[str, Any]:
    """Return the ``eval/baseline.json`` content for a run (pin only an approved run)."""
    return {
        "rubric_version": report.rubric_version,
        "aggregate": report.aggregate,
        "per_fixture": {name: r.score for name, r in report.per_fixture.items()},
    }


def check_golden(
    golden_dir: Path,
    kb: KnowledgeBase,
    settings: Settings,
    backend: LlmBackend,
    banned: Iterable[str] = (),
) -> dict[str, Conformance]:
    """Run every golden fixture and compare it with its approved output.

    Takes: the golden folder, the KB, the settings (inference lock and ``hardware_class`` give
    this run's envelope key), the backend and the banned terms.
    Returns: one ``Conformance`` per fixture, by file stem. A fixture whose header
    ``envelope_key`` equals this run's key is compared by hash; any other by schema + rubric
    (the fixture's ``input.text`` is the rubric input).
    """
    banned = tuple(banned)
    results: dict[str, Conformance] = {}
    for name, case in load_fixtures(golden_dir).items():
        text = case["input"]["text"]
        output = pipeline.run(RefineRequest(text=text), settings, backend, DecisionLog())
        key = envelope_key(output.meta.fingerprint, settings.inference, settings.hardware_class)
        results[name] = conformance(
            case["expected"],
            output.model_dump(),
            case["header"].get("envelope_key"),
            key,
            {"input": text},
            kb,
            banned,
        )
    return results


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point; returns the process exit code (0 passed, 1 failed)."""
    parser = argparse.ArgumentParser(description="Expansion-quality harness (US-PRE-E11-S01)")
    parser.add_argument("--check-baseline", action="store_true", help="exit 1 below baseline")
    parser.add_argument("--live", action="store_true", help="run the pipeline with Ollama")
    parser.add_argument("--write-baseline", action="store_true", help="pin this run")
    parser.add_argument("--golden", action="store_true", help="envelope check of tests/golden")
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    args = parser.parse_args(argv)
    settings = load_settings(CONFIG)
    if args.golden:
        golden = check_golden(
            GOLDEN,
            load_kb(settings.kb_path),
            settings,
            OllamaBackend(settings),
            load_banned(BANNED),
        )
        print(json.dumps({name: asdict(c) for name, c in golden.items()}, indent=2))
        return 0 if all(c.passed for c in golden.values()) else 1
    backend = OllamaBackend(settings) if args.live else None
    report = run_eval(
        args.fixtures,
        load_kb(settings.kb_path),
        load_baseline(args.baseline),
        backend,
        settings,
        load_banned(BANNED),
    )
    print(json.dumps(report.as_dict(), indent=2))
    if args.write_baseline:
        args.baseline.write_text(json.dumps(baseline_data(report), indent=2) + "\n", "utf-8")
    return 0 if report.passed or not args.check_baseline else 1


if __name__ == "__main__":
    sys.exit(main())
