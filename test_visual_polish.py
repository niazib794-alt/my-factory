"""Visual polish proof: the styling changes nothing but styling. Every value and formula, protection flag, data
validation, conditional-format rule and chart definition is compared with the unpolished build."""
import io, os, re, sys, tempfile, unittest, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import niches_phase_b as N  # noqa: E402
from openpyxl import load_workbook  # noqa: E402


def _bundle(layout, locked, polish, sample=False):
    return load_workbook(io.BytesIO(N.workbook_bytes("bundle", layout=layout, locked=locked, polish=polish, sample=sample,
                                                     business="Gripco", currency="USD", trade="Plumber")))


def _values(wb):
    return {(ws.title, c.coordinate): c.value for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value is not None}


class VisualPolish(unittest.TestCase):
    def test_values_and_formulas_are_identical_with_and_without_polish(self):
        for layout in ("phone", "laptop"):
            for locked in (True, False):
                plain, polished = _bundle(layout, locked, False), _bundle(layout, locked, True)
                self.assertEqual(_values(plain), _values(polished), (layout, locked))

    def test_formula_count_is_the_known_bundle_count(self):
        for layout in ("phone", "laptop"):
            wb = _bundle(layout, True, True)
            n = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith("="))
            self.assertEqual(n, 5521, layout)
            self.assertEqual(len(wb.sheetnames), 7)

    def test_protection_validation_and_conditional_rules_are_unchanged(self):
        for layout in ("phone", "laptop"):
            for locked in (True, False):
                plain, polished = _bundle(layout, locked, False), _bundle(layout, locked, True)
                for ws_p, ws_q in zip(plain.worksheets, polished.worksheets):
                    self.assertEqual(ws_p.protection.sheet, ws_q.protection.sheet, ws_p.title)
                    self.assertEqual(len(ws_p.data_validations.dataValidation), len(ws_q.data_validations.dataValidation), ws_p.title)
                    extra = 3 if ws_p.title == "Dashboard" else 0  # the amber and red accents on the three top figures (intended)
                    self.assertEqual(sum(len(r.rules) for r in ws_p.conditional_formatting) + extra,
                                     sum(len(r.rules) for r in ws_q.conditional_formatting), ws_p.title)
                    flags_p = [(c.coordinate, c.protection.locked) for row in ws_p.iter_rows() for c in row if c.value is not None]
                    flags_q = [(c.coordinate, c.protection.locked) for row in ws_q.iter_rows() for c in row if c.value is not None]
                    self.assertEqual(flags_p, flags_q, (layout, locked, ws_p.title))

    def test_charts_keep_the_same_references_and_types(self):
        # styling may change colours and sizes; the data each chart reads and its type must not change
        for layout in ("phone", "laptop"):
            a = zipfile.ZipFile(io.BytesIO(N.workbook_bytes("bundle", layout=layout, locked=True, polish=False, business="Gripco", currency="USD", trade="Plumber")))
            b = zipfile.ZipFile(io.BytesIO(N.workbook_bytes("bundle", layout=layout, locked=True, polish=True, business="Gripco", currency="USD", trade="Plumber")))
            ca = sorted(n for n in a.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n))
            cb = sorted(n for n in b.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n))
            self.assertEqual(len(ca), 3)
            self.assertEqual(ca, cb)
            for name in ca:
                xa, xb = a.read(name).decode(), b.read(name).decode()
                self.assertEqual(re.findall(r"<c:f>([^<]+)</c:f>", xa), re.findall(r"<c:f>([^<]+)</c:f>", xb), name)
                self.assertEqual(re.findall(r"(barChart|doughnutChart)", xa), re.findall(r"(barChart|doughnutChart)", xb), name)

    def test_kpi_cards_and_print_setup_are_applied(self):
        wb = _bundle("laptop", True, True)
        d = wb["Dashboard"]
        top = next(r for r in range(1, d.max_row + 1) if str(d[f"A{r}"].value or "").startswith("SEE WHAT"))
        kpi = []
        for r in range(top + 1, d.max_row + 1):
            label = str(d[f"A{r}"].value or "").strip()
            if d[f"B{r}"].value is None and label.isupper():
                break  # the next section header ends the top block
            if label in ("Approved still to bill", "Overdue balance", "Jobs to check"):
                kpi.append(r)
        self.assertEqual(len(kpi), 3)
        for r in kpi:
            self.assertEqual(d[f"A{r}"].fill.start_color.rgb[-6:], "FBF7EA")
        self.assertEqual(d.page_setup.orientation, "landscape")
        self.assertEqual(d.page_setup.fitToWidth, 1)
        self.assertEqual(int(d.page_setup.paperSize), 1)  # 1 = US Letter
        self.assertIn("GRIPCO workbook", d.oddFooter.left.text)

    def test_sample_footer_only_on_the_demo(self):
        wb = _bundle("laptop", False, True, sample=True)
        self.assertIn("SAMPLE DATA", wb["Dashboard"].oddFooter.left.text)

    def test_phone_inputs_keep_thirteen_points(self):
        wb = _bundle("phone", True, True)
        s = wb["Settings"]
        self.assertGreaterEqual(s["B4"].font.sz, 13)
        self.assertEqual(s["B4"].fill.start_color.rgb[-6:], "FFF2CC")


if __name__ == "__main__":
    unittest.main(verbosity=2)
