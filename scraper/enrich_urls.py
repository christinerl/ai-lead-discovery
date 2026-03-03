#!/usr/bin/env python3
"""
Simple Lead Enricher
Takes a list of jewelry store URLs and enriches them with contact info and personalized messages.
Use this for manual lead discovery while search engines are unreliable.
"""

import argparse
import csv
import os
import sys

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from enrichment.website_analyzer import WebsiteAnalyzer
from enrichment.message_generator import MessageGenerator
from lead_scoring import score_lead


def enrich_urls(urls: list, output_path: str):
    """
    Enrich a list of URLs and output to CSV with personalized messages.
    """
    print("\n" + "="*60)
    print("  AdBlume Lead Enricher")
    print("="*60 + "\n")
    
    analyzer = WebsiteAnalyzer()
    message_gen = MessageGenerator()
    
    leads = []
    
    for i, url in enumerate(urls):
        url = url.strip()
        if not url or url.startswith('#'):
            continue
            
        if not url.startswith('http'):
            url = 'https://' + url
        
        print(f"[{i+1}/{len(urls)}] Analyzing: {url[:50]}...")
        
        # Enrich
        enriched = analyzer.analyze(url)
        
        lead = {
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
        }
        
        # Score (includes disqualification rules)
        score_result = score_lead(lead)
        if score_result.disqualified:
            continue
        lead['score'] = score_result.score
        
        # Generate message
        lead['personalized_message'] = message_gen.generate_message(lead)
        
        leads.append(lead)
    
    # Sort by score
    leads.sort(key=lambda x: x['score'], reverse=True)
    
    # Export to CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone', 
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions',
            'Instagram', 'Facebook', 'Personalized Message'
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
                lead['social_facebook'] or '',
                message_escaped
            ])
    
    print(f"\n✅ Enriched {len(leads)} leads")
    print(f"📁 Output: {output_path}")
    
    # Print summary
    print("\n📊 Top 5 Leads by Score:")
    for lead in leads[:5]:
        print(f"  [{lead['score']}] {lead['business_name'][:40]} - {lead['contact_email'] or 'no email'}")


def main():
    parser = argparse.ArgumentParser(description="Enrich jewelry store URLs with contact info")
    parser.add_argument("--urls", nargs='+', help="List of URLs to enrich")
    parser.add_argument("--file", help="Path to text file with URLs (one per line)")
    parser.add_argument("--output", default="leads_enriched.csv", help="Output CSV path")
    
    args = parser.parse_args()
    
    urls = []
    
    if args.urls:
        urls.extend(args.urls)
    
    if args.file:
        with open(args.file, 'r') as f:
            urls.extend(f.readlines())
    
    if not urls:
        # Default test URLs
        print("No URLs provided. Running with test examples...")
        urls = [
            "https://www.longsjewelers.com",
            "https://www.hamiltonjewelers.com", 
            "https://www.razny.com",
            "https://www.brombergs.com",
            "https://www.leemichaels.com",
        ]
    
    output_path = os.path.join(os.path.dirname(__file__), '..', args.output)
    enrich_urls(urls, output_path)


if __name__ == "__main__":
    main()
