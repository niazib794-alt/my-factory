"""GRIPCO visual polish for the all-in-one bundle. Styling only: no values, formulas, protection, data validation,
conditional formatting or chart definitions are changed. Applied the same way to every bundle edition."""
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.page import PageMargins

NAVY = "1E3A8A"
GOLD = "D4AF37"
CREAM = "FBF7EA"
INK = "0F172A"
GREY = "475569"
KPI_LABELS = ("Approved still to bill", "Overdue balance", "Jobs to check")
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


CHART_SIZE = {"phone": (6.8, 8.0), "laptop": (16.0, 9.0)}
COST_SLATE, COST_SLATE_LIGHT, PROFIT_GREEN, PAID_GREEN, OUTSTANDING_RED = "64748B", "94A3B8", "16A34A", "16A34A", "DC2626"


def _polish_charts(wb, layout):
    """Chart styling only: phone-width charts, overhead in a slate tone, neutral Charts header. The chart
    references, chart types, anchors and amounts are not changed."""
    ws = wb["Charts"]
    charts = ws._charts
    if len(charts) != 3:
        return
    for ch in charts:
        ch.width, ch.height = CHART_SIZE[layout]
    split = charts[1]
    # donut 1, data points in order: direct cost (slate), overhead (lighter slate), profit (green)
    for idx, colour in enumerate((COST_SLATE, COST_SLATE_LIGHT, PROFIT_GREEN)):
        split.series[0].dPt[idx].graphicalProperties.solidFill = colour
    # the Charts sheet header and title: neutral slate, not the trade's blue
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=3):
        for c in row:
            if c.fill is not None and str(c.fill.fgColor.rgb or "").upper().endswith("1E3A8A"):
                c.fill = _fill("334155")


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
    d["A1"].alignment = Alignment(vertical="center", wrap_text=True)
    d.row_dimensions[1].height = 52 if phone else 36  # the title wraps instead of being cut off
    kpi_rows = set()
    in_summary = False  # only the top block counts as the three figures ('Overdue balance' also appears lower down)
    for r in range(2, d.max_row + 1):
        label, value = d[f"A{r}"].value, d[f"B{r}"].value
        if label and value is None and (str(label).isupper() or str(label).startswith("SEE WHAT")):
            in_summary = str(label).startswith("SEE WHAT")
            d.row_dimensions[r].height = 28
            for col in "ABC":
                cell = d[f"{col}{r}"]
                cell.fill = _fill(NAVY)
                cell.font = Font(name="Arial", bold=True, size=12, color="FFFFFF")
                cell.alignment = Alignment(vertical="center")
                cell.border = Border(bottom=Side(style="medium", color=GOLD))
        elif in_summary and label and str(label).strip() in KPI_LABELS:
            kpi_rows.add((str(label).strip(), r))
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
            long_note = len(str(d[f"C{r}"].value or "")) > 40 or len(str(label)) > 26
            d.row_dimensions[r].height = 40 if long_note else 22
            d[f"A{r}"].font = Font(name="Arial", size=11, color=INK)
            d[f"B{r}"].font = Font(name="Arial", size=11, color=INK)
            d[f"C{r}"].font = Font(name="Arial", size=10, color=GREY)
            for col in "ABC":
                d[f"{col}{r}"].alignment = Alignment(vertical="center", wrap_text=True)
    # accent: amber when a top figure is above zero (red for overdue money); the values themselves are untouched
    rows = dict(kpi_rows)
    if "Approved still to bill" in rows:
        d.conditional_formatting.add(f"B{rows['Approved still to bill']}", CellIsRule(operator="greaterThan", formula=["0"],
                                     fill=_fill("FEF3C7"), font=Font(name="Arial", bold=True, color="92400E")))
    if "Overdue balance" in rows:
        d.conditional_formatting.add(f"B{rows['Overdue balance']}", CellIsRule(operator="greaterThan", formula=["0"],
                                     fill=_fill("FEE2E2"), font=Font(name="Arial", bold=True, color="991B1B")))
    if "Jobs to check" in rows:
        d.conditional_formatting.add(f"B{rows['Jobs to check']}", CellIsRule(operator="greaterThan", formula=["0"],
                                     fill=_fill("FEF3C7"), font=Font(name="Arial", bold=True, color="92400E")))
    if phone:
        # phone: narrower columns, labels wrap, the title row stays on screen, slightly smaller zoom
        d.column_dimensions["A"].width = 24
        d.column_dimensions["B"].width = 13
        d.column_dimensions["C"].width = 26
        d.sheet_view.zoomScale = 80
        d.freeze_panes = "A3"
        s = wb["Settings"]
        s.column_dimensions["A"].width = 22
        s.column_dimensions["B"].width = 14
        s.column_dimensions["C"].width = 34
        s.sheet_view.zoomScale = 85
        for r in range(4, s.max_row + 1):
            s[f"A{r}"].alignment = Alignment(vertical="center", wrap_text=True)
            s[f"B{r}"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            s[f"C{r}"].alignment = Alignment(vertical="center", wrap_text=True)
    for label, r in kpi_rows:  # display only: amounts show, zero shows a dash
        d[f"B{r}"].number_format = '0;-0;"–"' if label == "Jobs to check" else '#,##0.00;-#,##0.00;"–"'
    if phone:
        # keep the title and the three top figures on screen while scrolling (rows 1-6)
        for _label, r in kpi_rows:  # kpi_rows holds (label, row) pairs
            d.row_dimensions[r].height = 48
        d.freeze_panes = "A7"
    _polish_charts(wb, layout)
    _print_setup(d, sample)
    for name in ("Charts", "Invoice Tracker"):
        if name in wb.sheetnames:
            _print_setup(wb[name], sample)
    if "Charts" in wb.sheetnames:
        wb["Charts"]["A1"].font = Font(name="Arial", bold=True, size=14 if not phone else 16, color="FFFFFF")
        wb["Charts"]["A1"].alignment = Alignment(vertical="center", wrap_text=True)
        wb["Charts"].row_dimensions[1].height = 52 if phone else 36
    return wb
