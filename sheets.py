"""Business Factory 5 - workbook builder (.xlsx for Google Sheets and Excel).

One file per product. Real formulas, no hard-coded results.
Coloured cells: the buyer types. Grey cells: automatic formulas, locked.
Each table holds 300 rows. Dashboards read the same rows.
No Streamlit code here, so this file can be tested on its own.
"""
import io
import re

import config

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties

N_ROWS = 300
FIRST = 4                      # first data row (Excel numbering)
LAST = FIRST + N_ROWS - 1      # last data row (303)
FONT = "Arial"
YELLOW, BLUE, GREY = "FFF2CC", "E2E8F0", "F1F5F9"
NAVY, HEAD = "173B75", "1E3A8A"
SYMBOL = {"USD": "$", "CAD": "CA$", "GBP": "£", "EUR": "€", "AUD": "A$"}
MARKET_OF = {"USD": "USA", "CAD": "Canada", "GBP": "UK", "EUR": "Europe", "AUD": "Australia"}
TRADE_CELL = "Settings!$B$7"   # the Trade cell on Settings, same row in every product

START, SET = "START HERE", "Settings"
JOB, EXTRA, INV, DASH = "Job Costing", "Extra Work Log", "Invoice Tracker", "Dashboard"

PRODUCT_NAMES = {
    "job_costing": "Service Business Profit & Job Costing",
    "change_orders": "Contractor Extra Work Approval Tracker",
    "receivables": "Contractor Invoice & Payment Collection",
    "bundle": "All-in-One Master Contractor Bundle",
}
PRODUCT_SHEETS = {
    "job_costing": [JOB, "Client Quote", "Change Orders", "Charts"],
    "change_orders": [EXTRA, "Change Order Form", "Job Summary", "Charts"],
    "receivables": [INV, "Follow-up Log", "Customer Statement", "Charts"],
    "bundle": [JOB, EXTRA, INV, "Charts"],
}
KIND_NAME = {"text": "text", "date": "date", "money": "money", "num": "number", "pct": "percent",
             "c_money": "money, automatic", "c_pct": "percent, automatic",
             "c_int": "whole number, automatic", "c_text": "text, automatic", "c_days": "days, automatic"}

# kind -> (fill colour, number format, editable by the buyer)
KINDS = {
    "text": ("IN", "General", True),
    "date": ("IN", "yyyy-mm-dd", True),
    "money": ("IN", "MONEY", True),
    "num": ("IN", "0.00", True),
    "pct": ("IN", "0.0%", True),
    "c_money": ("CALC", "MONEY", False),
    "c_pct": ("CALC", "0.0%", False),
    "c_int": ("CALC", "0", False),
    "c_days": ("CALC", "0.0", False),
    "c_text": ("CALC", "General", False),
}

# Each column: (header, kind, width, formula or None, dropdown list or None). {r} = Excel row number.
COLUMNS = {
    JOB: [
        ("Job ID", "text", 11, None, None),
        ("Client / Job (required)", "text", 24, None, None),
        ("Job date", "date", 13, None, None),
        ("Quote / revenue", "money", 15, None, None),
        ("Labor hours", "num", 11, None, None),
        ("Labor rate per hour", "money", 14, None, None),
        ("Labor cost", "c_money", 14, '=IF(B{r}="","",E{r}*F{r})', None),
        ("Materials", "money", 14, None, None),
        ("Subcontractors", "money", 15, None, None),
        ("Other direct cost", "money", 15, None, None),
        ("Direct cost", "c_money", 14, '=IF(B{r}="","",G{r}+H{r}+I{r}+J{r})', None),
        ("Overhead % (blank = Settings)", "pct", 16, None, None),
        ("Overhead amount", "c_money", 15,
         '=IF(B{r}="","",IF(Settings!$B$4="Quote",D{r},K{r})*IF(L{r}="",Settings!$B$5,L{r}))', None),
        ("Total cost", "c_money", 14, '=IF(B{r}="","",K{r}+M{r})', None),
        ("Profit", "c_money", 14, '=IF(B{r}="","",D{r}-N{r})', None),
        ("Profit margin", "c_pct", 12, '=IF(B{r}="","",IF(D{r}=0,"",O{r}/D{r}))', None),
        ("Job status", "text", 14, None, ["Quoted", "Won", "In progress", "Done", "Paid", "Lost"]),
        ("Notes", "text", 30, None, None),
    ],
    EXTRA: [
        ("Change ID", "text", 11, None, None),
        ("Job / Client (required)", "text", 24, None, None),
        ("Date requested", "date", 13, None, None),
        ("Requested by", "text", 16, None, None),
        ("Extra work description", "text", 34, None, None),
        ("Reason / scope change", "text", 26, None, None),
        ("Labor hours", "num", 11, None, None),
        ("Labor rate per hour", "money", 14, None, None),
        ("Materials", "money", 14, None, None),
        ("Other cost", "money", 13, None, None),
        ("Markup %", "pct", 11, None, None),
        ("Proposed charge", "c_money", 15, "=IF($B{r}=\"\",\"\",IF(OR(AND(G{r}<>\"\",NOT(ISNUMBER(G{r}))),AND(H{r}<>\"\",NOT(ISNUMBER(H{r}))),AND(I{r}<>\"\",NOT(ISNUMBER(I{r}))),AND(J{r}<>\"\",NOT(ISNUMBER(J{r}))),AND(K{r}<>\"\",NOT(ISNUMBER(K{r}))),AND(N{r}<>\"\",NOT(ISNUMBER(N{r}))),AND(R{r}<>\"\",NOT(ISNUMBER(R{r}))),N(G{r})<0,N(H{r})<0,N(I{r})<0,N(J{r})<0,N(N{r})<0,N(R{r})<0),\"Check numbers\",(N(G{r})*N(H{r})+N(I{r})+N(J{r}))*(1+N(K{r}))))", None),
        ("Client decision", "text", 18, None, ["Waiting for client", "Approved", "Rejected", "Scope changed"]),
        ("Approved amount", "money", 15, None, None),
        ("Date approved", "date", 13, None, None),
        ("Billing", "text", 15, None, ["Not billed", "Partly billed", "Billed"]),
        ("Notes", "text", 30, None, None),
        ("Amount billed", "money", 14, None, None),
        ("Date billed", "date", 13, None, None),
        ("Still to bill", "c_money", 14, "=IF($B{r}=\"\",\"\",IF($M{r}<>\"Approved\",\"\",MAX(0,N(N{r})-N(R{r}))))", None),
        ("Row check", "c_text", 28, "=IF($B{r}=\"\",\"\",IF(OR(AND(G{r}<>\"\",NOT(ISNUMBER(G{r}))),AND(H{r}<>\"\",NOT(ISNUMBER(H{r}))),AND(I{r}<>\"\",NOT(ISNUMBER(I{r}))),AND(J{r}<>\"\",NOT(ISNUMBER(J{r}))),AND(K{r}<>\"\",NOT(ISNUMBER(K{r}))),AND(N{r}<>\"\",NOT(ISNUMBER(N{r}))),AND(R{r}<>\"\",NOT(ISNUMBER(R{r}))),N(G{r})<0,N(H{r})<0,N(I{r})<0,N(J{r})<0,N(N{r})<0,N(R{r})<0),\"Check numbers\",IF(C{r}=\"\",\"Enter the date requested\",IF(P{r}=\"\",\"Choose Billing\",IF(AND(M{r}=\"Approved\",N(N{r})=0),\"Approved: type the amount\",IF(AND(G{r}<>\"\",H{r}=\"\"),\"Labor rate missing\",IF(AND(M{r}=\"Approved\",R{r}<>\"\",N(R{r})>N(N{r})),\"Billed more than approved\",IF(AND(P{r}=\"Billed\",R{r}=\"\"),\"Billed: type the amount billed\",IF(AND(K{r}=\"\"),\"Markup blank: 0% used\",\"OK\")))))))))", None),
        ("Days to decide", "c_days", 12, "=IF(AND($B{r}<>\"\",$M{r}=\"Approved\",ISNUMBER(C{r}),ISNUMBER(O{r})),O{r}-C{r},\"\")", None),
        ("Days waiting", "c_days", 12, "=IF(AND($B{r}<>\"\",$M{r}=\"Waiting for client\",ISNUMBER(C{r})),TODAY()-C{r},\"\")", None),
    ],
    INV: [
        ("Invoice #", "text", 11, None, None),
        ("Client / Job (required)", "text", 24, None, None),
        ("Invoice date", "date", 13, None, None),
        ("Due date", "date", 13, None, None),
        ("Invoice amount (required)", "money", 15, None, None),
        ("Amount paid", "money", 14, None, None),
        ("Balance due", "c_money", 14, '=IF(OR(B{r}="",E{r}=""),"",E{r}-F{r})', None),
        ("Days past due", "c_int", 11,
         '=IF(OR(B{r}="",AND(C{r}="",D{r}="")),"",IF(G{r}<=0,0,MAX(0,TODAY()-IF(D{r}="",C{r}+Settings!$B$4,D{r}))))', None),
        ("Aging", "c_text", 14,
         '=IF(B{r}="","",IF(E{r}="","Check amount",IF(G{r}<=0,"Paid",IF(H{r}="","No due date",IF(H{r}=0,"Not yet due",'
         'IF(H{r}<=30,"1-30 days",IF(H{r}<=60,"31-60 days",IF(H{r}<=90,"61-90 days","90+ days"))))))))', None),
        ("Status", "c_text", 13,
         '=IF(B{r}="","",IF(E{r}="","Check amount",IF(G{r}<=0,"Paid",IF(AND(ISNUMBER(H{r}),H{r}>0),"Overdue",'
         'IF(F{r}>0,"Partly paid","Open")))))', None),
        ("Last follow-up", "date", 14, None, None),
        ("Next follow-up", "date", 14, None, None),
        ("Contact method", "text", 14, None, ["Phone", "WhatsApp", "Email", "Visit", "Other"]),
        ("Reference / link", "text", 22, None, None),
        ("Notes", "text", 30, None, None),
    ],
}

