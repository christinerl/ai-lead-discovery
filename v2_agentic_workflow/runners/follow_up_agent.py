#!/usr/bin/env python3
"""
Follow-Up Agent Runner
Identifies leads due for follow-up and generates/sends the next touchpoint.
"""

import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict

# Try importing LLMs
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

from email_sender import send_smtp_email
from message_agent import CTA_VARIANTS, get_cta_variant

# Configure logging
logging.basicConfig(level=logging.INFO, format='[FollowUp] %(message)s')
logger = logging.getLogger("FollowUp")

STATE_DIR = Path(__file__).parent.parent / "state"
SENT_LOG_PATH = STATE_DIR / "sent_log.json"

# --- FOLLOW-UP PROMPTS ---

FOLLOW_UP_PROMPTS = {
    2: """You are the Creative Director at AdBlume. You are writing Touch 2 (The Bump) to a jewelry brand owner.
You sent them a personalized email 3 days ago and they haven't replied.

YOUR GOAL:
A very short, friendly nudge. No re-pitching everything. Just a "briefly checking in" vibe.
Mention that you're still a fan of their work but wanted to make sure your last note didn't get buried.

THE BRAND:
{brand_name} ({domain})

CTA INSTRUCTION:
End with exactly this CTA: "{cta_instruction}"

RULES:
1. No hyphens.
2. Under 80 words.
3. Warm, human, empathetic.
4. Sign off as "Christine".
""",
    3: """You are the Creative Director at AdBlume. You are writing Touch 3 (Social Proof) to a jewelry brand owner.
It's been 7 days since your first email.

YOUR GOAL:
Build credibility by mentioning AdBlume's global reach. 
"We've been working with several artisan jewelers in the USA, Germany, Italy, and Uruguay to help them scale their visuals without the high cost of traditional shoots."

THE BRAND:
{brand_name} ({domain})

CTA INSTRUCTION:
End with exactly this CTA: "{cta_instruction}"

RULES:
1. No hyphens.
2. Under 100 words.
3. Professional and confident.
4. Sign off as "Christine".
""",
    4: """You are the Creative Director at AdBlume. You are writing Touch 4 (The Break-up) to a jewelry brand owner.
It's been 14 days since your first email.

YOUR GOAL:
A respectful close. "I won't keep filling your inbox... clearly the timing might not be right."
Leave the door open for future collaboration.

THE BRAND:
{brand_name} ({domain})

RULES:
1. No hyphens.
2. Under 60 words.
3. No pressure, very respectful.
4. Sign off as "Christine".
"""
}

def generate_follow_up_message(lead: Dict, touch: int) -> Dict:
    """Generate follow-up message using Gemini 3.1 Flash-Lite (preferred) or OpenAI."""
    openai_key = os.getenv("OPENAI_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY")
    
    variant = lead.get("cta_variant", "A")
    cta_instruction = CTA_VARIANTS.get(variant, CTA_VARIANTS["A"])
    
    prompt_template = FOLLOW_UP_PROMPTS.get(touch)
    if not prompt_template:
        return None
        
    prompt = prompt_template.format(
        brand_name=lead.get("brand_name"),
        domain=lead.get("domain"),
        cta_instruction=cta_instruction
    )
    
    # --- Choice 1: Gemini 3.1 Flash-Lite ---
    if HAS_GEMINI and google_key:
        try:
            genai.configure(api_key=google_key)
            model = genai.GenerativeModel('models/gemini-3.1-flash-lite-preview')
            
            full_prompt = f"{prompt}\n\nTASK: Write the touch {touch} follow-up for {lead.get('brand_name')}. Return ONLY the message body."
            response = model.generate_content(full_prompt)
            message = response.text.strip()
            
            subject = f"Re: {lead.get('subject')}" if lead.get("subject") else f"Following up re: {lead.get('brand_name')}"
            return {"subject": subject, "message": message}
        except Exception as e:
            logger.error(f"Gemini Follow-up Generation Failed: {e}")

    # --- Choice 2: OpenAI ---
    if HAS_OPENAI and openai_key:
        try:
            client = OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": f"Write the touch {touch} follow-up for {lead.get('brand_name')}."}
                ],
                temperature=0.7,
                max_tokens=200
            )
            message = response.choices[0].message.content
            subject = f"Re: {lead.get('subject')}" if lead.get("subject") else f"Following up re: {lead.get('brand_name')}"
            return {"subject": subject, "message": message}
        except Exception as e:
            logger.error(f"OpenAI Follow-up Generation Failed: {e}")
            
    return None

