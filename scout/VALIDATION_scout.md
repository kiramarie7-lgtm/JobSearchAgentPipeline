# Job Scout — Validation (e2e, live extraction)

Scout built as an extraction agent: `SCOUT_AGENT.md` (operating spec, permitted-source
allowlist, LinkedIn guard, no-fabrication rule), `scout_output.schema.json` (the
output contract), `adapter.py` (guard + map to classifier inputs). Runner: `tests/e2e.py`.

## Acceptance criteria — status

| Criterion | Status |
|---|---|
| Fetch headcount for NorthStar AI & Cedar AI | **Met.** Live: Cedar AI ~13,000; NorthStar AI ~60. |
| Structured JSON the classifier consumes directly | **Met.** Schema + adapter; classifier ran on both. |
| Founder background from permitted sources only | **Met.** Both `[]` (checked, no adverse signal), provenance to Crunchbase/news. |
| Mark Unknown, never fabricate | **Met.** Every unconfirmed field is literal `"Unknown"`; non-Unknown fields carry a provenance URL. |
| No LinkedIn scraping | **Met + enforced.** `adapter.guard` rejects any `linkedin.com/in/` provenance; company page allowed. Both tested. |

## e2e results (2 live rows)

- **Cedar AI** — Scout fetched headcount 13,000 + $100B valuation. Classifier
  SKIP (Over headcount cap, > 1000 hard ceiling). **Matches human SKIP.** The
  data-gap miss is closed: the row that was APPLY-by-default (no recorded headcount)
  is now correctly SKIP once real headcount is present.
- **NorthStar AI** — Scout fetched Series B, ~60 staff, domain = AI customer
  research (strong cluster B/C match), Sequoia/Ribbit backing. Classifier APPLY.
  **Differs from human SKIP — bucketed CORRECTION.** A ~60-person Series B is
  intercept-sized and on-domain; the human's "too big" SKIP contradicts their own
  Series-B APPLYs (Tesser 144, Strato 45, Sable 55). Scout did not degrade; it
  surfaced a likely-wrong label, exactly the measurement caveat defined up front.

## Bug found by e2e (not visible to classifier-only validation)

Real funding data tripped a latent over-broad rule: v2.1/v2.2 Tier-1 **numeric
fallback** exempted any company with valuation >= $1B or last round >= $100M from
the headcount ceiling. Cedar AI ($100B, 13k staff) would have been wrongly
exempted -> FLAG instead of SKIP. **Fix:** Tier-1 auto-detect is now frontier-AI-lab
only; valuation/round-size removed as Tier-1 signals (curate aspirational names like
Lawly onto the allowlist by hand). The hand-extracted corpus never populated
funding, so only e2e with real data could catch this. Classifier regression after
the fix: still 69/73 = 95%, no change (no corpus row used the numeric path).

## Coverage note (no silent caps)

Two rows were run live. The other 71 are not yet Scout-extracted. Many tracker rows
are stealth / pseudonymous (e.g. "Anonymous (6 Ladders/LinkedIn entries)", "Stealth
AI therapy") and will return mostly Unknown from public sources by design. A full
73-row live run is a deliberate, costed step (each row = several web lookups, heavy
Unknown for stealth targets), not assumed here. The harness runs any fixture
dropped into scout/fixtures/.
