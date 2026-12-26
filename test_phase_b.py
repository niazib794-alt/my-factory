"""Phase B calculation tests. Every value is recalculated by LibreOffice and compared with an independent calculation.
Run: python3 -m unittest discover -s tests -v   (needs LibreOffice 'soffice' on PATH)
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import niches_phase_b as N  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

TODAY = date(2026, 12, 14)  # fixed reference date, so the results never depend on the day the tests run
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")
HAS = shutil.which("soffice") is not None
if not HAS:
    import warnings as _w
    _w.warn("LibreOffice not found: the Phase B calculation tests are SKIPPED, not passed")


def _fix_today(wb):
    """Replace TODAY() in the test copies with the fixed reference date."""
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and "TODAY()" in c.value:
                    c.value = c.value.replace("TODAY()", f"DATE({TODAY.year},{TODAY.month},{TODAY.day})")


def build_with(product, edits, settings=None, layout="laptop", **kw):
    data = N.workbook_bytes(product, layout=layout, locked=False, **kw)
    wb = load_workbook(io.BytesIO(data))
    _fix_today(wb)
    for (sheet, cell), value in edits.items():
        wb[sheet][cell] = value
    for cell, value in (settings or {}).items():
        wb[N.SET][cell] = value
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


class Harness:
    """Collects test workbooks, recalculates them all in one LibreOffice run, and reads the results."""
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.cases = {}

    def add(self, name, data):
        path = os.path.join(self.dir, name + ".xlsx")
        open(path, "wb").write(data)
        self.cases[name] = path

    def run(self):
        out = os.path.join(self.dir, "out")
        files = list(self.cases.values())
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", out] + files,
                       capture_output=True, timeout=900, check=True)
        self.results = {n: load_workbook(os.path.join(out, os.path.basename(p)), data_only=True)
                        for n, p in self.cases.items()}

    def v(self, case, sheet, cell):
        return self.results[case][sheet][cell].value

    def dash(self, case, label):
        ws = self.results[case][N.DASH]
        for r in range(1, ws.max_row + 1):
            if ws[f"A{r}"].value == label:
                return ws[f"B{r}"].value
        raise KeyError(label)

    def errors(self, case):
        wb = self.results[case]
        return [f"{ws.title}!{c.coordinate}" for ws in wb.worksheets for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith(ERR)]


def close(a, b, tol=0.01):
    """Numbers match within tol. None only matches None (never 0), and text must match text."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(float(a) - float(b)) < tol


