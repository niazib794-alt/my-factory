"""GRIPCO Job Costing v3 — six tabs: START HERE, Settings, Job Costing, Client Quote, Change Orders, Dashboard.

Written from scratch. Every number is a formula. Text in a number cell shows "Check numbers" and the
totals keep working. Colours: yellow = type here, grey = automatic, orange/red = needs attention.
Run:  python3 jobcosting_v3.py  -> writes four workbooks next to this file.
"""
try:
    from config import BRAND_NAME as _BRAND_DEFAULT  # one place for the brand name
except Exception:  # config missing (standalone copy): keep working
    _BRAND_DEFAULT = "Gripco"
import io
import os

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.protection import SheetProtection
from openpyxl.workbook.properties import CalcProperties

BRAND = _BRAND_DEFAULT
GREEN = "1E3A8A"
FONT = "Arial"
FIRST, LAST = 4, 303
MONEY = "#,##0.00"
PCT = "0%"
CURRENCIES = ["USD", "GBP", "EUR", "CAD", "AUD"]
TRADES = [  # key, label, header colour
    ("plumber", "Plumber", "1E3A8A"),
    ("electrician", "Electrician", "B45309"),
    ("hvac", "HVAC / AC Repair", "0F766E"),
    ("handyman", "Handyman", "C2410C"),
    ("builder", "Builder (general contractor)", "166534"),
    ("painter", "Painter", "3730A3"),
    ("roofing", "Roofing and Siding", "991B1B"),
    ("landscape", "Landscaping and Lawn Care", "3F6212"),
    ("car_repair", "Car Repair", "334155"),
    ("other", "Other trade", "475569"),
]
TRADE_LABELS = [t[1] for t in TRADES]
DEFAULT_TRADE = "Plumber"

# Settings rows (fixed addresses used by every formula)
SET = {"biz": 4, "cur": 5, "trade": 6, "date": 7, "method": 8, "oh": 9, "target": 10, "trip": 11, "permit": 12, "tax": 13}
CUR_REF = "Settings!$B$5"
TRADE_REF = "Settings!$B$6"
METHOD_REF = "Settings!$B$8"
OH_REF = "Settings!$B$9"
TARGET_REF = "Settings!$B$10"
TRIP_REF = "Settings!$B$11"
PERMIT_REF = "Settings!$B$12"
TAX_REF = "Settings!$B$13"

INPUT = PatternFill("solid", fgColor="FFF2CC")
AUTO = PatternFill("solid", fgColor="E2E8F0")
RED = PatternFill("solid", start_color="FEE2E2", end_color="FEE2E2")
ORANGE = PatternFill("solid", start_color="FFEDD5", end_color="FFEDD5")
AMBER = PatternFill("solid", start_color="FEF3C7", end_color="FEF3C7")
SIDE = Side(style="thin", color="CBD5E1")
BOX = Border(left=SIDE, right=SIDE, top=SIDE, bottom=SIDE)


def solid(color):
    return PatternFill("solid", start_color=color, end_color=color)


def money_header(label):
    return f'="{label} ("&{CUR_REF}&")"'


# ---------------------------------------------------------------- Job Costing
# (header, kind, phone width, laptop width, automatic formula or None)
JOB_COLS = [
    ("Job ID", "text", 11, 13, None),
    ("Client / Job (required)", "text", 22, 24, None),
    ("Job date", "date", 13, 14, None),
    ("Quote / revenue", "money", 14, 15, None),
    ("Labor hours", "num", 11, 12, None),
    ("Labor rate per hour", "money", 13, 14, None),
    ("Labor cost", "money", 14, 15,
     '=IF(B{r}="","",IF(OR(AND(E{r}<>"",NOT(ISNUMBER(E{r}))),AND(F{r}<>"",NOT(ISNUMBER(F{r})))),"Check numbers",N(E{r})*N(F{r})))'),
    ("Materials", "money", 13, 14, None),
    ("Subcontractors", "money", 14, 15, None),
    ("Other cost", "money", 12, 13, None),
    ("Trip fee (blank = default)", "money", 14, 15, None),
    ("Permit fee (blank = default)", "money", 14, 15, None),
    ("Direct cost", "money", 14, 15,
     '=IF(B{r}="","",IF(OR(ISTEXT(G{r}),AND(H{r}<>"",NOT(ISNUMBER(H{r}))),AND(I{r}<>"",NOT(ISNUMBER(I{r}))),AND(J{r}<>"",NOT(ISNUMBER(J{r}))),AND(K{r}<>"",NOT(ISNUMBER(K{r}))),AND(L{r}<>"",NOT(ISNUMBER(L{r})))),"Check numbers",G{r}+N(H{r})+N(I{r})+N(J{r})+IF(K{r}="",Settings!$B$11,K{r})+IF(L{r}="",Settings!$B$12,L{r})))'),
    ("Overhead % (blank = default)", "pct", 13, 14, None),
    ("Overhead amount", "money", 14, 15,
     '=IF(B{r}="","",IF(OR(ISTEXT(M{r}),AND(N{r}<>"",NOT(ISNUMBER(N{r})))),"Check numbers",IF(Settings!$B$8="Quote",N(D{r}),M{r})*IF(N{r}="",Settings!$B$9,N{r})))'),
    ("Total cost", "money", 14, 15,
     '=IF(B{r}="","",IF(ISTEXT(O{r}),"Check numbers",M{r}+O{r}))'),
    ("Profit", "money", 14, 15,
     '=IF(B{r}="","",IF(OR(ISTEXT(P{r}),AND(D{r}<>"",NOT(ISNUMBER(D{r})))),"Check numbers",N(D{r})-P{r}))'),
    ("Profit margin", "pct", 11, 12,
     '=IF(B{r}="","",IF(ISTEXT(Q{r}),"Check numbers",IF(N(D{r})=0,"",Q{r}/N(D{r}))))'),
    ("Status", "list", 13, 14, None),
    ("Notes", "text", 22, 30, None),
]

