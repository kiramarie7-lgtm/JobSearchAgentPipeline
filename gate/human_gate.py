"""
Human Gate (SPEC v2.1 section 5) — the only path to /outputs/.

Assembles the full review bundle for a target (extraction, classification +
reasoning + confidence, draft, the 11-pass Linter report, audit trail) and applies
the human's decision: APPROVE / EDIT / REJECT / OVERRIDE.

  APPROVE  -> draft written to /outputs/<company>.md, Pipeline Status READY
             (the backend invariant: READY iff the /outputs/ file exists).
  EDIT     -> replace the draft text, re-lint, then APPROVE.
  REJECT   -> nothing written, reason logged; Architect may retry.
  OVERRIDE -> change the classification (e.g. SKIP -> APPLY), logged.

Runnable: `python3 gate/human_gate.py <Company> [present|approve|reject] [--edit "..."]`.
present (default) only displays; it never mutates. Live Notion writes remain the
agent's explicit MCP step; this writes the /outputs/ file and stages the tracker row.
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("src", "scout", "qa", "orchestrator", "tests"):
    sys.path.insert(0, os.path.join(ROOT, p))

from classifier import classify          # noqa: E402
from full_linter import report           # noqa: E402
from audit import AuditLog               # noqa: E402
from tracker_backend import LocalBackend  # noqa: E402
from corpus import CORPUS                # noqa: E402

OUTPUTS = os.path.join(ROOT, "outputs")


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


class HumanGate:
    def __init__(self, audit=None, backend=None, outputs_dir=OUTPUTS):
        self.audit = audit or AuditLog(clock=lambda: "2026-06-29T12:00:00+00:00")
        self.backend = backend or LocalBackend()
        self.outputs_dir = outputs_dir
        os.makedirs(self.outputs_dir, exist_ok=True)

    def assemble(self, company, classifier_input, draft, profile, contact_name):
        result = classify(classifier_input)
        rep = report(draft, profile=profile, contact_name=contact_name)
        return {"company": company, "extraction": classifier_input, "classification": result,
                "draft": draft, "profile": profile, "contact_name": contact_name, "linter": rep}

    def present(self, b):
        c = b["classification"]
        print("=" * 72)
        print("HUMAN GATE  ::  %s" % b["company"])
        print("=" * 72)
        print("Classification : %s  (rule %s, confidence %.2f)"
              % (c["classification"], c["rule"], c["confidence"]))
        print("Reasoning      : %s" % c["reason"])
        if c["notes"]:
            print("Notes          : %s" % "; ".join(c["notes"]))
        print("Extraction     : stage=%s headcount=%s domain_fit=%s"
              % (b["extraction"].get("stage"), b["extraction"].get("headcount"), b["extraction"].get("domain_fit")))
        print("-" * 72)
        print("DRAFT (%s, %d chars):\n  %s" % (b["profile"], len(b["draft"]), b["draft"]))
        print("-" * 72)
        lr = b["linter"]
        print("QA LINTER  gate_ready=%s  fails=%s" % (lr["gate_ready"], lr["fails"] or "none"))
        for k in sorted(lr["passes"]):
            v = lr["passes"][k]
            mark = {"pass": "ok", "warn": "warn", "fail": "FAIL", "deferred": "--", "llm_pending": "llm"}[v["status"]]
            extra = ("  " + "; ".join(v["items"])) if v["items"] and v["status"] in ("fail", "warn") else ""
            print("   [%-4s] %s%s" % (mark, k, extra))
        print("-" * 72)
        print("Actions: APPROVE / EDIT / REJECT / OVERRIDE")

    def act(self, b, action, edited=None, override_to=None, reason=None):
        company = b["company"]
        action = action.upper()

        if action == "EDIT" and edited:
            b["draft"] = edited
            b["linter"] = report(edited, profile=b["profile"], contact_name=b["contact_name"])
            self.audit.record("Human Gate", company, decision="edit", rationale="human edited draft")
            action = "APPROVE"

        if action == "OVERRIDE":
            old = b["classification"]["classification"]
            b["classification"]["classification"] = override_to
            self.audit.record("Human Gate", company, decision="override",
                              rationale="%s -> %s: %s" % (old, override_to, reason or "human judgment"))
            return {"company": company, "result": "OVERRIDE", "classification": override_to}

        if action == "REJECT":
            self.audit.record("Human Gate", company, decision="reject", rationale=reason or "human rejected")
            return {"company": company, "result": "REJECT"}

        if action == "APPROVE":
            if not b["linter"]["gate_ready"]:
                self.audit.record("Human Gate", company, decision="approve_blocked",
                                  rationale="QA fails: %s" % b["linter"]["fails"])
                return {"company": company, "result": "BLOCKED", "fails": b["linter"]["fails"]}
            path = os.path.join(self.outputs_dir, _slug(company) + ".md")
            with open(path, "w") as f:
                f.write(b["draft"] + "\n")
            self.backend.stage_write(company, b["classification"]["classification"],
                                     pipeline_status="READY", outputs_path=path)
            self.audit.record("Human Gate", company, decision="approve",
                              rationale="moved to /outputs/, READY", output={"outputs": os.path.relpath(path, ROOT)})
            return {"company": company, "result": "APPROVED", "outputs": os.path.relpath(path, ROOT)}

        return {"company": company, "result": "NOOP"}


def _load_target(company):
    drafts = {d["company"]: d for d in json.load(open(os.path.join(ROOT, "architect", "drafts.json")))}
    ci = {e["company"]: e for e in CORPUS}
    if company not in drafts or company not in ci:
        sys.exit("No draft+extraction for %r. Available: %s" % (company, ", ".join(sorted(drafts))))
    return ci[company], drafts[company]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("company")
    ap.add_argument("action", nargs="?", default="present")
    ap.add_argument("--edit")
    ap.add_argument("--override")
    ap.add_argument("--reason")
    a = ap.parse_args()

    ci, d = _load_target(a.company)
    gate = HumanGate()
    b = gate.assemble(a.company, ci, d["text"], "connection", d["contact_name"])
    gate.present(b)
    if a.action.lower() != "present":
        res = gate.act(b, a.action, edited=a.edit, override_to=a.override, reason=a.reason)
        print("\nDECISION ->", res)
        if res.get("result") == "APPROVED":
            gate.backend.flush()


if __name__ == "__main__":
    main()
