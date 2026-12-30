"""Integrity checks: formulas, locking, the Charts sheet, bundle sample rows and the project store.
LibreOffice is used for the recalculation checks; if it is missing, those checks are SKIPPED (never counted as passed)."""
import io, json, os, re, shutil, subprocess, sys, tempfile, unittest, warnings, zipfile
from datetime import date, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import jobcosting_v3 as J  # noqa: E402
import brains  # noqa: E402
import engine  # noqa: E402
import sheets  # noqa: E402
import store  # noqa: E402
import poster  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
if not HAS:
    warnings.warn("LibreOffice not found: recalculation checks are SKIPPED, not passed")
YELLOW_RGB = "FFF2CC"
PRODUCTS = ("job_costing", "change_orders", "receivables", "bundle")


def wb_for(prod, layout, locked):
    if prod == "job_costing":
        data = J.workbook_bytes(layout=layout, locked=locked)
    else:
        data = sheets.build_workbook(prod, "USD", "Gripco", layout, protect=locked, trade="plumber", brand="Gripco")
    return load_workbook(io.BytesIO(data))


def is_yellow(c):
    return (c.fill is not None and c.fill.fgColor is not None and str(c.fill.fgColor.rgb or "").upper().endswith(YELLOW_RGB))


class Formulas(unittest.TestCase):
    def test_dashboard_figures_are_formulas_not_typed_numbers(self):
        for prod in PRODUCTS:
            for layout in ("phone", "laptop"):
                ws = wb_for(prod, layout, True)[sheets.DASH if hasattr(sheets, "DASH") else "Dashboard"]
                for r in range(1, ws.max_row + 1):
                    if ws[f"A{r}"].value and ws[f"B{r}"].value is not None:
                        self.assertTrue(str(ws[f"B{r}"].value).startswith("="), (prod, layout, ws[f"A{r}"].value))

    def test_locked_edition_locks_formulas_and_opens_yellow_inputs(self):
        for prod in PRODUCTS:
            for layout in ("phone", "laptop"):
                wb = wb_for(prod, layout, True)
                for ws in wb.worksheets:
                    for row in ws.iter_rows():
                        for c in row:
                            if c.value is None:
                                continue
                            if is_yellow(c):
                                self.assertFalse(c.protection.locked, (prod, layout, ws.title, c.coordinate))
                            elif isinstance(c.value, str) and c.value.startswith("="):
                                self.assertTrue(c.protection.locked, (prod, layout, ws.title, c.coordinate))

    def test_unlocked_edition_unlocks_every_cell(self):
        for prod in PRODUCTS:
            wb = wb_for(prod, "phone", False)
            bad = [(ws.title, c.coordinate) for ws in wb.worksheets for row in ws.iter_rows() for c in row
                   if c.value is not None and c.protection.locked]
            self.assertEqual(bad[:5], [], prod)

    def test_every_locked_sheet_is_protected(self):
        for prod in PRODUCTS:
            wb = wb_for(prod, "laptop", True)
            self.assertTrue(all(ws.protection.sheet for ws in wb.worksheets), prod)