# ---------------------------------------------------------------- Change Orders
NUM_BAD = ('OR(AND(G{r}<>"",NOT(ISNUMBER(G{r}))),AND(H{r}<>"",NOT(ISNUMBER(H{r}))),AND(I{r}<>"",NOT(ISNUMBER(I{r}))),'
           'AND(J{r}<>"",NOT(ISNUMBER(J{r}))),AND(K{r}<>"",NOT(ISNUMBER(K{r}))),AND(N{r}<>"",NOT(ISNUMBER(N{r}))),'
           'AND(R{r}<>"",NOT(ISNUMBER(R{r}))),N(G{r})<0,N(H{r})<0,N(I{r})<0,N(J{r})<0,N(N{r})<0,N(R{r})<0)')
CO_L = ('=IF($B{r}="","",IF(' + NUM_BAD + ',"Check numbers",(N(G{r})*N(H{r})+N(I{r})+N(J{r}))*(1+N(K{r}))))')
CO_T = '=IF($B{r}="","",IF($M{r}<>"Approved","",MAX(0,N(N{r})-N(R{r}))))'
CO_U = ('=IF($B{r}="","",IF(' + NUM_BAD + ',"Check numbers",'
        'IF(C{r}="","Enter the date requested",IF(P{r}="","Choose Billing",'
        'IF(AND(M{r}="Approved",N(N{r})=0),"Approved: type the amount",'
        'IF(AND(G{r}<>"",H{r}=""),"Labor rate missing",'
        'IF(AND(M{r}="Approved",R{r}<>"",N(R{r})>N(N{r})),"Billed more than approved",'
        'IF(AND(P{r}="Billed",R{r}=""),"Billed: type the amount billed",'
        'IF(K{r}="","Markup blank: 0% used","OK")))))))))')
CO_V = '=IF(AND($B{r}<>"",$M{r}="Approved",ISNUMBER(C{r}),ISNUMBER(O{r})),O{r}-C{r},"")'
CO_W = '=IF(AND($B{r}<>"",$M{r}="Waiting for client",ISNUMBER(C{r})),TODAY()-C{r},"")'
CO_COLS = [
    ("Change ID", "text", 11, 13, None),
    ("Job / Client (required)", "text", 22, 24, None),
    ("Date requested", "date", 13, 14, None),
    ("Requested by", "text", 14, 16, None),
    ("Extra work description", "text", 26, 34, None),
    ("Reason / scope change", "text", 20, 26, None),
    ("Labor hours", "num", 11, 12, None),
    ("Labor rate per hour", "money", 12, 14, None),
    ("Materials", "money", 12, 14, None),
    ("Other cost", "money", 12, 13, None),
    ("Markup %", "pct", 10, 11, None),
    ("Proposed charge", "money", 14, 15, CO_L),
    ("Client decision", "list", 16, 18, None),
    ("Approved amount", "money", 14, 15, None),
    ("Date approved", "date", 13, 13, None),
    ("Billing", "list", 14, 15, None),
    ("Notes", "text", 22, 30, None),
    ("Amount billed", "money", 14, 15, None),
    ("Date billed", "date", 13, 13, None),
    ("Still to bill", "money", 14, 15, CO_T),
    ("Row check", "text", 26, 30, CO_U),
    ("Days to decide", "days", 12, 12, CO_V),
    ("Days waiting", "days", 12, 12, CO_W),
]
CO_DECISION = ["Waiting for client", "Approved", "Rejected", "Scope changed"]
CO_BILLING = ["Not billed", "Partly billed", "Billed"]
JOB_STATUS = ["Quoted", "Won", "Lost", "Completed"]


def _word_width(header):
    """Phone column width that keeps the longest word of a header on one line (same rule as the factory)."""
    words = [w.strip("()%,./") for w in str(header).replace("/", " ").split()]
    return max((len(w) for w in words), default=0) * 1.6 + 2


