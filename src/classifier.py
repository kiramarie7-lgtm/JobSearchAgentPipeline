"""
Skip-Rule Classifier — tiered model (SPEC v2.1 section 1).

Takes a Job-Scout-style structured record and returns a classification verdict.
This module is the RULE ENGINE only. It assumes extraction (Job Scout) has
already populated the fields. Unknown inputs are represented as None, not guessed.

Verdict precedence (highest wins):
    HOLD > hard SKIP > soft SKIP > WATCH > FLAG > APPLY

A determinative rule that fires with confidence < threshold is DEGRADED to FLAG
(we cannot confidently assert the skip), per SPEC v2.1 section 1.3.
"""

import json
import os

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")


def _load(name):
    with open(os.path.join(CONFIG_DIR, name)) as f:
        return json.load(f)


THRESHOLDS = _load("classifier_thresholds.json")
TIER1 = _load("tier1_allowlist.json")

COMP_FLOOR = THRESHOLDS["comp_floor_base_usd"]
LARGE_HC = THRESHOLDS["large_headcount_threshold"]
HARD_CEILING = THRESHOLDS["hard_ceiling_headcount"]
CONF_T = THRESHOLDS["confidence_threshold"]
SERIES_C_PLUS = set(THRESHOLDS["series_c_or_later_stages"])
INTERCEPTABLE = set(THRESHOLDS["interceptable_seniorities"])

# Verdict precedence ranks.
RANK = {"APPLY": 1, "FLAG": 2, "WATCH": 3, "SKIP_SOFT": 4, "SKIP_HARD": 5, "HOLD": 6}

ETHICS_FLAGS = {
    "defense contractor", "surveillance",
    "ice", "ice-adjacent", "military intelligence", "weapons",
}

JUNIOR_LANGUAGE = {"assist", "support", "coordinate"}


# ---------------------------------------------------------------------------
# Tier-1 detection (SPEC v2.1 section 1.5)
# ---------------------------------------------------------------------------
def tier1_status(e):
    """Return 'allowlist', 'numeric', or None."""
    if e.get("company") in TIER1["allowlist"]:
        return "allowlist"
    nf = TIER1["numeric_fallback"]
    role_non_junior = not _is_junior(e)
    if nf.get("requires_non_junior_role") and not role_non_junior:
        return None
    # Tier-1 auto-detect is frontier-lab ONLY. Valuation/round-size were removed
    # (e2e on Cedar AI proved they exempt every unicorn from the headcount cap).
    if e.get("frontier_ai_lab"):
        return "numeric"
    return None


def _is_junior(e):
    yr = e.get("years_required")  # dict {"min","max"} or None
    if isinstance(yr, dict) and yr.get("max") is not None and yr["max"] <= 4:
        return True
    text = (e.get("jd_text") or "").lower()
    if any(w in text for w in JUNIOR_LANGUAGE):
        return True
    return bool(e.get("jd_junior_language"))


def _signal(verdict, reason, rule, e, conf_key=None):
    """Build a signal, degrading a low-confidence determinative SKIP to FLAG."""
    conf = 1.0
    if conf_key:
        conf = (e.get("rule_confidence") or {}).get(conf_key, 1.0)
    if verdict in ("SKIP_HARD", "SKIP_SOFT", "WATCH") and conf < CONF_T:
        return {
            "verdict": "FLAG",
            "reason": "Low confidence on rule: " + reason,
            "rule": rule,
            "confidence": conf,
            "degraded_from": verdict,
        }
    return {"verdict": verdict, "reason": reason, "rule": rule, "confidence": conf}


# ---------------------------------------------------------------------------
# Tier 0 — gate-input check
# ---------------------------------------------------------------------------
def tier0(e):
    # founder_background None = could not be established from permitted sources.
    if e.get("founder_background") is None:
        return [_signal("HOLD", "Ethics input unavailable", "T0-ethics-input", e)]
    return []


