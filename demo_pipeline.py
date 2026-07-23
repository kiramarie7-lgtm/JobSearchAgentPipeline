"""
Live demo: one target through every stage of the governed pipeline.

  extraction (Job Scout)  ->  Skip-Rule Classifier  ->  routing (Orchestrator)
  ->  Outreach Architect draft  ->  QA Linter (11-pass)  ->  Human Gate  ->  /outputs/ + READY

Extraction here is the post-Scout tracker record (Scout's live extraction is proven
separately on Cedar AI/NorthStar AI). Everything downstream is the real components.
The audit log is the single governance trail across all stages.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
for p in ("src", "scout", "qa", "orchestrator", "tests", "gate"):
    sys.path.insert(0, os.path.join(ROOT, p))

from orchestrator import Orchestrator      # noqa: E402
from audit import AuditLog                 # noqa: E402
from tracker_backend import LocalBackend   # noqa: E402
from human_gate import HumanGate           # noqa: E402
from corpus import CORPUS                  # noqa: E402

TARGET = sys.argv[1] if len(sys.argv) > 1 else "Northwind AI"


def main():
    audit = AuditLog(clock=lambda: "2026-06-29T12:00:00+00:00")
    backend = LocalBackend()
    ci = {e["company"]: e for e in CORPUS}[TARGET]

    print("#" * 64)
    print("# LIVE DEMO  ::  %s  (one target, every stage)" % TARGET)
    print("#" * 64)

    # Stage 1-3: Orchestrator runs extraction + classify + route.
    orch = Orchestrator(audit, backend)
    routed = orch.ingest(ci)
    print("\n1. EXTRACTION (post-Scout)  stage=%s headcount=%s domain_fit=%s"
          % (ci.get("stage"), ci.get("headcount"), ci.get("domain_fit")))
    print("2. CLASSIFIER               %s  (%s)" % (routed["classification"], routed["reason"]))
    print("3. ORCHESTRATOR routes ->   %s" % routed["owner"])
    if routed["classification"] != "APPLY":
        print("\n(not APPLY -> no draft; pipeline stops here, reason logged)")
        return 0

    # Stage 4-6: Architect draft already exists -> Linter -> Human Gate.
    draft = {d["company"]: d for d in json.load(open(os.path.join(ROOT, "architect", "drafts.json")))}[TARGET]
    gate = HumanGate(audit=audit, backend=backend)
    b = gate.assemble(TARGET, ci, draft["text"], "connection", draft["contact_name"])
    print("4. ARCHITECT draft (%d chars):\n     %s" % (len(b["draft"]), b["draft"]))
    print("5. QA LINTER                gate_ready=%s  fails=%s  (LLM passes pending: 6,7,8)"
          % (b["linter"]["gate_ready"], b["linter"]["fails"] or "none"))
    res = gate.act(b, "APPROVE")
    print("6. HUMAN GATE  APPROVE  ->  %s  (%s)  Pipeline Status READY"
          % (res["result"], res.get("outputs")))
    backend.flush()

    print("\n--- governance trail (audit log, %d records) ---" % len(audit.records))
    for r in audit.records:
        print("   %-20s %-16s %s" % (r["agent"], r["decision"], r["rationale"]))
    print("\nArtifacts: outputs/%s.md  |  staged tracker write: READY  |  audit/2026-06.jsonl"
          % res.get("outputs", "").split("/")[-1].replace(".md", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
