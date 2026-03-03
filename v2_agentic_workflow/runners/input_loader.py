#!/usr/bin/env python3
"""
InputLoaderAgent Runner
Parses city CSV from Google scraper, normalizes columns, dedupes against seen_domains.
"""

import csv
import re
from pathlib import Path
from urllib.parse import urlparse


def normalize_url(url: str) -> str:
    """Extract clean domain from URL."""
    if not url:
        return ""
    try:
        parsed = urlparse(url.lower().strip())
        domain = parsed.netloc or parsed.path.split("/")[0]
        domain = domain.replace("www.", "")
        return domain
    except:
        return ""


def load_seen_domains(path: Path) -> set:
    """Load previously seen domains."""
    seen = set()
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader, None)  # skip header
            for row in reader:
                if row:
                    seen.add(row[0].lower().strip())
    return seen


def save_seen_domains(path: Path, domains: set):
    """Append new domains to seen list."""
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for domain in domains:
            writer.writerow([domain])


def run(input_csv: Path, seen_domains_path: Path, city: str = "Unknown") -> list[dict]:
    """
    Main runner function.
    
    Args:
        input_csv: Path to raw Google scraper CSV
        seen_domains_path: Path to seen_domains.csv
        city: City name for this batch
    
    Returns:
        List of normalized lead dicts ready for ICP filtering
    """
    print(f"[InputLoader] Loading CSV: {input_csv}")
    
    # Load seen domains
    seen = load_seen_domains(seen_domains_path)
    print(f"[InputLoader] {len(seen)} domains already seen")
    
    raw_leads = []
    new_domains = set()
    skipped_count = 0
    
    with open(input_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Normalize column names
            url = row.get("zReHs href", "").strip()
            title = row.get("LC20lb", "").strip()
            source = row.get("VuuXrf", "").strip()
            snippet = " ".join([
                row.get("VwiC3b", ""),
                row.get("VwiC3b 2", ""),
                row.get("VwiC3b 3", "")
            ]).strip()
            final_url = row.get("tjvcx", "").strip() or url
            
            # Skip empty rows
            if not url or not title:
                continue
            
            # Extract domain
            domain = normalize_url(final_url) or normalize_url(url)
            if not domain:
                continue
            
            # Dedupe (against previous sessions AND current batch)
            if domain in seen or domain in new_domains:
                skipped_count += 1
                continue
            
            # Build normalized lead
            lead = {
                "url": url,
                "final_url": final_url,
                "domain": domain,
                "title": title,
                "source": source,
                "snippet": snippet[:500],  # Truncate
                "city": city
            }
            
            raw_leads.append(lead)
            new_domains.add(domain)
    
    # Update seen domains
    if new_domains:
        save_seen_domains(seen_domains_path, new_domains)
    
    print(f"[InputLoader] Loaded {len(raw_leads)} new leads, skipped {skipped_count} duplicates")
    return raw_leads


if __name__ == "__main__":
    import sys
    import json
    
    if len(sys.argv) < 2:
        print("Usage: python input_loader.py <input.csv> [city_name]")
        sys.exit(1)
    
    input_csv = Path(sys.argv[1])
    city = sys.argv[2] if len(sys.argv) > 2 else "Unknown"
    seen_path = Path(__file__).parent.parent / "state" / "seen_domains.csv"
    
    # Ensure seen file exists with header
    if not seen_path.exists():
        seen_path.parent.mkdir(parents=True, exist_ok=True)
        with open(seen_path, "w", encoding="utf-8", newline="") as f:
            f.write("domain\n")
    
    leads = run(input_csv, seen_path, city)
    
    # Output to stdout as JSON
    output_path = Path(__file__).parent.parent / "state" / "raw_leads.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2)
    
    print(f"[InputLoader] Output saved to {output_path}")
