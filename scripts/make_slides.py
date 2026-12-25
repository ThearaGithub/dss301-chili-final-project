"""Build the Stage 1 slide deck (16:9, dark theme, logos on every slide).

Run from the project folder with python-pptx available:
    python scripts/make_slides.py

Reads assets/logos/*.png and outputs/*.png; writes DSS301_Stage1_Slides.pptx.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs"
LOGOS = BASE / "assets" / "logos"
DECK = BASE / "DSS301_Stage1_Slides.pptx"
REPO = "github.com/ThearaGithub/dss301-chili-final-project"

# theme (matches the midterm deck family)
BG = RGBColor(0x0F, 0x1D, 0x2E)
CARD = RGBColor(0x16, 0x2A, 0x3F)
CARD2 = RGBColor(0x1B, 0x32, 0x4A)
BORDER = RGBColor(0x2A, 0x46, 0x60)
TEXT = RGBColor(0xF2, 0xF5, 0xF8)
MUTED = RGBColor(0x9F, 0xB3, 0xC8)
ORANGE = RGBColor(0xE8, 0xA3, 0x3D)
TEAL = RGBColor(0x4F, 0xB3, 0xA5)
RED = RGBColor(0xE0, 0x6C, 0x5A)
BLUE = RGBColor(0x6C, 0xB2, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

LOGO_FILES = [LOGOS / "logo_university.png", LOGOS / "logo_faculty.png", LOGOS / "logo_dse.png"]
TOTAL_SLIDES = 14


# --------------------------------------------------------------------------- primitives
def bg(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG


def txt(slide, x, y, w, h, text="", size=14, color=TEXT, bold=False, italic=False,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, space_after=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = text.split("\n") if isinstance(text, str) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return box


def paras(slide, x, y, w, h, items, align=PP_ALIGN.LEFT):
    """items: list of dicts {runs: [(text, {size,bold,color,italic})], space_after, size, color}."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = item.get("align", align)
        p.space_after = Pt(item.get("space_after", 5))
        p.line_spacing = item.get("spacing", 1.02)
        p.level = item.get("level", 0)
        runs = item["runs"] if "runs" in item else [(item["text"], {})]
        for text, fmt in runs:
            r = p.add_run()
            r.text = text
            r.font.name = FONT
            r.font.size = Pt(fmt.get("size", item.get("size", 12)))
            r.font.bold = fmt.get("bold", item.get("bold", False))
            r.font.italic = fmt.get("italic", False)
            r.font.color.rgb = fmt.get("color", item.get("color", TEXT))
    return box


def card(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.05, width=0.75):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line
    shp.line.width = Pt(width)
    shp.shadow.inherit = False
    try:
        shp.adjustments[0] = radius
    except Exception:
        pass
    return shp


def bar(slide, x, y, w, h, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def pic_fit(slide, path, x, y, w, h, align="center"):
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2
    if align == "left":
        px = x
    return slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


def chart_card(slide, path, x, y, w, h, pad=0.12):
    card(slide, x, y, w, h, fill=WHITE, line=WHITE, radius=0.035)
    return pic_fit(slide, path, x + pad, y + pad, w - 2 * pad, h - 2 * pad)


# The visible mark fills only part of each logo canvas (RUPP 69%, Faculty 79%, DSE 100%).
# Scale each image by its fill ratio so the three marks look the same height.
LOGO_FILL = [0.688, 0.79, 1.0]


def logo_widths(visual_h, gap):
    widths = []
    for p, fill in zip(LOGO_FILES, LOGO_FILL):
        iw, ih = Image.open(p).size
        widths.append((visual_h / fill) * iw / ih)
    return sum(widths) + gap * (len(widths) - 1), widths


def logo_row(slide, x, y, height, gap=0.08, with_captions=False):
    """Draw the three logos with equal visible height. (x, y) is the top-left of the visual band."""
    cy = y + height / 2
    _, widths = logo_widths(height, gap)
    cx = x
    for p, fill, pw in zip(LOGO_FILES, LOGO_FILL, widths):
        ph = height / fill
        slide.shapes.add_picture(str(p), Inches(cx), Inches(cy - ph / 2), width=Inches(pw), height=Inches(ph))
        cx += pw + gap


def footer(slide, number):
    bar(slide, 0.62, 7.02, 10.9, 0.012, BORDER)
    txt(slide, 0.62, 7.11, 7.5, 0.25, "DSS301 / DSSA301 · Group 5 · Stage 1 · Young fruit count at 60 DAT · 25 Dec 2026",
        size=8.5, color=MUTED)
    txt(slide, 11.05, 7.11, 0.55, 0.25, f"{number:02d}", size=9, color=MUTED, align=PP_ALIGN.RIGHT)
    logo_row(slide, 11.72, 7.07, 0.30, gap=0.07)


def header(slide, number, kicker, title, title_size=25):
    bg(slide)
    txt(slide, 0.62, 0.36, 11.0, 0.3, kicker.upper(), size=9.5, color=ORANGE, bold=True)
    txt(slide, 0.62, 0.66, 12.1, 0.75, title, size=title_size, color=TEXT, bold=True)
    bar(slide, 0.62, 1.36, 1.05, 0.045, ORANGE)
    footer(slide, number)


def table(slide, rows, x, y, col_widths, row_h=0.34, header_h=0.38, size=10.5,
          header_fill=RGBColor(0x1F, 0x4A, 0x55), header_color=TEXT,
          row_fills=(CARD, CARD2), align=None, bold_col0=False, highlight_rows=()):
    nrows, ncols = len(rows), len(rows[0])
    width = sum(col_widths)
    shape = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(width),
                                   Inches(header_h + row_h * (nrows - 1)))
    tbl = shape.table
    tbl.first_row = True
    tbl.horz_banding = False
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    tbl.rows[0].height = Inches(header_h)
    for i in range(1, nrows):
        tbl.rows[i].height = Inches(row_h)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = header_fill
            elif i in highlight_rows:
                cell.fill.fore_color.rgb = RGBColor(0x33, 0x2D, 0x1F)
            else:
                cell.fill.fore_color.rgb = row_fills[(i - 1) % 2]
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = (align[j] if align else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER))
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(size if i > 0 else size - 0.5)
            r.font.bold = (i == 0) or (j == 0 and bold_col0) or (i in highlight_rows)
            r.font.color.rgb = header_color if i == 0 else (ORANGE if i in highlight_rows else TEXT)
    return shape


