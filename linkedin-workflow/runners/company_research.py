#!/usr/bin/env python3
"""
Company Research Runner (LinkedIn Edition)
Visits company websites to extract personalization hooks.
"""

import asyncio
import json
import os
import random
import re
from pathlib import Path
from typing import Dict, List

from playwright.async_api import async_playwright, Page

def clean_text(text: str) -> str:
    if not text: return ""
    return re.sub(r'\s+', ' ', text).strip()

async def research_website(url: str) -> Dict:
    """Visit a website and grab some keywords for a hook."""
    if not url or "example.com" in url:
        return {"hook": "beautiful jewelry collection"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            print(f"[Research] Visiting: {url}")
            await page.goto(url, timeout=30000, wait_until="networkidle")
            
            # Grab title and first few paragraphs
            title = await page.title()
            body_text = await page.evaluate("document.body.innerText")
            lines = [l.strip() for l in body_text.split("\n") if len(l.strip()) > 20][:10]
            context = " ".join(lines).lower()
            
            research = {
                "brand_name": title.split("|")[0].split("-")[0].strip(),
                "materials": [],
                "specialty": "",
                "hook": ""
            }
            
            # Simple keyword matching
            materials = ["gold", "diamond", "silver", "platinum", "sapphire", "emerald", "pearl"]
            research["materials"] = [m for m in materials if m in context]
            
            specialties = ["engagement", "wedding", "necklace", "earring", "bracelet", "watch"]
            found_specialties = [s for s in specialties if s in context]
            research["specialty"] = found_specialties[0] if found_specialties else "jewelry"
            
            # Generate a hook
            if research["materials"]:
                research["hook"] = f"stunning {research['materials'][0]} pieces"
            else:
                research["hook"] = f"beautiful {research['specialty']} collection"
                
            return research
        except Exception as e:
            print(f"[Research] Error on {url}: {e}")
            return {"hook": "stunning jewelry collection"}
        finally:
            await browser.close()

async def run_async(leads: List[Dict]) -> List[Dict]:
    """Run research for a list of leads using a shared browser."""
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for lead in leads:
            website = lead.get("company_website")
            if website:
                research_data = await research_website_with_browser(browser, website)
                lead["research_context"] = research_data
            results.append(lead)
        await browser.close()
    return results

async def research_website_with_browser(browser, url: str) -> Dict:
    """Visit a website using an existing browser instance."""
    if not url or "example.com" in url:
        return {"hook": "beautiful jewelry collection"}

    page = await browser.new_page()
    try:
        print(f"[Research] Visiting: {url}")
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        
        title = await page.title()
        body_text = await page.evaluate("document.body.innerText")
        lines = [l.strip() for l in body_text.split("\n") if len(l.strip()) > 20][:10]
        context = " ".join(lines).lower()
        
        research = {
            "brand_name": title.split("|")[0].split("-")[0].strip(),
            "materials": [],
            "specialty": "",
            "hook": ""
        }
        
        materials = ["gold", "diamond", "silver", "platinum", "sapphire", "emerald", "pearl"]
        research["materials"] = [m for m in materials if m in context]
        
        specialties = ["engagement", "wedding", "necklace", "earring", "bracelet", "watch"]
        found_specialties = [s for s in specialties if s in context]
        research["specialty"] = found_specialties[0] if found_specialties else "jewelry"
        
        if research["materials"]:
            research["hook"] = f"stunning {research['materials'][0]} pieces"
        else:
            research["hook"] = f"beautiful {research['specialty']} collection"
            
        return research
    except Exception as e:
        print(f"[Research] Error on {url}: {e}")
        return {"hook": "stunning jewelry collection"}
    finally:
        await page.close()

def run(leads: List[Dict]) -> List[Dict]:
    """Entry point for orchestrator."""
    return asyncio.run(run_async(leads))

if __name__ == "__main__":
    # Test
    test_leads = [{"company_website": "https://www.buccellati.com"}]
    print(run(test_leads))
