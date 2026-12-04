# Prompt Refinement Engine (PRE)

## What it is
A local HTTP service that expands one English scene description into a detailed, model-specific image prompt (JSON) using a local LLM served by Ollama (three model tiers: `qwen3:4b` by default, `qwen3:8b` and `qwen3:14b` for names the knowledge base knows less well). Used by authors, technical directors, SREs and QA.

## What it does now
- Base service (US-PRE-BASE-S00): `POST /v1/refine` returns a validated prompt JSON from the local Ollama model (one retry when the reply has no JSON object or fails validation); `GET /v1/health`; structured errors; strictly one request at a time; decision log in `logs/decisions.jsonl`.
- Model integrity (US-PRE-E00-S07): runs only the model whose Ollama digest is pinned in `config/pre.yaml`; output `meta`, decision log and health carry the runtime fingerprint (model, digest, quantization, Ollama version); health reports the GPU share of the loaded model.
- Locked inference profile (US-PRE-E00-S08): all Ollama options pinned in `config/pre.yaml` and logged per run; same input, same machine -> byte-identical JSON ([reproducibility](docs/reproducibility.md)).
- Prompt versioning (US-PRE-E00-S05): `prompts/system.yaml` carries `prompt_version` and `content_sha256`; the version is in every fingerprint; golden fixtures are gated on it ([tests/golden](tests/golden/README.md)).
- Grammar-constrained decoding (US-PRE-E00-S06): the model can only write JSON of the output shape (schema sent as Ollama `format`); one retry only for content the schema cannot check, such as value ranges.
- JSON extraction (US-PRE-E10-S02): formatting noise around the JSON (fences, prose, extra objects) is stripped before validation; a reply with no JSON object gets the one retry.
- Token budget (US-PRE-E00-S09): the context is measured before inference; optional parts (preset notes, SSA, grounding, controls) are dropped in that order when it does not fit; a text that alone is too long gets 422 `INVALID_INPUT` (`context_overflow`). Each request costs one extra dry call to Ollama for the count.
- Injection resistance (US-PRE-E02-S04): user text and SSA are sanitized and sent as a delimited data section that the system prompt treats as scene description only; findings are logged.
- Catalog grounding (US-PRE-E07-S03): LoRAs, ControlNet types and style presets the model suggests are kept only if they are in `data/catalog.yaml` (others dropped and logged); a resource requested in `controls` that is not in the catalog gets 422 `RESOURCE_NOT_FOUND`. The catalog ids are placeholders until the real list is supplied (Q-32).
- Named figures (US-PRE-E01-S06): the system prompt tells the model to keep a named character, deity or known figure with its iconic attributes (weapons, appearance, powers) instead of a generic stand-in; checked by entity fixtures.
- Concept knowledge base (US-PRE-E13-S01): `data/kb/concepts.yaml` holds one versioned description per known figure (iconic attributes and common confusions); its `kb_version` is in every output. Names in the text are matched to it from E13-S02 on.
- Concept resolution (US-PRE-E13-S02): before the model runs, names in the text are matched to the KB (exact id, alias, or `unknown` for capitalized names it does not know), each with a confidence; the matches are logged.
- Grounding block (US-PRE-E13-S03): what the KB says about each matched figure (what it is and is not) is given to the model as authoritative; your own words still come first, and the KB never changes the scene you wrote.
- Model tiering (US-PRE-E13-S04): each request gets a model tier from how well the KB knows its names (0 small, 1 mid, 2 large); the tier is in every output. Since US-PRE-E13-S06 each tier has its own model (qwen3:4b, 8b, 14b), checked against its pinned digest before it runs.
- Provenance (US-PRE-E13-S05): the output lists each name it found, where it is in the text, what it was matched to, whether the KB, your text or the model decided its meaning, and the KB version, tier and seed used.
- Quality harness (US-PRE-E11-S01): a rule-based score (subject kept, no contradiction, all fields filled, negatives, no repeats) for a set of eval fixtures; tests fail when the score drops below `eval/baseline.json`. Run it against the real model with `python -m pre.eval.harness --live` or `POST /v1/eval/run`.
- Reproducibility envelope (US-PRE-E11-S03): identical bytes are promised only on the same model, Ollama version, prompt, settings and machine class; set `hardware_class` in `config/pre.yaml` to name yours. Other machines are checked for the same meaning instead (`python -m pre.eval.harness --golden`).
- Golden outputs (US-PRE-E11-S02): when the model, Ollama or prompt changes, `POST /v1/golden/regenerate` shows what the approved outputs would become and why; nothing changes until you call `POST /v1/golden/approve` with your name.
- Entity meaning check (US-PRE-E11-S04): for each name the KB knows, the prompt must carry at least two of its attributes and none of its known confusions ("Zeus, a warrior on a mountain" fails). Failures are written to the decision log and scored by the quality harness.
- Content guardrail (US-PRE-E12-S01, off by default): list unwanted words in `data/banned_terms.yaml` and set `guardrail.enabled: true` in `config/pre.yaml`; they are removed from the generated prompt, or the request is refused with `policy: reject`.

