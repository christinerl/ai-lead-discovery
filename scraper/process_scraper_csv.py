#!/usr/bin/env python3
"""
Process Instant Data Scraper CSV from Google Search
Takes the raw CSV export and enriches with emails, ICP scores, and personalized messages.
"""

import argparse
import csv
import os
import sys
import re
from urllib.parse import urlparse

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

# Sites to skip (not actual jewelry stores)
SKIP_DOMAINS = [
    'yelp.com', 'instagram.com', 'facebook.com', 'twitter.com',
    'linkedin.com', 'pinterest.com', 'youtube.com', 'tiktok.com',
    'amazon.com', 'ebay.com', 'etsy.com', 'google.com',
    'coralgablesmagazine.com', 'cgmlookbook.com',  # directories/magazines
]


def is_luxury_reseller(text: str) -> tuple:
    """Check if text mentions luxury brands."""
    text_lower = text.lower()
    brands = [b for b in LUXURY_BRANDS if b in text_lower]
    return len(brands) >= 2, brands


def extract_domain(url: str) -> str:
    """Get clean domain from URL."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    except:
        return ""


def should_skip(url: str, title: str) -> bool:
    """Check if this result should be skipped."""
    domain = extract_domain(url)
    
    # Skip known non-store domains
    for skip in SKIP_DOMAINS:
        if skip in domain:
            return True
    
    # Skip if no URL
    if not url or not url.startswith('http'):
        return True
    
    return False


def parse_instant_data_scraper_csv(filepath: str) -> list:
    """
    Parse CSV from Instant Data Scraper extension.
    Returns list of dicts with extracted business info.
    """
    businesses = []
    seen_domains = set()
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Try to extract URL from various columns
            url = (
                row.get('vzmbzf href') or  # Direct website link
                row.get('zReHs href') or   # Search result URL
                ''
            ).strip()
            
            # Clean URL (remove tracking params)
            if '?' in url and 'srsltid' in url:
                url = url.split('?')[0]
            
            if not url or should_skip(url, row.get('LC20lb', '')):
                continue
            
            domain = extract_domain(url)
            if domain in seen_domains:
                continue
            seen_domains.add(domain)
            
            # Extract business name
            name = (
                row.get('VuuXrf') or         # Business name column
                row.get('LC20lb') or          # Title column
                ''
            ).strip()
            
            # Clean up name
            if ' | ' in name:
                name = name.split(' | ')[0]
            if ' - ' in name:
                name = name.split(' - ')[0]
            
            # Extract description/snippet
            description = (
                row.get('VwiC3b') or
                row.get('VwiC3b 2') or
                ''
            ).strip()
            
            businesses.append({
                'name': name,
                'url': url,
                'description': description,
                'domain': domain,
            })
    
    return businesses


def process_scraper_csv(input_path: str, output_path: str, city: str = "Unknown"):
    """
    Main processing function.
    Takes Instant Data Scraper CSV and outputs enriched leads.
    """
    print("\n" + "="*60)
    print("  AdBlume Scraper CSV Processor")
    print(f"  City: {city}")
    print("="*60)
    
    # Parse raw CSV
    businesses = parse_instant_data_scraper_csv(input_path)
    print(f"\n📊 Found {len(businesses)} unique businesses to process")
    
    # Initialize tools
    analyzer = WebsiteAnalyzer()
    message_gen = MessageGenerator()
    
    leads = []
    skipped_luxury = 0
    
    for i, biz in enumerate(businesses):
        print(f"\n[{i+1}/{len(businesses)}] {biz['name'][:40]}...")
        print(f"    URL: {biz['url'][:50]}")
        
        # Check for luxury brands in description
        is_reseller, brands = is_luxury_reseller(biz.get('description', ''))
        if is_reseller:
            print(f"    ⏭️  Skipping: sells {', '.join(brands[:3])}")
            skipped_luxury += 1
            continue
        
        # Enrich with website data
        print(f"    📡 Enriching...")
        enriched = analyzer.analyze(biz['url'])
        
        # Check website content for luxury brands too
        website_title = enriched.get('business_name', '')
        is_reseller2, brands2 = is_luxury_reseller(website_title)
        if is_reseller2:
            print(f"    ⏭️  Skipping: website mentions {', '.join(brands2[:3])}")
            skipped_luxury += 1
            continue
        
        lead = {
            'city': city,
            'business_name': enriched.get('business_name') or biz['name'],
            'website': biz['url'],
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
        print(f"    ✅ Score: {lead['score']} | Email: {lead['contact_email'] or 'none'}")
    
    # Sort by score
    leads.sort(key=lambda x: x['score'], reverse=True)
    
    # Save to CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone',
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions',
            'Instagram', 'City', 'Personalized Message'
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
                message_escaped
            ])
    
    # Summary
    print("\n" + "="*60)
    print("  📊 Summary")
    print("="*60)
    print(f"  Leads enriched: {len(leads)}")
    print(f"  Luxury resellers skipped: {skipped_luxury}")
    print(f"  Output: {output_path}")
    
    print("\n  🏆 Top Leads:")
    for lead in leads[:5]:
        print(f"    [{lead['score']}] {lead['business_name'][:35]} - {lead['contact_email'] or 'no email'}")
    
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Process Instant Data Scraper CSV")
    parser.add_argument("--input", "-i", required=True, help="Input CSV from scraper")
    parser.add_argument("--output", "-o", default=None, help="Output CSV path")
    parser.add_argument("--city", "-c", default="Unknown", help="City name for this data")
    
    args = parser.parse_args()
    
    # Default output path
    if not args.output:
        input_name = os.path.splitext(os.path.basename(args.input))[0]
        city_slug = args.city.lower().replace(',', '').replace(' ', '_').replace('.', '')
        args.output = os.path.join(project_root, 'leads_by_city', f'{city_slug}_leads.csv')
    
    # Ensure output dir exists
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    process_scraper_csv(args.input, args.output, args.city)


if __name__ == "__main__":
    main()
