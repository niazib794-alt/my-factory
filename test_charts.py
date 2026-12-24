"""The 7th sheet 'Charts' (Job Costing only): one stacked column chart, linked by formulas, no macros."""
import io, os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import jobcosting_v3 as J  # noqa: E402
import sheets  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS = shutil.which("soffice") is not None
ERR = ("#VALUE!", "#DIV/0!", "#NAME?", "#REF!", "#N/A", "#NUM!", "Err:")
SIX = ["START HERE", "Settings", "Job Costing", "Client Quote", "Change Orders", "Dashboard"]


class ChartSheet(unittest.TestCase):
    def test_seventh_sheet_is_charts_and_comes_last(self):
        for layout in ("phone", "laptop"):
            names = load_workbook(io.BytesIO(J.workbook_bytes(layout=layout, locked=True))).sheetnames
            self.assertEqual(names, SIX + ["Charts"], layout)

    def test_six_existing_sheets_still_hold_the_same_formulas(self):
        for layout in ("phone", "laptop"):
            wb = load_workbook(io.BytesIO(J.workbook_bytes(layout=layout, locked=True)))
            n = sum(1 for ws in wb.worksheets[:6] for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith("="))
            self.assertEqual(n, 3986, layout)  # 3686 + 300: the Row check column (one formula per job row) was requested

    def test_one_stacked_column_chart_in_navy_and_amber(self):
        for layout in ("phone", "laptop"):
            wb = J.build(layout=layout, locked=True)
            charts = wb["Charts"]._charts
            self.assertEqual(len(charts), 1, layout)
            ch = charts[0]
            self.assertEqual((ch.type, ch.grouping, ch.overlap), ("col", "stacked", 100))
            colours = [str(s.graphicalProperties.solidFill.srgbClr)[-6:] for s in ch.series]
            self.assertEqual(colours, ["1E3A8A", "F59E0B"])

    def test_chart_size_fits_a_phone_and_fills_a_laptop(self):
        phone = J.build(layout="phone", locked=True)["Charts"]._charts[0]
        laptop = J.build(layout="laptop", locked=True)["Charts"]._charts[0]
        self.assertLessEqual(phone.width, 10.0)
        self.assertGreaterEqual(laptop.width, 20.0)

    def test_other_products_are_unchanged(self):
        for prod in ("change_orders", "receivables", "bundle"):
            wb = load_workbook(io.BytesIO(sheets.build_workbook(prod, "USD", "Gripco", "phone", protect=True,
                                                                trade="plumber", brand="Gripco")))
            self.assertEqual(len(wb.sheetnames), len(sheets.PRODUCT_SHEETS[prod]) + 3, prod)
            self.assertIn("Charts", wb.sheetnames, prod)


@unittest.skipUnless(HAS, "LibreOffice not installed")
class ChartValues(unittest.TestCase):
    def test_chart_numbers_follow_the_workbook(self):
        wb = load_workbook(io.BytesIO(J.workbook_bytes(layout="laptop", locked=False)))
        jc, co = wb["Job Costing"], wb["Change Orders"]
        for col, v in zip("ABDEFHS", ["J-1", "Job A", 350, 3, 45, 40, "Won"]):
            jc[f"{col}4"] = v
        for col, v in zip("BGHIMNR", ["Job A", 2, 45, 100, "Approved", 228, 100]):
            co[f"{col}4"] = v
        d = tempfile.mkdtemp()
        src = os.path.join(d, "chart.xlsx"); wb.save(src)
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(d, "out"), src],
                       capture_output=True, timeout=600)
        r = load_workbook(os.path.join(d, "out", "chart.xlsx"), data_only=True)
        ch = r["Charts"]
        self.assertAlmostEqual(ch["B4"].value, 196, places=2)   # job cost incl. overhead
        self.assertAlmostEqual(ch["C4"].value, 154, places=2)   # job profit
        self.assertAlmostEqual(ch["B5"].value, 190, places=2)   # approved change order cost: 2 h x 45 + 100
        self.assertAlmostEqual(ch["C5"].value, 38, places=2)    # 228 approved - 190 cost
        errs = [f"{ws.title}!{c.coordinate}" for ws in r.worksheets for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith(ERR)]
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
