#!/usr/bin/env python3
"""
LinkedIn Workflow Orchestrator
Runs the full LinkedIn outreach pipeline.
"""

import argparse
import asyncio
import json
import csv
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List

from dotenv import load_dotenv
load_dotenv()

# Import runners
from message_generator import run as run_message_generator
from connection_sender import run as run_connection_sender
from search_runner import run_search_session
from profile_scraper import run_scraping_session
from company_research import run as run_company_research


def load_leads_from_csv(csv_path: Path) -> List[Dict]:
    """Load leads from CSV file."""
    leads = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            leads.append(dict(row))
    return leads


def load_leads_from_json(json_path: Path) -> List[Dict]:
    """Load leads from JSON file."""
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def export_results(leads: List[Dict], output_path: Path):
    """Export results to CSV."""
    fieldnames = [
        "first_name", "last_name", "title", "company_name",
        "profile_url", "company_website", "message",
        "connection_status", "timestamp"
    ]
    
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead)
    
    print(f"[Export] Saved {len(leads)} leads to {output_path}")


def prioritize_leads(leads: List[Dict]) -> List[Dict]:
    """Prioritize leads by title (decision maker priority)."""
    priority_titles = {
        "owner": 1, "founder": 1, "ceo": 1, "co-founder": 1,
        "creative director": 2, "design director": 2,
        "marketing director": 3, "head of marketing": 3,
        "e-commerce director": 4, "digital director": 4
    }
    
    def get_priority(lead):
        title = lead.get("title", "").lower()
        for key, priority in priority_titles.items():
            if key in title:
                return priority
        return 99
    
    return sorted(leads, key=get_priority)


def run_workflow(input_file: Path = None, query: str = "jewelry", city: str = ""):
    """Run the full LinkedIn workflow."""
    base_dir = Path(__file__).parent.parent
    output_dir = base_dir / "output"
    state_dir = base_dir / "state"
    output_dir.mkdir(exist_ok=True)
    state_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("ADBLUME LINKEDIN WORKFLOW")
    if city:
        print(f"TARGET CITY: {city}")
    print("=" * 60)
    
    leads = []
    
    # Step 1: Data Acquisition
    if input_file and input_file.exists():
        print(f"\n[STEP 1/6] Loading leads from file: {input_file}")
        if input_file.suffix == ".json":
            leads = load_leads_from_json(input_file)
        else:
            leads = load_leads_from_csv(input_file)
    else:
        # Live Search Mode
        print(f"\n[STEP 1/6] Starting Live Search on Sales Navigator")
        print(f"           Query: '{query}' + City: '{city or 'Any'}'")
        companies = asyncio.run(run_search_session(query, city))
        
        if not companies:
            print("No companies found. Exiting.")
            return

        print(f"\n[STEP 2/6] Finding decision makers for {len(companies)} companies...")
        leads = asyncio.run(run_scraping_session(companies))
    
    if not leads:
        print("No leads found to process. Exiting.")
        return
        
    print(f"[Status] {len(leads)} leads ready for processing.")
    
    # Step 3: Research
    print("\n[STEP 3/6] Researching company websites for personalizaton...")
    leads = run_company_research(leads)
    
    # Step 4: Prioritize
    print("\n[STEP 4/6] Prioritizing by decision maker role...")
    leads = prioritize_leads(leads)
    
    # Step 5: Generate messages
    print("\n[STEP 5/6] Generating personalized messages...")
    leads = run_message_generator(leads)
    
    # Step 6: Send connections
    print("\n[STEP 6/6] Sending connection requests...")
    results = run_connection_sender(leads)
    
    # Export
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = output_dir / f"linkedin_outreach_{timestamp}.csv"
    export_results(results, output_file)
    
    # Summary
    sent = len([r for r in results if r.get("connection_status") == "sent"])
    dry_run = len([r for r in results if r.get("connection_status") == "dry_run"])
    failed = len([r for r in results if r.get("connection_status") in ("failed", "skipped")])
    
    print("\n" + "=" * 60)
    print("WORKFLOW COMPLETE")
    print(f"  Total leads: {len(leads)}")
    print(f"  Connections sent: {sent}")
    print(f"  Dry run: {dry_run}")
    print(f"  Failed/Skipped: {failed}")
    print(f"  Output: {output_file}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run LinkedIn Outreach Workflow")
    parser.add_argument("--file", type=Path, help="Path to leads file (CSV or JSON)")
    parser.add_argument("--query", type=str, default="jewelry", help="Search query for live search")
    parser.add_argument("--city", type=str, default="", help="Target city for variety (e.g., 'New York', 'Los Angeles')")
    
    args = parser.parse_args()
    
    if args.file and not args.file.exists():
        print(f"ERROR: Input file not found: {args.file}")
        exit(1)
    
    run_workflow(args.file, args.query, args.city)

