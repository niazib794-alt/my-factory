"""Business Factory 5 - Pinterest poster (Gripco Command Center Edition).

1000 x 1500 high-contrast Navy + Gold + Red discount ribbon poster generator.
Drop-in replacement for poster.py with backward-compatible make_poster().
"""
import datetime
import io
import os
import re
import shutil
import subprocess
import tempfile

import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config
import sheets

W, H = 1000, 1500

NAVY_DEEP = (6, 20, 56)
NAVY_MID = (15, 52, 128)
NAVY_DARK = (12, 22, 42)
GOLD = (245, 196, 48)
GOLD_BRIGHT = (255, 217, 74)
GOLD_DARK = (176, 120, 14)
RED_BANNER = (196, 22, 34)
RED_DARK = (135, 10, 18)
WHITE = (255, 255, 255)
CREAM = (248, 246, 238)
SLATE = (71, 85, 105)

TRADE_ACCENTS = {
    "plumber": (14, 165, 233),
    "electrician": (59, 130, 246),
    "hvac": (13, 148, 136),
    "builder": (217, 119, 6),
    "car_repair": (220, 38, 38),
    "roofing": (153, 27, 27),
    "landscape": (22, 163, 74),
    "painter": (124, 58, 237),
    "handyman": (234, 88, 12),
    "other": (37, 99, 235),
}

HEADLINES = {
    "plumber": "STOP LOSING PROFIT ON EVERY JOB!",
    "electrician": "QUOTE FAST. BILL EXTRAS. GET PAID!",
    "hvac": "ZERO UNBILLED JOBS IN PEAK SEASON!",
    "builder": "CHANGE ORDERS APPROVED, NEVER MISSED!",
    "car_repair": "PARTS, LABOR & BAY TIME IN ONE SHEET!",
    "roofing": "STOP LOSING MARGIN ON ROOF JOBS!",
    "landscape": "TURN CREW HOURS INTO REAL PROFIT!",
    "painter": "ESTIMATE CLEAN. PROTECT EVERY COAT!",
    "handyman": "STOP UNDERPRICING SMALL REPAIR JOBS!",
    "other": "ONE SPREADSHEET. ZERO PROFIT LEAKS.",
}

TAGLINE = {
    "job_costing": "Job Costing • Extra Work Approvals • Invoices & Payments",
    "change_orders": "Extra Work Approvals • Change Orders • Billing",
    "receivables": "Invoices • Payments • Aging Tracker",
    "bundle": "Job Costing • Extra Work Approvals • Invoices & Payments",
}

BADGES = {
    "job_costing": [
        "Job Costing & Profit Per Job",
        "Missing Labor Rate & Margin Alerts",
        "7 Tabs • Locked & Unlocked • Excel & Sheets",
    ],
    "change_orders": [
        "Extra Work Approvals & Change Orders",
        "Approved, Still to Bill Tracking",
        "7 Tabs • Locked & Unlocked • Excel & Sheets",
    ],
    "receivables": [
        "Invoices, Payments & Aging (1-30 to 90+)",
        "Overdue Balance & Follow-Up Alerts",
        "7 Tabs • Locked & Unlocked • Excel & Sheets",
    ],
    "bundle": [
        "Job Costing & Profit Per Job",
        "Extra Work Approvals & Change Orders",
        "Invoices, Payments & Aging (1-30 to 90+)",
    ],
}