HINTS = {
    JOB: "Yellow cells = type here. Grey cells = automatic. One row per job. Client / Job is required. "
         "Leave Overhead % blank to use the default in Settings.",
    EXTRA: "Yellow cells = type here. Grey cells = automatic. One row per extra-work request. New rows start as "
           "Not billed. Choose Approved only after the client agrees, then type the approved amount. Row check says what to fix.",
    INV: "Yellow cells = type here. Grey cells = automatic. One row per invoice. Invoice amount is required. "
         "Status and aging update every day, using today's date.",
}

EXAMPLES = {
    JOB: ["Job ID J-001 | Client / Job: {TRADE_EXAMPLE} | Quote: 350 | Labor: 3 h x 45 = 135 | "
          "Materials: 40 | Direct cost: 175 | Overhead: 12% of direct cost = 21 | Total cost: 196 | "
          "Profit: 154 | Margin: 44%"],
    EXTRA: ["Change ID C-001 | Job / Client: {TRADE_EXAMPLE} | Extra work: one extra item agreed in writing | "
            "Labor: 1 h x 45 = 45 | Materials: 30 | Markup 20% | Proposed charge: (45 + 30) x 1.20 = 90 | "
            "Client decision: Approved | Approved amount: 90 | Billing: Not billed | Still to bill: 90"],
    INV: ["Invoice # 1001 | Client / Job: Smith house | Invoice date: 2026-10-01 | Due date: 2026-10-31 | "
          "Invoice amount: 350 | Amount paid: 200 | Balance due: 150 | After the due date the status "
          "shows Overdue and the balance moves into the aging buckets on the Dashboard"],
}
EXAMPLE_NOTE = "Illustrative numbers only, not market prices. Type your own rows in the tabs, not here."

SIDE = Side(style="thin", color="CBD5E1")
BOX = Border(left=SIDE, right=SIDE, top=SIDE, bottom=SIDE)
RED_FILL = PatternFill(fill_type="solid", start_color="FEE2E2", end_color="FEE2E2")
RED_FONT = Font(name=FONT, color="991B1B", bold=True)
AMBER_FILL = PatternFill(fill_type="solid", start_color="FEF3C7", end_color="FEF3C7")
AMBER_FONT = Font(name=FONT, color="92400E")
MARKUP_FILL = PatternFill(fill_type="solid", start_color="FDBA74", end_color="FDBA74")
ROW_CHECK_FILL = PatternFill(fill_type="solid", start_color="FFEDD5", end_color="FFEDD5")
PROTECT_ON = True
VALIDATIONS_ON = True
CONDITIONAL_ON = True
OVERRIDE_TEXT = {}  # brain text: start lines and tab hints
BRAND_DEFAULT = config.BRAND_NAME
FORMULA_FILL = "E2E8F0"  # grey: automatic cells in every file
TRADES = {
    "plumber": {"label": "Plumber", "primary": "1E3A8A", "accent": "F59E0B", "example": "Bathroom leak repair"},
    "electrician": {"label": "Electrician", "primary": "B45309", "accent": "FDE68A", "example": "Kitchen circuit fix"},
    "hvac": {"label": "HVAC / AC Repair", "primary": "0F766E", "accent": "475569", "example": "AC service call"},
    "handyman": {"label": "Handyman", "primary": "C2410C", "accent": "F3F4F6", "example": "Door and lock repair"},
    "builder": {"label": "Builder (general contractor)", "primary": "166534", "accent": "F0FDF4", "example": "Bathroom remodel, phase 1"},
    "painter": {"label": "Painter", "primary": "3730A3", "accent": "E0F2FE", "example": "Two-room repaint"},
    "roofing": {"label": "Roofing and Siding", "primary": "991B1B", "accent": "FEF3C7", "example": "Roof patch repair"},
    "landscape": {"label": "Landscaping and Lawn Care", "primary": "3F6212", "accent": "ECFCCB", "example": "Lawn cut and edge"},
    "car_repair": {"label": "Car Repair", "primary": "334155", "accent": "E2E8F0", "example": "Brake pad replacement"},
    "other": {"label": "Other trade", "primary": "475569", "accent": "F1F5F9", "example": "Small repair job"},
}
# the pin palette wording the app and the listing brain read for each trade (every trade must have one)
PALETTE = {
    "plumber": "navy blue headers with amber gold accents",
    "electrician": "dark amber headers with pale yellow accents",
    "hvac": "teal blue headers with cool grey accents",
    "handyman": "burnt orange headers with light grey accents",
    "builder": "forest green headers with slate charcoal accents",
    "painter": "royal indigo headers with soft sky blue accents",
    "roofing": "crimson red headers with warm cream accents",
    "landscape": "emerald green headers with earthy olive accents",
    "car_repair": "slate grey headers with light steel accents",
    "other": "charcoal headers with neutral grey accents",
}
for _key, _text in PALETTE.items():
    TRADES[_key]["palette"] = _text
# older project files used these keys; they keep working and show the new name
LEGACY_TRADES = {"plumb_elec": "plumber", "general": "builder", "painters": "painter"}
for _old, _new in LEGACY_TRADES.items():
    TRADES[_old] = TRADES[_new]
# trade names used before this upgrade (kept in browser sessions and older projects) -> the current name
LEGACY_LABELS = {
    "Plumbers & Electricians": "Plumber",
    "HVAC & AC Repair Technicians": "HVAC / AC Repair",
    "General Contractors & Builders": "Builder (general contractor)",
    "Roofing & Siding Contractors": "Roofing and Siding",
    "Landscaping & Lawn Care Services": "Landscaping and Lawn Care",
    "Painters & Drywall Contractors": "Painter",
    "Handyman & Home Repair Services": "Handyman",
    "Other trade (neutral)": "Other trade",
}


def current_trade_label(value):
    """Any stored trade name -> a name in the current list. Unknown values fall back to the first trade."""
    if value in TRADE_LABELS:
        return value
    return LEGACY_LABELS.get(value, TRADE_LABELS[0])

TRADE_LABELS = [v["label"] for k, v in TRADES.items() if k not in LEGACY_TRADES]
DEFAULT_STYLE = {"phone_font": 13, "phone_row": 30, "phone_min_width": 12, "phone_border": "D1D5DB"}
BORDER_CYCLE = ["D1D5DB", "CBD5E1", "B8C4D6", "9AA8BC"]
BRAND = BRAND_DEFAULT
TRADE = "plumber"
LAYOUT_NOW = "laptop"
STYLE = dict(DEFAULT_STYLE)
PHONE_BORDER = Border(bottom=Side(style="thin", color=DEFAULT_STYLE["phone_border"]))
ACCENT_FILL, ACCENT_FONT = "F59E0B", "FFFFFF"
DASH_TAB = "F59E0B"
LAYOUTS = ("laptop", "phone")
LAYOUT_NOTE = {
    "laptop": "Laptop file: wider columns, more of the table on screen at once.",
    "phone": "Phone file: narrower columns and taller rows, easier to tap and scroll on a phone.",
}


