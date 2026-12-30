"""GRIPCO professional Pinterest pin (1000 x 1500). Copy comes from pin_copy.py (vetted); the brand comes from
config.py; trade names and colours come from sheets.py; screens come from the workbook (poster.screen_or_table).
No discount text unless the owner entered a real earlier price. No claims beyond the product's own features."""
import io
from PIL import Image, ImageChops, ImageDraw
import config
import pin_copy as P
import poster
import sheets

W, H = 1000, 1500
MARGIN = 60
NAVY_TOP = (11, 31, 68)     # #0B1F44
NAVY_BOTTOM = (30, 58, 138)  # #1E3A8A
GOLD = (212, 175, 55)        # #D4AF37
CREAM = (251, 247, 234)      # #FBF7EA
WHITE = (255, 255, 255)
INK = (15, 23, 42)
DEVICE = (30, 41, 59)

PRODUCT_NICHE = {"job_costing": "job_costing", "change_orders": "extra_work", "receivables": "invoices", "bundle": "bundle"}
PRODUCT_MODULE = {"job_costing": "job_costing", "change_orders": "change_orders", "receivables": "receivables", "bundle": "bundle"}
PRODUCT_NAME = {"job_costing": "Job Costing", "change_orders": "Extra Work Approvals",
                "receivables": "Invoice & Payments", "bundle": "All-in-One Bundle"}
# Bullets describe real features only (checked against the tabs in each product).
PRODUCT_BULLETS = {
    "job_costing": ["Labour, materials and overhead per job",
                    "Profit and margin for every job",
                    "Flags missing labour rates before you trust the profit"],
    "change_orders": ["Log each extra-work request and the client's decision",
                      "Approved amounts and what is still to bill",
                      "Billing status and a row check on every request"],
    "receivables": ["Invoice balance, days past due and aging",
                    "Overdue invoices and follow-up dates in one place",
                    "Customer statement with paid and balance totals"],
    "bundle": ["Job costing, extra work and invoices in one workbook",
               "Profit with approved extra work included",
               "Dashboard that shows what needs your attention first"],
}


def _gradient():
    img = Image.new("RGB", (W, H), NAVY_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(NAVY_TOP[i] * (1 - t) + NAVY_BOTTOM[i] * t) for i in range(3)))
    return img


def _fit_text(draw, text, max_w, start, minimum, max_lines):
    """Largest size (down to minimum) where the text wraps to at most max_lines. Returns (font, lines, size)."""
    size = start
    while True:
        f = poster.font(size)
        lines = poster.wrap(draw, text, f, max_w)
        orphan = len(lines) > 1 and len(lines[-1].split()) == 1  # never leave one word alone on the last line
        if (len(lines) <= max_lines and not orphan) or size <= minimum:
            return f, lines, size
        size -= 2


