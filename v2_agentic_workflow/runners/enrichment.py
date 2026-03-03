#!/usr/bin/env python3
"""
EnrichmentAgent Runner
Finds contact email OR contact form URL, social handles for each qualified lead.
Uses HTTP requests first, falls back to browser automation for JS-rendered pages.
"""

import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# User agent
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}

# Contact page patterns
CONTACT_PATHS = ["/contact", "/kontakt", "/contatti", "/about", "/about-us", "/impressum", "/contacto"]

# Email patterns to ignore
EMAIL_BLACKLIST = {"wix.com", "wixpress.com", "shopify.com", "example.com", "domain.com", "email.com", "sentry.wixpress.com", "sentry-next.wixpress.com", "sentry.io"}

# Valid TLDs (most common ones)
VALID_TLDS = {
    "com", "net", "org", "edu", "gov", "io", "co", "us", "uk", "de", "fr", "it", "es", "nl", "be", 
    "at", "ch", "ca", "au", "nz", "jp", "kr", "cn", "in", "br", "mx", "ru", "pl", "pt", "se", "no",
    "dk", "fi", "ie", "info", "biz", "store", "shop", "online", "site", "website", "email", "me"
}


def is_valid_email(email: str) -> bool:
    """Validate that an email looks like a real email address."""
    if not email or "@" not in email:
        return False
    
    email_lower = email.lower()
    
    # Check blacklist first (full string and domain part)
    local_part, domain_part = email_lower.rsplit("@", 1)
    if any(bl in domain_part for bl in EMAIL_BLACKLIST):
        return False
        
    # Reject if domain part looks like a version number (e.g., "2.9.3", "4.1.4")
    if re.match(r'^[\d.]+$', domain_part):
        return False
    
    # Reject if domain doesn't have a proper TLD
    if "." not in domain_part:
        return False
    
    # Extract TLD
    tld = domain_part.split(".")[-1]
    
    # Reject if TLD is not in our known list
    if tld not in VALID_TLDS:
        return False
    
    # Reject common false positive patterns in the whole string
    # Catch dimensions and retina image patterns like @2x, 100x100, etc.
    if re.search(r'(\d+x\d*|@\d+x)', email_lower):
        return False
        
    # Reject if it looks like an image file anywhere
    if re.search(r'\.(jpg|jpeg|png|gif|webp|svg)', email_lower):
        return False
    
    # Reject if local part or domain part are too short
    if len(local_part) < 1 or len(domain_part) < 3:
        return False
        
    return True


def extract_emails(html: str) -> list[str]:
    """Extract email addresses from HTML."""
    # Mailto links (most reliable)
    mailto_pattern = r'mailto:([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)'
    emails = set(re.findall(mailto_pattern, html, re.IGNORECASE))
    
    # General email pattern
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    emails.update(re.findall(email_pattern, html))
    
    # Filter and validate emails
    valid_emails = []
    for email in emails:
        email_lower = email.lower()
        domain = email_lower.split("@")[-1]
        
        # Skip blacklisted domains
        if any(bl in domain for bl in EMAIL_BLACKLIST):
            continue
        
        # Validate email structure
        if not is_valid_email(email_lower):
            continue
        
        valid_emails.append(email_lower)
    
    return list(set(valid_emails))


def detect_contact_form(soup: BeautifulSoup) -> bool:
    """Detect if page has a contact form."""
    forms = soup.find_all("form")
    for form in forms:
        # Look for email/message input fields
        inputs = form.find_all(["input", "textarea"])
        has_email = any(
            inp.get("type") == "email" or 
            "email" in (inp.get("name", "") + inp.get("placeholder", "")).lower()
            for inp in inputs
        )
        has_message = any(
            inp.name == "textarea" or 
            "message" in (inp.get("name", "") + inp.get("placeholder", "")).lower()
            for inp in inputs
        )
        if has_email or has_message:
            return True
    return False


def extract_social(soup: BeautifulSoup, base_url: str) -> dict:
    """Extract social media handles."""
    social = {"instagram": None, "facebook": None, "linkedin": None}
    
    for link in soup.find_all("a", href=True):
        href = link["href"].lower()
        if "instagram.com" in href:
            match = re.search(r'instagram\.com/([^/?]+)', href)
            if match:
                social["instagram"] = f"@{match.group(1)}"
        elif "facebook.com" in href:
            match = re.search(r'facebook\.com/([^/?]+)', href)
            if match:
                social["facebook"] = match.group(1)
        elif "linkedin.com/company" in href:
            match = re.search(r'linkedin\.com/company/([^/?]+)', href)
            if match:
                social["linkedin"] = match.group(1)
    
    return social