def _box():
    return PHONE_BORDER if LAYOUT_NOW == "phone" else BOX


def _width(w, layout):
    return max(9, round(w * 0.8)) if layout == "phone" else w


def _font(bold=False, size=10, color="0F172A", italic=False):
    return Font(name=FONT, bold=bold, size=size, color=color, italic=italic)


def _fill(color):
    return PatternFill(fill_type="solid", start_color=color, end_color=color)


def _money(cur):
    return '"' + SYMBOL.get(cur, "$") + '"#,##0.00'


def _style(cell, kind, cur):
    fill, nf, editable = KINDS[kind]
    cell.fill = _fill(YELLOW if fill == "IN" else BLUE)
    cell.font = _font()
    cell.number_format = _money(cur) if nf == "MONEY" else nf
    cell.border = _box()
    cell.alignment = Alignment(vertical="center", wrap_text=(kind == "text"))
    cell.protection = Protection(locked=not editable)


def _rng(sheet, col):
    """Absolute range of one column over the table rows, for dashboard formulas."""
    return f"'{sheet}'!${col}${FIRST}:${col}${LAST}"


def _rules(name):
    if name == JOB:
        return [(f"O{FIRST}:O{LAST}",
                 CellIsRule(operator="lessThan", formula=["0"], fill=RED_FILL, font=RED_FONT))]
    if name == INV:
        return [(f"J{FIRST}:J{LAST}",
                 FormulaRule(formula=[f'$J{FIRST}="Overdue"'], fill=RED_FILL, font=RED_FONT))]
    if name == EXTRA:
        return [(f"N{FIRST}:N{LAST}",
                 FormulaRule(formula=[f'AND($M{FIRST}="Approved",$N{FIRST}="")'], fill=AMBER_FILL, font=AMBER_FONT)),
                (f"K{FIRST}:K{LAST}",
                 FormulaRule(formula=[f'AND($B{FIRST}<>"",$K{FIRST}="")'], fill=MARKUP_FILL)),
                (f"U{FIRST}:U{LAST}",
                 FormulaRule(formula=[f'AND($U{FIRST}<>"",$U{FIRST}<>"OK")'], fill=ROW_CHECK_FILL)),
                (f"R{FIRST}:R{LAST}",
                 FormulaRule(formula=[f'AND(ISNUMBER($R{FIRST}),ISNUMBER($N{FIRST}),$R{FIRST}>$N{FIRST})'], fill=RED_FILL, font=RED_FONT))]
    return []


def _trade_helper(ws, last, trade_cell):
    """Hidden cell X1 holds the Trade from Settings. Header colours follow it through conditional
    formatting on every sheet, so changing the Trade updates the colours and never changes an amount."""
    ws["X1"] = f"={trade_cell}"
    ws.column_dimensions["X"].hidden = True
    for key, t in TRADES.items():
        if key in LEGACY_TRADES:
            continue
        rule = FormulaRule(formula=[f'$X$1="{t["label"]}"'], fill=_fill(t["primary"]),
                           font=Font(name=FONT, bold=True, color="FFFFFF"), stopIfTrue=True)
        ws.conditional_formatting.add(f"A1:{last}1 A3:{last}3", rule)


def _data_sheet(wb, name, cur, layout="laptop"):
    cols = COLUMNS[name]
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = LAYOUT_NOW != "phone"
    last = get_column_letter(len(cols))
    ws.merge_cells(f"A1:{last}1")
    ws["A1"] = f"{name.upper()} • ENTER DATA IN THE YELLOW CELLS"
    ws["A1"].font = _font(True, 14, "FFFFFF")
    ws["A1"].fill = _fill(NAVY)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(f"A2:{last}2")
    ws["A2"] = OVERRIDE_TEXT.get("hints", {}).get(name, HINTS[name])
    ws["A2"].font = _font(False, 10, "334155", True)
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 32
    for ci, spec in enumerate(cols, 1):
        h = ws.cell(row=3, column=ci, value=spec[0])
        h.font = _font(True, 10, "FFFFFF")
        h.fill = _fill(HEAD)
        h.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        h.border = _box()
        h.protection = Protection(locked=True)
        ws.column_dimensions[get_column_letter(ci)].width = (
            max(STYLE["phone_min_width"], _width(spec[2], layout), _word_width(spec[0]),
                16 if spec[1] == "date" else 0, 17 if spec[1] in ("money", "c_money") or spec[0] in ("Aging", "Status") else 0)
            if layout == "phone" else _width(spec[2], layout))
    ws.row_dimensions[3].height = 44
    if layout == "phone":
        for r in range(FIRST, LAST + 1):
            ws.row_dimensions[r].height = STYLE["phone_row"]
    for r in range(FIRST, LAST + 1):
        for ci, spec in enumerate(cols, 1):
            cell = ws.cell(row=r, column=ci)
            if spec[3]:
                cell.value = spec[3].format(r=r)
            _style(cell, spec[1], cur)
            if name == EXTRA and spec[0] == "Billing":
                cell.value = "Not billed"
    for ci, spec in enumerate(cols, 1) if VALIDATIONS_ON else []:
        col = get_column_letter(ci)
        if spec[4]:
            dv = DataValidation(type="list", formula1='"' + ",".join(spec[4]) + '"', allow_blank=True)
            dv.error = "Choose a value from the list."
            dv.errorTitle = "Not in the list"
            ws.add_data_validation(dv)
            dv.add(f"{col}{FIRST}:{col}{LAST}")
        elif spec[1] == "money":
            dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
            dv.error = "Type an amount of 0 or more, for example 350 or 1250.50."
            dv.errorTitle = "Amount"
            dv.showErrorMessage = True
            ws.add_data_validation(dv)
            dv.add(f"{col}{FIRST}:{col}{LAST}")
        elif spec[1] == "date":
            dv = DataValidation(type="date", operator="between", formula1="36526", formula2="73050", allow_blank=True)
            dv.error = "Type a date, for example 2026-11-24."
            dv.errorTitle = "Date"
            dv.showErrorMessage = True
            ws.add_data_validation(dv)
            dv.add(f"{col}{FIRST}:{col}{LAST}")
        elif spec[1] == "num":
            dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1000", allow_blank=True)
            dv.error = "Type hours from 0 to 1000, for example 2.5."
            dv.errorTitle = "Labor hours"
            dv.showErrorMessage = True
            ws.add_data_validation(dv)
            dv.add(f"{col}{FIRST}:{col}{LAST}")
        elif spec[1] == "pct":
            dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=True)
            dv.error = "Type a percent between 0% and 100%, for example 12%."
            dv.errorTitle = "Percent out of range"
            dv.showErrorMessage = True
            ws.add_data_validation(dv)
            dv.add(f"{col}{FIRST}:{col}{LAST}")
    for rng, rule in (_rules(name) if CONDITIONAL_ON else []):
        ws.conditional_formatting.add(rng, rule)
    if layout == "phone":
        for r in range(FIRST, LAST + 1):
            for ci in range(1, len(cols) + 1):
                c = ws.cell(row=r, column=ci)
                c.font = _font(bool(c.font.b), STYLE["phone_font"], "0F172A", bool(c.font.i))
        for ci in range(1, len(cols) + 1):
            ws.cell(row=3, column=ci).font = _font(True, 11, "FFFFFF")
    ws.freeze_panes = f"{'B' if layout == 'phone' else 'C'}{FIRST}"
    ws.auto_filter.ref = f"A3:{last}{LAST}"
    ws.print_title_rows = "3:3"
    ws.page_setup.orientation = "landscape" if layout == "laptop" else "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.protection.sheet = PROTECT_ON
    ws.protection.autoFilter = False
    ws.protection.formatColumns = False
    ws.protection.formatRows = False
    return ws


