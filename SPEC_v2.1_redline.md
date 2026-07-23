# AGENT SYSTEM SPEC — REDLINE v2.1
## Job Search Automation with Governance Controls
### Supersedes v2.0 (June 29, 2026). Scope of this redline: rule-engine ordering, QA Linter passes, Orchestrator component, dead-field fixes.

Legend: `[CHANGED]` revises v2.0 text · `[NEW]` did not exist in v2.0 · `[FIX]` closes a v2.0 gap or contradiction. Sections not listed here are unchanged from v2.0.

---

## 1. RULE-ENGINE: SKIP-RULE CLASSIFIER (rewritten)

### 1.1 `[CHANGED]` Evaluation model

v2.0 numbered rules 1–10 and interleaved hard and soft rules, leaving "evaluation order" to imply first-match-wins. That let a soft skip emit a verdict (and a reason code) before a hard skip lower in the list. Reason codes drive WATCH revisits and audit, so a wrong-reason-but-right-verdict result is still a defect.

v2.1 replaces sequential evaluation with **tiered evaluation**. All rules in a tier are evaluated; the tier resolves before the next tier is consulted.

```
TIER 0  GATE-INPUT CHECK   -> may force HOLD (see 1.2)
TIER 1  HARD rules         -> any hard SKIP is terminal; reason = first hard SKIP in tier order
TIER 2  SOFT rules         -> evaluated only if Tier 1 produced no SKIP
TIER 3  POSITIONAL rules   -> WATCH / FLAG, evaluated only if Tiers 1–2 produced no SKIP
DEFAULT -> APPLY
```

Within a tier, rules are evaluated in the listed order solely to pick the reason code when more than one fires. Verdict precedence across tiers is fixed: **HOLD > hard SKIP > soft SKIP > WATCH > FLAG > APPLY.** A target is never APPLY if any higher-precedence verdict fired.

### 1.2 `[NEW]` Tier 0: gate-input check (closes the ethics-data gap)

The ethics rule depends on founder employment history, which often lives only on LinkedIn (forbidden to scrape). v2.0 had no defined behavior when that input was unavailable, leaving a no-exceptions hard rule silently unenforced.

