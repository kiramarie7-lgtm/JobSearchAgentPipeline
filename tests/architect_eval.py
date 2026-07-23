"""
Architect eval (output type A): QA every generated draft, and diff each against the
real send so the gap is the tuning signal. Similarity = difflib ratio on text.
"""

import difflib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "qa"))
from linter import check  # noqa: E402

gt = {g["company"]: g for g in json.load(open(os.path.join(ROOT, "architect", "ground_truth.json")))}
drafts = json.load(open(os.path.join(ROOT, "architect", "drafts.json")))


def main():
    print("=" * 78)
    print("ARCHITECT OUTPUT TYPE A — QA + diff vs your real sends")
    print("=" * 78)
    npass = 0
    sims = []
    print("%-20s %4s %4s %5s  %-4s  %s" % ("company", "draft", "real", "dlen", "sim", "QA"))
    print("-" * 78)
    for d in drafts:
        r = check(d["text"], d["contact_name"])
        npass += r["pass"]
        g = gt.get(d["company"])
        real = g["text"] if g else ""
        sim = difflib.SequenceMatcher(None, d["text"], real).ratio() if real else 0.0
        sims.append(sim)
        dlen = len(d["text"]) - len(real)
        qa = "ok" if r["pass"] else "FAIL " + ";".join(v for vs in r["violations"].values() for v in vs)
        warn = " (warn)" if r["warnings"] else ""
        print("%-20s %4d %4d %+5d  %.2f  %s%s"
              % (d["company"][:20], len(d["text"]), len(real), dlen, sim, qa, warn))

    print("-" * 78)
    print("QA pass: %d/%d   |   mean similarity to real sends: %.2f   |   identical: %d"
          % (npass, len(drafts), sum(sims) / len(sims), sum(1 for s in sims if s == 1.0)))
    # The diffs worth a human read: lowest-similarity rows.
    low = sorted(drafts, key=lambda d: difflib.SequenceMatcher(
        None, d["text"], gt.get(d["company"], {}).get("text", "")).ratio())[:5]
    print("\nLargest gaps (read these first):")
    for d in low:
        real = gt.get(d["company"], {}).get("text", "")
        s = difflib.SequenceMatcher(None, d["text"], real).ratio()
        print("\n  %s  (sim %.2f)" % (d["company"], s))
        print("   DRAFT: %s" % d["text"])
        print("   REAL : %s" % real)
    return 0


if __name__ == "__main__":
    sys.exit(main())