def _settings_sheet(wb, cur, business, module=""):
    ws = wb.create_sheet(SET)
    ws.merge_cells("A1:C1")
    ws["A1"] = f'={BIZ_REF}&" • SETTINGS • change the yellow cells only"'
    ws["A1"].font = _font(True, 14, "FFFFFF")
    ws["A1"].fill = _fill(NAVY)
    ws.row_dimensions[1].height = 30
    for ci, h in enumerate(["Setting", "Value", "What it does"], 1):
        c = ws.cell(row=3, column=ci, value=h)
        c.font = _font(True, 10, "FFFFFF")
        c.fill = _fill(HEAD)
        c.border = _box()
        c.alignment = Alignment(vertical="center", horizontal="center")
    rows = [  # row 4..8: the job-costing formulas read B4, B5 and B6
        ("Overhead method", "Direct cost", "text",
         "Direct cost: overhead % x direct cost. Quote: overhead % x quote price. Choose the method you use."),
        ("Default overhead %", 0.12, "pct",
         "Used when a job's overhead % is left blank. 12% is only an example. Set your own number."),
        ("Target profit margin", 0.30, "pct",
         "The Dashboard counts jobs below this margin. 30% is only an example. Set your own target."),
        ("Your business name", business, "text", "Shown on START HERE and in the Dashboard title."),
        ("Currency", cur, "c_text", "Set when this file was built. To change it, build the file again."),
        ("Trade", TRADES[TRADE]["label"], "text", "Your trade. Pick one from the list. It sets the header colours."),
    ]
    if module == "receivables":
        rows = [
            ("Default payment terms (days)", 30, "text",
             "Used to calculate Due date if left blank. 30 days is only an example."),
            ("Late fee %", 0, "pct", "Late fee charged on overdue balance. 0% means no late fee."),
            ("Follow-up reminder (days)", 7, "text",
             "Dashboard warns when Next follow-up is within this many days."),
            ("Your business name", business, "text", "Shown on START HERE and in the Dashboard title."),
            ("Currency", cur, "c_text", "Set when this file was built. To change it, build the file again."),
            ("Trade", TRADES[TRADE]["label"], "text", "Your trade. Pick one from the list. It sets the header colours."),
        ]
    if module == "change_orders":
        rows = [
            ("Your business name", business, "text", "Shown on START HERE and in the Dashboard title."),
            ("Market", MARKET_OF.get(cur, "USA"), "c_text", "Set when this file was built. Use the file for your market."),
            ("Currency", cur, "c_text", "Amounts show in this currency and are never converted. Use the file for your currency."),
            ("Trade", TRADES[TRADE]["label"], "text", "Your trade. Pick one from the list. It sets the header colours and never changes an amount."),
            ("Date format", "yyyy-mm-dd", "c_text", "Type dates as year-month-day, for example 2026-11-24."),
        ]
    for i, (label, value, kind, note) in enumerate(rows, 4):
        a = ws.cell(row=i, column=1, value=label)
        a.font = _font(True)
        a.border = _box()
        a.alignment = Alignment(vertical="center")
        b = ws.cell(row=i, column=2, value=value)
        _style(b, kind, cur)
        c = ws.cell(row=i, column=3, value=note)
        c.font = _font(False, 9, "475569", True)
        c.border = _box()
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[i].height = 30
    trade_row = 4 + [r_[0] for r_ in rows].index("Trade")
    if VALIDATIONS_ON:
        if module == "receivables":
            dvr = DataValidation(type="whole", operator="between", formula1="0", formula2="365", allow_blank=False)
            dvr.error = "Type a whole number of days from 0 to 365."
            dvr.errorTitle = "Reminder days"
            dvr.showErrorMessage = True
            ws.add_data_validation(dvr)
            dvr.add("B4")
            dvr.add("B6")
            dvp = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=False)
            dvp.error = "Type a percent from 0% to 100%, for example 0% or 5%."
            dvp.errorTitle = "Late fee"
            dvp.showErrorMessage = True
            ws.add_data_validation(dvp)
            dvp.add("B5")
        elif module != "change_orders":
            dv = DataValidation(type="list", formula1='"Direct cost,Quote"', allow_blank=False)
            ws.add_data_validation(dv)
            dv.add("B4")
        dvt = DataValidation(type="list", formula1='"' + ",".join(TRADE_LABELS) + '"', allow_blank=False)
        ws.add_data_validation(dvt)
        dvt.add(f"B{trade_row}")
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 72
    ws.protection.sheet = PROTECT_ON
    return ws


def dashboard_blocks(module):
    if module in NICHE_ROUTE:
        import niches_phase_b as _nb
        return _nb.dashboard_blocks(NICHE_ROUTE[module])
    """List of (section title, [(label, formula, style kind, note), ...]) for the product."""
    blocks = []
    if module in ("job_costing", "bundle"):
        o, d, p = _rng(JOB, "O"), _rng(JOB, "D"), _rng(JOB, "P")
        blocks.append(("JOB COSTING", [
            ("Jobs entered", f"=COUNTA({_rng(JOB, 'B')})", "c_int", "Rows with a client or job name"),
            ("Total quoted revenue", f"=SUM({d})", "c_money", ""),
            ("Total direct cost", f"=SUM({_rng(JOB, 'K')})", "c_money", ""),
            ("Total cost incl. overhead", f"=SUM({_rng(JOB, 'N')})", "c_money", ""),
            ("Total profit", f"=SUM({o})", "c_money", ""),
            ("Overall profit margin", f'=IFERROR(SUM({o})/SUMIFS({d},{o},"<>Check numbers"),"")', "c_pct", ""),
            ("Jobs with a loss", f'=COUNTIFS({o},"<0")', "c_int", "Look at these jobs first"),
            ("Jobs below target margin", f'=COUNTIFS(\'Job Costing\'!$P$4:$P$303,"<"&Settings!$B$6,\'Job Costing\'!$P$4:$P$303,"<>",\'Job Costing\'!$B$4:$B$303,"<>")', "c_int",
             "Target is set in Settings"),
        ]))
    if module in ("change_orders", "bundle"):
        m, n, l, r_, t_, u_, v_, w_, g_ = (_rng(EXTRA, c) for c in "MNLRTUVWG")
        b = _rng(EXTRA, "B")
        approved = f'COUNTIFS({m},"Approved",{b},"<>")'
        rejected = f'COUNTIFS({m},"Rejected",{b},"<>")'
        blocks.append(("EXTRA WORK", [
            ("Requests logged", f"=COUNTA({b})", "c_int", ""),
            ("Waiting for client", f'=COUNTIFS({m},"Waiting for client",{b},"<>")', "c_int", "Follow up on these"),
            ("Approved", f"={approved}", "c_int", ""),
            ("Rejected", f"={rejected}", "c_int", ""),
            ("Scope changed", f'=COUNTIFS({m},"Scope changed",{b},"<>")', "c_int", ""),
        ]))
        blocks.append(("MONEY", [
            ("Total proposed charges (all requests)", f'=SUMIFS({l},{b},"<>")', "c_money", "Includes waiting and rejected requests."),
            ("Proposed on rejected requests", f'=SUMIFS({l},{m},"Rejected",{b},"<>")', "c_money", ""),
            ("Approved amount", f'=SUMIFS({n},{m},"Approved",{b},"<>")', "c_money", ""),
            ("Billed so far (approved work)", f'=SUMIFS({r_},{m},"Approved",{b},"<>")', "c_money", ""),
            ("Approved, still to bill", f"=SUM({t_})", "c_money", "Invoice these now"),
            ("Check: approved minus billed minus still to bill",
             f'=ROUND(SUMIFS({n},{m},"Approved",{b},"<>")-SUMIFS({r_},{m},"Approved",{b},"<>")-SUM({t_}),2)',
             "c_money", "Should be 0. A negative number means you billed more than approved."),
        ]))
        blocks.append(("WARNINGS", [
            ("Approved but no amount typed", f'=COUNTIFS({m},"Approved",{b},"<>",{n},"")+COUNTIFS({m},"Approved",{b},"<>",{n},0)',
             "c_int", "Should be 0"),
            ("Billed more than approved", f'=COUNTIFS({u_},"Billed more than approved")', "c_int", "Should be 0"),
            ("Rows with a message in Row check", f'=COUNTIFS({u_},"<>OK",{b},"<>")', "c_int",
             "Should be 0. Read the Row check column."),
        ]))
        blocks.append(("SPEED AND RATES", [
            ("Average days to decide (approved)", f'=IF(COUNT({v_})=0,"",AVERAGE({v_}))', "c_days", ""),
            ("Average days waiting (open requests)", f'=IF(COUNT({w_})=0,"",AVERAGE({w_}))', "c_days", ""),
            ("Oldest open request (days)", f'=IF(COUNT({w_})=0,"",MAX({w_}))', "c_int", ""),
            ("Approval rate", f'=IF({approved}+{rejected}=0,"",{approved}/({approved}+{rejected}))', "c_pct",
             "Approved out of approved plus rejected"),
            ("Proposed charges per labor hour", f'=IF(SUM({g_})=0,"",SUMIFS({l},{b},"<>")/SUM({g_}))', "c_money",
             "Includes materials and markup"),
        ]))
    if module in ("receivables", "bundle"):
        g, e, f_, j = _rng(INV, "G"), _rng(INV, "E"), _rng(INV, "F"), _rng(INV, "J")
        i_, ll = _rng(INV, "I"), _rng(INV, "L")
        blocks.append(("INVOICES", [
            ("Invoices logged", f"=COUNTA({_rng(INV, 'B')})", "c_int", ""),
            ("Total invoiced", f"=SUM({e})", "c_money", ""),
            ("Total paid", f"=SUM({f_})", "c_money", ""),
            ("Outstanding balance", f'=SUMIF({g},">0")', "c_money", "Owed to you. Overpayments are shown below as credit."),
            ("Overdue balance", f'=SUMIFS({g},{j},"Overdue")', "c_money", ""),
            ("Overdue invoices", f'=COUNTIFS({j},"Overdue")', "c_int", ""),
            ("Aging: 1-30 days", f'=SUMIFS({g},{i_},"1-30 days")', "c_money", ""),
            ("Aging: 31-60 days", f'=SUMIFS({g},{i_},"31-60 days")', "c_money", ""),
            ("Aging: 61-90 days", f'=SUMIFS({g},{i_},"61-90 days")', "c_money", ""),
            ("Aging: 90+ days", f'=SUMIFS({g},{i_},"90+ days")', "c_money", ""),
            ("Aging: not yet due", f'=SUMIFS({g},{i_},"Not yet due")', "c_money", "Due date is today or later."),
            ("Aging: no due date", f'=SUMIFS({g},{i_},"No due date")', "c_money", "Invoices with no Due date typed."),
            ("Credit (paid more than invoiced)", f'=SUMIF({g},"<0")', "c_money", "Shown as a negative number. Not counted as owed."),
            *((("Late fee estimate on overdue balance",
                "=SUMIFS('Invoice Tracker'!$G$4:$G$303,'Invoice Tracker'!$J$4:$J$303,\"Overdue\")*Settings!$B$5",
                "c_money", "Estimate only, from Late fee % in Settings. Check your contract and local rules first."),)
              if module == "receivables" else ()),
            (("Follow-ups due within reminder days or late", f'=COUNTIFS({ll},"<="&(TODAY()+Settings!$B$6),{g},">0",\'Invoice Tracker\'!$B$4:$B$303,"<>")', "c_int",
              "Contact these clients today or this week.") if module == "receivables" else
             ("Follow-ups due now or late", f'=COUNTIFS({ll},"<="&TODAY(),{g},">0")', "c_int",
              "Contact these clients today.")),
        ]))
    return blocks


