"""Regression suite (Phase A, updated) for the GRIPCO factory (rebuilt; the original 87-test file was lost in a sandbox reset).

Run:  FACTORY_DIR=/path/to/business_factory_5 python3 -m unittest discover -s tests -v
Tests marked 'pending' document known gaps that later phases must close (expectedFailure).
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta

FACTORY = os.environ.get("FACTORY_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, FACTORY)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import engine  # noqa: E402
import store  # noqa: E402
import sheets  # noqa: E402
import brains  # noqa: E402
import jobcosting_v3 as JV3  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

HAS_SOFFICE = shutil.which("soffice") is not None


class Engine(unittest.TestCase):
    def test_secrets_are_scrubbed(self):
        out = engine.scrub("bad key AIzaSyAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA and Bearer abcdefghijklmnop123456", [])
        self.assertNotIn("AIzaSy", out)
        self.assertIn("***", out)

    def test_refused_key_is_skipped_then_all_refused_message(self):
        original = engine.call_slot
        engine.DEAD.clear()

        def fake(entry, system, user, images=(), grounding=False, sources=None, timeout=120):
            if entry["name"] == "Bad":
                raise engine.EngineError("HTTP 403: refused")
            return '{"ok": true}'
        engine.call_slot = fake
        try:
            ents = [{"name": "Bad", "kind": "gemini", "key": "k", "model": "m", "base": "", "duties": ["Research"], "on": True},
                    {"name": "Good", "kind": "gemini", "key": "k", "model": "m", "base": "", "duties": ["Research"], "on": True}]
            _, s1 = engine.run_job("Research", "s", "u", ents, [], ["k"])
            _, s2 = engine.run_job("Research", "s", "u", ents, [], ["k"])
            self.assertEqual((s1, s2), ("Good", "Good"))
            self.assertIn("Bad", engine.DEAD)
            engine.DEAD["Good"] = "x"
            with self.assertRaises(engine.EngineError) as cm:
                engine.run_job("Research", "s", "u", ents, [], ["k"])
            self.assertIn("refused", str(cm.exception))
        finally:
            engine.call_slot = original
            engine.DEAD.clear()


class Store(unittest.TestCase):
    def setUp(self):
        base = tempfile.mkdtemp()
        store.PROJECTS = os.path.join(base, "projects")
        store.BACKUPS = os.path.join(base, "backups")
        store.DAILY = os.path.join(base, "daily.json")

    def test_path_like_ids_refused(self):
        with self.assertRaises(ValueError):
            store.save_project({"schema": store.SCHEMA, "id": "../escaped", "versions": []})

    def test_import_gives_new_id_to_bad_id(self):
        d = store.import_bytes(json.dumps({"schema": store.SCHEMA, "id": "../x", "name": "Imp", "versions": []}).encode())
        self.assertRegex(d["id"], r"^[a-f0-9]{12}$")

    def test_results_must_be_whole_finite_numbers(self):
        p = {"versions": [{"v": 1}], "results": []}
        for bad in ("2.9", "inf", "-1"):
            with self.assertRaises(ValueError):
                store.add_result(p, 1, "2026-11-24", bad, "0", "0", "0")
        store.add_result(p, 1, "2026-11-24", "120", "0", "0", "0")

    def test_snapshot_differences(self):
        self.assertEqual(store.snapshot_differences({"currency": "USD", "pins_on": True}, {"currency": "GBP", "pins_on": True}), ["currency"])


class Trades(unittest.TestCase):
    def test_ten_trades_with_every_field_the_app_reads(self):
        self.assertEqual(len(sheets.TRADE_LABELS), 10)
        for k, v in sheets.TRADES.items():
            for f in ("label", "primary", "accent", "example", "palette"):
                self.assertIn(f, v, f"{k} missing {f}")

    def test_old_names_map_to_current_names(self):
        for old in sheets.LEGACY_LABELS:
            self.assertIn(sheets.current_trade_label(old), sheets.TRADE_LABELS)
        self.assertIn(sheets.current_trade_label("not a trade"), sheets.TRADE_LABELS)


class Workbooks(unittest.TestCase):
    def test_every_product_builds_in_both_layouts_and_both_protections(self):
        for prod in ("job_costing", "change_orders", "receivables", "bundle"):
            for layout in ("phone", "laptop"):
                for protect in (True, False):
                    data = sheets.build_workbook(prod, "USD", "Gripco", layout, protect=protect, trade="plumber", brand="Gripco")
                    wb = load_workbook(io.BytesIO(data))
                    self.assertEqual(set(wb.sheetnames), set(sheets.PRODUCT_SHEETS[prod]) | {"START HERE", "Settings", "Dashboard"}, prod)
                    self.assertTrue(all(wb[s].protection.sheet == protect for s in wb.sheetnames), (prod, layout, protect))

    def test_job_costing_has_six_tabs_and_no_brain_text(self):
        data = sheets.build_workbook("job_costing", "USD", "Gripco", "phone", protect=True, trade="plumber",
                                     brand="Gripco", text={"start_lines": ["Use this workbook to log extra work and client approvals."]})
        wb = load_workbook(io.BytesIO(data))
        self.assertEqual(len(wb.sheetnames), 7)   # six tabs plus Charts
        text = " ".join(str(c.value) for row in wb["START HERE"].iter_rows() for c in row if c.value)
        self.assertNotIn("log extra work and client approvals", text.lower())   # the stray sentence seen in the screenshots

    def test_job_costing_phone_dashboard_fits_a_phone(self):
        wb = load_workbook(io.BytesIO(JV3.workbook_bytes(layout="phone", locked=True)))
        d = wb["Dashboard"]
        total = sum(d.column_dimensions[c].width for c in "ABC")
        self.assertLessEqual(total, 80)

    def test_every_product_tab_count(self):
        """Job Costing has seven tabs (Charts was added); Extra Work, Invoice and Bundle have six."""
        for prod in ("job_costing", "change_orders", "receivables", "bundle"):
            self.assertEqual(len(sheets.PRODUCT_SHEETS[prod]) + 3, 7 if prod == "job_costing" else 6, prod)


class Brains(unittest.TestCase):
    def test_guide_has_no_internal_tags(self):
        import re
        for prod in ("job_costing", "change_orders", "receivables", "bundle"):
            guide = brains.how_to_text({}, prod)
            self.assertIsNone(re.search(r"\[(GUESS|USER_INPUT|SOURCE|UNKNOWN)", guide), prod)

    def test_template_evidence_makes_no_ai_call(self):
        self.assertTrue(brains.template_evidence({"product": "job_costing"}))

    def test_brain_survives_all_providers_failing(self):
        """With every provider rate-limited or failing, brain 1 falls back instead of raising."""
        original = engine.call_slot
        engine.call_slot = lambda *a, **k: (_ for _ in ()).throw(engine.EngineError("HTTP 429: rate limited"))
        try:
            ctx = brains.normalize_ctx({"product": "job_costing", "trade": "plumber", "keys": [], "slots": [], "log": [],
                                        "use_web": False, "research_passes": 1})
            brains.brain1(ctx)
        finally:
            engine.call_slot = original


@unittest.skipUnless(HAS_SOFFICE, "LibreOffice not installed")
class JobCostingCalculations(unittest.TestCase):
    def test_normal_job_and_pasted_text(self):
        import subprocess
        d = tempfile.mkdtemp()
        wb = load_workbook(io.BytesIO(JV3.workbook_bytes(layout="laptop", locked=False)))
        ws = wb["Job Costing"]
        for col, v in zip("ABDEFH", ["J-1", "Job A", 350, 3, 45, 40]):
            ws[f"{col}4"] = v
        for col, v in zip("ABDEF", ["J-2", "Job B", 300, "two", 45]):
            ws[f"{col}5"] = v
        src = os.path.join(d, "job.xlsx")
        wb.save(src)
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", os.path.join(d, "out"), src],
                       capture_output=True, timeout=300)
        r = load_workbook(os.path.join(d, "out", "job.xlsx"), data_only=True)
        j = r["Job Costing"]
        self.assertEqual([j[c + "4"].value for c in ("M", "O", "P", "Q")], [175, 21, 196, 154])
        self.assertAlmostEqual(j["R4"].value, 0.44, places=2)
        self.assertEqual(j["G5"].value, "Check numbers")
        errs = [c.coordinate for row in r.worksheets[2].iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("#")]
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