# ---------------------------------------------------------------------------
# Tier 1 — HARD rules
# ---------------------------------------------------------------------------
def tier1_rules(e):
    out = []
    t1 = tier1_status(e)

    # Rule 1: Ethics (no Tier-1 exemption, no exceptions).
    bg = [b.lower() for b in (e.get("founder_background") or [])]
    if any(any(flag in entry for flag in ETHICS_FLAGS) for entry in bg):
        out.append(_signal("SKIP_HARD", "Ethics violation", "R1-ethics", e, "ethics"))

    # Rule 2: Junior scope. Exception: Tier-1 target.
    if _is_junior(e) and not t1:
        out.append(_signal("SKIP_HARD", "Junior scope", "R2-junior", e, "junior"))

    # Rule 3: MBB / gate requirement. No Tier-1 exemption.
    if e.get("requires_mbb") or e.get("requires_top20") or e.get("requires_named_cert"):
        out.append(_signal("SKIP_HARD", "MBB/gate requirement", "R3-gate", e, "gate"))

    # Rule 4: Hard headcount ceiling. Only true enterprises auto-skip; the soft
    # "large" band is handled by the scale assessment in Tier 2. Exceptions:
    # founding/first-hire signal, Tier-1 target.
    hc = e.get("headcount")
    if hc is not None and hc > HARD_CEILING and not e.get("founding_title") and not t1:
        out.append(_signal("SKIP_HARD", "Over headcount cap", "R4-headcount", e, "headcount"))

    return out, t1


# ---------------------------------------------------------------------------
# Tier 2 — SOFT rules
# ---------------------------------------------------------------------------
def tier2_rules(e):
    out = []

    # Rule 5: Comp floor.
    cmin = e.get("comp_base_min")
    cmax = e.get("comp_base_max")
    if not e.get("comp_ote_only"):
        if cmax is not None and cmax < COMP_FLOOR:
            out.append(_signal("SKIP_SOFT", "Below comp floor", "R5-comp", e, "comp"))
        # straddle (cmin < floor <= cmax): no skip, recorded by caller as note.

    # Rule 6: Healthcare domain. DTC consumer-health is treated as domain-agnostic
    # CX (Calmwell model) and does NOT fire -> allows APPLY. Validation run #1
    # showed the human applies directly to DTC consumer-health; FLAG was too cautious.
    if e.get("healthcare_specific") and not e.get("dtc_consumer_health"):
        out.append(_signal("SKIP_SOFT", "Healthcare domain", "R6-healthcare", e, "healthcare"))

    # Rule 7: Technical bar -> FLAG (not SKIP). Validation run #1 showed the human
    # treats a technical bar as a low-confidence human-review trigger, not a skip.
    if e.get("technical_bar"):
        out.append(_signal("FLAG", "Technical bar", "R7-technical", e))

    # Rule 8: Scale & interceptability (replaces the hard 200 cap; see config
    # _scale_model and VALIDATION_v3). Decisions from validation run #2:
    #   large + reachable buyer (HM or above) or founding-signal -> APPLY
    #   large/any + explicitly not interceptable or no reachable buyer -> SKIP
    #   large + interceptability unclear -> FLAG (route to human gate)
    hc = e.get("headcount")
    large = (hc is not None and hc > LARGE_HC) or (e.get("stage") in SERIES_C_PLUS)
    interceptable = bool(e.get("buyer_identified")) and e.get("buyer_seniority") in INTERCEPTABLE

    # An explicit "not interceptable" signal (PE-installed CEO, no founder access)
    # skips regardless of size.
    if e.get("not_interceptable") and not interceptable:
        out.append(_signal("SKIP_SOFT", "Too big for intercept", "R8-toobig", e, "toobig"))
    elif large and not e.get("founding_title") and not interceptable:
        if e.get("buyer_identified") is False:
            out.append(_signal("SKIP_SOFT", "Too big for intercept", "R8-toobig", e, "toobig"))
        else:
            out.append(_signal("FLAG", "Too big for intercept (review)", "R8-toobig", e))

    # Rule 11 (NEW, validation run #1): Domain fit. A role whose domain falls
    # outside Kira's transferable clusters and is not domain-agnostic ops =
    # SKIP (Wrong domain). This closes the orphan-reason gap: "Wrong domain" was
    # in the reason enum with no rule to generate it, yet it is the human's most
    # common skip reason. Listed last so comp/healthcare reasons win the tie-break
    # when both apply (matches how the human orders Pike Labs/Verge AI reasons).
    # NOTE: domain_fit is itself a semantic judgment (Job Scout / LLM territory);
    # this rule's accuracy depends on that upstream classification being right.
    if e.get("domain_fit") == "wrong":
        out.append(_signal("SKIP_SOFT", "Wrong domain", "R11-domain", e, "domain"))

    return out


