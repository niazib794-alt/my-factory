"""GRIPCO visual polish for the all-in-one bundle. Styling only: no values, formulas, protection, data validation,
conditional formatting or chart definitions are changed. Applied the same way to every bundle edition."""
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.page import PageMargins

NAVY = "1E3A8A"
GOLD = "D4AF37"
CREAM = "FBF7EA"
INK = "0F172A"
GREY = "475569"
KPI_PREFIXES = ("1. ", "2. ", "3. ")
SAMPLE_FOOTER = "SAMPLE DATA (fictional). Not real customers or results."
NORMAL_FOOTER = "GRIPCO workbook. Figures are the ones entered in this file."


def _fill(colour):
    return PatternFill(fill_type="solid", start_color=colour, end_color=colour)


def _print_setup(ws, sample):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins = PageMargins(left=0.5, right=0.5, top=0.6, bottom=0.6, header=0.3, footer=0.3)
    ws.oddFooter.left.text = SAMPLE_FOOTER if sample else NORMAL_FOOTER
    ws.oddFooter.left.size = 9
    ws.oddFooter.right.text = "Page &P of &N"
    ws.oddFooter.right.size = 9


def polish_bundle(wb, layout="laptop", sample=False):
    phone = layout == "phone"
    tabs = {"START HERE": NAVY, "Settings": GREY, "Job Costing": NAVY, "Extra Work Log": NAVY,
            "Invoice Tracker": NAVY, "Dashboard": GOLD, "Charts": GOLD}
    for name, colour in tabs.items():
        if name in wb.sheetnames:
            wb[name].sheet_properties.tabColor = colour
    for name in ("Dashboard", "Charts", "START HERE"):
        wb[name].sheet_view.showGridLines = False

    d = wb["Dashboard"]
    d.row_dimensions[1].height = 36 if phone else 30
    d["A1"].font = Font(name="Arial", bold=True, size=16 if phone else 14, color="FFFFFF")
    d["A1"].fill = _fill(NAVY)
    d["A1"].alignment = Alignment(vertical="center")
    kpi_rows = set()
    for r in range(2, d.max_row + 1):
        label, value = d[f"A{r}"].value, d[f"B{r}"].value
        if label and value is None and (str(label).isupper() or str(label).startswith("SEE WHAT")):
            d.row_dimensions[r].height = 28
            for col in "ABC":
                cell = d[f"{col}{r}"]
                cell.fill = _fill(NAVY)
                cell.font = Font(name="Arial", bold=True, size=12, color="FFFFFF")
                cell.alignment = Alignment(vertical="center")
                cell.border = Border(bottom=Side(style="medium", color=GOLD))
        elif label and str(label).startswith(KPI_PREFIXES):
            kpi_rows.add(r)
            d.row_dimensions[r].height = 64
            edge = Side(style="thin", color=GOLD)
            for col in "ABC":
                cell = d[f"{col}{r}"]
                cell.fill = _fill(CREAM)
                cell.border = Border(left=edge, right=edge, top=edge, bottom=edge)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            d[f"A{r}"].font = Font(name="Arial", bold=True, size=12, color=NAVY)
            d[f"B{r}"].font = Font(name="Arial", bold=True, size=20 if not phone else 18, color=NAVY)
            d[f"C{r}"].font = Font(name="Arial", size=10, color=GREY)
        elif label:
            d.row_dimensions[r].height = 22
            d[f"A{r}"].font = Font(name="Arial", size=11, color=INK)
            d[f"B{r}"].font = Font(name="Arial", size=11, color=INK)
            d[f"C{r}"].font = Font(name="Arial", size=10, color=GREY)
            for col in "ABC":
                d[f"{col}{r}"].alignment = Alignment(vertical="center", wrap_text=True)
    _print_setup(d, sample)
    for name in ("Charts", "Invoice Tracker"):
        if name in wb.sheetnames:
            _print_setup(wb[name], sample)
    if "Charts" in wb.sheetnames:
        wb["Charts"]["A1"].font = Font(name="Arial", bold=True, size=14 if not phone else 16, color="FFFFFF")
    return wb