CTA = "GET IT NOW"
PLATFORM_LINE = "Works in Google Sheets & Excel"
SAMPLE_TAG = "SAMPLE"
FOOT_NOTE = "SAMPLE = sample rows, not real figures"

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
FONT_FILES = [
    os.path.join(HERE, "Inter-ExtraBold.otf"),
    os.path.join(FONT_DIR, "Inter-ExtraBold.otf"),
    os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"),
    "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
_FONTS = {}
_EMBEDDED = {}


def _embedded_font_bytes():
    if "data" not in _EMBEDDED:
        data = None
        try:
            import base64
            import font_inter
            data = base64.b64decode(font_inter.INTER_EXTRABOLD_B64)
        except Exception:
            data = None
        _EMBEDDED["data"] = data
    return _EMBEDDED["data"]


def font(size):
    if size not in _FONTS:
        chosen = None
        data = _embedded_font_bytes()
        if data:
            try:
                chosen = ImageFont.truetype(io.BytesIO(data), size)
            except Exception:
                chosen = None
        if chosen is None:
            for path in FONT_FILES:
                if os.path.exists(path):
                    try:
                        chosen = ImageFont.truetype(path, size)
                        break
                    except Exception:
                        continue
        if chosen is None:
            try:
                chosen = ImageFont.load_default(size=size)
            except TypeError:
                chosen = ImageFont.load_default()
        _FONTS[size] = chosen
    return _FONTS[size]


def fit_font(draw, text, max_w, start, minimum=22):
    size = start
    while size > minimum and draw.textlength(text, font=font(size)) > max_w:
        size -= 2
    return font(size)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _hex(h):
    h = str(h).lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(rgb):
    def f(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _text_on(rgb):
    return WHITE if _luminance(rgb) < 0.42 else NAVY_DARK


def _draw_gradient_bg(im, trade_accent):
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        r = int(NAVY_MID[0] * (1 - t) + NAVY_DEEP[0] * t)
        g = int(NAVY_MID[1] * (1 - t) + NAVY_DEEP[1] * t)
        b = int(NAVY_MID[2] * (1 - t) + NAVY_DEEP[2] * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # Subtle blueprint grid
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 64
    for x in range(0, W, step):
        gd.line([(x, 0), (x, H)], fill=(120, 175, 255, 24), width=1)
    for y in range(0, H, step):
        gd.line([(0, y), (W, y)], fill=(120, 175, 255, 24), width=1)

    # Soft accent glow behind mockups
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gld = ImageDraw.Draw(glow)
    gld.ellipse([80, 560, 920, 1140], fill=(trade_accent[0], trade_accent[1], trade_accent[2], 65))
    glow = glow.filter(ImageFilter.GaussianBlur(70))

    base = im.convert("RGBA")
    base = Image.alpha_composite(base, grid)
    base = Image.alpha_composite(base, glow)
    im.paste(base.convert("RGB"))


def _draw_ribbon(draw, y0, y1, text, fill=RED_BANNER, border=GOLD_BRIGHT):
    # Ribbon tails
    draw.polygon([(22, y0 + 14), (72, y0 + 14), (72, y1 + 10), (22, y1 + 10)], fill=RED_DARK)
    draw.polygon([(W - 22, y0 + 14), (W - 72, y0 + 14), (W - 72, y1 + 10), (W - 22, y1 + 10)], fill=RED_DARK)
    draw.polygon([(12, y0 + 24), (72, y0 + 24), (54, (y0 + y1) // 2 + 24), (72, y1 + 24), (12, y1 + 24)], fill=fill)
    draw.polygon([(W - 12, y0 + 24), (W - 72, y0 + 24), (W - 54, (y0 + y1) // 2 + 24), (W - 72, y1 + 24), (W - 12, y1 + 24)], fill=fill)

    draw.rounded_rectangle([56, y0, W - 56, y1], radius=14, fill=fill, outline=border, width=4)
    f = fit_font(draw, text, W - 160, 44, 26)
    tw = draw.textlength(text, font=f)
    draw.text(((W - tw) / 2, y0 + (y1 - y0 - f.size) / 2 - 3), text, font=f, fill=WHITE)


def _make_chart_png(accent_rgb):
    accent_hex = "#{:02x}{:02x}{:02x}".format(*accent_rgb)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.2, 2.2), dpi=160)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    rev = [8.5, 11.2, 10.4, 13.0, 12.6, 14.8]
    prof = [3.2, 4.8, 4.1, 5.9, 5.5, 6.9]
    x = range(len(months))
    ax1.bar([i - 0.18 for i in x], rev, width=0.35, color="#1E3A8A", label="Rev")
    ax1.bar([i + 0.18 for i in x], prof, width=0.35, color="#F5C430", label="Profit")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(months, fontsize=7)
    ax1.set_title("SAMPLE Profit Trend", fontsize=8, fontweight="bold", color=accent_hex)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=False, fontsize=6.5, loc="upper left")

    sizes = [54, 26, 20]
    ax2.pie(sizes, labels=["Paid", "Due", "Extra"], colors=["#16A34A", "#F5C430", accent_hex],
            textprops={"fontsize": 6.5}, startangle=90)
    ax2.set_title("SAMPLE Cash Mix", fontsize=8, fontweight="bold", color="#0F172A")
    fig.tight_layout(pad=0.6)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="#FFFFFF")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _screen(png_bytes, w, h, sample, tag_font, accent_rgb):
    canvas = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(canvas)
    if png_bytes:
        try:
            src = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            src.thumbnail((w - 16, h - 16))
            canvas.paste(src, ((w - src.width) // 2, (h - src.height) // 2))
        except Exception:
            png_bytes = None
    if not png_bytes:
        # Fallback rich dashboard preview with SAMPLE chart
        d.rectangle([0, 0, w, 46], fill=NAVY_DEEP)
        d.text((14, 12), "GRIPCO • DASHBOARD", font=font(20), fill=GOLD_BRIGHT)
        # 3 KPI cards
        cards = [("STILL TO BILL", "$620", accent_rgb), ("OVERDUE", "$2,100", RED_BANNER), ("TO CHECK", "2", GOLD_DARK)]
        cw = (w - 36) // 3
        for i, (lbl, val, col) in enumerate(cards):
            x0 = 12 + i * (cw + 6)
            d.rounded_rectangle([x0, 56, x0 + cw, 134], radius=8, fill=CREAM, outline=GOLD, width=2)
            d.text((x0 + 8, 63), lbl, font=font(13), fill=SLATE)
            d.text((x0 + 8, 86), val, font=font(26), fill=col)
        chart = Image.open(io.BytesIO(_make_chart_png(accent_rgb))).convert("RGB")
        chart.thumbnail((w - 20, h - 155))
        canvas.paste(chart, ((w - chart.width) // 2, 144))

    if sample:
        tw = d.textlength(SAMPLE_TAG, font=tag_font)
        box = [w - tw - 28, 8, w - 8, 8 + tag_font.size + 12]
        d.rounded_rectangle(box, radius=8, fill=GOLD_BRIGHT, outline=NAVY_DARK, width=2)
        d.text((box[0] + 10, box[1] + 4), SAMPLE_TAG, font=tag_font, fill=NAVY_DARK)
    return canvas


def add_sample_rows(xlsx_bytes, module, sheets_mod, rows=4, layout="laptop"):
    if module in ("job_costing", "bundle"):
        from openpyxl import load_workbook as _load
        _wb = _load(io.BytesIO(xlsx_bytes))
        _ws = _wb["Job Costing"]
        for _i, (_c, _q, _h, _r, _m, _st) in enumerate([
            ("SAMPLE Client A", 350, 3, 45, 40, "Won"),
            ("SAMPLE Client B", 900, 10, 55, 120, "Quoted"),
            ("SAMPLE Client C", 150, 1, 45, 15, "Lost"),
        ][:rows]):
            _ws[f"A{4 + _i}"] = f"S-{_i + 1:03d}"
            _ws[f"B{4 + _i}"], _ws[f"D{4 + _i}"], _ws[f"E{4 + _i}"], _ws[f"F{4 + _i}"] = _c, _q, _h, _r
            _ws[f"H{4 + _i}"], _ws[f"S{4 + _i}"] = _m, _st
        _out = io.BytesIO()
        _wb.save(_out)
        if module == "bundle":
            return _sample_invoice(_sample_extra(_out.getvalue(), rows), rows)
        return _out.getvalue()
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.properties import PageSetupProperties
    wb = load_workbook(io.BytesIO(xlsx_bytes))
    first = sheets_mod.PRODUCT_SHEETS[module][0]
    ws = wb[first]
    if module == "change_orders":
        return _sample_extra(xlsx_bytes, rows)
    if module == "receivables":
        return _sample_invoice(xlsx_bytes, rows)
    specs = sheets_mod.COLUMNS[first]
    shown_cols = min(len(specs), 8 if layout == "laptop" else 3)
    shown_rows = 3 + rows + 10 if layout == "laptop" else 3 + rows + 14
    ws.print_area = f"A1:{get_column_letter(shown_cols)}{shown_rows}"
    ws.page_margins.left = ws.page_margins.right = ws.page_margins.top = ws.page_margins.bottom = 0.2
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def render_workbook_screen(xlsx_bytes, marker="ENTER DATA", dpi=120):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe or not shutil.which("pdftoppm") or not shutil.which("pdftotext") or not shutil.which("pdfinfo"):
        return None
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, "book.xlsx")
        with open(src, "wb") as f:
            f.write(xlsx_bytes)
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                       timeout=180, capture_output=True)
        pdf = os.path.join(tmp, "book.pdf")
        if not os.path.exists(pdf):
            return None
        info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        page = None
        for p in range(1, pages + 1):
            txt = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), pdf, "-"],
                                 capture_output=True, text=True).stdout
            if marker in txt:
                page = p
                break
        if page is None:
            return None
        prefix = os.path.join(tmp, "page")
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), pdf, prefix],
                       timeout=120, capture_output=True)
        pngs = sorted(f for f in os.listdir(tmp) if f.startswith("page") and f.endswith(".png"))
        if not pngs:
            return None
        im = Image.open(os.path.join(tmp, pngs[0])).convert("RGB")
        out = io.BytesIO()
        im.save(out, "PNG")
        return out.getvalue()
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def table_preview(module, layout):
    tab = sheets.PRODUCT_SHEETS[module][0]
    headers = [s[0] for s in sheets.COLUMNS[tab]]
    laptop = layout == "laptop"
    cols = headers[:7] if laptop else headers[:3]
    w, h = (1200, 620) if laptop else (520, 960)
    im = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 54], fill=NAVY_DEEP)
    d.text((18, 12), f"{tab.upper()} • SAMPLE PREVIEW", font=font(24), fill=GOLD_BRIGHT)
    step = (w - 24) / max(len(cols), 1)
    for i, text in enumerate(cols):
        x0 = 12 + i * step
        d.rectangle([x0, 66, x0 + step, 134], fill=NAVY_MID, outline=GOLD)
        d.text((x0 + 8, 86), str(text)[:14], font=font(18), fill=WHITE)
    for r in range(4):
        y0 = 134 + r * 68
        for i in range(len(cols)):
            x0 = 12 + i * step
            d.rectangle([x0, y0, x0 + step, y0 + 68], fill=(255, 246, 204) if i == 0 else CREAM, outline=(203, 213, 225))
            val = f"SAMPLE {r + 1}" if i == 0 else "SAMPLE"
            d.text((x0 + 8, y0 + 20), val, font=font(18), fill=NAVY_DARK)
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def screen_or_table(xlsx_bytes, module, layout):
    return render_workbook_screen(xlsx_bytes) or table_preview(module, layout)


