import unittest
from unittest.mock import patch

from enrichment.website_analyzer import WebsiteAnalyzer


class _Resp:
    def __init__(self, text, headers=None, status_code=200):
        self.text = text
        self.headers = headers or {}
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")


class TestWebsiteAnalyzer(unittest.TestCase):
    def test_contact_page_email_and_form_detected(self):
        home_html = """
        <html><head><title>Brand Jewelry - Home</title></head>
        <body>
            <a href="/contact">Contact</a>
            <a href="/collections/all">Shop</a>
        </body></html>
        """
        contact_html = """
        <html><body>
            <form><input type="email" name="email"/><textarea name="message"></textarea></form>
            <a href="mailto:hello@brand.com">Email</a>
        </body></html>
        """

        analyzer = WebsiteAnalyzer()

        with patch("enrichment.website_analyzer.requests.get") as mock_get:
            mock_get.side_effect = [
                _Resp(home_html, headers={}),
                _Resp(contact_html, headers={}),
            ]

            result = analyzer.analyze("https://brand.com")

        self.assertTrue(result["has_ecommerce"])
        self.assertEqual(result["contact_page_url"], "https://brand.com/contact")
        self.assertTrue(result["has_contact_form"])
        self.assertEqual(result["email"], "hello@brand.com")

    def test_email_on_homepage_skips_contact_fetch(self):
        home_html = """
        <html><body>
            <a href="/contact">Contact</a>
            <a href="mailto:sales@brand.com">Email</a>
        </body></html>
        """
        analyzer = WebsiteAnalyzer()

        with patch("enrichment.website_analyzer.requests.get") as mock_get:
            mock_get.return_value = _Resp(home_html, headers={})
            result = analyzer.analyze("https://brand.com")

        self.assertEqual(result["email"], "sales@brand.com")
        self.assertEqual(mock_get.call_count, 1)

    def test_platform_detection_shopify(self):
        home_html = """
        <html><body>
            <script src="https://cdn.shopify.com/s/assets.js"></script>
        </body></html>
        """
        analyzer = WebsiteAnalyzer()
        with patch("enrichment.website_analyzer.requests.get") as mock_get:
            mock_get.return_value = _Resp(home_html, headers={})
            result = analyzer.analyze("https://brand.com")

        self.assertEqual(result["platform"], "Shopify")

    def test_luxury_detection(self):
        home_html = """
        <html><body>
            Authorized dealer of Rolex and Cartier.
        </body></html>
        """
        analyzer = WebsiteAnalyzer()
        with patch("enrichment.website_analyzer.requests.get") as mock_get:
            mock_get.return_value = _Resp(home_html, headers={})
            result = analyzer.analyze("https://brand.com")

        self.assertTrue(result["is_luxury_reseller"])
        self.assertGreaterEqual(result["luxury_brand_mention_count"], 1)

