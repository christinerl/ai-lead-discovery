#!/usr/bin/env python3
"""
ICPFilterAgent Runner
Applies AdBlume ICP exclusion rules and matching signals.
"""

import json
from pathlib import Path

# --- Exclusion Lists ---
AGGREGATOR_DOMAINS = {
    "yelp.com", "tripadvisor.com", "facebook.com", "instagram.com",
    "wikipedia.org", "pinterest.com", "reddit.com", "twitter.com",
    "youtube.com", "linkedin.com", "d7leadfinder.com", "pricescope.com",
    "etsy.com", "travelup.com", "flawless.life", "privatemilantours.com",
    "lungarnocollection.com", "well-made.it", "ciaomilano.it", "google.com",
    "googlesyndication.com", "x.com"
}

# These are excluded because they are massive global chains/conglomerates, not because they are luxury.
GLOBAL_LUXURY_CHAINS = {
    "cartier", "tiffany", "bulgari", "bvlgari", "van cleef", "vancleefarpels",
    "harry winston", "harrywinston", "graff", "chopard", "piaget",
    "chaumet", "mikimoto", "de beers", "debeers", "swarovski", "pandora"
}

MASS_MARKET_PLATFORMS = {
    "amazon", "ebay", "alibaba", "aliexpress", "temu"
}

# --- ICP Match Signals ---
ICP_KEYWORDS = [
    "fine jewelry", "fine jewellery", "handcrafted", "handmade",
    "atelier", "made in italy", "goldsmith", "artisan", "bespoke",
    "18k", "14k", "750 gold", "diamond", "gemstone", "precious",
    "craftsmanship", "heritage", "design studio", "high jewelry",
    "haute joaillerie", "boutique jewelry"
]

JEWELRY_KEYWORDS = ["jewel", "gold", "ring", "diamond", "oref", "gioiel", "schmuck"]


def is_aggregator(domain: str) -> bool:
    """Check if domain is an aggregator."""
    domain_lower = domain.lower()
    return any(agg in domain_lower for agg in AGGREGATOR_DOMAINS)


def is_global_chain(text: str, domain: str) -> bool:
    """Check for global luxury or mass market chains."""
    combined = f"{text} {domain}".lower()
    return any(brand in combined for brand in GLOBAL_LUXURY_CHAINS)


def is_mass_market_platform(domain: str) -> bool:
    """Check for mass-market platforms."""
    domain_lower = domain.lower()
    return any(platform in domain_lower for platform in MASS_MARKET_PLATFORMS)


def has_icp_signals(text: str) -> bool:
    """Check for ICP-positive keywords."""
    text_lower = text.lower()
    return any(kw in text_lower for kw in ICP_KEYWORDS)


def is_jewelry_related(text: str) -> bool:
    """Check if content is jewelry-related."""
    text_lower = text.lower()
    return any(kw in text_lower for kw in JEWELRY_KEYWORDS)


def classify_lead(lead: dict) -> tuple[bool, str]:
    """
    Classify a lead as qualified or not.
    Returns (is_qualified, status).
    """
    domain = lead.get("domain", "")
    title = lead.get("title", "")
    snippet = lead.get("snippet", "")
    combined_text = f"{title} {snippet}"
    
    # Exclusion checks
    if is_aggregator(domain):
        return False, "Aggregator/Directory/Social"
    
    if is_global_chain(combined_text, domain):
        return False, "Global Chain (out of ICP)"
    
    if is_mass_market_platform(domain):
        return False, "Mass Market Platform (out of ICP)"
    
    if not is_jewelry_related(combined_text):
        return False, "Not jewelry-related"
    
    # Positive signals
    if has_icp_signals(combined_text):
        return True, "ICP Match"
    
    return True, "Potential Fit"


def run(raw_leads: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Main runner function.
    
    Args:
        raw_leads: List of normalized lead dicts from InputLoader
    
    Returns:
        Tuple of (qualified_leads, disqualified_leads)
    """
    print(f"[ICPFilter] Processing {len(raw_leads)} leads")
    
    qualified = []
    disqualified = []
    
    for lead in raw_leads:
        is_qualified, status = classify_lead(lead)
        lead["icp_status"] = status
        
        if is_qualified:
            qualified.append(lead)
        else:
            disqualified.append(lead)
    
    print(f"[ICPFilter] Qualified: {len(qualified)}, Disqualified: {len(disqualified)}")
    return qualified, disqualified


if __name__ == "__main__":
    import sys
    
    state_dir = Path(__file__).parent.parent / "state"
    input_path = state_dir / "raw_leads.json"
    
    if not input_path.exists():
        print(f"[ICPFilter] ERROR: No input file found at {input_path}")
        sys.exit(1)
    
    with open(input_path, "r", encoding="utf-8") as f:
        raw_leads = json.load(f)
    
    qualified, disqualified = run(raw_leads)
    
    # Save outputs
    qualified_path = state_dir / "qualified_leads.json"
    disqualified_path = state_dir / "disqualified_leads.json"
    
    with open(qualified_path, "w", encoding="utf-8") as f:
        json.dump(qualified, f, indent=2)
    
    with open(disqualified_path, "w", encoding="utf-8") as f:
        json.dump(disqualified, f, indent=2)
    
    print(f"[ICPFilter] Output saved to {qualified_path}")