def make_poster(trade_key, module, trade_label, brand, primary, accent, laptop_png, phone_png,
                laptop_sample=True, phone_sample=True, headline=None, tagline=None, badges=None,
                cta=None, callout=None):
    """Compose the 1000 x 1500 high-profile poster. Returns (PNG bytes, status text)."""
    trade_accent = TRADE_ACCENTS.get(trade_key, _hex(accent) if accent else (59, 130, 246))
    im = Image.new("RGB", (W, H), NAVY_DEEP)
    _draw_gradient_bg(im, trade_accent)
    d = ImageDraw.Draw(im)

    # 1. Top Red Discount Ribbon
    ribbon_text = callout or "50% OFF TODAY • LIMITED LAUNCH OFFER"
    _draw_ribbon(d, 38, 128, ribbon_text)

    # 2. Brand Header + Trade Badge
    brand_name = (brand or config.BRAND_NAME).rstrip(".").upper()
    bf = fit_font(d, brand_name, 520, 74, 42)
    d.text((64, 152), brand_name, font=bf, fill=GOLD_BRIGHT)

    badge_txt = f"FOR {(trade_label or trade_key).upper()}"
    tbf = fit_font(d, badge_txt, 330, 28, 18)
    bw = d.textlength(badge_txt, font=tbf) + 44
    d.rounded_rectangle([W - 64 - bw, 166, W - 64, 224], radius=16, fill=trade_accent, outline=GOLD_BRIGHT, width=3)
    d.text((W - 64 - bw + 22, 181), badge_txt, font=tbf, fill=WHITE)

    # 3. Pain-First Headline
    head_text = (headline or HEADLINES.get(trade_key, HEADLINES["other"])).upper()
    size = 76
    while True:
        hf = font(size)
        lines = wrap(d, head_text, hf, W - 120)
        if len(lines) * (size + 8) <= 230 or size <= 44:
            break
        size -= 4
    y = 248
    for idx, line in enumerate(lines[:3]):
        col = GOLD_BRIGHT if idx == 1 else WHITE
        tw = d.textlength(line, font=hf)
        d.text(((W - tw) / 2, y), line, font=hf, fill=col)
        y += size + 8

    # 4. Tagline Pill
    tag_text = tagline or TAGLINE.get(module, TAGLINE["bundle"])
    tf = fit_font(d, tag_text, W - 160, 30, 20)
    pill_w = d.textlength(tag_text, font=tf) + 56
    py0 = min(y + 10, 512)
    d.rounded_rectangle([(W - pill_w) / 2, py0, (W + pill_w) / 2, py0 + 56], radius=28, fill=GOLD_BRIGHT, outline=WHITE, width=2)
    d.text(((W - pill_w) / 2 + 28, py0 + 13), tag_text, font=tf, fill=NAVY_DARK)

    # 5. Laptop + Phone Mockup Frame
    d.rounded_rectangle([42, 595, 706, 972], radius=24, fill=(15, 23, 42), outline=GOLD, width=4)
    im.paste(_screen(laptop_png, 632, 344, laptop_sample, font(20), trade_accent), (58, 611))
    d.rounded_rectangle([18, 974, 730, 998], radius=10, fill=(148, 163, 184))

    d.rounded_rectangle([736, 615, 958, 1110], radius=36, fill=(15, 23, 42), outline=GOLD_BRIGHT, width=4)
    im.paste(_screen(phone_png, 194, 467, phone_sample, font(18), trade_accent), (750, 629))

    # 6. 3 Gold Checkmark Bullets
    fy = 1038
    for text in (badges or BADGES.get(module, BADGES["bundle"]))[:3]:
        d.ellipse([64, fy, 122, fy + 58], fill=GOLD_BRIGHT)
        d.line([(80, fy + 30), (92, fy + 42), (109, fy + 19)], fill=NAVY_DARK, width=6)
        bf_txt = fit_font(d, text, 600, 31, 21)
        d.text((138, fy + 12), text, font=bf_txt, fill=WHITE)
        fy += 74

    # 7. Gold CTA Button
    cta_text = f"{(cta or CTA).upper()}  →  {PLATFORM_LINE}"
    cf = fit_font(d, cta_text, W - 160, 38, 24)
    cy0, cy1 = 1288, 1384
    d.rounded_rectangle([60, cy0, W - 60, cy1], radius=34, fill=GOLD_BRIGHT, outline=WHITE, width=3)
    cw = d.textlength(cta_text, font=cf)
    d.text(((W - cw) / 2, cy0 + (cy1 - cy0 - cf.size) / 2 - 4), cta_text, font=cf, fill=NAVY_DARK)

    # Footer
    d.text((64, 1418), f"Gripco • For {trade_label}", font=font(24), fill=CREAM)
    if laptop_sample or phone_sample:
        nf = font(21)
        d.text((W - 64 - d.textlength(FOOT_NOTE, font=nf), 1421), FOOT_NOTE, font=nf, fill=GOLD_BRIGHT)

    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    status = ("laptop: SAMPLE preview" if laptop_sample else "laptop: uploaded") + "; " + \
             ("phone: SAMPLE preview" if phone_sample else "phone: uploaded screenshot")
    return out.getvalue(), status


