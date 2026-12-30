"""SAMPLE rows for the bundle. Writes input values only (the yellow cells). No formula is written or changed,
so the SAMPLE and BLANK editions have exactly the same formulas. Names are fictional and marked SAMPLE."""
from datetime import date, timedelta


def fill_bundle_sample(wb):
    today = date.today()
    s = wb["Settings"]
    s["B4"] = "SAMPLE - Demo Plumbing Co. (fictional)"
    s["B14"] = 0.20   # default markup % for extra work
    s["B15"] = 45     # default labour rate per hour for extra work

    j = wb["Job Costing"]
    jobs = [  # id, client/job, quote, labour hours, labour rate, materials, status
        ("SJ-001", "SAMPLE - Kitchen leak repair", 450, 3, 45, 60, "Won"),
        ("SJ-002", "SAMPLE - Water heater swap", 1100, 6, 45, 300, "Won"),
        ("SJ-003", "SAMPLE - Bathroom remodel (below target)", 1200, 30, 45, 300, "Completed"),
        ("SJ-004", "SAMPLE - Office sink", 380, 2, 45, 120, "Quoted"),
        ("SJ-005", "SAMPLE - Garden tap (lost)", 260, 4, 45, 40, "Lost"),
    ]
    for i, (jid, name, quote, hours, rate, materials, status) in enumerate(jobs):
        r = 4 + i
        j[f"A{r}"], j[f"B{r}"], j[f"D{r}"] = jid, name, quote
        j[f"E{r}"], j[f"F{r}"], j[f"H{r}"], j[f"S{r}"] = hours, rate, materials, status

    e = wb["Extra Work Log"]
    extras = [  # id, job, requested, description, hours, rate, materials, decision, approved, billing, billed
        ("SC-001", "SAMPLE - Water heater swap", today - timedelta(days=40), "Extra expansion tank",
         4, 45, 120, "Approved", 360, "Not billed", None),
        ("SC-002", "SAMPLE - Kitchen leak repair", today - timedelta(days=5), "Extra fitting",
         1, 45, 30, "Waiting for client", None, "Not billed", None),
        ("SC-003", "SAMPLE - Office sink", today - timedelta(days=60), "Extra valve",
         1, 45, 40, "Approved", 120, "Billed", 120),
    ]
    for i, (cid, job, req, desc, hours, rate, materials, decision, approved, billing, billed) in enumerate(extras):
        r = 4 + i
        e[f"A{r}"], e[f"B{r}"], e[f"C{r}"], e[f"E{r}"] = cid, job, req, desc
        e[f"G{r}"], e[f"H{r}"], e[f"I{r}"], e[f"K{r}"] = hours, rate, materials, 0.20
        e[f"M{r}"], e[f"P{r}"] = decision, billing
        if approved is not None:
            e[f"N{r}"], e[f"O{r}"] = approved, req + timedelta(days=5)
        if billed is not None:
            e[f"R{r}"], e[f"S{r}"] = billed, req + timedelta(days=10)

    inv = wb["Invoice Tracker"]
    invoices = [  # number, client/job, invoice date, amount, paid to date
        ("SINV-1001", "SAMPLE - Kitchen leak repair", today - timedelta(days=20), 450, 450),
        ("SINV-1002", "SAMPLE - Office sink", today - timedelta(days=10), 380, 0),
        ("SINV-1003", "SAMPLE - Water heater swap", today - timedelta(days=125), 1000, 0),
        ("SINV-1004", "SAMPLE - Bathroom remodel (below target)", today - timedelta(days=45), 1200, 400),
    ]
    for i, (num, client, idate, amount, paid) in enumerate(invoices):
        r = 4 + i
        inv[f"A{r}"], inv[f"B{r}"], inv[f"C{r}"], inv[f"E{r}"], inv[f"F{r}"] = num, client, idate, amount, paid
    return wb