def bullets(items, size=12, color=TEXT, bullet_color=None):
    out = []
    for it in items:
        if isinstance(it, tuple):  # (bold lead, rest)
            out.append({"runs": [("• ", {"color": bullet_color or ORANGE}),
                                 (it[0], {"bold": True, "color": TEXT}),
                                 (it[1], {"color": color})], "size": size, "space_after": 6})
        else:
            out.append({"runs": [("• ", {"color": bullet_color or ORANGE}), (it, {"color": color})],
                        "size": size, "space_after": 6})
    return out


# --------------------------------------------------------------------------- slides
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

# ============================================================== 1 TITLE
s = prs.slides.add_slide(blank)
bg(s)
bar(s, 0, 0, 13.333, 0.09, ORANGE)
txt(s, 0.75, 0.62, 6.3, 0.3, "DSS301 / DSSA301 · FINAL PROJECT · STAGE 1 · 25 DEC 2026", size=10.5, color=ORANGE, bold=True)
txt(s, 0.75, 1.05, 6.5, 1.65, "Young chili fruit count at 60 DAT", size=39, color=TEXT, bold=True, spacing=0.95)
txt(s, 0.75, 2.78, 6.35, 0.8,
    "A 15-day-ahead prediction from early plant and weather data\nRed Sky 86 F1 · 67 blocks · Damnak Trayoeng, Pursat",
    size=15, color=MUTED, spacing=1.15)
bar(s, 0.75, 3.83, 1.55, 0.045, TEAL)
txt(s, 0.75, 4.05, 4.0, 0.28, "GROUP 5", size=10, color=TEAL, bold=True)
txt(s, 0.75, 4.38, 6.3, 0.4, "Khon Sotheara · Khann Udomvirak · Chea Sela · Cheang Youpheng", size=14.5, color=TEXT)
txt(s, 0.75, 4.95, 4.0, 0.3, "25 December 2026", size=11.5, color=MUTED)
logo_row(s, 0.75, 5.55, 0.78, gap=0.18)
txt(s, 0.75, 6.56, 6.3, 0.3, "Royal University of Phnom Penh · Faculty of Engineering · Data Science and Engineering",
    size=8.5, color=MUTED)

card(s, 7.45, 1.05, 5.25, 5.55, fill=CARD, line=BORDER, radius=0.04)
pic_fit(s, OUT / "site_satellite_map.png", 7.65, 1.25, 4.85, 4.85)
txt(s, 7.65, 6.16, 4.85, 0.35,
    "Lecturer's farm pin · 12.140874° N, 104.0848521° E\nEsri World Imagery, zoom 17 · downloaded 25 Dec 2026",
    size=8.5, color=MUTED, spacing=1.1)

# ============================================================== 2 OBJECTIVE
s = prs.slides.add_slide(blank)
header(s, 2, "The task", "Predict young fruit count 15 days early")
txt(s, 0.62, 1.5, 12.1, 0.35,
    "Use plant growth and weather known by 45 DAT to predict mean young fruits per plant at 60 DAT.",
    size=13.5, color=MUTED)

card_x = [0.62, 4.75, 8.88]
cw = 3.83
labels = [("INPUT · 0–45 DAT", TEAL), ("TARGET · 60 DAT", ORANGE), ("RULE OF THE TASK", BLUE)]
for x, (lab, col) in zip(card_x, labels):
    card(s, x, 2.0, cw, 3.55, fill=CARD, line=BORDER)
    bar(s, x, 2.0, cw, 0.07, col)
    txt(s, x + 0.22, 2.22, cw - 0.44, 0.28, lab, size=10, color=col, bold=True)

paras(s, card_x[0] + 0.22, 2.68, cw - 0.44, 2.7, bullets([
    ("7 DAT: ", "survival rate (%)"),
    ("30 DAT: ", "vigor, height, canopy, branches"),
    ("45 DAT: ", "flowers per plant"),
    ("0–45 DAT: ", "cumulative GDD, rainfall, mean RH"),
], size=12.5), )

paras(s, card_x[1] + 0.22, 2.68, cw - 0.44, 2.7, bullets([
    ("Mean young fruits per plant", " from 20 sampled plants"),
    "67 eligible blocks · all 20 plant counts present",
    "Range 6.65–50.65 · mean 20.61 fruits/plant",
    "Measured at 60 DAT — the value we predict",
], size=12.5, bullet_color=ORANGE))