def _sample_extra(xlsx_bytes, rows=4):
    import datetime as _dt
    from openpyxl import load_workbook as _load
    wb = _load(io.BytesIO(xlsx_bytes))
    ws = wb["Extra Work Log"]
    data = [
        ("SAMPLE Client A", 2, 45, 100, 0.2, "Approved", 228, "Partly billed", 100),
        ("SAMPLE Client B", 1, 60, 50, 0.1, "Waiting for client", None, "Not billed", None),
        ("SAMPLE Client C", 3, 45, 30, 0.2, "Rejected", None, "Not billed", None),
    ][:rows]
    for i, (client, hrs, rate, mat, mk, dec, appr, bill, billed) in enumerate(data):
        r = 4 + i
        ws[f"A{r}"], ws[f"B{r}"], ws[f"C{r}"] = f"S-{i + 1:03d}", client, _dt.date.today()
        ws[f"G{r}"], ws[f"H{r}"], ws[f"I{r}"], ws[f"K{r}"] = hrs, rate, mat, mk
        ws[f"M{r}"], ws[f"N{r}"], ws[f"P{r}"], ws[f"R{r}"] = dec, appr, bill, billed
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _sample_invoice(xlsx_bytes, rows=4):
    import datetime as _dt
    from openpyxl import load_workbook as _load
    wb = _load(io.BytesIO(xlsx_bytes))
    ws = wb["Invoice Tracker"]
    today = _dt.date.today()
    data = [
        ("SAMPLE 1001", "SAMPLE Client A", today - _dt.timedelta(days=75), None, 1000, 400),
        ("SAMPLE 1002", "SAMPLE Client B", today - _dt.timedelta(days=5), today + _dt.timedelta(days=25), 600, 0),
        ("SAMPLE 1003", "SAMPLE Client C", today - _dt.timedelta(days=10), None, 500, 500),
    ][:rows]
    for i, (num, client, inv_date, due, amount, paid) in enumerate(data):
        r = 4 + i
        ws[f"A{r}"], ws[f"B{r}"], ws[f"C{r}"], ws[f"D{r}"] = num, client, inv_date, due
        ws[f"E{r}"], ws[f"F{r}"] = amount, paid
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
