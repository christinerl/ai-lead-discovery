import json
import os
from datetime import datetime
from pathlib import Path

STATE_DIR = Path(__file__).parent.parent / "state"

def log_sent_outreach(lead: dict, touch: int = 1):
    """
    Logs a successful outreach to state/sent_log.json
    """
    log_path = STATE_DIR / "sent_log.json"
    
    # Try to load existing log
    log = []
    if log_path.exists():
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                log = json.load(f)
        except:
            log = []
            
    # Prepare entry
    research = lead.get("research_context", {})
    entry = {
        "domain": lead.get("domain"),
        "email": lead.get("contact_email"),
        "city": lead.get("city", "Unknown"),
        "brand_name": research.get("brand_name") or lead.get("business_name") or lead.get("source"),
        "sent_at": datetime.utcnow().isoformat() + "Z",
        "touch": touch,
        "cta_variant": lead.get("cta_variant", "A"),
        "sent_from": lead.get("sent_from"),
        "reply_received": False,
        "subject": lead.get("subject"),
        "icp_status": lead.get("icp_status")
    }
    
    log.append(entry)
    
    # Save log
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
