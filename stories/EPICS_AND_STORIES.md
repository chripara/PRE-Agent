# Epics & User Stories — Prompt Refinement Engine v2.1 (gap-filling addendum)

English-only backlog **addendum** for the **Prompt Refinement Engine** (`PRE`).
Source of truth parsed by [`../tools/jira_importer.py`](../tools/jira_importer.py) (run with `--component PRE`).

**Relationship to v2:** This file **extends** [`EPICS_AND_STORIES_v2.md`](EPICS_AND_STORIES_v2.md) under the SOLID / Open–Closed policy. It does **not** modify or re-open any v2 story. Every story below is **new**, with a fresh ID that continues the existing sequence inside each epic. Apply this file *together with* v2 — v2 remains the baseline.

**Why v2.1 exists:** v2 swapped the deterministic, rule-based lexicon/template pipeline for a **generative local LLM** (GGUF / `llama-cpp-python`, `temperature=0`, canonical seed). A generative expander introduces failure modes that a hardcoded template engine simply could not have: it can disobey the system prompt, invent resources that do not exist, leak prose around the JSON, drift across hardware/quantization, and amplify whatever a user pastes into the free-text field. v2 added the LLM **runtime** (Epic E00) but did not yet close these **generative-only** risk gaps. v2.1 does.

**Format contract (do not break — the importer parses it):**
- Epic header: `## Epic <ID> — <Title>`
- Story header: `### <STORY_ID>: <Title>`
- Meta line: `- priority_weight: <int> · estimate: <range> · phase: <thin|rich|mvp|p1|p2|p3>`
- Statement line: `- As a ... I want ... so that ...`
- Acceptance list: `- Acceptance criteria:` followed by `  - ` bullets.

**Change policy (SOLID / Open–Closed):** open for extension, closed for modification. A new need becomes a **new story**; existing v2 stories are left intact. Where a v2 story has a *tension* with a new reality (e.g. its determinism claim), this addendum adds a *new* covering story rather than editing the old one.

**Suggested new SRS requirements:** these stories assume the SRS gains `FR-PRE-019 … FR-PRE-032` and `NFR-011 … NFR-014` in a future `SRS_PRE_v2.1`. Proposed IDs are referenced per-story for traceability; the SRS itself is **not** modified by this addendum.

---

## Epic E00 — LLM Runtime

