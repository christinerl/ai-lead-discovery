import json
from pathlib import Path
from collections import defaultdict

SENT_LOG_PATH = Path(__file__).parent.parent / "state" / "sent_log.json"

def run():
    if not SENT_LOG_PATH.exists():
        print("No sent_log.json found.")
        return
        
    with open(SENT_LOG_PATH, "r", encoding="utf-8") as f:
        log = json.load(f)
        
    stats = {
        "A": {"sent": 0, "replies": 0},
        "B": {"sent": 0, "replies": 0}
    }
    
    # We only count touch 1 for A/B conversion baseline, 
    # but we can also track overall.
    
    for entry in log:
        variant = entry.get("cta_variant", "A")
        if entry["touch"] == 1:
            stats[variant]["sent"] += 1
            if entry.get("reply_received"):
                stats[variant]["replies"] += 1
                
    print("\n" + "="*40)
    print("ADBLUME A/B TEST REPORT (Touch 1)")
    print("="*40)
    
    for var, data in stats.items():
        name = "15-min chat" if var == "A" else "2 free samples"
        sent = data["sent"]
        replies = data["replies"]
        rate = (replies / sent * 100) if sent > 0 else 0
        print(f"Variant {var} ({name}):")
        print(f"  Sent:    {sent}")
        print(f"  Replies: {replies}")
        print(f"  Rate:    {rate:.1f}%")
        print("-" * 20)
        
    total_sent = sum(d["sent"] for d in stats.values())
    print(f"Total Sent: {total_sent}")
    print("="*40 + "\n")

if __name__ == "__main__":
    run()