def _header_cells(ws, row, cols, trade_last, layout="laptop"):
    for i, (head, kind, _pw, _lw, _f) in enumerate(cols, 1):
        cell = ws.cell(row=row, column=i)
        cell.value = money_header(head) if kind == "money" else head
        cell.font = Font(name=FONT, bold=True, size=12, color="FFFFFF")
        cell.fill = solid(GREEN)
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        cell.border = BOX


def _data_block(ws, cols, layout):
    phone = layout == "phone"
    for i, (head, kind, pw, lw, template) in enumerate(cols, 1):
        ws.column_dimensions[L(i)].width = max(pw, _word_width(head) + 0.01, 16 if (phone and kind == "date") else 0) if phone else lw
    for r in range(FIRST, LAST + 1):
        for i, (head, kind, _pw, _lw, template) in enumerate(cols, 1):
            cell = ws.cell(row=r, column=i)
            cell.font = Font(name=FONT, size=13 if phone else 10)
            cell.border = BOX
            if template:
                cell.value = template.format(r=r)
                cell.fill = AUTO
                cell.protection = Protection(locked=True)
            else:
                cell.fill = INPUT
                cell.protection = Protection(locked=False)
            if kind == "money":
                cell.number_format = MONEY
            elif kind == "pct":
                cell.number_format = PCT
            elif kind == "date":
                cell.number_format = "yyyy-mm-dd"
            elif kind == "days":
                cell.number_format = "0"
        ws.row_dimensions[r].height = 32 if phone else 20


def _validations(ws, cols, lists):
    """Date, number, percent and dropdown rules, with a short message when a value is not allowed."""
    for i, (head, kind, _pw, _lw, template) in enumerate(cols, 1):
        if template:
            continue
        col = L(i)
        rng = f"{col}{FIRST}:{col}{LAST}"
        if kind == "date":
            dv = DataValidation(type="date", operator="between", formula1="36526", formula2="73050", allow_blank=True,
                                showErrorMessage=True, errorTitle=head, error="Type a date, for example 2026-11-24.")
        elif kind in ("money", "num"):
            top = "1000" if kind == "num" else "10000000"
            dv = DataValidation(type="decimal", operator="between", formula1="0", formula2=top, allow_blank=True,
                                showErrorMessage=True, errorTitle=head,
                                error="Type a number of 0 or more (for hours, up to 1000).")
        elif kind == "pct":
            dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=True,
                                showErrorMessage=True, errorTitle=head, error="Type a percent from 0% to 100%.")
        elif kind == "list" and head in lists:
            dv = DataValidation(type="list", formula1='"' + ",".join(lists[head]) + '"', allow_blank=True,
                                showErrorMessage=True, errorTitle=head, error="Choose a value from the list.")
        else:
            continue
        ws.add_data_validation(dv)
        dv.add(rng)


def _trade_colours(ws, last_col):
    """Header colour follows the Trade in Settings (conditional formatting). A hidden helper cell holds the trade."""
    ws["X1"] = f"={TRADE_REF}"
    ws.column_dimensions["X"].hidden = True
    for _key, label, colour in TRADES:
        rule = FormulaRule(formula=[f'$X$1="{label}"'], fill=solid(colour), font=Font(name=FONT, bold=True, color="FFFFFF"),
                           stopIfTrue=True)
        ws.conditional_formatting.add(f"A1:{last_col}1 A3:{last_col}3", rule)


def _title(ws, text, last_col, height=28):
    ws["A1"] = text
    ws["A1"].font = Font(name=FONT, bold=True, size=13, color="FFFFFF")
    ws["A1"].fill = solid(GREEN)
    ws.merge_cells(f"A1:{last_col}1")
    ws.row_dimensions[1].height = height


def _protect(ws, locked):
    ws.protection = SheetProtection(sheet=locked, formatColumns=False, formatRows=False, sort=True, autoFilter=False)


