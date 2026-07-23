# Live Demo — the governed pipeline

All six stages exist and run. One target through the whole chain:

```
python3 demo_pipeline.py "Northwind AI"  # APPLY path: draft -> lint -> gate -> /outputs/ + READY
python3 demo_pipeline.py Slate           # SKIP path: stops after classify, reason logged
```

## The chain
1. **Job Scout** — extraction to structured JSON, permitted sources only, LinkedIn
   guard enforced. Live-proven on Cedar AI/NorthStar AI (`python3 tests/e2e.py`).
2. **Skip-Rule Classifier** — tiered model. Production run scored 95% vs 73 private
   human-labeled rows; the public branch runs a 15-row anonymized demo corpus
   (`python3 tests/validate.py`).
3. **Orchestrator** — routing + retry budget + audit log + dry-run Notion sync with
   the READY-iff-/outputs/ invariant (`python3 orchestrator/run_pipeline.py`).
4. **Outreach Architect** — type A (connection request <300) and type B (follow-up
   DM: B1 intercept + B2 nudge). QA-passing, voice-calibrated
   (`python3 tests/architect_eval.py`).
5. **QA Linter** — 11-pass report. Mechanical passes (1,2,9,10) + accuracy-vs-source
   (5) run deterministically; pass 5 blocks fabricated/inflated metrics. LLM passes
   (6,7,8) are an explicit agent-fulfilled interface; CV passes (3,11) deferred to
   output type C.
6. **Human Gate** — APPROVE / EDIT / REJECT / OVERRIDE. Only path to /outputs/.
   Blocks any QA-failing draft. `python3 gate/human_gate.py "Northwind AI" approve`.

## Validation status
| Component | Status |
|---|---|
| Skip-Rule Classifier | 95% vs 73 rows; APPLY recall 36/36 |
| Job Scout | 5/5 acceptance criteria; LinkedIn guard tested; closed 2 data-gaps |
| Orchestrator | 73 targets route end-to-end (96%); invariant + audit verified |
| Architect type A | 22/22 QA pass; blind test passed (Pike Labs/Orchard) |
| Architect type B | B2 nudge 0.86 vs real send; B1 to-spec, unproven (no live accept) |
| QA Linter | mechanical + accuracy passes proven; LLM passes interfaced |
| Human Gate | approve/reject/override/block-on-QA all verified |

## Known open items (not blocking the demo)
- Output type C (CV) is built and voice-validated (`architect/VALIDATION_typeC.md`).
- Linter LLM passes (6,7,8): interface defined, agent-fulfilled at runtime.
- B1 follow-up intercept: validated against spec, not against real voice (need a
  real connection-accept to compare).
- Live Notion writes are staged (dry-run); promotion is an explicit agent MCP step.
