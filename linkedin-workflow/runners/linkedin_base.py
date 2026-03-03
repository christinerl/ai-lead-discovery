#!/usr/bin/env python3
"""
LinkedIn Browser Automation Base
Provides common utilities for LinkedIn automation with anti-detection measures.
"""

import asyncio
import random
import os
import csv
from pathlib import Path
from datetime import datetime
from playwright.async_api import async_playwright, Page, BrowserContext

# Load config
from dotenv import load_dotenv
load_dotenv()

# Configuration
DELAY_PROFILE_MIN = int(os.getenv("DELAY_PROFILE_VIEW_MIN", "30"))
DELAY_PROFILE_MAX = int(os.getenv("DELAY_PROFILE_VIEW_MAX", "90"))
DELAY_CONNECTION_MIN = int(os.getenv("DELAY_CONNECTION_MIN", "60"))
DELAY_CONNECTION_MAX = int(os.getenv("DELAY_CONNECTION_MAX", "180"))
BREAK_AFTER = int(os.getenv("BREAK_AFTER_ACTIONS", "5"))
BREAK_MIN = int(os.getenv("BREAK_DURATION_MIN_MINUTES", "5"))
BREAK_MAX = int(os.getenv("BREAK_DURATION_MAX_MINUTES", "10"))
DAILY_CONNECTIONS = int(os.getenv("DAILY_CONNECTIONS", "20"))
DAILY_PROFILE_VIEWS = int(os.getenv("DAILY_PROFILE_VIEWS", "50"))


class LinkedInAutomation:
    """Base class for LinkedIn browser automation with anti-detection."""
    
    def __init__(self):
        self.action_count = 0
        self.connection_count = 0
        self.profile_view_count = 0
        self.state_dir = Path(__file__).parent.parent / "state"
        self.seen_profiles = self._load_seen_profiles()
    
    def _load_seen_profiles(self) -> set:
        """Load previously contacted profiles."""
        seen_path = self.state_dir / "seen_profiles.csv"
        seen = set()
        if seen_path.exists():
            with open(seen_path, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    seen.add(row.get("profile_url", ""))
        return seen
    
    def _save_seen_profile(self, profile_url: str):
        """Save a profile as contacted."""
        seen_path = self.state_dir / "seen_profiles.csv"
        with open(seen_path, "a", newline="") as f:
            f.write(f"{profile_url}\n")
        self.seen_profiles.add(profile_url)
    
    async def human_delay(self, action_type: str = "profile"):
        """Wait with human-like random delay."""
        if action_type == "profile":
            delay = random.randint(DELAY_PROFILE_MIN, DELAY_PROFILE_MAX)
        elif action_type == "connection":
            delay = random.randint(DELAY_CONNECTION_MIN, DELAY_CONNECTION_MAX)
        else:
            delay = random.randint(10, 30)
        
        print(f"[LinkedIn] Waiting {delay}s...")
        await asyncio.sleep(delay)
    
    async def take_break(self):
        """Take a longer break after N actions."""
        break_minutes = random.randint(BREAK_MIN, BREAK_MAX)
        print(f"[LinkedIn] Taking a {break_minutes} minute break...")
        await asyncio.sleep(break_minutes * 60)
        self.action_count = 0
    
    async def check_should_break(self):
        """Check if we need to take a break."""
        self.action_count += 1
        if self.action_count >= BREAK_AFTER:
            await self.take_break()
    
    async def human_scroll(self, page: Page):
        """Scroll like a human."""
        scroll_amount = random.randint(200, 600)
        await page.mouse.wheel(0, scroll_amount)
        await asyncio.sleep(random.uniform(0.5, 1.5))
    
    async def human_mouse_move(self, page: Page):
        """Random mouse movements."""
        x = random.randint(100, 800)
        y = random.randint(100, 600)
        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.2, 0.5))
    
    async def check_for_captcha(self, page: Page) -> bool:
        """Check if CAPTCHA or verification is present."""
        captcha_selectors = [
            "text=security verification",
            "text=Let's do a quick security check",
            "[data-test-modal-id='security-verification']",
            "iframe[src*='captcha']",
        ]
        for selector in captcha_selectors:
            try:
                if await page.locator(selector).is_visible(timeout=2000):
                    return True
            except:
                pass
        return False
    
    async def wait_for_captcha_completion(self, page: Page):
        """Pause for manual CAPTCHA solving."""
        print("\n" + "="*50)
        print("⚠️  CAPTCHA/VERIFICATION DETECTED!")
        print("⏸️  Please solve it manually in the browser.")
        print("⏸️  Press ENTER here when done...")
        print("="*50)
        input()
        print("✓ Continuing...")
    
    def can_send_connection(self) -> bool:
        """Check if we're within daily connection limit."""
        return self.connection_count < DAILY_CONNECTIONS
    
    def can_view_profile(self) -> bool:
        """Check if we're within daily profile view limit."""
        return self.profile_view_count < DAILY_PROFILE_VIEWS
    
    def is_profile_seen(self, profile_url: str) -> bool:
        """Check if profile was already contacted."""
        return profile_url in self.seen_profiles


async def launch_linkedin_browser():
    """Launch browser with anti-detection settings."""
    playwright = await async_playwright().start()
    
    # Use persistent context to maintain login
    user_data_dir = Path.home() / ".linkedin-automation"
    user_data_dir.mkdir(exist_ok=True)
    
    browser = await playwright.chromium.launch_persistent_context(
        user_data_dir=str(user_data_dir),
        headless=False,
        slow_mo=50,
        viewport={"width": 1280, "height": 800},
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
        ]
    )
    
    return playwright, browser


if __name__ == "__main__":
    # Test browser launch
    async def test():
        playwright, browser = await launch_linkedin_browser()
        page = await browser.new_page()
        await page.goto("https://www.linkedin.com")
        print("Browser launched. Check if logged in.")
        input("Press ENTER to close...")
        await browser.close()
        await playwright.stop()
    
    asyncio.run(test())