- If founder/principal background **cannot be established from permitted public sources** (Crunchbase, company About page, YC directory, news, the founder's own public writing), the classifier outputs **`HOLD (Ethics input unavailable)`**, confidence recorded.
- HOLD routes to the Human Gate as a blocking review. It is **not** an ordinary FLAG and **not** APPLY. The gate must affirmatively clear the ethics question before the target can advance.
- New Classification value **HOLD** is added (see 4.2 dead-field fixes).

### 1.3 `[CHANGED]` Confidence and FLAG default

v2.0: "if confidence on **any** rule < 0.7 → FLAG." With 10 rules and approximate headcount against a hard boundary, almost everything FLAGs and the gate drowns.

v2.1: FLAG fires only when a **determinative** rule is below threshold. A rule is determinative if changing its truth value would change the verdict.

- Confidence < 0.7 on a determinative rule -> **FLAG**, naming that rule.
- Confidence < 0.7 on a non-determinative rule (e.g. healthcare confidence on a fintech) -> logged, **does not** trigger FLAG.
- Unchanged: never default to APPLY on low confidence of a determinative rule.

### 1.4 `[CHANGED]` Rules, re-tiered

Reason-code strings are unchanged from v2.0 except where noted, so existing tracker entries stay valid.

**Tier 1 — HARD (any SKIP terminal)**

1. **Ethics.** Founder/principal ex-defense contractor, surveillance, ICE-adjacent, military intelligence = SKIP (Ethics violation). No exceptions. If input unavailable, Tier 0 already produced HOLD.
2. **Junior scope.** Role requires 1–4 yrs, or JD signals junior ("assist," "support," "coordinate") = SKIP (Junior scope). Exception: Tier-1 target (see 1.5).
3. **MBB / gate requirement.** Requires MBB background, named certifications, or "Top 20 university" = SKIP (MBB/gate requirement).
4. **Headcount cap.** `[FIX]` Over 200 employees = SKIP (Over headcount cap). Boundary defined: "over 200" means **>= 201**; "approximately 200" with no firmer figure is treated as **not over** and the residual uncertainty is recorded, not auto-FLAGged. Exceptions: "founding" title (first-hire signal regardless of size); Tier-1 target (see 1.5). **This rule is the sole owner of the 200+ headcount verdict.** Rule 10's former headcount clause is deleted (see below) to remove the v2.0 collision.

**Tier 2 — SOFT (evaluated only if no Tier 1 SKIP)**

5. **Comp floor.** Listed base below the configured comp floor = SKIP (Below comp floor). `[FIX]` If the listed range straddles the floor (low end below floor <= high end), do **not** SKIP; record "range straddles floor" and continue. If only OTE/equity is listed with no base, treat base as **unlisted**. If no base listed, do not skip on this rule alone.
6. **Healthcare domain.** Healthcare-specific = SKIP (Healthcare domain). Exception: DTC consumer health where CX infrastructure is domain-agnostic. `[CHANGED]` Because this boundary is a judgment call, a healthcare target that plausibly meets the DTC exception is routed to **FLAG**, not auto-classified either way.
7. **Technical bar.** Hands-on engineering beyond operational fluency (SQL required, ML training, annotation-pipeline ownership) = SKIP (Technical bar).
8. **Too big for intercept.** `[CHANGED]` Series C or later **without a "founding" signal** = SKIP (Too big for intercept). **Headcount is no longer part of this rule** (now solely Rule 4). Exception: a directly reachable interceptable buyer (named founder/C-suite/HM with a permitted contact path).

**Tier 3 — POSITIONAL (evaluated only if no SKIP above)**

9. **Can't identify buyer.** No reachable founder, C-suite, or direct HM identifiable after lookup = **FLAG** (Can't identify buyer). Never SKIP on this alone.
10. **Domain match + wrong timing.** Strong domain overlap but too early for comp floor, no open ops role, or wrong stage = **WATCH** (Wrong timing). A revisit trigger is **required** and is written to the new `Revisit Trigger` field (see 4.2); the Orchestrator owns acting on it (see 3).

### 1.5 `[NEW]` Tier-1 target definition (operationalized)

v2.0's "frontier-lab-equivalent, top-tier" was not executable. v2.1 defines Tier-1 as an **explicit, version-controlled allowlist plus a fallback numeric test**:

- **Allowlist** (maintained as `config/tier1_allowlist.json`, human-edited only): Anthropic, OpenAI, and any company Kira adds by name.
- **Fallback numeric test** (applies when not on the allowlist): frontier-AI lab **or** last round >= $100M **or** post-money valuation >= $1B, AND the role is non-junior. A target passing the numeric test is surfaced to the gate as **"Tier-1 (auto-detected, confirm)"** rather than silently exempted.

The agent never invents Tier-1 status from vibes. Allowlist hit = exempt; numeric hit = gate-confirm; neither = not Tier-1.

### 1.6 `[FIX]` Resolved undefined references

v2.0 referenced "Rule 6," "Calmwell model," "Sprout AI pattern," "Yara AI model" with no definitions. v2.1:

