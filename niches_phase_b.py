"""GRIPCO Phase B: Extra Work, Invoice & Payment, and Bundle on the six-tab base.

Each product: START HERE, Settings, three or four working tabs, Dashboard (six tabs in total for each product).
Every formula reads its own product's Settings cells. Text in a number cell shows 'Check numbers'.
Reuses the tested helpers in jobcosting_v3 (header, data block, validations, trade colours, protection).
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path[:1] != [HERE]:
    sys.path.insert(0, HERE)  # this folder's jobcosting_v3.py must win over any other copy
import jobcosting_v3 as J  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.formatting.rule import FormulaRule  # noqa: E402
from openpyxl.styles import Alignment, Font, Protection  # noqa: E402
from openpyxl.utils import get_column_letter as L  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402
from openpyxl.workbook.properties import CalcProperties  # noqa: E402

FIRST, LAST = J.FIRST, J.LAST
EWL, INVT, FUL, CUST, JSUM, COF, JOBT = "Extra Work Log", "Invoice Tracker", "Follow-up Log", "Customer Statement", "Job Summary", "Change Order Form", "Job Costing"
DASH, START, SET = "Dashboard", "START HERE", "Settings"
SCHEMA_TABS = {
    "extra_work": [START, SET, EWL, COF, JSUM, DASH, "Charts"],
    "invoice": [START, SET, INVT, FUL, CUST, DASH, "Charts"],
    "bundle": [START, SET, JOBT, EWL, INVT, DASH, "Charts"],
}
PRODUCT_TITLE = {"extra_work": "Extra Work Approval Tracker", "invoice": "Invoice & Payment Collection Tracker",
                 "bundle": "All-in-One Contractor Bundle"}
# Settings addresses per product (rows 4-7 common: business, currency, trade, date format)
ADDR = {
    "extra_work": {"MARKUP": "Settings!$B$8", "RATE": "Settings!$B$9"},
    "invoice": {"TERMS": "Settings!$B$8", "LATE": "Settings!$B$9", "REMIND": "Settings!$B$10"},
    "bundle": {"MARKUP": "Settings!$B$14", "RATE": "Settings!$B$15", "TERMS": "Settings!$B$16",
               "LATE": "Settings!$B$17", "REMIND": "Settings!$B$18"},
}

# ---------------------------------------------------------------- Extra Work log (uses J's extra-work columns)
NUM_BAD = J.NUM_BAD
EWL_L = ('=IF($B{r}="","",IF(' + NUM_BAD + ',"Check numbers",(N(G{r})*IF(H{r}="",{RATE},N(H{r}))+N(I{r})+N(J{r}))'
         '*(1+IF(K{r}="",{MARKUP},N(K{r})))))')
def ewl_row_check(orphan=False):
    """Row check for the extra-work log. Billing is only required on Approved rows. In the bundle (orphan=True),
    a job name that is not in the Job Costing tab is flagged (a warning; nothing breaks)."""
    tail = ('IF(AND(K{r}="",N({MARKUP})=0),"Markup blank and default is 0%",'
            + ('IF(COUNTIF(\'Job Costing\'!$B$4:$B$303,B{r})=0,"Job name not in Job Costing (check spelling)","OK")' if orphan else '"OK"')
            + ')')
    prefix = ('=IF($B{r}="","",IF(' + NUM_BAD + ',"Check numbers",IF(C{r}="","Enter the date requested",'
              'IF(AND(M{r}="Approved",P{r}=""),"Choose Billing",IF(AND(M{r}="Approved",N(N{r})=0),"Approved: type the amount",'
              'IF(AND(G{r}<>"",H{r}="",N({RATE})=0),"Labor rate missing",'
              'IF(AND(M{r}="Approved",R{r}<>"",N(R{r})>N(N{r})),"Billed more than approved",'
              'IF(AND(P{r}="Billed",R{r}=""),"Billed: type the amount billed",')
    return prefix + tail + ")" * 8


EWL_U = ewl_row_check(False)


def ewl_cols(addr, orphan=False):
    cols = []
    for i, c in enumerate(J.CO_COLS, 1):
        head, kind, pw, lw, tpl = c
        if i == 12:
            tpl = EWL_L.format(r="{r}", **addr)
        if i == 21:
            tpl = ewl_row_check(orphan).format(r="{r}", **addr)
        cols.append((head, kind, pw, lw, tpl))
    return cols


# ---------------------------------------------------------------- Invoice tracker
INV_COLS_BASE = [
    ("Invoice #", "text", 11, 13, None),
    ("Client / Job (required)", "text", 22, 24, None),
    ("Invoice date", "date", 13, 14, None),
    ("Due date (blank = default terms)", "date", 15, 15, None),
    ("Invoice amount", "money", 15, 15, None),
    ("Amount paid to date", "money", 15, 15, None),
    ("Balance due", "money", 14, 15,
     '=IF(OR(B{r}="",E{r}=""),"",IF(OR(NOT(ISNUMBER(E{r})),AND(F{r}<>"",NOT(ISNUMBER(F{r})))),"Check numbers",N(E{r})-N(F{r})))'),
    ("Days past due", "days", 11, 12,
     '=IF(OR(B{r}="",AND(C{r}="",D{r}="")),"",IF(ISTEXT(G{r}),"Check numbers",IF(G{r}<=0,0,MAX(0,TODAY()-IF(D{r}="",C{r}+{TERMS},D{r})))))'),
    ("Aging", "text", 14, 15,
     '=IF(B{r}="","",IF(ISTEXT(G{r}),"Check numbers",IF(E{r}="","Check amount",IF(G{r}<=0,"Paid",IF(H{r}="","No due date",'
     'IF(H{r}=0,"Not yet due",IF(H{r}<=30,"1-30 days",IF(H{r}<=60,"31-60 days",IF(H{r}<=90,"61-90 days","90+ days")))))))))'),
    ("Status", "text", 14, 15,
     '=IF(B{r}="","",IF(ISTEXT(G{r}),"Check numbers",IF(E{r}="","Check amount",IF(G{r}<=0,"Paid",'
     'IF(AND(ISNUMBER(H{r}),H{r}>0),"Overdue",IF(F{r}>0,"Partly paid","Open"))))))'),
    ("Last follow-up", "date", 13, 14, None),
    ("Next follow-up", "date", 13, 14, None),
    ("Contact method", "text", 14, 15, None),
    ("Notes", "text", 30, 30, None),
    ("Deposit received (info only)", "money", 15, 15, None),
    ("Tax / VAT note", "text", 22, 26, None),
    ("Row check", "c_text", 30, 30, "ROW_CHECK"),
]
CONTACT = ["Phone", "Text", "Email", "Visit", "Other"]


def inv_row_check(orphan=False):
    """Row check for the invoice tracker: missing or non-numeric amounts are flagged; in the bundle a client/job that
    is not in the Job Costing tab is flagged as a warning."""
    orph = ('IF(COUNTIF(\'Job Costing\'!$B$4:$B$303,B{r})=0,"Client / job not in Job Costing (check spelling)","OK")'
            if orphan else '"OK"')
    return ('=IF(B{r}="","",IF(E{r}="","Invoice amount missing",IF(OR(AND(E{r}<>"",NOT(ISNUMBER(E{r}))),'
            'AND(F{r}<>"",NOT(ISNUMBER(F{r}))),AND(O{r}<>"",NOT(ISNUMBER(O{r})))),"Check numbers",'
            'IF(AND(C{r}="",D{r}=""),"Enter an invoice date or due date",' + orph + '))))')


def inv_cols(addr, orphan=False):
    out = []
    for head, kind, pw, lw, tpl in INV_COLS_BASE:
        if tpl:
            tpl = tpl.replace("{TERMS}", addr["TERMS"])
        if head == "Row check":
            tpl = inv_row_check(orphan)
        out.append((head, kind, pw, lw, tpl))
    return out


# ---------------------------------------------------------------- shared builders
def _settings(wb, rows, business):
    ws = wb.create_sheet(SET)
    J._title(ws, '=$B$4&" • SETTINGS • change the yellow cells only"', "C")
    for c, t in zip("ABC", ["Setting", "Value", "What it does"]):
        ws[f"{c}3"] = t
        ws[f"{c}3"].font = Font(name=J.FONT, bold=True, color="FFFFFF")
        ws[f"{c}3"].fill = J.solid(J.GREEN)
    for r, label, value, kind, note, editable in rows:
        ws[f"A{r}"], ws[f"B{r}"], ws[f"C{r}"] = label, value, note
        for c in "ABC":
            cell = ws[f"{c}{r}"]
            cell.font = Font(name=J.FONT, size=10)
            cell.border = J.BOX
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            cell.protection = Protection(locked=not (editable and c == "B"))
        if editable:
            ws[f"B{r}"].fill = J.INPUT
        if kind == "pct":
            ws[f"B{r}"].number_format = "0%"
        elif kind == "money":
            ws[f"B{r}"].number_format = J.MONEY
    rules = [("B5", DataValidation(type="list", formula1='"' + ",".join(J.CURRENCIES) + '"', allow_blank=False,
                                   showErrorMessage=True, errorTitle="Currency", error="Choose USD, GBP, EUR, CAD or AUD.")),
             ("B6", DataValidation(type="list", formula1='"' + ",".join(J.TRADE_LABELS) + '"', allow_blank=False,
                                   showErrorMessage=True, errorTitle="Trade", error="Choose a trade from the list."))]
    for r, label, value, kind, note, editable in rows:
        if kind == "pct" and editable:
            rules.append((f"B{r}", DataValidation(type="decimal", operator="between", formula1="0", formula2="1",
                                                  allow_blank=False, showErrorMessage=True, errorTitle=label,
                                                  error="Type a percent from 0% to 100%.")))
        if kind == "money" and editable:
            rules.append((f"B{r}", DataValidation(type="decimal", operator="between", formula1="0", formula2="10000000",
                                                  allow_blank=False, showErrorMessage=True, errorTitle=label,
                                                  error="Type an amount of 0 or more.")))
        if kind == "whole" and editable:
            rules.append((f"B{r}", DataValidation(type="whole", operator="between", formula1="0", formula2="365",
                                                  allow_blank=False, showErrorMessage=True, errorTitle=label,
                                                  error="Type a whole number of days from 0 to 365.")))
    for ref, dv in rules:
        ws.add_data_validation(dv)
        dv.add(ref)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 60
    J._trade_colours(ws, "C")
    J._protect(ws, True)
    return ws


def _common_rows(business):
    return [(4, "Your business name", business, "text", "Shown in every title.", True),
            (5, "Currency", "USD", "text", "Choose from the list. Amounts keep their numbers; the code shows in the headers. Nothing is converted.", True),
            (6, "Trade", J.DEFAULT_TRADE, "text", "Chooses the header colours. It never changes an amount.", True),
            (7, "Date format", "yyyy-mm-dd", "text", "Type dates as year-month-day, for example 2026-11-24.", False)]


def _start(wb, title, lines, layout):
    ws = wb.active
    ws.title = START
    ws.column_dimensions["A"].width = 100 if layout == "laptop" else 62
    ws["A1"] = f'=Settings!$B$4&" • {title}"'
    ws["A1"].font = Font(name=J.FONT, bold=True, size=16 if layout == "phone" else 14, color="FFFFFF")
    ws["A1"].fill = J.solid(J.GREEN)
    ws.row_dimensions[1].height = 28
    for i, text in enumerate(lines, 2):
        cell = ws[f"A{i}"]
        cell.value = text
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.font = Font(name=J.FONT, size=14 if layout == "phone" else 11)
        if layout == "phone":
            ws.row_dimensions[i].height = 26 * (1 + len(text) // 45) if text else 14
    ws["X1"] = f"={J.TRADE_REF}"
    ws.column_dimensions["X"].hidden = True
    J._trade_colours(ws, "A")
    ws.sheet_view.showGridLines = layout != "phone"
    J._protect(ws, True)


def _data(wb, name, cols, layout, hints):
    ws = wb.create_sheet(name)
    last = L(len(cols))
    J._title(ws, f'=Settings!$B$4&" • {name.upper()} • type in the yellow cells only"', last)
    ws["A2"] = hints
    ws["A2"].font = Font(name=J.FONT, italic=True, size=10, color="334155")
    ws.merge_cells(f"A2:{last}2")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 30
    J._header_cells(ws, 3, cols, last, layout)
    J._data_block(ws, cols, layout)
    J._validations(ws, cols, {"Client decision": J.CO_DECISION, "Billing": J.CO_BILLING, "Contact method": CONTACT})
    ws.freeze_panes = "B4" if layout == "phone" else "C4"
    ws.auto_filter.ref = f"A3:{last}{LAST}"
    ws.sheet_view.showGridLines = layout != "phone"
    J._trade_colours(ws, last)
    J._protect(ws, True)
    return ws


def _dashboard(wb, sections, layout):
    ws = wb.create_sheet(DASH)
    J._title(ws, '=Settings!$B$4&" • DASHBOARD • automatic, do not type here"', "C")
    phone = layout == "phone"
    row = 3
    for label, formula, fmt, note in sections:
        if formula is None:
            ws[f"A{row}"] = label
            for c in "ABC":
                ws[f"{c}{row}"].fill = J.solid(J.GREEN)
            ws[f"A{row}"].font = Font(name=J.FONT, bold=True, color="FFFFFF")
        else:
            ws[f"A{row}"], ws[f"B{row}"], ws[f"C{row}"] = label, formula, note
            ws[f"B{row}"].number_format = fmt
            ws[f"B{row}"].fill = J.AUTO
            for c in "ABC":
                ws[f"{c}{row}"].border = J.BOX
                ws[f"{c}{row}"].font = Font(name=J.FONT, size=13 if phone else 10)
                ws[f"{c}{row}"].alignment = Alignment(wrap_text=True, vertical="center")
            if phone:
                ws.row_dimensions[row].height = 34
        row += 1
    ws.column_dimensions["A"].width = 26 if phone else 44
    ws.column_dimensions["B"].width = 14 if phone else 18
    ws.column_dimensions["C"].width = 30 if phone else 46
    J._trade_colours(ws, "C")
    J._protect(ws, True)
    return ws


def _rng(sheet, col):
    return f"'{sheet}'!${col}${FIRST}:${col}${LAST}"


def _extra_sections(addr):
    ew = lambda c: _rng(EWL, c)
    ap = f'COUNTIFS({ew("M")},"Approved",{ew("B")},"<>")'
    rj = f'COUNTIFS({ew("M")},"Rejected",{ew("B")},"<>")'
    return [
        ("EXTRA WORK", None, None, None),
        ("Requests logged", f'=COUNTA({ew("B")})', "0", ""),
        ("Waiting for client", f'=COUNTIFS({ew("M")},"Waiting for client",{ew("B")},"<>")', "0", "Follow up on these"),
        ("Approved", f"={ap}", "0", ""),
        ("Rejected", f"={rj}", "0", ""),
        ("Scope changed", f'=COUNTIFS({ew("M")},"Scope changed",{ew("B")},"<>")', "0", ""),
        ("MONEY", None, None, None),
        ("Total proposed (all requests)", f'=SUMIFS({ew("L")},{ew("B")},"<>")', J.MONEY, "Includes waiting and rejected requests"),
        ("Proposed on rejected requests", f'=SUMIFS({ew("L")},{ew("M")},"Rejected",{ew("B")},"<>")', J.MONEY, ""),
        ("Approved amount", f'=SUMIFS({ew("N")},{ew("M")},"Approved",{ew("B")},"<>")', J.MONEY, ""),
        ("Billed so far (approved work)", f'=SUMIFS({ew("R")},{ew("M")},"Approved",{ew("B")},"<>")', J.MONEY, ""),
        ("Approved, still to bill", f'=SUM({ew("T")})', J.MONEY, "Invoice these now"),
        ("Check: approved minus billed minus still to bill", f'=ROUND(SUMIFS({ew("N")},{ew("M")},"Approved",{ew("B")},"<>")-SUMIFS({ew("R")},{ew("M")},"Approved",{ew("B")},"<>")-SUM({ew("T")}),2)', J.MONEY, "Should be 0"),
        ("WARNINGS", None, None, None),
        ("Approved but no amount typed", f'=COUNTIFS({ew("M")},"Approved",{ew("B")},"<>",{ew("N")},"")+COUNTIFS({ew("M")},"Approved",{ew("B")},"<>",{ew("N")},0)', "0", "Should be 0"),
        ("Billed more than approved", f'=COUNTIFS({ew("U")},"Billed more than approved")', "0", "Should be 0"),
        ("Rows with a message in Row check", f'=COUNTIFS({ew("U")},"<>OK",{ew("B")},"<>")', "0", "Should be 0. Read the Row check column."),
        ("SPEED AND RATES", None, None, None),
        ("Average days to decide", f'=IF(COUNT({ew("V")})=0,"",AVERAGE({ew("V")}))', "0.0", ""),
        ("Average days waiting (open)", f'=IF(COUNT({ew("W")})=0,"",AVERAGE({ew("W")}))', "0.0", ""),
        ("Oldest open request (days)", f'=IF(COUNT({ew("W")})=0,"",MAX({ew("W")}))', "0", ""),
        ("Approval rate", f'=IF({ap}+{rj}=0,"",{ap}/({ap}+{rj}))', "0%", "Approved out of approved plus rejected"),
    ]


def _invoice_sections(addr):
    g = lambda c: _rng(INVT, c)
    return [
        ("INVOICES", None, None, None),
        ("Invoices logged", f'=COUNTA({g("B")})', "0", ""),
        ("Total invoiced", f'=SUMIFS({g("E")},{g("B")},"<>")', J.MONEY, ""),
        ("Total paid to date", f'=SUMIFS({g("F")},{g("B")},"<>")', J.MONEY, ""),
        ("Outstanding balance", f'=SUMIFS({g("G")},{g("G")},">0")', J.MONEY, "Positive balances only"),
        ("Credit (paid more than invoiced)", f'=SUMIFS({g("G")},{g("G")},"<0")', J.MONEY, "Negative means a credit"),
        ("OVERDUE", None, None, None),
        ("Overdue balance", f'=SUMIFS({g("G")},{g("J")},"Overdue")', J.MONEY, ""),
        ("Overdue invoices", f'=COUNTIFS({g("J")},"Overdue")', "0", ""),
        ("Late fee estimate (not a charge)", f'={addr["LATE"]}*SUMIFS({g("G")},{g("J")},"Overdue")', J.MONEY, "Late fee % in Settings times the overdue balance"),
        ("AGING OF OUTSTANDING BALANCES", None, None, None),
        ("1-30 days", f'=SUMIFS({g("G")},{g("I")},"1-30 days")', J.MONEY, ""),
        ("31-60 days", f'=SUMIFS({g("G")},{g("I")},"31-60 days")', J.MONEY, ""),
        ("61-90 days", f'=SUMIFS({g("G")},{g("I")},"61-90 days")', J.MONEY, ""),
        ("90+ days", f'=SUMIFS({g("G")},{g("I")},"90+ days")', J.MONEY, ""),
        ("Not yet due", f'=SUMIFS({g("G")},{g("I")},"Not yet due")', J.MONEY, ""),
        ("No due date", f'=SUMIFS({g("G")},{g("I")},"No due date")', J.MONEY, "Set a due date or terms in Settings"),
        ("FOLLOW-UPS", None, None, None),
        ("Follow-ups due (next follow-up within the reminder days, or late)",
         f'=COUNTIFS({g("L")},"<="&(TODAY()+{addr["REMIND"]}),{g("G")},">0",{g("B")},"<>")', "0", "Reminder days are set in Settings"),
        ("WARNINGS", None, None, None),
        ("Rows with a message (Check numbers)", f'=COUNTIF(\'{INVT}\'!$G${FIRST}:$J${LAST},"Check numbers")', "0", "Should be 0"),
        ("Rows needing a check (Row check column)", f'=COUNTIFS(\'{INVT}\'!$Q${FIRST}:$Q${LAST},"<>OK",\'{INVT}\'!$B${FIRST}:$B${LAST},"<>")', "0", "Read the Row check column in Invoice Tracker"),
    ]


def _job_sections():
    return [(label, formula, fmt, note) for label, formula, fmt, note in
            [("JOB COSTING", None, None, None)] + [(a, b, c, d) for a, b, c, d in []]]


# ---------------------------------------------------------------- product builders
def build_extra_work(layout="phone", locked=True, business=J.BRAND, currency="USD", trade=J.DEFAULT_TRADE,
                     markup_default=0.0, rate_default=0.0, start_extra=None):
    addr = ADDR["extra_work"]
    wb = Workbook()
    rows = _common_rows(business) + [
        (8, "Default markup %", markup_default, "pct", "Used when a request's Markup % is blank. 0% means no markup.", True),
        (9, "Default labor rate per hour", rate_default, "money", "Used when a request's labor rate is blank. 0 means the Row check will ask you to enter a rate.", True)]
    _start(wb, "START HERE", [
        "Extra Work Approval Tracker: log each extra-work request and track the client's decision, the approved amount and billing.",
        "1. Settings: business name, currency, trade, default markup and default labor rate.",
        "2. Extra Work Log: one row per request. Enter hours, rate, materials and other costs. The proposed charge is calculated for you.",
        "3. Change Order Form: the document to show the client for one approved change.",
        "4. Job Summary: type each job name once to see its requests, approved amounts and what is still to bill.",
        "5. Dashboard: totals and warnings. Check the warnings first.",
        "6. Charts: a stacked column chart of billed and still-to-bill amounts for each job, linked to the Job Summary.",
        "Yellow cell = type here. Grey cell = calculated for you. Do not type in grey cells.",
        "Blank markup or labor rate uses the default in Settings. Text in a number cell shows Check numbers.",
        "Protection: LOCKED files protect the calculated cells from accidental change. This is not security and has no password.",
        "Currency is chosen in Settings. Amounts are never converted. Trade changes the header colours only.",
        "This workbook organises your records. It is not tax, legal or accounting advice.",
    ], layout)
    _settings(wb, rows, business)
    _data(wb, EWL, ewl_cols(addr), layout, "Yellow = type here. Grey = automatic. One row per extra-work request. Client / Job is required.")
    _default_billing(wb[EWL])
    _change_order_form(wb, layout)
    _job_summary(wb, layout)
    _dashboard(wb, _extra_sections(addr), layout)
    _charts_sheet(wb, layout, "extra")
    return _finish(wb, locked, currency, trade)


def build_invoice(layout="phone", locked=True, business=J.BRAND, currency="USD", trade=J.DEFAULT_TRADE,
                  terms=30, late=0.0, remind=7):
    addr = ADDR["invoice"]
    wb = Workbook()
    rows = _common_rows(business) + [
        (8, "Default payment terms (days)", terms, "whole", "Used when an invoice has no due date. Counted from the invoice date.", True),
        (9, "Late fee % (estimate only)", late, "pct", "0 means no late fee. The Dashboard shows an estimate, not a charge.", True),
        (10, "Follow-up reminder (days)", remind, "whole", "Invoices due within this many days, or already late, are counted as follow-ups.", True)]
    _start(wb, "START HERE", [
        "Invoice & Payment Collection Tracker: track every invoice, payment, balance, aging and follow-up.",
        "1. Settings: business name, currency, default payment terms, late fee estimate and reminder days.",
        "2. Invoice Tracker: one row per invoice. Enter the amount and the total paid to date. Balance, days past due, aging and status are calculated.",
        "3. Follow-up Log: record each contact with a client, what was said and the promised payment date.",
        "4. Customer Statement: type each client name once to see their invoices, paid amounts and balance.",
        "5. Dashboard: outstanding balance, overdue invoices, aging and follow-ups due.",
        "6. Charts: a stacked column chart of paid and balance amounts for each client, linked to the Customer Statement.",
        "Yellow cell = type here. Grey cell = calculated for you. Do not type in grey cells.",
        "A blank due date uses the default terms. Text in a number cell shows Check numbers.",
        "The Dashboard shows the late fee as an estimate only. It does not send reminders or charge anyone.",
        "Protection: LOCKED files protect the calculated cells from accidental change. This is not security and has no password.",
        "This workbook organises your records. It is not legal, tax or debt-collection advice.",
    ], layout)
    _settings(wb, rows, business)
    _data(wb, INVT, inv_cols(addr), layout, "Yellow = type here. Grey = automatic. One row per invoice. Invoice amount is required.")
    _follow_up_log(wb, layout)
    _customer_statement(wb, layout)
    _dashboard(wb, _invoice_sections(addr), layout)
    _charts_sheet(wb, layout, "invoice")
    return _finish(wb, locked, currency, trade)


def build_bundle(layout="phone", locked=True, business=J.BRAND, currency="USD", trade=J.DEFAULT_TRADE):
    wb = Workbook()
    rows = _common_rows(business) + [
        (8, "Overhead method", "Direct cost", "text", "Direct cost: overhead = % of direct cost. Quote: overhead = % of the quote.", True),
        (9, "Default overhead %", 0.12, "pct", "Used when a job's Overhead % is blank.", True),
        (10, "Target profit margin", 0.30, "pct", "Jobs below this margin are counted on the Dashboard.", True),
        (11, "Default trip fee", 0, "money", "Used when a job's Trip fee is blank.", True),
        (12, "Default permit fee", 0, "money", "Used when a job's Permit fee is blank.", True),
        (13, "How the defaults work", "Blank cells use the defaults below", "text", "Blank fields in the three parts use the defaults in this sheet.", False),
        (14, "Default markup % (extra work)", 0.0, "pct", "Used when an extra-work request's Markup % is blank.", True),
        (15, "Default labor rate per hour (extra work)", 0.0, "money", "Used when an extra-work request's labor rate is blank.", True),
        (16, "Default payment terms (days)", 30, "whole", "Used when an invoice has no due date.", True),
        (17, "Late fee % (estimate only)", 0.0, "pct", "Estimate only.", True),
        (18, "Follow-up reminder (days)", 7, "whole", "Invoices due within this many days, or late, are counted as follow-ups.", True)]
    _start(wb, "START HERE", [
        "All-in-One Contractor Bundle: Job Costing, Extra Work approvals, and Invoice & Payment tracking in one workbook.",
        "Before you start: set your markup % and labor rate in Settings.",
        "1. Settings: business name, currency, trade, and every default for the three parts.",
        "2. Job Costing: one row per job. Profit and margin are calculated for you.",
        "3. Extra Work Log: one row per extra-work request, with client decision and billing.",
        "4. Invoice Tracker: one row per invoice, with balance, aging and status.",
        "5. Dashboard: the warnings and totals from all three parts, including profit with approved extra work.",
        "6. Charts: a stacked column chart of the jobs, a donut chart of the revenue split, and a donut chart of invoice status.",
        "Yellow cell = type here. Grey cell = calculated for you. Do not type in grey cells.",
        "Blank Settings-linked cells use the default in Settings. Text in a number cell shows Check numbers.",
        "Protection: LOCKED files protect the calculated cells from accidental change. This is not security and has no password.",
        "This workbook organises your records. It is not tax, legal or accounting advice.",
    ], layout)
    _settings(wb, rows, business)
    J._build_job_rows(wb, layout) if hasattr(J, "_build_job_rows") else _job_tab(wb, layout)
    _data(wb, EWL, ewl_cols(ADDR["bundle"], orphan=True), layout, "Yellow = type here. Grey = automatic. One row per extra-work request.")
    _default_billing(wb[EWL])
    _data(wb, INVT, inv_cols(ADDR["bundle"], orphan=True), layout, "Yellow = type here. Grey = automatic. One row per invoice.")
    _dashboard(wb, _bundle_sections(), layout)
    _bundle_charts(wb, layout)
    return _finish(wb, locked, currency, trade)


def _job_tab(wb, layout):
    """The same Job Costing tab as the standalone product (its formulas read the job rows of Settings)."""
    ws = J.build_job(wb, layout)
    return ws


def _bundle_sections():
    job = [("JOB COSTING", None, None, None),
           ("Jobs entered", f'=COUNTA({_rng(JOBT, "B")})', "0", ""),
           ("Total quoted revenue", f'=SUMIFS({_rng(JOBT, "D")},{_rng(JOBT, "B")},"<>")', J.MONEY, ""),
           ("Total cost including overhead", f'=SUM({_rng(JOBT, "P")})', J.MONEY, ""),
           ("Total profit", f'=SUM({_rng(JOBT, "Q")})', J.MONEY, ""),
           ("Total profit incl. approved extra work",
            f'=SUM({_rng(JOBT, "Q")})+SUMIFS({_rng(EWL, "N")},{_rng(EWL, "M")},"Approved",{_rng(EWL, "B")},"<>")'
            f'-SUMPRODUCT(--({_rng(EWL, "M")}="Approved"),{_rng(EWL, "G")},{_rng(EWL, "H")})'
            f'-Settings!$B$15*SUMPRODUCT(--({_rng(EWL, "M")}="Approved"),--({_rng(EWL, "H")}=""),{_rng(EWL, "G")})'
            f'-SUMIFS({_rng(EWL, "I")},{_rng(EWL, "M")},"Approved",{_rng(EWL, "B")},"<>")'
            f'-SUMIFS({_rng(EWL, "J")},{_rng(EWL, "M")},"Approved",{_rng(EWL, "B")},"<>")',
            J.MONEY, "Job profit plus approved extra work, minus what that extra work costs"),
           ("Actual profit: Won and Completed jobs", f'=SUMIFS({_rng(JOBT, "Q")},{_rng(JOBT, "S")},"Won",{_rng(JOBT, "B")},"<>")+SUMIFS({_rng(JOBT, "Q")},{_rng(JOBT, "S")},"Completed",{_rng(JOBT, "B")},"<>")', J.MONEY, "Counts only jobs you have won or completed"),
           ("Pipeline profit: Quoted jobs (not yet won)", f'=SUMIFS({_rng(JOBT, "Q")},{_rng(JOBT, "S")},"Quoted",{_rng(JOBT, "B")},"<>")', J.MONEY, "Potential profit, not yet earned"),
           ("Lost jobs: excluded from actual and pipeline", f'=SUMIFS({_rng(JOBT, "Q")},{_rng(JOBT, "S")},"Lost",{_rng(JOBT, "B")},"<>")', J.MONEY, "For reference only. Not added to any total."),
           ("Job rows with no status", f'=COUNTIFS({_rng(JOBT, "B")},"<>",{_rng(JOBT, "S")},"")', "0", "Choose a Status in Job Costing, so the profit split is complete"),
           ("Labour rate missing (job rows)", f'=COUNTIF({_rng(JOBT, "U")},"Labor rate missing")', "0", "Hours entered without a labour rate: fix before trusting the profit"),
           ("Job rows needing a check", f'=COUNTIFS({_rng(JOBT, "U")},"<>OK",{_rng(JOBT, "B")},"<>")', "0", "Read the Row check column in Job Costing"),
           ("Jobs below target margin", f'=COUNTIFS({_rng(JOBT, "R")},"<"&Settings!$B$10,{_rng(JOBT, "R")},"<>",{_rng(JOBT, "B")},"<>",{_rng(JOBT, "S")},"<>Lost")', "0", "Target is set in Settings")]
    ext = _extra_sections(ADDR["bundle"])          # the same full sections as the standalone product
    inv = _invoice_sections(ADDR["bundle"])        # the same full sections as the standalone product
    summary = [
        ("SEE WHAT NEEDS YOUR ATTENTION (top 3)", None, None, None),
        ("Approved still to bill", f'=SUM({_rng(EWL, "T")})', J.MONEY,
         "Approved extra work not invoiced yet. Invoice these now. Amounts are in the currency set in Settings."),
        ("Overdue balance", f'=SUMIFS({_rng(INVT, "G")},{_rng(INVT, "J")},"Overdue")', J.MONEY,
         "Invoices past their due date. Follow up now. Amounts are in the currency set in Settings."),
        ("Jobs to check",
         f'=SUMPRODUCT(--((ISNUMBER({_rng(JOBT, "R")})*({_rng(JOBT, "R")}<Settings!$B$10)*({_rng(JOBT, "S")}<>"Lost")+({_rng(JOBT, "U")}="Labor rate missing")*({_rng(JOBT, "S")}<>"Lost"))>0))',
         "0", "Below target margin or labour rate missing. Each open job counted once; lost jobs not counted."),
    ]
    return summary + job + ext + inv


def _default_billing(ws):
    """New extra-work rows start as 'Not billed', as the START text says."""
    for r in range(FIRST, LAST + 1):
        ws[f"P{r}"] = "Not billed"


def _change_order_form(wb, layout):
    ws = wb.create_sheet(COF)
    J._title(ws, '=Settings!$B$4&" • CHANGE ORDER FORM • for your client. It shows prices only, not your costs."', "D")
    fields = ["Client name", "Job / site", "Change order #", "Date", "Approved by (client)", "Approval date"]
    for i, label in enumerate(fields, 3):
        ws[f"A{i}"] = label
        ws[f"A{i}"].font = Font(name=J.FONT, bold=True, size=13 if layout == "phone" else 10)
        ws[f"B{i}"].fill = J.INPUT
        ws[f"B{i}"].protection = Protection(locked=False)
        ws[f"B{i}"].border = J.BOX
        ws[f"B{i}"].font = Font(name=J.FONT, size=13 if layout == "phone" else 10)
        ws.row_dimensions[i].height = 32 if layout == "phone" else 20
    ws["B6"].number_format = "yyyy-mm-dd"
    ws["B8"].number_format = "yyyy-mm-dd"
    heads = ["Work or item", "Quantity", "Unit price", "Line total"]
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=10, column=i, value=J.money_header(h) if h in ("Unit price", "Line total") else h)
        c.font = Font(name=J.FONT, bold=True, color="FFFFFF")
        c.fill = J.solid(J.GREEN)
    for r in range(11, 26):
        ws.row_dimensions[r].height = 32 if layout == "phone" else 20
        for c in range(1, 4):
            cell = ws.cell(row=r, column=c)
            cell.fill = J.INPUT
            cell.border = J.BOX
            cell.protection = Protection(locked=False)
            cell.font = Font(name=J.FONT, size=13 if layout == "phone" else 10)
        ws.cell(row=r, column=3).number_format = J.MONEY
        ws.cell(row=r, column=4).value = (
            f'=IF(A{r}="","",IF(OR(AND(B{r}<>"",NOT(ISNUMBER(B{r}))),AND(C{r}<>"",NOT(ISNUMBER(C{r})))),"Check numbers",N(B{r})*N(C{r})))')
        ws.cell(row=r, column=4).fill = J.AUTO
        ws.cell(row=r, column=4).number_format = J.MONEY
        ws.cell(row=r, column=4).protection = Protection(locked=True)
    ws["C27"] = "Total for this change order"
    ws["C27"].font = Font(name=J.FONT, bold=True)
    ws["D27"] = '=IF(COUNTIF(D11:D25,"Check numbers")>0,"Check numbers",SUM(D11:D25))'
    ws["D27"].number_format = J.MONEY
    ws["D27"].fill = J.AUTO
    ws["D27"].protection = Protection(locked=True)
    ws["A29"] = "Client signature: ______________________________   Date: ____________"
    ws["A29"].font = Font(name=J.FONT, size=12 if layout == "phone" else 10)
    ws.column_dimensions["A"].width = 26 if layout == "phone" else 34
    ws.column_dimensions["B"].width = 22 if layout == "phone" else 26
    ws.column_dimensions["C"].width = 16 if layout == "phone" else 16
    ws.column_dimensions["D"].width = 16 if layout == "phone" else 16
    ws.conditional_formatting.add("D11:D27", FormulaRule(formula=['ISTEXT(D11)'], fill=J.RED))
    J._trade_colours(ws, "D")
    J._protect(ws, True)
    return ws


def _job_summary(wb, layout):
    ws = wb.create_sheet(JSUM)
    J._title(ws, '=Settings!$B$4&" • JOB SUMMARY • type each job name once in column A"', "F")
    heads = ["Job name (type here)", "Requests", "Waiting for client", "Approved amount", "Billed so far", "Still to bill"]
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=3, column=i, value=h)
        c.font = Font(name=J.FONT, bold=True, color="FFFFFF")
        c.fill = J.solid(J.GREEN)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    money_hdr = {4: "Approved amount", 5: "Billed so far", 6: "Still to bill"}
    for i, h in money_hdr.items():
        ws.cell(row=3, column=i, value=J.money_header(h))
    for r in range(4, 34):
        ws.row_dimensions[r].height = 30 if layout == "phone" else 20
        ws.cell(row=r, column=1).fill = J.INPUT
        ws.cell(row=r, column=1).protection = Protection(locked=False)
        a = f"$A{r}"
        ew = lambda c: _rng(EWL, c)
        ws.cell(row=r, column=2).value = f'=IF({a}="","",COUNTIFS({ew("B")},{a}))'
        ws.cell(row=r, column=3).value = f'=IF({a}="","",COUNTIFS({ew("B")},{a},{ew("M")},"Waiting for client"))'
        ws.cell(row=r, column=4).value = f'=IF({a}="","",SUMIFS({ew("N")},{ew("B")},{a},{ew("M")},"Approved"))'
        ws.cell(row=r, column=5).value = f'=IF({a}="","",SUMIFS({ew("R")},{ew("B")},{a},{ew("M")},"Approved"))'
        ws.cell(row=r, column=6).value = f'=IF({a}="","",SUMIFS({ew("T")},{ew("B")},{a}))'
        for c in range(2, 7):
            ws.cell(row=r, column=c).fill = J.AUTO
            ws.cell(row=r, column=c).protection = Protection(locked=True)
            ws.cell(row=r, column=c).border = J.BOX
            ws.cell(row=r, column=c).number_format = J.MONEY if c >= 4 else "0"
    ws["A34"] = "Total"
    ws["A34"].font = Font(name=J.FONT, bold=True)
    for c in range(2, 7):
        col = L(c)
        ws.cell(row=34, column=c).value = f"=SUM({col}4:{col}33)"
        ws.cell(row=34, column=c).number_format = J.MONEY if c >= 4 else "0"
        ws.cell(row=34, column=c).fill = J.AUTO
    ws.column_dimensions["A"].width = 26 if layout == "phone" else 30
    for c in "BCDEF":
        ws.column_dimensions[c].width = 16 if layout == "phone" else 16
    J._trade_colours(ws, "F")
    J._protect(ws, True)
    return ws


FUL_COLS = [("Date of contact", "date", 14, 14, None),
            ("Invoice #", "text", 12, 12, None),
            ("Client / Job", "text", 22, 22, None),
            ("Contact method", "text", 14, 15, None),
            ("What happened", "text", 30, 36, None),
            ("Promised payment date", "date", 16, 16, None),
            ("Days since contact", "days", 12, 12, '=IF(A{r}="","",TODAY()-A{r})')]


def _follow_up_log(wb, layout):
    return _data(wb, FUL, FUL_COLS, layout, "Yellow = type here. One row per contact with a client. Days since contact is calculated.")


def dashboard_blocks(product):
    """(title, [(label, formula, format, note)]) for the buyer guide, from the same sections the Dashboard uses."""
    sections = {"extra_work": lambda: _extra_sections(ADDR["extra_work"]),
                "invoice": lambda: _invoice_sections(ADDR["invoice"]),
                "bundle": _bundle_sections}[product]()
    blocks = []
    for label, formula, fmt, note in sections:
        if formula is None:
            blocks.append((label, []))
        else:
            blocks[-1][1].append((label, formula, fmt, note))
    return blocks


def _customer_statement(wb, layout):
    ws = wb.create_sheet(CUST)
    J._title(ws, '=Settings!$B$4&" • CUSTOMER STATEMENT • type each client name once in column A"', "F")
    heads = ["Client name (type here)", "Invoices", "Invoiced", "Paid", "Balance", "Overdue balance"]
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=3, column=i, value=J.money_header(h) if i >= 3 else h)
        c.font = Font(name=J.FONT, bold=True, color="FFFFFF")
        c.fill = J.solid(J.GREEN)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    g = lambda c: _rng(INVT, c)
    for r in range(4, 34):
        ws.row_dimensions[r].height = 30 if layout == "phone" else 20
        ws.cell(row=r, column=1).fill = J.INPUT
        ws.cell(row=r, column=1).protection = Protection(locked=False)
        a = f"$A{r}"
        ws.cell(row=r, column=2).value = f'=IF({a}="","",COUNTIFS({g("B")},{a}))'
        ws.cell(row=r, column=3).value = f'=IF({a}="","",SUMIFS({g("E")},{g("B")},{a}))'
        ws.cell(row=r, column=4).value = f'=IF({a}="","",SUMIFS({g("F")},{g("B")},{a}))'
        ws.cell(row=r, column=5).value = f'=IF({a}="","",SUMIFS({g("G")},{g("B")},{a}))'
        ws.cell(row=r, column=6).value = f'=IF({a}="","",SUMIFS({g("G")},{g("B")},{a},{g("J")},"Overdue"))'
        for c in range(2, 7):
            ws.cell(row=r, column=c).fill = J.AUTO
            ws.cell(row=r, column=c).protection = Protection(locked=True)
            ws.cell(row=r, column=c).border = J.BOX
            ws.cell(row=r, column=c).number_format = J.MONEY if c >= 3 else "0"
    ws["A34"] = "Total"
    ws["A34"].font = Font(name=J.FONT, bold=True)
    for c in range(2, 7):
        col = L(c)
        ws.cell(row=34, column=c).value = f"=SUM({col}4:{col}33)"
        ws.cell(row=34, column=c).number_format = J.MONEY if c >= 3 else "0"
        ws.cell(row=34, column=c).fill = J.AUTO
    ws.column_dimensions["A"].width = 26 if layout == "phone" else 30
    for c in "BCDEF":
        ws.column_dimensions[c].width = 16
    J._trade_colours(ws, "F")
    J._protect(ws, True)
    return ws


CHART_ROWS = 10  # jobs or clients shown in the chart


def _charts_sheet(wb, layout, kind):
    """Charts tab, like the Job Costing one: a summary table linked by formulas, then ONE stacked column chart
    (navy + amber). The table is the chart's source, so the chart never holds typed numbers."""
    from openpyxl.chart import BarChart, Reference
    ws = wb.create_sheet("Charts")
    J._title(ws, '=Settings!$B$4&" • CHARTS • linked to the summary tabs, do not type here"', "C")
    if kind == "extra":
        src, title, heads, cols = "Job Summary", "Billed and still to bill, by job", ["Job", "Billed so far", "Still to bill"], ("A", "E", "F")
    else:
        src, title, heads, cols = "Customer Statement", "Paid and balance, by client", ["Client", "Paid", "Balance"], ("A", "D", "E")
    top = 27  # the table starts below the chart (the chart sits at A3)
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=top, column=i, value=h)
        c.font = Font(name=J.FONT, bold=True, color="FFFFFF")
        c.fill = J.solid(J.GREEN)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for k in range(CHART_ROWS):
        r, s_row = top + 1 + k, 4 + k
        ws.cell(row=r, column=1, value=f"=IF('{src}'!$A{s_row}=\"\",\"\",'{src}'!$A{s_row})")
        ws.cell(row=r, column=2, value=f"=N('{src}'!${cols[1]}{s_row})").number_format = J.MONEY
        ws.cell(row=r, column=3, value=f"=N('{src}'!${cols[2]}{s_row})").number_format = J.MONEY
        for c in range(1, 4):
            ws.cell(row=r, column=c).font = Font(name=J.FONT, size=11)
            ws.cell(row=r, column=c).border = J.BOX
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.title = title
    chart.add_data(Reference(ws, min_col=2, max_col=3, min_row=top, max_row=top + CHART_ROWS), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=top + 1, max_row=top + CHART_ROWS))
    for series, colour in zip(chart.series, ("1E3A8A", "F59E0B")):
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
    chart.legend.position = "b"
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.width, chart.height = (7.5, 8.0) if layout == "phone" else (22.0, 11.0)
    ws.add_chart(chart, "A3")
    ws.column_dimensions["A"].width = 26 if layout == "phone" else 30
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 16
    ws.sheet_view.showGridLines = layout != "phone"
    if layout == "phone":
        ws.row_dimensions[4].height = 34  # the phone check reads the first row of the tab
    return ws


