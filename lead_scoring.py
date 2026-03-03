"""
Lead scoring + disqualification rules (ICP) for AdBlume outreach.

Centralizing this logic prevents drift between the various entrypoints
(`scraper/main.py`, `scraper/search_by_city.py`, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Optional


LUXURY_BRANDS = [
    "cartier",
    "rolex",
    "tiffany",
    "bulgari",
    "bvlgari",
    "van cleef",
    "chopard",
    "piaget",
    "omega",
    "breitling",
    "patek philippe",
    "audemars piguet",
    "richard mille",
    "hublot",
    "tag heuer",
    "iwc",
    "jaeger-lecoultre",
    "panerai",
    "vacheron constantin",
    "david yurman",
    "roberto coin",
    "mikimoto",
    "hearts on fire",
    "tacori",
    "pandora",
    "swarovski",
    "alex and ani",
]

MARKETPLACE_DOMAINS = [
    "etsy.com",
    "amazon.com",
    "ebay.com",
    "walmart.com",
    "poshmark.com",
    "chairish.com",
]

PREFERRED_PLATFORMS = ["shopify", "squarespace", "bigcommerce", "wix", "woocommerce"]


@dataclass(frozen=True)
class ScoreResult:
    score: int
    disqualified: bool = False
    disqualify_reason: Optional[str] = None
    reasons: list[str] = field(default_factory=list)
    breakdown: Dict[str, int] = field(default_factory=dict)


def _safe_lower(v: Any) -> str:
    if v is None:
        return ""
    return str(v).lower()


def detect_luxury_signals(text: str) -> tuple[int, list[str], bool]:
    """
    Returns: (mention_count, brands_found, is_luxury_reseller)

    Heuristic:
    - disqualify if 3+ luxury brands mentioned OR ("authorized dealer/retailer" AND any brand).
    """
    text_lower = (text or "").lower()
    brands_found = [b for b in LUXURY_BRANDS if b in text_lower]
    mention_count = len(brands_found)

    if mention_count >= 3:
        return mention_count, brands_found, True

    dealer_patterns = [
        "authorized dealer",
        "official dealer",
        "authorized retailer",
        "certified dealer",
        "official retailer",
        "brand partner",
    ]
    if mention_count >= 1 and any(p in text_lower for p in dealer_patterns):
        return mention_count, brands_found, True

    return mention_count, brands_found, False


def _domain_matches(domain: str, domains: Iterable[str]) -> bool:
    d = (domain or "").lower().strip()
    return any(x in d for x in domains)


def score_lead(lead: Dict[str, Any]) -> ScoreResult:
    """
    ICP scoring for AdBlume.

    Requirements (as of 2026-02-03):
    - Must have ecommerce capability.
    - Not Etsy creators / marketplaces.
    - Not high-end luxury reseller / authorized dealer style sites.
    - Contact email OR contact form is acceptable.
    """
    breakdown: Dict[str, int] = {}
    reasons: list[str] = []

    has_ecommerce = bool(lead.get("has_ecommerce"))
    if not has_ecommerce:
        return ScoreResult(
            score=0,
            disqualified=True,
            disqualify_reason="no_ecommerce",
            reasons=["disqualify:no_ecommerce"],
        )

    domain = _safe_lower(lead.get("domain") or lead.get("website_domain"))
    website = _safe_lower(lead.get("website"))
    if _domain_matches(domain, MARKETPLACE_DOMAINS) or any(
        d in website for d in MARKETPLACE_DOMAINS
    ):
        return ScoreResult(
            score=0,
            disqualified=True,
            disqualify_reason="marketplace",
            reasons=["disqualify:marketplace"],
        )

    # Luxury gate (prefer passing explicit `is_luxury_reseller` from enrichment).
    is_luxury_reseller = bool(lead.get("is_luxury_reseller"))
    luxury_mentions = int(lead.get("luxury_brand_mention_count") or 0)
    if is_luxury_reseller:
        return ScoreResult(
            score=0,
            disqualified=True,
            disqualify_reason="luxury_reseller",
            reasons=["disqualify:luxury_reseller"],
        )

    # Base: ecommerce jewelry site that passes disqualifiers.
    breakdown["base_ecom"] = 25

    # SKU sweet spot (middle ground).
    sku = lead.get("estimated_sku_count") or lead.get("sku_count") or 0
    try:
        sku = int(float(sku))
    except Exception:
        sku = 0

    # User spec (2026-02-03):
    # - best: 15-150
    # - good: 150-300
    # - ok: 300-800
    if 15 <= sku <= 150:
        breakdown["sku_sweet_spot"] = 25
    elif 151 <= sku <= 300:
        breakdown["sku_good"] = 18
    elif 301 <= sku <= 800:
        breakdown["sku_ok"] = 10
    elif 5 <= sku <= 14:
        breakdown["sku_too_small"] = 5
    elif sku > 800:
        breakdown["sku_large"] = 5
    else:
        reasons.append("missing:sku")

    platform = _safe_lower(lead.get("platform"))
    if platform and any(p in platform for p in PREFERRED_PLATFORMS):
        breakdown["platform_preferred"] = 10
    elif platform:
        breakdown["platform_other"] = 3
    else:
        reasons.append("missing:platform")

    # Contactability: email OR contact form.
    has_email = bool((lead.get("contact_email") or "").strip())
    has_contact_form = bool(lead.get("has_contact_form"))
    if has_email:
        breakdown["contact_email"] = 20
    elif has_contact_form:
        breakdown["contact_form"] = 15
    else:
        return ScoreResult(
            score=0,
            disqualified=True,
            disqualify_reason="no_contact_method",
            reasons=["disqualify:no_contact_method"],
        )

    if lead.get("phone"):
        breakdown["phone"] = 3

    if lead.get("social_instagram"):
        breakdown["instagram"] = 7

    # Soft luxury penalty: if 1-2 luxury mentions exist, they may still be too "high-end".
    # This keeps the hard gate strict while nudging borderline retailers down.
    if 1 <= luxury_mentions <= 2:
        breakdown["luxury_mention_penalty"] = -15
        reasons.append("penalty:luxury_mentions")

    score = sum(breakdown.values())
    if score < 0:
        score = 0
    if score > 100:
        score = 100

    return ScoreResult(score=score, reasons=reasons, breakdown=breakdown)


def calculate_icp_score(lead: Dict[str, Any]) -> int:
    """Legacy helper for scripts that expect an int score."""
    return score_lead(lead).score