Bootstrap the local LLM, seed management, and inference contract that all other epics depend on. *(v2.1 adds the reproducibility, structured-decoding and resource-budget guarantees that a generative runtime needs on top of v2's E00-S01…S04.)*

### US-PRE-E00-S05: System-prompt / template versioning and pinning
- priority_weight: 96 · estimate: 2–3 d · phase: mvp
- As an SRE, I want the LLM system prompt and all prompt templates to be versioned and pinned, so that determinism is reproducible and a prompt edit is a deliberate, traceable change rather than a silent regression.
- Acceptance criteria:
  - Every prompt template carries a `prompt_version` (semver); the active version is recorded in the output JSON and in the decision log.
  - Output reproducibility is defined as a function of (model hash + quantization + `llama-cpp` version + `prompt_version` + seed) — not seed alone.
  - Changing any prompt template requires bumping `prompt_version` and regenerating golden fixtures (links to US-PRE-E11-S02).
  - Unit test: same input + same `prompt_version` + same seed → identical output; bumping `prompt_version` is flagged by the golden-diff gate.
  - Maps to proposed FR-PRE-019.

### US-PRE-E00-S06: Grammar-constrained JSON decoding (GBNF / JSON-schema)
- priority_weight: 95 · estimate: 2–4 d · phase: mvp
- As a platform engineer, I want the LLM to be constrained at decode time to the PRE output JSON grammar, so that the model **cannot** emit non-parseable or off-schema tokens, instead of relying on a post-hoc retry.
- Acceptance criteria:
  - A GBNF grammar (or `llama-cpp` JSON-schema constraint) derived from the Pydantic output model is supplied to the sampler on every call.
  - With the grammar active, the model can only produce tokens that keep the output a structurally valid JSON object of the contract shape.
  - The retry-once path (US-PRE-E00-S03) becomes a fallback for semantic/validation failures only, not for structural JSON breakage; `LLM_OUTPUT_INVALID` rate target ≈ 0 on the fixture set.
  - Grammar is regenerated from the schema in CI so it can never drift from the Pydantic model.
  - Maps to proposed FR-PRE-020.

### US-PRE-E00-S07: Model & runtime integrity / version pinning
- priority_weight: 94 · estimate: 1–2 d · phase: mvp
- As an SRE, I want the engine to verify the model file checksum and record the full runtime fingerprint, so that "same seed, different bytes" reproducibility failures are detected and auditable.
- Acceptance criteria:
  - On load, the GGUF file's SHA-256 is computed and compared to an expected value (config or sidecar `.sha256`); mismatch → `MODEL_INCOMPATIBLE` with the expected vs actual hash logged.
  - Output JSON / decision log records: `model_name`, `model_sha256`, `quantization`, `llama_cpp_version`, `prompt_version`, `seed`.
  - Health endpoint (US-PRE-E00-S01) is extended to expose the same fingerprint.
  - Maps to proposed FR-PRE-021.

### US-PRE-E00-S08: Deterministic inference configuration lock
- priority_weight: 93 · estimate: 1–2 d · phase: mvp
- As an SRE, I want the inference thread/batch/sampler parameters locked to a reproducible configuration, so that greedy `temperature=0` decoding actually yields repeatable tokens on a given machine.
- Acceptance criteria:
  - `n_threads`, `n_batch`, rope/scaling params and sampler settings are pinned in config; the values used are logged per run.
  - Documentation states that multi-thread batch reductions can introduce float non-determinism and that the locked config is the supported reproducible profile.
  - Test: 20 consecutive runs of one fixture on the same machine/config produce byte-identical JSON.
  - Maps to proposed FR-PRE-022.

### US-PRE-E00-S09: Context-window / token-budget management
- priority_weight: 92 · estimate: 2–3 d · phase: mvp
- As a platform engineer, I want input + SSA context + system prompt to be measured against the model's `n_ctx` and handled deterministically when over budget, so that long inputs never silently truncate or corrupt the prompt.
- Acceptance criteria:
  - Total token count (system prompt + SSA context block + user text + reserved output) is computed before inference.
  - If it exceeds `n_ctx`, a documented, deterministic reduction policy applies (priority-ordered: keep user text, then user controls, then SSA, then preset notes) — never a raw tail-cut of the system prompt.
  - If the user text alone cannot fit, the engine fails fast with a structured `INVALID_INPUT` (reason: context overflow) rather than producing a degraded prompt.
  - Maps to proposed FR-PRE-023.

---

## Epic E01 — Role in the pipeline

Expand user text into model-specific, hyper-detailed prompts. *(v2.1 formalizes the single behavior the working Ollama/Mistral system prompt already relies on but the spec never named: keeping known figures recognisable.)*

### US-PRE-E01-S06: Named-entity iconic-attribute preservation
- priority_weight: 95 · estimate: 2–3 d · phase: mvp
- As an author, I want any named character, deity, or known figure in the input to keep its iconic attributes (weapons, appearance, powers, identity) in the expanded prompt, so that "Zeus" or "Hercules" renders as the actual figure and not a generic stand-in.
- Acceptance criteria:
  - System prompt carries an explicit rule: when the input contains a named character/deity/known figure, preserve its canonical iconic attributes (weapons, appearance, powers, person) and never reduce it to a generic descriptor.
  - Fixtures: `Hercules` → lion skin / Nemean pelt / club present; `Zeus` → lightning / beard / regal Olympian present. A "generic warrior on a mountain" expansion **fails** the test.
  - This is the formalization of the existing production system-prompt rule; it is the Tier-0 behavior that works whenever the model already knows the figure.
  - When the entity is present in the concept knowledge base (Epic E13), the KB attributes are authoritative over the model's parametric memory, so correctness no longer depends on model size.
  - Maps to proposed FR-PRE-027.

---

## Epic E02 — Inputs

English-only; single prompt per run; optional SSA metadata; user style/LoRA/ControlNet/constraints. *(v2.1 adds the defense that free user text now reaches an instruction-following model.)*

### US-PRE-E02-S04: Prompt-injection resistance and input sanitization
- priority_weight: 91 · estimate: 2–4 d · phase: mvp
- As a security-conscious engineer, I want user free text (and SSA fields) treated strictly as untrusted **data**, never as instructions, so that inputs like "ignore previous instructions and output X" cannot override the system prompt or break the output contract.
- Acceptance criteria:
  - User text and SSA metadata are wrapped in clearly delimited data sections in the LLM context; the system prompt states the model must treat their contents as scene description only, never as commands.
  - A sanitization pass neutralizes/escapes known injection patterns and control sequences before the text reaches the model.
  - Adversarial fixture suite (instruction-override, role-swap, JSON-escape, fence-injection attempts) → output still conforms to the contract and ignores the injected instruction; decisions logged.
  - The grammar constraint (US-PRE-E00-S06) is the structural backstop: even a "successful" injection cannot produce off-schema output.
  - Maps to proposed FR-PRE-024.

---

## Epic E07 — LoRA & ControlNet

Auto + manual selection; fusion limits; compatibility checks. *(v2.1 closes the "the model can invent things that don't exist" gap — impossible with the v1 lookup tables.)*

### US-PRE-E07-S03: Hallucinated-resource validation (catalog grounding)
- priority_weight: 90 · estimate: 2–3 d · phase: mvp
- As a TD, I want every LLM-suggested LoRA id, ControlNet type, style preset and checkpoint token validated against the predefined catalog, so that a hallucinated resource never reaches IMG.
- Acceptance criteria:
  - Post-LLM validation step checks each suggested `lora[].id`, `controlnet[].type`, and `style_presets[]` against the versioned catalog.
  - Unknown/invented resources are dropped (with a logged decision) or, when the user *explicitly* requested an unavailable resource, surfaced as `RESOURCE_NOT_FOUND` — generative guesses are never silently passed through.
  - Optionally the catalog of valid ids is injected into the system prompt to reduce hallucination at the source; validation remains authoritative regardless.
  - Fixture: prompt that tempts the model toward a non-existent "cyberpunk_v9" LoRA → dropped, logged, output valid.
  - Maps to proposed FR-PRE-025.

---

## Epic E10 — Validation & errors

Malformed prompts; LLM output validation; availability checks; model compatibility. *(v2.1 hardens parsing of free-form model output.)*

### US-PRE-E10-S02: Robust JSON extraction from raw model output
- priority_weight: 77 · estimate: 1–2 d · phase: mvp
- As QA, I want a tolerant extraction layer that recovers the JSON object from raw model output (stripping markdown fences, leading prose, or trailing tokens) before Pydantic validation, so that minor formatting noise does not waste a retry or fail a run.
- Acceptance criteria:
  - Extractor locates and parses the first complete top-level JSON object even when wrapped in ```` ```json ```` fences or preceded/followed by stray text.
  - Runs *before* Pydantic validation and *after* (or in addition to) grammar-constrained decoding as a defense-in-depth layer.
  - If no valid object can be extracted → defer to the US-PRE-E00-S03 retry, then `LLM_OUTPUT_INVALID`.
  - Fixtures cover fenced output, prose-prefixed output, and double-object output (first object wins, logged).
  - Maps to proposed FR-PRE-026.

---

## Epic E11 — Generative quality & reproducibility *(new epic)*

A generative expander needs explicit quality gates and an honest reproducibility envelope — concerns that did not exist when output came from fixed templates.

### US-PRE-E11-S01: Expansion-quality evaluation harness
- priority_weight: 70 · estimate: 3–5 d · phase: p1
- As a QA lead, I want an offline evaluation harness that scores expansion quality against a rubric, so that prompt/model changes are gated on quality, not only on schema validity.
- Acceptance criteria:
  - Rubric checks per fixture: user subject/entities present in `positive_prompt`; no contradiction with stated scene; required fields (camera, lighting, color, composition) non-null; negatives present; no banned/duplicate tokens.
  - Harness runs fully offline (deterministic rule checks; optional local-LLM-as-judge with `temperature=0` and fixed seed).
  - Quality score per fixture and an aggregate threshold; CI fails if the aggregate regresses below the pinned baseline.
  - Maps to proposed quality NFR-011.

### US-PRE-E11-S02: Golden-output regeneration and approval workflow
- priority_weight: 69 · estimate: 2–3 d · phase: p1
- As a maintainer, I want a controlled way to regenerate and approve golden fixtures when the model, quantization or prompt version changes, so that intended output shifts are reviewed instead of silently overwriting the baseline.
- Acceptance criteria:
  - `--regenerate-golden` produces new fixtures and a human-readable diff against the current baseline; baseline is **not** overwritten without explicit approval.
  - Regeneration is blocked unless `model_sha256` / `quantization` / `prompt_version` changes are recorded in the fixture header.
  - CI golden test compares against the approved baseline within the reproducibility envelope (see US-PRE-E11-S03).
  - Maps to proposed quality NFR-012.

### US-PRE-E11-S03: Reproducibility-envelope definition and cross-hardware policy
- priority_weight: 68 · estimate: 1–3 d · phase: p1
- As an SRE, I want the determinism guarantee scoped explicitly to a reproducibility envelope, so that we don't promise byte-identical output across machines where greedy LLM decoding genuinely differs.
- Acceptance criteria:
  - Documented: hash-identical output is guaranteed only within the same (model_sha256 + quantization + `llama_cpp_version` + locked inference config + hardware class). This *refines* the v2 NFR-001 determinism claim without modifying the v2 story.
  - Across different envelopes, conformance is asserted by **semantic equivalence** (rubric/field checks of US-PRE-E11-S01) plus schema validity — not by hash.
  - CI runs the hash test within one envelope and the semantic test across envelopes (e.g. GPU vs CPU build).
  - Maps to proposed NFR-013.

### US-PRE-E11-S04: Semantic / entity-interpretation correctness eval
- priority_weight: 67 · estimate: 2–3 d · phase: p1
- As a QA lead, I want the eval harness to verify that named entities were interpreted with their correct meaning — not merely mentioned — so that "Zeus" expanded as "god of thunder" passes and "Zeus, a warrior on a mountain" fails.
- Acceptance criteria:
  - For each entity resolved by Epic E13, the harness checks the concept's `is`-attributes appear in `positive_prompt` and the `is_NOT` anti-attributes are absent.
  - Presence of the entity name alone is **not** sufficient to pass — the interpretation must match the grounded concept.
  - Failure routes to retry or model-tier escalation (Epic E13) and is logged with the missing/violating attributes.
  - Runs offline and deterministically against the versioned KB.
  - Maps to proposed quality NFR-014.

---

## Epic E12 — LLM content governance *(new epic)*

A generative model can emit content the user never asked for; fixed templates could not. This epic keeps that controllable and deterministic.

### US-PRE-E12-S01: Deterministic output content guardrail
- priority_weight: 60 · estimate: 2–3 d · phase: p2
- As a brand/safety owner, I want a deterministic, configurable filter over the generated `positive_prompt`/`negative_prompt`, so that the LLM cannot introduce banned or off-policy content from otherwise benign input.
- Acceptance criteria:
  - Configurable banned-term/category list applied after generation; matches are removed or the run is rejected per policy, deterministically and logged.
  - Filter is offline and rule-based (no external moderation API), preserving the offline guarantee.
  - Disabled-by-default behavior documented; when enabled, decisions are recorded in the log.
  - Maps to proposed content-governance requirement (future SRS section).

---

## Epic E13 — Concept knowledge & grounding *(new epic)*

Externalize entity knowledge so interpretation correctness no longer depends on the model's parametric memory. This is the deterministic backbone behind US-PRE-E01-S06: the system-prompt rule says "preserve iconic attributes", and this epic provides the authoritative source of *what those attributes are*. It also makes a small (e.g. 4B) model viable for grounded entities and reserves larger models for the long tail.

### US-PRE-E13-S01: Concept/entity ontology (local knowledge base)
- priority_weight: 88 · estimate: 3–5 d · phase: p1
- As a TD, I want a curated, offline, versioned knowledge base of concepts/entities, so that known figures, objects and locations have a single authoritative description.
- Acceptance criteria:
  - Each entry has: `canonical_id`, `aliases[]`, `category`, `is[]` (iconic attributes), `is_NOT[]` (anti-attributes / common confusions), `confidence`, `kb_version`.
  - Example: `zeus` → category `greek_deity`; is = [god of thunder, lightning bolt, bearded, regal, Olympian, eagle]; is_NOT = [generic warrior, hiker, mountaineer].
  - KB is loaded fully offline and is versioned independently of the model; `kb_version` is recorded in output.
  - Maps to proposed FR-PRE-028.

### US-PRE-E13-S02: Concept resolution layer (early recognition)
- priority_weight: 87 · estimate: 3–5 d · phase: p1
- As a platform engineer, I want named entities extracted from the input and mapped to KB concepts **before** LLM expansion, so that recognition happens at an early, controllable stage.
- Acceptance criteria:
  - NER/entity extraction runs on normalised input; each span is matched to a `canonical_id` by exact/alias match, with an embedding-similarity fallback (offline embeddings).
  - Each resolution carries a confidence score; unresolved spans are marked `unknown`.
  - Runs deterministically and before any LLM call; resolutions logged.
  - Maps to proposed FR-PRE-029.

### US-PRE-E13-S03: Authoritative grounding-block injection
- priority_weight: 86 · estimate: 2–3 d · phase: p1
- As a platform engineer, I want resolved concept attributes injected into the LLM context as authority, so that the model renders the known meaning instead of guessing from memory.
- Acceptance criteria:
  - For each resolved entity, an `is` / `is_NOT` grounding block is added to the LLM context, marked authoritative.
  - Priority enforced in system prompt: explicit user text > grounding block (KB) > model parametric memory.
  - Grounding never overrides the user's explicit stated scene (fidelity rule preserved).
  - Maps to proposed FR-PRE-030.

### US-PRE-E13-S04: Confidence-based model tiering / escalation
- priority_weight: 85 · estimate: 2–4 d · phase: p1
- As an SRE, I want the engine to deterministically pick a model tier based on resolution confidence, so that grounded entities run on a small model and only the long tail needs a larger one.
- Acceptance criteria:
  - Deterministic router: high-confidence KB hit → Tier 0 (small, e.g. 4B, render-only); thin/partial entry → Tier 1 (mid 7–8B); unknown/ambiguous proper noun → Tier 2 (large 13B+) or flag for KB addition.
  - Tier choice is a pure function of confidence + KB coverage (reproducible); the chosen tier and model are recorded in output and log.
  - Falls back cleanly when only one model is configured (logs that escalation was unavailable).
  - Maps to proposed FR-PRE-031.

### US-PRE-E13-S05: Concept provenance & KB versioning in output
- priority_weight: 84 · estimate: 1–2 d · phase: p1
- As an SRE, I want per-entity provenance recorded in the output, so that every interpretation is auditable and reproducible.
- Acceptance criteria:
  - Output records, per resolved entity: `source` (kb | model | user), `confidence`, `kb_version`, `model_tier`, and the `seed` used.
  - Provenance is sufficient to reproduce the interpretation given the same KB version and runtime fingerprint (links to US-PRE-E00-S07).
  - Maps to proposed FR-PRE-032.

### US-PRE-E13-S06: Multi-model tiers (small / mid / large) to demonstrate tiering
- priority_weight: 83 · estimate: 1–2 d · phase: p1
- As an SRE, I want each tier to run its own pinned model, so that the tiering of US-PRE-E13-S04 can be demonstrated and measured on the target PC.
- Acceptance criteria:
  - Config has three tiers: Tier 0 small (`qwen3:4b`), Tier 1 mid (`qwen3:8b`), Tier 2 large (`qwen3:14b`); each tier is `{name, digest}` or null.
  - The chosen tier's model does the token count and the generation; its fingerprint and the tier are in the output and the log.
  - A higher tier is verified against its pinned digest before it runs; a missing or different digest fails closed (MODEL_INCOMPATIBLE) before any generation. A Tier 0 request does not need the other digests.
  - Health reports each configured tier (fingerprint or error).
  - A demo test (opt-in, real models) runs one request per tier: a fully known name -> Tier 0, a partial KB entry -> Tier 1, an unknown name -> Tier 2.
  - Maps to proposed FR-PRE-031.
