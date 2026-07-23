# AGENT SYSTEM SPEC — REDLINE v2.3
## Supersedes v2.2. Scope: one fix to the Tier-1 definition, found by end-to-end testing.

Legend: `[FIX]` closes a proven gap.

---

## 1. `[FIX]` Tier-1 auto-detect is frontier-AI-lab only (was: any unicorn)

v2.1 section 1.5 defined a Tier-1 **numeric fallback**: a company not on the
allowlist auto-qualified as Tier-1 if it was a frontier AI lab **OR** had a last
round >= $100M **OR** a post-money valuation >= $1B. Tier-1 status exempts a target
from the headcount ceiling and the junior-scope rule.

End-to-end testing (Job Scout feeding real funding data into the classifier)
proved the valuation/round-size clauses are wrong: **Cedar AI** ($100B valuation,
~13,000 staff) tripped the `valuation >= $1B` clause and was exempted from the
headcount ceiling, flipping a correct SKIP to FLAG. Every late-stage unicorn would
be wrongly exempted. The classifier-only validation never caught this because the
hand-extracted corpus did not populate funding fields; only real extraction did.

**Change.** Tier-1 auto-detect is now **frontier-AI-lab only**. Valuation and
round-size are removed as Tier-1 signals. Aspirational non-lab targets (the
"Lawly-equivalent" case) are added to `config/tier1_allowlist.json` **by hand** —
that allowlist is the human-curated control the spec already intended. A unicorn is
not Tier-1 merely for being large or well-funded; Tier-1 means "worth a junior or
any-size role for the brand," which is a curated judgment, not a valuation threshold.

Net: Tier-1 = `allowlist` (hand-curated) OR `frontier_ai_lab == true` (auto), AND
the role is non-junior. Implemented in `src/classifier.py:tier1_status` and
`config/tier1_allowlist.json`. Classifier regression after the fix: 69/73 = 95%,
unchanged (no corpus row used the numeric path).

---

## 2. Carried forward unchanged

All of v2.2 (the five validated rule changes, tiered evaluation, scale-and-
interceptability model, generalized HOLD) and all of v2.1 (Orchestrator section,
11-pass Linter, schema fixes) stand. This redline touches only Tier-1 auto-detect.
