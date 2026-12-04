# Data model

> **Summary.** PRE has no database: all data lives in versioned YAML/JSON files and in the output JSON (Q-6).
> Below: the file-based entities, their fields and relations, and the output contract.
> Migration plan: not applicable; data-file versions (`*_version`) replace migrations.

## Entities (ERD)
```mermaid
erDiagram
  OUTPUT ||--|| FINGERPRINT : meta
  OUTPUT ||--o{ PROVENANCE : entities
  OUTPUT ||--o{ LORA_REF : lora
  OUTPUT ||--o{ CONTROLNET_REF : controlnet
  PROVENANCE }o--|| CONCEPT : canonical_id
  KB ||--o{ CONCEPT : entries
  CATALOG ||--o{ LORA_REF : validates
  PROMPT_TEMPLATE ||--|| FINGERPRINT : prompt_version
  GOLDEN_FIXTURE ||--|| FINGERPRINT : header
```

## Entities
| Entity | Where | Key fields (type) | Story | Inferred? |
|---|---|---|---|---|
| OUTPUT | HTTP response of `POST /v1/refine` (`PreOutput` = `LlmExpansion` + `meta`; since E00-S07: meta = {fingerprint}; since E13-S01: + kb_version; since E13-S04: + model_tier; since E13-S05: + entities) | positive_prompt (str), negative_prompt (str), camera, lighting, color, composition (str), lora[] , controlnet[], style_presets[] (list[str]), meta (Fingerprint + kb_version + model_tier), entities[] (Provenance) | BASE, E00-S05, E00-S07, E13-S05 | yes, v2 contract unknown (Q-17) |
| FINGERPRINT | output.meta, log, health | model_name, model_sha256 (= Ollama model digest from `/api/tags`, lowercase, no `sha256:` prefix), quantization (`details.quantization_level` from `/api/tags`), runtime (`ollama`), runtime_version, prompt_version (from prompts/system.yaml, E00-S05), seed (from the inference lock, E00-S08) | E00-S07 | changed in R2: `llama_cpp_version` -> `runtime` + `runtime_version` (Q-23); E00-S07: quantization read from `/api/tags` instead of `show` (same field, one call fewer) |
| PROVENANCE | output.entities[] | span, start, end (int, offsets in the sanitized text), canonical_id or null, method (exact/alias/embedding/unknown), source (kb/model/user), confidence (float), kb_version, model_tier (0-2), seed | E13-S05 | no (E13-S05 adds start, end, method) |
| CONCEPT | data/kb/concepts.yaml | canonical_id (snake_case, unique), aliases[] (unique across KB, case-insensitive), category, is[], is_NOT[], confidence (0..1) | E13-S01 | yes |
| KB | data/kb/concepts.yaml | kb_version (semver), entries[] | E13-S01 | yes |
| CATALOG | data/catalog.yaml | catalog_version (non-empty string), loras[{id}], controlnet_types[], style_presets[] (non-empty strings) | E07-S03 | shape yes, ids are placeholders (Q-32) |
| PROMPT_TEMPLATE | prompts/system.yaml | prompt_version, content_sha256, text | E00-S05 | partly |
| GOLDEN_FIXTURE | tests/golden/*.json | header {fingerprint, prompt_sha256, envelope_key, approved_by, changes (E11-S02)}, input, expected | E00-S05, E11-S02 | partly; E00-S05 added prompt_sha256 (gate for edits without a bump) |
| DECISION_RECORD | decision log JSONL | ts, run_id, step, decision, data{} | BASE | yes |
| BANNED_TERMS | data/banned_terms.yaml | version, terms[] (E12-S01: enabled and policy moved to `config/pre.yaml` `guardrail`) | E12-S01 | partly |

Constraints worth noting: unique `canonical_id` and aliases in the KB (load fails otherwise); `prompt_version` must change when `content_sha256` changes.

## HTTP request/response models (R3)
| Endpoint | Request | Response | Errors |
|---|---|---|---|
| `POST /v1/refine` | `RefineRequest {text: str, ssa: dict[str,str] = {}, controls: {lora?, controlnet?, style_presets?, constraints?}}` | `PreOutput` | 400, 422, 429, 502, 503, 504, 500 |
| `GET /v1/health` | — | `{status, fingerprint, gpu_offload, envelope_key, tiers}` (E13-S06: `tiers` = {"1": {fingerprint} or {error}, "2": ...} per configured higher tier) (gpu_offload null until the model is loaded; envelope_key null without `hardware_class`, E11-S03) | 503 |
| `POST /v1/golden/regenerate` | `{fixtures?: [str]}` | `{candidates_dir, diff, changes}` (E11-S02; never overwrites) | 422, 429, 502, 503, 504 |
| `POST /v1/golden/approve` | `{candidates_dir, approver}` | `{approved: n}` (E11-S02) | 409 GOLDEN_UNRECORDED, 422 |
| `POST /v1/eval/run` | `{live: bool = true}` (E11-S01; E11-S03 picks hash or semantic per golden fixture from the envelope key, CLI `--golden`, no request field) | `Report {rubric_version, source (replay/live), per_fixture {name: {checks, score, problems}}, aggregate, baseline, passed, reason}` | 429, 502, 503, 504 (live) |
Inferred: all of it (no API in the stories except "health endpoint").

## Views / queries skeleton
| Name | Purpose | Columns | Source | Used by |
|---|---|---|---|---|
| `kb.alias_index` | alias -> canonical_id lookup (normalized: lowercase, spaces collapsed; built in E13-S01) | alias, canonical_id | KB | E13-S01, E13-S02 |
| `catalog.valid_ids` | sets of valid resources | kind, id | CATALOG | E07-S03 |

## Migration plan
Not applicable: no database (Q-6). If Q-6 is answered "use SQLite", this section gets a tool (versioned SQL files `NNNN_<desc>.up/.down.sql` + `schema_migrations`) and a plan.
