#!/usr/bin/env python3
"""
Workflow Orchestrator
Runs the full v2 agentic workflow: Input → ICP Filter → Enrichment → Research → Message → Export
"""

import argparse
import csv
import json
import os
from pathlib import Path
from dotenv import load_dotenv

# Import runners
from input_loader import run as run_input_loader
from icp_filter import run as run_icp_filter
from enrichment import run as run_enrichment
from website_research import run as run_research
from message_agent import run as run_message
from form_sender import run as run_form_sender


def prioritize_leads(leads: list[dict]) -> list[dict]:
    """
    Prioritize leads by ICP status.
    Order: ICP Match (highest priority) → Potential Fit → Others
    """
    priority_order = {
        "ICP Match": 0,
        "Potential Fit": 1,
    }
    
    def get_priority(lead):
        status = lead.get("icp_status", "")
        return priority_order.get(status, 99)
    
    sorted_leads = sorted(leads, key=get_priority)
    
    icp_match_count = len([l for l in sorted_leads if l.get("icp_status") == "ICP Match"])
    potential_fit_count = len([l for l in sorted_leads if l.get("icp_status") == "Potential Fit"])
    
    print(f"[Priority] Sorted leads: {icp_match_count} ICP Match, {potential_fit_count} Potential Fit")
    
    return sorted_leads


def export_to_csv(leads: list[dict], output_path: Path):
    """Export leads to CSV for outreach."""
    if not leads:
        print("[Export] No leads to export")
        return
    
    # Sort leads by contact_method
    leads.sort(key=lambda x: x.get("contact_method", ""))
    
    fieldnames = [
        "domain", "business_name", "website", "city",
        "contact_method", "contact_email", "contact_page_url",
        "social_instagram", "platform", "icp_status",
        "subject", "message", "form_status", "email_status"
    ]
    
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            row = {
                "domain": lead.get("domain", ""),
                "business_name": lead.get("research_context", {}).get("brand_name", lead.get("source", "")),
                "website": lead.get("website", ""),
                "city": lead.get("city", ""),
                "contact_method": lead.get("contact_method", ""),
                "contact_email": lead.get("contact_email", ""),
                "contact_page_url": lead.get("contact_page_url", ""),
                "social_instagram": lead.get("social_instagram", ""),
                "platform": lead.get("platform", ""),
                "icp_status": lead.get("icp_status", ""),
                "subject": lead.get("subject", ""),
                "message": lead.get("message", "").replace("\n", "\\n"),
                "form_status": lead.get("form_status", ""),
                "email_status": lead.get("email_status", "")
            }
            writer.writerow(row)
    
    print(f"[Export] Saved {len(leads)} leads to {output_path}")