paras(s, card_x[2] + 0.22, 2.68, cw - 0.44, 2.7, bullets([
    "15-day-ahead block-level regression",
    "block_id, zone, planting date = metadata only, never predictors",
    "Stage 1 = early fruit count, not harvest yield",
], size=12.5, bullet_color=BLUE))

card(s, 0.62, 5.82, 12.09, 0.92, fill=CARD2, line=BORDER)
txt(s, 0.9, 6.1, 11.6, 0.4,
    "DELIVERABLES   Cleaned CSV  ·  Data dictionary  ·  Python notebook  ·  Model evaluation & predictions  ·  Progress log",
    size=11.5, color=TEXT)

# ============================================================== 3 SITE & DATA
s = prs.slides.add_slide(blank)
header(s, 3, "Data and site", "One real farm, one reference pin")
card(s, 0.62, 1.6, 4.78, 4.78, fill=CARD, line=BORDER)
pic_fit(s, OUT / "site_satellite_map.png", 0.78, 1.76, 4.46, 4.46)
txt(s, 0.62, 6.48, 4.78, 0.3, "12.140874° N, 104.0848521° E · Esri World Imagery", size=8.5, color=MUTED)

rx, rw = 5.72, 6.99
cards = [
    ("PLANT DATA — REAL RECORDS", TEAL, [
        "Red Sky 86 F1 QA/QC workbook, sheet D1 (rows 7–129)",
        "67 candidate blocks with a complete 60 DAT target · zones 3–10",
        "Planting dates 4 Jul – 17 Oct 2026",
    ]),
    ("WEATHER — DAILY REANALYSIS", BLUE, [
        "Open-Meteo Historical Weather API at the farm pin",
        "Nearest grid point 12.196836° N, 104.095406° E · 127 m",
        "46 days per block (0–45 DAT) · GDD base 10 °C, no upper cap",
    ]),
    ("A01 CHECK AGAINST THE BRIEF", ORANGE, [
        "Survival 90% · height 31.01 cm · flowers 1.25/plant",
        "Target 36.8 fruits/plant = 736 ÷ 20 — matches the brief",
    ]),
]
ys = [1.6, 3.3, 5.0]
hs = [1.5, 1.5, 1.38]
for y, h, (lab, col, items) in zip(ys, hs, cards):
    card(s, rx, y, rw, h, fill=CARD, line=BORDER)
    bar(s, rx, y, 0.07, h, col)
    txt(s, rx + 0.25, y + 0.16, rw - 0.45, 0.25, lab, size=9.5, color=col, bold=True)
    paras(s, rx + 0.25, y + 0.52, rw - 0.45, h - 0.6,
          bullets(items, size=11.5, bullet_color=col), )
txt(s, 5.9, 6.52, 6.8, 0.3, "Weather is gridded reanalysis — not an on-farm sensor.", size=10.5, color=ORANGE, italic=True)

# ============================================================== 4 STEPS 1-3
s = prs.slides.add_slide(blank)
header(s, 4, "Steps 1–3 · prepare the dataset", "123 raw rows become 67 clean blocks")
flow = [
    ("1 · RAW DATA ROWS", "123", "rows 7–129 in the sheet", TEAL),
    ("2 · WITH BLOCK ID", "113", "10 spacer rows had no ID", BLUE),
    ("3 · COMPLETE TARGET", "67", "20/20 fruit counts present", ORANGE),
    ("4 · CLEAN TABLE", "67 × 14", "9 features + target + metadata", TEAL),
]
fx = [0.62, 3.62, 6.62, 9.62]
fw = 2.69
for x, (lab, big, small, col) in zip(fx, flow):
    card(s, x, 1.62, fw, 1.5, fill=CARD, line=BORDER)
    txt(s, x + 0.18, 1.76, fw - 0.36, 0.24, lab, size=8.5, color=col, bold=True)
    txt(s, x + 0.18, 2.04, fw - 0.36, 0.55, big, size=27, color=TEXT, bold=True)
    txt(s, x + 0.18, 2.68, fw - 0.36, 0.3, small, size=9.5, color=MUTED)