# ---------------------------------------------------------------- sheets
def build_settings(wb, business):
    ws = wb.create_sheet("Settings")
    _title(ws, '=$B$4&" • SETTINGS • type in the yellow cells only"', "C")
    for c, t in zip("ABC", ["Setting", "Value", "What it does"]):
        ws[f"{c}3"] = t
        ws[f"{c}3"].font = Font(name=FONT, bold=True, color="FFFFFF")
        ws[f"{c}3"].fill = solid(GREEN)
    rows = [
        (SET["biz"], "Your business name", business, True, "Shown in every title."),
        (SET["cur"], "Currency", "USD", True, "Choose from the list. Amounts keep their numbers; the code shows in the headers. Nothing is converted."),
        (SET["trade"], "Trade", DEFAULT_TRADE, True, "Chooses the header colours. It never changes an amount."),
        (SET["date"], "Date format", "yyyy-mm-dd", False, "Type dates as year-month-day, for example 2026-11-24."),
        (SET["method"], "Overhead method", "Direct cost", True, "Direct cost: overhead = % of direct cost. Quote: overhead = % of the quote."),
        (SET["oh"], "Default overhead %", 0.12, True, "Used when a job's Overhead % is blank."),
        (SET["target"], "Target profit margin", 0.30, True, "Jobs below this margin are counted on the Dashboard."),
        (SET["trip"], "Default trip fee", 0, True, "Plumber default. Used when a job's Trip fee is blank."),
        (SET["permit"], "Default permit fee", 0, True, "Plumber default. Used when a job's Permit fee is blank. Check your local permit cost."),
        (SET["tax"], "Default tax rate for quotes", 0, True, "Used on the Client Quote when its tax cell is blank. Check your local tax rules."),
    ]
    for r, label, value, editable, note in rows:
        ws[f"A{r}"], ws[f"B{r}"], ws[f"C{r}"] = label, value, note
        for c in "ABC":
            cell = ws[f"{c}{r}"]
            cell.font = Font(name=FONT, size=10)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            cell.protection = Protection(locked=not (editable and c == "B"))
        if editable:
            ws[f"B{r}"].fill = INPUT
        if r in (SET["oh"], SET["target"], SET["tax"]):
            ws[f"B{r}"].number_format = PCT
        elif r in (SET["trip"], SET["permit"]):
            ws[f"B{r}"].number_format = MONEY
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 60
    rules = [
        ("B5", DataValidation(type="list", formula1='"' + ",".join(CURRENCIES) + '"', allow_blank=False,
                              showErrorMessage=True, errorTitle="Currency", error="Choose USD, GBP, EUR, CAD or AUD.")),
        ("B6", DataValidation(type="list", formula1='"' + ",".join(TRADE_LABELS) + '"', allow_blank=False,
                              showErrorMessage=True, errorTitle="Trade", error="Choose a trade from the list.")),
        ("B8", DataValidation(type="list", formula1='"Direct cost,Quote"', allow_blank=False,
                              showErrorMessage=True, errorTitle="Overhead method", error="Choose Direct cost or Quote.")),
        ("B9:B10 B13", DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=False,
                                      showErrorMessage=True, errorTitle="Percent", error="Type a percent from 0% to 100%.")),
        ("B11:B12", DataValidation(type="decimal", operator="between", formula1="0", formula2="10000000", allow_blank=False,
                                   showErrorMessage=True, errorTitle="Amount", error="Type an amount of 0 or more.")),
    ]
    for ref, dv in rules:
        ws.add_data_validation(dv)
        for part in ref.split():
            dv.add(part)
    _trade_colours(ws, "C")
    _protect(ws, True)
    return ws


def build_job(wb, layout):
    ws = wb.create_sheet("Job Costing")
    last = L(len(JOB_COLS))
    _title(ws, f'={"Settings!$B$4"}&" • JOB COSTING • type in the yellow cells only"', last)
    _header_cells(ws, 3, JOB_COLS, last, layout)
    _data_block(ws, JOB_COLS, layout)
    _validations(ws, JOB_COLS, {"Status": JOB_STATUS})
    ws.conditional_formatting.add(f"G{FIRST}:R{LAST}", FormulaRule(formula=[f"ISTEXT(G{FIRST})"], fill=RED, font=Font(bold=True, color="991B1B")))
    ws.conditional_formatting.add(f"Q{FIRST}:Q{LAST}", FormulaRule(formula=[f"AND(ISNUMBER($Q{FIRST}),$Q{FIRST}<0)"], fill=RED))
    ws.conditional_formatting.add(f"K{FIRST}:L{LAST}", FormulaRule(formula=[f'AND($B{FIRST}<>"",K{FIRST}="")'], fill=AMBER))
    ws.freeze_panes = "B4" if layout == "phone" else "C4"
    ws.auto_filter.ref = f"A3:{last}{LAST}"
    _trade_colours(ws, last)
    _protect(ws, True)
    return ws


