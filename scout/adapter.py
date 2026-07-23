"""
Adapter: Job Scout output  ->  Skip-Rule Classifier input.

Two jobs:
  1. Enforce the permitted-source guard. Any provenance source_url pointing at an
     individual LinkedIn profile (linkedin.com/in/...) rejects the record. The
     LinkedIn *company* page is allowed; individual profile scraping is forbidden.
  2. Translate the Scout schema (with literal "Unknown" sentinels) into the flat
     field set the classifier consumes, mapping every Unknown to None so the
     classifier's own Unknown-handling (Tier-0 HOLD, FLAG, etc.) takes over.
"""

import re

LINKEDIN_PROFILE = re.compile(r"linkedin\.com/in/", re.IGNORECASE)


class ForbiddenSourceError(Exception):
    pass


def _u(v):
    """Unknown sentinel -> None. Passes through everything else."""
    if v == "Unknown":
        return None
    return v


def guard(scout):
    """Raise if any provenance entry scraped an individual LinkedIn profile."""
    for p in scout.get("provenance", []):
        if LINKEDIN_PROFILE.search(p.get("source_url", "")):
            raise ForbiddenSourceError(
                "LinkedIn profile scrape in provenance: %s (field=%s)"
                % (p.get("source_url"), p.get("field"))
            )


def to_classifier_input(scout):
    guard(scout)

    contact = scout.get("contact", {})
    funding = scout.get("funding", {})
    comp = scout.get("comp", {})
    req = scout.get("requirements", {})

    # buyer_identified: a named, reachable buyer -> True; explicitly unreachable
    # with no name -> False; otherwise unknown -> None.
    name = _u(contact.get("name"))
    reachable = _u(contact.get("reachable"))
    if reachable is True and name:
        buyer_identified = True
    elif reachable is False:
        buyer_identified = False
    else:
        buyer_identified = None

    # founder_background: [] (checked, clean) and None (Unknown -> Tier-0 HOLD) are
    # distinct and must be preserved exactly.
    fb = scout.get("founder_background", [])
    founder_background = None if fb == "Unknown" else fb

    yrs = _u(req.get("years_required"))

    out = {
        "company": scout.get("company"),
        "stage": _u(scout.get("stage")),
        "headcount": _u(scout.get("headcount")),
        "domain_fit": _u(scout.get("domain_fit")),
        "founder_background": founder_background,
        "founding_title": _u(scout.get("founding_signal")),
        "buyer_identified": buyer_identified,
        "buyer_seniority": _u(contact.get("seniority")),
        "frontier_ai_lab": _u(funding.get("frontier_ai_lab")),
        "last_round_usd": _u(funding.get("last_round_usd")),
        "valuation_usd": _u(funding.get("valuation_usd")),
        "strong_backing": _u(funding.get("strong_backing")),
        "comp_base_min": _u(comp.get("base_min")),
        "comp_base_max": _u(comp.get("base_max")),
        "comp_ote_only": _u(comp.get("ote_only")),
        "years_required": yrs,
        "jd_junior_language": _u(req.get("junior_language")),
        "requires_mbb": _u(req.get("requires_mbb")),
        "requires_top20": _u(req.get("requires_top20")),
        "requires_named_cert": _u(req.get("requires_named_cert")),
        "healthcare_specific": _u(req.get("healthcare_specific")),
        "dtc_consumer_health": _u(req.get("dtc_consumer_health")),
        "technical_bar": _u(req.get("technical_bar")),
        # not_interceptable / domain_match / wrong_timing are positional judgments
        # Scout may surface in future; absent -> classifier defaults handle them.
    }
    return out