BUNDLE_TOP = 60  # the chart tables start here; the charts sit above them


def _amount_labels():
    """Only the amount on each bar or slice: no series name, category name or legend key."""
    from openpyxl.chart.label import DataLabelList
    dl = DataLabelList()
    dl.showVal = True
    dl.showSerName = False
    dl.showCatName = False
    dl.showLegendKey = False
    dl.showPercent = False
    from openpyxl.chart.data_source import NumFmt
    dl.numFmt = NumFmt(formatCode="#,##0;-#,##0;;", sourceLinked=False)  # whole amounts; zero hidden so empty rows look empty
    return dl
PALETTE = ["1E3A8A", "F59E0B", "0F766E", "3B82F6", "16A34A", "64748B"]


def _bundle_charts(wb, layout):
    """Charts tab of the bundle: one stacked column chart (jobs) and two donut charts, all linked by formulas."""
    from openpyxl.chart import BarChart, DoughnutChart, Reference
    from openpyxl.chart.label import DataLabelList
    from openpyxl.chart.series import DataPoint
    ws = wb.create_sheet("Charts")
    J._title(ws, '=Settings!$B$4&" • CHARTS • all three parts, linked, do not type here"', "C")
    ws.row_dimensions[4].height = 34  # the phone check reads the first row of the tab
    head_fill = J.solid(J.GREEN)

    def header(row, labels):
        for i, h in enumerate(labels, 1):
            c = ws.cell(row=row, column=i, value=h)
            c.font = Font(name=J.FONT, bold=True, color="FFFFFF")
            c.fill = head_fill
            c.alignment = Alignment(wrap_text=True, vertical="center")

    t1 = BUNDLE_TOP
    header(t1, ["Job (top 10 by quoted revenue, from all 300 rows)", "Total cost incl. overhead", "Profit"])
    for s in range(4, 304):  # hidden helper: quoted revenue plus a row tie-breaker, for every job row
        ws.cell(row=s, column=26, value=f"=IF('Job Costing'!$B{s}=\"\",\"\",N('Job Costing'!$D{s})+ROW()/1000000)")
    ws.column_dimensions["Z"].hidden = True
    for k in range(CHART_ROWS):
        r = t1 + 1 + k
        m = f"MATCH(LARGE($Z$4:$Z$303,{k + 1}),$Z$4:$Z$303,0)"
        ws.cell(row=r, column=1, value=f"=IFERROR(INDEX('Job Costing'!$B$4:$B$303,{m}),\"\")")
        ws.cell(row=r, column=2, value=f"=IFERROR(N(INDEX('Job Costing'!$P$4:$P$303,{m})),0)").number_format = J.MONEY
        ws.cell(row=r, column=3, value=f"=IFERROR(N(INDEX('Job Costing'!$Q$4:$Q$303,{m})),0)").number_format = J.MONEY
    t2 = t1 + CHART_ROWS + 3
    header(t2, ["Quoted revenue split", "Amount"])
    split = [("Direct cost", "=SUM('Job Costing'!$M$4:$M$303)"),
             ("Overhead", "=SUM('Job Costing'!$O$4:$O$303)"),
             ("Profit", "=MAX(0,SUM('Job Costing'!$Q$4:$Q$303))")]
    for k, (label, f) in enumerate(split):
        ws.cell(row=t2 + 1 + k, column=1, value=label)
        ws.cell(row=t2 + 1 + k, column=2, value=f).number_format = J.MONEY
    t3 = t2 + len(split) + 3
    header(t3, ["Invoice status", "Amount"])
    status = [("Paid", "=SUM('Invoice Tracker'!$F$4:$F$303)"),
              ("Outstanding", "=SUMIFS('Invoice Tracker'!$G$4:$G$303,'Invoice Tracker'!$G$4:$G$303,\">0\")")]
    for k, (label, f) in enumerate(status):
        ws.cell(row=t3 + 1 + k, column=1, value=label)
        ws.cell(row=t3 + 1 + k, column=2, value=f).number_format = J.MONEY
    for row in ws.iter_rows(min_row=t1 + 1, max_row=t3 + len(status), min_col=2, max_col=3):
        for c in row:
            if c.value is not None:
                c.number_format = "#,##0;-#,##0;"  # whole amounts, zero shown blank (display only)
    for row in ws.iter_rows(min_row=t1, max_row=t3 + len(status), min_col=1, max_col=3):
        for c in row:
            c.border = J.BOX
            if c.row not in (t1, t2, t3):
                c.font = Font(name=J.FONT, size=11)

    from openpyxl.chart.label import DataLabelList
    from openpyxl.chart.series import SeriesLabel
    from openpyxl.chart.shapes import GraphicalProperties
    COST, PROFIT, OVERHEAD, PAID, OUTSTANDING = "64748B", "16A34A", "CBD5E1", "16A34A", "DC2626"  # by meaning
    # chart 1: stacked column of cost (slate) and profit (green) by job; value axis starts at 0
    bar = BarChart()
    bar.type, bar.grouping, bar.overlap = "bar", "stacked", 100  # horizontal: job names stay readable on a phone
    bar.title = "Cost and profit by job"
    bar.add_data(Reference(ws, min_col=2, max_col=3, min_row=t1, max_row=t1 + CHART_ROWS), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=t1 + 1, max_row=t1 + CHART_ROWS))
    for series, colour in zip(bar.series, (COST, PROFIT)):
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
    bar.dataLabels = _amount_labels()
    bar.legend.position = "b"
    bar.y_axis.scaling.min = 0
    bar.y_axis.majorGridlines = None
    bar.x_axis.title = None
    bar.y_axis.title = None
    bar.x_axis.delete = False
    bar.y_axis.delete = False
    bar.graphical_properties = GraphicalProperties(solidFill="FFFFFF")

    def donut(rows, title, colours, names):
        ch = DoughnutChart()
        ch.holeSize = 55
        ch.title = title
        ch.varyColors = True
        ch.add_data(Reference(ws, min_col=2, min_row=rows[0], max_row=rows[1]), titles_from_data=False)
        ch.set_categories(Reference(ws, min_col=1, min_row=rows[0], max_row=rows[1]))
        series = ch.series[0]
        series.tx = SeriesLabel(v="Amount")
        for i, colour in enumerate(colours):
            pt = DataPoint(idx=i)
            pt.graphicalProperties.solidFill = colour
            pt.graphicalProperties.line.solidFill = "FFFFFF"
            series.dPt.append(pt)
        ch.dataLabels = _amount_labels()
        ch.legend.position = "b"
        ch.graphical_properties = GraphicalProperties(solidFill="FFFFFF")
        return ch

    donut1 = donut((t2 + 1, t2 + len(split)), "Revenue split", (COST, OVERHEAD, PROFIT), None)
    donut2 = donut((t3 + 1, t3 + len(status)), "Paid vs outstanding", (PAID, OUTSTANDING), None)
    # all three charts stacked one below the other; phone width fits a phone screen, laptop is wider
    if layout == "phone":
        bar.width, bar.height = 7.5, 8.0
        donut1.width, donut1.height = 7.5, 8.0
        donut2.width, donut2.height = 7.5, 8.0
        anchors = ("A3", "A21", "A39")
    else:
        bar.width, bar.height = 16.0, 9.0
        donut1.width, donut1.height = 16.0, 9.0
        donut2.width, donut2.height = 16.0, 9.0
        anchors = ("A3", "A22", "A41")
    for ch, anchor in zip((bar, donut1, donut2), anchors):
        ws.add_chart(ch, anchor)
    ws.column_dimensions["A"].width = 30 if layout == "laptop" else 24
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 16
    ws.sheet_view.showGridLines = layout != "phone"
    return ws


