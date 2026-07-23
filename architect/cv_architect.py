"""
CV Architect (output type C). Assembles a structured CV from the verified bullet
library per the locked rules, then it is linted (cv_linter passes 3/11 + the
mechanical content passes), AI-detection-gated, and rendered to .docx.

It SELECTS and ORDERS; it never writes new claims. Content comes only from
bullet_library.json. With the seed library this proves the pipeline; with the real
master library it produces a real CV.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "qa"))

from cv_linter import check_cv          # noqa: E402
from cv_docx import render              # noqa: E402
import ai_detection                     # noqa: E402

with open(os.path.join(HERE, "bullet_library.json")) as f:
    LIB = json.load(f)


def assemble(company, jd_clusters=("A",)):
    """Build the structured CV. Canonical blocks in fixed order (atomic), plus the
    free bullets matching the target's clusters. Rules enforced structurally."""
    rules = LIB["rules"]
    order = rules["block_order"]
    experience = []
    for key in order:
        b = LIB["canonical_blocks"][key]
        experience.append({"company": b["company"], "role": b["role"], "bullets": list(b["bullets"])})

    # Append cluster-matched free bullets to the most relevant (first) entry.
    extra = [fb["text"] for fb in LIB.get("free_bullets", []) if set(fb["clusters"]) & set(jd_clusters)]
    if extra and experience:
        # attach to the customer-facing block if cluster B, else the lead block
        target = experience[1] if "B" in jd_clusters and len(experience) > 1 else experience[0]
        target["bullets"].extend(extra)

    cv = {
        "summary": LIB["summary"],
        "contact": LIB["contact"],
        "experience": experience,
        "tools": LIB["tools"][:rules["tools_lines"]],
    }
    return cv


def build(company, jd_clusters=("A",)):
    """Full type-C path: assemble -> lint -> AI-detect (bounded) -> render docx."""
    def gen(attempt):
        return assemble(company, jd_clusters)

    lint = check_cv(assemble(company, jd_clusters))
    detect = ai_detection.gate(gen, render_fn=_render_text)
    result = {"company": company, "seed": LIB.get("seed", False), "lint": lint, "ai_detection": {
        "ok": detect["ok"], "score": detect["score"], "escalate": detect.get("escalate", False)}}

    if lint["gate_ready"] and detect["ok"]:
        path = render(assemble(company, jd_clusters), company)
        result["docx"] = os.path.relpath(path, ROOT)
    else:
        result["docx"] = None
        result["blocked_on"] = (["linter"] if not lint["gate_ready"] else []) + \
                               (["ai_detection"] if not detect["ok"] else [])
    return result


def _render_text(cv):
    return cv["summary"] + " " + " ".join(b for e in cv["experience"] for b in e["bullets"])


if __name__ == "__main__":
    company = sys.argv[1] if len(sys.argv) > 1 else "Northwind AI"
    print(json.dumps(build(company), indent=2))
