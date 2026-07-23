"""
Orchestrator shell (SPEC v2.1 section 3 + v2.2/v2.3 rules).

Owns: routing / state machine with a retry budget, the audit log, and the tracker
write-back. Does NOT classify, draft, validate, or send — it wires the validated
components and hands off at each seam.

Pipeline implemented in this shell:
    ingest -> [extract: adapter if raw Scout] -> [classify] -> route -> stage write
Seams left for later builds: Outreach Architect (APPLY -> drafting), Human Gate
(FLAG/HOLD -> blocking review), WATCH revisit and SENT->DEAD (time-based, Orchestrator
-owned, scheduled separately).
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scout"))

from classifier import classify          # noqa: E402
from adapter import to_classifier_input  # noqa: E402

# Classification -> (next owner, terminal?). The routing table is the state machine.
ROUTE = {
    "APPLY": ("Outreach Architect", False),   # -> QUEUED, awaits drafting
    "SKIP":  ("closed", True),                # no outreach, documented reason
    "FLAG":  ("Human Gate", False),           # review before proceeding
    "HOLD":  ("Human Gate (blocking)", False),# must be affirmatively cleared
    "WATCH": ("watch-queue", False),          # revisit trigger required
}


class Orchestrator:
    def __init__(self, audit, backend, retry_budget=2):
        self.audit = audit
        self.backend = backend
        self.retry_budget = retry_budget

    @staticmethod
    def _is_scout_record(record):
        return isinstance(record, dict) and "provenance" in record

    def _run_stage(self, agent, target, fn, arg):
        """Run a stage with the retry budget; escalate on repeated failure."""
        last = None
        for attempt in range(1, self.retry_budget + 2):  # budget retries + first try
            try:
                return fn(arg), attempt
            except Exception as ex:  # noqa: BLE001 - shell must not crash the pipeline
                last = ex
                self.audit.record(agent, target, decision="retry",
                                  rationale="%s: %s" % (type(ex).__name__, ex), attempt=attempt)
        self.audit.record(agent, target, decision="escalate",
                          rationale="exhausted retry budget: %s" % last, attempt=self.retry_budget + 1)
        raise last

    def ingest(self, record):
        company = record.get("company", "?")

        # Stage 1: extraction (adapter) if this is a raw Scout record.
        if self._is_scout_record(record):
            ci, _ = self._run_stage("Job Scout/adapter", company, to_classifier_input, record)
            self.audit.record("Job Scout/adapter", company, decision="extracted",
                              rationale="scout record adapted (LinkedIn guard passed)")
        else:
            ci = record  # already a classifier input (post-Scout)

        # Stage 2: classify.
        result, attempt = self._run_stage("Skip-Rule Classifier", company, classify, ci)
        self.audit.record("Skip-Rule Classifier", company, decision=result["classification"],
                          rationale=result["reason"], output={"rule": result["rule"],
                          "confidence": result["confidence"], "notes": result["notes"]},
                          attempt=attempt)

        # Stage 3: route + stage write-back.
        verdict = result["classification"]
        owner, terminal = ROUTE.get(verdict, ("Human Gate", False))
        reason = result["reason"] if verdict in ("SKIP", "WATCH") else None
        revisit = ci.get("revisit_trigger") if verdict == "WATCH" else None

        self.backend.stage_write(company, verdict, reason=reason,
                                 work_clusters=ci.get("work_clusters"),
                                 revisit_trigger=revisit)
        self.audit.record("Orchestrator", company, decision="route",
                          rationale="%s -> %s%s" % (verdict, owner, " (terminal)" if terminal else ""))

        return {"company": company, "classification": verdict, "owner": owner,
                "terminal": terminal, "reason": result["reason"]}