@unittest.skipUnless(HAS, "LibreOffice not installed")
class PhaseB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        h = Harness()
        today = TODAY
        # ---------- Extra Work: defaults applied (markup 20%, labor rate 45)
        ew = {("Extra Work Log", "A4"): "C-1", ("Extra Work Log", "B4"): "Job A", ("Extra Work Log", "C4"): today - timedelta(days=10),
              ("Extra Work Log", "G4"): 2, ("Extra Work Log", "I4"): 100, ("Extra Work Log", "M4"): "Approved",
              ("Extra Work Log", "N4"): 228, ("Extra Work Log", "O4"): today, ("Extra Work Log", "P4"): "Partly billed",
              ("Extra Work Log", "R4"): 100,
              # row 5: labour rate blank, default rate 0 -> Row check asks for a rate
              ("Extra Work Log", "B5"): "Job B", ("Extra Work Log", "C5"): today, ("Extra Work Log", "G5"): 2,
              ("Extra Work Log", "I5"): 100, ("Extra Work Log", "K5"): 0.1, ("Extra Work Log", "M5"): "Waiting for client",
              # row 6: markup blank and default 0 -> warning; rate given
              ("Extra Work Log", "B6"): "Job C", ("Extra Work Log", "C6"): today, ("Extra Work Log", "G6"): 1,
              ("Extra Work Log", "H6"): 50, ("Extra Work Log", "I6"): 100, ("Extra Work Log", "M6"): "Waiting for client",
              # row 7: text in hours
              ("Extra Work Log", "B7"): "Job D", ("Extra Work Log", "C7"): today, ("Extra Work Log", "G7"): "two",
              ("Extra Work Log", "P7"): "Not billed", ("Extra Work Log", "M7"): "Waiting for client",
              # row 8: billed more than approved
              ("Extra Work Log", "B8"): "Job E", ("Extra Work Log", "C8"): today, ("Extra Work Log", "G8"): 1,
              ("Extra Work Log", "H8"): 40, ("Extra Work Log", "M8"): "Approved", ("Extra Work Log", "N8"): 50,
              ("Extra Work Log", "P8"): "Billed", ("Extra Work Log", "R8"): 80, ("Extra Work Log", "O8"): today,
              # row 9: rejected
              ("Extra Work Log", "B9"): "Job F", ("Extra Work Log", "C9"): today, ("Extra Work Log", "G9"): 1,
              ("Extra Work Log", "H9"): 30, ("Extra Work Log", "M9"): "Rejected", ("Extra Work Log", "P9"): "Not billed",
              # Job Summary and Change Order Form
              ("Job Summary", "A4"): "Job A",
              ("Change Order Form", "A11"): "Board repair", ("Change Order Form", "B11"): 2, ("Change Order Form", "C11"): 50,
              ("Change Order Form", "A12"): "Trim", ("Change Order Form", "B12"): "x", ("Change Order Form", "C12"): 50}
        h.add("extra_defaults", build_with("extra_work", ew, settings={"B8": 0.2, "B9": 45}))
        h.add("extra_no_rate", build_with("extra_work", ew, settings={"B8": 0.2, "B9": 0}))
        h.add("extra_no_markup", build_with("extra_work", ew, settings={"B8": 0, "B9": 45}))
        # ---------- Invoice & payments
        inv = {("Invoice Tracker", "A4"): "1001", ("Invoice Tracker", "B4"): "Client A", ("Invoice Tracker", "C4"): today - timedelta(days=75),
               ("Invoice Tracker", "E4"): 1000, ("Invoice Tracker", "F4"): 400, ("Invoice Tracker", "L4"): today - timedelta(days=1),
               ("Invoice Tracker", "B5"): "Client B", ("Invoice Tracker", "D5"): today + timedelta(days=10),
               ("Invoice Tracker", "E5"): 1000, ("Invoice Tracker", "F5"): 400,
               ("Invoice Tracker", "B6"): "Client A", ("Invoice Tracker", "C6"): today - timedelta(days=10),
               ("Invoice Tracker", "E6"): 500, ("Invoice Tracker", "F6"): 500,
               ("Invoice Tracker", "B7"): "Client C", ("Invoice Tracker", "C7"): today, ("Invoice Tracker", "E7"): "abc",
               ("Customer Statement", "A4"): "Client A"}
        h.add("invoice", build_with("invoice", inv, settings={"B8": 30, "B9": 0.05, "B10": 7}))
        # ---------- Bundle: job, extra and invoice parts, each with its own Settings cells
        bd = {("Job Costing", "A4"): "J-1", ("Job Costing", "B4"): "Job A", ("Job Costing", "D4"): 350,
              ("Job Costing", "E4"): 3, ("Job Costing", "F4"): 45, ("Job Costing", "H4"): 40,
              ("Extra Work Log", "B4"): "Job A", ("Extra Work Log", "C4"): today, ("Extra Work Log", "G4"): 2,
              ("Extra Work Log", "I4"): 100, ("Extra Work Log", "M4"): "Approved", ("Extra Work Log", "N4"): 228,
              ("Extra Work Log", "O4"): today, ("Extra Work Log", "P4"): "Not billed",
              ("Invoice Tracker", "A4"): "2001", ("Invoice Tracker", "B4"): "Client A", ("Invoice Tracker", "C4"): today - timedelta(days=75),
              ("Invoice Tracker", "E4"): 1000, ("Invoice Tracker", "F4"): 400}
        h.add("bundle", build_with("bundle", bd, settings={"B14": 0.2, "B15": 45, "B16": 30, "B17": 0.05, "B18": 7}))
        h.add("bundle_terms15", build_with("bundle", bd, settings={"B14": 0.2, "B15": 45, "B16": 15, "B17": 0.05, "B18": 7}))
        for product in ("extra_work", "invoice", "bundle"):
            h.add(f"{product}_fresh", N.workbook_bytes(product, layout="phone", locked=True))
        h.run()
        cls.h = h

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.h.dir, ignore_errors=True)

    # ---------------- structure
    def test_six_tabs_each_product_both_layouts(self):
        for p in N.SCHEMA_TABS:
            for layout in ("phone", "laptop"):
                wb = load_workbook(io.BytesIO(N.workbook_bytes(p, layout=layout, locked=True)))
                self.assertEqual(wb.sheetnames, N.SCHEMA_TABS[p], (p, layout))

    def test_locked_files_protected_and_no_error_cells_on_fresh_files(self):
        for p in N.SCHEMA_TABS:
            self.assertEqual(self.h.errors(f"{p}_fresh"), [], p)
            wb = load_workbook(io.BytesIO(N.workbook_bytes(p, layout="phone", locked=True)))
            self.assertTrue(all(ws.protection.sheet for ws in wb.worksheets), p)

    # ---------------- Extra Work
    def test_extra_work_proposed_uses_settings_defaults(self):
        # (2 h x 45 default rate + 100 materials) x (1 + 20% default markup) = 228
        self.assertTrue(close(self.h.v("extra_defaults", "Extra Work Log", "L4"), 228))
        self.assertEqual(self.h.v("extra_defaults", "Extra Work Log", "U4"), "OK")
        self.assertTrue(close(self.h.v("extra_defaults", "Extra Work Log", "T4"), 128))   # 228 approved - 100 billed

    def test_extra_work_missing_rate_is_flagged_not_silent(self):
        self.assertEqual(self.h.v("extra_no_rate", "Extra Work Log", "U5"), "Labor rate missing")

    def test_extra_work_blank_markup_default_zero_is_flagged(self):
        self.assertEqual(self.h.v("extra_no_markup", "Extra Work Log", "U6"), "Markup blank and default is 0%")
        self.assertTrue(close(self.h.v("extra_no_markup", "Extra Work Log", "L6"), 150))   # (50 + 100) x 1

    def test_extra_work_text_hours_shows_message_and_totals_survive(self):
        self.assertEqual(self.h.v("extra_defaults", "Extra Work Log", "L7"), "Check numbers")
        self.assertEqual(self.h.errors("extra_defaults"), [])

    def test_extra_work_billed_more_than_approved(self):
        self.assertEqual(self.h.v("extra_defaults", "Extra Work Log", "U8"), "Billed more than approved")
        self.assertTrue(close(self.h.v("extra_defaults", "Extra Work Log", "T8"), 0))

    def test_extra_work_dashboard(self):
        d = lambda label: self.h.dash("extra_defaults", label)
        self.assertEqual(d("Requests logged"), 6)
        self.assertEqual(d("Waiting for client"), 3)
        self.assertEqual(d("Rejected"), 1)
        self.assertTrue(close(d("Approved, still to bill"), 128))
        self.assertEqual(d("Approved but no amount typed"), 0)
        self.assertEqual(d("Billed more than approved"), 1)
        self.assertEqual(d("Rows with a message in Row check"), 2)  # row 7 (text in hours) and row 8 (billed above approved)

    def test_job_summary_and_change_order_form(self):
        js = self.h.results["extra_defaults"]["Job Summary"]
        self.assertEqual(js["B4"].value, 1)           # only row 4 is Job A
        self.assertTrue(close(js["D4"].value, 228))   # approved amount for Job A
        cof = self.h.results["extra_defaults"]["Change Order Form"]
        self.assertTrue(close(cof["D11"].value, 100))         # 2 x 50
        self.assertEqual(cof["D12"].value, "Check numbers")   # text in quantity
        self.assertEqual(cof["D27"].value, "Check numbers")   # the total shows the message, not a wrong sum

    # ---------------- Invoice
    def test_invoice_balance_days_aging_status(self):
        r = lambda c: self.h.v("invoice", "Invoice Tracker", c)
        self.assertTrue(close(r("G4"), 600))
        self.assertTrue(close(r("H4"), 45))                  # invoice 75 days old, 30 day terms -> 45 days past due
        self.assertEqual(r("I4"), "31-60 days")
        self.assertEqual(r("J4"), "Overdue")

    def test_invoice_explicit_due_date_and_partly_paid(self):
        r = lambda c: self.h.v("invoice", "Invoice Tracker", c)
        self.assertTrue(close(r("H5"), 0))
        self.assertEqual(r("I5"), "Not yet due")
        self.assertEqual(r("J5"), "Partly paid")

    def test_invoice_paid_in_full(self):
        self.assertEqual(self.h.v("invoice", "Invoice Tracker", "J6"), "Paid")
        self.assertTrue(close(self.h.v("invoice", "Invoice Tracker", "G6"), 0))

    def test_invoice_text_amount_shows_message(self):
        r = lambda c: self.h.v("invoice", "Invoice Tracker", c)
        self.assertEqual(r("G7"), "Check numbers")
        self.assertEqual(r("I7"), "Check numbers")
        self.assertEqual(r("J7"), "Check numbers")
        self.assertEqual(self.h.errors("invoice"), [])

    def test_invoice_dashboard_figures(self):
        d = lambda label: self.h.dash("invoice", label)
        self.assertEqual(d("Invoices logged"), 4)
        self.assertTrue(close(d("Total invoiced"), 2500))
        self.assertTrue(close(d("Total paid to date"), 1300))
        self.assertTrue(close(d("Outstanding balance"), 1200))
        self.assertTrue(close(d("Overdue balance"), 600))
        self.assertEqual(d("Overdue invoices"), 1)
        self.assertTrue(close(d("Late fee estimate (not a charge)"), 30))   # 5% of 600
        self.assertEqual(d("Follow-ups due (next follow-up within the reminder days, or late)"), 1)

    def test_customer_statement(self):
        cs = self.h.results["invoice"]["Customer Statement"]
        self.assertEqual(cs["B4"].value, 2)
        self.assertTrue(close(cs["C4"].value, 1500))
        self.assertTrue(close(cs["D4"].value, 900))
        self.assertTrue(close(cs["E4"].value, 600))

    # ---------------- Bundle: each part reads its own Settings cells
    def test_bundle_job_part_uses_job_settings(self):
        jc = self.h.results["bundle"]["Job Costing"]
        self.assertTrue(close(jc["M4"].value, 175))
        self.assertTrue(close(jc["P4"].value, 196))
        self.assertTrue(close(jc["Q4"].value, 154))

    def test_bundle_extra_part_uses_extra_settings(self):
        self.assertTrue(close(self.h.v("bundle", "Extra Work Log", "L4"), 228))

    def test_bundle_invoice_part_uses_invoice_terms(self):
        self.assertTrue(close(self.h.v("bundle", "Invoice Tracker", "H4"), 45))
        self.assertTrue(close(self.h.v("bundle_terms15", "Invoice Tracker", "H4"), 60))   # 75 days - 15 day terms

    def test_bundle_dashboard_matches_standalone_sections(self):
        bundle_labels = [self.h.results["bundle"][N.DASH][f"A{r}"].value for r in range(3, self.h.results["bundle"][N.DASH].max_row + 1)]
        for label in ("Late fee estimate (not a charge)", "Follow-ups due (next follow-up within the reminder days, or late)",
                      "Approval rate", "Average days waiting (open)", "1-30 days", "Overdue invoices"):
            self.assertIn(label, [str(x) for x in bundle_labels], label)

    def test_bundle_no_error_cells(self):
        self.assertEqual(self.h.errors("bundle"), [])

    def test_fresh_files_have_no_error_cells(self):
        for p in N.SCHEMA_TABS:
            self.assertEqual(self.h.errors(f"{p}_fresh"), [], p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
