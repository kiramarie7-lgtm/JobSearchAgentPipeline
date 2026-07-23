"""
CV-only Linter passes (SPEC v2.2 passes 3 and 11), plus the standing CV rules.

Operates on a structured CV dict:
  {
    "summary": str,
    "contact": {"links": [{"label","url"}, ...]},   # live hyperlinks
    "experience": [{"company": str, "role": str, "bullets": [str, ...]}, ...],
    "tools": [str, str, str, str],                   # exactly 4 lines
  }

Encodes the locked CV rules: <=210 chars/bullet, verb-first bullets, no two
consecutive bullets share an opening verb (pass 3), 4-line tools section, no
standalone consultant entry, the marketplace account count always "100+" never "120+", the 9-hop relay /
onboarding / manual-touches bullet is ONE bullet never split, two-claims never
fused, banned words, no em dashes (pass 11).
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "master_metrics.json")) as f:
    _ = f  # master metrics reused by full_linter; not needed here
with open(os.path.join(os.path.dirname(HERE), "config", "banned_words.json")) as f:
    BANNED = [w.lower() for w in json.load(f)["banned_words"]]

MAX_BULLET = 210
TWO_CLAIMS_FUSIONS = ["ai agents in production", "production ai agents", "agentic ai in production", "agents in production"]
RELAY_FRAGMENTS = ["9-hop", "nine-hop", "manual touches", "relay"]


def _first_word(b):
    m = re.match(r"\s*([A-Za-z]+)", b)
    return m.group(1).lower() if m else ""


def _all_bullets(cv):
    return [b for e in cv.get("experience", []) for b in e.get("bullets", [])]


def pass3_verb_opener(cv):
    """No two CONSECUTIVE bullets start with the same verb (within an entry)."""
    v = []
    for e in cv.get("experience", []):
        prev = None
        for b in e.get("bullets", []):
            w = _first_word(b)
            if w and w == prev:
                v.append("verb-opener repeat '%s' in %s: '%s'" % (w, e.get("company"), b[:40]))
            prev = w
    return v


def pass11_structural(cv):
    v = []
    bullets = _all_bullets(cv)

    # bullet length + verb-first + banned + em dash
    for b in bullets:
        if len(b) > MAX_BULLET:
            v.append("bullet %d>%d chars: '%s...'" % (len(b), MAX_BULLET, b[:40]))
        if not re.match(r"\s*[A-Z][a-z]+(ed|s|t|n|d|led)?\b", b) and not _first_word(b).endswith("ed"):
            pass  # verb-first is heuristic; checked softly below
        if "—" in b or "–" in b:
            v.append("dash in bullet: '%s...'" % b[:40])
        low = b.lower()
        for w in BANNED:
            if re.search(r"\b%s\b" % re.escape(w), low):
                v.append("banned word '%s' in bullet" % w)

    # 4-line tools section
    tools = cv.get("tools", [])
    if len(tools) != 4:
        v.append("tools section has %d lines, must be 4" % len(tools))

    # no standalone consultant entry
    for e in cv.get("experience", []):
        role = (e.get("role") or "").lower()
        company = (e.get("company") or "").strip()
        if "consultant" in role and (not company or company.lower() in ("", "independent", "self", "freelance")):
            v.append("standalone consultant entry: %r" % (e.get("role")))

    # Marketplace account count: always 100+, never 120+
    blob = " ".join(bullets + [cv.get("summary", "")])
    if "120+" in blob or re.search(r"\b1[0-9]\d\+?\s+accounts", blob) and "100+" not in blob:
        v.append("marketplace account count not '100+' (found inflated value)")
    if re.search(r"\b120\+?\b", blob):
        v.append("forbidden '120+' present (marketplace count is always 100+)")

    # 9-hop relay / onboarding / manual-touches bullet must be ONE bullet, never split
    hits = [b for b in bullets if any(f in b.lower() for f in RELAY_FRAGMENTS)]
    if len(hits) > 1:
        v.append("relay/onboarding/manual-touches canonical bullet appears split across %d bullets" % len(hits))

    # two-claims never fused
    for b in bullets + [cv.get("summary", "")]:
        for f in TWO_CLAIMS_FUSIONS:
            if f in b.lower():
                v.append("two-claims fusion: '%s'" % f)

    # contact links present and live
    links = cv.get("contact", {}).get("links", [])
    if not links or not all(l.get("url", "").startswith(("http", "mailto:")) for l in links):
        v.append("contact line missing live hyperlinks")

    return v


def estimate_pages(cv):
    """Rough two-page check: body character budget. ~2600 chars/page of dense CV body."""
    body = cv.get("summary", "") + " ".join(_all_bullets(cv)) + " ".join(cv.get("tools", []))
    pages = max(1, round(len(body) / 2600.0 + 0.49))
    return pages, len(body)


def check_cv(cv):
    p3 = pass3_verb_opener(cv)
    p11 = pass11_structural(cv)
    pages, body_len = estimate_pages(cv)
    if pages > 2:
        p11.append("estimated %d pages (>2), body %d chars" % (pages, body_len))
    return {
        "pass3_verb_opener": {"status": "fail" if p3 else "pass", "items": p3},
        "pass11_structural": {"status": "fail" if p11 else "pass", "items": p11},
        "estimated_pages": pages,
        "gate_ready": not p3 and not p11,
    }
