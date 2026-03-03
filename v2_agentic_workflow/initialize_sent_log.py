import csv
import json
from pathlib import Path
from datetime import datetime

STATE_DIR = Path("state")
CITIES_DIR = Path("Cities")
SENT_LOG_PATH = STATE_DIR / "sent_log.json"

def get_cta_variant(domain: str) -> str:
    """Stable hash matching current message_agent logic."""
    stable_hash = sum(ord(c) for c in domain)
    return "A" if stable_hash % 2 == 0 else "B"

def run():
    sent_leads = []
    
    # Process Cincinnati (Sent Feb 6, 2026)
    cinc_path = CITIES_DIR / "Cincinnati.csv"
    if cinc_path.exists():
        with open(cinc_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("email_status") == "sent":
                    sent_leads.append({
                        "domain": row["domain"],
                        "email": row["contact_email"],
                        "city": "Cincinnati",
                        "brand_name": row["business_name"],
                        "sent_at": "2026-02-06T15:00:00Z", # Estimated time
                        "touch": 1,
                        "cta_variant": "A", # Cincinnati was all Variant A
                        "reply_received": False,
                        "subject": row["subject"],
                        "icp_status": row["icp_status"]
                    })
    
    # Process Arizona (Sent Feb 12, 2026)
    az_path = CITIES_DIR / "Arizona.csv"
    if az_path.exists():
        with open(az_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("email_status") == "sent":
                    # For Arizona, detect variant from message content
                    msg = row.get("message", "")
                    variant = "B" if "2 free product samples" in msg else "A"
                    
                    sent_leads.append({
                        "domain": row["domain"],
                        "email": row["contact_email"],
                        "city": "Arizona",
                        "brand_name": row["business_name"],
                        "sent_at": "2026-02-12T21:00:00Z", # Today
                        "touch": 1,
                        "cta_variant": variant,
                        "reply_received": False,
                        "subject": row["subject"],
                        "icp_status": row["icp_status"]
                    })

    # Save to sent_log.json
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(SENT_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(sent_leads, f, indent=2, ensure_ascii=False)
    
    print(f"Initialized sent_log.json with {len(sent_leads)} entries.")

if __name__ == "__main__":
    run()