def _finish(wb, locked, currency, trade):
    wb[SET]["B5"] = currency
    wb[SET]["B6"] = trade
    from openpyxl.worksheet.properties import PageSetupProperties as _PSP
    for _name in (DASH, INVT, "Charts"):
        if _name in wb.sheetnames:
            _ws = wb[_name]
            _ws.page_setup.orientation = "landscape"
            _ws.page_setup.fitToWidth = 1
            _ws.page_setup.fitToHeight = 0
            _ws.sheet_properties.pageSetUpPr = _PSP(fitToPage=True)
            if _name == DASH:
                _ws.print_area = f"A1:C{_ws.max_row}"
    for ws in wb.worksheets:
        ws.protection.sheet = locked
    if not locked:
        # the unlocked edition: every cell is marked unlocked, not only the sheets
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    c.protection = Protection(locked=False)
    wb.calculation = CalcProperties(fullCalcOnLoad=True)
    return wb


def workbook_bytes(product, layout="phone", locked=True, polish=True, sample=False, **kw):
    builder = {"extra_work": build_extra_work, "invoice": build_invoice, "bundle": build_bundle}[product]
    buf = io.BytesIO()
    wb = builder(layout=layout, locked=locked, **kw)
    if product == "bundle" and sample:
        from sample_data import fill_bundle_sample
        fill_bundle_sample(wb)
    if layout == "phone":
        # phone files: no gridlines, and typed text at least 13 pt (the phone checks require both)
        for ws in wb.worksheets:
            ws.sheet_view.showGridLines = False
            for row in ws.iter_rows(min_row=FIRST, max_row=LAST):
                for c in row:
                    if (c.font.sz or 0) < 13:
                        c.font = Font(name=J.FONT, size=13, bold=c.font.b, italic=c.font.i, color=c.font.color)
    if product == "bundle" and polish:
        import visual_polish
        visual_polish.polish_bundle(wb, layout, sample=sample)
    wb.save(buf)
    return buf.getvalue()
