"""
Audit log — the Orchestrator is the SOLE writer (SPEC v2.1 section 3.1.2).

Append-only JSONL at audit/<YYYY-MM>.jsonl. Every agent action is one record:
{ts, agent, target, input_ref, output, decision, rationale, attempt}.
The Human Gate reads this; nothing else writes it.
"""

import json
import os
from datetime import datetime, timezone

AUDIT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audit")


class AuditLog:
    def __init__(self, audit_dir=AUDIT_DIR, clock=None):
        self.audit_dir = audit_dir
        os.makedirs(self.audit_dir, exist_ok=True)
        # clock injectable for deterministic tests; defaults to real UTC time.
        self._clock = clock or (lambda: datetime.now(timezone.utc).isoformat())
        self.records = []

    def _path(self):
        month = self._clock()[:7]  # YYYY-MM
        return os.path.join(self.audit_dir, "%s.jsonl" % month)

    def record(self, agent, target, decision, rationale, output=None, input_ref=None, attempt=1):
        rec = {
            "ts": self._clock(),
            "agent": agent,
            "target": target,
            "input_ref": input_ref,
            "output": output,
            "decision": decision,
            "rationale": rationale,
            "attempt": attempt,
        }
        self.records.append(rec)
        with open(self._path(), "a") as f:
            f.write(json.dumps(rec) + "\n")
        return rec