def build_quote(wb, layout):
    ws = wb.create_sheet("Client Quote")
    _title(ws, '=Settings!$B$4&" • CLIENT QUOTE • for your customer. It shows prices only, not your costs."', "D")
    fields = [("Client name", None), ("Client address", None), ("Quote date", "date"), ("Valid until", "date"),
              ("Job description", None), ("Tax rate (blank = default in Settings)", "pct")]
    for i, (label, kind) in enumerate(fields, start=3):
        ws[f"A{i}"] = label
        ws[f"A{i}"].font = Font(name=FONT, bold=True, size=13 if layout == "phone" else 10)
        ws.row_dimensions[i].height = 32 if layout == "phone" else 20
        ws[f"B{i}"].fill = INPUT
        ws[f"B{i}"].protection = Protection(locked=False)
        ws[f"B{i}"].border = BOX
        ws[f"B{i}"].font = Font(name=FONT, size=13 if layout == "phone" else 10)
        ws.row_dimensions[i].height = 32 if layout == "phone" else 20
        if kind == "date":
            ws[f"B{i}"].number_format = "yyyy-mm-dd"
        if kind == "pct":
            ws[f"B{i}"].number_format = PCT
    heads = ["Work or item", "Quantity", "Unit price", "Line total"]
    for i, h in enumerate(heads, 1):
        cell = ws.cell(row=10, column=i, value=money_header(h) if h in ("Unit price", "Line total") else h)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF")
        cell.fill = solid(GREEN)
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    for r in range(11, 41):
        ws.row_dimensions[r].height = 32 if layout == "phone" else 20
        for c in range(1, 4):
            cell = ws.cell(row=r, column=c)
            cell.fill = INPUT
            cell.border = BOX
            cell.protection = Protection(locked=False)
            cell.font = Font(name=FONT, size=13 if layout == "phone" else 10)
        ws.cell(row=r, column=4).value = (
            f'=IF(A{r}="","",IF(OR(AND(B{r}<>"",NOT(ISNUMBER(B{r}))),AND(C{r}<>"",NOT(ISNUMBER(C{r})))),"Check numbers",N(B{r})*N(C{r})))')
        ws.cell(row=r, column=4).fill = AUTO
        ws.cell(row=r, column=4).number_format = MONEY
        ws.cell(row=r, column=4).protection = Protection(locked=True)
        ws.cell(row=r, column=3).number_format = MONEY
        ws.cell(row=r, column=2).number_format = "0.##"
    totals = [
        (42, "Subtotal", '=SUM(D11:D40)'),
        (43, "Tax", f'=IF(ISTEXT(D42),"Check numbers",N(D42)*IF(B8="",{TAX_REF},N(B8)))'),
        (44, "Total", '=IF(ISTEXT(D42),"Check numbers",D42+D43)'),
        (45, "Lines needing a check", '=COUNTIF(D11:D40,"Check numbers")'),
    ]
    for r, label, formula in totals:
        ws[f"C{r}"] = label
        ws[f"C{r}"].font = Font(name=FONT, bold=True)
        ws[f"D{r}"] = formula
        ws[f"D{r}"].fill = AUTO
        ws[f"D{r}"].number_format = MONEY if r < 45 else "0"
        ws[f"D{r}"].border = BOX
        ws[f"D{r}"].protection = Protection(locked=True)
    ws.column_dimensions["A"].width = 34 if layout == "laptop" else 26
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 16 if layout == "laptop" else 14
    ws.column_dimensions["D"].width = 16 if layout == "laptop" else 14
    ws.conditional_formatting.add("D11:D44", FormulaRule(formula=['ISTEXT(D11)'], fill=RED))
    ws.conditional_formatting.add("D11:D45", FormulaRule(formula=['AND(ISNUMBER(D11),D11=0,A11<>"")'], fill=AMBER))
    _trade_colours(ws, "D")
    _protect(ws, True)
    return ws


def build_change_orders(wb, layout):
    ws = wb.create_sheet("Change Orders")
    last = L(len(CO_COLS))
    _title(ws, '=Settings!$B$4&" • CHANGE ORDERS • type in the yellow cells only"', last)
    _header_cells(ws, 3, CO_COLS, last, layout)
    _data_block(ws, CO_COLS, layout)
    _validations(ws, CO_COLS, {"Client decision": CO_DECISION, "Billing": CO_BILLING})
    for r in range(FIRST, LAST + 1):
        ws[f"P{r}"] = f'=IF(B{r}="","","Not billed")'
    ws.conditional_formatting.add(f"N{FIRST}:N{LAST}", FormulaRule(formula=[f'AND($M{FIRST}="Approved",$N{FIRST}="")'], fill=AMBER))
    ws.conditional_formatting.add(f"U{FIRST}:U{LAST}", FormulaRule(formula=[f'AND($U{FIRST}<>"",$U{FIRST}<>"OK")'], fill=ORANGE))
    ws.conditional_formatting.add(f"R{FIRST}:R{LAST}", FormulaRule(formula=[f"AND(ISNUMBER($R{FIRST}),ISNUMBER($N{FIRST}),$R{FIRST}>$N{FIRST})"], fill=RED))
    ws.freeze_panes = "B4" if layout == "phone" else "C4"
    ws.auto_filter.ref = f"A3:{last}{LAST}"
    _trade_colours(ws, last)
    _protect(ws, True)
    return ws