def _screen(png_bytes, box):
    """Paste a screen picture fitted inside box (x0, y0, x1, y1), keeping its shape."""
    x0, y0, x1, y1 = box
    if png_bytes:
        img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        # crop the empty white space around the table, so the table fills the device frame
        diff = ImageChops.difference(img, Image.new("RGB", img.size, WHITE)).convert("L")
        bbox = diff.point(lambda v: 255 if v > 24 else 0).getbbox()
        if bbox:
            img = img.crop(bbox)
    else:
        img = Image.new("RGB", (4, 3), WHITE)
    img.thumbnail((x1 - x0, y1 - y0))
    return img, (x0 + (x1 - x0 - img.width) // 2, y0 + (y1 - y0 - img.height) // 2)


def build_pin(product, trade_key="plumber", price_now=None, price_before=None, laptop_png=None, phone_png=None,
              headline_variant="a"):
    """Return (png_bytes, plan). The plan lists every text box so the layout can be checked."""
    if product not in PRODUCT_NICHE:
        raise ValueError(f"unknown product: {product}")
    trade = sheets.TRADES.get(trade_key, sheets.TRADES["other"])
    copy = P.headings(PRODUCT_NICHE[product], trade_key)
    headline = copy["headline_a"] if headline_variant == "a" else copy["headline_b"]
    callout = P.discount_callout(price_now, price_before) if price_now else None
    img = _gradient()
    d = ImageDraw.Draw(img)
    plan = []

    def text(name, x, y, s, font, fill, anchor="la"):
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)
        bb = d.textbbox((x, y), s, font=font, anchor=anchor)
        plan.append((name, bb, s))
        return bb

    # top row: brand (left) and the trade pill (right)
    text("brand", MARGIN, 52, config.BRAND_NAME.upper(), poster.font(56), GOLD)
    pill_text = f"FOR {trade['label'].upper()}"
    pf, pl, _ = _fit_text(d, pill_text, 420, 30, 20, 1)
    pill_w = min(440, d.textbbox((0, 0), pill_text, font=pf)[2] + 56)
    pill = (W - MARGIN - pill_w, 58, W - MARGIN, 112)
    d.rounded_rectangle(pill, radius=27, fill=tuple(int(trade["primary"][i:i + 2], 16) for i in (0, 2, 4)), outline=GOLD, width=2)
    text("trade", pill[0] + 28, 66, pill_text, pf, WHITE)

    # sub-heading and headline
    sf, sl, _ = _fit_text(d, copy["sub"], W - 2 * MARGIN, 40, 28, 2)
    y = 150
    for line in sl:
        bb = text("sub", MARGIN, y, line, sf, CREAM)
        y = bb[3] + 6
    hf, hl, _ = _fit_text(d, headline, W - 2 * MARGIN, 72, 52, 3)
    y += 22
    for line in hl:
        bb = text("headline", MARGIN, y, line, hf, WHITE)
        y = bb[3] + 8
    head_bottom = y

    # device mockup: laptop (left) and phone (right), gold edges
    top = head_bottom + 36
    bottom = min(top + 440, 1010)
    lap = (MARGIN, top, 610, bottom)
    d.rounded_rectangle((lap[0], lap[1], lap[2], lap[3]), radius=22, fill=DEVICE, outline=GOLD, width=3)
    screen_l, pos_l = _screen(laptop_png, (lap[0] + 18, lap[1] + 18, lap[2] - 18, lap[3] - 18))
    img.paste(screen_l, pos_l)
    ph = (650, top, W - MARGIN, bottom)
    d.rounded_rectangle((ph[0], ph[1], ph[2], ph[3]), radius=30, fill=DEVICE, outline=GOLD, width=3)
    screen_p, pos_p = _screen(phone_png, (ph[0] + 14, ph[1] + 14, ph[2] - 14, ph[3] - 14))
    img.paste(screen_p, pos_p)
    plan.append(("laptop", lap, "screen"))
    plan.append(("phone", ph, "screen"))
    y = bottom + 28

    # real discount line only when a real earlier price was entered
    if callout:
        cf, cl, _ = _fit_text(d, callout, W - 2 * MARGIN - 80, 38, 26, 1)
        cw = d.textbbox((0, 0), callout, font=cf)[2] + 60
        box = ((W - cw) // 2, y, (W + cw) // 2, y + 66)
        d.rounded_rectangle(box, radius=33, fill=GOLD)
        bb = d.textbbox((0, 0), callout, font=cf)
        d.text(((W - (bb[2] - bb[0])) / 2, y + 12), callout, font=cf, fill=INK)
        plan.append(("callout", box, callout))
        y = box[3] + 22

    # three real features
    bf = poster.font(32)
    for item in PRODUCT_BULLETS[product]:
        lines = poster.wrap(d, item, bf, W - 2 * MARGIN - 56)
        d.ellipse((MARGIN, y + 12, MARGIN + 20, y + 32), fill=GOLD)
        for i, line in enumerate(lines):
            bb = text("bullet", MARGIN + 44, y + i * 40, line, bf, WHITE)
        y += len(lines) * 40 + 18

    # call-to-action and footer
    cta_top = max(y + 16, 1262)
    cta = copy["badge"]
    af, al, _ = _fit_text(d, cta, W - 2 * MARGIN - 60, 42, 30, 1)
    cta_box = (MARGIN, cta_top, W - MARGIN, cta_top + 104)
    d.rounded_rectangle(cta_box, radius=26, fill=GOLD)
    bb = d.textbbox((0, 0), cta, font=af)
    d.text(((W - (bb[2] - bb[0])) / 2, cta_top + 28), cta, font=af, fill=INK)
    plan.append(("cta", cta_box, cta))
    foot = f"{PRODUCT_NAME[product]}  •  Works in Google Sheets & Excel  •  Sample figures shown"
    ff, fl, _ = _fit_text(d, foot, W - 2 * MARGIN, 26, 20, 1)
    fb = d.textbbox((0, 0), foot, font=ff)
    text("footer", (W - (fb[2] - fb[0])) // 2, 1438, foot, ff, CREAM)

    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue(), plan


def pinterest_copy(product, trade_key="plumber"):
    """Title (max 100 characters) and description (max 500 characters) for the pin, from the same vetted copy."""
    trade = sheets.TRADES.get(trade_key, sheets.TRADES["other"])
    copy = P.headings(PRODUCT_NICHE[product], trade_key)
    title = f"{trade['label']}: {PRODUCT_NAME[product]} spreadsheet | {config.BRAND_NAME}"[:100]
    desc = (f"{copy['sub']}. {copy['headline_a']} "
            + " ".join(f"{b}." for b in PRODUCT_BULLETS[product])
            + f" Instant download for Google Sheets and Excel. Sample figures shown.")
    return title, desc[:500]
