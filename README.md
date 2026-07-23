# Job Search Automation — Governed Intercept Pipeline

An intercept-only job-search system with a governance layer: it researches a target
from permitted public sources (no LinkedIn scraping), classifies it against hard
filters, drafts outreach in a fixed voice, refuses to ship a fabricated metric, and
puts every decision in front of a human before anything leaves.

## Pipeline
```
Job Scout  ->  Skip-Rule Classifier  ->  Orchestrator  ->  Outreach Architect
   ->  QA Linter (11 passes)  ->  Human Gate  ->  /outputs/ + READY
```

Run the live demo:
```
python3 demo_pipeline.py "Northwind AI" # APPLY path -> draft -> lint -> gate -> /outputs/
python3 demo_pipeline.py Slate          # SKIP path -> stops after classify, reason logged
python3 tests/validate.py              # classifier vs the demo corpus (15 anonymized rows)
python3 tests/e2e.py                   # Scout extraction fixtures (Cedar AI/NorthStar AI)
python3 tests/architect_eval.py        # connection-request QA + voice diff
python3 architect/cv_architect.py "Northwind AI" # CV: assemble -> lint -> AI-detect -> .docx
```

## Components & validation
| Component | Validation |
|---|---|
| Skip-Rule Classifier (`src/`) | 95% vs 73 human-labeled tracker rows; APPLY recall 36/36 |
| Job Scout (`scout/`) | 5/5 acceptance criteria; LinkedIn-profile guard enforced in code |
| Orchestrator (`orchestrator/`) | 73 targets route end-to-end; audit log + READY-iff-/outputs/ invariant |
| Outreach Architect (`architect/`) | type A 22/22 QA + blind test; type B nudge 0.86 vs real; type C docx pipeline |
| QA Linter (`qa/`) | 11 passes: mechanical + accuracy (blocks fabricated metrics) + AI-detection bounded retry + LLM passes wired |
| Human Gate (`gate/`) | approve/edit/reject/override; blocks any QA-failing draft; sole path to /outputs/ |

Validation numbers above (95% / 73 rows / 22 sends) are from the production run against
the private tracker and outreach history. This public branch ships anonymized demo data:
a 15-row classifier corpus and a small set of synthetic outreach examples.

## Governance invariants
- No LinkedIn profile scraping (enforced: `scout/adapter.py` rejects `linkedin.com/in/` sources).
- No fabricated/inflated metrics (Linter pass 5 vs `qa/master_metrics.json`).
- Two-claims rule: generative-AI and agentic claims never fused.
- Employer named only as "consumer AI company" / "consumer edtech company".
- Nothing reaches `/outputs/` without passing the Human Gate.

## Specs
`SPEC_v2.1 -> v2.2 -> v2.3` redlines capture every rule change, each forced by a
validation run. See `DEMO.md` for the full map and open items.

## Status / open items
- This is the **public portfolio branch**: all personal data, real company/contact names,
  and financial figures are removed or anonymized. The private branch carries the real data.
- Output type C (CV) is built and voice-validated (see `architect/VALIDATION_typeC.md`).
- Live Notion writes are staged (dry-run); promotion is an explicit MCP step.

Requires Python 3.9+ and `python-docx` (`python3 -m pip install python-docx`).
