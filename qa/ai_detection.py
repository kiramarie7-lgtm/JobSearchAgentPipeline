"""
AI-detection gate with bounded retry (SPEC v2.2 section 2.4).

The control flow is the deliverable: generate -> score -> if over threshold, rewrite
(up to max_rewrites times) -> if still over, ESCALATE to the Human Gate with the
score and flagged spans (never an infinite loop). The scorer is a transparent
stylometric heuristic stand-in, clearly labeled; swap a real detector via
config/ai_detection.json without touching the control flow.
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(os.path.dirname(HERE), "config", "ai_detection.json")) as f:
    CFG = json.load(f)

THRESHOLD = CFG["threshold"]
MAX_REWRITES = CFG["max_rewrites"]

# Heuristic tells (stand-in). Higher score = more AI-like.
CLICHES = ["delve", "moreover", "furthermore", "in today's", "fast-paced",
           "dynamic", "tapestry", "underscore", "navigate the", "it's worth noting",
           "as a seasoned", "proven track record", "results-driven"]


def heuristic_score(text):
    """Return (score 0..1, flagged_spans)."""
    spans = []
    low = text.lower()
    score = 0.0
    # em/en dashes (also a hard rule) read as machine-polished
    dashes = text.count("—") + text.count("–")
    if dashes:
        score += min(0.3, 0.1 * dashes); spans.append("%d em/en dashes" % dashes)
    # cliche density
    hits = [c for c in CLICHES if c in low]
    if hits:
        score += min(0.4, 0.13 * len(hits)); spans.append("cliches: %s" % ", ".join(hits))
    # sentence-length uniformity (low variance reads synthetic)
    sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if len(sents) >= 4:
        lens = [len(s.split()) for s in sents]
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        if var < 6:
            score += 0.25; spans.append("uniform sentence length (var %.1f)" % var)
    return min(1.0, score), spans


def score(text):
    if CFG["detector"] == "heuristic":
        return heuristic_score(text)
    raise NotImplementedError("Wire a real detector for CFG['detector']=%r" % CFG["detector"])


def gate(generate_fn, render_fn=lambda x: x):
    """generate_fn(attempt) -> draft. Returns a result dict; escalates after the
    bounded number of rewrites rather than looping."""
    history = []
    for attempt in range(1, MAX_REWRITES + 2):  # first try + MAX_REWRITES rewrites
        draft = generate_fn(attempt)
        s, spans = score(render_fn(draft))
        history.append({"attempt": attempt, "score": round(s, 3), "spans": spans})
        if s < THRESHOLD:
            return {"ok": True, "attempt": attempt, "score": round(s, 3),
                    "draft": draft, "history": history}
    return {"ok": False, "escalate": True, "score": history[-1]["score"],
            "spans": history[-1]["spans"], "draft": draft, "history": history,
            "reason": "AI-detection score %.2f >= %.2f after %d rewrites; escalating to Human Gate"
                      % (history[-1]["score"], THRESHOLD, MAX_REWRITES)}