def build_dashboard(wb, layout="laptop"):
    ws = wb.create_sheet("Dashboard")
    phone = layout == "phone"
    _title(ws, '=Settings!$B$4&" • DASHBOARD • automatic, do not type here"', "C")
    j = lambda c: f"'Job Costing'!${c}${FIRST}:${c}${LAST}"
    c = lambda col: f"'Change Orders'!${col}${FIRST}:${col}${LAST}"
    sections = [
        ("JOB COSTING", None, None, None),
        ("Jobs entered", f'=COUNTA({j("B")})', "0", "Rows with a Client / Job"),
        ("Jobs won", f'=COUNTIFS({j("S")},"Won",{j("B")},"<>")+COUNTIFS({j("S")},"Completed",{j("B")},"<>")', "0", ""),
        ("Total quoted revenue", f'=SUMIFS({j("D")},{j("B")},"<>")', MONEY, ""),
        ("Total direct cost", f'=SUM({j("M")})', MONEY, ""),
        ("Total cost including overhead", f'=SUM({j("P")})', MONEY, ""),
        ("Total profit", f'=SUM({j("Q")})', MONEY, ""),
        ("Total profit incl. approved change orders",
         "=SUM('Job Costing'!$Q$4:$Q$303)+SUMIFS('Change Orders'!$N$4:$N$303,'Change Orders'!$M$4:$M$303,\"Approved\")"
         "-SUMPRODUCT(--('Change Orders'!$M$4:$M$303=\"Approved\"),'Change Orders'!$G$4:$G$303,'Change Orders'!$H$4:$H$303)"
         "-SUMIFS('Change Orders'!$I$4:$I$303,'Change Orders'!$M$4:$M$303,\"Approved\")"
         "-SUMIFS('Change Orders'!$J$4:$J$303,'Change Orders'!$M$4:$M$303,\"Approved\")", MONEY,
         "Job profit plus approved change orders, minus what those change orders cost"),
        ("Overall profit margin", f'=IF(SUMIFS({j("D")},{j("Q")},"<>Check numbers")=0,"",SUM({j("Q")})/SUMIFS({j("D")},{j("Q")},"<>Check numbers"))', PCT, "Only jobs whose profit can be calculated"),
        ("Jobs with a loss", f'=COUNTIFS({j("Q")},"<0")', "0", "Look at these first"),
        ("Jobs below target margin", f'=COUNTIFS({j("R")},"<"&{TARGET_REF},{j("R")},"<>",{j("B")},"<>")', "0", "Target is set in Settings"),
        ("Rows with Check numbers", f'=COUNTIF(\'Job Costing\'!$G${FIRST}:$R${LAST},"Check numbers")', "0", "Should be 0"),
        ("CHANGE ORDERS", None, None, None),
        ("Requests logged", f'=COUNTA({c("B")})', "0", ""),
        ("Waiting for client", f'=COUNTIFS({c("M")},"Waiting for client",{c("B")},"<>")', "0", "Follow up on these"),
        ("Approved amount", f'=SUMIFS({c("N")},{c("M")},"Approved",{c("B")},"<>")', MONEY, ""),
        ("Billed so far (approved work)", f'=SUMIFS({c("R")},{c("M")},"Approved",{c("B")},"<>")', MONEY, ""),
        ("Approved, still to bill", f'=SUM({c("T")})', MONEY, "Invoice these now"),
        ("Change orders needing a check", f'=COUNTIFS({c("U")},"<>OK",{c("B")},"<>")', "0", "Should be 0"),
        ("CLIENT QUOTE", None, None, None),
        ("Quote total (incl. tax)", "='Client Quote'!D44", MONEY, "From the Client Quote tab"),
        ("Quote lines needing a check", "='Client Quote'!D45", "0", "Should be 0"),
    ]
    row = 3
    for label, formula, fmt, note in sections:
        if formula is None:
            ws[f"A{row}"] = label
            for col in "ABC":
                ws[f"{col}{row}"].fill = solid(GREEN)
            ws[f"A{row}"].font = Font(name=FONT, bold=True, color="FFFFFF")
        else:
            ws[f"A{row}"] = label
            ws[f"B{row}"] = formula
            ws[f"B{row}"].number_format = fmt
            ws[f"B{row}"].fill = AUTO
            ws[f"C{row}"] = note
            for col in "ABC":
                ws[f"{col}{row}"].border = BOX
                ws[f"{col}{row}"].font = Font(name=FONT, size=13 if phone else 10)
                ws[f"{col}{row}"].alignment = Alignment(wrap_text=True, vertical="center")
            if phone:
                ws.row_dimensions[row].height = 34
        row += 1
    phone = layout == "phone"
    ws.column_dimensions["A"].width = 26 if phone else 44
    ws.column_dimensions["B"].width = 14 if phone else 18
    ws.column_dimensions["C"].width = 30 if phone else 46
    _trade_colours(ws, "C")
    _protect(ws, True)
    return ws


def dashboard_blocks():
    """Dashboard lines for the buyer guide (same labels as build_dashboard)."""
    return [
        ("JOB COSTING", [("Jobs entered", "", "", "Rows with a Client / Job"), ("Jobs won", "", "", ""),
                         ("Total quoted revenue", "", "", ""), ("Total direct cost", "", "", ""),
                         ("Total cost including overhead", "", "", ""), ("Total profit", "", "", ""), ("Total profit incl. approved change orders", "", "", ""),
                         ("Overall profit margin", "", "", "Only jobs whose profit can be calculated"),
                         ("Jobs with a loss", "", "", "Look at these first"),
                         ("Jobs below target margin", "", "", "Target is set in Settings"),
                         ("Rows with Check numbers", "", "", "Should be 0")]),
        ("CHANGE ORDERS", [("Requests logged", "", "", ""), ("Waiting for client", "", "", "Follow up on these"),
                           ("Approved amount", "", "", ""), ("Billed so far (approved work)", "", "", ""),
                           ("Approved, still to bill", "", "", "Invoice these now"),
                           ("Change orders needing a check", "", "", "Should be 0")]),
        ("CLIENT QUOTE", [("Quote total (incl. tax)", "", "", "From the Client Quote tab"),
                          ("Quote lines needing a check", "", "", "Should be 0")]),
    ]


