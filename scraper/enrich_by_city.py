#!/usr/bin/env python3
"""
City-Based Lead Enricher
Input: URLs organized by city in a simple text file
Output: Enriched leads with personalized messages, saved by city

Input Format (urls_by_city.txt):
---
# Los Angeles, CA
https://example1.com
https://example2.com

# Miami, FL
https://example3.com
---
"""

import argparse
import csv
import os
import sys
import re
from datetime import datetime

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from enrichment.website_analyzer import WebsiteAnalyzer
from enrichment.message_generator import MessageGenerator
from lead_scoring import score_lead


# Luxury brands to filter out
LUXURY_BRANDS = [
    'cartier', 'rolex', 'tiffany', 'bulgari', 'bvlgari', 'van cleef',
    'chopard', 'piaget', 'omega', 'breitling', 'patek philippe',
    'audemars piguet', 'richard mille', 'hublot', 'tag heuer',
    'iwc', 'jaeger-lecoultre', 'panerai', 'vacheron constantin',
    'david yurman', 'roberto coin', 'mikimoto', 'hearts on fire',
    'tacori', 'pandora', 'swarovski', 'alex and ani',
]


def is_luxury_brand_reseller(text: str) -> tuple:
    """
    Check if content suggests a luxury brand reseller.
    Returns (is_reseller: bool, brands_found: list)
    """
    text_lower = text.lower()
    brands_found = []
    
    for brand in LUXURY_BRANDS:
        if brand in text_lower:
            brands_found.append(brand)
    
    # Flag if 3+ luxury brands or "authorized dealer" + any brand
    is_reseller = len(brands_found) >= 3
    
    if not is_reseller:
        dealer_patterns = ['authorized dealer', 'official dealer', 'authorized retailer']
        for pattern in dealer_patterns:
            if pattern in text_lower and len(brands_found) >= 1:
                is_reseller = True
                break
    
    return is_reseller, brands_found


def parse_city_urls(filepath: str) -> dict:
    """
    Parse a file with URLs organized by city.
    Returns {city: [urls]}
    """
    cities = {}
    current_city = None
    
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            
            if not line or line.startswith('---'):
                continue
            
            # City header (starts with #)
            if line.startswith('#'):
                current_city = line[1:].strip()
                cities[current_city] = []
            elif current_city and line.startswith('http'):
                cities[current_city].append(line)
    
    return cities


def save_city_csv(leads: list, city: str, output_dir: str) -> str:
    """Save leads for a city to its own CSV file."""
    city_slug = city.lower().replace(',', '').replace(' ', '_').replace('.', '')
    filename = f"{city_slug}_leads.csv"
    filepath = os.path.join(output_dir, filename)
    
    leads.sort(key=lambda x: x['score'], reverse=True)
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone',
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions',
            'Instagram', 'City', 'Luxury Brands', 'Personalized Message'
        ])
        
        for lead in leads:
            message_escaped = lead.get('personalized_message', '').replace('\n', ' | ')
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
                ', '.join(lead.get('luxury_brands', [])),
                message_escaped
            ])
    
    return filepath


def main():
    parser = argparse.ArgumentParser(description="Enrich URLs organized by city")
    parser.add_argument("--file", required=True, help="Input file with URLs by city")
    parser.add_argument("--output-dir", default="leads_by_city", help="Output directory")
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  AdBlume City-Based Lead Enricher")
    print("  Filtering luxury brand resellers")
    print("="*60)
    
    # Parse input file
    city_urls = parse_city_urls(args.file)
    
    if not city_urls:
        print(f"❌ No cities/URLs found in {args.file}")
        print("\nExpected format:")
        print("# Los Angeles, CA")
        print("https://example.com")
        return
    
    print(f"\n📊 Found {len(city_urls)} cities with URLs")
    
    # Setup output
    output_dir = os.path.join(project_root, args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # Tools
    analyzer = WebsiteAnalyzer()
    message_gen = MessageGenerator()
    
    total_leads = 0
    total_skipped = 0
    
    for city, urls in city_urls.items():
        print(f"\n📍 {city} ({len(urls)} URLs)")
        
        leads = []
        
        for url in urls:
            if not url.startswith('http'):
                url = 'https://' + url
            
            print(f"   Analyzing: {url[:50]}...")
            
            # Enrich
            enriched = analyzer.analyze(url)
            
            # Check for luxury brands
            title = enriched.get('business_name') or ''
            is_reseller, brands_found = is_luxury_brand_reseller(title)
            
            if is_reseller:
                print(f"   ⏭️  Skipping: sells {', '.join(brands_found[:3])}")
                total_skipped += 1
                continue
            
            lead = {
                'city': city,
                'business_name': enriched.get('business_name') or url,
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
                'luxury_brands': brands_found,
            }
            
            score_result = score_lead(lead)
            if score_result.disqualified:
                continue
            lead['score'] = score_result.score
            lead['personalized_message'] = message_gen.generate_message(lead)
            
            leads.append(lead)
        
        if leads:
            filepath = save_city_csv(leads, city, output_dir)
            total_leads += len(leads)
            print(f"   ✅ Saved {len(leads)} leads to {os.path.basename(filepath)}")
    
    # Summary
    print("\n" + "="*60)
    print("  📊 Summary")
    print("="*60)
    print(f"  Total leads enriched: {total_leads}")
    print(f"  Luxury resellers skipped: {total_skipped}")
    print(f"  Output directory: {output_dir}")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