def _dashboard_sheet(wb, module, cur, business, layout="laptop"):
    ws = wb.create_sheet(DASH)
    ws.merge_cells("A1:C1")
    ws["A1"] = f'={BIZ_REF}&" • DASHBOARD • automatic, do not type here"'
    ws["A1"].font = _font(True, 13, "FFFFFF")
    ws["A1"].fill = _fill(NAVY)
    ws.row_dimensions[1].height = 30
    ws.column_dimensions["A"].width = _width(40, layout)
    ws.column_dimensions["B"].width = 26 if layout == "phone" else 22
    ws.column_dimensions["C"].width = 44
    row = 3
    for title, items in dashboard_blocks(module):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
        c = ws.cell(row=row, column=1, value=title)
        c.font = _font(True, 11, ACCENT_FONT)
        c.fill = _fill(ACCENT_FILL)
        row += 1
        for label, formula, kind, note in items:
            a = ws.cell(row=row, column=1, value=label)
            a.font = _font()
            a.border = _box()
            b = ws.cell(row=row, column=2, value=formula)
            _style(b, kind, cur)
            n = ws.cell(row=row, column=3, value=note)
            n.font = _font(False, 9, "475569", True)
            n.border = _box()
            row += 1
        row += 1
    if layout == "phone":
        for rr in range(3, row):
            for cc in (1, 2):
                cell = ws.cell(row=rr, column=cc)
                if cell.value is not None:
                    f0 = cell.font
                    colour = f0.color.rgb[-6:] if (f0.color is not None and isinstance(f0.color.rgb, str)) else "0F172A"
                    cell.font = _font(bool(f0.b), 14 if cc == 2 else 13, colour, bool(f0.i))
    if module in ("job_costing", "bundle"):
        from openpyxl.chart import BarChart, Reference
        chart = BarChart()
        chart.type = "col"
        chart.title = "Profit by job"
        chart.add_data(Reference(wb[JOB], min_col=15, min_row=3, max_row=LAST), titles_from_data=True)
        chart.set_categories(Reference(wb[JOB], min_col=1, min_row=FIRST, max_row=LAST))
        chart.height, chart.width = 8, 16
        ws.add_chart(chart, "E3")
    ws.protection.sheet = PROTECT_ON
    return ws