Next stories: see the build order in [docs/phase-0/dependency-graph.md](docs/phase-0/dependency-graph.md).

## What it will do
- Reproducible, pinned runtime: versioned prompts, model checksum and fingerprint, locked inference config, token budget (E00).
- Safe inputs: user text treated as data, never as instructions (E02).
- Grounded outputs: only catalog resources (E07), robust JSON extraction (E10).
- Known figures keep their identity via a concept knowledge base (E01, E13).
- Quality gates and golden outputs within a defined reproducibility envelope (E11).
- Optional content guardrail (E12).
See [docs/phase-0/overview.md](docs/phase-0/overview.md).

## Architecture in brief
`POST /v1/refine` (api) -> `pipeline.run()` -> sanitize -> resolve concepts -> tier -> build prompt -> LLM (grammar) -> extract -> validate -> catalog -> guardrail -> output. Details: [architecture](docs/phase-0/architecture.md), [data model](docs/phase-0/data-model.md).

## Getting started
- Requirements: Python 3.11; for real inference an NVIDIA GPU (target RTX 5070 Ti, 16 GB) with a current driver, and Ollama running locally with `OLLAMA_NUM_PARALLEL=1` and `ollama pull qwen3:4b`, `ollama pull qwen3:8b`, `ollama pull qwen3:14b` (see [environment](docs/phase-0/environment.md)).
- Install: `python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"` .
- Configure: `config/pre.yaml`; the system prompt is `prompts/system.yaml` (after editing `text`, bump `prompt_version` and set the new `content_sha256`). Set `model.digest` to the digest Ollama reports for the model (`curl -s http://127.0.0.1:11434/api/tags`, field `digest` of `qwen3:4b`), and `tiers.1.digest` / `tiers.2.digest` for `qwen3:8b` / `qwen3:14b`; until then refine and health answer 503 `MODEL_INCOMPATIBLE` (fail closed), and a request routed to a tier without a digest fails the same way.
- Run: `uvicorn pre.api:create_default_app --factory --host 127.0.0.1 --port 8080 --workers 1` (config: `config/pre.yaml`, override with `PRE_CONFIG`), then `POST /v1/refine` with `{"text": "Zeus on Olympus at dawn"}`.
- Test: `pytest` (real-model tests with Ollama running: `pytest -m model`, e.g. the 20-run repeatability check). CI: `.github/workflows/ci.yml`. After changing `LlmExpansion` in `pre/schema.py`, regenerate the decoding schema: `python -m pre.llm.grammar`. Lint: `ruff check . && ruff format --check . && mypy pre`.
- Database migrations: none (no database).

## Project layout
```
pre/            engine package (llm/, concepts/, eval/)
prompts/        versioned prompt templates
data/           catalog, banned terms, knowledge base
config/         pinned settings
eval/           quality baseline
tests/          mirror of pre/, fixtures, golden outputs
docs/           phase-0 plan, run logs, reproducibility
stories/        epics and stories (source of truth)
```

## For agents and contributors
- Plan: `docs/phase-0/`; stories: `stories/EPICS_AND_STORIES.md`.
- Conventions: see the conventions table in `docs/phase-0/architecture.md`; guide blocks and headers per the comment guide (guide blocks are replaced by summary headers when a story implements a file).
- Rules: tests alongside code; one story per branch and pull request; never push to the main branch; run log per story in `docs/run-log/`.
- Open questions: `docs/phase-0/assumptions-and-questions.md`.
