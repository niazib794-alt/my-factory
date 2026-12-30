"""BLANK and SAMPLE bundle from the same code: identical formulas, the sample rows drive real top-3 amounts,
and the BLANK edition has no sample rows. Values are recalculated in LibreOffice (skipped with a warning if absent)."""
import io, os, shutil, subprocess, sys, tempfile, unittest, warnings
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import sheets  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
if not HAS:
    warnings.warn("LibreOffice not found: SAMPLE/BLANK recalculation tests are SKIPPED, not passed")
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")


def _build(sample):
    return sheets.build_workbook("bundle", "USD", "Gripco", "laptop", protect=True, trade="plumber", brand="Gripco", sample=sample)


class SampleBlank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.blank_bytes, cls.sample_bytes = _build(False), _build(True)
        cls.wb_blank = load_workbook(io.BytesIO(cls.blank_bytes))
        cls.wb_sample = load_workbook(io.BytesIO(cls.sample_bytes))
        if HAS:
            for tag, data in (("blank", cls.blank_bytes), ("sample", cls.sample_bytes)):
                open(os.path.join(cls.dir, f"{tag}.xlsx"), "wb").write(data)
            subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(cls.dir, "rc"),
                            os.path.join(cls.dir, "blank.xlsx"), os.path.join(cls.dir, "sample.xlsx")],
                           capture_output=True, timeout=600, check=True)
            cls.rb = load_workbook(os.path.join(cls.dir, "rc", "blank.xlsx"), data_only=True)
            cls.rs = load_workbook(os.path.join(cls.dir, "rc", "sample.xlsx"), data_only=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def _formulas(self, wb):
        return {f"{ws.title}!{c.coordinate}": c.value for ws in wb.worksheets for row in ws.iter_rows()
                for c in row if isinstance(c.value, str) and c.value.startswith("=")}

    def test_same_formulas_and_sheets_in_both_editions(self):
        self.assertEqual(len(self._formulas(self.wb_blank)), 5521)
        self.assertEqual(self._formulas(self.wb_blank), self._formulas(self.wb_sample))
        self.assertEqual(self.wb_blank.sheetnames, self.wb_sample.sheetnames)
        self.assertEqual(len(self.wb_sample.sheetnames), 7)

    def test_blank_has_no_sample_rows(self):
        self.assertIsNone(self.wb_blank["Job Costing"]["B4"].value)
        self.assertIsNone(self.wb_blank["Extra Work Log"]["B4"].value)
        self.assertIsNone(self.wb_blank["Invoice Tracker"]["B4"].value)

    def test_start_line_in_both_editions(self):
        for wb in (self.wb_blank, self.wb_sample):
            texts = [str(c.value) for row in wb["START HERE"].iter_rows() for c in row if c.value]
            self.assertIn("Before you start: set your markup % and labor rate in Settings.", texts)

    def test_kpi_display_shows_dash_for_zero_and_amounts_otherwise(self):
        d = self.wb_blank["Dashboard"]
        fmts = {d[f"A{r}"].value: d[f"B{r}"].number_format for r in range(4, 7)}
        self.assertIn("–", fmts["Approved still to bill"])
        self.assertIn("–", fmts["Jobs to check"])

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_blank_top_three_are_zero_and_sample_top_three_are_real_amounts(self):
        def top(wb):
            d = wb["Dashboard"]
            return {d[f"A{r}"].value: d[f"B{r}"].value for r in range(4, 7)}
        self.assertEqual(top(self.rb), {"Approved still to bill": 0, "Overdue balance": 0, "Jobs to check": 0})
        self.assertEqual(top(self.rs), {"Approved still to bill": 360, "Overdue balance": 1800, "Jobs to check": 1})

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_sample_covers_the_four_required_cases(self):
        j = self.rs["Job Costing"]
        below = [j[f"R{r}"].value for r in range(4, 9) if j[f"B{r}"].value and j[f"S{r}"].value != "Lost"]
        self.assertTrue(any(isinstance(m, (int, float)) and m < 0.30 for m in below))            # below target margin
        e = self.rs["Extra Work Log"]
        self.assertEqual(e["M4"].value, "Approved")
        self.assertEqual(e["T4"].value, 360)                                                      # approved, still to bill
        self.assertEqual(e["M5"].value, "Waiting for client")                                      # waiting request
        iv = self.rs["Invoice Tracker"]
        self.assertEqual(iv["I6"].value, "90+ days")                                              # 90+ days overdue

    @unittest.skipUnless(HAS, "LibreOffice not installed")
    def test_no_error_cells_in_either_edition(self):
        for wb in (self.rb, self.rs):
            errs = [c.coordinate for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith(ERR)]
            self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