def _start_sheet(ws, module, cur, business, layout="laptop"):
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 105
    rows = [
        ("title", f'={BIZ_REF}&" • START HERE"'),
        ("head", PRODUCT_NAMES[module]),
        ("text", f"Trade: {TRADES[TRADE]['label']}. Example job: {TRADES[TRADE]['example']}."),
        ("text", "Download this file, upload it to Google Drive, open it in Google Sheets (or Excel), "
                 "then make your own copy before you type."),
        ("head", "Colour guide"),
        ("in", "Yellow cell = type here."),
        ("calc", "Grey cell = automatic. Do not type in grey cells."),
        ("text", LAYOUT_NOTE[layout]),
        ("head", "Steps"),
        ("text", ("1. Open Settings and type your business name. It shows on START HERE and in the Dashboard title."
                  if module == "change_orders" else
                  "1. Open Settings. Check the yellow values: business name and follow-up reminder (days)."
                  if module == "receivables" else
                  "1. Open Settings. Check the yellow values: business name, overhead method, default "
                  "overhead % and target margin.")),
        ("text", "2. Type one row per item in the yellow cells. Client / Job is required on every row."),
        *([("text", "New rows start as Not billed. When you invoice, change Billing to Partly billed or Billed, and type the Amount billed.")]
          if module == "change_orders" else []),
        ("text", dash_tip(module)),
        ("head", "Limits and protection"),
        ("text", f"Each table holds {N_ROWS} rows. " + (
            "Formula cells are locked without a password, so they are hard to change by mistake. "
            "Google Sheets shows protection settings under the Data menu."
            if PROTECT_ON else
            "NO PROTECTION version: cells can be changed by mistake and formulas are not locked. "
            "Make your own copy before you type, and keep this copy for testing only.")),

        ("text", "This file organises your records. It is not legal, tax, bookkeeping or accounting advice. "
                 "Check currency and tax rules for your area."),
        ("head", "Example row"),
    ] + [("example", EXAMPLES[s][0].replace("{TRADE_EXAMPLE}", TRADES[TRADE]["example"])) for s in PRODUCT_SHEETS[module]] + [("example", EXAMPLE_NOTE)]
    rows = rows[:2] + [("text", s) for s in OVERRIDE_TEXT.get("start_lines", [])] + rows[2:]
    r = 1
    for kind, text in rows:
        cell = ws.cell(row=r, column=1, value=text)
        if kind == "title":
            cell.font = _font(True, 14, "FFFFFF")
            cell.fill = _fill(NAVY)
            ws.row_dimensions[r].height = 30
        elif kind == "head":
            cell.font = _font(True, 12, NAVY)
            ws.row_dimensions[r].height = 24
        elif kind == "in":
            cell.fill = _fill(YELLOW)
            cell.font = _font(True)
        elif kind == "calc":
            cell.fill = _fill(BLUE)
            cell.font = _font(True)
        elif kind == "example":
            cell.fill = _fill(GREY)
            cell.font = _font(False, 10, "334155", True)
        else:
            cell.font = _font(False, 10.5)
        if kind in ("text", "example"):
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.row_dimensions[r].height = 16 * (len(text) // 95 + 1) + 6
        r += 1
    ws.protection.sheet = PROTECT_ON


INTERNAL_NOTE = re.compile(r"\d\s*pt\b|\bpt\b|font|row height|column width|refinement|file style|phone view uses", re.I)


BIZ_REF = "Settings!$B$7"


def build_workbook(module, currency="USD", business=None, layout="laptop", theme=None,
                   protect=True, validations=True, conditional=True, text=None,
                   trade="plumber", style=None, brand=None, sample=False):
    """Return the .xlsx file as bytes.

    layout: "laptop" or "phone". trade: a key of TRADES (header colours). style: from refine_style().
    text: brain text (start_lines, hints). protect / validations / conditional: off for the test variants.
    theme is accepted for old callers and ignored.
    """
    global PROTECT_ON, VALIDATIONS_ON, CONDITIONAL_ON, NAVY, HEAD, BRAND, TRADE, LAYOUT_NOW, STYLE, BIZ_REF
    if module in NICHE_ROUTE:
        # the three products on the six-tab base (niches_phase_b, tested in LibreOffice)
        import niches_phase_b as _nb
        _label = TRADES.get(trade, TRADES["plumber"])["label"]
        return _nb.workbook_bytes(NICHE_ROUTE[module], layout="phone" if layout == "phone" else "laptop",
                                  locked=bool(protect), business=business or BRAND, currency=currency, trade=_label, sample=bool(sample))
    if module == "job_costing":
        # Job Costing is built by jobcosting_v3 (six tabs, tested in LibreOffice)
        import jobcosting_v3 as _v3
        _label = TRADES.get(trade, TRADES["plumber"])["label"]
        return _v3.workbook_bytes(layout="phone" if layout == "phone" else "laptop", locked=bool(protect),
                                  business=business or BRAND, currency=currency, trade=_label,
                                  start_lines=None)   # brain start text is not used: it can claim features the workbook lacks
    global PHONE_BORDER, ACCENT_FILL, ACCENT_FONT, DASH_TAB, OVERRIDE_TEXT
    if module not in PRODUCT_SHEETS:
        raise ValueError(f"unknown product: {module}")
    if layout not in LAYOUTS:
        raise ValueError(f"unknown layout: {layout}")
    if trade not in TRADES:
        raise ValueError(f"unknown trade: {trade}")
    BRAND = brand or BRAND_DEFAULT
    BIZ_REF = "Settings!$B$4" if module == "change_orders" else "Settings!$B$7"
    business = business or BRAND
    PROTECT_ON, VALIDATIONS_ON, CONDITIONAL_ON = bool(protect), bool(validations), bool(conditional)
    TRADE = trade
    t = TRADES[trade]
    NAVY = HEAD = t["primary"]
    ACCENT_FILL, ACCENT_FONT = accent_pair(trade)
    LAYOUT_NOW = layout
    STYLE = dict(DEFAULT_STYLE, **(style or {}))
    PHONE_BORDER = Border(bottom=Side(style="thin", color=STYLE["phone_border"]))
    DASH_TAB = t["accent"] if contrast(t["accent"], "FFFFFF") >= 3 else t["primary"]
    OVERRIDE_TEXT = dict(text or {})
    if "start_lines" in OVERRIDE_TEXT:
        OVERRIDE_TEXT["start_lines"] = [l for l in OVERRIDE_TEXT["start_lines"] if not INTERNAL_NOTE.search(str(l))]
    wb = Workbook()
    wb.properties.creator = BRAND
    wb.properties.title = PRODUCT_NAMES[module]
    start = wb.active
    start.title = START
    _start_sheet(start, module, currency, business, layout)
    _settings_sheet(wb, currency, business, module)
    for name in PRODUCT_SHEETS[module]:
        _data_sheet(wb, name, currency, layout)
    _dashboard_sheet(wb, module, currency, business, layout)
    wb[START].sheet_properties.tabColor = NAVY
    wb[SET].sheet_properties.tabColor = "64748B"
    for name in PRODUCT_SHEETS[module]:
        wb[name].sheet_properties.tabColor = HEAD
    wb[DASH].sheet_properties.tabColor = DASH_TAB
    allowed = set(PRODUCT_SHEETS[module]) | {START, SET, DASH}
    for name in list(wb.sheetnames):      # only this product's tabs may reach the buyer
        if name not in allowed:
            del wb[name]
    trade_row = next(r for r in range(4, 20) if wb[SET][f"A{r}"].value == "Trade")
    trade_cell = f"Settings!$B${trade_row}"
    for ws in wb.worksheets:
        _trade_helper(ws, get_column_letter(min(ws.max_column, 23)), trade_cell)
    _fix_product_settings(wb, module, currency)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def outline(module):
    """Tab name -> column headers, in order (used by the app preview)."""
    return {name: [c[0] for c in COLUMNS[name]] for name in PRODUCT_SHEETS[module]}


def spec_text(module, currency="USD", business="My Business"):
    """Plain-text specification generated from the same code that builds the file."""
    sym = SYMBOL.get(currency, "$")
    out = [f"SHEET SPECIFICATION • {PRODUCT_NAMES[module]}",
           f"Business: {business} | Trade: {TRADES[TRADE]['label']} | Currency: {currency} ({sym})", "",
           "Tabs, in order:",
           f"1. {START}: instructions, colour guide, example row (text only)",
           f"2. {SET}: overhead method (Direct cost or Quote), default overhead %, target profit margin, "
           "business name, currency"]
    n = 3
    for name in PRODUCT_SHEETS[module]:
        out.append(f"{n}. {name}: {N_ROWS} rows (Excel rows {FIRST} to {LAST}), column headers in row 3")
        n += 1
    out.append(f"{n}. {DASH}: automatic totals, locked")
    for name in PRODUCT_SHEETS[module]:
        out += ["", f"TAB {name}: columns"]
        for i, c in enumerate(COLUMNS[name], 1):
            letter = get_column_letter(i)
            if c[3]:
                out.append(f"  {letter}. {c[0]}: automatic ({KIND_NAME[c[1]]}, locked)")
            else:
                extra = f"; choose from: {', '.join(c[4])}" if c[4] else ""
                out.append(f"  {letter}. {c[0]}: type here ({KIND_NAME[c[1]]}){extra}")
    out += ["", f"TAB {DASH}: metrics"]
    for title, items in dashboard_blocks(module):
        out.append(f"  {title}")
        for label, _, _, note in items:
            out.append(f"    - {label}" + (f" ({note})" if note else ""))
    out += ["", "PROTECTION: formula cells are locked without a password. Yellow input cells stay editable.",
            "WARNINGS BUILT IN: loss jobs, jobs below target margin, overdue invoices, "
            "approved extra work with no amount."]
    return "\n".join(out)


# ---------------- checks and helpers (version 6)
def _lum(hex_):
    vals = []
    for i in (0, 2, 4):
        c = int(hex_[i:i + 2], 16) / 255
        vals.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast(a, b):
    """WCAG contrast ratio between two hex colours."""
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return round((hi + 0.05) / (lo + 0.05), 2)


def accent_pair(trade):
    """Accent fill, and the text colour that reads on it (4.5:1 where the palette allows)."""
    t = TRADES[trade]
    acc, pri = t["accent"], t["primary"]
    if contrast(acc, "FFFFFF") >= 4.5:
        return acc, "FFFFFF"
    if contrast(pri, acc) >= 4.5:
        return acc, pri
    return acc, "0F172A"


def palette_problems(trade):
    """Checks on one trade palette. Returns (check, status, detail) rows."""
    t = TRADES[trade]
    out = []
    c = contrast(t["primary"], "FFFFFF")
    out.append(("Header text contrast", "PASS" if c >= 4.5 else "FIX",
                f"white on {t['primary']}: {c}:1 (needs 4.5:1)"))
    for label, other in (("input yellow", YELLOW), ("formula grey", FORMULA_FILL)):
        c = contrast(t["accent"], other)
        out.append((f"Accent vs {label}", "PASS" if c >= 1.15 else "WARNING",
                    f"{t['accent']} vs {other}: {c}:1" + ("" if c >= 1.15 else
                    " (too close: buyers may read the accent as an input cell)")))
    return out


FORBIDDEN_CLAIMS = ["overtime", "benefit", "union", "apprentice", "offline", "prevent", "avoid dispute",
                    "boost", "guarantee"]
REQUIRED_TERMS = {"approv": ["approv"], "invoice": ["invoice"], "aging": ["aging", "ageing"],
                  "margin": ["margin"], "profit": ["profit"], "labor": ["labor", "labour"]}


def start_text_problems(lines, headers, dashboard_labels=()):
    """START HERE must match the workbook: no unsupported claims, and every topic it names must exist."""
    haystack = [h.lower() for h in list(headers) + list(dashboard_labels) if h]
    probs = []
    for line in lines:
        low = str(line).lower()
        if INTERNAL_NOTE.search(str(line)):
            probs.append(f"internal note, not for the buyer: {str(line)[:70]}")
        for word in FORBIDDEN_CLAIMS:
            if re.search(r"\b" + re.escape(word), low):
                probs.append(f"'{word}' is not in the workbook: {str(line)[:70]}")
        for key, terms in REQUIRED_TERMS.items():
            if key in low and not any(term in h for term in terms for h in haystack):
                probs.append(f"'{key}' is named but no column or Dashboard item covers it: {str(line)[:70]}")
    return probs[:12]


def refine_style(prev=None):
    """One small step from the previous file style. Never goes backwards, always changes something."""
    before = dict(DEFAULT_STYLE, **(prev or {}))
    p = dict(before)
    if p["phone_font"] < 14:
        p["phone_font"] += 1
    if p["phone_row"] < 34:
        p["phone_row"] += 2
    if p["phone_min_width"] < 14:
        p["phone_min_width"] += 1
    if p == before:
        i = BORDER_CYCLE.index(p["phone_border"]) if p["phone_border"] in BORDER_CYCLE else 0
        p["phone_border"] = BORDER_CYCLE[(i + 1) % len(BORDER_CYCLE)]
    changes = [f"{label}: {before[k]} -> {p[k]}" for k, label in (
        ("phone_font", "phone text size (pt)"), ("phone_row", "phone row height (pt)"),
        ("phone_min_width", "phone minimum column width"), ("phone_border", "phone separator colour"))
        if p[k] != before[k]]
    return p, changes


def _is_input_fill(c):
    """Yellow cells are typed by the buyer, so a formula in one of them may stay unlocked (for example Billing)."""
    rgb = (c.fill.fgColor.rgb if c.fill is not None and c.fill.fgColor is not None else "") or ""
    return str(rgb).upper().endswith("FFF2CC")


def mobile_report(xlsx_bytes):
    """Checks on a built file for phones: text size, row height, boxes, gridlines, protection."""
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(xlsx_bytes))
    rows = []
    data_sheets = [n for n in wb.sheetnames if n not in (START, SET, DASH)]
    for name in data_sheets:
        ws = wb[name]
        rows.append((f"{name}: gridlines hidden", "PASS" if ws.sheet_view.showGridLines is False else "FIX",
                     str(ws.sheet_view.showGridLines)))
        rows.append((f"{name}: protected", "PASS" if ws.protection.sheet else "FIX", str(ws.protection.sheet)))
        inp = ws.cell(row=FIRST, column=1)
        rows.append((f"{name}: input text size", "PASS" if (inp.font.sz or 0) >= 13 else "FIX",
                     f"{inp.font.sz} pt"))
        rows.append((f"{name}: row height", "PASS" if (ws.row_dimensions[FIRST].height or 0) >= 28 else "FIX",
                     f"{ws.row_dimensions[FIRST].height} pt"))
        boxed, unlocked = 0, 0
        for r in range(FIRST, LAST + 1):
            for ci in range(1, ws.max_column + 1):
                c = ws.cell(row=r, column=ci)
                b = c.border
                if b and b.left and b.right and b.top and b.bottom and b.left.style and b.right.style:
                    boxed += 1
                if isinstance(c.value, str) and c.value.startswith("=") and c.protection.locked is False and not _is_input_fill(c):
                    unlocked += 1
        rows.append((f"{name}: boxed cells", "PASS" if boxed == 0 else "WARNING", str(boxed)))
        rows.append((f"{name}: formulas locked", "PASS" if unlocked == 0 else "FIX", f"{unlocked} unlocked"))
    return rows