class Store(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        store.PROJECTS = self.dir
        store.CORRUPT_FILES.clear()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_damaged_file_is_kept_and_listing_continues(self):
        good = {"schema": store.SCHEMA, "id": "abc123def456", "name": "Good", "versions": []}
        open(os.path.join(self.dir, "abc123def456.json"), "w").write(json.dumps(good))
        open(os.path.join(self.dir, "bad.json"), "w").write("{not json")
        self.assertEqual([row[2] for row in store.list_projects()], ["Good"])
        self.assertTrue(os.path.exists(os.path.join(self.dir, "bad.json.corrupt")))
        self.assertEqual(store.CORRUPT_FILES[0]["file"], "bad.json")

    def test_impossible_counts_are_refused(self):
        p = {"versions": [{"v": 1}], "results": []}
        with self.assertRaises(ValueError):
            store.add_result(p, 1, "2026-12-01", "10", "0", "20", "0")      # clicks above views
        with self.assertRaises(ValueError):
            store.add_result(p, 1, "2026-12-01", "100", "0", "5", "9")      # sales above clicks
        store.add_result(p, 1, "2026-12-01", "100", "0", "20", "3")         # a sensible row is fine

    def test_import_refuses_bad_structure(self):
        raw = json.dumps({"schema": store.SCHEMA, "name": "x", "versions": [{"v": "one"}]}).encode()
        with self.assertRaises(ValueError):
            store.import_bytes(raw)

    def test_snapshot_keys_match_what_the_app_writes(self):
        snap = {"audience": "a", "market": "United States", "currency": "USD", "brand": "Gripco"}
        self.assertEqual(store.snapshot_differences(snap, {**snap, "market": "UK"}), ["market"])


class Poster(unittest.TestCase):
    def test_bundle_sample_rows_fill_all_three_working_tabs(self):
        data = sheets.build_workbook("bundle", "USD", "Gripco", "laptop", protect=False, trade="plumber", brand="Gripco")
        out = poster.add_sample_rows(data, "bundle", sheets, rows=3)
        wb = load_workbook(io.BytesIO(out))
        self.assertTrue(wb["Job Costing"]["B4"].value)
        self.assertTrue(wb["Extra Work Log"]["B4"].value)
        self.assertTrue(wb["Invoice Tracker"]["B4"].value)


@unittest.skipUnless(HAS, "LibreOffice not installed")
class ChartsMatchDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wb = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=False)))
        j = wb["Job Costing"]
        for col, v in zip("ABDEFHS", ["J-1", "Job A", 350, 3, 45, 40, "Won"]):
            j[f"{col}4"] = v
        c = wb["Change Orders"]
        for col, v in {"B": "Job A", "C": date(2026, 12, 1), "G": 2, "H": 45, "I": 100, "M": "Approved", "N": 228, "R": 100}.items():
            c[f"{col}4"] = v
        cls.dir = tempfile.mkdtemp()
        src = os.path.join(cls.dir, "sample.xlsx")
        b = io.BytesIO(); wb.save(b); open(src, "wb").write(b.getvalue())
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "out"), src],
                       capture_output=True, timeout=900, check=True)
        cls.r = load_workbook(os.path.join(cls.dir, "out", "sample.xlsx"), data_only=True)
        cls.locked = J.workbook_bytes(layout="laptop", locked=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def dash(self, label):
        ws = self.r["Dashboard"]
        for r in range(1, ws.max_row + 1):
            if ws[f"A{r}"].value == label:
                return ws[f"B{r}"].value
        raise KeyError(label)

    def test_chart_values_equal_the_dashboard_figures(self):
        ch = self.r["Charts"]
        self.assertAlmostEqual(ch["B4"].value, self.dash("Total cost including overhead"), places=2)
        self.assertAlmostEqual(ch["C4"].value, self.dash("Total profit"), places=2)
        self.assertAlmostEqual(ch["C5"].value, self.dash("Approved amount") - ch["B5"].value, places=2)
        self.assertAlmostEqual(ch["B5"].value, 190, places=2)   # 2 h x 45 + 100 materials

    def test_chart_is_one_stacked_column_chart_linked_to_the_charts_cells(self):
        z = zipfile.ZipFile(io.BytesIO(self.locked))
        xml = z.read("xl/charts/chart1.xml").decode("utf-8", "ignore")
        self.assertEqual(re.findall(r'barDir val="(\w+)"', xml), ["col"])
        self.assertEqual(re.findall(r'grouping val="(\w+)"', xml), ["stacked"])
        self.assertIn("'Charts'!$B$4:$B$5", xml)
        self.assertIn("'Charts'!$C$4:$C$5", xml)
        self.assertEqual(sorted(set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', xml))), ["1E3A8A", "F59E0B"])
        self.assertEqual([n for n in z.namelist() if "vba" in n.lower()], [])

    def test_no_error_cells_after_recalculation(self):
        errs = [f"{ws.title}!{c.coordinate}" for ws in self.r.worksheets for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith(("#", "Err:"))]
        self.assertEqual(errs, [])


class Gate(unittest.TestCase):
    """A first build must pass the gate for every product (the gate runs offline with template text)."""
    def test_first_build_passes_the_gate_for_every_product(self):
        original = engine.call_slot
        engine.call_slot = lambda *a, **k: (_ for _ in ()).throw(engine.EngineError("HTTP 429: rate limited"))
        try:
            for prod in PRODUCTS:
                ctx = brains.normalize_ctx({"product": prod, "trade": "plumber", "keys": [], "slots": [], "log": [],
                                            "use_web": False, "research_passes": 1, "currency": "USD",
                                            "business": "Gripco", "brand": "Gripco"})
                state = brains.new_state(prod)
                status = brains.run_pipeline(state, ctx, lambda s: None, pins_on=True)
                blocks = [c for c in state["checks"] if c[1] == "BLOCK"]
                self.assertEqual(blocks, [], prod)
                self.assertEqual(status, "waiting_approval", prod)
                # a repeat build with the same layout is allowed (the layout check is a warning only)
                ctx["prev_style"] = ctx["style"]
                ctx["prev"] = {"brains": {"7": {"data": {"description": "x"}}}}
                state = brains.new_state(prod)
                status = brains.run_pipeline(state, ctx, lambda s: None, pins_on=True)
                self.assertEqual([c for c in state["checks"] if c[1] == "BLOCK"], [], prod + " repeat")
                self.assertEqual(status, "waiting_approval", prod + " repeat")
        finally:
            engine.call_slot = original


class NicheCharts(unittest.TestCase):
    """Extra Work and Invoice: the Charts table must equal the summary it reads, and the chart must be one stacked column chart."""
    @classmethod
    def setUpClass(cls):
        if not HAS:
            return
        from datetime import date as _d
        ew = load_workbook(io.BytesIO(sheets.build_workbook("change_orders", "USD", "Gripco", "laptop", protect=False, trade="plumber", brand="Gripco")))
        ew["Job Summary"]["A4"] = "Job A"
        e = ew["Extra Work Log"]
        for col, v in {"B": "Job A", "C": _d(2026, 12, 1), "G": 2, "H": 45, "I": 100, "M": "Approved", "N": 228, "R": 100}.items():
            e[f"{col}4"] = v
        iv = load_workbook(io.BytesIO(sheets.build_workbook("receivables", "USD", "Gripco", "laptop", protect=False, trade="plumber", brand="Gripco")))
        iv["Customer Statement"]["A4"] = "Client A"
        i = iv["Invoice Tracker"]
        for col, v in {"A": "1001", "B": "Client A", "C": _d(2026, 12, 1), "E": 1000, "F": 400}.items():
            i[f"{col}4"] = v
        cls.dir = tempfile.mkdtemp()
        for name, wb in (("extra", ew), ("invoice", iv)):
            b = io.BytesIO(); wb.save(b); open(os.path.join(cls.dir, name + ".xlsx"), "wb").write(b.getvalue())
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "out"),
                        os.path.join(cls.dir, "extra.xlsx"), os.path.join(cls.dir, "invoice.xlsx")],
                       capture_output=True, timeout=600, check=True)
        cls.ew = load_workbook(os.path.join(cls.dir, "out", "extra.xlsx"), data_only=True)
        cls.iv = load_workbook(os.path.join(cls.dir, "out", "invoice.xlsx"), data_only=True)
        cls.ew_bytes = sheets.build_workbook("change_orders", "USD", "Gripco", "laptop", protect=True, trade="plumber", brand="Gripco")
        cls.iv_bytes = sheets.build_workbook("receivables", "USD", "Gripco", "laptop", protect=True, trade="plumber", brand="Gripco")

    @classmethod
    def tearDownClass(cls):
        if HAS:
            shutil.rmtree(cls.dir, ignore_errors=True)

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_extra_work_chart_table_matches_job_summary(self):
        c = self.ew["Charts"]
        self.assertEqual(c["A28"].value, "Job A")
        self.assertAlmostEqual(c["B28"].value, 100, places=2)   # billed so far
        self.assertAlmostEqual(c["C28"].value, 128, places=2)   # 228 approved - 100 billed
        self.assertEqual(c["B27"].value, "Billed so far")

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_invoice_chart_table_matches_customer_statement(self):
        c = self.iv["Charts"]
        self.assertEqual(c["A28"].value, "Client A")
        self.assertAlmostEqual(c["B28"].value, 400, places=2)   # paid
        self.assertAlmostEqual(c["C28"].value, 600, places=2)   # balance
        self.assertEqual(c["B27"].value, "Paid")

    def test_each_chart_is_one_stacked_column_chart_in_brand_colours(self):
        for name, data in (("extra", self.ew_bytes), ("invoice", self.iv_bytes)):
            z = zipfile.ZipFile(io.BytesIO(data))
            charts = [n for n in z.namelist() if n.startswith("xl/charts/chart")]
            self.assertEqual(len(charts), 1, name)
            xml = z.read(charts[0]).decode("utf-8", "ignore")
            self.assertEqual(re.findall(r'barDir val="(\w+)"', xml), ["col"], name)
            self.assertEqual(re.findall(r'grouping val="(\w+)"', xml), ["stacked"], name)
            self.assertIn("'Charts'!$B$28:$B$37", xml, name)
            self.assertIn("'Charts'!$C$28:$C$37", xml, name)
            self.assertEqual(sorted(set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', xml))), ["1E3A8A", "F59E0B"], name)


class BundleUpgrade(unittest.TestCase):
    """The all-in-one bundle: seven tabs, linked figures, and three charts that read the right cells."""
    @classmethod
    def setUpClass(cls):
        if not HAS:
            return
        from datetime import date as _d
        wb = load_workbook(io.BytesIO(sheets.build_workbook("bundle", "USD", "Gripco", "laptop", protect=False, trade="plumber", brand="Gripco")))
        wb["Settings"]["B15"] = 45  # default labour rate for extra work
        j = wb["Job Costing"]
        for col, v in zip("ABDEFH", ["J-1", "Job A", 350, 3, 45, 40]):
            j[f"{col}4"] = v
        e = wb["Extra Work Log"]
        for col, v in {"B": "Job A", "C": _d(2026, 12, 1), "G": 2, "I": 100, "M": "Approved", "N": 228, "R": 100, "P": "Partly billed"}.items():
            e[f"{col}4"] = v
        inv = wb["Invoice Tracker"]
        for col, v in {"A": "1001", "B": "Client A", "C": _d(2026, 12, 1), "E": 1000, "F": 400}.items():
            inv[f"{col}4"] = v
        cls.dir = tempfile.mkdtemp()
        src = os.path.join(cls.dir, "bundle.xlsx")
        b = io.BytesIO(); wb.save(b); open(src, "wb").write(b.getvalue())
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "out"), src],
                       capture_output=True, timeout=600, check=True)
        cls.r = load_workbook(os.path.join(cls.dir, "out", "bundle.xlsx"), data_only=True)
        cls.locked = sheets.build_workbook("bundle", "USD", "Gripco", "phone", protect=True, trade="plumber", brand="Gripco")

    @classmethod
    def tearDownClass(cls):
        if HAS:
            shutil.rmtree(cls.dir, ignore_errors=True)

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_job_table_and_revenue_split(self):
        c = self.r["Charts"]
        self.assertEqual(c["A61"].value, "Job A")
        self.assertAlmostEqual(c["B61"].value, 196, places=2)    # total cost incl. overhead
        self.assertAlmostEqual(c["C61"].value, 154, places=2)    # profit
        self.assertAlmostEqual(c["B74"].value, 175, places=2)    # direct cost
        self.assertAlmostEqual(c["B75"].value, 21, places=2)     # overhead
        self.assertAlmostEqual(c["B76"].value, 154, places=2)    # profit

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_invoice_table(self):
        c = self.r["Charts"]
        self.assertAlmostEqual(c["B80"].value, 400, places=2)    # paid
        self.assertAlmostEqual(c["B81"].value, 600, places=2)    # outstanding

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_profit_with_approved_extra_work_uses_the_default_rate(self):
        # job profit 154 + approved 228 - (2 h x default 45 + 100 materials = 190) = 192
        d = self.r["Dashboard"]
        val = next(d[f"B{r}"].value for r in range(1, d.max_row + 1) if d[f"A{r}"].value == "Total profit incl. approved extra work")
        self.assertAlmostEqual(val, 192, places=2)

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_no_error_cells_after_recalculation(self):
        errs = [f"{ws.title}!{c.coordinate}" for ws in self.r.worksheets for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith(("#", "Err:"))]
        self.assertEqual(errs, [])

    def test_three_charts_one_bar_two_donuts_in_brand_colours(self):
        z = zipfile.ZipFile(io.BytesIO(self.locked))
        charts = sorted(n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n))
        self.assertEqual(len(charts), 3)
        bar = z.read(charts[0]).decode("utf-8", "ignore")
        self.assertEqual(re.findall(r'barDir val="(\w+)"', bar), ["bar"])  # horizontal stacked bars
        self.assertEqual(re.findall(r'grouping val="(\w+)"', bar), ["stacked"])
        self.assertIn("'Charts'!$B$61:$B$70", bar)
        donut1 = z.read(charts[1]).decode("utf-8", "ignore")
        donut2 = z.read(charts[2]).decode("utf-8", "ignore")
        self.assertIn("doughnutChart", donut1)
        self.assertIn("doughnutChart", donut2)
        self.assertIn("'Charts'!$B$74:$B$76", donut1)
        self.assertIn("'Charts'!$B$80:$B$81", donut2)
        self.assertGreaterEqual(len(set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', donut1))), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
