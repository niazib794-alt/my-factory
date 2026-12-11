"""Phase C: the pin copy used by the poster comes from pin_copy.py, and the discount line is honest."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import brains  # noqa: E402
import pin_copy  # noqa: E402
import sheets  # noqa: E402

PRODUCTS = ("job_costing", "change_orders", "receivables", "bundle")


class PinWiring(unittest.TestCase):
    def test_every_product_and_trade_gets_the_pin_copy(self):
        for prod in PRODUCTS:
            for trade in sheets.TRADES:
                c = brains._pin_copy_for(prod, trade, None, None)
                h = pin_copy.headings(brains.NICHE_OF[prod], trade)
                self.assertEqual(c["headline"], h["headline_a"], (prod, trade))
                self.assertEqual(c["tagline"], h["sub"], (prod, trade))
                self.assertEqual(c["cta"], h["badge"], (prod, trade))
                self.assertIsNone(c["callout"])

    def test_no_price_means_no_discount_text(self):
        for prod in PRODUCTS:
            c = brains._pin_copy_for(prod, "plumber", None, None)
            text = " ".join(c["badges"]) + c["headline"] + c["tagline"]
            self.assertNotIn("%", text)
            self.assertNotIn("LAUNCH", text)

    def test_launch_price_when_no_earlier_price(self):
        c = brains._pin_copy_for("job_costing", "plumber", 19.99, None)
        self.assertEqual(c["badges"][0], "LAUNCH PRICE $19.99")
        self.assertNotIn("%", c["callout"])

    def test_percent_only_with_a_real_earlier_price(self):
        c = brains._pin_copy_for("receivables", "plumber", 19.99, 39.0)
        self.assertEqual(c["badges"][0], "49% OFF: $19.99 (was $39.00)")

    def test_earlier_price_not_higher_than_now_gives_launch_price(self):
        c = brains._pin_copy_for("bundle", "painter", 29, 20)
        self.assertEqual(c["badges"][0], "LAUNCH PRICE $29.00")

    def test_banned_words_never_reach_the_pin(self):
        for prod in PRODUCTS:
            for trade in sheets.TRADES:
                c = brains._pin_copy_for(prod, trade, 19.99, 39.0)
                for text in (c["headline"], c["tagline"], c["cta"], *c["badges"]):
                    self.assertIsNone(pin_copy.BANNED.search(text), text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