def _word_width(header):
    """Column width that keeps the longest word of a header on one line (phone, 11 pt bold)."""
    words = [w.strip("()%,./") for w in str(header).replace("/", " ").split()]
    longest = max((len(w) for w in words), default=0)
    return longest * 1.6 + 2


DASH_TIPS = {
    "job_costing": "losses and jobs below target margin",
    "change_orders": "approved work with no amount typed, approved work still to bill, and Row check messages",
    "receivables": "overdue invoices and follow-ups due within your reminder days or late",
    "bundle": "losses, jobs below target margin, approved work with no amount, overdue invoices and follow-ups",
}


def dash_tip(module):
    """The Dashboard line in START HERE names only the warnings this product really has."""
    return f"3. Open Dashboard for totals and warnings ({DASH_TIPS[module]})."


def _harden():
    """Formulas that show 'Check numbers' for text in a number cell, instead of #VALUE! in the totals."""
    def set_f(specs, idx, formula):
        h, k, w, _f, d = specs[idx]
        specs[idx] = (h, k, w, formula, d)
    job = COLUMNS[JOB]
    set_f(job, 6, '=IF(B{r}="","",IF(OR(AND(E{r}<>"",NOT(ISNUMBER(E{r}))),AND(F{r}<>"",NOT(ISNUMBER(F{r})))),"Check numbers",N(E{r})*N(F{r})))')
    set_f(job, 10, '=IF(B{r}="","",IF(OR(ISTEXT(G{r}),AND(H{r}<>"",NOT(ISNUMBER(H{r}))),AND(I{r}<>"",NOT(ISNUMBER(I{r}))),AND(J{r}<>"",NOT(ISNUMBER(J{r})))),"Check numbers",G{r}+N(H{r})+N(I{r})+N(J{r})))')
    set_f(job, 12, '=IF(B{r}="","",IF(OR(ISTEXT(K{r}),AND(D{r}<>"",NOT(ISNUMBER(D{r}))),AND(L{r}<>"",NOT(ISNUMBER(L{r})))),"Check numbers",IF(Settings!$B$4="Quote",N(D{r}),K{r})*IF(L{r}="",Settings!$B$5,N(L{r}))))')
    set_f(job, 13, '=IF(B{r}="","",IF(ISTEXT(M{r}),"Check numbers",K{r}+M{r}))')
    set_f(job, 14, '=IF(B{r}="","",IF(ISTEXT(N{r}),"Check numbers",N(D{r})-N{r}))')
    set_f(job, 15, '=IF(B{r}="","",IF(ISTEXT(O{r}),"Check numbers",IF(N(D{r})=0,"",O{r}/D{r})))')
    inv = COLUMNS[INV]
    set_f(inv, 6, '=IF(OR(B{r}="",E{r}=""),"",IF(OR(NOT(ISNUMBER(E{r})),AND(F{r}<>"",NOT(ISNUMBER(F{r})))),"Check numbers",N(E{r})-N(F{r})))')
    for idx in (7, 8, 9):
        f = inv[idx][3]
        set_f(inv, idx, '=IF(AND($B{r}<>"",ISTEXT(G{r})),"Check numbers",' + f[1:] + ")")


CURRENCIES = ["USD", "GBP", "EUR", "CAD", "AUD"]
NEUTRAL_MONEY = "#,##0.00"


