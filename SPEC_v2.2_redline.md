# AGENT SYSTEM SPEC — REDLINE v2.2
## Job Search Automation with Governance Controls
### Supersedes v2.1. Scope: changes validated against 73 live tracker rows (private).

These five changes were not designed in the abstract. Each was forced by running
the Skip-Rule Classifier against all 73 human-labeled rows and triaging every
disagreement. Agreement moved 74% -> 86% -> 93% -> 95% as they landed. Evidence:
tests/VALIDATION_v1.md .. v3.md and the run log.

Legend: `[CHANGED]` revises v2.1 · `[NEW]` did not exist · `[FIX]` closes a proven gap.

---

## 1. `[NEW]` Rule 11 — Domain fit (closes the orphan-reason gap)

v2.1 carried "Wrong domain" in the Skip/Watch Reason enum but **no rule generated
it**. Against real data this was the single largest miss: "Wrong domain" is the
human's most common skip reason (Razr Media, Taskforge, Gridwork, Physical
Intelligence, Zephyr Robotics, and contributing to Sentinel, Deepwell, Verge AI).

**Rule 11 (Tier 2, soft):** a role whose domain falls outside Kira's transferable
clusters (A operator / B customer-success / C digital-experience) and is not
domain-agnostic operations = **SKIP (Wrong domain)**.

- Evaluated last among soft rules, so comp-floor / healthcare reasons win the
  tie-break when both apply (matches how the human orders Pike Labs / Verge AI reasons).
- Domain fit is a semantic judgment owned upstream by Job Scout (LLM extraction).
  Rule 11's accuracy is bounded by that classification. A low-confidence domain
  read degrades to FLAG via the standing confidence rule.
- Impact: +7 rows to agreement, no regressions.

---

## 2. `[CHANGED]` Rule 6 — DTC consumer-health passes to APPLY

v2.1 routed DTC consumer-health (the Calmwell exception) to FLAG. The human
applies directly. DTC consumer-health where CX is domain-agnostic **no longer fires
Rule 6 at all** and is allowed to reach APPLY. Clinical / regulated healthcare
(HIPAA, FDA, care-delivery) still SKIPs. Impact: +1 (Calmwell), no regressions.

---

## 3. `[CHANGED]` Rule 7 — Technical bar is FLAG, not SKIP

v2.1 made a hands-on technical bar a soft SKIP. The human treats it as a
low-confidence review trigger, not a disqualifier (Flavor Labs: human FLAG). Rule 7
now emits **FLAG (Technical bar)**. Rows with a technical bar AND a hard
disqualifier still SKIP on the stronger rule (Verge AI still SKIPs on comp floor).
Impact: +1, no regressions.

---

## 4. `[CHANGED]` Rules 4 + 8 — Scale & interceptability replaces the hard 200 cap

The v2.1 hard 200 headcount cap contradicted the human's own labels: 136 -> SKIP,
144 -> APPLY, 150 -> SKIP and FLAG, 200 -> APPLY and HOLD, 750 -> FLAG, 1000 ->
APPLY. The human judges **interceptability**, not raw size. Replaced as follows.

**Definitions (config/classifier_thresholds.json):**
- `large` = headcount > `large_headcount_threshold` (200) OR stage in
  {Series C+, Late Stage, Growth}.
- `interceptable buyer` = a named, reachable person at **hiring-manager level or
  above** (`interceptable_seniorities`). Broadened from v2.1's founder/C-suite only.
- `hard_ceiling_headcount` = 1000.

**Logic:**
1. **Rule 4 (Tier 1, hard):** headcount > 1000 and no founding-signal and not
   Tier-1 = SKIP (Over headcount cap). True-enterprise backstop only.
2. **Rule 8 (Tier 2/3, scale assessment):**
   - explicit not-interceptable (PE-installed CEO, no founder access) OR no
     reachable buyer -> **SKIP (Too big for intercept)**.
   - else `large` and no founding-signal and no interceptable buyer:
     interceptability unclear -> **FLAG (Too big for intercept, review)**.
   - `large` + (interceptable buyer OR founding/first-hire signal) -> **APPLY**.

Decisions locked (validation run #2): large-but-unblocked defaults to FLAG (never
auto-drop a big-but-interesting target); a high hard ceiling (1000) is retained as
a backstop; reachable buyer = hiring-manager or above. Impact: +5 (Tidal Commerce ->
APPLY, Upthrive x2 -> FLAG, Givewell Co -> FLAG, Mentorly -> SKIP); Harbor Systems (1000,
first-hire) stays APPLY; Slate stays SKIP via not-interceptable. APPLY recall 36/36.

---

## 5. `[CHANGED]` HOLD is a verdict (blocking review), not an ethics-only state

v2.1 defined HOLD narrowly as "ethics input unavailable." Generalized:

**HOLD = blocking review required. The Human Gate must affirmatively clear a HOLD
before the target advances. The trigger is open-ended.** Named triggers:

- **Ethics-input-unavailable** (Tier 0, unchanged) — founder/principal background
  cannot be established from permitted public sources. The v2.1 ethics gate is
  intact.
- **`[NEW]` Borderline-needs-review** — a SOFT disqualifier fires on a target with
  a strong countervailing signal (tier-1-adjacent backing, or strong domain
  match). Rather than silently auto-SKIP a possibly-excellent target, escalate
  SKIP -> HOLD so a human decides. Hard disqualifiers (ethics, junior, MBB, hard
  ceiling) are never escalated; they SKIP outright.

Resolves Beacon AI (clinical healthcare soft-skip + a16z / OpenAI
backing -> HOLD, matching the human). Impact: +1, HOLD recall 1/1. Tesser and Sable
(strongly backed but no disqualifier) correctly stay APPLY — the escalation only
fires when a soft skip co-occurs, so it is a policy, not a one-row patch.

---

## 6. Validation status and known frontier

**69/73 = 95%** against the live corpus. The 4 residual misses are not rule bugs:

- **NorthStar AI, Cedar AI** — rows record no headcount; the engine is correct on
  the recorded data. These define Job Scout's mandatory-fetch list (headcount,
  stage, domain before classify). Not fixable in the rule engine.
- **Quanta (136), Ledger Co (150)** — internal contradictions in the ground truth
  itself (136 and 150 labeled too-big while Tesser at 144 is APPLY). Not fittable
  without overfitting; left as-is by design.

95% is at or near the ceiling for a deterministic engine against a label set that
contradicts itself on headcount. No further rule changes are recommended without
new labeled data.

## 7. Carried forward unchanged from v2.1

Tiered evaluation and precedence (HOLD > hard SKIP > soft SKIP > WATCH > FLAG >
APPLY), confidence-determinative FLAG, comp-floor straddle handling, Tier-1
allowlist + numeric fallback, the 11-pass QA Linter, the Orchestrator section, and
all schema / dead-field fixes. This redline touches only the five items above.
