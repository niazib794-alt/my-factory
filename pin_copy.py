"""GRIPCO pin copy: headings and discount callouts for Pinterest and social posts.

Rules:
- A discount callout needs a REAL earlier price entered by the owner. Without it, the pin says
  "Launch price" only. No invented "was" price.
- Pin text makes no income, speed, rank or guarantee claim, and never uses "free".
- Trades and niches come from the same lists the workbooks use.
"""
import re

try:
    from config import BRAND_NAME as BRAND  # one place for the brand name
except Exception:  # config missing (standalone copy): keep working
    BRAND = "Gripco"
BADGE = f"Instant Spreadsheet Download | {BRAND}"
BANNED = re.compile(r"\b(free|guarantee[sd]?|best|#1|in seconds|passive income|get rich|income|approved & paid|"
                    r"every solution)\b", re.I)

NICHES = {
    "job_costing": {
        "sub": "Know Your Real Profit on Every Job",
        "headline_a": "Stop Quoting Jobs You Lose Money On",  # trade term is filled in by headings()
        "headline_b": "Hidden Job Costs Eating Your Profit? See Them Before You Quote.",
        "pain": "underquoted jobs",
    },
    "extra_work": {
        "sub": "Get Paid for Every Extra Job You Do",
        "headline_a": "Stop Absorbing Extra Work Costs. Log, Approve, Bill.",
        "headline_b": "Clients Refusing Extra Charges? Keep a Written Record of Every Change.",
        "pain": "unbilled extra work",
    },
    "invoices": {
        "sub": "Know Who Owes You, and How Late",
        "headline_a": "Tired of Chasing Late Payments? See Every Overdue Invoice at a Glance.",
        "headline_b": "Cash Stuck in Unpaid Bills? Track Every Balance and Follow-Up in One Sheet.",
        "pain": "late payments",
    },
    "bundle": {
        "sub": "Job Costing, Extra Work and Invoices in One Workbook",
        "headline_a": "Run Your Trade Business From One Workbook",
        "headline_b": "Quotes, Extra Work and Payments, All in One Place.",
        "pain": "scattered job records",
    },
}

TRADE_PAIN = {  # title case, used inside headings
    "plumber": "Plumbing Jobs",
    "electrician": "Electrical Jobs",
    "hvac": "AC Service Calls",
    "handyman": "Handyman Jobs",
    "builder": "Remodel Phases",
    "painter": "Painting Jobs",
    "roofing": "Roof and Siding Jobs",
    "landscape": "Lawn Visits",
    "car_repair": "Repair Jobs",
    "other": "Service Jobs",
}
TRADE_LABEL = {
    "plumber": "Plumbers", "electrician": "Electricians", "hvac": "HVAC techs", "handyman": "Handymen",
    "builder": "Builders", "painter": "Painters", "roofing": "Roofers", "landscape": "Landscapers",
    "car_repair": "Mechanics", "other": "Trade businesses",
}


def headings(niche, trade):
    """Two pin headings for a niche and trade, plus the sub-heading."""
    n = NICHES[niche]
    who = TRADE_LABEL.get(trade, "Trade businesses")
    pain = TRADE_PAIN.get(trade, "Service Jobs")
    a = f"Stop Quoting {pain} You Lose Money On" if niche == "job_costing" else n["headline_a"]
    b = f"{who}: {n['headline_b']}"
    out = {"sub": n["sub"], "headline_a": a, "headline_b": b, "badge": BADGE}
    for k, v in out.items():
        if BANNED.search(v):
            raise ValueError(f"{k} contains a banned word: {v}")
    return out


def discount_callout(price_now, price_before=None, currency="$"):
    """Callout text for the pin, or None when no honest callout can be made."""
    if price_now is None or price_now <= 0:
        raise ValueError("price_now must be a positive number")
    if price_before is None:
        return f"LAUNCH PRICE {currency}{price_now:,.2f}"
    if price_before <= price_now:
        return f"LAUNCH PRICE {currency}{price_now:,.2f}"
    pct = round((price_before - price_now) / price_before * 100)
    return f"{pct}% OFF: {currency}{price_now:,.2f} (was {currency}{price_before:,.2f})"


def pin_text(niche, trade, price_now, price_before=None, currency="$"):
    h = headings(niche, trade)
    return {**h, "callout": discount_callout(price_now, price_before, currency)}
