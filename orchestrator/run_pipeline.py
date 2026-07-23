"""
Pipeline run: push every target through the Orchestrator shell and show the funnel.

The 2 acceptance-criterion targets (Cedar AI, NorthStar AI) flow through the FULL
path (raw Scout fixture -> adapter -> classifier). The other 71 flow as post-Scout
records (corpus inputs). Writes are staged (dry-run); the live Notion update is an
explicit agent step, not performed here.
"""

import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "orchestrator"))

from corpus import CORPUS                       # noqa: E402
from orchestrator import Orchestrator           # noqa: E402
from audit import AuditLog                      # noqa: E402
from tracker_backend import LocalBackend        # noqa: E402

FIX_DIR = os.path.join(ROOT, "scout", "fixtures")
LIVE_FIXTURES = ["unicorn_platform.json", "series_b_startup.json"]
LIVE_COMPANIES = {"Cedar AI", "NorthStar AI"}


def main():
    audit = AuditLog(clock=lambda: "2026-06-29T12:00:00+00:00")
    backend = LocalBackend()
    orch = Orchestrator(audit, backend, retry_budget=2)

    human = {e["company"]: e["human"] for e in CORPUS}
    results = []

    # Full path for the 2 live Scout fixtures.
    for fname in LIVE_FIXTURES:
        rec = json.load(open(os.path.join(FIX_DIR, fname)))
        results.append((orch.ingest(rec), True))

    # Post-Scout path for the remaining 71.
    for e in CORPUS:
        if e["company"] in LIVE_COMPANIES:
            continue
        results.append((orch.ingest(e), False))

    backend.flush()

    # Funnel.
    by_class = Counter(r["classification"] for r, _ in results)
    by_owner = Counter(r["owner"] for r, _ in results)

    print("=" * 70)
    print("PIPELINE RUN — %d targets through the Orchestrator shell" % len(results))
    print("=" * 70)
    print("\nClassification funnel:")
    for k in ("APPLY", "FLAG", "HOLD", "WATCH", "SKIP"):
        if by_class.get(k):
            print("   %-6s %2d  -> %s" % (k, by_class[k], _owner_for(k)))
    print("\nRouted to:")
    for owner, n in by_owner.most_common():
        print("   %2d  %s" % (n, owner))

    # Agreement vs human labels (sanity that the wired pipeline reproduces validation).
    agree = sum(1 for r, _ in results if r["classification"] == human.get(r["company"]))
    print("\nPipeline vs human labels: %d/%d (%.0f%%)" % (agree, len(results), 100.0 * agree / len(results)))

    # Live-path callouts.
    print("\nLive Scout path:")
    for r, live in results:
        if live:
            h = human.get(r["company"])
            tag = "MATCH" if r["classification"] == h else "DIFF (correction)"
            print("   %-13s -> %-5s vs human %-5s  %s" % (r["company"], r["classification"], h, tag))

    print("\nArtifacts:")
    print("   audit log     : audit/2026-06.jsonl  (%d records, sole writer = Orchestrator)" % len(audit.records))
    print("   staged writes : %s  (dry-run, %d rows)" % (os.path.relpath(backend.out_path, ROOT), len(backend.staged)))
    return 0


def _owner_for(k):
    from orchestrator import ROUTE
    return ROUTE[k][0]


if __name__ == "__main__":
    sys.exit(main())
