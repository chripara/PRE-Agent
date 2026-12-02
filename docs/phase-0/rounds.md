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
