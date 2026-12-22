"""Buyer ZIP check, end to end: the pipeline runs offline for every product, the buyer ZIP is built, and every
workbook in it is recalculated in LibreOffice (no error cells). Skipped with a warning if LibreOffice is missing."""
import io, os, re, shutil, subprocess, sys, tempfile, unittest, warnings, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import brains  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import jobcosting_v3 as J  # noqa: E402
import pin_copy as P  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
if not HAS:
    warnings.warn("LibreOffice not found: buyer ZIP recalculation is SKIPPED, not passed")
PRODUCTS = ("job_costing", "change_orders", "receivables", "bundle")
CHARTS = {"job_costing": 1, "change_orders": 1, "receivables": 1, "bundle": 3}
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")


class BuyerZip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.inputs = {}      # (product, file name) -> input path
        cls.zips = {}
        original = engine.call_slot
        engine.call_slot = lambda *a, **k: (_ for _ in ()).throw(engine.EngineError("HTTP 429: rate limited"))
        try:
            for prod in PRODUCTS:
                ctx = brains.normalize_ctx({"product": prod, "trade": "plumber", "keys": [], "slots": [], "log": [],
                                            "use_web": False, "research_passes": 1, "currency": "USD",
                                            "business": "Gripco", "brand": "Gripco"})
                state = brains.new_state(prod)
                brains.run_pipeline(state, ctx, lambda s: None, pins_on=False)
                zb, _zo, _m = brains.build_package(ctx, state, 1)
                z = zipfile.ZipFile(io.BytesIO(zb))
                cls.zips[prod] = z
                os.makedirs(os.path.join(cls.dir, "in"), exist_ok=True)
                for name in z.namelist():
                    if name.endswith(".xlsx"):
                        path = os.path.join(cls.dir, "in", f"{prod}__{name}")
                        open(path, "wb").write(z.read(name))
                        cls.inputs[(prod, name)] = path
        finally:
            engine.call_slot = original
        cls.recalc = {}
        if HAS:
            subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "out")]
                           + list(cls.inputs.values()), capture_output=True, timeout=900, check=True)
            for key, path in cls.inputs.items():
                out = os.path.join(cls.dir, "out", os.path.basename(path))
                cls.recalc[key] = load_workbook(out, data_only=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_four_workbooks_per_product_seven_tabs_each(self):
        for prod in PRODUCTS:
            names = sorted(n for (p, n) in self.inputs if p == prod)
            self.assertEqual(len(names), 4, prod)
            for name in names:
                wb = load_workbook(self.inputs[(prod, name)])
                self.assertEqual(len(wb.sheetnames), 7, (prod, name))
                self.assertEqual(wb.sheetnames[-1], "Charts", (prod, name))

    def test_charts_per_product(self):
        for prod in PRODUCTS:
            for name in [n for (p, n) in self.inputs if p == prod]:
                data = zipfile.ZipFile(io.BytesIO(open(self.inputs[(prod, name)], "rb").read()))
                charts = [n for n in data.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n)]
                self.assertEqual(len(charts), CHARTS[prod], (prod, name))

    def test_locked_files_protected_and_unlocked_files_open(self):
        for (prod, name), path in self.inputs.items():
            wb = load_workbook(path)
            flags = {ws.protection.sheet for ws in wb.worksheets}
            is_locked = "UNLOCKED" not in name  # "UNLOCKED" also contains "LOCKED"
            self.assertEqual(flags, {is_locked}, (prod, name))

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_every_buyer_workbook_recalculates_with_no_error_cells(self):
        for key, wb in self.recalc.items():
            errs = [f"{ws.title}!{c.coordinate}" for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith(ERR)]
            self.assertEqual(errs, [], key)

    def test_brand_is_set_in_one_place(self):
        self.assertEqual(J.BRAND, config.BRAND_NAME)
        self.assertEqual(P.BRAND, config.BRAND_NAME)
        self.assertTrue(P.BADGE.endswith(config.BRAND_NAME))


if __name__ == "__main__":
    unittest.main(verbosity=2)
