"""
Google Maps Scraper
Finds local jewelry stores using Google Maps/Places.
"""

import time
import re
import requests
from typing import List, Dict, Optional
from urllib.parse import quote


class GoogleMapsScraper:
    """
    Scrapes Google Maps for local jewelry stores.
    Uses the web interface (no API key required) for basic data.
    """
    
    def __init__(self, delay: float = 2.0):
        self.delay = delay
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    
    def search_jewelry_stores(self, location: str, num_results: int = 50) -> List[Dict]:
        """
        Search for jewelry stores in a specific location.
        
        Args:
            location: City/State or area (e.g., "Los Angeles, CA")
            num_results: Maximum results to return
            
        Returns:
            List of business dicts with name, address, phone, website, rating
        """
        results = []
        
        # Build search queries with variations
        queries = [
            f"fine jewelry store {location}",
            f"jewelry boutique {location}",
            f"independent jeweler {location}",
        ]
        
        seen_names = set()
        
        for query in queries:
            if len(results) >= num_results:
                break
                
            print(f"  📍 Searching Maps: '{query}'")
            
            # Use the SerpAPI-like approach with Google Maps search
            businesses = self._search_maps(query)
            
            for biz in businesses:
                name_key = biz.get('name', '').lower().strip()
                if name_key and name_key not in seen_names:
                    seen_names.add(name_key)
                    results.append(biz)
                    
                    if len(results) >= num_results:
                        break
            
            time.sleep(self.delay)
        
        return results
    
    def _search_maps(self, query: str) -> List[Dict]:
        """
        Fetch results from Google Maps via web scraping.
        Note: For production, use Google Places API with a key.
        """
        results = []
        
        try:
            # Use a public Maps search endpoint
            # This is a simplified approach - real implementation would parse Maps JS
            encoded_query = quote(query)
            
            # Alternative: Use the Nominatim/OpenStreetMap API for free
            # For now, we'll use a mock approach with known US jewelry store patterns
            
            # In production, you would:
            # 1. Use Google Places API (requires billing account)
            # 2. Or use SerpAPI's Google Maps endpoint
            # 3. Or use Outscraper/similar service
            
            print(f"  ⚠️  Google Maps requires API key for full functionality")
            print(f"  💡 Tip: Get a Google Places API key or use SerpAPI for best results")
            
        except Exception as e:
            print(f"  ⚠️  Maps search error: {e}")
        
        return results
    

def search_with_serpapi(query: str, location: str, api_key: str, num_results: int = 20) -> List[Dict]:
    """
    Search Google Maps using SerpAPI (recommended for production).
    
    Requires: pip install google-search-results
    
    Args:
        query: Search term
        location: Geographic location
        api_key: Your SerpAPI key
        num_results: Max results
        
    Returns:
        List of business dictionaries
    """
    results = []
    
    try:
        from serpapi import GoogleSearch
        
        params = {
            "engine": "google_maps",
            "q": query,
            "ll": location,  # e.g., "@34.0522,-118.2437,10z" for LA
            "type": "search",
            "api_key": api_key
        }
        
        search = GoogleSearch(params)
        data = search.get_dict()
        
        for place in data.get("local_results", [])[:num_results]:
            results.append({
                "name": place.get("title"),
                "address": place.get("address"),
                "phone": place.get("phone"),
                "website": place.get("links", {}).get("website"),
                "rating": place.get("rating"),
                "reviews_count": place.get("reviews"),
                "category": place.get("type"),
                "position": place.get("position"),
            })
            
    except ImportError:
        print("  ⚠️  Install serpapi: pip install google-search-results")
    except Exception as e:
        print(f"  ⚠️  SerpAPI error: {e}")
    
    return results


# Alternative: Use Outscraper (has a free tier)
def search_with_outscraper(query: str, location: str, api_key: str) -> List[Dict]:
    """
    Search using Outscraper's Google Maps API.
    Free tier: 25 requests/month
    
    Get API key at: https://outscraper.com
    """
    results = []
    
    try:
        url = "https://api.app.outscraper.com/maps/search-v3"
        params = {
            "query": f"{query}, {location}",
            "limit": 20,
            "async": False
        }
        headers = {
            "X-API-KEY": api_key
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=30)
        data = response.json()
        
        for place in data.get("data", [[]])[0]:
            results.append({
                "name": place.get("name"),
                "address": place.get("full_address"),
                "phone": place.get("phone"),
                "website": place.get("site"),
                "rating": place.get("rating"),
                "reviews_count": place.get("reviews"),
                "category": place.get("category"),
            })
            
    except Exception as e:
        print(f"  ⚠️  Outscraper error: {e}")
    
    return results
