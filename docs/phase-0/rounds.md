# Rounds

> **Summary.** One entry per Phase 0 round.
> Round 1 produced the full plan and skeleton from 20 stories.
> Round 2 applied your answers: Ollama + GPU target, CI approved; 8 new questions.

## Round 1 - 2026-12-02
- Answers applied: none (first round).
- Documents: all ten created; skeleton, README, CHANGELOG created.
- New questions: Q-1 to Q-21; pending approval A-01.

## Round 2 - 2026-12-02
- Answers applied: Q-1..Q-21 (Q-3 RTX 5070 Ti, Q-4 GPU, Q-14 Ollama + strongest suitable model -> qwen3:14b, Q-18 escape, Q-19 agent decision >= 2); A-01 approved.
- Documents changed: overview, story-breakdown (E00-S06/S07/S08/S09, E02-S04, E11-S03/S04, E13-S02/S04), architecture, data-model (Fingerprint), environment (rewritten), assumptions-and-questions, coverage, presentation, rounds.
- Skeleton changed: llm/backend.py, llm/grammar.py, llm/integrity.py, llm/budget.py, config.py, config/pre.yaml, schema.py, sanitize.py, concepts/resolver.py, concepts/tiering.py, eval/envelope.py, eval/entity_check.py, pyproject.toml (llama-cpp removed), README; added .github/workflows/ci.yml.
- Repo moved to your folder on branch `blueprint/phase-0` (main untouched, no push).
- New questions: Q-5b, Q-22..Q-28.

## Round 3 - 2026-12-02
- Answers applied: Q-5b (HTTP service only; stories unchanged, plan only), Q-22..Q-28 (Windows 11, fingerprint fields, exact token count, single tier, embeddings off, Ollama 0.40.19 / KMD 621.40 / CUDA UMD 13.5, Python 3.11.8).
- Documents changed: overview, story-breakdown (BASE, E00-S07, E11-S01, E11-S02), architecture, data-model (HTTP models), environment, assumptions-and-questions, coverage, presentation, rounds.
- Skeleton changed: `pre/cli.py` -> `pre/api.py`; `tests/test_cli.py` -> `tests/test_api.py`; guides in health.py, pipeline.py, eval/golden.py, eval/harness.py; pyproject/.python-version/CI to Python 3.11; README.
- New questions: Q-29..Q-31. Pending approval: A-02 (FastAPI, uvicorn, httpx).

## Round 4 (final) - 2026-12-02
- Answers applied: A-02 approved (fastapi, uvicorn; httpx dev); Q-29 localhost no auth; Q-30 plus 400/409/429/504/500; Q-31 strictly one request, concurrent -> 429.
- Documents changed: overview, architecture, data-model, environment, assumptions-and-questions, coverage, presentation, rounds.
- Skeleton changed: pyproject.toml, pre/api.py and pre/constants.py guides, tests/test_api.py.
- New questions: none. User confirmed completion ("teleia... proxwra"); waiting for the user's merge of `blueprint/phase-0`.
