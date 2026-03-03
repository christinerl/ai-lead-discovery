#!/usr/bin/env python3
"""
Search Runner for Sales Navigator
Human-in-the-Loop Mode: Opens Sales Nav, waits for user to apply filters, then scrapes.
"""

import asyncio
import json
import os
import random
from pathlib import Path
from typing import Dict, List

from playwright.async_api import Page
from linkedin_base import LinkedInAutomation, launch_linkedin_browser

from dotenv import load_dotenv
load_dotenv()


class SalesNavSearch(LinkedInAutomation):
    """Executes searches on LinkedIn Sales Navigator with HITL filtering."""
    
    async def run_search(self, page: Page, max_companies: int = 20) -> List[Dict]:
        """
        Human-in-the-Loop Search Mode:
        1. Opens Sales Nav Company Search
        2. Waits for user to apply filters
        3. Scrapes visible companies from the filtered results
        """
        # Navigate to blank company search
        print("\n" + "=" * 60)
        print("🔍 SALES NAVIGATOR - MANUAL FILTER MODE")
        print("=" * 60)
        
        await page.goto("https://www.linkedin.com/sales/search/company", timeout=60000)
        await asyncio.sleep(3)
        
        # Check for login
        if "login" in page.url.lower():
            print("\n⚠️  Not logged in. Please log in manually.")
            print("   Press ENTER when logged in...")
            input()
            await page.goto("https://www.linkedin.com/sales/search/company", timeout=60000)
            await asyncio.sleep(3)
        
        # Instructions for user
        print("\n📋 INSTRUCTIONS:")
        print("   1. Apply your filters in the browser:")
        print("      • Headquarters location (e.g., Cincinnati)")
        print("      • Company headcount: 1-10 and 11-50")
        print("      • Industry: Retail, Luxury Goods & Jewelry")
        print("   2. Wait for results to load")
        print("   3. Press ENTER here when ready to scrape")
        print("=" * 60)
        input("\n⏸️  Press ENTER when filters are applied... ")
        
        # Now scrape whatever is on the page
        print("\n[Search] Scraping filtered results...")
        
        # Check for CAPTCHA
        if await self.check_for_captcha(page):
            await self.wait_for_captcha_completion(page)
        
        companies = []
        max_pages = 3  # Limit pages to avoid rate limits
        
        for page_num in range(1, max_pages + 1):
            print(f"\n[Search] === Scanning Page {page_num} ===")
            await self.human_scroll(page)
            await asyncio.sleep(random.uniform(2, 4))
            
            # Extract companies
            company_cards = page.locator("li.artdeco-list__item")
            count = await company_cards.count()
            print(f"[Search] Found {count} company cards")
            
            for i in range(count):
                if len(companies) >= max_companies:
                    break
                    
                try:
                    card = company_cards.nth(i)
                    
                    # Get company name and URL
                    name_elem = card.locator("a[data-control-name='view_company_via_result_name']").first
                    if not await name_elem.is_visible():
                        name_elem = card.locator(".artdeco-entity-lockup__title a").first
                    
                    if not await name_elem.is_visible():
                        continue
                    
                    name = await name_elem.inner_text()
                    url = await name_elem.get_attribute("href")
                    
                    # Try to get headcount info
                    headcount = ""
                    try:
                        headcount_elem = card.locator("[class*='secondary-text']").first
                        if await headcount_elem.is_visible():
                            headcount = await headcount_elem.inner_text()
                    except:
                        pass
                    
                    companies.append({
                        "company_name": name.strip(),
                        "company_url": f"https://www.linkedin.com{url}" if url.startswith("/") else url,
                        "headcount": headcount.strip(),
                        "source": "SalesNav Search (HITL)"
                    })
                    
                except Exception as e:
                    continue
            
            if len(companies) >= max_companies:
                break
            
            # Try next page
            if page_num < max_pages:
                next_button = page.locator("button[aria-label='Next']")
                if await next_button.is_visible() and await next_button.is_enabled():
                    print(f"[Search] Going to page {page_num + 1}...")
                    await next_button.click()
                    await asyncio.sleep(random.uniform(3, 5))
                    try:
                        await page.wait_for_selector(".artdeco-list__item", timeout=10000)
                    except:
                        print("[Search] No more pages.")
                        break
                else:
                    print("[Search] No more pages.")
                    break
        
        print(f"\n[Search] ✓ Extracted {len(companies)} companies")
        return companies


async def run_search_session(query: str = "", city: str = ""):
    """Main search session - HITL mode ignores query/city params."""
    playwright, browser = await launch_linkedin_browser()
    page = await browser.new_page()
    
    searcher = SalesNavSearch()
    
    try:
        companies = await searcher.run_search(page, max_companies=20)
        
        # Save results
        output_path = Path(__file__).parent.parent / "state" / "discovered_companies.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(companies, f, indent=2)
        
        print(f"[Search] Saved to {output_path}")
        return companies
        
    finally:
        await browser.close()
        await playwright.stop()


if __name__ == "__main__":
    asyncio.run(run_search_session())