def _fix_product_settings(wb, module, cur):
    """Currency dropdown, currency codes in money headers, neutral amounts, bundle invoice settings, alert colours."""
    from openpyxl.utils import get_column_letter as _gl
    set_ws = wb[SET]
    rows = {str(set_ws[f"A{r}"].value): r for r in range(4, 20) if set_ws[f"A{r}"].value}
    cur_row = rows["Currency"]
    cur_cell = set_ws[f"B{cur_row}"]
    cur_cell.fill = _fill("FFF2CC")
    cur_cell.protection = Protection(locked=False)
    dv = DataValidation(type="list", formula1='"' + ",".join(CURRENCIES) + '"', allow_blank=False,
                        showErrorMessage=True, errorTitle="Currency", error="Choose USD, GBP, EUR, CAD or AUD.")
    set_ws.add_data_validation(dv)
    dv.add(f"B{cur_row}")
    cur_ref = f"Settings!$B${cur_row}"
    set_ws[f"C{cur_row}"] = ("Choose the currency. Amounts keep their numbers and the code is shown in the headers. "
                             "Nothing is converted.")
    for name in PRODUCT_SHEETS[module]:
        ws = wb[name]
        for ci, spec in enumerate(COLUMNS[name], 1):
            if spec[1] in ("money", "c_money"):
                ws.cell(row=3, column=ci).value = f'="{spec[0]} ("&{cur_ref}&")"'
        for row in ws.iter_rows(min_row=FIRST, max_row=LAST):
            for c in row:
                if isinstance(c.number_format, str) and any(x in c.number_format for x in ("$", "£", "€")):
                    c.number_format = NEUTRAL_MONEY
    if module == "bundle":
        # the Settings sheet of the bundle has the job rows only; add the invoice rows at 10 to 12
        new_rows = [("Default payment terms (days)", 30, "whole", "Used when an invoice has no due date. Counted from the invoice date."),
                    ("Late fee % (estimate only)", 0, "pct", "0 means no late fee. The Dashboard shows an estimate, not a charge."),
                    ("Follow-up reminder (days)", 7, "whole", "Invoices due within this many days, or already late, are counted as follow-ups.")]
        for i, (label, val, kind, note) in enumerate(new_rows, start=10):
            set_ws[f"A{i}"], set_ws[f"B{i}"], set_ws[f"C{i}"] = label, val, note
            for col in "ABC":
                cell = set_ws[f"{col}{i}"]
                cell.font = _font(False, 10)
                cell.border = _box()
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            set_ws[f"B{i}"].fill = _fill("FFF2CC")
            set_ws[f"B{i}"].protection = Protection(locked=False)
            set_ws[f"B{i}"].number_format = "0.0%" if kind == "pct" else "0"
            if kind == "pct":
                d = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=False,
                                   showErrorMessage=True, error="Type a percent from 0% to 100%.")
            else:
                d = DataValidation(type="whole", operator="between", formula1="0", formula2="365", allow_blank=False,
                                   showErrorMessage=True, error="Type a whole number of days from 0 to 365.")
            set_ws.add_data_validation(d)
            d.add(f"B{i}")
        inv = wb[INV]
        for row in inv.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    c.value = c.value.replace("Settings!$B$4", "Settings!$B$10")
        dash = wb[DASH]
        for r in range(1, dash.max_row + 1):
            label = str(dash[f"A{r}"].value or "").lower()
            f = dash[f"B{r}"].value
            if isinstance(f, str) and f.startswith("="):
                if "late" in label:
                    dash[f"B{r}"].value = f.replace("Settings!$B$5", "Settings!$B$11")
                if "follow" in label:
                    dash[f"B{r}"].value = f.replace("Settings!$B$6", "Settings!$B$12")
    # alert colours: red for a text or wrong result, orange for a warning
    job_rules = [(f"G{FIRST}:R{LAST}", f"ISTEXT(G{FIRST})", RED_FILL, RED_FONT),
                 (f"Q{FIRST}:Q{LAST}", f"AND(ISNUMBER($Q{FIRST}),$Q{FIRST}<0)", RED_FILL, RED_FONT)]
    inv_rules = [(f"G{FIRST}:J{LAST}", f"ISTEXT(G{FIRST})", RED_FILL, RED_FONT),
                 (f"I{FIRST}:I{LAST}", f'$I{FIRST}="Overdue"', RED_FILL, RED_FONT),
                 (f"I{FIRST}:I{LAST}", f'$I{FIRST}="Partly paid"', ROW_CHECK_FILL, None)]
    for name in PRODUCT_SHEETS[module]:
        rules = job_rules if name == JOB else inv_rules if name == INV else []
        for rng, formula, fill, font in rules:
            kw = dict(formula=[formula], fill=fill, stopIfTrue=False)
            if font is not None:
                kw["font"] = font
            wb[name].conditional_formatting.add(rng, FormulaRule(**kw))


_harden()


# Column tables for the two tabs added to Job Costing (used by the checks and the poster); the old Job Costing
# table above stays as it is, because the bundle still uses it.
COLUMNS["Client Quote"] = [
    ("Work or item", "text", 26, None, None),
    ("Quantity", "num", 12, None, None),
    ("Unit price", "money", 14, None, None),
    ("Line total", "c_money", 14, '=IF(A{r}="","",IF(OR(AND(B{r}<>"",NOT(ISNUMBER(B{r}))),AND(C{r}<>"",NOT(ISNUMBER(C{r})))),"Check numbers",N(B{r})*N(C{r})))', None),
]
COLUMNS["Change Orders"] = [
    ("Change ID", "text", 11, None, None), ("Job / Client (required)", "text", 22, None, None),
    ("Date requested", "date", 13, None, None), ("Requested by", "text", 14, None, None),
    ("Extra work description", "text", 26, None, None), ("Reason / scope change", "text", 20, None, None),
    ("Labor hours", "num", 11, None, None), ("Labor rate per hour", "money", 12, None, None),
    ("Materials", "money", 12, None, None), ("Other cost", "money", 12, None, None),
    ("Markup %", "pct", 10, None, None), ("Proposed charge", "c_money", 14, None, None),
    ("Client decision", "list", 16, None, None), ("Approved amount", "money", 14, None, None),
    ("Date approved", "date", 13, None, None), ("Billing", "list", 14, None, None),
    ("Notes", "text", 22, None, None), ("Amount billed", "money", 14, None, None),
    ("Date billed", "date", 13, None, None), ("Still to bill", "c_money", 14, None, None),
    ("Row check", "c_text", 26, None, None), ("Days to decide", "c_int", 12, None, None),
    ("Days waiting", "c_int", 12, None, None),
]


# ---- the three niches on the six-tab base (Phase B) and Job Costing (Phase 1): tables used by headers, checks and the poster
NICHE_ROUTE = {"change_orders": "extra_work", "receivables": "invoice", "bundle": "bundle"}
import jobcosting_v3 as _jv3  # noqa: E402
import niches_phase_b as _nb  # noqa: E402


def _factory_spec(cols):
    out = []
    for head, kind, pw, lw, tpl in cols:
        if tpl:
            spec_kind = {"money": "c_money", "pct": "c_pct", "days": "c_days"}.get(kind, "c_text")
        else:
            spec_kind = {"days": "c_int", "list": "text"}.get(kind, kind)
        out.append((head, spec_kind, max(pw, _word_width(head)), tpl, None))
    return out


COLUMNS[JOB] = _factory_spec(_jv3.JOB_COLS)
COLUMNS[EXTRA] = _factory_spec(_nb.ewl_cols(_nb.ADDR["extra_work"]))
COLUMNS[INV] = _factory_spec(_nb.inv_cols(_nb.ADDR["invoice"]))
COLUMNS["Follow-up Log"] = _factory_spec(_nb.FUL_COLS)
COLUMNS["Change Order Form"] = list(COLUMNS["Client Quote"])
COLUMNS["Job Summary"] = [
    ("Job name", "text", 26, None, None), ("Requests", "c_int", 12, None, None),
    ("Waiting for client", "c_int", 14, None, None), ("Approved amount", "c_money", 14, None, None),
    ("Billed so far", "c_money", 14, None, None), ("Still to bill", "c_money", 14, None, None)]
COLUMNS["Customer Statement"] = [
    ("Client name", "text", 26, None, None), ("Invoices", "c_int", 12, None, None),
    ("Invoiced", "c_money", 14, None, None), ("Paid", "c_money", 14, None, None),
    ("Balance", "c_money", 14, None, None), ("Overdue balance", "c_money", 14, None, None)]
COLUMNS["Charts"] = [("Category", "text", 20, None, None), ("Cost", "c_money", 12, None, None),
                     ("Profit", "c_money", 12, None, None)]
COLUMNS["Charts"] = [("Label", "text", 26, None, None), ("Value 1", "c_money", 14, None, None), ("Value 2", "c_money", 14, None, None)]
