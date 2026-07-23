# Skip-Rule Classifier — Validation Run #2 (after 3 high-confidence fixes)

**Result: 63/73 = 86%** (up from 54/73). Same 73 live rows.

Fixes applied to src/classifier.py:
1. Added Rule 11 (domain fit): `domain_fit == "wrong"` -> SKIP (Wrong domain).
   Closed the orphan-reason gap. +7 rows (RZR, Taskforge, Gridwork, Physical
   Intelligence, Zephyr Robotics, Sentinel, Anonymous).
2. DTC consumer-health no longer fires R6 -> allows APPLY. +1 (Calmwell).
3. Technical bar -> FLAG instead of SKIP. +1 (Flavor Labs). Verge AI still SKIPs
   via comp floor, so no regression.

## Confusion matrix
```
human \ pred   APPLY   SKIP   FLAG  WATCH   HOLD
APPLY             35      1      0      0      0
SKIP               4     20      0      0      0
FLAG               1      3      7      0      0
WATCH              0      0      0      1      0
HOLD              0      1      0      0      0
```

## Remaining 10 misses — all in three known buckets, none a clean rule bug

Headcount / too-big model (7): Upthrive Quality (750→human FLAG), Upthrive BizOps
(750→FLAG), Givewell Co (Growth→FLAG), Ledger Co (150→FLAG), Quanta (136→SKIP),
Mentorly (150→SKIP), Tidal Commerce (200→APPLY). The human routes large-but-
attractive to FLAG, large-and-not-interceptable to SKIP, and large-with-reachable-
buyer to APPLY. A hard 200 cap cannot express this. Needs redesign (pending decision).

Scout data gap (2): NorthStar AI, Cedar AI — rows record no headcount; engine
correct given inputs. Fix is in Job Scout's fetch list, not the rule engine.

HOLD semantics (1): Beacon AI — human uses HOLD as "borderline, well-backed, needs
review," not v2.1's ethics-input meaning.

86% is likely at or near the ceiling for a deterministic engine against this label
set, since the ground truth is internally inconsistent on headcount (136=SKIP,
144=APPLY, 200=APPLY/HOLD, 750=FLAG).
