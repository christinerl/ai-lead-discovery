#!/usr/bin/env python3
"""
Profile Scraper Runner
Navigates to company pages on Sales Navigator to find decision makers.
"""

import asyncio
import json
import os
import random
from pathlib import Path
from typing import Dict, List
import re

from playwright.async_api import Page
from linkedin_base import LinkedInAutomation, launch_linkedin_browser

from dotenv import load_dotenv
load_dotenv()

# Decision Maker Priority (regex)
TARGET_TITLES = os.getenv("TARGET_TITLES", "Owner,Founder,CEO,Creative Director,Marketing Director").split(",")
TITLE_REGEX = re.compile("|".join([t.strip() for t in TARGET_TITLES]), re.I)

class ProfileScraper(LinkedInAutomation):
    """Finds decision makers on company 'People' pages."""
    
    async def find_decision_maker(self, page: Page, company: Dict) -> Dict:
        """Find a decision maker for a given company."""
        company_url = company.get("company_url", "")
        if not company_url:
            return None
            
        # Sales Nav company URLs usually look like: /sales/company/12345
        print(f"[Profile] Navigating to company page: {company_url}")
        await page.goto(company_url, timeout=60000)
        await asyncio.sleep(random.uniform(4, 6))
        
        # Validation: check for jewelry keywords across the entire visible page content
        # This prevents reaching out to non-relevant companies while avoiding false negatives
        page_text = await page.locator("body").inner_text()
        
        # Broad keyword list including international variations
        jewelry_keywords = [
            "jewelry", "jeweller", "jeweler", "jewellery", "gems", "diamond", 
            "necklace", "earring", "bracelet", "gold", "fine jewelry", "atelier",
            "accessories", "luxury", "boutique", "stones", "pearls", "bijoux"
        ]
        
        if not any(k in page_text.lower() for k in jewelry_keywords):
            print(f"[Profile] ⚠️ Skipping: Industry mismatch (No jewelry keywords found on page)")
            return None

        # Click on "All employees" link directly on the About page (as seen in screenshot)
        # This is more reliable than constructing the /people URL which gets malformed with query params
        all_employees_link = page.get_by_role("link", name=re.compile(r"All employees", re.I))
        
        if await all_employees_link.is_visible():
            print(f"[Profile] Found 'All employees' link. Clicking...")
            await all_employees_link.click()
            await asyncio.sleep(random.uniform(3, 5))
        else:
            # Fallback: try clicking any link with employees count like "All employees (3)"
            employees_link = page.locator("a:has-text('employees')")
            if await employees_link.count() > 0:
                print(f"[Profile] Found employees link via fallback. Clicking...")
                await employees_link.first.click()
                await asyncio.sleep(random.uniform(3, 5))
            else:
                print(f"[Profile] ⚠️ No employees link found on page")
                return None
            
        # Wait for results in Lead search view
        try:
            await page.wait_for_selector("[data-view-name='search-results'], .search-results, .artdeco-list", timeout=15000)
        except:
            pass

        await self.human_scroll(page)
        await asyncio.sleep(2)
        
        # Find person links that lead to sales/lead profiles
        person_links = page.locator("a[href*='/sales/lead/'], a[href*='/sales/people/']")
        count = await person_links.count()
        print(f"[Profile] Found {count} person links")
        
        # Try to find a valid person and click into their profile
        for i in range(min(count, 10)):
            try:
                link = person_links.nth(i)
                
                if not await link.is_visible():
                    continue
                
                link_text = await link.inner_text()
                profile_href = await link.get_attribute("href")
                
                # CRITICAL FIX: Skip "View profile", navigation, etc
                skip_patterns = ["view profile", "view", "employees", "jewelry", "company", "save", "message"]
                if any(p in link_text.lower() for p in skip_patterns):
                    print(f"[Profile] Skipping non-name link: '{link_text}'")
                    continue
                    
                # Must look like a name (Firstname Lastname)
                if not link_text or len(link_text.split()) < 2:
                    continue
                if not profile_href or "/sales/" not in profile_href:
                    continue
                
                # CLICK INTO PROFILE for clean extraction
                print(f"[Profile] Attempting to visit profile: {link_text}")
                
                # Try to get href first in case we need to navigate directly
                profile_href = await link.get_attribute("href")
                if profile_href and not profile_href.startswith("http"):
                    profile_href = f"https://www.linkedin.com{profile_href}"

                try:
                    # Try clicking
                    await link.click()
                    # Wait for either URL change or a specific lead element
                    await page.wait_for_url(re.compile(r"/sales/(lead|people)/"), timeout=7000)
                except:
                    # Fallback: Navigate directly if click failed to trigger URL change
                    if profile_href:
                        print(f"[Profile] Click failed to navigate, trying direct goto...")
                        await page.goto(profile_href, timeout=30000)
                    else:
                        continue
                
                await asyncio.sleep(random.uniform(2, 4))
                await self.human_scroll(page)
                
                # Extract name from profile page (more reliable)
                name_elem = page.locator("[data-anonymize='person-name'], .profile-topcard-person-entity__name, h1").first
                full_name = await name_elem.inner_text() if await name_elem.is_visible() else link_text
                full_name = full_name.strip()
                
                # Extract title/headline from profile
                title_elem = page.locator("[data-anonymize='headline'], .profile-topcard-person-entity__title, [class*='headline']").first
                title = await title_elem.inner_text() if await title_elem.is_visible() else "Decision Maker"
                title = title.strip().split('\n')[0]  # Get first line only
                
                # Clean title: remove "at Company Name" or "· Company Name"
                company_name = company.get("company_name", "")
                if company_name:
                    title = re.sub(f" (at|@|·|\|) {re.escape(company_name)}.*", "", title, flags=re.I).strip()
                
                # Get profile URL
                profile_url = page.url
                
                first_name = full_name.split()[0] if full_name else "there"
                last_name = " ".join(full_name.split()[1:]) if len(full_name.split()) > 1 else ""
                
                print(f"[Profile] ✓ Success: {full_name} | {title}")
                
                return {
                    "first_name": first_name,
                    "last_name": last_name,
                    "title": title,
                    "profile_url": profile_url,
                    "company_name": company.get("company_name"),
                    "source": "LinkedIn Scraper"
                }

            except Exception as e:
                print(f"[Profile] Error processing link {i}: {str(e)[:100]}")
                # Go back to employees list if we're stuck
                if "/sales/company/" not in page.url and "/sales/search/people" not in page.url:
                    await page.go_back()
                continue
                
        print("[Profile] ⚠️ No valid employees found.")
        return None