# ---------------------------------------------------------------------------
# Tier 3 — POSITIONAL rules (WATCH / FLAG)
# ---------------------------------------------------------------------------
def tier3_rules(e):
    out = []

    # Rule 10: Domain match + wrong timing -> WATCH (evaluated before rule 9
    # so that, on a tie, WATCH precedence already dominates FLAG).
    if e.get("domain_match") and e.get("wrong_timing"):
        sig = _signal("WATCH", "Wrong timing", "R10-watch", e)
        if not e.get("revisit_trigger"):
            sig["reason"] += " (MISSING revisit trigger)"
            sig["missing_revisit_trigger"] = True
        out.append(sig)

    # Rule 9: Can't identify buyer -> FLAG.
    if e.get("buyer_identified") is False:
        out.append(_signal("FLAG", "Can't identify buyer", "R9-buyer", e))

    return out


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def classify(e):
    notes = []
    t1 = tier1_status(e)
    if t1 == "numeric":
        notes.append("Tier-1 (auto-detected, confirm at gate)")

    # Tier 0 is absolute.
    sigs = tier0(e)
    if sigs:
        return _result(sigs, notes, e)

    t1_sigs, _ = tier1_rules(e)
    if any(s["verdict"] == "SKIP_HARD" for s in t1_sigs):
        return _result(t1_sigs, notes, e)

    t2_sigs = tier2_rules(e)
    # Soft-skip note for comp straddle.
    cmin, cmax = e.get("comp_base_min"), e.get("comp_base_max")
    if cmin is not None and cmax is not None and cmin < COMP_FLOOR <= cmax:
        notes.append("Comp range straddles floor")
    if any(s["verdict"] == "SKIP_SOFT" for s in t2_sigs):
        # HOLD = blocking review, any trigger (validation run #2 decision). A SOFT
        # disqualifier on a strongly-backed or strong-domain-match target is
        # borderline: escalate SKIP -> HOLD so a human affirmatively clears it,
        # rather than silently auto-dropping a possibly-great target. Hard
        # disqualifiers (ethics, junior, MBB, hard ceiling) already returned above
        # and are never escalated.
        if e.get("strong_backing") or e.get("domain_match"):
            hold = {"verdict": "HOLD", "rule": "HOLD-borderline", "confidence": 1.0,
                    "reason": "Borderline: blocking review (soft disqualifier + strong signal)"}
            return _result(t1_sigs + t2_sigs + [hold], notes, e)
        return _result(t1_sigs + t2_sigs, notes, e)

    t3_sigs = tier3_rules(e)

    all_sigs = t1_sigs + t2_sigs + t3_sigs
    if not all_sigs:
        return _result([{"verdict": "APPLY", "reason": "Passes all filters", "rule": "DEFAULT", "confidence": 1.0}], notes, e)
    return _result(all_sigs, notes, e)


def _result(sigs, notes, e):
    # Pick highest-precedence signal; tie-break by list order (tier/rule order).
    winner = max(range(len(sigs)), key=lambda i: (RANK[sigs[i]["verdict"]], -i))
    winner = sigs[winner]
    # Normalize SKIP_HARD/SKIP_SOFT to public "SKIP".
    public_verdict = "SKIP" if winner["verdict"].startswith("SKIP") else winner["verdict"]
    return {
        "company": e.get("company"),
        "classification": public_verdict,
        "reason": winner["reason"],
        "rule": winner["rule"],
        "confidence": winner.get("confidence", 1.0),
        "work_clusters": e.get("work_clusters", []),
        "notes": notes,
        "all_signals": [
            {"verdict": s["verdict"], "rule": s["rule"], "reason": s["reason"]}
            for s in sigs if s["verdict"] != "APPLY"
        ],
    }


if __name__ == "__main__":
    import sys
    rec = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else json.load(sys.stdin)
    print(json.dumps(classify(rec), indent=2))
