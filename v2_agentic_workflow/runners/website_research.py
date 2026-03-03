#!/usr/bin/env python3
"""
WebsiteResearchAgent Runner
Deep-dives into brand website to extract personalization data.
Uses LLM to analyze and synthesize brand insights.
"""

import json
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def fetch_page(url: str, timeout: int = 10) -> tuple[str, BeautifulSoup] | tuple[None, None]:
    """Fetch page and return text + soup."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            return resp.text, soup
    except:
        pass
    return None, None


def extract_text_content(soup: BeautifulSoup, max_chars: int = 3000) -> str:
    """Extract readable text from page."""
    # Remove script and style elements
    for script in soup(["script", "style", "nav", "footer", "header"]):
        script.decompose()
    
    text = soup.get_text(separator=" ", strip=True)
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text)
    return text[:max_chars]


def extract_materials(text: str) -> list[str]:
    """Extract materials mentioned."""
    material_keywords = [
        "18k gold", "14k gold", "24k gold", "gold", "silver", "sterling silver",
        "platinum", "diamond", "diamonds", "gemstone", "gemstones", "pearl", "pearls",
        "ruby", "sapphire", "emerald", "opal", "turquoise", "coral"
    ]
    text_lower = text.lower()
    found = []
    for mat in material_keywords:
        if mat in text_lower:
            found.append(mat)
    return list(set(found))


def detect_positioning(text: str) -> str:
    """Detect brand positioning from text."""
    text_lower = text.lower()
    
    if any(kw in text_lower for kw in ["handcrafted", "artisan", "atelier", "craftsman"]):
        return "artisan"
    elif any(kw in text_lower for kw in ["luxury", "exclusive", "haute", "prestige"]):
        return "luxury"
    elif any(kw in text_lower for kw in ["contemporary", "modern", "minimal", "everyday"]):
        return "contemporary"
    elif any(kw in text_lower for kw in ["heritage", "tradition", "since", "founded", "family"]):
        return "heritage"
    else:
        return "premium"


def detect_heritage(text: str) -> str | None:
    """Extract heritage/founding information."""
    # Look for "since XXXX" or "founded XXXX"
    patterns = [
        r'since\s+(\d{4})',
        r'founded\s+(?:in\s+)?(\d{4})',
        r'established\s+(?:in\s+)?(\d{4})',
        r'(\d{4})\s+(?:to|-)?\s*(?:present|today)?'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            year = match.group(1)
            if 1800 <= int(year) <= 2025:
                return f"Founded {year}"
    return None


def assess_image_quality(soup: BeautifulSoup) -> str:
    """Assess image quality from page structure."""
    images = soup.find_all("img")
    
    if not images:
        return "no images detected"
    
    # Check for high-res indicators
    has_srcset = any(img.get("srcset") for img in images)
    has_large_images = any(
        "large" in (img.get("src", "") + img.get("class", []).__str__()).lower() or
        "1200" in img.get("src", "") or
        "2000" in img.get("src", "")
        for img in images
    )
    
    if has_srcset and has_large_images:
        return "high quality, responsive"
    elif has_large_images:
        return "professional quality"
    else:
        return "standard quality"


def identify_opportunity(lead: dict, text: str, image_quality: str) -> str:
    """Identify AdBlume opportunity."""
    opportunities = []
    
    if "standard" in image_quality.lower() or "no images" in image_quality.lower():
        opportunities.append("catalog photography upgrade")
    
    if not any(kw in text.lower() for kw in ["video", "film", "campaign", "lookbook"]):
        opportunities.append("cinematic campaign content")
    
    if lead.get("platform") in ["Shopify", "WooCommerce"]:
        opportunities.append("ecommerce visual consistency")
    
    return ", ".join(opportunities) if opportunities else "visual refresh for new collection"


def generate_personalization_hook(lead: dict, materials: list, positioning: str, heritage: str | None) -> str:
    """Generate opening personalization hook."""
    brand = lead.get("source") or lead.get("domain", "").split(".")[0].title()
    
    # Build hook based on what we found
    if heritage:
        return f"Your {heritage.lower()} legacy and commitment to {positioning} design caught my attention"
    elif materials:
        mat_str = " and ".join(materials[:2])
        return f"Your {mat_str} pieces showcase the kind of {positioning} craftsmanship we love working with"
    else:
        return f"Your distinctive {positioning} jewelry caught my eye"


def research_lead(lead: dict) -> dict:
    """Research a single lead."""
    website = lead.get("website", "")
    
    research = {
        "brand_name": lead.get("source") or lead.get("domain", "").split(".")[0].title(),
        "positioning": "premium",
        "materials": [],
        "style": "",
        "heritage": None,
        "image_quality": "unknown",
        "opportunity": "",
        "personalization_hook": ""
    }
    
    # Fetch homepage
    html, soup = fetch_page(website)
    if not soup:
        research["personalization_hook"] = "Your distinctive jewelry caught my eye"
        lead["research_context"] = research
        return lead
    
    # Extract content
    text = extract_text_content(soup)
    
    # Analyze
    research["materials"] = extract_materials(text)
    research["positioning"] = detect_positioning(text)
    research["heritage"] = detect_heritage(text)
    research["image_quality"] = assess_image_quality(soup)
    research["opportunity"] = identify_opportunity(lead, text, research["image_quality"])
    research["personalization_hook"] = generate_personalization_hook(
        lead, research["materials"], research["positioning"], research["heritage"]
    )
    
    lead["research_context"] = research
    return lead


def run(enriched_leads: list[dict]) -> list[dict]:
    """
    Main runner function.
    
    Args:
        enriched_leads: List of enriched lead dicts
    
    Returns:
        List of researched lead dicts with research_context
    """
    # Only research leads with contact method
    leads_with_contact = [l for l in enriched_leads if l.get("contact_method") not in ("none", "error")]
    
    print(f"[Research] Processing {len(leads_with_contact)} leads with contact info")
    
    researched = []
    for i, lead in enumerate(leads_with_contact):
        print(f"[Research] ({i+1}/{len(leads_with_contact)}) {lead.get('domain', '?')}")
        try:
            researched_lead = research_lead(lead)
            researched.append(researched_lead)
        except Exception as e:
            print(f"[Research] ERROR on {lead.get('domain')}: {e}")
            lead["research_context"] = {"personalization_hook": "Your distinctive jewelry caught my eye"}
            researched.append(lead)
    
    print(f"[Research] Completed {len(researched)} leads")
    return researched


if __name__ == "__main__":
    state_dir = Path(__file__).parent.parent / "state"
    input_path = state_dir / "enriched_leads.json"
    
    if not input_path.exists():
        print(f"[Research] ERROR: No input file found at {input_path}")
        exit(1)
    
    with open(input_path, "r", encoding="utf-8") as f:
        enriched_leads = json.load(f)
    
    researched = run(enriched_leads)
    
    # Save output
    output_path = state_dir / "researched_leads.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(researched, f, indent=2)
    
    print(f"[Research] Output saved to {output_path}")
