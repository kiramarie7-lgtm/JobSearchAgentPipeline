# Skip-Rule Classifier — Validation Run #1

**Corpus:** 73 live rows from the private tracker.
**Engine:** v2.1 tiered model. **Result:** 54/73 verdicts match human labels (74%).

Inputs were extracted by hand from each row's `Stage / Headcount / Why / Notes`
only — never from the human's `Skip/Watch Reason` label. So a miss means either
the rule set is wrong, or the row doesn't record what the human actually decided on.

## Confusion matrix (rows = human, cols = engine)

```
human \ pred   APPLY   SKIP   FLAG  WATCH   HOLD   total
APPLY             34      1      1      0      0      36
SKIP              10     13      1      0      0      24
FLAG               1      4      6      0      0      11
WATCH              0      0      0      1      0       1
HOLD               0      1      0      0      0       1
```

Reads cleanly: APPLY recall 34/36, WATCH 1/1. The damage is two cells — SKIP→APPLY
(10) and FLAG→SKIP (4) — plus the over/under-cap confusion.

## The 19 misses, bucketed

### A. No domain-fit rule exists (structural gap) — 5 rows
Razr Media, Taskforge, Gridwork, Vector Labs, Zephyr Robotics. Human SKIP "Wrong
domain"; engine APPLY (or APPLY-ish). **"Wrong domain" is in the v2.0/v2.1
reason enum but NO rule generates it.** It is the human's single most common skip
reason. The engine structurally cannot reproduce these. Fix: add a domain-fit rule.

### B. The 200 hard cap is the wrong model — 7 rows
The human does not apply a clean 200 cutoff, and is internally inconsistent:
- 136 (Quanta) → SKIP "over headcount cap"   ← under 200, labeled over-cap
- 144 (Tesser)       → APPLY
- 150 (Mentorly)→ SKIP;  150 (Ledger Co) → FLAG
- 200 (Tidal Commerce) → APPLY;  200 (Beacon AI) → HOLD
- 750 (Upthrive x2)→ FLAG (not SKIP)
No deterministic threshold can match a label set that says 136=too-big and
144=fine and 200=apply. The human is really judging *interceptability* (founder
reachable? PE-installed CEO? attractive comp?), and routing big-but-interesting to
FLAG, not hard SKIP. Fix: replace the hard cap with a FLAG band + interceptability
check. Note Tidal Commerce also exposes that R8's interceptable exception is too narrow
(it requires founder/c-suite; the reachable buyer there was a VP).

### C. Row records nothing to skip on — Scout's gap, not a rule bug — 6 rows
Cedar AI, Sentinel, NorthStar AI, Vector Labs, Zephyr Robotics, Gridwork. The
human knew the company was huge / wrong-domain from outside knowledge; the tracker
row stores no headcount, no stage, no domain. **The engine APPLY'd correctly given
the recorded inputs.** This is not fixable in the rule engine — it defines Job
Scout's mandatory-fetch list (headcount, stage, domain before classify).

### D. Right area, wrong tier — 4 rows
- Flavor Labs: engine SKIP (technical bar, soft) vs human FLAG. Human treats
  technical-bar as low-confidence review, not a skip.
- Calmwell: engine FLAG (DTC-health exception) vs human APPLY. v2.1 routes
  DTC consumer-health to FLAG; the human just applies. DTC→APPLY is cleaner.
- Beacon AI: engine SKIP (healthcare) vs human HOLD. Human uses HOLD as
  "borderline, well-backed, needs review," not the v2.1 ethics-input meaning.
- Anonymous (aggregate junk row): engine FLAG (can't ID buyer, per spec rule 9
  which says never SKIP) vs human SKIP. Engine is correct per spec; row is an
  aggregate of already-dead leads. Data-quality artifact.

## What this run actually establishes

1. The clean rules work: ethics, junior, MBB/gate, comp floor (incl. v2.1's
   straddle fix — Sable/BlueDot correctly not skipped), healthcare, can't-ID-buyer
   FLAG, WATCH, founding-title exception (Harbor Systems 1000 → APPLY) all fired right.
2. Three concrete spec changes would lift agreement without judgment calls:
   add domain-fit rule (A), DTC-health → APPLY (D), technical-bar → FLAG (D).
   Estimated +7 rows → low-to-mid 80s%.
3. The headcount cap needs redesign, not tuning (B). The human's own labels
   contradict a hard 200 line; some engine "misses" are the engine being *more*
   consistent than the human. This is a spec decision, not a code fix.
4. ~6 misses are not the classifier's fault at all (C) — they pin down what Job
   Scout must fetch before the classifier can be fair.

## Caveat on the number

74% is against hand-extraction standing in for Job Scout. Real Scout extraction
will differ. And the ground truth itself is internally inconsistent on headcount,
so 100% against *this* label set is neither achievable nor desirable.
