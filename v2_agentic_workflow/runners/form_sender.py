#!/usr/bin/env python3
"""
FormSender Runner V2.1
Automates contact form submission using Playwright with:
- Smart field detection
- Retry logic (max 2 attempts)
- Domain deduplication
- Increased timeouts
"""

import asyncio
import json
import logging
import random
import re
import os
from pathlib import Path
from typing import Dict, Optional

from playwright.async_api import async_playwright, Page, BrowserContext

# Configure logging
logging.basicConfig(level=logging.INFO, format='[FormSender] %(message)s')
logger = logging.getLogger("FormSender")

# Configuration
MAX_RETRIES = int(os.getenv("FORM_MAX_RETRIES", "2"))
PAGE_TIMEOUT = int(os.getenv("FORM_TIMEOUT_MS", "45000"))

# Heuristics for field detection
FIELD_SELECTORS = {
    "name": [
        "input[name*='name']", "input[id*='name']", "input[placeholder*='Name']",
        "input[placeholder*='Nome']", "input[aria-label*='Name']",
        "input[name*='first_name']", "input[id*='firstname']"
    ],
    "email": [
        "input[type='email']", "input[name*='email']", "input[id*='email']",
        "input[placeholder*='Email']", "input[placeholder*='E-mail']"
    ],
    "subject": [
        "input[name*='subject']", "input[id*='subject']", "input[placeholder*='Subject']",
        "input[placeholder*='Oggetto']", "select[name*='subject']"
    ],
    "message": [
        "textarea", "input[name*='message']", "input[id*='message']",
        "input[placeholder*='Message']", "input[placeholder*='Messaggio']"
    ],
}

# CAPTCHA detection patterns
CAPTCHA_SELECTORS = [
    "iframe[src*='recaptcha']",
    "iframe[src*='hcaptcha']",
    "div.g-recaptcha",
    "div.h-captcha",
    "[data-sitekey]",
    "[class*='captcha']",
    "[id*='captcha']",
]

async def smart_fill(page: Page, field_type: str, value: str) -> bool:
    """Try to fill a field using heuristics."""
    selectors = FIELD_SELECTORS.get(field_type, [])
    
    for selector in selectors:
        try:
            element = await page.wait_for_selector(selector, state="visible", timeout=2000)
            if element:
                await element.fill(value)
                logger.info(f"  ✓ Filled {field_type}")
                return True
        except:
            continue
            
    # Fallback: Try identifying by label text
    try:
        if field_type == "name":
            await page.get_by_label(re.compile(r"Name|Nome", re.I)).fill(value)
        elif field_type == "email":
            await page.get_by_label(re.compile(r"Email|E-mail", re.I)).fill(value)
        elif field_type == "message":
            await page.get_by_label(re.compile(r"Message|Messaggio|Body", re.I)).fill(value)
        
        logger.info(f"  ✓ Filled {field_type} (via label)")
        return True
    except:
        pass
        
    logger.warning(f"  ✗ Could not find {field_type} field")
    return False

async def detect_captcha(page: Page) -> bool:
    """Detect if page has CAPTCHA."""
    for selector in CAPTCHA_SELECTORS:
        try:
            element = await page.query_selector(selector)
            if element and await element.is_visible():
                return True
        except:
            continue
    return False

async def wait_for_captcha_completion(page: Page, domain: str) -> bool:
    """Wait for user to manually solve CAPTCHA."""
    logger.warning(f"  ⚠️  CAPTCHA detected on {domain}!")
    logger.warning(f"  ⏸️  Please solve the CAPTCHA manually in the browser window.")
    logger.warning(f"  ⏸️  Press ENTER here when done (or type 'skip' to skip this form)...")
    
    # Use asyncio to wait for user input
    import sys
    loop = asyncio.get_event_loop()
    user_input = await loop.run_in_executor(None, sys.stdin.readline)
    
    if user_input.strip().lower() == 'skip':
        logger.info(f"  Skipping {domain} as requested.")
        return False
    
    logger.info(f"  ✓ CAPTCHA completed, continuing...")
    return True

