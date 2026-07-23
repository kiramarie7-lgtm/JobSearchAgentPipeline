"""
Representative DEMO corpus for the Skip-Rule Classifier (public branch).

This is a synthetic, anonymized sample — company names are fictional and carry no
real tracker data, comp figures, or contacts. It is sized to exercise every
classification path (APPLY, SKIP, FLAG, WATCH, HOLD) and every major rule, so the
classifier and its confusion matrix run live on the public branch.

The production validation reported in the spec/validation docs ran against the full
73-row human-labeled tracker (95% agreement, APPLY recall 36/36); that real tracker
data is private and is not included here. Each row below is hand-built so the human
label equals the engine verdict, demonstrating the rule it is named for.
"""

CORPUS = [
    # --- APPLY -------------------------------------------------------------
    {"company": "Northwind AI", "human": "APPLY",  # the demo_pipeline target
     "stage": "Series A", "headcount": 28, "buyer_identified": True, "buyer_seniority": "founder", "domain_fit": "good"},
    {"company": "NorthStar AI", "human": "APPLY",
     "stage": "Series A", "headcount": 25, "domain_fit": "good"},
    {"company": "Harbor Systems", "human": "APPLY",  # founding-signal overrides the hard headcount ceiling
     "stage": "Late Stage", "headcount": 1200, "founding_title": True, "domain_fit": "good"},
    {"company": "Tidal Commerce", "human": "APPLY",  # large but a reachable buyer is identified
     "stage": "Series C+", "headcount": 200, "buyer_identified": True, "buyer_seniority": "vp", "domain_fit": "good"},
    {"company": "Quill", "human": "APPLY",           # clean (non-adverse) founder background
     "stage": "Seed", "headcount": 12, "founder_background": ["fintech", "big-tech"], "domain_fit": "good"},

    # --- SKIP (hard) -------------------------------------------------------
    {"company": "Cobalt Labs", "human": "SKIP",      # junior scope
     "years_required": {"min": 1, "max": 2}, "jd_text": "BDR/SDR outbound sales", "domain_fit": "weak"},
    {"company": "Vector Foundry", "human": "SKIP",   # ethics (no Tier-1 exemption)
     "stage": "Seed", "headcount": 15, "founder_background": ["defense contractor"], "domain_fit": "good"},
    {"company": "Lumen Works", "human": "SKIP",      # MBB / gate requirement
     "stage": "Late Stage", "headcount": 500, "requires_mbb": True, "domain_fit": "good"},
    {"company": "Cedar AI", "human": "SKIP",         # over the hard headcount ceiling
     "stage": "Late Stage", "headcount": 13000, "domain_fit": "weak"},

    # --- SKIP (soft) -------------------------------------------------------
    {"company": "Meridian Health", "human": "SKIP",  # healthcare-specific domain
     "stage": "Series A", "headcount": 40, "healthcare_specific": True, "domain_fit": "wrong"},
    {"company": "Pike Labs", "human": "SKIP",        # wrong domain
     "stage": "Series A", "domain_fit": "wrong"},
    {"company": "Slate", "human": "SKIP",            # too big to intercept, no reachable buyer
     "stage": "Series C+", "headcount": 300, "buyer_identified": False, "domain_fit": "good"},

    # --- FLAG --------------------------------------------------------------
    {"company": "Vantage Robotics", "human": "FLAG", # technical bar -> human review
     "stage": "Seed", "headcount": 30, "technical_bar": True, "domain_fit": "good"},
    {"company": "Aperture", "human": "FLAG",         # can't identify a buyer
     "stage": "Unknown", "buyer_identified": False, "domain_fit": "good"},

    # --- WATCH -------------------------------------------------------------
    {"company": "Orchard", "human": "WATCH",         # domain match + wrong timing, with revisit trigger
     "stage": "Pre-seed", "headcount": 9, "domain_match": True, "wrong_timing": True,
     "revisit_trigger": "revisit when an ops role opens", "domain_fit": "good"},

    # --- HOLD --------------------------------------------------------------
    {"company": "Beacon AI", "human": "HOLD",        # soft disqualifier + strong backing -> blocking review
     "stage": "Series C+", "headcount": 200, "healthcare_specific": True, "strong_backing": True, "domain_fit": "weak"},
]

# Scout-found-no-adverse-signal default, so Tier-0 doesn't HOLD every row.
for _e in CORPUS:
    _e.setdefault("founder_background", [])
