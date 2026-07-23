"""
QA Linter — connection-request profile (the deterministic passes).

This is the mechanical core later extended to the full 11-pass Linter. For a
connection request (Outreach Architect output type A) it runs the passes that need
no LLM. Each pass returns a list of violation strings; check() aggregates.

Locked rules (from the outreach spec):
  - under 300 characters total
  - banned words list
  - no em dashes anywhere
  - the current employer is referred to by descriptor only ("consumer AI company" /
    "consumer edtech company"), never named, never "AI-native"
  - two-claims rule: "generative AI in production" and "agentic/multi-agent" are
    never fused into "AI agents in production"
  - no portfolio URL
  - no "congratulations on the raise" opener
"""

import json
import os
import re

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")

with open(os.path.join(CONFIG_DIR, "banned_words.json")) as f:
    BANNED = [w.lower() for w in json.load(f)["banned_words"]]

CHAR_LIMIT = 300  # "under 300" -> length must be < 300

APPROVED_DESCRIPTORS = ["consumer ai company", "consumer edtech company", "consumer company"]
# The literal employer name to forbid is configured privately; this placeholder
# stands in on the public branch so the guard mechanism is visible without naming it.
FORBIDDEN_NAME = "acme-co"
FORBIDDEN_TERMS = ["ai-native"]

# Fused two-claims phrasings (generative + agentic collapsed).
TWO_CLAIMS_FUSIONS = [
    "ai agents in production", "ai agent in production", "production ai agents",
    "agentic ai in production", "agents in production",
]

EM_DASH = "—"
EN_DASH = "–"
# Real links only: a scheme, www., or a domain followed by a path. The bare word
# "portfolio" is NOT a URL (a follow-up DM offers to share a portfolio).
URL_RE = re.compile(r"https?://|www\.\w|\b[\w-]+\.(?:com|ai|io|co)/", re.IGNORECASE)


def p_length(msg, **k):
    n = len(msg)
    return [] if n < CHAR_LIMIT else ["length %d >= %d (not under limit)" % (n, CHAR_LIMIT)]


def p_banned(msg, **k):
    low = msg.lower()
    return ["banned word: '%s'" % w for w in BANNED if re.search(r"\b%s\b" % re.escape(w), low)]


def p_em_dash(msg, **k):
    v = []
    if EM_DASH in msg:
        v.append("em dash present")
    if EN_DASH in msg:
        v.append("en dash present")
    if "--" in msg:
        v.append("double-hyphen (dash surrogate)")
    return v


def p_employer(msg, **k):
    low = msg.lower()
    v = []
    if FORBIDDEN_NAME in low:
        v.append("names the employer (literal company name)")
    for t in FORBIDDEN_TERMS:
        if t in low:
            v.append("forbidden term: '%s'" % t)
    # Not requiring the descriptor: a message that never references the employer
    # (e.g. leading with the prospect's thesis) is fine. Only flag as a WARN so the
    # omission is visible without failing the draft.
    if not any(d in low for d in APPROVED_DESCRIPTORS):
        v.append("WARN no employer descriptor (ok if employer not referenced)")
    # Soft: flag the non-standard "consumer company" so drift is visible.
    if "consumer company" in low and "consumer ai company" not in low and "consumer edtech company" not in low:
        v.append("WARN non-standard descriptor 'consumer company' (rule says AI/edtech)")
    return v


def p_two_claims(msg, **k):
    low = msg.lower()
    return ["two-claims fusion: '%s'" % f for f in TWO_CLAIMS_FUSIONS if f in low]


def p_no_url(msg, **k):
    return ["portfolio/URL present"] if URL_RE.search(msg) else []


def p_no_congrats(msg, **k):
    return ["congratulations opener"] if "congrat" in msg.lower() else []


def p_structure(msg, contact_name=None, **k):
    v = []
    if contact_name and "hi %s," % contact_name.lower() not in msg.lower()[:40] \
            and "%s," % contact_name.lower() not in msg.lower()[:40]:
        v.append("does not address '%s,' up top" % contact_name)
    if "connect" not in msg.lower():
        v.append("no 'connect' close")
    return v


def p_portfolio_offer(msg, **k):
    """Type B should offer the portfolio (no URL). Warn if neither offered nor a URL."""
    if "portfolio" not in msg.lower():
        return ["WARN no portfolio offer (Type B ends on an offer to share)"]
    return []


# Profile -> ordered passes. Connection request = output type A; dm = output type B.
PROFILES = {
    "connection": [
        ("length", p_length), ("banned", p_banned), ("em_dash", p_em_dash),
        ("employer", p_employer), ("two_claims", p_two_claims),
        ("no_url", p_no_url), ("no_congrats", p_no_congrats), ("structure", p_structure),
    ],
    "dm": [
        ("banned", p_banned), ("em_dash", p_em_dash),
        ("employer", p_employer), ("two_claims", p_two_claims),
        ("no_url", p_no_url), ("no_congrats", p_no_congrats),
        ("portfolio_offer", p_portfolio_offer),
    ],
}


def check(msg, contact_name=None, profile="connection"):
    violations = {}
    warnings = {}
    for name, fn in PROFILES[profile]:
        for item in fn(msg, contact_name=contact_name):
            (warnings if item.startswith("WARN") else violations).setdefault(name, []).append(item)
    return {
        "length": len(msg),
        "pass": not violations,
        "violations": violations,
        "warnings": warnings,
        "profile": profile,
    }
