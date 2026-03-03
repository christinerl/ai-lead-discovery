#!/usr/bin/env python3
"""
City-Based Lead Discovery
Searches for jewelry stores by US city and saves results organized by city.
Filters out stores that sell branded luxury jewelry (Cartier, Rolex, etc.)
"""

import argparse
import csv
import os
import sys
import re
from datetime import datetime

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from scraper.sources.google import GoogleSearchScraper
from enrichment.website_analyzer import WebsiteAnalyzer
from enrichment.message_generator import MessageGenerator
from lead_scoring import score_lead


# Luxury brands to filter out - these are NOT AdBlume's target customers
LUXURY_BRANDS = [
    'cartier', 'rolex', 'tiffany', 'bulgari', 'bvlgari', 'van cleef',
    'chopard', 'piaget', 'omega', 'breitling', 'patek philippe',
    'audemars piguet', 'richard mille', 'hublot', 'tag heuer',
    'iwc', 'jaeger-lecoultre', 'panerai', 'vacheron constantin',
    'david yurman', 'roberto coin', 'mikimoto', 'hearts on fire',
    'tacori', 'pandora', 'swarovski', 'alex and ani',
]

# US cities to search - major markets
US_CITIES = [
    # Tier 1 - Major metros
    "Los Angeles, CA",
    "New York, NY",
    "Chicago, IL",
    "Houston, TX",
    "Miami, FL",
    "Dallas, TX",
    "Atlanta, GA",
    "San Francisco, CA",
    "Boston, MA",
    "Phoenix, AZ",
    
    # Tier 2 - Affluent markets
    "San Diego, CA",
    "Denver, CO",
    "Seattle, WA",
    "Austin, TX",
    "Nashville, TN",
    "Charlotte, NC",
    "Portland, OR",
    "Minneapolis, MN",
    "Detroit, MI",
    "Philadelphia, PA",
    
    # Tier 3 - Jewelry hubs / affluent suburbs
    "Scottsdale, AZ",
    "Beverly Hills, CA",
    "Palm Beach, FL",
    "Greenwich, CT",
    "Aspen, CO",
    "La Jolla, CA",
    "Boca Raton, FL",
    "Princeton, NJ",
    "Santa Barbara, CA",
    "Carmel, CA",
]


def is_luxury_brand_reseller(html_text: str, title: str) -> bool:
    """
    Check if a store appears to primarily sell luxury branded jewelry.
    We want to exclude these as they're not AdBlume's target.
    """
    text_lower = (html_text + ' ' + title).lower()
    
    # Count luxury brand mentions
    brand_mentions = 0
    brands_found = []
    
    for brand in LUXURY_BRANDS:
        if brand in text_lower:
            brand_mentions += 1
            brands_found.append(brand)
    
    # If 3+ luxury brands are mentioned prominently, likely a reseller
    if brand_mentions >= 3:
        return True
    
    # Check for "authorized dealer" patterns
    dealer_patterns = [
        'authorized dealer', 'official dealer', 'authorized retailer',
        'certified dealer', 'official retailer', 'brand partner'
    ]
    
    for pattern in dealer_patterns:
        if pattern in text_lower:
            # Only flag if combined with a luxury brand
            if brand_mentions >= 1:
                return True
    
    return False


def search_city(city: str, scraper: GoogleSearchScraper, analyzer: WebsiteAnalyzer,
                message_gen: MessageGenerator, limit: int = 15,
                seen_domains: set | None = None) -> list:
    """
    Search for jewelry stores in a specific city.
    Returns list of enriched, scored leads.
    """
    print(f"\n📍 Searching: {city}")
    
    # Query patterns for the city
    queries = [
        f"fine jewelry store {city}",
        f"independent jeweler {city}",
        f"jewelry boutique {city}",
        f"custom jewelry {city}",
    ]
    
    all_results = []
    run_seen_domains = set()
    
    for query in queries:
        if len(all_results) >= limit:
            break
            
        results = scraper.search(query, num_results=min(10, limit - len(all_results)))
        
        for result in results:
            domain = scraper.extract_domain(result.get('url', ''))
            if domain and domain not in (seen_domains or set()) and domain not in run_seen_domains:
                run_seen_domains.add(domain)
                all_results.append(result)
    
    print(f"   Found {len(all_results)} unique URLs")
    
    # Enrich each result
    leads = []
    
    for result in all_results:
        url = result.get('url', '')
        if not url:
            continue
        
        print(f"   Analyzing: {url[:50]}...")
        
        # Get website data
        enriched = analyzer.analyze(url)

        # Track domain as processed to prevent re-running on future days.
        domain = scraper.extract_domain(url)
        if domain and seen_domains is not None:
            seen_domains.add(domain)
        
        # Luxury reseller gate (homepage HTML + title)
        is_reseller = bool(enriched.get("is_luxury_reseller"))
        
        if is_reseller:
            print(f"   ⏭️  Skipping (luxury brand reseller)")
            continue
        
        lead = {
            'city': city,
            'business_name': enriched.get('business_name') or result.get('title', ''),
            'website': url,
            'platform': enriched.get('platform'),
            'estimated_sku_count': enriched.get('sku_count', 0),
            'contact_email': enriched.get('email'),
            'phone': enriched.get('phone'),
            'social_instagram': enriched.get('instagram'),
            'social_facebook': enriched.get('facebook'),
            'has_ecommerce': enriched.get('has_ecommerce', False),
            'has_contact_form': enriched.get('has_contact_form', False),
            'contact_page_url': enriched.get('contact_page_url'),
            'luxury_brand_mention_count': enriched.get('luxury_brand_mention_count', 0),
            'is_luxury_reseller': enriched.get('is_luxury_reseller', False),
        }
        
        score_result = score_lead(lead)
        if score_result.disqualified:
            continue
        lead['score'] = score_result.score
        lead['personalized_message'] = message_gen.generate_message(lead)
        
        leads.append(lead)
    
    return leads


