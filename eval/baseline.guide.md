# Quality baseline

`baseline.json` is the pinned aggregate quality score of the expansion-quality harness
(US-PRE-E11-S01): `{"rubric_version", "aggregate", "per_fixture": {name: score}}`.
CI runs `python -m pre.eval.harness --check-baseline` and fails when the aggregate of the eval
fixtures (`tests/fixtures/eval/`) drops below `aggregate`, or when the rubric version changed.

Change it only from an approved run: `python -m pre.eval.harness --write-baseline` (replay,
the CI mode) or with `--live` on the PC with Ollama. This file kept its `.guide.md` name so no
file was deleted.