for x in (3.32, 6.32, 9.32):
    txt(s, x - 0.03, 2.14, 0.3, 0.4, "›", size=24, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

card(s, 0.62, 3.42, 5.95, 2.72, fill=CARD, line=BORDER)
txt(s, 0.88, 3.62, 5.4, 0.26, "CHECKS PASSED", size=9.5, color=TEAL, bold=True)
paras(s, 0.88, 4.0, 5.45, 2.0, bullets([
    "67 unique block IDs · 0 duplicate IDs",
    "0 missing values in the final table",
    "46 / 46 weather days for every block",
    "0 planting-date mismatches; A01 matches all 4 brief values",
], size=12, bullet_color=TEAL))

card(s, 6.78, 3.42, 5.93, 2.72, fill=CARD, line=BORDER)
txt(s, 7.04, 3.62, 5.4, 0.26, "DECISIONS AND LIMITS", size=9.5, color=ORANGE, bold=True)
paras(s, 7.04, 4.0, 5.45, 2.0, bullets([
    "Survival = N / (N + O); column F is not the planted count",
    "Exclude 10 spacer rows and the B11* row",
    "Target only when all 20 plant counts exist — no imputation",
    "49 other block-ID rows have no complete 60 DAT target",
], size=12, bullet_color=ORANGE))
txt(s, 0.62, 6.38, 12.1, 0.3,
    "Data at 3 levels: raw sheet → block means of 20 plants → weather joined by planting date (0–45 DAT).",
    size=10, color=MUTED, italic=True)

# ============================================================== 5 STEP 4 DISTRIBUTIONS
s = prs.slides.add_slide(blank)
header(s, 5, "Step 4 · explore the data", "What the data look like")
chart_card(s, OUT / "fig_feature_distributions.png", 0.62, 1.62, 8.38, 3.62, pad=0.1)
card(s, 9.18, 1.62, 3.53, 3.62, fill=CARD, line=BORDER)
txt(s, 9.4, 1.78, 3.1, 0.26, "AT A GLANCE", size=9.5, color=ORANGE, bold=True)
paras(s, 9.4, 2.15, 3.12, 3.0, bullets([
    "67 rows · 0 missing · 0 duplicate IDs",
    "Target 6.65–50.65 · mean 20.61 · median 18.70",
    "SD 10.51 · mild skew +0.64",
    "IQR flags: vigor 6, branches 4, canopy 3 — real records, kept",
    "All |r| with target ≤ 0.26",
], size=10.5))
card(s, 0.62, 5.45, 12.09, 1.05, fill=CARD2, line=BORDER)
bar(s, 0.62, 5.45, 0.08, 1.05, TEAL)
txt(s, 0.92, 5.62, 11.5, 0.28, "WHAT TO NOTICE", size=9.5, color=TEAL, bold=True)
txt(s, 0.92, 5.94, 11.55, 0.45,
    "The target varies widely (SD 10.51) while the features are bounded and mostly symmetric. Linear correlations with the target are weak; there may be non-linear structure.",
    size=11, color=TEXT)

# ============================================================== 6 STEP 4 CORRELATION
s = prs.slides.add_slide(blank)
header(s, 6, "Step 4 · explore the data", "Strong redundancy, weak linear signal")
chart_card(s, OUT / "fig_correlation_heatmap.png", 0.62, 1.58, 5.5, 5.18, pad=0.08)

rx, rw = 6.36, 6.35
card(s, rx, 1.58, rw, 1.2, fill=CARD, line=BORDER)
txt(s, rx + 0.22, 1.72, rw - 0.4, 0.24, "CORRELATION WITH TARGET — ALL |r| ≤ 0.26", size=9, color=TEAL, bold=True)
txt(s, rx + 0.22, 2.05, rw - 0.4, 0.55,
    "survival −0.26  ·  mean RH −0.24  ·  rainfall −0.22  ·  GDD +0.18\nbranches −0.14  ·  vigor −0.10  ·  flowers −0.09  ·  canopy −0.07  ·  height −0.06",
    size=10.8, color=TEXT, spacing=1.12)

card(s, rx, 2.92, rw, 1.72, fill=CARD, line=BORDER)
txt(s, rx + 0.22, 3.06, rw - 0.4, 0.24, "REDUNDANCY (VIF > 5)", size=9, color=ORANGE, bold=True)
paras(s, rx + 0.22, 3.4, rw - 0.42, 1.2, bullets([
    "Rainfall–RH r = 0.97 (VIF 23.2 and 29.5)",
    "GDD–RH −0.90; GDD–rainfall −0.86",
    "Canopy–branches 0.88; height–canopy 0.76; height–branches 0.72",
], size=11, bullet_color=ORANGE))

card(s, rx, 4.78, rw, 1.98, fill=CARD, line=BORDER)
txt(s, rx + 0.22, 4.92, rw - 0.4, 0.24, "ZONE CONFOUNDING", size=9, color=BLUE, bold=True)
paras(s, rx + 0.22, 5.26, rw - 0.42, 1.4, bullets([
    "Mean target by zone: 8.1 (Z8) to 35.8 (Z9)",
    "Weather tracks zone: GDD +0.80, rainfall −0.86, RH −0.88",
    "Keep 9 core features for A/B/C; test C_reduced (7) as sensitivity",
], size=11, bullet_color=BLUE))

# ============================================================== 7 STEP 5 DESIGN
s = prs.slides.add_slide(blank)
header(s, 7, "Step 5 · train and evaluate", "Two grouped splits, three models")
card(s, 0.62, 1.62, 5.95, 1.95, fill=CARD, line=BORDER)
bar(s, 0.62, 1.62, 5.95, 0.06, TEAL)
txt(s, 0.86, 1.8, 5.5, 0.26, "BLOCK-LEVEL 5-FOLD CV", size=10, color=TEAL, bold=True)
paras(s, 0.86, 2.16, 5.5, 1.3, bullets([
    "Stratified by zone, shuffled (seed 42)",
    "Each block held out once; every fold keeps the zone mix",
    "Tests: a new block in a known zone",
], size=11.3, bullet_color=TEAL))

card(s, 6.76, 1.62, 5.95, 1.95, fill=CARD, line=BORDER)
bar(s, 6.76, 1.62, 5.95, 0.06, BLUE)
txt(s, 7.0, 1.8, 5.5, 0.26, "LEAVE-ONE-ZONE-OUT CV", size=10, color=BLUE, bold=True)
paras(s, 7.0, 2.16, 5.5, 1.3, bullets([
    "8 folds: all blocks of one zone are held out together",
    "Each block held out once",
    "Tests: a new zone the model has never seen",
], size=11.3, bullet_color=BLUE))

txt(s, 0.62, 3.72, 12.1, 0.32,
    "Same 67 eligible rows and the same folds for A (plant only) · B (weather/GDD only) · C (combined).",
    size=12, color=ORANGE, bold=True)

models = [
    ("MEAN BASELINE", "Predicts the training-fold mean target. No features.", MUTED),
    ("RIDGE", "StandardScaler + Ridge. Alpha chosen from {0.1, 1, 10, 100} by inner CV.", TEAL),
    ("RANDOM FOREST", "300 trees. Leaf size and max features chosen by inner CV.", ORANGE),
]
for x, (lab, desc, col) in zip(card_x, models):
    card(s, x, 4.18, cw, 1.38, fill=CARD2, line=BORDER)
    txt(s, x + 0.2, 4.34, cw - 0.4, 0.24, lab, size=9.5, color=col, bold=True)
    txt(s, x + 0.2, 4.66, cw - 0.4, 0.75, desc, size=10.5, color=TEXT, spacing=1.05)

card(s, 0.62, 5.76, 12.09, 0.92, fill=CARD, line=BORDER)
txt(s, 0.86, 5.9, 11.6, 0.68,
    "FIT ON TRAINING FOLDS ONLY: scaler, alpha and RF settings are tuned by inner CV inside each training fold; no test-fold target is used. Metrics: MAE · RMSE · R² with 95% bootstrap CI (2,000 resamples).",
    size=11, color=TEXT)

# ============================================================== 8 STEP 5 RESULTS
s = prs.slides.add_slide(blank)
header(s, 8, "Step 5 · results", "Random Forest + combined features is best")
chart_card(s, OUT / "fig_model_comparison.png", 0.62, 1.58, 7.1, 4.68, pad=0.07)
rows = [
    ["Block CV · Model", "Set", "MAE", "RMSE", "R²"],
    ["Mean baseline", "—", "8.79", "10.56", "−0.02"],
    ["Ridge", "A", "8.90", "10.71", "−0.05"],
    ["Ridge", "B", "9.19", "11.54", "−0.22"],
    ["Ridge", "C", "9.63", "13.09", "−0.57"],
    ["Random Forest", "A", "7.62", "9.70", "0.14"],
    ["Random Forest", "B", "6.80", "9.04", "0.25"],
    ["Random Forest", "C", "6.36", "8.49", "0.34"],
]
table(s, rows, 7.92, 1.6, [1.52, 0.45, 0.62, 0.68, 0.60], row_h=0.31, header_h=0.36,
      size=10.2, highlight_rows=(7,), align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER,
                                             PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
txt(s, 7.92, 4.36, 4.78, 0.28, "RF C: 95% CI  MAE 5.07–7.77 · RMSE 6.83–10.15", size=9.2, color=MUTED)

card(s, 7.92, 4.78, 4.79, 1.42, fill=RGBColor(0x33, 0x2D, 0x1F), line=ORANGE, radius=0.05)
txt(s, 8.12, 4.9, 4.4, 0.24, "NEW-ZONE CHECK — LEAVE-ONE-ZONE-OUT", size=8.8, color=ORANGE, bold=True)
txt(s, 8.12, 5.2, 4.42, 0.95,
    "Mean baseline MAE 9.69 beats every model. RF C: MAE 10.93, RMSE 14.20, R² −0.85. A new zone does not transfer.",
    size=10.2, color=TEXT, spacing=1.04)
txt(s, 7.92, 6.32, 4.78, 0.3, "RF C cuts MAE by 2.43 (−28%) vs the mean baseline.", size=10.2, color=TEAL, bold=True)

# ============================================================== 9 STEP 6 ACTUAL VS PRED
s = prs.slides.add_slide(blank)
header(s, 9, "Step 6 · held-out blocks", "Actual vs predicted on held-out blocks")
chart_card(s, OUT / "fig_actual_vs_predicted.png", 0.62, 1.6, 7.6, 4.2, pad=0.08)
card(s, 8.44, 1.6, 4.27, 4.2, fill=CARD, line=BORDER)
txt(s, 8.66, 1.78, 3.85, 0.26, "WHAT THE PLOT SAYS", size=9.5, color=ORANGE, bold=True)
paras(s, 8.66, 2.14, 3.86, 3.5, bullets([
    "RF set C, block CV: MAE 6.36 · RMSE 8.49 · R² 0.34 (n = 67)",
    "Typical error ≈ 6 fruits/plant ≈ 31% of the mean 20.61",
    "Low zones 8/10 (8.1–8.5) are over-predicted; high zone 9 (35.8) is under-predicted",
    "New-zone CV: R² −0.85 — predictions flatten near 15–20",
], size=11.2))
card(s, 0.62, 5.98, 12.09, 0.74, fill=CARD2, line=BORDER)
txt(s, 0.88, 6.16, 11.6, 0.4,
    "Every point is a held-out block prediction: no block helped fit or tune the model that predicted it. Error is large relative to the mean — use predictions for broad ranking only.",
    size=10.8, color=TEXT)

# ============================================================== 10 STEP 6 WEATHER VALUE
s = prs.slides.add_slide(blank)
header(s, 10, "Step 6 · does weather add value?", "Weather/GDD helps only in a known zone")
rows = [
    ["Validation", "Model", "ΔMAE (C − A) [95% CI]", "ΔRMSE (C − A) [95% CI]", "Blocks where C better"],
    ["Block CV · known zone", "Random Forest", "−1.26  [−2.27, −0.22]", "−1.21  [−2.54, +0.26]", "64%"],
    ["Block CV · known zone", "Ridge", "+0.74  [−0.58, +2.86]", "+2.38  [−0.71, +6.95]", "58%"],
    ["New zone · leave-one-zone-out", "Random Forest", "+0.57  [−0.22, +1.39]", "+1.24  [+0.34, +2.10]", "43%"],
    ["New zone · leave-one-zone-out", "Ridge", "+0.45  [+0.15, +0.75]", "+0.64  [+0.40, +0.87]", "40%"],
]
table(s, rows, 0.62, 1.62, [2.65, 1.45, 2.95, 2.95, 2.09], row_h=0.45, header_h=0.42, size=11.5,
      highlight_rows=(1,), align=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
txt(s, 0.62, 3.9, 12.1, 0.28,
    "Paired bootstrap over blocks (2,000 resamples). Negative Δ means the combined set C has lower error than plant-only A.",
    size=9.8, color=MUTED, italic=True)

card(s, 0.62, 4.32, 5.95, 1.5, fill=CARD, line=BORDER)
txt(s, 0.86, 4.48, 5.5, 0.24, "YES — BUT ONLY ONE CASE", size=9.2, color=TEAL, bold=True)
txt(s, 0.86, 4.8, 5.5, 0.9,
    "RF in a known zone: MAE falls by 1.26 fruits/plant; error is lower on 64% of blocks. RMSE gain is uncertain (CI crosses 0).",
    size=10.8, color=TEXT, spacing=1.04)
card(s, 6.76, 4.32, 5.95, 1.5, fill=CARD, line=BORDER)
txt(s, 7.0, 4.48, 5.5, 0.24, "NO — TWO IMPORTANT CASES", size=9.2, color=RED, bold=True)
txt(s, 7.0, 4.8, 5.5, 0.9,
    "Ridge gets worse when weather is added. RF also gets worse on a new zone. Weather does not make the model transportable.",
    size=10.8, color=TEXT, spacing=1.04)
card(s, 0.62, 6.0, 12.09, 0.72, fill=RGBColor(0x33, 0x2D, 0x1F), line=ORANGE)
txt(s, 0.88, 6.14, 11.6, 0.5,
    "Caution: weather tracks zone and planting date (|r| 0.80–0.88). The gain is partly zone identification — association, not causation.",
    size=10.8, color=TEXT)

# ============================================================== 11 STEP 6 ZONE ERRORS
s = prs.slides.add_slide(blank)
header(s, 11, "Step 6 · where errors sit", "Errors concentrate in a few zones")
chart_card(s, OUT / "fig_zone_errors.png", 0.62, 1.6, 7.75, 3.72, pad=0.08)
card(s, 8.56, 1.6, 4.15, 3.72, fill=CARD, line=BORDER)
txt(s, 8.78, 1.76, 3.75, 0.24, "BY THE NUMBERS", size=9.2, color=ORANGE, bold=True)
paras(s, 8.78, 2.12, 3.74, 3.1, bullets([
    "RF block CV MAE: Z4 0.93 · Z8 6.38 · Z9 8.15 · Z10 11.25",
    "Baseline MAE: Z8 12.65 · Z9 15.29 · Z10 12.28",
    "New zone: Z9 predicted 15.5 vs actual 35.8; Z10 predicted 33.3 vs actual 8.5",
    "Zone actual means: 8.1 (Z8) to 35.8 (Z9)",
], size=10.6, bullet_color=ORANGE))
card(s, 0.62, 5.5, 12.09, 1.05, fill=CARD2, line=BORDER)
bar(s, 0.62, 5.5, 0.08, 1.05, TEAL)
txt(s, 0.9, 5.66, 11.55, 0.26, "WHY THIS MATTERS", size=9.2, color=TEAL, bold=True)
txt(s, 0.9, 5.98, 11.55, 0.45,
    "Zone differences dominate the error. Weather helps separate zones in block CV, but it cannot extrapolate when a whole zone is held out.",
    size=10.8, color=TEXT)

# ============================================================== 12 STEP 6 IMPORTANCE
s = prs.slides.add_slide(blank)
header(s, 12, "Step 6 · what drives the model", "What the Random Forest uses — and what it means")
chart_card(s, OUT / "fig_rf_importance.png", 0.62, 1.62, 6.7, 4.12, pad=0.08)
card(s, 7.54, 1.62, 5.17, 4.12, fill=CARD, line=BORDER)
txt(s, 7.76, 1.78, 4.75, 0.24, "TOP FEATURES AND A SENSITIVITY CHECK", size=9.0, color=ORANGE, bold=True)
paras(s, 7.76, 2.14, 4.76, 3.5, bullets([
    "Top: GDD 0.205 · rainfall 0.169 · RH 0.163",
    "Weather ≈ 54% of total impurity importance",
    "Then vigor 0.104 · branches 0.100 · flowers 0.079",
    "Impurity credit splits across correlated features — descriptive, not causal",
    "Sensitivity only — C_reduced (drop canopy + branches): RF block CV MAE 5.98",
], size=10.6, bullet_color=ORANGE))
card(s, 0.62, 5.92, 12.09, 0.78, fill=CARD2, line=BORDER)
txt(s, 0.88, 6.08, 11.6, 0.5,
    "Plant-only RF still beats the baseline (MAE 7.62 vs 8.79). Weather importance is inflated by zone/date confounding; the data show association, not cause.",
    size=10.8, color=TEXT)

# ============================================================== 13 LIMITS / NEXT
s = prs.slides.add_slide(blank)
header(s, 13, "Limits and recommendations", "Limitations, uncertainty, and next steps")
blocks = [
    ("UNCERTAINTY", TEAL, [
        "n = 67 blocks in 8 zones (5–12 per zone)",
        "RF C MAE 95% CI: 5.07–7.77 fruits/plant",
        "One 5-fold split — the split choice matters",
        "Block CV vs new-zone CV tell different stories",
        "Typical error ≈ 6 fruits/plant ≈ 31% of mean",
    ]),
    ("LIMITATIONS", ORANGE, [
        "Gridded Open-Meteo weather (12.196836 N, 104.095406 E; 127 m), not an on-farm sensor",
        "Weather tied to zone/date — association, not cause",
        "Target = young fruit count at 60 DAT, not harvest yield",
        "No transport to a new zone or farm",
        "Confirm survival denominator, excluded rows, weather provider",
    ]),
    ("NEXT / HOW TO USE", BLUE, [
        "Stage 2: use pred_recommended_rf_C in outputs/predictions.csv (out-of-fold, held-out blocks)",
        "Apply only to zones represented in training",
        "Sensitivity check: C_reduced (7 features) gave MAE 5.98 — not used to pick the main model",
        "Collect local weather before a new zone or farm",
    ]),
]
for x, (lab, col, items) in zip(card_x, blocks):
    card(s, x, 1.62, cw, 4.62, fill=CARD, line=BORDER)
    bar(s, x, 1.62, cw, 0.07, col)
    txt(s, x + 0.22, 1.82, cw - 0.44, 0.26, lab, size=10, color=col, bold=True)
    paras(s, x + 0.22, 2.24, cw - 0.44, 3.8, bullets(items, size=10.8, bullet_color=col))
card(s, 0.62, 6.4, 12.09, 0.52, fill=RGBColor(0x33, 0x2D, 0x1F), line=ORANGE)
txt(s, 0.88, 6.5, 11.6, 0.32,
    "Do not present 6.36 MAE as a guarantee for a new zone. Say: typical error ≈ ±6 fruits/plant on held-out blocks in known zones.",
    size=10.5, color=TEXT)

# ============================================================== 14 THANK YOU
s = prs.slides.add_slide(blank)
header(s, 14, "Stage 1 complete · Group 5", "Thank you — questions and files")
card(s, 0.62, 1.62, 7.45, 4.9, fill=CARD, line=BORDER)
txt(s, 0.92, 1.84, 6.8, 0.26, "REPOSITORY — CODE, DATA, NOTEBOOK", size=9.5, color=TEAL, bold=True)
txt(s, 0.92, 2.16, 6.9, 0.42, REPO, size=15.5, color=ORANGE, bold=True)
bar(s, 0.92, 2.68, 6.6, 0.01, BORDER)
txt(s, 0.92, 2.88, 3.3, 0.24, "KEY FILES", size=9, color=MUTED, bold=True)
paras(s, 0.92, 3.2, 3.3, 2.7, bullets([
    "DSS301_Final_Project_Stage1.ipynb",
    "DSS301_Final_Project_Stage1.html",
    "stage1_blocks_clean.csv",
    "data_dictionary.md · progress_log.md",
    "PRESENTATION_SCRIPT.md",
], size=10.4, bullet_color=TEAL))
txt(s, 4.35, 2.88, 3.35, 0.24, "OUTPUTS", size=9, color=MUTED, bold=True)
paras(s, 4.35, 3.2, 3.4, 2.7, bullets([
    "model_metrics.csv",
    "predictions.csv · predictions_zone_cv.csv",
    "weather_value_test.csv",
    "per_zone_errors.csv",
    "figures: model, zones, importance",
], size=10.4, bullet_color=ORANGE))
txt(s, 0.92, 5.9, 6.9, 0.4,
    "Reproduce: build_stage1_dataset.py → stage1_eda_models.py → notebook (scripts/run_all.sh).",
    size=9.5, color=MUTED, italic=True)

card(s, 8.4, 1.62, 4.31, 4.9, fill=CARD, line=BORDER)
_total, _ = logo_widths(0.86, 0.14)
logo_row(s, 8.4 + (4.31 - _total) / 2, 1.86, 0.86, gap=0.14)
txt(s, 8.65, 3.22, 3.8, 0.5, "Questions?", size=30, color=TEXT, bold=True, align=PP_ALIGN.CENTER)
txt(s, 8.65, 3.78, 3.8, 0.3, "Group 5 · Stage 1 · 25 Dec 2026", size=11, color=ORANGE, align=PP_ALIGN.CENTER)
paras(s, 8.9, 4.32, 3.32, 1.9, bullets([
    "Use predictions only in known zones",
    "Typical error ≈ ±6 fruits/plant",
    "Weather adds value only for RF in a known zone",
    "Association, not causation",
], size=10.3, bullet_color=TEAL))

# Speaker notes (same content as PRESENTATION_SCRIPT.md)
NOTES = {
    1: "Sotheara. Group 5. Stage 1 predicts mean young fruits per plant at 60 DAT, 15 days ahead, using data known by 45 DAT. Farm: Red Sky 86 in Pursat, at the lecturer's pin on the map.",
    2: "Sotheara. Nine inputs: survival 7 DAT; vigor, height, canopy, branches 30 DAT; flowers 45 DAT; GDD, rainfall, RH 0-45 DAT. Target: mean young fruits per plant at 60 DAT from 20 plants. 67 blocks, target 6.65-50.65, mean 20.61. block_id, zone, planting date are metadata only. Stage 1 is not harvest yield.",
    3: "Sotheara. Real farm data from sheet D1, 67 blocks in zones 3-10, planted 4 Jul - 17 Oct 2026. No synthetic data. Weather from Open-Meteo at the pin, grid point 12.1968 N 104.0954 E, 127 m. 46 days per block. GDD base 10, no cap. A01 matches the brief: 90%, 31.01 cm, 1.25 flowers, 36.8 fruits. Weather is gridded, not a farm sensor.",
    4: "Sotheara. 123 raw rows, 10 without block ID removed, 113 with ID, 67 blocks with all 20 fruit counts. Clean table 67 x 14. Checks: 0 missing, 46/46 weather days, 0 date mismatches. Survival = alive/(alive+dead); column F is not used. Spacer rows and B11* excluded. No imputation.",
    5: "Udomvirak. 67 rows, 0 missing. Target wide: 6.65-50.65, mean 20.61, median 18.70, SD 10.51, mild skew +0.64, no IQR outliers. A few IQR flags on real features, kept. Main point: every linear correlation with the target is weak, |r| <= 0.26.",
    6: "Udomvirak. Correlation with target: survival -0.26, RH -0.24, rainfall -0.22, GDD +0.18. Strong redundancy: rainfall-RH 0.97 (VIF 23 and 29); canopy-branches 0.88. Zone matters: mean target 8.1 (Z8) to 35.8 (Z9); weather tracks zone (|r| 0.80-0.88). Keep 9 features for A/B/C; C_reduced only as a sensitivity check.",
    7: "Sela. Two grouped schemes, same 67 rows and folds for A, B, C. Block CV: 5-fold, stratified by zone, seed 42 — new block, known zone. Leave-one-zone-out: 8 folds — new zone. Models: mean baseline; Ridge with scaler and alpha by inner CV; Random Forest 300 trees, settings by inner CV. All fitting and tuning inside training folds only. MAE, RMSE, R2 with 95% bootstrap CI.",
    8: "Sela. Block CV: baseline MAE 8.79; Ridge worse than baseline for all sets; RF A 7.62, B 6.80, C 6.36 with RMSE 8.49 and R2 0.34. RF C cuts MAE by 2.43 (28%). But leave-one-zone-out: baseline 9.69 beats every model; RF C 10.93, R2 -0.85. Works for a new block in a known zone, not a new zone.",
    9: "Sela. RF set C, all points are held-out block predictions. Left: block CV scatters round the diagonal, MAE 6.36, R2 0.34. Right: zone CV flattens near 15-20 and misses Z9 (35.8) and Z8/Z10 (~8). Typical error ~6 fruits/plant, ~31% of mean — broad ranking only.",
    10: "Youpheng. C vs A by paired bootstrap. Yes only for RF in a known zone: delta MAE -1.26 (CI -2.27 to -0.22), C better on 64% of blocks; RMSE gain uncertain (CI crosses 0). Ridge worse (+0.74 MAE). New zone: RF +0.57, Ridge +0.45 — no gain. Weather tracks zone/date (|r| 0.80-0.88): association, not causation.",
    11: "Youpheng. Errors differ by zone. RF block CV MAE: Z4 0.93, Z9 8.15, Z10 11.25. In zone CV, Z9 predicted 15.5 vs actual 35.8; Z10 predicted 33.3 vs 8.5. Zone differences dominate; weather cannot extrapolate to a held-out zone.",
    12: "Youpheng. RF importance: GDD 0.205, rainfall 0.169, RH 0.163 — weather ~54%; then vigor, branches, flowers. Impurity importance is descriptive, split across correlated features, and inflated by zone/date confounding. C_reduced sensitivity: MAE 5.98 — not used to pick the main model.",
    13: "Youpheng. Uncertainty: n=67 in 8 zones, MAE CI 5.07-7.77, one split is noisy, block vs zone CV differ. Limits: gridded weather, confounding, target is young fruit count not harvest yield, no new-zone transport. Confirm survival denominator, excluded rows, weather provider. Use pred_recommended_rf_C for known zones only; say typical error ~6 fruits/plant.",
    14: "Youpheng. Code, data, notebook, outputs in the GitHub repository; notebook runs clean and scripts rebuild everything. One line: in a known zone, RF with plant + weather has MAE 6.36; weather does not make it work in a new zone. Thank you — questions.",
}
for idx, slide in enumerate(prs.slides, start=1):
    slide.notes_slide.notes_text_frame.text = NOTES.get(idx, "")

prs.save(DECK)
print("Wrote", DECK, "with", len(prs.slides), "slides")