def run_workflow(input_csv: Path, city: str = "Unknown"):
    """Run the full workflow."""
    load_dotenv()
    base_dir = Path(__file__).parent.parent
    state_dir = base_dir / "state"
    cities_dir = base_dir / "Cities"
    
    state_dir.mkdir(parents=True, exist_ok=True)
    cities_dir.mkdir(parents=True, exist_ok=True)
    
    seen_domains_path = state_dir / "seen_domains.csv"
    if not seen_domains_path.exists():
        with open(seen_domains_path, "w", encoding="utf-8", newline="") as f:
            f.write("domain\n")
    
    print("=" * 60)
    print(f"ADBLUME LEAD FACTORY v2 - Processing {city}")
    print("=" * 60)
    
    # Resume logic: Check for existing state files to skip steps
    researched_path = state_dir / "researched_leads.json"
    enriched_path = state_dir / "enriched_leads.json"
    qualified_path = state_dir / "qualified_leads.json"
    
    researched = []
    enriched = []
    qualified = []
    
    # Try to resume from Researched
    if researched_path.exists():
        print(f"[RESUME] Found {researched_path}, skipping Steps 1-4.")
        with open(researched_path, "r", encoding="utf-8") as f:
            researched = json.load(f)
            
    # If not, try to resume from Enriched
    elif enriched_path.exists():
        print(f"[RESUME] Found {enriched_path}, skipping Steps 1-3.")
        with open(enriched_path, "r", encoding="utf-8") as f:
            enriched = json.load(f)
            
    # If not, try to resume from Qualified
    elif qualified_path.exists():
        print(f"[RESUME] Found {qualified_path}, skipping Steps 1-2.")
        with open(qualified_path, "r", encoding="utf-8") as f:
            qualified = json.load(f)
            
    # Execute steps based on what's missing
    
    if not researched:
        if not enriched:
            if not qualified:
                # Step 1: Input Loader
                print("\n[STEP 1/6] Loading and normalizing CSV...")
                raw_leads = run_input_loader(input_csv, seen_domains_path, city)
                if not raw_leads:
                    print("No new leads to process. Exiting.")
                    return
                
                # Step 2: ICP Filter
                print("\n[STEP 2/6] Filtering by ICP...")
                qualified, disqualified = run_icp_filter(raw_leads)
                
                # Save intermediate filtering results
                with open(state_dir / "qualified_leads.json", "w", encoding="utf-8") as f:
                    json.dump(qualified, f, indent=2, ensure_ascii=False)
                with open(state_dir / "disqualified_leads.json", "w", encoding="utf-8") as f:
                    json.dump(disqualified, f, indent=2, ensure_ascii=False)
            
            if not qualified:
                print("No qualified leads after ICP filter. Exiting.")
                return

            # Step 3: Enrichment
            print("\n[STEP 3/6] Enriching with contact info...")
            enriched = run_enrichment(qualified)
            
            # Save enriched leads
            with open(state_dir / "enriched_leads.json", "w", encoding="utf-8") as f:
                json.dump(enriched, f, indent=2, ensure_ascii=False)
        
        # Step 4: Website Research
        print("\n[STEP 4/6] Researching brands...")
        researched = run_research(enriched)
        
        # Save researched leads
        with open(state_dir / "researched_leads.json", "w", encoding="utf-8") as f:
            json.dump(researched, f, indent=2, ensure_ascii=False)
    
    # Step 5: Message Generation
    print("\n[STEP 5/7] Generating outreach messages...")
    outreach_ready = run_message(researched)
    
    # Prioritize leads (ICP Match first, then Potential Fit)
    print("\n[STEP 5.5/7] Prioritizing leads...")
    outreach_ready = prioritize_leads(outreach_ready)
    
    # Step 6: Form Automation (Optional/Headful)
    skip_forms = os.getenv("SKIP_FORMS", "False").lower() == "true"
    if skip_forms:
        print("\n[STEP 6/7] Skipping contact forms (SKIP_FORMS=True)...")
    else:
        print("\n[STEP 6/7] Auto-filling contact forms...")
        try:
            # Verify contact_method="form" leads exist
            form_leads = [l for l in outreach_ready if l.get("contact_method") == "form"]
            if form_leads:
                print(f"[FormSender] Found {len(form_leads)} leads for form submission.")
                # Run in headful mode so user can see/approve
                outreach_ready = run_form_sender(outreach_ready, headless=False)
            else:
                print("[FormSender] No form leads to process.")
        except Exception as e:
            print(f"[FormSender] Error during automation: {e}")

    # Step 7: Email Sending (Fully Automated / SMTP)
    print("\n[STEP 7/7] Sending emails...")
    try:
        from email_sender import run as run_email_sender
        
        dry_run = os.getenv("DRY_RUN", "True").lower() == "true"
        outreach_ready = run_email_sender(outreach_ready, dry_run=dry_run)
    except ImportError:
        print("[EmailSender] Module or python-dotenv not found, skipping.")
    except Exception as e:
        print(f"[EmailSender] Error during email automation: {e}")

    # Export to CSV (updated to include status)
    print("\n[EXPORT] Saving results...")
    output_csv = cities_dir / f"{city.replace(' ', '_')}.csv"
    export_to_csv(outreach_ready, output_csv)
    
    # Outreach Stats
    forms_sent = len([l for l in outreach_ready if l.get('form_status') == 'sent'])
    forms_failed = len([l for l in outreach_ready if l.get('form_status') == 'failed'])
    emails_sent = len([l for l in outreach_ready if l.get('email_status') == 'sent'])
    emails_failed = len([l for l in outreach_ready if l.get('email_status') in ('failed', 'blocked')])
    
    print("\n" + "=" * 60)
    print("WORKFLOW COMPLETE")
    print(f"  Input leads:     {len(raw_leads) if 'raw_leads' in locals() else 'Skipped'}")
    print(f"  Qualified:       {len(qualified) if 'qualified' in locals() else 'Skipped'}")
    print(f"  With contact:    {len([l for l in enriched if l.get('contact_method') not in ('none', 'error')]) if 'enriched' in locals() else 'Skipped'}")
    print(f"  Outreach ready:  {len(outreach_ready)}")
    print(f"  Forms:           {forms_sent} sent / {forms_failed} failed")
    print(f"  Emails:          {emails_sent} sent / {emails_failed} failed")
    print(f"  Output file:     {output_csv}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run AdBlume Lead Factory v2 Workflow")
    parser.add_argument("input_csv", type=Path, nargs='?', help="Path to input CSV from Google scraper")
    parser.add_argument("--city", type=str, default="Unknown", help="City name for this batch")
    parser.add_argument("--follow-up", action="store_true", help="Run only the follow-up agent")
    
    args = parser.parse_args()

    if args.follow_up:
        from follow_up_agent import run as run_follow_up
        import os
        from dotenv import load_dotenv
        load_dotenv()
        dry_run = os.getenv("DRY_RUN", "True").lower() == "true"
        run_follow_up(dry_run=dry_run)
        import sys
        sys.exit(0)
    
    if not args.input_csv:
        parser.print_help()
        sys.exit(0)
    
    if not args.input_csv.exists():
        print(f"ERROR: Input file not found: {args.input_csv}")
        sys.exit(1)
    
    run_workflow(args.input_csv, args.city)
