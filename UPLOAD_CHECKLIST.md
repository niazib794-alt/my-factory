# GRIPCO factory — upload checklist (my-factory)

## 0. Binary files removed for upload
The two Inter-ExtraBold.otf copies were removed. The poster uses the font built into font_inter.py first,
so nothing else is needed. Keep OFL-LICENSE.txt (the licence text).

## 1. Replace the repository contents with this folder
Upload every file in this ZIP to the repository root (keep the tests/ folder and the fonts/ folder).
Do not upload __pycache__ or bf5_data folders.

## 2. Files that changed in this upgrade
- sheets.py: routes Extra Work, Invoice & Payment and Bundle to the six-tab module; column tables; dashboard lists.
- niches_phase_b.py (NEW): the three products on the six-tab base.
- jobcosting_v3.py (NEW): Job Costing on the six-tab base (used by the Job Costing product and the bundle's job tab).
- poster.py: sample rows for the new products; font_inter.py is still used.
- brains.py: buyer package check (guard) and the guide from the real tab definitions.
- pin_copy.py (NEW, not yet wired into the poster — Phase C).
- requirements.txt: Pillow and requests added.
- tests/ (NEW): regression suite, Phase B tests, package test, pin tests.

## 3. Run the tests before you reboot (optional, needs LibreOffice)
    python3 -m unittest discover -s tests -v
Expected: 38 tests, all OK.

## 4. Reboot the Streamlit app
Manage app > Reboot. Then build one product of each type and download the buyer ZIP.

## 5. What to check in Google Sheets and Excel (not tested here)
- Each LOCKED file: six tabs, formulas locked, yellow cells typable.
- Each UNLOCKED file: every cell editable.
- Phone file in Google Sheets on a phone: START HERE text, Dashboard fits the screen, Settings dropdowns.
- Trade change updates the header colour; currency change updates the money headers.

## 6. Not yet done
- Phase C: pin headings wired into the poster and listing.
- Phase D: provider rotation with live keys (tested only with simulated failures).
- Phase E: final package and sign-off.
