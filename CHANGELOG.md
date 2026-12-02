# Changelog

## [Unreleased]
### Added
- US-PRE-BASE-S00: local HTTP service with `POST /v1/refine` (validated prompt JSON from Ollama, one retry on invalid output) and `GET /v1/health`; structured error bodies with fixed status codes; one request at a time (429 when busy); JSON-lines decision log.
- Phase 0: project skeleton (package layout, stubs with story guides, pinned manifest) and plan documents for v2.1 stories. No behaviour implemented yet.
