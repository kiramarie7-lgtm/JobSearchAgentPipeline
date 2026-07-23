"""
Validation run: Skip-Rule Classifier (v2.1 tiered model) vs the demo corpus.
Reports verdict agreement, a confusion matrix, and every miss with the engine's
reason so each can be triaged (rule bug / spec gap / extraction gap).

The production run reported in the spec/validation docs scored 95% against the full
73-row human-labeled tracker; that real data is private. This public corpus is a
15-row anonymized sample that exercises every classification path.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from classifier import classify  # noqa: E402
from corpus import CORPUS  # noqa: E402

VERDICTS = ["APPLY", "SKIP", "FLAG", "WATCH", "HOLD"]


def main():
    rows = []
    agree = 0
    confusion = {h: {p: 0 for p in VERDICTS} for h in VERDICTS}

    for e in CORPUS:
        human = e["human"]
        out = classify(e)
        pred = out["classification"]
        ok = (pred == human)
        agree += ok
        confusion[human][pred] += 1
        rows.append((e["company"], human, pred, ok, out["reason"], e.get("domain_fit")))

    n = len(CORPUS)
    print("=" * 78)
    print("SKIP-RULE CLASSIFIER  vs  DEMO CORPUS (%d anonymized rows)" % n)
    print("=" * 78)
    print("\nVerdict agreement: %d / %d  (%.0f%%)\n" % (agree, n, 100.0 * agree / n))

    # Confusion matrix.
    print("Confusion matrix (rows = human, cols = engine):")
    header = "human \\ pred ".ljust(14) + "".join(v.rjust(7) for v in VERDICTS) + "   total"
    print(header)
    for h in VERDICTS:
        total = sum(confusion[h].values())
        if total == 0:
            continue
        line = h.ljust(14) + "".join(str(confusion[h][p]).rjust(7) for p in VERDICTS) + str(total).rjust(8)
        print(line)
    print()

    # Misses.
    misses = [r for r in rows if not r[3]]
    print("MISSES (%d):" % len(misses))
    print("-" * 78)
    print("company".ljust(34) + "human".ljust(7) + "engine".ljust(8) + "domain".ljust(7) + "engine reason")
    print("-" * 78)
    for company, human, pred, ok, reason, dom in misses:
        print(company[:33].ljust(34) + human.ljust(7) + pred.ljust(8) + (dom or "")[:6].ljust(7) + reason[:30])

    print()
    print("MATCHES (%d):" % (n - len(misses)))
    print("-" * 78)
    for company, human, pred, ok, reason, dom in rows:
        if ok:
            print("  %-32s %-6s  %s" % (company[:32], human, reason[:34]))

    return 0 if not misses else 1


if __name__ == "__main__":
    sys.exit(main())
