# Prompt Refinement Engine v2.1 - briefing for other teams

> **Summary.** What v2.1 adds to the prompt engine, what it needs from other teams, and the delivery order.
> Non-technical; content comes from the stories and the plan. Inferred points are marked *(inferred)*.
> Round 3: a local web service (other tools call it over HTTP); runs on one local PC with an NVIDIA RTX 5070 Ti using the free Ollama model server.

## 1. What we are building and why
- The engine turns a short English description into a detailed instruction for the image generator.
- It now uses a local AI model instead of fixed templates; that brings new risks.
- v2.1 adds the safety rails: consistent results, no invented resources, no hijacking by user text, quality checks.

## 2. Who uses it
- Authors who write scene descriptions.
- Technical directors who manage styles and add-ons (LoRA, ControlNet).
- Operations (SRE) and QA, who need repeatable, auditable results.

## 3. How it works
```mermaid
flowchart LR
  A[Description] --> B[Clean and check input] --> C[Recognise known figures] --> D[Local AI model] --> E[Check result against catalog and rules] --> F[Instruction for image generator]
```

## 4. Capabilities by epic
- Runtime (E00): same input gives the same result; model file verified; long inputs handled safely.
- Inputs (E02): user text can not take over the model.
- Add-ons (E07): only resources that really exist are used.
- Validation (E10): small formatting slips are repaired.
- Known figures (E01, E13): "Zeus" looks like Zeus; a curated knowledge base decides.
- Quality (E11): automatic quality score and approved reference outputs.
- Content (E12): optional banned-word filter.

## 5. What we need from other teams
- Product/TD: the catalog of approved styles and add-ons; first knowledge-base entries *(inferred)*.
- Operations: keep the Ollama server and graphics driver up to date on the PC; approve the model (`qwen3:14b`).
- Brand/safety: banned-term list and policy (remove or reject).
- Engineering leads: approval to set up automated checks (CI).

## 6. Risks and open points
- The earlier v2 plan and code are not available to us; we build a minimal base first.
- Exact results across different machines are not guaranteed; we define where they are.
- One 16 GB graphics card runs one model at a time; bigger models for rare figures would need more hardware.
- 3 open questions and 1 approval (web framework) for the project owner (round 3).

## 7. Delivery order and milestones
- M1 Base and runtime safety (base, E00, E10, E02, E07).
- M2 Known figures (E01, E13).
- M3 Quality gates (E11).
- M4 Content filter (E12).
