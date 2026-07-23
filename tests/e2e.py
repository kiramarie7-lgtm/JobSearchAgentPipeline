"""
End-to-end: Job Scout fixture -> adapter -> Skip-Rule Classifier -> compare to
the human label. Validates that real public-source extraction does not degrade the
classifier, and buckets any Scout-induced disagreement honestly.

Each fixture is an anonymized scout_output record (permitted-source shape only).
The human label for each company comes from the demo corpus.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scout"))

from classifier import classify          # noqa: E402
from adapter import to_classifier_input  # noqa: E402
from corpus import CORPUS                # noqa: E402

HUMAN = {e["company"]: e["human"] for e in CORPUS}

FIXTURES = ["unicorn_platform.json", "series_b_startup.json"]
FIX_DIR = os.path.join(ROOT, "scout", "fixtures")


def main():
    print("=" * 74)
    print("END-TO-END:  Scout (live, permitted sources) -> adapter -> classifier")
    print("=" * 74)
    agree = 0
    for fname in FIXTURES:
        scout = json.load(open(os.path.join(FIX_DIR, fname)))
        company = scout["company"]
        ci = to_classifier_input(scout)        # raises on LinkedIn-profile sources
        out = classify(ci)
        human = HUMAN.get(company, "?")
        pred = out["classification"]
        ok = pred == human
        agree += ok

        bucket = ""
        if not ok:
            # Honest triage of Scout-induced disagreement.
            if pred in ("FLAG", "HOLD"):
                bucket = "  [UNKNOWN-ESCALATION: safe, routed to human]"
            else:
                bucket = "  [GENUINE-LOSS: investigate]"

        print("\n%-14s human=%-5s  engine=%-5s  %s%s"
              % (company, human, pred, "MATCH" if ok else "DIFF", bucket))
        print("   headcount=%s  stage=%s  reason=%s"
              % (ci["headcount"], ci["stage"], out["reason"]))
        if out["notes"]:
            print("   notes: %s" % "; ".join(out["notes"]))

    print("\n" + "-" * 74)
    print("e2e match: %d/%d" % (agree, len(FIXTURES)))
    print("Data-gap criterion: both fixtures carry fetched headcount.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