START_LINES = [
    ("=Settings!$B$4&\" • START HERE\"", "title"),
    ("Job Costing, Client Quote, Change Orders and Dashboard in one workbook.", "body"),
    ("Yellow cell = type here. Grey cell = calculated for you. Do not type in grey cells.", "body"),
    ("Orange or red cell = something needs your attention. Read the message beside it.", "body"),
    ("", "body"),
    ("1. Settings: type your business name. Check the currency and trade. Set your default trip fee, permit fee and tax rate.", "body"),
    ("2. Job Costing: one row per job. Enter the quote, labor hours, labor rate and costs. Profit is calculated for you.", "body"),
    ("3. Client Quote: fill in the customer details and the work lines. This tab shows prices only, not your costs.", "body"),
    ("4. Change Orders: log extra work the customer asks for. Record the customer's decision and the amount.", "body"),
    ("5. Dashboard: totals and warnings. Check the warnings first.", "body"),
    ("", "body"),
    ("Formula: Direct cost = labor cost + materials + subcontractors + other + trip fee + permit fee.", "body"),
    ("Overhead = overhead % x direct cost (or x quote, if Settings says Quote). Profit = quote - total cost.", "body"),
    ("Blank trip fee, permit fee or overhead % uses the default in Settings.", "body"),
    ("", "body"),
    ("Pasting text into a number cell shows Check numbers. The totals keep working.", "body"),
    ("Protection: LOCKED files protect the calculated cells from accidental change. This is not security and has no password.", "body"),
    ("Currency is chosen in Settings. Amounts are never converted. Trade changes the header colours only.", "body"),
    ("", "body"),
    ("Example: quote 350, labor 3 h x 45 = 135, materials 40, overhead 12% of direct cost 175 = 21, total cost 196, profit 154, margin 44%.", "body"),
    ("This workbook organises your records. It is not tax, legal or accounting advice. Check the rules for your area.", "body"),
]


