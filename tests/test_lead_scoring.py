import unittest

from lead_scoring import score_lead


class TestLeadScoring(unittest.TestCase):
    def test_disqualify_no_ecommerce(self):
        r = score_lead({"has_ecommerce": False, "website": "https://example.com"})
        self.assertTrue(r.disqualified)
        self.assertEqual(r.disqualify_reason, "no_ecommerce")
        self.assertEqual(r.score, 0)

    def test_disqualify_marketplace(self):
        r = score_lead({"has_ecommerce": True, "website": "https://etsy.com/shop/foo"})
        self.assertTrue(r.disqualified)
        self.assertEqual(r.disqualify_reason, "marketplace")
        self.assertEqual(r.score, 0)

    def test_disqualify_luxury_reseller(self):
        r = score_lead({"has_ecommerce": True, "website": "https://example.com", "is_luxury_reseller": True})
        self.assertTrue(r.disqualified)
        self.assertEqual(r.disqualify_reason, "luxury_reseller")
        self.assertEqual(r.score, 0)

    def test_email_or_contact_form_is_ok(self):
        base = {
            "has_ecommerce": True,
            "website": "https://brand.com",
            "platform": "Shopify",
            "estimated_sku_count": 50,
            "luxury_brand_mention_count": 0,
        }

        r_email = score_lead({**base, "contact_email": "hello@brand.com"})
        self.assertFalse(r_email.disqualified)
        self.assertGreaterEqual(r_email.score, 1)

        r_form = score_lead({**base, "has_contact_form": True})
        self.assertFalse(r_form.disqualified)
        self.assertGreaterEqual(r_form.score, 1)

        # Email should score >= contact form, all else equal.
        self.assertGreaterEqual(r_email.score, r_form.score)

    def test_disqualify_no_contact_method(self):
        r = score_lead(
            {
                "has_ecommerce": True,
                "website": "https://brand.com",
                "platform": "Shopify",
                "estimated_sku_count": 50,
                "luxury_brand_mention_count": 0,
                "contact_email": "",
                "has_contact_form": False,
            }
        )
        self.assertTrue(r.disqualified)
        self.assertEqual(r.disqualify_reason, "no_contact_method")