def run(dry_run: bool = True):
    """Main runner for Follow-Up Agent."""
    if not SENT_LOG_PATH.exists():
        logger.info("No sent_log.json found. Nothing to follow up on.")
        return
        
    with open(SENT_LOG_PATH, "r", encoding="utf-8") as f:
        log = json.load(f)
        
    now = datetime.utcnow()
    today_str = now.strftime("%Y-%m-%d")
    
    # Calculate how many were already sent today
    sent_today = sum(1 for entry in log if entry.get("sent_at", "").startswith(today_str))
    daily_limit = int(os.getenv("DAILY_EMAIL_LIMIT", "40"))
    
    logger.info(f"Emails sent today: {sent_today}/{daily_limit}")
    
    if sent_today >= daily_limit and not dry_run:
        logger.warning(f"Daily limit of {daily_limit} reached. Skipping follow-ups today.")
        return

    updated_log = list(log) # Work on a copy
    leads_to_follow_up = []
    
    # Identify leads due for follow-up (same logic as before)
    # ... but sorting by date to be fair
    log_sorted = sorted(log, key=lambda x: x["sent_at"])
    
    seen_domains = set()
    for entry in reversed(log_sorted): # Look at latest state for each domain
        domain = entry["domain"]
        if domain in seen_domains:
            continue
        seen_domains.add(domain)
        
        if entry.get("reply_received"):
            continue
            
        sent_at = datetime.fromisoformat(entry["sent_at"].replace("Z", ""))
        days_since_sent = (now - sent_at).days
        current_touch = entry.get("touch", 1)
        next_touch = current_touch + 1
        
        if next_touch > 4:
            continue
            
        should_follow_up = False
        if next_touch == 2 and days_since_sent >= 3:
            should_follow_up = True
        elif next_touch == 3 and days_since_sent >= 7:
            should_follow_up = True
        elif next_touch == 4 and days_since_sent >= 14:
            should_follow_up = True
            
        if should_follow_up:
            leads_to_follow_up.append((entry, next_touch))

    # Reverse back to process oldest first
    leads_to_follow_up.reverse()
    
    logger.info(f"Found {len(leads_to_follow_up)} leads due for follow-up.")
    
    sent_count = 0
    available_slots = daily_limit - sent_today
    
    for lead_entry, touch in leads_to_follow_up:
        if not dry_run and sent_count >= available_slots:
            logger.warning("Hit daily limit during follow-ups. Stopping.")
            break
            
        logger.info(f"Generating touch {touch} for {lead_entry['domain']}...")
        content = generate_follow_up_message(lead_entry, touch)
        
        if content:
            if dry_run:
                logger.info(f"[DRY RUN] Touch {touch} for {lead_entry['email']}")
                logger.info(f"Subject: {content['subject']}")
                # print(f"Body: {content['message']}")
            else:
                success = send_smtp_email(lead_entry["email"], content["subject"], content["message"])
                if success:
                    # Log the new touch
                    new_entry = dict(lead_entry)
                    new_entry["sent_at"] = datetime.utcnow().isoformat() + "Z"
                    new_entry["touch"] = touch
                    new_entry["subject"] = content["subject"]
                    updated_log.append(new_entry)
                    sent_count += 1
                    
                    # Periodic save in case of crash/interruption
                    with open(SENT_LOG_PATH, "w", encoding="utf-8") as f:
                        json.dump(updated_log, f, indent=2, ensure_ascii=False)
                    
                    # Throttle
                    import time
                    import random
                    time.sleep(random.randint(30, 45))

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    run(dry_run=True)