async def run_scraping_session(companies: List[Dict]):
    """Process a list of companies to find decision makers."""
    playwright, browser = await launch_linkedin_browser()
    page = await browser.new_page()
    
    scraper = ProfileScraper()
    leads = []
    
    try:
        # Check login
        await page.goto("https://www.linkedin.com/sales/home")
        await asyncio.sleep(3)
        
        for company in companies:
            print(f"\n[Profile] Searching for decision maker at {company.get('company_name')}...")
            lead = await scraper.find_decision_maker(page, company)
            
            if lead:
                leads.append(lead)
                
            # Anti-detection delay
            await scraper.human_delay("profile")
            
            if len(leads) >= 20: # Limit to 20 leads per session
                break
                
        # Save leads
        output_path = Path(__file__).parent.parent / "state" / "scraped_leads.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=2)
            
        print(f"\n[Scraper] Found {len(leads)} decision makers. Saved to {output_path}")
        return leads
        
    finally:
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    # Test with discovered companies if available
    discovered_path = Path(__file__).parent.parent / "state" / "discovered_companies.json"
    if discovered_path.exists():
        with open(discovered_path, "r") as f:
            companies = json.load(f)
        asyncio.run(run_scraping_session(companies))
    else:
        print("No discovered companies found. Run search_runner.py first.")
