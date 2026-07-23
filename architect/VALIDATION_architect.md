# Outreach Architect (output type A) — Validation

Built: ARCHITECT_AGENT.md (formula, locked rules, voice + clause-ordering patterns),
proof_library.json (verified proofs tagged by two-claims bucket), inputs.json seam,
drafts.json (22 generated). QA core: qa/linter.py. Eval: tests/architect_eval.py.

## QA gate, run against the 22 REAL sends first
21/22 clean; 1 informational. All under 300 (range 200-253, median 227). Findings:
- Calmwell uses "consumer company" not "consumer AI company" (WARN; health/DTC
  softening, allowed).
- Tesser references no employer descriptor at all (leads with the prospect's thesis).
  Legitimate, so the linter treats a missing descriptor as WARN, not FAIL.
The locked rules are well-calibrated to the real voice.

## Generated drafts
22/22 pass QA. Lengths 197-254 (the real band). Mean difflib similarity to the real
sends 0.82, 0 identical. The lowest-similarity rows are clause REORDERING, not
substance (difflib over-penalizes order), which surfaced the tuning signal below.

## Tuning signal (folded into the spec)
The real voice is action-first, framing-trailing:
- Lead with "I built .../I was the first ops hire ..."; do not front-load
  "As the first ops hire at a consumer AI company ...".
- "at a consumer AI company" and "as the first ops hire" trail the proof.
- "from zero" goes at the END of the proof clause.
- Trim a modifier rather than run long.

## Honesty caveat (matters)
These 22 drafts were generated with the 22 real sends already in context. This run
measures voice-replication-with-the-answer-visible, not blind generation, so 0.82
similarity / 22-pass overstates capability. The genuine test is drafting COLD for
net-new targets (a future wave not in the example set) and judging those. The QA
gate, proof library, and clause-ordering rule are the durable assets; the blind
draft quality is still unproven.
