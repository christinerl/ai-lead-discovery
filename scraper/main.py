#!/usr/bin/env python3
"""
Lead Discovery MVP - Main Entry Point
Finds USA jewelry stores/chains via Google and enriches their data.
"""

import argparse
import csv
import sqlite3
import os
import sys
from datetime import datetime

# Add parent (project root) to path for imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from scraper.sources.google import GoogleSearchScraper
from enrichment.website_analyzer import WebsiteAnalyzer
from enrichment.message_generator import MessageGenerator
from lead_scoring import score_lead


def init_database(db_path: str):
    """Initialize SQLite database."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name TEXT,
            website TEXT UNIQUE,
            google_title TEXT,
            google_description TEXT,
            location TEXT,
            platform TEXT,
            estimated_sku_count INTEGER,
            contact_email TEXT,
            phone TEXT,
            social_instagram TEXT,
            social_facebook TEXT,
            has_ecommerce BOOLEAN,
            has_contact_form BOOLEAN,
            contact_page_url TEXT,
            luxury_brand_mention_count INTEGER,
            is_luxury_reseller BOOLEAN,
            score INTEGER DEFAULT 0,
            status TEXT DEFAULT 'new',
            created_at TEXT,
            updated_at TEXT
        )
    """)

    # Lightweight migration for existing DBs (SQLite doesn't support IF NOT EXISTS for columns).
    for col, typ in [
        ("has_contact_form", "BOOLEAN"),
        ("contact_page_url", "TEXT"),
        ("luxury_brand_mention_count", "INTEGER"),
        ("is_luxury_reseller", "BOOLEAN"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE leads ADD COLUMN {col} {typ}")
        except sqlite3.OperationalError:
            # Column already exists.
            pass
    
    conn.commit()
    return conn


def save_lead(conn, lead: dict):
    """Save or update a lead in the database."""
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    
    try:
        cursor.execute("""
	            INSERT INTO leads (
	                business_name, website, google_title, google_description,
	                location, platform, estimated_sku_count, contact_email,
	                phone, social_instagram, social_facebook, has_ecommerce,
	                has_contact_form, contact_page_url, luxury_brand_mention_count,
	                is_luxury_reseller, score, status, created_at, updated_at
	            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
	        """, (
            lead.get('business_name'),
            lead.get('website'),
            lead.get('google_title'),
            lead.get('google_description'),
            lead.get('location'),
            lead.get('platform'),
            lead.get('estimated_sku_count'),
            lead.get('contact_email'),
            lead.get('phone'),
            lead.get('social_instagram'),
            lead.get('social_facebook'),
            lead.get('has_ecommerce'),
            lead.get('has_contact_form'),
            lead.get('contact_page_url'),
            lead.get('luxury_brand_mention_count'),
            lead.get('is_luxury_reseller'),
            lead.get('score', 0),
            lead.get('status', 'new'),
            now,
            now
        ))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # Duplicate website
        return False


def export_to_csv(conn, output_path: str):
    """Export all leads to CSV with personalized messages."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT business_name, website, contact_email, phone, location,
               platform, estimated_sku_count, has_ecommerce, has_contact_form,
               contact_page_url, luxury_brand_mention_count, is_luxury_reseller,
               score, social_instagram, social_facebook, status
        FROM leads
        ORDER BY score DESC
    """)
    
    rows = cursor.fetchall()
    
    # Generate personalized messages
    message_gen = MessageGenerator()
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Business Name', 'Website', 'Email', 'Phone', 'Location',
            'Platform', 'SKU Count', 'Has E-commerce', 'ICP Score',
            'Has Contact Form', 'Contact Page', 'Luxury Mentions', 'Is Luxury Reseller',
            'Instagram', 'Facebook', 'Status', 'Personalized Message'
        ])
        
        for row in rows:
            # Build lead dict for message generation
            lead = {
                'business_name': row[0],
                'website': row[1],
                'contact_email': row[2],
                'platform': row[5],
                'estimated_sku_count': row[6],
                'score': row[12],
                'social_instagram': row[13],
            }
            message = message_gen.generate_message(lead)
            # Escape newlines for CSV
            message_escaped = message.replace('\n', ' | ')
            writer.writerow(list(row) + [message_escaped])
    
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description="Lead Discovery MVP for AdBlume")
    parser.add_argument("--query", default="fine jewelry store chain USA", 
                        help="Search query")
    parser.add_argument("--location", default="USA", help="Target location")
    parser.add_argument("--limit", type=int, default=50, 
                        help="Maximum number of leads to find")
    parser.add_argument("--output", default="leads.csv", 
                        help="Output CSV file path")
    parser.add_argument("--db", default="leads.db", 
                        help="SQLite database path")
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  AdBlume Lead Discovery MVP")
    print("  Finding USA Jewelry Chains")
    print("="*60 + "\n")
    
    # Initialize database
    db_path = os.path.join(os.path.dirname(__file__), '..', args.db)
    conn = init_database(db_path)
    
    # Initialize scrapers
    google_scraper = GoogleSearchScraper()
    website_analyzer = WebsiteAnalyzer()
    
    # Build search queries for different jewelry chain patterns
    queries = [
        f"{args.query}",
        f"jewelry store {args.location} multiple locations",
        f"fine jewelry boutique {args.location}",
        f"independent jewelry store {args.location}",
        f"family owned jewelry store {args.location}",
    ]
    
    all_results = []
    seen_domains = set()
    
    print(f"📊 Searching with {len(queries)} query variations...")
    
    for query in queries:
        if len(all_results) >= args.limit:
            break
            
        print(f"\n🔍 Query: '{query}'")
        results = google_scraper.search(query, num_results=min(20, args.limit - len(all_results)))
        
        for result in results:
            domain = google_scraper.extract_domain(result.get('url', ''))
            if domain and domain not in seen_domains:
                seen_domains.add(domain)
                all_results.append(result)
    
    print(f"\n✅ Found {len(all_results)} unique domains")
    
    # Enrich each result
    print("\n📊 Enriching leads...")
    
    leads_saved = 0
    
    for i, result in enumerate(all_results):
        url = result.get('url', '')
        if not url:
            continue
            
        print(f"  [{i+1}/{len(all_results)}] Analyzing: {url[:60]}...")
        
        # Enrich with website data
        enriched = website_analyzer.analyze(url)
        
        # Build lead record
        lead = {
            'business_name': enriched.get('business_name') or result.get('title', ''),
            'website': url,
            'google_title': result.get('title', ''),
            'google_description': result.get('description', ''),
            'location': args.location,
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
        
        # Calculate ICP score (includes disqualification rules)
        score_result = score_lead(lead)
        lead['score'] = score_result.score
        if score_result.disqualified:
            # Keep the DB clean: if we can't outreach (or it violates ICP gates),
            # don't store it as a lead.
            continue
        
        # Save to database
        if save_lead(conn, lead):
            leads_saved += 1
    
    # Export to CSV
    output_path = os.path.join(os.path.dirname(__file__), '..', args.output)
    total_exported = export_to_csv(conn, output_path)
    
    print("\n" + "="*60)
    print(f"  ✅ Complete!")
    print(f"  📊 New leads saved: {leads_saved}")
    print(f"  📄 Total leads in CSV: {total_exported}")
    print(f"  📁 Output: {output_path}")
    print("="*60 + "\n")
    
    conn.close()


if __name__ == "__main__":
    main()
