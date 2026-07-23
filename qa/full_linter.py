"""
QA Linter — full 11-pass report (SPEC v2.2 section 2.2).

Assembles the mechanical passes (built in linter.py) plus pass 5 (accuracy against
the master metric record) into one report, and declares the LLM/JD passes (6,7,8)
and the CV-only passes (3,11) as explicit, addressable items rather than silent
gaps. The Human Gate consumes this report.

Pass map:
   1 banned words        mechanical   (linter)
   2 em dashes           mechanical   (linter)
   3 verb-opener variety CV-only      (deferred until output type C)
   4 prior-art diff      mechanical   (needs prior sent version)
   5 accuracy-vs-source  mechanical   (here, vs master_metrics.json)
   6 ATS/AI screener     LLM + JD     (agent-fulfilled)
   7 CEO/hiring-mgr lens LLM          (agent-fulfilled)
   8 JD-noun sweep       LLM + JD     (agent-fulfilled)
   9 two-claims          mechanical   (linter)
  10 employer naming     mechanical   (linter)
  11 CV structural       CV-only      (deferred until output type C)
"""

import difflib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from linter import (p_banned, p_em_dash, p_two_claims, p_employer,  # noqa: E402
                    p_length, p_no_url, p_no_congrats)

with open(os.path.join(HERE, "master_metrics.json")) as f:
    MASTER = json.load(f)["metrics"]

PCT_OR_NUM = re.compile(r"\$?\d[\d.,]*\+?%?")


def p_accuracy(msg, master=MASTER, **k):
    """Pass 5: every master-keyword claim in the draft must match the record."""
    low = msg.lower()
    v = []
    for kw, truth in master.items():
        idx = low.find(kw)
        if idx == -1:
            continue
        window = msg[max(0, idx - 25): idx + len(kw) + 25]
        nums = PCT_OR_NUM.findall(window)
        truth_norm = truth.lower().replace(" ", "")
        if nums and not any(truth_norm in n.lower().replace(" ", "") or n.lower() in truth_norm for n in nums):
            v.append("accuracy: '%s' near %s, master record says '%s'" % (kw, nums, truth))
    return v


def p_prior_art(msg, prior=None, **k):
    """Pass 4: flag near-duplication of the last sent version to the same target."""
    if not prior:
        return []
    sim = difflib.SequenceMatcher(None, msg, prior).ratio()
    return ["prior-art: %.0f%% identical to last sent version" % (sim * 100)] if sim > 0.9 else []


def report(draft, profile="connection", contact_name=None, prior=None, jd=None, llm_results=None):
    """Return the 11-pass report. Mechanical passes run now; LLM passes 6/7/8 are
    filled from llm_results when the orchestrating agent provides them (else marked
    llm_pending); CV passes are deferred until output type C provides a structured CV."""
    llm_results = llm_results or {}
    def run(fn, **kw):
        out = fn(draft, contact_name=contact_name, **kw)
        viol = [x for x in out if not x.startswith("WARN")]
        warn = [x for x in out if x.startswith("WARN")]
        return {"status": "fail" if viol else ("warn" if warn else "pass"),
                "items": viol + warn}

    passes = {
        "1_banned": run(p_banned),
        "2_em_dash": run(p_em_dash),
        "3_verb_opener": {"status": "deferred", "items": ["CV-only (output type C not built)"]},
        "4_prior_art": run(p_prior_art, prior=prior),
        "5_accuracy": run(p_accuracy),
        "6_ats_lens": _llm_pass("ATS/AI screener keyword coverage", jd, llm_results.get("6_ats_lens")),
        "7_ceo_lens": _llm_pass("reads as written-for-this-company, not generic", jd, llm_results.get("7_ceo_lens")),
        "8_jd_noun_sweep": _llm_pass("every JD-central noun mapped covered/absent/gap", jd, llm_results.get("8_jd_noun_sweep")),
        "9_two_claims": run(p_two_claims),
        "10_employer": run(p_employer),
        "11_cv_structural": {"status": "deferred", "items": ["CV-only (output type C not built)"]},
    }
    if profile == "connection":
        passes["0_length"] = run(p_length)
        passes["0_no_url"] = run(p_no_url)
        passes["0_no_congrats"] = run(p_no_congrats)

    fails = [k for k, v in passes.items() if v["status"] == "fail"]
    deferred = [k for k, v in passes.items() if v["status"] == "deferred"]
    return {
        "draft_len": len(draft),
        "gate_ready": not fails,           # mechanical+accuracy clean; LLM passes are advisory
        "fails": fails,
        "deferred": deferred,
        "passes": passes,
    }


def _llm_pass(desc, jd, result=None):
    # The seam the orchestrating agent fulfills with an LLM (and the JD where needed).
    # result, when provided, is {"status": "pass|warn|fail", "items": [...]}.
    if result:
        return {"status": result.get("status", "pass"), "items": result.get("items", [])}
    need = " (JD required, none provided)" if jd is None else ""
    return {"status": "llm_pending", "items": ["%s%s" % (desc, need)]}
