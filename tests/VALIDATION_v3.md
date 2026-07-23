# Skip-Rule Classifier — Validation Run #3 (headcount redesign)

**Result: 68/73 = 93%** (was 54 → 63 → 68). Same 73 live rows.

## Redesign applied (validation-run-#2 decisions)
Replaced the hard 200 cap (old R4 + R8) with a scale & interceptability model:
- **No hard 200 cap.** "Large" = headcount > 200 OR late stage (Series C+/Late/Growth).
- Large + reachable buyer (hiring-manager or above) OR founding-signal -> **APPLY**.
- Explicitly not interceptable (PE-installed CEO, no founder access) OR no
  reachable buyer -> **SKIP** (Too big for intercept).
- Large + interceptability unclear -> **FLAG** (route to gate).
- Hard ceiling at headcount > 1000 -> SKIP unless founding-signal (true enterprises).

Config: config/classifier_thresholds.json (`large_headcount_threshold`,
`hard_ceiling_headcount`, `interceptable_seniorities`).

Fixed +5: Tidal Commerce (SKIP→APPLY, buyer was a VP = interceptable), Upthrive Quality
& BizOps (SKIP→FLAG), Givewell Co (SKIP→FLAG), Mentorly (APPLY→SKIP, PE-installed
CEO). Slate held as SKIP via the explicit not-interceptable signal. No regressions.

## Confusion matrix
```
human \ pred   APPLY   SKIP   FLAG  WATCH   HOLD
APPLY             36      0      0      0      0     <- perfect APPLY recall
SKIP               3     21      0      0      0
FLAG               1      0     10      0      0
WATCH              0      0      0      1      0
HOLD              0      1      0      0      0
```

## Remaining 5 misses — none is a rule bug

1. **NorthStar AI** (SKIP→APPLY) — row records no headcount; Series B only. Engine
   correct given inputs. **Job Scout fetch gap.**
2. **Cedar AI** (SKIP→APPLY) — row records no headcount. Engine correct given
   inputs. **Job Scout fetch gap.**
3. **Quanta** (SKIP→APPLY) — 136 headcount, Series A, labeled "over headcount
   cap." Human inconsistency: 136=too-big while Tesser at 144 = APPLY. Not fittable
   without overfitting.
4. **Ledger Co** (FLAG→APPLY) — 150 headcount, Series B. Same sub-threshold human
   inconsistency; 150 here = FLAG, 150 (Mentorly) = SKIP, 144 (Tesser) = APPLY.
5. **Beacon AI** (HOLD→SKIP) — human uses HOLD as "borderline, well-backed, needs
   review"; engine SKIPs on healthcare. **HOLD-semantics decision still open** (the
   human's HOLD ≠ v2.1 Tier-0 ethics-input HOLD).

## Verdict
93% is effectively the ceiling against this label set: 2 misses are Scout data
gaps, 2 are internal contradictions in the ground truth itself, 1 is an unresolved
HOLD-semantics question. The deterministic rule engine is doing the right thing on
every row where the recorded data and the human's own rules are self-consistent.