def save_city_results(leads: list, city: str, output_dir: str):
    """Save leads for a city to its own CSV file."""
    # Create clean filename from city name
    city_slug = city.lower().replace(',', '').replace(' ', '_')
    filename = f"{city_slug}_leads.csv"
    filepath = os.path.join(output_dir, filename)
    
    # Sort by score
    leads.sort(key=lambda x: x['score'], reverse=True)
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone',
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions',
            'Instagram', 'City', 'Personalized Message'
        ])
        
        for lead in leads:
            message_escaped = lead['personalized_message'].replace('\n', ' | ')
            writer.writerow([
                lead['business_name'],
                lead['website'],
                lead['contact_email'] or '',
                lead['phone'] or '',
                lead['platform'] or '',
                lead['estimated_sku_count'],
                'Yes' if lead['has_ecommerce'] else 'No',
                lead['score'],
                'Yes' if lead.get('has_contact_form') else 'No',
                lead.get('contact_page_url') or '',
                lead.get('luxury_brand_mention_count', 0),
                lead['social_instagram'] or '',
                lead['city'],
                message_escaped
            ])
    
    return filepath


def save_daily_results(leads: list, output_dir: str) -> str:
    """Save daily outreach-ready leads to a single CSV."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{datetime.now().date().isoformat()}_daily_leads.csv"
    filepath = os.path.join(output_dir, filename)

    leads.sort(key=lambda x: x['score'], reverse=True)

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone',
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions',
            'Instagram', 'City', 'Personalized Message'
        ])

        for lead in leads:
            message_escaped = lead['personalized_message'].replace('\n', ' | ')
            writer.writerow([
                lead['business_name'],
                lead['website'],
                lead['contact_email'] or '',
                lead['phone'] or '',
                lead['platform'] or '',
                lead['estimated_sku_count'],
                'Yes' if lead['has_ecommerce'] else 'No',
                lead['score'],
                'Yes' if lead.get('has_contact_form') else 'No',
                lead.get('contact_page_url') or '',
                lead.get('luxury_brand_mention_count', 0),
                lead['social_instagram'] or '',
                lead['city'],
                message_escaped
            ])

    return filepath


def _load_seen_domains(seen_path: str) -> dict:
    if not os.path.exists(seen_path):
        return {}
    with open(seen_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return {row['domain']: row for row in reader}


def _write_seen_domains(seen_path: str, rows: dict):
    os.makedirs(os.path.dirname(seen_path), exist_ok=True) if os.path.dirname(seen_path) else None
    fieldnames = ['domain', 'first_seen', 'last_seen', 'runs', 'last_city']
    with open(seen_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows.values():
            writer.writerow(row)


def _update_seen_domains(seen_rows: dict, domains: set, city: str):
    today = datetime.now().date().isoformat()
    for domain in domains:
        if domain in seen_rows:
            row = seen_rows[domain]
            row['last_seen'] = today
            row['last_city'] = city
            try:
                row['runs'] = str(int(row.get('runs') or 0) + 1)
            except Exception:
                row['runs'] = '1'
        else:
            seen_rows[domain] = {
                'domain': domain,
                'first_seen': today,
                'last_seen': today,
                'runs': '1',
                'last_city': city,
            }


def _load_city_queue(queue_path: str) -> list:
    if not os.path.exists(queue_path):
        return []
    with open(queue_path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def _write_city_queue(queue_path: str, rows: list):
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(queue_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _pick_next_cities_from_queue(rows: list, batch_size: int) -> list:
    # Priority: tier A, then B, then C; within tier, least runs then oldest date.
    def _rank(row):
        tier = (row.get('tier') or 'Z').upper()
        tier_rank = {'A': 0, 'B': 1, 'C': 2}.get(tier, 3)
        runs = int(row.get('runs') or 0)
        last = row.get('last_run_date') or ''
        return (tier_rank, runs, last, row.get('city', ''))

    pending = [r for r in rows if (r.get('status') or 'pending').lower() == 'pending']
    pending.sort(key=_rank)
    return pending[:batch_size]


def _mark_queue_rows_done(rows: list, cities: list):
    today = datetime.now().date().isoformat()
    city_set = set(cities)
    for r in rows:
        if r.get('city') in city_set:
            r['status'] = 'done'
            r['last_run_date'] = today
            try:
                r['runs'] = str(int(r.get('runs') or 0) + 1)
            except Exception:
                r['runs'] = '1'


def main():
    parser = argparse.ArgumentParser(description="City-based jewelry store discovery")
    parser.add_argument("--cities", nargs='+', help="Specific cities to search")
    parser.add_argument("--all-cities", action="store_true", help="Search all predefined US cities")
    parser.add_argument("--limit", type=int, default=15, help="Max leads per city")
    parser.add_argument("--output-dir", default="leads_by_city", help="Output directory")
    parser.add_argument("--from-queue", action="store_true", help="Pull cities from city_queue.csv")
    parser.add_argument("--queue-file", default="city_queue.csv", help="Queue CSV path")
    parser.add_argument("--batch-size", type=int, default=2, help="Cities per run when using queue")
    parser.add_argument("--daily-output-dir", default="outreach_daily", help="Daily CSV output directory")
    parser.add_argument("--daily-target", type=int, default=20, help="Max total leads per run")
    parser.add_argument("--seen-domains-file", default="seen_domains.csv", help="Global dedupe file")
    parser.add_argument("--weekdays-only", action="store_true", help="Skip runs on Saturday/Sunday")
    
    args = parser.parse_args()

    if args.weekdays_only:
        if datetime.now().weekday() >= 5:
            print("✅ Weekday-only mode: skipping run on weekend.")
            return
    
    print("\n" + "="*60)
    print("  AdBlume City-Based Lead Discovery")
    print("  Finding Independent Jewelry Stores by City")
    print("="*60)
    
    # Determine cities to search
    if args.cities:
        cities = args.cities
    elif args.all_cities:
        cities = US_CITIES
    elif args.from_queue:
        queue_path = os.path.join(project_root, args.queue_file)
        queue_rows = _load_city_queue(queue_path)
        if not queue_rows:
            print(f"❌ Queue file not found or empty: {queue_path}")
            return
        next_rows = _pick_next_cities_from_queue(queue_rows, args.batch_size)
        cities = [r['city'] for r in next_rows]
        if not cities:
            print("✅ Queue is empty. No pending cities to run.")
            return
    else:
        # Default: top 5 cities
        cities = US_CITIES[:5]
    
    print(f"\n🎯 Searching {len(cities)} cities in the USA...")
    print(f"⚠️  Excluding luxury brand resellers (Cartier, Rolex, etc.)")
    
    # Create output directory
    output_dir = os.path.join(project_root, args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # Initialize tools
    scraper = GoogleSearchScraper(delay=4.0)  # Slower to avoid rate limits
    analyzer = WebsiteAnalyzer()
    message_gen = MessageGenerator()
    
    # Search each city
    total_leads = 0
    city_stats = []
    daily_leads = []
    processed_cities = []

    seen_path = os.path.join(project_root, args.seen_domains_file)
    seen_rows = _load_seen_domains(seen_path)
    seen_domains = set(seen_rows.keys())
    
    for city in cities:
        before_city = set(seen_domains)
        leads = search_city(
            city,
            scraper,
            analyzer,
            message_gen,
            limit=args.limit,
            seen_domains=seen_domains,
        )
        
        if leads:
            filepath = save_city_results(leads, city, output_dir)
            city_stats.append({
                'city': city,
                'count': len(leads),
                'file': filepath
            })
            total_leads += len(leads)
            daily_leads.extend(leads)
            print(f"   ✅ Saved {len(leads)} leads to {os.path.basename(filepath)}")
        else:
            print(f"   ⚠️  No leads found")

        processed_cities.append(city)

        # Update dedupe log per city with only newly seen domains.
        new_domains = seen_domains - before_city
        if new_domains:
            _update_seen_domains(seen_rows, new_domains, city)

        if len(daily_leads) >= args.daily_target:
            daily_leads = daily_leads[:args.daily_target]
            break

    # Update dedupe log
    if processed_cities:
        _write_seen_domains(seen_path, seen_rows)

    # Daily output
    if daily_leads:
        daily_path = save_daily_results(daily_leads, os.path.join(project_root, args.daily_output_dir))
        print(f"  📄 Daily outreach CSV: {daily_path}")

    # Update queue if used
    if args.from_queue:
        queue_path = os.path.join(project_root, args.queue_file)
        queue_rows = _load_city_queue(queue_path)
        _mark_queue_rows_done(queue_rows, processed_cities)
        _write_city_queue(queue_path, queue_rows)

    # Summary
    print("\n" + "="*60)
    print("  📊 Summary")
    print("="*60)
    print(f"  Total cities searched: {len(cities)}")
    print(f"  Total leads found: {total_leads}")
    print(f"  Output directory: {output_dir}")
    print("\n  Leads by city:")
    for stat in city_stats:
        print(f"    - {stat['city']}: {stat['count']} leads")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
