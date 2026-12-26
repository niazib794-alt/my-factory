"""Hero bundle upgrade: labour-rate warning, profit split, billing rule, job-name check, top-10 chart source over
300 rows, print setup and guide wording. Values are recalculated in LibreOffice; skipped with a warning if absent."""
import io, os, shutil, subprocess, sys, tempfile, unittest, warnings
from datetime import date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import brains  # noqa: E402
import sheets  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
if not HAS:
    warnings.warn("LibreOffice not found: hero upgrade recalculation tests are SKIPPED, not passed")
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")


@unittest.skipUnless(HAS, "LibreOffice not installed")
class HeroBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wb = load_workbook(io.BytesIO(sheets.build_workbook("bundle", "USD", "Gripco", "laptop", protect=False, trade="plumber", brand="Gripco")))
        wb["Settings"]["B15"] = 45
        j = wb["Job Costing"]
        # four jobs with a status each; revenue only, so profit = quote (no costs typed)
        jobs = [("Won job", 100, "Won"), ("Done job", 50, "Completed"), ("Quoted job", 30, "Quoted"), ("Lost job", 20, "Lost")]
        for i, (name, rev, st) in enumerate(jobs):
            r = 4 + i
            j[f"A{r}"], j[f"B{r}"], j[f"D{r}"], j[f"S{r}"] = f"J-{i+1}", name, rev, st
        # labour hours with no rate: must be flagged
        j["B8"], j["D8"], j["E8"] = "No rate job", 200, 3
        # a 300-row check: the biggest job is on the last row of the range
        j["B303"], j["D303"], j["S303"] = "Biggest job", 999, "Won"
        e = wb["Extra Work Log"]
        e["B4"], e["C4"], e["M4"], e["N4"], e["P4"] = "Won job", date(2026, 12, 1), "Waiting for client", None, "Not billed"
        e["B5"], e["C5"], e["M5"], e["P5"] = "Won job", date(2026, 12, 1), "Approved", None
        e["B6"], e["C6"], e["M6"], e["N6"] = "Unknown job", date(2026, 12, 1), "Approved", 80
        e["P6"] = "Not billed"
        e["K4"], e["K5"], e["K6"] = 0.2, 0.2, 0.2  # a markup is typed, so only the billing and job rules show
        inv = wb["Invoice Tracker"]
        inv["A4"], inv["B4"], inv["C4"], inv["E4"] = "1001", "Won job", date(2026, 12, 1), 500
        inv["B5"], inv["C5"], inv["E5"] = "Nobody", date(2026, 12, 1), 300
        inv["O4"], inv["P4"] = 100, "VAT 20% included"
        cls.dir = tempfile.mkdtemp()
        src = os.path.join(cls.dir, "hero.xlsx")
        b = io.BytesIO(); wb.save(b); open(src, "wb").write(b.getvalue())
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "out"), src],
                       capture_output=True, timeout=600, check=True)
        cls.r = load_workbook(os.path.join(cls.dir, "out", "hero.xlsx"), data_only=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def dash(self, label):
        d = self.r["Dashboard"]
        for r in range(1, d.max_row + 1):
            if d[f"A{r}"].value == label:
                return d[f"B{r}"].value
        raise KeyError(label)

    def test_labour_rate_missing_is_flagged_on_the_row_and_the_dashboard(self):
        self.assertEqual(self.r["Job Costing"]["U8"].value, "Labor rate missing")
        self.assertEqual(self.dash("Labour rate missing (job rows)"), 1)

    def test_profit_split_by_status(self):
        # won 100 + completed 50 = actual 150; quoted 30 = pipeline; lost 20 shown apart, not in actual or pipeline
        self.assertAlmostEqual(self.dash("Actual profit: Won and Completed jobs"), 100 + 50 + 999, places=2)  # 999 is a Won job on row 303
        self.assertAlmostEqual(self.dash("Pipeline profit: Quoted jobs (not yet won)"), 30, places=2)
        self.assertAlmostEqual(self.dash("Lost jobs: excluded from actual and pipeline"), 20, places=2)

    def test_billing_only_asked_for_approved_rows(self):
        self.assertEqual(self.r["Extra Work Log"]["U4"].value, "OK")            # waiting, billing not needed
        self.assertEqual(self.r["Extra Work Log"]["U5"].value, "Choose Billing")  # approved, billing blank

    def test_job_name_cross_check_is_a_warning(self):
        self.assertEqual(self.r["Extra Work Log"]["U6"].value, "Job name not in Job Costing (check spelling)")
        self.assertEqual(self.r["Invoice Tracker"]["Q5"].value, "Client / job not in Job Costing (check spelling)")
        self.assertEqual(self.r["Invoice Tracker"]["Q4"].value, "OK")

    def test_deposit_and_tax_columns_are_informational(self):
        inv = self.r["Invoice Tracker"]
        self.assertEqual(inv["O4"].value, 100)
        self.assertEqual(inv["P4"].value, "VAT 20% included")
        self.assertAlmostEqual(inv["G4"].value, 500, places=2)   # balance unchanged by the deposit column

    def test_top_ten_chart_source_finds_the_biggest_job_on_row_303(self):
        c = self.r["Charts"]
        self.assertEqual(c["A61"].value, "Biggest job")
        self.assertAlmostEqual(c["B61"].value, 0, places=2)  # no costs typed for that job, so cost 0
        names = [c[f"A{r}"].value for r in range(61, 71)]
        self.assertEqual(names[1], "No rate job")  # revenue 200 is the second largest
        self.assertEqual(names[2], "Won job")      # revenue 100 is the third

    def test_top_three_summary_matches_the_existing_figures(self):
        d = self.r["Dashboard"]
        top = {d[f"A{r}"].value: d[f"B{r}"].value for r in range(3, 8) if d[f"A{r}"].value}
        self.assertAlmostEqual(top["1. Approved, still to bill"], self.dash("Approved, still to bill"), places=2)
        self.assertAlmostEqual(top["2. Overdue balance"], self.dash("Overdue balance"), places=2)
        self.assertEqual(top["3. Jobs to check (below target margin or labour rate missing)"], 1)  # the No rate job

    def test_no_error_cells_after_recalculation(self):
        errs = [f"{ws.title}!{c.coordinate}" for ws in self.r.worksheets for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith(ERR)]
        self.assertEqual(errs, [])


class HeroPresentation(unittest.TestCase):
    def test_print_setup_on_summary_tabs(self):
        wb = load_workbook(io.BytesIO(sheets.build_workbook("bundle", "USD", "Gripco", "laptop", protect=True, trade="plumber", brand="Gripco")))
        for name in ("Dashboard", "Invoice Tracker", "Charts"):
            self.assertEqual(wb[name].page_setup.orientation, "landscape", name)
            self.assertEqual(wb[name].page_setup.fitToWidth, 1, name)
        self.assertEqual(wb["Dashboard"].print_area.split("!")[1], "$A$1:$C$" + str(wb["Dashboard"].max_row))

    def test_guide_says_charts_are_read_only_and_has_first_60_seconds(self):
        guide = brains.how_to_text({}, "bundle")
        self.assertIn("Charts: auto-linked and read-only", guide)
        self.assertNotIn("Charts: type one row", guide)
        self.assertIn("First 60 Seconds", guide)
        self.assertNotIn("where you type your job data", guide.split("Charts")[1].split("\n")[0])

    def test_currency_switch_changes_money_headers(self):
        wb = load_workbook(io.BytesIO(sheets.build_workbook("bundle", "GBP", "Gripco", "laptop", protect=True, trade="plumber", brand="Gripco")))
        self.assertEqual(wb["Settings"]["B5"].value, "GBP")


if __name__ == "__main__":
    unittest.main(verbosity=2)
