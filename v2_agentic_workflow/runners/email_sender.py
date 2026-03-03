#!/usr/bin/env python3
"""
EmailSender Runner V2.1
Automates outreach email sending using SMTP with:
- Throttling (30-45s delay)
- Daily limit (warm-up mode)
- Duplicate detection
- Improved email validation
"""

import json
import logging
import smtplib
import os
import time
import re
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from typing import Dict, List

# Configure logging
logging.basicConfig(level=logging.INFO, format='[EmailSender] %(message)s')
logger = logging.getLogger("EmailSender")

# Regex patterns for invalid emails (JS libraries, image files, etc.)
INVALID_EMAIL_PATTERNS = [
    r'@\d+\.\d+',           # Version numbers like @1.8.1
    r'\.png$', r'\.jpg$', r'\.jpeg$', r'\.gif$', r'\.webp$', r'\.svg$',
    r'\.pdf$', r'\.zip$', r'\.mp4$',
    r'^bootstrap@', r'^slick-carousel@', r'^arrive@', r'^core@',
    r'^simple-parallax-js@', r'^handlebars@', r'^intl-segmenter@',
]

def is_valid_email(email: str) -> bool:
    """Validate email address and filter out junk."""
    if not email:
        return False
    
    # Basic format check
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return False
    
    # Check against invalid patterns
    for pattern in INVALID_EMAIL_PATTERNS:
        if re.search(pattern, email, re.I):
            return False
    
    return True

