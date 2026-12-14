"""Offline end-to-end: the real pipeline runs for every product with every provider failing (so the templates
are used), then the buyer ZIP is built and checked. No API keys and no network are needed."""
import io
import os
import re
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import brains  # noqa: E402
import sheets  # noqa: E402
import engine  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

TAGS = re.compile(r"\[(GUESS|USER_INPUT|SOURCE|UNKNOWN)[^\]]*\]")
PRODUCTS = ("job_costing", "change_orders", "receivables", "bundle")


class Packages(unittest.TestCase):
    def test_each_product_builds_a_clean_buyer_zip_with_all_providers_failing(self):
        original = engine.call_slot
        engine.call_slot = lambda *a, **k: (_ for _ in ()).throw(engine.EngineError("HTTP 429: rate limited"))
        try:
            for prod in PRODUCTS:
                ctx = brains.normalize_ctx({"product": prod, "trade": "plumber", "keys": [], "slots": [], "log": [],
                                            "use_web": False, "research_passes": 1, "currency": "USD",
                                            "business": "Gripco", "brand": "Gripco"})
                state = brains.new_state(prod)
                brains.run_pipeline(state, ctx, lambda s: None, pins_on=False)
                zb, zo, _manifest = brains.build_package(ctx, state, 1)
                z = zipfile.ZipFile(io.BytesIO(zb))
                guide = z.read("00_HOW_TO_USE.txt").decode("utf-8")
                self.assertIsNone(TAGS.search(guide), prod)
                for t in sheets.PRODUCT_SHEETS[prod]:
                    self.assertIn(t, guide, (prod, t))
                for name, _layout, locked, _desc in brains.BUYER_FILES:
                    book = load_workbook(io.BytesIO(z.read(name)))
                    self.assertEqual(len(book.sheetnames), 7 if prod == "job_costing" else 6, (prod, name))
                    self.assertTrue(all(bool(book[t].protection.sheet) == bool(locked) for t in book.sheetnames), (prod, name))
                owner = zipfile.ZipFile(io.BytesIO(zo))
                self.assertTrue(any(n.endswith(".png") for n in owner.namelist()), (prod, owner.namelist()))
        finally:
            engine.call_slot = original


if __name__ == "__main__":
    unittest.main(verbosity=2)