- "Rule 6" -> replaced by the explicit Tier-1 exception in 1.5.
- "Calmwell model" -> replaced by the explicit DTC-consumer-health exception text in Rule 6.
- "Sprout AI pattern" -> this **is** Rule 10 (domain match + wrong timing = WATCH). Name dropped from normative text.
- "Yara AI model" (bold personalization / naming the company's problem) -> moved to Outreach Architect guidance, not a classifier rule. No longer a dangling reference in the rule engine.

---

## 2. QA LINTER (passes added)

### 2.1 `[FIX]` Independent validation of governance constraints

v2.0's three hardest content constraints (Two-Claims, Employer-naming, no-standalone-consultant) were checked only in the Outreach Architect's self-QA. The independent Linter never re-checked them, recreating the single point of failure the architecture exists to remove. v2.1 adds them as Linter passes. The Linter, not the Architect, is the **authority** for these.

### 2.2 `[CHANGED]` Pass list (now 11 passes)

Passes 1–8 unchanged from v2.0. `[NEW]` 9–11:

1. Banned words `[FIX]` against the single canonical list in `config/banned_words.json`; the Architect's "banned words scan" references the same file. No second list.
2. Em dashes (zero tolerance).
3. Verb-opener variety (CV drafts).
4. Prior-art diff `[FIX]` runs only when a prior sent version exists for that Company; see re-contact policy in 4.3.
5. Accuracy-against-source (genuine read).
6. AI-screener / ATS lens.
7. CEO / hiring-manager lens.
8. JD-noun sweep.
9. **`[NEW]` Two-Claims separation.** Fails if "generative AI in production" and "agentic/multi-agent" are fused (e.g. "AI agents in production," "production AI agents," or any phrasing that collapses the two claims). Authority pass.
10. **`[NEW]` Employer naming.** Passes only if the current employer is referred to as "consumer AI company" or "consumer edtech company." Fails on the literal name, on "AI-native," or on any other descriptor. Authority pass.
11. **`[NEW]` CV structural constraints.** Fails on a standalone consultant entry; also checks two-page limit and the 4-line tools section for CV drafts. Authority pass.

### 2.3 `[CHANGED]` LLM requirement, stated honestly

v2.0 build note said "no LLM needed for most passes." Corrected: passes 1–3 and the char-count check are mechanical; **passes 5, 6, 7, 8, 9, 10, 11 require an LLM** (semantic reads). Build and cost-model the Linter as an LLM component with a mechanical pre-filter, not a regex script.

### 2.4 `[NEW]` AI-detection pass (CV) with a bound

CV drafts must score below the AI-detection threshold before the gate. v2.1 fixes the unbounded loop:

- Threshold and detector are named in `config/ai_detection.json` (single source). Default threshold is recorded there, not hardcoded across agents.
- The Architect gets **at most 2 rewrite attempts** to clear it. On the 3rd failure the draft escalates to the gate **with the score and the flagged spans**, rather than looping. Detector noise is assumed; the human, not the loop, makes the final call.

---

## 3. `[NEW]` ORCHESTRATOR (component was undefined in v2.0)

v2.0 named the Orchestrator in the build order but never specified it, while silently assigning it the audit log, retry/escalation routing, time-based status transitions, and two-storage sync. This section defines it.

### 3.1 Responsibilities

1. **Routing / state machine.** Owns the retry -> escalation -> human-handoff transitions for every subagent. Holds the global retry budget (default **2 retries per stage**, then escalate). No subagent loops unbounded; the Orchestrator counts attempts.
2. **Audit log.** Sole writer. Every agent action appends one record: `{ts, agent, target_id, input_ref, output_ref, verdict_or_action, rationale, confidence?, attempt_n}`. Stored as append-only JSONL at `audit/<YYYY-MM>.jsonl`. The Human Gate reads this; nothing else writes it.
3. **Notion <-> filesystem sync.** Owns the invariant: **Pipeline Status READY iff the approved draft file is in `/outputs/`.** Drafts pre-approval live in `/drafts/` with status QUEUED or (post-QA) a `Drafted` flag. The Orchestrator performs the move on gate APPROVE and writes the status in one transaction; on failure it rolls back so the two stores never disagree.
4. **Time-based transitions (closes the DEAD dead-branch).** A scheduled daily pass moves SENT -> DEAD when `now - Date First Sent >= 10 business days` and no reply and the follow-up window has closed. Logged like any action.
5. **WATCH revisit (closes the WATCH dead-branch).** The same daily pass reads each WATCH row's `Revisit Trigger`. Time-based triggers ("revisit 2026-09-01") fire automatically. Event-based triggers ("when they raise Series A") are re-checked by re-running Job Scout against the company on a cadence (default every 30 days) and comparing Stage; on change, the row is re-queued to the Classifier. Triggers with no machine-checkable form are surfaced to the gate as a monthly "manual revisit" list rather than dying silently.
6. **Two-step outreach actor (closes the step-two dead-branch).** The Orchestrator owns the connection-accepted -> follow-up-DM transition. Acceptance is reported into the tracker (manually by Kira or via a permitted signal); on the RESPONDED/accepted event the Orchestrator routes the target back to the Outreach Architect for output type B (follow-up DM), then to the Linter, then to the gate. No subagent owns this cross-step trigger; the Orchestrator does.

### 3.2 What the Orchestrator does NOT do

It does not classify, draft, validate, or send. It routes, logs, schedules, and syncs. All content verdicts remain with the four subagents; all approvals remain with the Human Gate.

---

## 4. DEAD-FIELD FIXES (schema)

### 4.1 `[FIX]` Work Cluster: owner + type

- **Owner.** The Skip-Rule Classifier now emits `Work Cluster(s)` as part of its output, derived from Scout's `domain` + JD nouns. Previously no agent wrote this field though it was supposed to drive proof selection.
- **Type.** Changed from **Select** to **Multi-select**, because the spec states a target can match multiple clusters. The Outreach Architect reads all matched clusters and selects proof points from the strongest, per existing guidance.

### 4.2 `[NEW]` Fields added

- `HOLD` added to **Classification** select values (APPLY, SKIP, FLAG, WATCH, **HOLD**). HOLD = ethics input unavailable, blocking gate review (see 1.2).
- `Revisit Trigger` (Text): required when Classification = WATCH. Machine-checkable forms preferred ("date >= 2026-09-01", "stage changes from Seed"). Read by the Orchestrator (3.1.5).
- `Drafted` (Checkbox): set by Orchestrator when a `/drafts/` draft has passed the Linter but is not yet gate-approved. Distinguishes QUEUED-and-drafted from QUEUED-and-not, without overloading Pipeline Status.

### 4.3 `[NEW]` Re-contact policy (prior-art diff now has defined ground)

Linter pass 4 assumed repeat contact without a policy. v2.1:

- **Company is unique in the tracker.** One row per company.
- A company in CONVERSATION or RESPONDED is **not** re-contacted by the system. Re-contact applies only to DEAD rows, and only after a **90-day cooldown** from `Date Last Action`. Re-contact reuses the same row (history preserved), which is what pass 4 diffs against.

### 4.4 `[FIX]` Single sources of truth (config)

Created to remove duplicated/ambiguous lists called out in the teardown:

- `config/banned_words.json` — the one banned-word list (Linter pass 1 + Architect scan).
- `config/tier1_allowlist.json` — Tier-1 companies (1.5).
- `config/ai_detection.json` — detector + threshold (2.4).

---

## 5. CHANGE SUMMARY (for the changelog)

- Rule engine: sequential -> tiered (HOLD > hardSKIP > softSKIP > WATCH > FLAG > APPLY); hard rules grouped and evaluated first.
- Ethics: added Tier-0 HOLD for unavailable founder data; resolved the scrape-forbidden vs founder-history contradiction.
- FLAG: now fires on determinative low-confidence only, not any-rule.
- Headcount: Rule 4 is sole owner; deleted Rule 10's colliding headcount clause; defined the 200 boundary.
- Tier-1: replaced "frontier-lab/top-tier" with allowlist + numeric fallback + gate-confirm.
- Removed all four undefined named references.
- Linter: 8 -> 11 passes; added Two-Claims, Employer-naming, CV-structural as authority passes; canonical banned-word list; honest LLM requirement; bounded AI-detection loop.
- Orchestrator: fully specified (routing/retry budget, audit log, Notion<->FS sync invariant, SENT->DEAD, WATCH revisit, two-step outreach actor).
- Schema: Work Cluster owned + Multi-select; added HOLD, Revisit Trigger, Drafted; re-contact policy + Company uniqueness; three config single-sources.
