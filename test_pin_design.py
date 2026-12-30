"""Professional pin: size, layout inside safe margins, copy rules, and discount rule, for every product and trade."""
import io, os, sys, tempfile, unittest
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import pin_design as D  # noqa: E402
import pin_copy as P  # noqa: E402
import sheets  # noqa: E402


class PinDesign(unittest.TestCase):
    def test_every_product_and_trade_builds_inside_the_safe_area(self):
        for product in D.PRODUCT_NICHE:
            for trade in sheets.TRADES:
                if trade in sheets.LEGACY_TRADES:
                    continue
                png, plan = D.build_pin(product, trade)
                img = Image.open(io.BytesIO(png))
                self.assertEqual(img.size, (1000, 1500), (product, trade))
                for name, box, _ in plan:
                    x0, y0, x1, y1 = box
                    self.assertGreaterEqual(x0, 0, (product, trade, name))
                    self.assertLessEqual(x1, 1000, (product, trade, name))
                    self.assertLessEqual(y1, 1500 - 20, (product, trade, name))
                    if name in ("brand", "sub", "headline", "bullet", "cta", "footer", "trade"):
                        self.assertGreaterEqual(x0, D.MARGIN - 2, (product, trade, name))
                        self.assertLessEqual(x1, 1000 - D.MARGIN + 2, (product, trade, name))

    def test_no_banned_words_and_no_invented_discount_without_a_real_price(self):
        for product in D.PRODUCT_NICHE:
            _png, plan = D.build_pin(product, "plumber")
            texts = " ".join(s for _, _, s in plan)
            self.assertIsNone(P.BANNED.search(texts), texts)
            self.assertNotIn("LAUNCH", texts)
            self.assertNotIn("%", texts)
            self.assertNotIn("WAS", texts)
            self.assertFalse(any(n == "callout" for n, _, _ in plan))

    def test_real_earlier_price_shows_the_percent_line(self):
        _png, plan = D.build_pin("job_costing", "plumber", price_now=19.99, price_before=39.0)
        callouts = [s for n, _, s in plan if n == "callout"]
        self.assertEqual(callouts, ["49% OFF: $19.99 (was $39.00)"])

    def test_launch_price_when_there_is_no_earlier_price(self):
        _png, plan = D.build_pin("bundle", "plumber", price_now=44.99)
        self.assertEqual([s for n, _, s in plan if n == "callout"], ["LAUNCH PRICE $44.99"])

    def test_bullets_are_the_product_features(self):
        for product in D.PRODUCT_NICHE:
            _png, plan = D.build_pin(product, "plumber")
            bullets = " ".join(s for n, _, s in plan if n == "bullet")
            self.assertIn(D.PRODUCT_BULLETS[product][0].split()[0], bullets)

    def test_pinterest_title_and_description_limits(self):
        for product in D.PRODUCT_NICHE:
            title, desc = D.pinterest_copy(product, "plumber")
            self.assertLessEqual(len(title), 100)
            self.assertLessEqual(len(desc), 500)
            self.assertIsNone(P.BANNED.search(title + " " + desc))

    def test_brand_comes_from_config(self):
        import config
        _png, plan = D.build_pin("job_costing", "plumber")
        self.assertIn(config.BRAND_NAME.upper(), [s for n, _, s in plan if n == "brand"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
