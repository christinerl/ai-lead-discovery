#!/usr/bin/env python3
"""
Connection Sender Runner
Sends personalized LinkedIn connection requests with anti-detection.
"""

import asyncio
import json
import random
import csv
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List

from playwright.async_api import Page
from linkedin_base import LinkedInAutomation, launch_linkedin_browser

from dotenv import load_dotenv
load_dotenv()

DRY_RUN = os.getenv("DRY_RUN", "True").lower() == "true"


class ConnectionSender(LinkedInAutomation):
    """Sends LinkedIn connection requests with personalized messages."""
    
    async def send_connection(self, page: Page, lead: Dict) -> str:
        """
        Send a connection request to a profile.
        Returns: 'sent', 'already_connected', 'pending', 'skipped', 'failed'
        """
        profile_url = lead.get("profile_url", "")
        message = lead.get("message", "")
        first_name = lead.get("first_name", "")
        
        if not profile_url:
            return "skipped"
        
        # Check if already contacted
        if self.is_profile_seen(profile_url):
            print(f"[LinkedIn] ⊘ Already contacted: {profile_url}")
            return "duplicate"
        
        # Check daily limit
        if not self.can_send_connection():
            print(f"[LinkedIn] ⚠️ Daily connection limit reached ({self.connection_count})")
            return "limit_reached"
        
        try:
            # Navigate to profile
            print(f"[LinkedIn] Visiting profile: {first_name}...")
            await page.goto(profile_url, timeout=30000)
            await asyncio.sleep(random.uniform(2, 4))
            
            # Human-like behavior
            await self.human_mouse_move(page)
            await self.human_scroll(page)
            
            # Check for CAPTCHA
            if await self.check_for_captcha(page):
                await self.wait_for_captcha_completion(page)
            
            self.profile_view_count += 1
            
            if DRY_RUN:
                print(f"[LinkedIn] [DRY RUN] Would send connection to {first_name}")
                print(f"[LinkedIn] [DRY RUN] Message: {message[:100]}...")
                return "dry_run"
            
            # Find and click Connect button
            connect_btn = page.locator("button:has-text('Connect')").first
            
            # Check if button exists
            if not await connect_btn.is_visible(timeout=5000):
                # Try "More" menu
                more_btn = page.locator("button:has-text('More')").first
                if await more_btn.is_visible():
                    print(f"[LinkedIn] Connect not found, checking 'More' menu for {first_name}...")
                    await more_btn.click()
                    await asyncio.sleep(1)
                    connect_btn = page.locator("[data-control-name='connect'], button:has-text('Connect')").last
                
            # If still not visible, check other states
            if not await connect_btn.is_visible(timeout=3000):
                if await page.locator("text=Pending").is_visible():
                    print(f"[LinkedIn] ⏳ Pending request exists for {first_name}")
                    return "pending"
                if await page.locator("text=Message").is_visible():
                    print(f"[LinkedIn] ✓ Already connected with {first_name}")
                    return "already_connected"
                print(f"[LinkedIn] ⊘ No Connect button found for {first_name}")
                return "skipped"

            
            # Click Connect
            await connect_btn.click()
            await asyncio.sleep(random.uniform(1, 2))
            
            # Look for "Add a note" button
            add_note_btn = page.locator("button:has-text('Add a note')")
            if await add_note_btn.is_visible(timeout=3000):
                await add_note_btn.click()
                await asyncio.sleep(random.uniform(0.5, 1))
                
                # Find message textarea and fill
                textarea = page.locator("textarea[name='message']")
                if await textarea.is_visible():
                    # Ensure message is under 300 chars
                    if len(message) > 300:
                        message = message[:297] + "..."
                    await textarea.fill(message)
                    await asyncio.sleep(random.uniform(0.5, 1))
            
            # Click Send
            send_btn = page.locator("button:has-text('Send')")
            if await send_btn.is_visible(timeout=3000):
                await send_btn.click()
                await asyncio.sleep(random.uniform(1, 2))
                
                self.connection_count += 1
                self._save_seen_profile(profile_url)
                
                print(f"[LinkedIn] ✓ Connection sent to {first_name} ({self.connection_count}/{os.getenv('DAILY_CONNECTIONS', 20)})")
                
                # Check for break
                await self.check_should_break()
                
                return "sent"
            else:
                print(f"[LinkedIn] ✗ Send button not found for {first_name}")
                return "failed"
                
        except Exception as e:
            print(f"[LinkedIn] ✗ Error sending to {first_name}: {str(e)[:100]}")
            return "failed"


async def run_connection_campaign(leads: List[Dict]):
    """Run connection campaign for a list of leads."""
    playwright, browser = await launch_linkedin_browser()
    page = await browser.new_page()
    
    sender = ConnectionSender()
    results = []
    
    try:
        # First, check if logged in
        await page.goto("https://www.linkedin.com/feed/")
        await asyncio.sleep(3)
        
        if "login" in page.url.lower():
            print("\n" + "="*50)
            print("⚠️  Not logged into LinkedIn!")
            print("⏸️  Please log in manually in the browser.")
            print("⏸️  Press ENTER when logged in...")
            print("="*50)
            input()
        
        print(f"\n[LinkedIn] Starting connection campaign with {len(leads)} leads...")
        print(f"[LinkedIn] Daily limit: {os.getenv('DAILY_CONNECTIONS', 20)} connections")
        print(f"[LinkedIn] DRY_RUN: {DRY_RUN}\n")
        
        for i, lead in enumerate(leads):
            print(f"\n--- Lead {i+1}/{len(leads)} ---")
            
            # Send connection
            status = await sender.send_connection(page, lead)
            lead["connection_status"] = status
            lead["timestamp"] = datetime.now().isoformat()
            results.append(lead)
            
            # Stop if limit reached
            if status == "limit_reached":
                print("[LinkedIn] Stopping: daily limit reached.")
                break
            
            # Human delay between connections
            if status in ("sent", "dry_run"):
                await sender.human_delay("connection")
        
        # Summary
        sent = len([r for r in results if r.get("connection_status") == "sent"])
        dry_run = len([r for r in results if r.get("connection_status") == "dry_run"])
        failed = len([r for r in results if r.get("connection_status") in ("failed", "skipped")])
        
        print("\n" + "="*50)
        print("CONNECTION CAMPAIGN SUMMARY")
        print(f"  Sent: {sent}")
        print(f"  Dry Run: {dry_run}")
        print(f"  Failed/Skipped: {failed}")
        print("="*50)
        
    finally:
        await browser.close()
        await playwright.stop()
    
    return results


def run(leads: List[Dict]) -> List[Dict]:
    """Entry point for orchestrator."""
    return asyncio.run(run_connection_campaign(leads))


if __name__ == "__main__":
    # Test with sample leads
    test_leads = [
        {
            "first_name": "Test",
            "profile_url": "https://www.linkedin.com/in/test-profile/",
            "message": "Hi Test, I noticed your beautiful jewelry work. At AdBlume, we help premium jewelry brands with AI-enhanced photography. Would love to connect!"
        }
    ]
    run(test_leads)
