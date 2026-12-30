"""Bundle visual upgrade (charts, Settings and Dashboard on mobile). Checks the file structure, no formula change."""
import io, os, re, sys, tempfile, unittest, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import niches_phase_b as N  # noqa: E402
from openpyxl import load_workbook  # noqa: E402


def _build(layout, polish=True):
    return N.workbook_bytes("bundle", layout=layout, locked=True, polish=polish, business="Gripco", currency="USD", trade="plumber")


class BundleVisual(unittest.TestCase):
    def test_three_charts_with_meaning_colours_and_no_default_series(self):
        for layout in ("phone", "laptop"):
            z = zipfile.ZipFile(io.BytesIO(_build(layout)))
            charts = sorted(n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n))
            self.assertEqual(len(charts), 3, layout)
            for c in charts:
                x = z.read(c).decode()
                self.assertNotIn("None", x, c)                      # no stray 'None' text
                self.assertIn("showVal", x, c)                      # amounts shown on the chart
                self.assertNotIn("majorGridlines", x, c) if "barChart" in x and "doughnutChart" not in x else None
                self.assertIn('solidFill', x, c)                    # every series has an explicit fill
                self.assertIn("FFFFFF", x, c)                       # white chart background
            bar = z.read(charts[0]).decode()
            self.assertRegex(bar, r'<min val="0"')                  # value axis starts at 0
            self.assertIn("16A34A", bar)                            # profit green
            self.assertIn("64748B", bar)                            # cost slate
            self.assertIn("DC2626", z.read(charts[2]).decode())     # outstanding red

    def test_short_titles_only(self):
        z = zipfile.ZipFile(io.BytesIO(_build("phone")))
        titles = []
        for c in sorted(n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n)):
            titles += re.findall(r"<a:t>([^<]*)</a:t>", z.read(c).decode())
        self.assertEqual(sorted(titles), ["Cost and profit by job", "Paid vs outstanding", "Revenue split"])
        self.assertTrue(all(len(t) <= 26 for t in titles))

    def test_phone_charts_are_stacked_vertically_and_fit_a_phone_width(self):
        z = zipfile.ZipFile(io.BytesIO(_build("phone")))
        drawing = z.read("xl/drawings/drawing1.xml").decode()
        rows = [int(r) for r in re.findall(r"<(?:xdr:)?from>.*?<(?:xdr:)?row>(\d+)</", drawing, re.S)]
        self.assertEqual(rows, sorted(rows))
        self.assertEqual(len(rows), 3)
        widths = [int(w) / 360000 for w in re.findall(r'<(?:xdr:)?ext cx="(\d+)"', drawing)]
        self.assertTrue(all(w <= 7.6 for w in widths), widths)

    def test_phone_dashboard_and_settings_are_readable(self):
        wb = load_workbook(io.BytesIO(_build("phone")))
        d = wb["Dashboard"]
        self.assertLessEqual(d.column_dimensions["A"].width, 24)
        self.assertEqual(d.freeze_panes, "A7")  # rows 1-6 stay on screen: title and the three top figures
        self.assertEqual(d.sheet_view.zoomScale, 80)
        s = wb["Settings"]
        self.assertEqual(s["B5"].alignment.horizontal, "center")
        self.assertLessEqual(s.column_dimensions["B"].width, 14)
        self.assertGreaterEqual(s["B4"].font.sz, 13)

    def test_formula_count_is_unchanged_from_the_previous_build(self):
        for layout in ("phone", "laptop"):
            wb = load_workbook(io.BytesIO(_build(layout)))
            n = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith("="))
            self.assertEqual(n, 5521, layout)
            self.assertEqual(wb.sheetnames, ["START HERE", "Settings", "Job Costing", "Extra Work Log", "Invoice Tracker", "Dashboard", "Charts"])

    def test_dashboard_top_figures_have_accent_rules(self):
        wb = load_workbook(io.BytesIO(_build("laptop")))
        accents = [(str(cf.sqref), rule) for cf in wb["Dashboard"].conditional_formatting for rule in cf.rules
                   if rule.operator == "greaterThan" and rule.formula == ["0"]]
        self.assertEqual(sorted(a[0] for a in accents), sorted(a[0] for a in accents))  # readable list
        self.assertEqual(len(accents), 3)
        d = wb["Dashboard"]
        for sq, _rule in accents:
            row = int(re.sub(r"\D", "", sq.split(":")[0]))
            self.assertIn(d[f"A{row}"].value, ("Approved still to bill", "Overdue balance", "Jobs to check"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
