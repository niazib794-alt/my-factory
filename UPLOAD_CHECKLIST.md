# GRIPCO factory: upload checklist (current)

## 1. Upload
Upload every file of GRIPCO_HERO_BUNDLE_FACTORY.zip to the repository root,
keeping the tests/ and fonts/ folders. Do not upload __pycache__ or local data folders.

Files that must be present at the root (the app imports them):
app.py, brains.py, config.py, engine.py, sheets.py, store.py, poster.py, font_inter.py,
jobcosting_v3.py, niches_phase_b.py, pin_copy.py, requirements.txt, packages.txt.

## 2. Status
- Phase A (regression tests): done.
- Phase B (Extra Work, Invoice, Bundle on the six-tab base): done; the Charts tab is added to all four products.
- Phase C (pin headings wired into the buyer package): done.
- Phase D (provider rotation, simulated failures): done. Live keys are NOT tested by the code.
- Phase E (final sign-off): needs the manual checks in section 4.

## 3. Products
Job Costing, Extra Work Approval and Invoice & Payment have seven tabs each (the last is Charts).
The All-in-One bundle has seven tabs (Charts last) with one stacked column chart and two donut charts.

## 4. Manual checks before selling (not automated)
- Open each LOCKED and UNLOCKED file in Google Sheets and in Excel: tabs, charts, dropdowns, colours.
- If a LOCKED file is opened and saved in Google Sheets, check that its sheet protection is still there
  (Data > Protected sheets and ranges). Google Sheets may change protection on re-save.
- View one phone layout on a phone.

## 5. Tests
    python3 -m unittest discover -s tests -v
Requires LibreOffice. Tests that need it are skipped with a warning when it is missing.