def send_smtp_email(to_email: str, subject: str, message_body: str, sender_email: str = None, sender_password: str = None) -> bool:
    """Send an email via SMTP using provided credentials."""
    smtp_server = os.getenv("SMTP_SERVER", "smtppro.zoho.eu")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    use_ssl = os.getenv("SMTP_USE_SSL", "True").lower() == "true"
    
    sender_email = sender_email or os.getenv("SENDER_EMAIL", "info@teamadblume.com")
    sender_password = sender_password or os.getenv("SENDER_PASSWORD")

    if not sender_password:
        logger.error(f"SENDER_PASSWORD not provided for {sender_email}. Skipping email.")
        return False

    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = f"Christine (AdBlume) <{sender_email}>"
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Proper newline handling for SMTP
        body = message_body.replace("\\n", "\n")
        msg.attach(MIMEText(body, 'plain'))

        # Connect and send (SSL for Zoho, TLS for Gmail)
        if use_ssl:
            with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
                server.login(sender_email, sender_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.send_message(msg)
            
        logger.info(f"✓ Sent email to {to_email}")
        return True
    except smtplib.SMTPResponseException as e:
        if e.smtp_code == 550:
            logger.error(f"✗ Zoho blocked email to {to_email}: {e.smtp_error}")
            return "blocked"
        logger.error(f"✗ Failed to send to {to_email}: {e}")
        return False
    except Exception as e:
        logger.error(f"✗ Failed to send to {to_email}: {e}")
        return False

def run(leads: List[Dict], dry_run: bool = True) -> List[Dict]:
    """
    Main runner for EmailSender V2.1.
    Features:
    - Duplicate email detection
    - Daily limit (warm-up)
    - Throttling (30-45s delay)
    """
    # Load config from environment
    delay_min = int(os.getenv("EMAIL_DELAY_MIN_SECONDS", "30"))
    delay_max = int(os.getenv("EMAIL_DELAY_MAX_SECONDS", "45"))
    
    # Support multiple sender accounts separated by comma
    sender_emails_raw = os.getenv("SENDER_EMAIL", "info@teamadblume.com")
    sender_passwords_raw = os.getenv("SENDER_PASSWORD", "")
    
    sender_emails = [e.strip() for e in sender_emails_raw.split(",") if e.strip()]
    sender_passwords = [p.strip() for p in sender_passwords_raw.split(",") if p.strip()]
    
    # Support individual limits (e.g., 40,30)
    sender_limits_raw = os.getenv("SENDER_LIMITS", "")
    if sender_limits_raw:
        sender_limits_list = [int(l.strip()) for l in sender_limits_raw.split(",") if l.strip()]
    else:
        # Fallback to general DAILY_EMAIL_LIMIT split equally
        total_limit = int(os.getenv("DAILY_EMAIL_LIMIT", "50"))
        sender_limits_list = [total_limit] * len(sender_emails)
    
    if not sender_emails or not sender_passwords:
        logger.error("No valid SENDER_EMAIL or SENDER_PASSWORD found.")
        return leads
        
    # Create a map of sender -> {password, limit, count_today}
    sender_config = {}
    from datetime import datetime
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Pre-calculate what has already been sent today from the log
    sent_log_path = Path("state/sent_log.json")
    already_sent_counts = {}
    sent_domains = set() # Track ALL domains ever sent to
    
    if sent_log_path.exists():
        try:
            with open(sent_log_path, "r") as f:
                log_data = json.load(f)
                for entry in log_data:
                    # Daily limits check
                    if entry.get("sent_at", "").startswith(today_str):
                        from_email = entry.get("sent_from", sender_emails[0])
                        already_sent_counts[from_email] = already_sent_counts.get(from_email, 0) + 1
                    
                    # Persistence Check: Global domain deduplication
                    domain = entry.get("domain")
                    if domain:
                        sent_domains.add(domain.lower())
        except Exception as e:
            logger.error(f"Error reading sent_log: {e}")

    for i, email in enumerate(sender_emails):
        password = sender_passwords[i] if i < len(sender_passwords) else sender_passwords[-1]
        limit = sender_limits_list[i] if i < len(sender_limits_list) else sender_limits_list[-1]
        sender_config[email] = {
            "password": password,
            "limit": limit,
            "sent_today": already_sent_counts.get(email, 0)
        }
    
    valid_senders = sender_emails
    sender_index = 0
    
    results = []
    sent_count = 0
    skipped_count = 0
    failed_count = 0
    blocked_senders = set()
    
    # Track leads processed in THIS batch to prevent intra-batch duplicates
    seen_emails_this_batch = set()
    
    for lead in leads:
        email = lead.get("contact_email", "")
        domain = lead.get("domain", "")
        
        if lead.get("contact_method") == "email" and email:
            # Persistent Cross-Batch Domain Check
            if domain and domain.lower() in sent_domains:
                logger.info(f"⊘ Skipping (Already sent previously): {domain}")
                lead["email_status"] = "already_sent"
                skipped_count += 1
                results.append(lead)
                continue

            # Duplicate check for THIS specific batch
            if email.lower() in seen_emails_this_batch:
                logger.info(f"⊘ Skipping duplicate in batch: {email}")
                lead["email_status"] = "duplicate"
                skipped_count += 1
                results.append(lead)
                continue
            
            if not is_valid_email(email):
                logger.warning(f"⊘ Skipping invalid email: {email}")
                lead["email_status"] = "invalid"
                skipped_count += 1
                results.append(lead)
                continue
            
            # Find the next available sender that hasn't hit its limit and isn't blocked
            current_sender_email = None
            start_index = sender_index
            while True:
                candidate_email = valid_senders[sender_index]
                config = sender_config[candidate_email]
                
                if candidate_email not in blocked_senders and config["sent_today"] < config["limit"]:
                    current_sender_email = candidate_email
                    break
                
                sender_index = (sender_index + 1) % len(valid_senders)
                if sender_index == start_index:
                    break
            
            if not current_sender_email:
                logger.warning("All sender accounts have hit their limit or are blocked.")
                lead["email_status"] = "limit_reached"
                results.append(lead)
                continue
                
            config = sender_config[current_sender_email]
            sender_password = config["password"]
            
            seen_emails_this_batch.add(email.lower())
            subject = lead.get("subject", "Inquiry")
            body = lead.get("message", "")
            
            if dry_run:
                formatted_body = body.replace("\\n", "\n")
                logger.info(f"--- [DRY RUN] ---")
                logger.info(f"From: {current_sender_email} (Today: {config['sent_today']}/{config['limit']})")
                logger.info(f"To: {email}")
                logger.info(f"Subject: {subject}")
                logger.info(f"-----------------")
                lead["email_status"] = "dry_run"
            else:
                result = send_smtp_email(email, subject, body, current_sender_email, sender_password)
                if result == "blocked":
                    logger.error(f"Sender {current_sender_email} is blocked. Removing.")
                    blocked_senders.add(current_sender_email)
                    lead["email_status"] = "failed"
                    failed_count += 1
                elif result:
                    lead["email_status"] = "sent"
                    lead["sent_from"] = current_sender_email
                    sent_count += 1
                    config["sent_today"] += 1
                    
                    try:
                        from utils import log_sent_outreach
                        log_sent_outreach(lead)
                    except Exception as e:
                        logger.error(f"Failed to log: {e}")
                    
                    # Throttling
                    delay = random.randint(delay_min, delay_max)
                    logger.info(f"   Waiting {delay}s before next email...")
                    time.sleep(delay)
                else:
                    lead["email_status"] = "failed"
                    failed_count += 1
            
            sender_index = (sender_index + 1) % len(valid_senders)
            results.append(lead)
        else:
            results.append(lead)

    # Summary report
    logger.info(f"\n{'='*40}")
    logger.info(f"EMAIL SUMMARY")
    logger.info(f"  Sent: {sent_count}")
    logger.info(f"  Skipped: {skipped_count} (duplicates/invalid)")
    logger.info(f"  Failed: {failed_count}")
    logger.info(f"  Blocked Senders: {len(blocked_senders)}")
    logger.info(f"  Remaining in batch: {len([l for l in results if l.get('email_status') in ('limit_reached', 'blocked')])}")
    logger.info(f"{'='*40}")
    
    return results

if __name__ == "__main__":
    # Simple CLI test
    test_leads = [{
        "contact_method": "email",
        "contact_email": "test@example.com",
        "subject": "Hello",
        "message": "This is a test message."
    }]
    run(test_leads, dry_run=True)