def build_start(wb, layout, start_lines=None):
    ws = wb.active
    ws.title = "START HERE"
    ws.column_dimensions["A"].width = 100 if layout == "laptop" else 62
    import re as _re
    _internal = _re.compile(r"(?i)\bpt\b|row height|font")  # internal font and row notes never reach the buyer
    kept = [s for s in (start_lines or []) if not _internal.search(s)]
    lines = START_LINES if not start_lines else [START_LINES[0]] + [(s, "body") for s in kept]
    for i, (text, kind) in enumerate(lines, 1):
        cell = ws[f"A{i}"]
        cell.value = text
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        if kind == "title":
            cell.font = Font(name=FONT, bold=True, size=16 if layout == "phone" else 14, color="FFFFFF")
            cell.fill = solid(GREEN)
            ws.row_dimensions[i].height = 28
        else:
            cell.font = Font(name=FONT, size=11 if layout == "laptop" else 14)
            if layout == "phone":
                ws.row_dimensions[i].height = 26 * (1 + len(str(text)) // 45) if text else 14
    ws["X1"] = f"={TRADE_REF}"
    ws.column_dimensions["X"].hidden = True
    _trade_colours(ws, "A")
    _protect(ws, True)
    return ws


def build_charts(wb, layout, locked):
    """The 7th sheet, at the very end: one stacked column chart (navy cost, amber profit).
    Every number is a formula that reads the Dashboard or Change Orders, so the chart updates by itself. No macros."""
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.shapes import GraphicalProperties
    ws = wb.create_sheet("Charts")
    ws.sheet_view.showGridLines = layout != "phone"
    _title(ws, '=Settings!$B$4&" • CHARTS • linked to the Dashboard and Change Orders"', "C")
    for i, h in enumerate(["Category", "Cost", "Profit"], 1):
        c = ws.cell(row=3, column=i, value=h)
        c.font = Font(name=FONT, bold=True, size=12, color="FFFFFF")
        c.fill = solid("1E3A8A")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = BOX

    def dash(label):
        return f'INDEX(Dashboard!$B:$B,MATCH("{label}",Dashboard!$A:$A,0))'
    co_cost = ("SUMPRODUCT(--('Change Orders'!$M$4:$M$303=\"Approved\"),'Change Orders'!$G$4:$G$303,'Change Orders'!$H$4:$H$303)"
               "+SUMIFS('Change Orders'!$I$4:$I$303,'Change Orders'!$M$4:$M$303,\"Approved\")"
               "+SUMIFS('Change Orders'!$J$4:$J$303,'Change Orders'!$M$4:$M$303,\"Approved\")")
    rows = [("Jobs (quoted)", f"={dash('Total cost including overhead')}", f"={dash('Total profit')}"),
            ("Change orders (approved)", f"={co_cost}", f"={dash('Approved amount')}-B5")]
    for r, (cat, cost, profit) in enumerate(rows, 4):
        ws[f"A{r}"], ws[f"B{r}"], ws[f"C{r}"] = cat, cost, profit
        for col in "ABC":
            cell = ws[f"{col}{r}"]
            cell.font = Font(name=FONT, size=13 if layout == "phone" else 11)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws[f"B{r}"].number_format = MONEY
        ws[f"C{r}"].number_format = MONEY
        ws.row_dimensions[r].height = 34 if layout == "phone" else 22

    ws["C5"] = '=IFERROR(INDEX(Dashboard!$B:$B,MATCH("Approved amount",Dashboard!$A:$A,0))-B5,0)'
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.title = "Cost and profit: jobs and approved change orders"
    data = Reference(ws, min_col=2, min_row=3, max_col=3, max_row=5)
    cats = Reference(ws, min_col=1, min_row=4, max_row=5)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    for series, colour in zip(chart.series, ["1E3A8A", "F59E0B"]):
        series.graphicalProperties = GraphicalProperties(solidFill=colour)
        series.graphicalProperties.line.solidFill = colour
    chart.legend.position = "b"
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    phone = layout == "phone"
    chart.width, chart.height = (7.5, 8.0) if phone else (22.0, 11.0)
    ws.add_chart(chart, "A8" if phone else "E3")
    ws.column_dimensions["A"].width = 20 if phone else 30
    ws.column_dimensions["B"].width = 12 if phone else 16
    ws.column_dimensions["C"].width = 12 if phone else 16
    ws.protection.sheet = locked
    return ws


def build(layout="phone", locked=True, business=BRAND, currency="USD", trade=DEFAULT_TRADE, start_lines=None):
    """One workbook. layout: 'phone' or 'laptop'. locked: protect the calculated cells."""
    wb = Workbook()
    build_start(wb, layout, start_lines)
    build_settings(wb, business)
    _s7 = wb["Settings"]["B7"]
    _s7.fill = solid("FFF2CC")
    _s7.font = Font(name=FONT, size=12)
    _s7.protection = Protection(locked=False)
    build_job(wb, layout)
    build_quote(wb, layout)
    for _c in "ABCD":
        wb["Client Quote"][f"{_c}42"].border = Border(left=SIDE, right=SIDE, bottom=SIDE, top=Side(style="thick", color="1E3A8A"))
    build_change_orders(wb, layout)
    build_dashboard(wb, layout)
    build_charts(wb, layout, locked)
    wb["Settings"]["B5"] = currency
    wb["Settings"]["B6"] = trade
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = layout != "phone"
        ws.protection.sheet = locked
    wb.calculation = CalcProperties(fullCalcOnLoad=True)
    from openpyxl.worksheet.properties import PageSetupProperties as _PSP
    for _name, _area in (("Job Costing", f"A1:{L(len(JOB_COLS))}303"), ("Client Quote", "A1:D45"),
                         ("Change Orders", f"A1:{L(len(CO_COLS))}303"), ("Dashboard", f"A1:C{wb['Dashboard'].max_row}")):
        _ws = wb[_name]
        _ws.print_area = _area
        _ws.print_title_rows = "3:3"
        _ws.page_setup.fitToWidth = 1
        _ws.page_setup.fitToHeight = 0
        _ws.sheet_properties.pageSetUpPr = _PSP(fitToPage=True)
    if not locked:
        for _ws in wb.worksheets:
            for _row in _ws.iter_rows():
                for _c in _row:
                    _c.protection = Protection(locked=False)
    return wb


def workbook_bytes(layout="phone", locked=True, start_lines=None, **kw):
    buf = io.BytesIO()
    build(layout, locked, start_lines=start_lines, **kw).save(buf)
    return buf.getvalue()


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for layout in ("phone", "laptop"):
        for locked in (True, False):
            name = f"GRIPCO_JobCosting_v3_{'LOCKED' if locked else 'UNLOCKED'}_{layout.capitalize()}.xlsx"
            with open(os.path.join(here, name), "wb") as f:
                f.write(workbook_bytes(layout, locked))
            print("wrote", name)

# Row check (added last, so no existing letter moves): hours without a labour rate are flagged, never counted silently
JOB_COLS.append(("Row check", "c_text", 26, 26,
                 '=IF(B{r}="","",IF(OR(AND(E{r}<>"",NOT(ISNUMBER(E{r}))),AND(F{r}<>"",NOT(ISNUMBER(F{r})))),"Check numbers",'
                 'IF(AND(N(E{r})>0,N(F{r})=0),"Labor rate missing","OK")))'))
