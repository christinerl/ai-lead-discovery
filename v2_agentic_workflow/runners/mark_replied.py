import json
import sys
from pathlib import Path

SENT_LOG_PATH = Path(__file__).parent.parent / "state" / "sent_log.json"

def mark_replied(domain_to_find: str):
    if not SENT_LOG_PATH.exists():
        print("No sent_log.json found.")
        return
        
    domain_to_find = domain_to_find.lower().replace("www.", "")
    
    with open(SENT_LOG_PATH, "r", encoding="utf-8") as f:
        log = json.load(f)
        
    found = False
    for entry in log:
        if entry["domain"].lower().replace("www.", "") == domain_to_find:
            entry["reply_received"] = True
            found = True
            
    if found:
        with open(SENT_LOG_PATH, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
        print(f"✅ Success: All entries for {domain_to_find} marked as 'replied'. Follow-ups stopped.")
    else:
        print(f"❌ Error: Domain {domain_to_find} not found in sent_log.json")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python mark_replied.py <domain.com>")
    else:
        mark_replied(sys.argv[1])