async def process_form(context: BrowserContext, lead: Dict, attempt: int = 1) -> bool:
    """Process a single contact form with retry logic."""
    url = lead.get("contact_page_url")
    domain = lead.get("domain", "unknown")
    
    if not url:
        return False
        
    logger.info(f"Processing: {domain} (Attempt {attempt}/{MAX_RETRIES})")
    
    page = await context.new_page()
    try:
        await page.goto(url, timeout=PAGE_TIMEOUT)
        await page.wait_for_load_state("networkidle", timeout=10000)
        
        # Add random delay/mouse movement to look human
        await page.mouse.move(random.randint(0, 500), random.randint(0, 500))
        await asyncio.sleep(random.uniform(1, 2))
        
        # Fill fields
        await smart_fill(page, "name", "Christine Roesch")
        await smart_fill(page, "email", "info@teamadblume.com")
        
        # Subject (if applicable)
        subject = lead.get("subject", "Inquiry")
        await smart_fill(page, "subject", subject)

        # Message Body (required)
        message = lead.get("message", "")
        filled_msg = await smart_fill(page, "message", message)
        
        if not filled_msg:
            logger.error(f"  ✗ Failed to fill message body. Aborting.")
            return False

        # Auto-submit with smarter detection
        logger.info(f"  Submitting...")
        submit_text_regex = re.compile(r"Send|Submit|Invia|Contact|Contattaci|Message", re.I)
        try:
            submit_btn = page.locator("button, input[type='submit']").filter(
                has_text=submit_text_regex
            ).filter(
                has_not_text=re.compile(r"Search|Cerca", re.I)
            ).first
            
            if await submit_btn.is_visible(timeout=5000):
                await submit_btn.click()
            else:
                await page.click("button[type='submit'], input[type='submit']")
        except Exception:
            await page.click("button[type='submit'], input[type='submit']")

        await page.wait_for_timeout(3000)
        
        # Check for CAPTCHA after form submission
        if await detect_captcha(page):
            captcha_solved = await wait_for_captcha_completion(page, domain)
            if not captcha_solved:
                return False
            # Wait for form to actually submit after CAPTCHA
            await page.wait_for_timeout(3000)
        
        logger.info(f"  ✓ Form submitted for {domain}")
        return True
        
    except Exception as e:
        logger.error(f"  ✗ Error: {str(e)[:100]}")
        return False
    finally:
        await page.close()

async def run_async(leads: list[Dict], headless: bool = False):
    """Main async runner with deduplication and retry logic."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless, slow_mo=50)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 720}
        )
        
        results = []
        seen_domains = set()
        sent_count = 0
        failed_count = 0
        skipped_count = 0
        
        for lead in leads:
            if lead.get("contact_method") != "form":
                results.append(lead)
                continue
            
            domain = lead.get("domain", "").lower().replace("www.", "")
            
            # Duplicate check
            if domain in seen_domains:
                logger.info(f"⊘ Skipping duplicate domain: {domain}")
                lead["form_status"] = "duplicate"
                skipped_count += 1
                results.append(lead)
                continue
            
            seen_domains.add(domain)
            
            # Try with retries
            success = False
            for attempt in range(1, MAX_RETRIES + 1):
                success = await process_form(context, lead, attempt)
                if success:
                    break
                elif attempt < MAX_RETRIES:
                    logger.info(f"  Retrying in 5s...")
                    await asyncio.sleep(5)
            
            if success:
                lead["form_status"] = "sent"
                sent_count += 1
                
                # Log to sent_log.json
                try:
                    from utils import log_sent_outreach
                    log_sent_outreach(lead)
                except Exception as e:
                    logger.error(f"Failed to log to sent_log: {e}")
            else:
                lead["form_status"] = "failed"
                failed_count += 1
            
            results.append(lead)
        
        await browser.close()
        
        # Summary report
        logger.info(f"\n{'='*40}")
        logger.info(f"FORM SUMMARY")
        logger.info(f"  Sent: {sent_count}")
        logger.info(f"  Failed: {failed_count}")
        logger.info(f"  Skipped: {skipped_count} (duplicates)")
        logger.info(f"{'='*40}")
        
        return results

def run(leads: list[Dict], headless: bool = False) -> list[Dict]:
    """Entry point for orchestrator."""
    return asyncio.run(run_async(leads, headless))

if __name__ == "__main__":
    state_dir = Path(__file__).parent.parent / "state"
    input_path = state_dir / "outreach_ready.json"
    
    if input_path.exists():
        with open(input_path, "r") as f:
            leads = json.load(f)
        
        test_leads = [l for l in leads if l.get("contact_method") == "form"][:1]
        
        if test_leads:
            run(test_leads, headless=False)
        else:
            print("No form leads found in state file.")
    else:
        print("No input file found.")
