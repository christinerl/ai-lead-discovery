"""
Search Scraper Module
Uses multiple search engines for reliability: DuckDuckGo, Bing, and Google.
"""

import time
import re
import random
from urllib.parse import urlparse, quote, unquote
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup


class GoogleSearchScraper:
    """
    Multi-engine search scraper for jewelry stores.
    Falls back through engines if one is rate-limited.
    """
    
    def __init__(self, delay: float = 3.0):
        """
        Args:
            delay: Seconds to wait between requests
        """
        self.delay = delay
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        }
        
    def search(self, query: str, num_results: int = 20) -> List[Dict]:
        """
        Search for a query using multiple engines for reliability.
        """
        results = []
        
        # Try Bing first (most reliable without API)
        results = self._bing_search(query, num_results)
        
        if len(results) < 3:
            # Fallback to DuckDuckGo
            ddg_results = self._duckduckgo_search(query, num_results - len(results))
            results.extend(ddg_results)
        
        if len(results) < 3:
            # Last resort: googlesearch-python
            google_results = self._google_search(query, num_results - len(results))
            results.extend(google_results)
        
        return results
    
    def _bing_search(self, query: str, num_results: int) -> List[Dict]:
        """
        Search using Bing (reliable, no API needed).
        """
        results = []
        
        try:
            encoded_query = quote(query)
            url = f"https://www.bing.com/search?q={encoded_query}&count={num_results}"
            
            # Add slight random delay
            time.sleep(self.delay + random.uniform(0.5, 1.5))
            
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Find Bing result links
            for li in soup.find_all('li', class_='b_algo'):
                # Get title from anchor
                a = li.find('a')
                title = a.get_text().strip() if a else ''
                
                # Get actual URL from <cite> element (not the redirect href)
                cite = li.find('cite')
                if cite:
                    cite_text = cite.get_text().strip()
                    # Clean up cite text to get base URL
                    # Remove path fragments like " › categories › bracelet"
                    if ' ›' in cite_text:
                        cite_text = cite_text.split(' ›')[0].strip()
                    
                    # Ensure it's a valid URL
                    if not cite_text.startswith('http'):
                        cite_text = 'https://' + cite_text
                    
                    href = cite_text
                else:
                    continue
                
                # Get snippet
                snippet = ''
                p = li.find('p')
                if p:
                    snippet = p.get_text().strip()
                
                if self._is_valid_jewelry_url(href):
                    results.append({
                        'url': href,
                        'title': title,
                        'description': snippet
                    })
                    
                    if len(results) >= num_results:
                        break
            
        except Exception as e:
            print(f"  ⚠️  Bing search error: {e}")
            
        return results
    
    def _duckduckgo_search(self, query: str, num_results: int) -> List[Dict]:
        """
        Search using DuckDuckGo HTML.
        """
        results = []
        
        try:
            url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
            
            time.sleep(self.delay + random.uniform(1.0, 2.0))
            
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            for result in soup.find_all('a', class_='result__a'):
                href = result.get('href', '')
                title = result.get_text().strip()
                
                # Extract actual URL from redirect
                if 'uddg=' in href:
                    href = unquote(href.split('uddg=')[-1].split('&')[0])
                
                if href and self._is_valid_jewelry_url(href):
                    snippet = ''
                    snippet_div = result.find_next('a', class_='result__snippet')
                    if snippet_div:
                        snippet = snippet_div.get_text().strip()
                    
                    results.append({
                        'url': href,
                        'title': title,
                        'description': snippet
                    })
                    
                    if len(results) >= num_results:
                        break
            
        except Exception as e:
            print(f"  ⚠️  DuckDuckGo search error: {e}")
            
        return results
    
    def _google_search(self, query: str, num_results: int) -> List[Dict]:
        """
        Search using googlesearch-python library.
        """
        results = []
        
        try:
            from googlesearch import search
            
            for url in search(query, num_results=num_results, sleep_interval=self.delay):
                if self._is_valid_jewelry_url(url):
                    results.append({
                        'url': url,
                        'title': self._extract_title_from_url(url),
                        'description': ''
                    })
                    
        except ImportError:
            pass
        except Exception as e:
            print(f"  ⚠️  Google search error: {e}")
            
        return results
    
    def _is_valid_jewelry_url(self, url: str) -> bool:
        """Filter out non-jewelry or unwanted URLs."""
        domain = self.extract_domain(url)
        if not domain:
            return False
        
        url_lower = url.lower()
            
        # Exclude common non-target sites
        excludes = [
            # Social/search/aggregators
            'yelp.com', 'facebook.com', 'instagram.com', 'twitter.com',
            'linkedin.com', 'pinterest.com', 'youtube.com', 'tiktok.com',
            'duckduckgo.com', 'bing.com', 'yahoo.com', 'google.',
            'yellowpages.', 'bbb.org', 'mapquest.', 'tripadvisor.',
            
            # Major marketplaces (NOT AdBlume targets)
            'amazon.com', 'ebay.com', 'etsy.com', 'walmart.com', 'target.com',
            'nordstrom.com', 'macys.com', 'bloomingdales.com', 'neiman',
            'saks.com', 'overstock.com',
            
            # Major jewelry chains (TOO BIG for AdBlume)
            'tiffany.com', 'zales.com', 'jared.com', 'kay.com', 'signet',
            'bluenile.com', 'brilliantearth.com', 'jamesallen.com',
            'cartier.com', 'bulgari.com', 'vancleef', 'chopard.com',
            
            # News/blogs/media (NOT actual jewelry stores)
            'vogue.com', 'forbes.com', 'businessinsider.', 'bloomberg.',
            'nytimes.com', 'wsj.com', 'cnn.com', 'huffpost.', 'buzzfeed.',
            'refinery29.', 'whowhatwear.', 'harpersbazaar.', 'elle.com',
            'marieclaire.', 'instyle.', 'townandcountry.',
            
            # Trade publications (NOT stores)
            'jckonline.com', 'nationaljeweler.com', 'jck.com', 'rapaport.',
            'jewellerynet.', 'instore.com', 'thejewellerymag.',
            
            # Other non-targets
            'wikipedia.org', 'fashionphile.', 'theknot.', 'weddingwire.',
            'bsscommerce.', 'shopify.com', 'wix.com', 'squarespace.com',
            'berlin10.', 'timeout.', 'microsoft.com', 'go.microsoft',
        ]
        
        for exclude in excludes:
            if exclude in domain or exclude in url_lower:
                return False
        
        # Exclude article/listicle URLs
        article_patterns = ['/article/', '/best-', '/top-', '/biggest-', 
                           '/guide/', '/blog/', '/news/', '/press/']
        for pattern in article_patterns:
            if pattern in url_lower:
                return False
                
        return True
    
    def extract_domain(self, url: str) -> Optional[str]:
        """Extract domain from URL."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return None
    
    def _extract_title_from_url(self, url: str) -> str:
        """Generate a title from URL if not available."""
        domain = self.extract_domain(url)
        if domain:
            name = domain.split('.')[0]
            name = name.replace('-', ' ').replace('_', ' ')
            return name.title()
        return url
