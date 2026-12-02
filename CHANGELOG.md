# Changelog

## [Unreleased]
### Added
- US-PRE-E00-S08: locked inference profile in `config/pre.yaml` (`inference`: thread/batch/context/GPU, seed, greedy sampling, think off); sent with every Ollama request, logged once per run, seed recorded in the fingerprint; `docs/reproducibility.md` documents the profile and float non-determinism. **Breaking:** `config/pre.yaml` needs the `inference` section.
- US-PRE-E00-S07: the engine checks that the installed Ollama model has the digest pinned in `config/pre.yaml` (`model.digest`) and refuses to run otherwise (503 `MODEL_INCOMPATIBLE` with expected/actual); output `meta`, decision log and `GET /v1/health` carry the runtime fingerprint; health also reports the model's GPU share. **Breaking:** `meta.model_name` moved to `meta.fingerprint.model_name`.
- US-PRE-BASE-S00: local HTTP service with `POST /v1/refine` (validated prompt JSON from Ollama, one retry on invalid output) and `GET /v1/health`; structured error bodies with fixed status codes; one request at a time (429 when busy); JSON-lines decision log.
- Phase 0: project skeleton (package layout, stubs with story guides, pinned manifest) and plan documents for v2.1 stories. No behaviour implemented yet.
