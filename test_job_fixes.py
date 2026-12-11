"""Small fixes to the Job Costing workbook: checked in LibreOffice."""
import io, os, shutil, subprocess, sys, tempfile, unittest
from datetime import date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import jobcosting_v3 as J  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")


def edited(edits, layout="laptop", locked=False):
    wb = load_workbook(io.BytesIO(J.workbook_bytes(layout=layout, locked=locked)))
    for (sheet, cell), v in edits.items():
        wb[sheet][cell] = v
    b = io.BytesIO(); wb.save(b); return b.getvalue()


@unittest.skipUnless(HAS, "LibreOffice not installed")
class JobFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.mkdtemp()
        cases = {
            "base": edited({("Job Costing", "A4"): "J-1", ("Job Costing", "B4"): "Job A", ("Job Costing", "D4"): 350,
                            ("Job Costing", "E4"): 3, ("Job Costing", "F4"): 45, ("Job Costing", "H4"): 40,
                            ("Job Costing", "S4"): "Won", ("Job Costing", "A5"): "J-2", ("Job Costing", "B5"): "Job B",
                            ("Job Costing", "D5"): 100, ("Job Costing", "S5"): "Completed",
                            ("Change Orders", "B4"): "Job A", ("Change Orders", "C4"): date(2026, 12, 1),
                            ("Change Orders", "G4"): 2, ("Change Orders", "H4"): 45, ("Change Orders", "I4"): 100,
                            ("Change Orders", "M4"): "Approved", ("Change Orders", "N4"): 228, ("Change Orders", "R4"): 100,
                            ("Client Quote", "A11"): "Repair", ("Client Quote", "B11"): 2, ("Client Quote", "C11"): 100,
                            ("Settings", "B13"): 0.10}),
            "tax20": edited({("Client Quote", "A11"): "Repair", ("Client Quote", "B11"): 2, ("Client Quote", "C11"): 100,
                             ("Settings", "B13"): 0.20}),
        }
        for name, data in cases.items():
            p = os.path.join(d, name + ".xlsx"); open(p, "wb").write(data)
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(d, "out")]
                       + [os.path.join(d, n + ".xlsx") for n in cases], capture_output=True, timeout=900)
        cls.r = {n: load_workbook(os.path.join(d, "out", n + ".xlsx"), data_only=True) for n in cases}

    def dash(self, case, label):
        ws = self.r[case]["Dashboard"]
        for row in range(1, ws.max_row + 1):
            if ws[f"A{row}"].value == label:
                return ws[f"B{row}"].value
        raise KeyError(label)

    def test_tax_comes_only_from_settings(self):
        q = self.r["base"]["Client Quote"]
        self.assertEqual(q["C43"].value, "Tax")
        self.assertAlmostEqual(q["D43"].value, 0.10 * q["D42"].value, places=2)
        q2 = self.r["tax20"]["Client Quote"]
        self.assertAlmostEqual(q2["D43"].value, 0.20 * q2["D42"].value, places=2)

    def test_jobs_won_counts_won_and_completed(self):
        self.assertEqual(self.dash("base", "Jobs won"), 2)

    def test_profit_including_approved_change_orders(self):
        # the approved change order: 228 charged, cost 2 h x 45 + 100 materials = 190
        # job A profit 154 + job B profit 100 (no cost typed) = 254 job profit; 254 + 228 - 190 = 292
        self.assertAlmostEqual(self.dash("base", "Total profit"), 254, places=2)
        self.assertAlmostEqual(self.dash("base", "Total profit incl. approved change orders"), 292, places=2)

    def test_billing_formula_blank_until_a_job_is_typed(self):
        co = self.r["base"]["Change Orders"]
        self.assertEqual(co["P4"].value, "Not billed")
        self.assertIn(co["P5"].value, (None, ""))

    def test_no_error_cells(self):
        for name, wb in self.r.items():
            errs = [f"{ws.title}!{c.coordinate}" for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith(ERR)]
            self.assertEqual(errs, [], name)

    def test_colours_fonts_and_borders_in_the_file(self):
        wb = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=True)))
        for sheet in ("Job Costing", "Change Orders"):
            h = wb[sheet]["A3"]
            self.assertEqual(h.fill.fgColor.rgb[-6:], "1E3A8A", sheet)
            self.assertEqual(h.font.sz, 12, sheet)
            self.assertTrue(h.font.b, sheet)
        q = wb["Client Quote"]
        self.assertEqual(q["C42"].value, "Subtotal")
        self.assertEqual(q["C42"].border.top.style, "thick")
        heavy = [(ws.title, c.coordinate) for ws in wb.worksheets for row in ws.iter_rows() for c in row
                 if c.border and c.border.top and c.border.top.style in ("thick", "double", "medium") and not (ws.title == "Client Quote" and c.row == 42)]
        self.assertEqual(heavy, [], "only the Subtotal row may have a heavy top border")

    def test_settings_b7_and_locking(self):
        wb_unlocked = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=False)))
        b7 = wb_unlocked["Settings"]["B7"]
        self.assertEqual(b7.fill.fgColor.rgb[-6:], "FFF2CC")
        self.assertEqual(b7.font.name, "Arial")
        self.assertEqual(b7.font.sz, 12)
        self.assertFalse(b7.protection.locked)
        locked_cells = sum(1 for ws in wb_unlocked.worksheets for row in ws.iter_rows() for c in row
                           if c.value is not None and c.protection.locked)
        self.assertEqual(locked_cells, 0, "UNLOCKED file: every cell must be unlocked")
        wb_locked = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=True)))
        self.assertTrue(wb_locked["Job Costing"]["M4"].protection.locked)
        self.assertTrue(all(ws.protection.sheet for ws in wb_locked.worksheets))

    def test_print_and_freeze(self):
        for layout, freeze in (("phone", "B4"), ("laptop", "C4")):
            wb = load_workbook(io.BytesIO(J.workbook_bytes(layout=layout, locked=True)))
            self.assertEqual(wb["Job Costing"].freeze_panes, freeze)
            self.assertEqual(wb["Change Orders"].freeze_panes, freeze)
            self.assertEqual(wb["Job Costing"].print_area.split("!")[1], "$A$1:$T$303")
            self.assertEqual(wb["Change Orders"].print_area.split("!")[1], "$A$1:$W$303")
            self.assertEqual(wb["Client Quote"].print_area.split("!")[1], "$A$1:$D$45")
            self.assertEqual(wb["Dashboard"].print_area.split("!")[0], "'Dashboard'")
            for name in ("Job Costing", "Client Quote", "Change Orders", "Dashboard"):
                self.assertEqual(wb[name].page_setup.fitToWidth, 1, name)
                self.assertIn("3:3", str(wb[name].print_title_rows).replace("$", ""), name)

    def test_change_orders_billing_formula_in_every_row(self):
        wb = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=True)))
        self.assertEqual(wb["Change Orders"]["P303"].value, '=IF(B303="","","Not billed")')


if __name__ == "__main__":
    unittest.main(verbosity=2)
