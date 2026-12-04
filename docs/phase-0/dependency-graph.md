# Dependency graph and build order

> **Summary.** Story edges are mostly discovered (the backlog has no dependency field); declared ones come from "links to" text.
> One cycle (E11-S02 <-> E11-S03) and two cross-phase edges were resolved by ordering and by splitting criteria (Q-9, Q-10, Q-11).
> Build order: walking skeleton, runtime foundations (E00), safety (E02, E07, E10), entity rule, KB epic (E13), quality (E11), governance (E12).

## Story graph
Solid = declared in the text, dashed = discovered.
```mermaid
graph TD
  BASE[BASE-S00 walking skeleton]
  S07[E00-S07 integrity] ; S08[E00-S08 config lock] ; S05[E00-S05 prompt versioning]
  S06[E00-S06 grammar] ; S09[E00-S09 token budget] ; X02[E10-S02 extraction]
  I04[E02-S04 injection] ; C03[E07-S03 catalog] ; N06[E01-S06 entity rule]
  K1[E13-S01 KB] ; K2[E13-S02 resolver] ; K3[E13-S03 grounding] ; K4[E13-S04 tiering] ; K5[E13-S05 provenance] ; K6[E13-S06 multi-model tiers]
  Q1[E11-S01 harness] ; Q3[E11-S03 envelope] ; Q2[E11-S02 golden] ; Q4[E11-S04 entity eval] ; G1[E12-S01 guardrail]
  BASE -.-> S07 & S08 & S05 & S06 & S09 & C03 & G1 & I04
  S07 -.-> S05
  S06 --> X02
  S06 --> I04
  K4 --> K6
  S07 -.-> K6
  S05 -.-> N06
  K1 --> K2 --> K3
  K2 --> K4
  K3 -->|"C4 of E01-S06"| N06
  K2 -.-> K5 ; K4 -.-> K5 ; S07 --> K5
  S05 --> Q2
  Q1 --> Q3 --> Q2
  S07 -.-> Q3 ; S08 -.-> Q3
  Q1 --> Q4 ; K2 --> Q4 ; K4 -.-> Q4
  S09 -.-> K3
```

## Component graph
```mermaid
graph LR
  api --> pipeline
  api --> health
  health --> integrity
  pipeline --> sanitize & resolver & tiering & prompts & budget & backend & extract & schema & catalog & guardrail & decision_log
  prompts --> grounding
  resolver --> kb
  grounding --> kb
  backend --> grammar & integrity & config
  eval_harness --> rubric & entity_check & golden & envelope
  entity_check --> kb
  golden --> envelope
```

## Cycles and missing prerequisites
| Item | Resolution | Question |
|---|---|---|
| E11-S02 C3 needs envelope from E11-S03; E11-S03 C3 runs the golden hash test | Build E11-S03 first (defines `envelope_key`), E11-S02 uses it | Q-11 |
| E01-S06 (mvp) C4 needs E13 (p1) | E01-S06 delivers C1-C3; C4 is delivered by E13-S03 | Q-9 |
| E00-S05 (mvp) C3/C4 need golden gate from E11-S02 (p1) | E00-S05 adds fixture-header check; E11-S02 adds regeneration | Q-10 |
| v2 stories E00-S01 (health), E00-S03 (retry), base pipeline missing | Walking skeleton `BASE-S00` | Q-1, Q-2 |

## Build order
| # | Story | Title | Depends on | Reason | Parallel-safe | Status |
|---|---|---|---|---|---|---|
| 1 | BASE-S00 | Walking skeleton | - | skeleton | no | in-review |
| 2 | E00-S07 | Model integrity / fingerprint | BASE | foundation (fingerprint used by S05, E13-S05) | no | in-review |
| 3 | E00-S08 | Inference config lock | BASE | foundation | yes | in-review |
| 4 | E00-S05 | Prompt versioning | BASE, E00-S07 | foundation (prompts used by 4 stories) | no | in-review |
| 5 | E00-S06 | Grammar-constrained decoding | BASE | foundation, risk | yes | in-review |
| 6 | E10-S02 | JSON extraction | E00-S06 | dependency | yes | in-review |
| 7 | E00-S09 | Token budget | BASE | foundation | yes | in-review |
| 8 | E02-S04 | Injection resistance | E00-S06, E00-S05 | risk | no | in-review |
| 9 | E07-S03 | Catalog grounding | BASE | value | yes | in-review |
| 10 | E01-S06 | Entity attribute rule (C1-C3) | E00-S05 | value | no | in-review |
| 11 | E13-S01 | Concept KB | BASE | foundation of E13 | yes | in-review |
| 12 | E13-S02 | Concept resolution | E13-S01 | dependency | no | in-review |
| 13 | E13-S03 | Grounding block | E13-S02, E00-S09, E00-S05 | dependency | no | in-review |
| 14 | E13-S04 | Model tiering | E13-S02 | dependency | yes | in-review |
| 15 | E13-S05 | Provenance | E13-S02, E13-S04, E00-S07 | dependency | no | in-review |
| 16 | E11-S01 | Quality harness | BASE | quality gate | yes | in-review |
| 17 | E11-S03 | Reproducibility envelope | E11-S01, E00-S07, E00-S08 | cycle resolution | no | in-review |
| 18 | E11-S02 | Golden regeneration | E11-S03, E00-S05 | dependency | no | in-review |
| 19 | E11-S04 | Entity eval | E11-S01, E13-S02 | dependency | yes | in-review |
| 20 | E12-S01 | Content guardrail | BASE | value (p2) | yes | in-review |
| 21 | E13-S06 | Multi-model tiers (demo) | E13-S04, E00-S07 | value (user request) | no | in-review |

Sequential by default; "parallel-safe" is information only.