def detect_platform(soup: BeautifulSoup, html: str) -> str:
    """Detect e-commerce platform."""
    html_lower = html.lower()
    
    if "cdn.shopify.com" in html_lower or "shopify" in html_lower:
        return "Shopify"
    elif "woocommerce" in html_lower or "wc-" in html_lower:
        return "WooCommerce"
    elif "magento" in html_lower or "mage/" in html_lower:
        return "Magento"
    elif "squarespace" in html_lower:
        return "Squarespace"
    elif "wix" in html_lower:
        return "Wix"
    else:
        return "Custom"


def fetch_page(url: str, timeout: int = 10) -> tuple[str, BeautifulSoup] | tuple[None, None]:
    """Fetch page and return HTML + soup."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            return resp.text, soup
    except Exception as e:
        pass
    return None, None


def enrich_lead(lead: dict) -> dict:
    """Enrich a single lead with contact info."""
    website = lead.get("final_url") or lead.get("url")
    domain = lead.get("domain", "")
    
    # Normalize website URL
    if not website.startswith("http"):
        website = f"https://{domain}"
    
    enriched = {
        **lead,
        "website": website,
        "contact_email": None,
        "has_contact_form": False,
        "contact_page_url": None,
        "contact_method": "none",
        "social_instagram": None,
        "social_facebook": None,
        "social_linkedin": None,
        "platform": "Unknown"
    }
    
    # Fetch homepage
    html, soup = fetch_page(website)
    if not soup:
        return enriched
    
    # Extract platform
    enriched["platform"] = detect_platform(soup, html)
    
    # Extract social
    social = extract_social(soup, website)
    enriched["social_instagram"] = social["instagram"]
    enriched["social_facebook"] = social["facebook"]
    enriched["social_linkedin"] = social["linkedin"]
    
    # Try to find email on homepage
    emails = extract_emails(html)
    if emails:
        enriched["contact_email"] = emails[0]
        enriched["contact_method"] = "email"
        return enriched
    
    # Try contact pages
    for path in CONTACT_PATHS:
        contact_url = urljoin(website, path)
        contact_html, contact_soup = fetch_page(contact_url)
        
        if contact_soup:
            # Check for emails
            emails = extract_emails(contact_html)
            if emails:
                enriched["contact_email"] = emails[0]
                enriched["contact_page_url"] = contact_url
                enriched["contact_method"] = "email"
                return enriched
            
            # Check for contact form
            if detect_contact_form(contact_soup):
                enriched["has_contact_form"] = True
                enriched["contact_page_url"] = contact_url
                enriched["contact_method"] = "form"
                return enriched
        
        time.sleep(0.5)  # Be polite
    
    # Fallback to social if available
    if enriched["social_instagram"]:
        enriched["contact_method"] = "social"
    
    return enriched


def run(qualified_leads: list[dict]) -> list[dict]:
    """
    Main runner function.
    
    Args:
        qualified_leads: List of qualified lead dicts from ICPFilter
    
    Returns:
        List of enriched lead dicts
    """
    print(f"[Enrichment] Processing {len(qualified_leads)} leads")
    
    enriched = []
    for i, lead in enumerate(qualified_leads):
        print(f"[Enrichment] ({i+1}/{len(qualified_leads)}) {lead.get('domain', '?')}")
        try:
            enriched_lead = enrich_lead(lead)
            enriched.append(enriched_lead)
        except Exception as e:
            print(f"[Enrichment] ERROR on {lead.get('domain')}: {e}")
            lead["contact_method"] = "error"
            enriched.append(lead)
        
        time.sleep(1)  # Rate limit
    
    # Summary
    with_email = sum(1 for l in enriched if l.get("contact_method") == "email")
    with_form = sum(1 for l in enriched if l.get("contact_method") == "form")
    with_social = sum(1 for l in enriched if l.get("contact_method") == "social")
    no_contact = sum(1 for l in enriched if l.get("contact_method") in ("none", "error"))
    
    print(f"[Enrichment] Results: {with_email} emails, {with_form} forms, {with_social} social, {no_contact} no contact")
    
    return enriched


if __name__ == "__main__":
    state_dir = Path(__file__).parent.parent / "state"
    input_path = state_dir / "qualified_leads.json"
    
    if not input_path.exists():
        print(f"[Enrichment] ERROR: No input file found at {input_path}")
        exit(1)
    
    with open(input_path, "r", encoding="utf-8") as f:
        qualified_leads = json.load(f)
    
    enriched = run(qualified_leads)
    
    # Save output
    output_path = state_dir / "enriched_leads.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2)
    
    print(f"[Enrichment] Output saved to {output_path}")
