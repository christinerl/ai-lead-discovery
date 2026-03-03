"""
Website Analyzer
Extracts contact info, platform, SKU count from jewelry websites.
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional
from urllib.parse import urljoin, urlparse

from lead_scoring import detect_luxury_signals


class WebsiteAnalyzer:
    """
    Analyzes jewelry websites to extract enrichment data.
    """
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
    def analyze(self, url: str) -> Dict:
        """
        Analyze a website and extract enrichment data.
        
        Args:
            url: Website URL to analyze
            
        Returns:
            Dict with business_name, platform, sku_count, email, phone, 
            instagram, facebook, has_ecommerce
        """
        result = {
            'business_name': None,
            'platform': None,
            'sku_count': 0,
            'email': None,
            'phone': None,
            'instagram': None,
            'facebook': None,
            'has_ecommerce': False,
            'contact_page_url': None,
            'has_contact_form': False,
            'luxury_brand_mention_count': 0,
            'luxury_brands_found': [],
            'is_luxury_reseller': False,
        }
        
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            html = response.text
            soup = BeautifulSoup(html, 'lxml')
            
            # Extract business name
            result['business_name'] = self._extract_business_name(soup, url)
            
            # Detect e-commerce platform
            result['platform'] = self._detect_platform(html, response.headers)
            
            # Check for e-commerce
            result['has_ecommerce'] = self._has_ecommerce(soup, html)
            
            # Estimate SKU count
            result['sku_count'] = self._estimate_sku_count(soup, url)
            
            # Extract contact info
            result['email'] = self._extract_email(soup, html)
            result['phone'] = self._extract_phone(soup, html)
            
            # Extract social links
            result['instagram'] = self._extract_instagram(soup)
            result['facebook'] = self._extract_facebook(soup)

            # Luxury signals (homepage only; used for gating/penalties).
            mention_count, brands_found, is_reseller = detect_luxury_signals(
                f"{result.get('business_name') or ''}\n{html}"
            )
            result["luxury_brand_mention_count"] = mention_count
            result["luxury_brands_found"] = brands_found
            result["is_luxury_reseller"] = is_reseller

            # Contact page / contact form detection
            contact_page_url = self._find_contact_page_url(soup, url)
            if contact_page_url:
                result["contact_page_url"] = contact_page_url

                # Only do a second request if we still need contactability.
                needs_more_contact = not result.get("email")
                if needs_more_contact:
                    contact_html = self._fetch_html(contact_page_url)
                    if contact_html:
                        contact_soup = BeautifulSoup(contact_html, "lxml")
                        result["has_contact_form"] = self._has_contact_form(contact_soup, contact_html)

                        # Email/phone are often only on contact pages.
                        if not result.get("email"):
                            result["email"] = self._extract_email(contact_soup, contact_html)
                        if not result.get("phone"):
                            result["phone"] = self._extract_phone(contact_soup, contact_html)
                else:
                    # We already have an email; still mark contact form if trivially detectable from homepage.
                    result["has_contact_form"] = self._has_contact_form(soup, html)
            
        except Exception as e:
            # Silently fail - some sites block scrapers
            pass
            
        return result

    def _fetch_html(self, url: str) -> Optional[str]:
        """Fetch a URL and return HTML, returning None on failure."""
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            resp.raise_for_status()
            return resp.text
        except Exception:
            return None

    def _find_contact_page_url(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """
        Best-effort discovery of a contact page.
        We prioritize a single canonical contact URL for later enrichment.
        """
        keywords = [
            "contact",
            "contact-us",
            "get-in-touch",
            "support",
            "customer-service",
            "help",
        ]
        candidates: list[str] = []

        for a in soup.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if not href or href.startswith("#"):
                continue

            text = (a.get_text() or "").strip().lower()
            href_lower = href.lower()

            if any(k in href_lower for k in keywords) or any(k in text for k in ["contact", "support"]):
                candidates.append(urljoin(base_url, href))

        # Prefer shorter, cleaner URLs (often /contact).
        if not candidates:
            return None
        candidates = sorted(set(candidates), key=lambda u: (len(u), u))
        return candidates[0]

    def _has_contact_form(self, soup: BeautifulSoup, html: str) -> bool:
        """Detect whether the page likely has a contact form."""
        html_lower = (html or "").lower()

        # Obvious embedded form providers.
        embedded_signals = [
            "formspree",
            "hubspot",
            "hsforms",
            "marketo",
            "pardot",
            "typeform",
            "wufoo",
            "jotform",
            "google.com/forms",
        ]
        if any(s in html_lower for s in embedded_signals):
            return True

        for form in soup.find_all("form"):
            # A "real" contact form tends to have textarea or email fields.
            if form.find("textarea"):
                return True
            if form.find("input", attrs={"type": re.compile(r"email", re.I)}):
                return True
            # Some sites omit types; look for name/email hints.
            for inp in form.find_all("input"):
                name = (inp.get("name") or "") + " " + (inp.get("id") or "")
                if re.search(r"\b(email|message|contact)\b", name, re.I):
                    return True

        return False
    
    def _extract_business_name(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """Extract business name from page."""
        # Try title tag first
        title = soup.find('title')
        if title:
            name = title.get_text().strip()
            # Clean up common suffixes
            for suffix in [' - Home', ' | Home', ' - Official', ' | Official', 
                          ' - Fine Jewelry', ' | Fine Jewelry', ' | Jewelry']:
                if name.endswith(suffix):
                    name = name[:-len(suffix)]
            if len(name) < 100:
                return name
        
        # Try og:site_name
        og_name = soup.find('meta', property='og:site_name')
        if og_name and og_name.get('content'):
            return og_name['content']
        
        # Fallback to domain
        domain = urlparse(url).netloc.replace('www.', '')
        return domain.split('.')[0].title()
    
    def _detect_platform(self, html: str, headers: dict) -> Optional[str]:
        """Detect e-commerce platform from HTML/headers."""
        html_lower = html.lower()
        
        # Shopify
        if 'shopify' in html_lower or 'cdn.shopify.com' in html_lower:
            return 'Shopify'
        
        # Squarespace
        if 'squarespace' in html_lower or 'static.squarespace.com' in html_lower:
            return 'Squarespace'
        
        # BigCommerce
        if 'bigcommerce' in html_lower:
            return 'BigCommerce'
        
        # Wix
        if 'wix.com' in html_lower or 'wixstatic.com' in html_lower:
            return 'Wix'
        
        # WooCommerce
        if 'woocommerce' in html_lower or 'wp-content' in html_lower:
            return 'WooCommerce'
        
        # Magento
        if 'magento' in html_lower or 'mage/' in html_lower:
            return 'Magento'
        
        # Custom/Unknown
        return None
    
    def _has_ecommerce(self, soup: BeautifulSoup, html: str) -> bool:
        """Check if site has e-commerce functionality."""
        html_lower = html.lower()
        
        # Check for cart indicators
        cart_signals = ['add-to-cart', 'add_to_cart', 'addtocart', 
                       'shopping-cart', 'cart-icon', '/cart', 
                       'checkout', '$', 'buy now']
        
        for signal in cart_signals:
            if signal in html_lower:
                return True
        
        # Check for shop/store links
        for a in soup.find_all('a', href=True):
            href = a['href'].lower()
            if any(x in href for x in ['/shop', '/store', '/products', '/collections']):
                return True
                
        return False
    
    def _estimate_sku_count(self, soup: BeautifulSoup, base_url: str) -> int:
        """Estimate number of products (SKUs) on site."""
        count = 0
        
        # Look for product grids/lists
        product_classes = ['product', 'product-card', 'product-item', 
                          'grid__item', 'collection-product']
        
        for cls in product_classes:
            products = soup.find_all(class_=re.compile(cls, re.I))
            if products:
                count = max(count, len(products))
        
        # Check for pagination that suggests more products
        # Look for page numbers or "showing X of Y"
        pagination = soup.find_all(class_=re.compile('pagination', re.I))
        if pagination:
            # Assume pagination means at least 20+ products
            count = max(count, 20)
        
        # Look for "X products" text
        text = soup.get_text()
        match = re.search(r'(\d+)\s*products?', text, re.I)
        if match:
            count = max(count, int(match.group(1)))
        
        return count
    
    def _extract_email(self, soup: BeautifulSoup, html: str) -> Optional[str]:
        """Extract contact email from page."""
        # Look for mailto links
        for a in soup.find_all('a', href=True):
            if 'mailto:' in a['href']:
                email = a['href'].replace('mailto:', '').split('?')[0].strip()
                if self._is_valid_email(email):
                    return email
        
        # Regex for email in text
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        matches = re.findall(email_pattern, html)
        
        for match in matches:
            # Filter out common non-contact emails
            if not any(x in match.lower() for x in ['example.', 'test.', 'your@', 
                                                     '@sentry', '@shopify', '@squarespace']):
                if self._is_valid_email(match):
                    return match
        
        return None
    
    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation."""
        if not email or '@' not in email:
            return False
        if len(email) > 254:
            return False
        return True
    
    def _extract_phone(self, soup: BeautifulSoup, html: str) -> Optional[str]:
        """Extract phone number from page."""
        # Look for tel: links
        for a in soup.find_all('a', href=True):
            if 'tel:' in a['href']:
                phone = a['href'].replace('tel:', '').strip()
                return self._clean_phone(phone)
        
        # Regex for US phone numbers
        phone_patterns = [
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # (123) 456-7890
            r'\d{3}[-.\s]\d{3}[-.\s]\d{4}',           # 123-456-7890
        ]
        
        for pattern in phone_patterns:
            match = re.search(pattern, html)
            if match:
                return self._clean_phone(match.group())
        
        return None
    
    def _clean_phone(self, phone: str) -> str:
        """Clean phone number format."""
        # Remove non-digit characters except leading +
        cleaned = re.sub(r'[^\d+]', '', phone)
        return cleaned if len(cleaned) >= 10 else None
    
    def _extract_instagram(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract Instagram handle from page."""
        for a in soup.find_all('a', href=True):
            href = a['href']
            if 'instagram.com/' in href:
                # Extract handle
                parts = href.split('instagram.com/')
                if len(parts) > 1:
                    handle = parts[1].split('/')[0].split('?')[0].strip()
                    if handle and handle != 'p':  # Skip post links
                        return f"@{handle}"
        return None
    
    def _extract_facebook(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract Facebook page from page."""
        for a in soup.find_all('a', href=True):
            href = a['href']
            if 'facebook.com/' in href:
                return href.split('?')[0]
        return None
