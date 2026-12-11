"""Builds the Thesis-I evaluation deck (SadamHussain_Final-Eval-1.pptx).

Same template, helpers and style as the defence deck (docs/defence/slides_build/build.py).
Every number on the result slides is read from results/ at build time, so each slide traces back to a file.
Tables and charts are native PowerPoint objects (no screenshots); images are the figures written by scripts/03_qualitative.py.

Usage (from the repo root):
  .venv/bin/python docs/eval1/build_eval.py docs/exploration/MS_Thesis_DIAA.pptx docs/eval1/SadamHussain_Final-Eval-1.pptx

LATEST_WORKS below is the one place to change when a newer reproduced paper replaces PPAL on slide 07 (latest work 2 / 2).
"""
import sys, json, csv, re
from datetime import date
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.oxml.ns import qn

SRC, OUT = sys.argv[1], sys.argv[2]
ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
ICONS = ROOT / "docs/defence/slides_build/icons"

NAVY = "0F172A"; SLATE = "475569"; MUTED = "64748B"; ORANGE = "D97706"; BLUE = "0284C7"
CARD = "F8FAFC"; BORDER = "E2E8F0"; YEL = "FEF3C7"; YELB = "FDE68A"; GREEN = "059669"; RED = "DC2626"
LBLUE = "E0F2FE"; GREY = "94A3B8"; WHITE = "FFFFFF"; LIGHT = "CBD5E1"; GOLD = "FBBF24"; LGREEN = "D1FAE5"; LRED = "FEE2E2"


def rgb(h): return RGBColor.from_string(h)


# ================================================================ results (read, never typed)
ZS = json.load(open(RES / "zero_shot/zero_shot.json"))["results"]
def zs(model, s): return next(r for r in ZS if r["model"].endswith(model) and r["set"] == s)
WB = {r["condition"]: r for r in json.load(open(RES / "zero_shot/weather_breakdown.json"))["results"]}
LAT = {r["model"][-1]: r for r in json.load(open(RES / "zero_shot/latency.json"))["results"]}
FS = json.load(open(RES / "qualitative/failure_stats.json"))
PPAL = [round(float(m.group(1)) * 100, 1) for m in
        re.finditer(r"'AP50', ([0-9.]+)", (RES / "reproduced/ppal_voc/eval_results.txt").read_text())]
PPAL_PCT = [5 + 2.5 * i for i in range(len(PPAL))]            # 827 initial + 414 per round of 16,551 VOC07+12 images
E2 = {}
for r in csv.DictReader(open(RES / "reproduced/e2oal_cifar10/cifar10_results.csv")):
    E2.setdefault(r["known_classes"], []).append(r)
assert len(PPAL) == 7 and set(E2) == {"2", "3", "4"}

# ================================================================ deck + helpers (as in the defence build)
prs = Presentation(SRC)
blank_layout = prs.slides[30].slide_layout
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst)[1:]:
    prs.part.drop_rel(sldId.rId); sldIdLst.remove(sldId)


def _noshadow(shp):
    st = shp._element.find(qn('p:style'))
    if st is not None: shp._element.remove(st)
    shp.shadow.inherit = False


def box(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.08, lw=0.75, dash=False, shape=None, name=None):
    st = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    s = slide.shapes.add_shape(st, Inches(x), Inches(y), Inches(w), Inches(h))
    if st == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
        if dash:
            from pptx.enum.dml import MSO_LINE
            s.line.dash_style = MSO_LINE.DASH
    else: s.line.fill.background()
    _noshadow(s); s.text_frame.text = ""
    if name: s.name = name
    return s


def text(slide, x, y, w, h, paras, size=11, color=SLATE, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=0, name=None, line_spacing=None):
    """paras: str | list of paragraphs; paragraph: str | list of runs | {"runs":..., "bullet": color}; run: str | (str, dict)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing and i < len(paras) - 1: p.space_after = Pt(spacing)
        if line_spacing: p.line_spacing = line_spacing
        bullet = None
        if isinstance(para, dict): bullet = para.get("bullet"); para = para["runs"]
        if isinstance(para, (str, tuple)): para = [para]
        for r in para:
            t, o = (r, {}) if isinstance(r, str) else r
            run = p.add_run(); run.text = t; f = run.font; f.name = "Arial"
            f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.17))); pPr.set("indent", str(-Inches(0.17)))
            bc = etree.SubElement(pPr, qn("a:buClr")); c = etree.SubElement(bc, qn("a:srgbClr")); c.set("val", bullet)
            bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", "Arial")
            bch = etree.SubElement(pPr, qn("a:buChar")); bch.set("char", "•")
    if name: tb.name = name
    return tb


def icon(slide, key, x, y, d, fill=BLUE, dark=False, pad=0.27):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid(); c.fill.fore_color.rgb = rgb(fill); c.line.fill.background(); _noshadow(c); c.name = f"icon-bg-{key}"
    p = d * pad
    pic = slide.shapes.add_picture(str(ICONS / f"{key}_{'d' if dark else 'w'}.png"),
                                   Inches(x + p), Inches(y + p), Inches(d - 2 * p), Inches(d - 2 * p))
    pic.name = f"icon-{key}"
    return c


def arrow(slide, x1, y1, x2, y2, color=GREY, w=1.5):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = rgb(color); ln.line.width = Pt(w); _noshadow(ln)
    te = etree.SubElement(ln.line._get_or_add_ln(), qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    return ln


def hline(slide, x1, x2, y, color=BORDER):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y), Inches(x2), Inches(y))
    ln.line.color.rgb = rgb(color); ln.line.width = Pt(0.75); _noshadow(ln)


def header(slide, kicker, title, sub):
    text(slide, 0.33, 0.30, 9.3, 0.25, kicker, size=11, color=ORANGE, bold=True, name="Kicker")
    text(slide, 0.33, 0.53, 9.3, 0.45, title, size=24, color=NAVY, bold=True, name="Title", anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.33, 1.00, 9.3, 0.26, sub, size=12, color=SLATE, name="Subtitle")


def caption(slide, x, y, w, label, body, h=0.36):
    text(slide, x, y, w, h, [[(label + " ", {"bold": True, "color": NAVY}), (body, {})]], size=9, color=MUTED, name=f"Caption {label}")


PAGE = [1, 0]  # main slide number (cover = 1), appendix number
def new_slide(notes, appendix=False):
    s = prs.slides.add_slide(blank_layout)
    for ph in list(s.placeholders): ph._element.getparent().remove(ph._element)
    s.notes_slide.notes_text_frame.text = notes
    if appendix: PAGE[1] += 1; label = f"A{PAGE[1]}"
    else: PAGE[0] += 1; label = str(PAGE[0])
    text(s, 9.2, 5.3, 0.47, 0.2, label, size=8, color=GREY, align=PP_ALIGN.RIGHT, name="Page number")
    return s


def table(slide, x, y, w, rows, colw, rowh=0.27, size=9.5, header_fill=NAVY, name=None, styles=None, align=None):
    """rows[0] = header. styles: {(r, c): {"fill", "color", "bold"}} overrides; whole row with c=None."""
    styles = styles or {}
    shp = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(rowh * len(rows)))
    tbl = shp.table; tbl.horz_banding = False; tbl.first_row = False
    for j, cw in enumerate(colw): tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            st = dict(styles.get((i, None), {})); st.update(styles.get((i, j), {}))
            cell = tbl.cell(i, j); cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(st.get("fill", header_fill if i == 0 else (CARD if i % 2 == 0 else WHITE)))
            cell.margin_left = cell.margin_right = Inches(0.06); cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True; p = tf.paragraphs[0]
            p.alignment = (align[j] if align else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER))
            run = p.add_run(); run.text = str(val); f = run.font; f.name = "Arial"; f.size = Pt(st.get("size", size))
            f.bold = st.get("bold", i == 0); f.color.rgb = rgb(st.get("color", WHITE if i == 0 else NAVY))
    if name: shp.name = name
    return shp


def style_chart(ch, size=9):
    ch.font.name = "Arial"; ch.font.size = Pt(size); ch.font.color.rgb = rgb(SLATE)


def picture(slide, path, x, y, w, name):
    p = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w)); p.name = name
    return p


# ================================================================ COVER
cover = prs.slides[0]
for sh in list(cover.shapes):
    if sh.name in ("Google Shape;211;p49", "Google Shape;213;p49", "Google Shape;218;p49"):
        sh._element.getparent().remove(sh._element)
for sh in cover.shapes:
    if sh.name == "Google Shape;214;p49": sh.top = Inches(2.95)
    if sh.name == "Google Shape;215;p49": sh.top = Inches(2.985)
text(cover, 0.33, 1.08, 4.3, 0.22, "MS THESIS-I EVALUATION", size=11, color=ORANGE, bold=True, name="Cover kicker")
text(cover, 0.33, 1.36, 4.35, 1.2,
     "Domain- and Condition-Incremental Active Adaptation for Real-Time Open-Vocabulary Object Detection Across Multiple Cameras",
     size=16, color=NAVY, bold=True, name="Thesis title", line_spacing=1.05)
text(cover, 0.33, 2.66, 4.3, 0.22, "Information Technology University, Pakistan", size=10.5, color=SLATE, name="Lab line")
box(cover, 0.33, 3.40, 2.3, 1.25, name="Student card")
text(cover, 0.52, 3.56, 2.0, 1.0, [("STUDENT", {"size": 9.5, "bold": True, "color": BLUE}),
                                   ("Sadam Hussain", {"size": 13, "bold": True, "color": NAVY}),
                                   ("Roll No: MSDS25069", {"size": 10}), ("msds25069@itu.edu.pk", {"size": 10})], spacing=3)
box(cover, 2.78, 3.40, 1.9, 1.25, name="Supervisor card")
text(cover, 2.97, 3.56, 1.65, 1.0, [("SUPERVISOR", {"size": 9.5, "bold": True, "color": BLUE}),
                                    ("Dr. Mohsen Ali", {"size": 13, "bold": True, "color": NAVY})], spacing=3)
cover.notes_slide.notes_text_frame.text = (
    "I am Sadam Hussain, MSDS25069, supervised by Dr. Mohsen Ali. In ten minutes: the problem, the data and setup, "
    "three existing methods I studied and ran myself, my first results on our own domains, what failed, and the plan for Thesis-II.")

# ================================================================ 01 PROBLEM
s = new_slide(
    "Real camera systems keep changing. New cameras bring a new viewpoint, and conditions such as night or fog change on top "
    "of that. A detector tuned once does not keep up. The question: adapt a real-time open-vocabulary detector to each new "
    "domain with only a few labels, without retraining everything, without losing speed, and without forgetting the old domains.")
header(s, "01 · Problem Introduction", "Detectors Break When the Camera Changes",
       "A multi-camera system keeps growing and changing, but a detector tuned on day one does not keep up")
cards = [("video", BLUE, "CORE · THESIS FOCUS", BLUE, "New Cameras Are Added",
          "Each new camera brings a new angle, height and field of view, so the model sees an unseen domain."),
         ("moon", BLUE, "CORE · THESIS FOCUS", BLUE, "Conditions Shift",
          "Day vs. night, fog, resolution and compression change and stack on top of viewpoint differences."),
         ("drift", GREY, "STRETCH GOAL", MUTED, "Cameras Drift Slowly",
          "Vibration or re-mounting moves a camera over weeks, and accuracy declines without anyone noticing.")]
for i, (ic, icf, tag, tagc, head, desc) in enumerate(cards):
    x = 0.33 + i * 3.18
    box(s, x, 1.42, 2.98, 1.7, dash=(i == 2), line=(LIGHT if i == 2 else BORDER), name=f"Problem card {i+1}")
    icon(s, ic, x + 0.2, 1.6, 0.5, fill=icf)
    text(s, x + 0.82, 1.6, 2.0, 0.5, tag, size=9.5, color=tagc, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, 2.2, 2.6, 0.25, head, size=13, color=NAVY, bold=True)
    text(s, x + 0.2, 2.48, 2.62, 0.6, desc, size=10.5)
box(s, 0.33, 3.32, 9.34, 1.53, fill=YEL, line=YELB, name="Problem statement")
text(s, 0.55, 3.46, 5.7, 0.22, "PROBLEM STATEMENT", size=9.5, color=ORANGE, bold=True)
text(s, 0.55, 3.72, 5.75, 1.05,
     "Given a real-time, open-vocabulary detector and a stream of new camera / condition domains, how can we adapt it "
     "to each new domain using only a small fraction of labeled images, without full retraining, without losing "
     "real-time speed, and without forgetting the domains it already handles?", size=12, color=NAVY, line_spacing=1.05)
for i, (ic, t) in enumerate([("tag", "2–10% labels per new domain"), ("chart", "Real-time speed preserved"),
                             ("shield", "No forgetting of earlier cameras")]):
    y = 3.47 + i * 0.44
    box(s, 6.55, y, 2.95, 0.36, fill=WHITE, line=YELB, radius=0.18, name=f"Constraint {i+1}")
    icon(s, ic, 6.62, y + 0.05, 0.26, fill=ORANGE, pad=0.24)
    text(s, 6.98, y, 2.5, 0.36, t, size=10.5, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 02 MOTIVATION
d1, d2 = zs("L", "bdd_d1_day_clear_val"), zs("L", "bdd_d2_night_val")
cs, fg = zs("L", "cityscapes_val"), zs("L", "foggy_cityscapes_b002_val")
night_drop = [round(zs(m, "bdd_d2_night_val")["mAP50"] - zs(m, "bdd_d1_day_clear_val")["mAP50"], 1) for m in "SLX"]
s = new_slide(
    f"Why this matters, with numbers I measured myself. The same zero-shot YOLO-World-L loses {abs(night_drop[1])} mAP at night "
    f"and {round(cs['mAP50'] - fg['mAP50'], 1)} in fog. All three model sizes lose six to eight points, so a bigger model is not the fix. "
    "Labels are expensive: about nineteen boxes per driving image. And every new camera would otherwise mean retraining, "
    "which is slow and overwrites what the model knew.")
header(s, "02 · Motivation", "Shift Costs Accuracy, and Labels Cost Money",
       "Measured on our own domains with zero-shot YOLO-World-v2 (my runs, RTX 3060)")
stats = [(f"−{abs(night_drop[1])}", "mAP@50 at night", f"YOLO-World-L: {d1['mAP50']:.1f} day → {d2['mAP50']:.1f} night (BDD100K val)"),
         (f"−{round(cs['mAP50'] - fg['mAP50'], 1)}", "mAP@50 in fog", f"YOLO-World-L: {cs['mAP50']:.1f} clear → {fg['mAP50']:.1f} fog (Cityscapes val)"),
         (f"{min(abs(v) for v in night_drop):.0f}–{max(abs(v) for v in night_drop):.0f}", "mAP@50 lost by S, L and X",
          "A bigger model does not close the night gap")]
for i, (big, lab, src) in enumerate(stats):
    y = 1.42 + i * 1.1
    box(s, 0.33, y, 4.4, 1.0, name=f"Stat {i+1}")
    text(s, 0.5, y + 0.08, 1.55, 0.85, big, size=30, color=(RED if i < 2 else ORANGE), bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 2.1, y + 0.17, 2.5, 0.25, lab, size=12, color=NAVY, bold=True)
    text(s, 2.1, y + 0.45, 2.5, 0.5, src, size=9.5, color=SLATE)
n_box = 34096  # D1 val boxes reported by the Ultralytics validator (results/zero_shot/run_lx.log)
box(s, 4.93, 1.42, 4.74, 3.2, fill=NAVY, line=None, name="Why important")
text(s, 5.13, 1.58, 4.3, 0.22, "WHY IT IS IMPORTANT", size=9.5, color=GOLD, bold=True)
why = [("tag", "Labels are expensive",
        f"~{round(n_box / d1['n_images'])} boxes per image ({n_box:,} boxes in {d1['n_images']:,} D1 val images). Labeling a whole new domain is not realistic; a few % is."),
       ("chart", "Speed is a hard constraint",
        f"Live cameras need real time. YOLO-World-L runs at {LAT['L']['b1_fps']:.0f} FPS (batch 1, RTX 3060); heavy detectors do not."),
       ("redo", "Cameras keep coming",
        "Retraining for every new camera is slow and overwrites earlier domains (catastrophic forgetting).")]
for i, (ic, head, desc) in enumerate(why):
    y = 1.9 + i * 0.9
    icon(s, ic, 5.13, y + 0.02, 0.42, fill=ORANGE, pad=0.25)
    text(s, 5.7, y, 3.8, 0.24, head, size=11.5, color=WHITE, bold=True)
    text(s, 5.7, y + 0.26, 3.85, 0.62, desc, size=9.5, color=LIGHT)
caption(s, 0.33, 4.74, 9.3, "Source:", "all numbers on this slide are my own measurements (Table 2, Table 6); none are copied from papers.")

# ================================================================ 03 DATA & SETUP
s = new_slide(
    "Standard datasets: active learning for detection uses Pascal VOC and COCO; domain-adaptive detection uses Cityscapes to "
    "Foggy Cityscapes and BDD100K. My domains arrive one after another: BDD clear day first, BDD night, "
    "then Foggy Cityscapes. Rain was tested too but showed no drop, so fog is used. Labels are simulated "
    "from ground truth; the validation sets are my test sets and I never tune on them. Counts come from my data audit: "
    "every image decodes and images and labels match one to one.")
header(s, "03 · Dataset & Evaluation Setup", "Three Domains, Two Real Shifts: Night and Fog",
       "BDD100K + Foggy Cityscapes (standard β = 0.02, 8 classes) · val sets used as test sets · same protocol for every method")
text(s, 0.33, 1.42, 5.8, 0.22, [[("STANDARD DATASETS", {"color": ORANGE, "bold": True}),
     ("   AL: Pascal VOC 07+12, MS COCO  ·  DA: Cityscapes → Foggy, BDD100K", {"color": MUTED})]], size=9)
doms = [("D1", "BDD Day/Clear"), ("D2", "BDD Night"), ("D3", "Foggy Cityscapes")]
DW, DG = 1.8, 0.2
for i, (k, n) in enumerate(doms):
    x = 0.33 + i * (DW + DG)
    box(s, x, 1.74, DW, 0.58, fill=WHITE, line=BORDER, name=f"Domain {i+1}")
    text(s, x, 1.78, DW, 0.2, k, size=9, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    text(s, x, 1.98, DW, 0.3, n, size=10, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < len(doms) - 1: arrow(s, x + DW + 0.02, 2.03, x + DW + DG - 0.02, 2.03, w=1.25)
rows = [["Domain", "Dataset", "Train pool", "Test (val)", "Classes"],
        ["D1 Day / Clear", "BDD100K", "12,477", f"{zs('L','bdd_d1_day_clear_val')['n_images']:,}", "10"],
        ["D2 Night", "BDD100K", "28,028", f"{zs('L','bdd_d2_night_val')['n_images']:,}", "10"],
        ["D3 Fog (β = 0.02)", "Foggy Cityscapes", "2,975", f"{zs('L','foggy_cityscapes_b002_val')['n_images']:,}", "8"]]
table(s, 0.33, 2.48, 5.8, rows, [1.45, 1.35, 1.05, 1.0, 0.95], rowh=0.28, name="Table 1")
caption(s, 0.33, 3.7, 5.8, "Table 1.",
        "Domains in order of arrival. Each domain was tested first: night and fog lower zero-shot accuracy; "
        "rain does not (Table 2, Figure 6).", h=0.5)
text(s, 0.33, 4.25, 5.8, 0.4, [[("Classes: ", {"bold": True, "color": NAVY}),
     ("person, rider, car, truck, bus, train, motorcycle, bicycle, traffic light, traffic sign (Cityscapes: first 8).", {})]], size=9)
box(s, 6.33, 1.42, 3.34, 1.78, name="Metrics card")
icon(s, "chart", 6.5, 1.55, 0.36, fill=BLUE, pad=0.25)
text(s, 6.96, 1.55, 2.6, 0.36, "EVALUATION METRICS", size=9.5, color=BLUE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.5, 2.0, 3.05, 1.15, [{"runs": ["mAP@50 and mAP@50:95 per domain"], "bullet": BLUE},
                               {"runs": ["Forgetting (backward transfer)"], "bullet": BLUE},
                               {"runs": ["Label efficiency: mAP vs. 2/5/8/10% labeled"], "bullet": BLUE},
                               {"runs": ["FPS and latency on the RTX 3060"], "bullet": BLUE},
                               {"runs": ["Query precision of selected images"], "bullet": BLUE}], size=10, spacing=1)
box(s, 6.33, 3.33, 3.34, 1.52, name="Protocol card")
icon(s, "gavel", 6.5, 3.46, 0.36, fill=ORANGE, pad=0.25)
text(s, 6.96, 3.46, 2.6, 0.36, "PROTOCOL", size=9.5, color=ORANGE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.5, 3.9, 3.05, 0.95, [{"runs": ["Labels simulated from ground truth"], "bullet": ORANGE},
                               {"runs": ["Val = test set, never tuned on"], "bullet": ORANGE},
                               {"runs": ["Boxes < 4 px dropped, out-of-image clipped"], "bullet": ORANGE},
                               {"runs": ["Same settings for every method"], "bullet": ORANGE}], size=10, spacing=1)

# ================================================================ 04 RELATED WORK
s = new_slide(
    "Three state-of-the-art works, newest first. I studied all three in depth and ran all three. E2OAL selects samples in two "
    "steps, filter then rank, but only for image classification. PPAL is active learning for detection, also two steps, but "
    "for one fixed domain and a closed-set detector. YOLO-World is the real-time open-vocabulary detector I build on, but it "
    "has no way to adapt. None of them handles a sequence of camera domains.")
header(s, "04 · Related Work / State of the Art", "Three State-of-the-Art Works, Newest First",
       "What each work does, and why it does not solve multi-camera adaptation on its own")
rw = [("images", "E²OAL", "CVPR 2026", "Open-set active learning",
       "Filters likely-unknown samples (purity score + GMM), then ranks the rest by JS-divergence informativeness.",
       ["Image classification only", "No camera / condition shift", "Trains an extra Dirichlet head"]),
      ("target", "PPAL", "CVPR 2024", "Active learning for detection",
       "Uncertainty (DCUS) builds a pool of 4× the budget, then a diversity step (CCMS + k-Means++) picks the batch.",
       ["One fixed domain", "Closed-set detectors only", "No forgetting or speed analysis"]),
      ("snow", "YOLO-World", "CVPR 2024", "Open-vocabulary detector",
       "Text prompts become classifier weights folded into the heads, so open-vocabulary detection runs in real time.",
       ["No adaptation mechanism", f"Loses {abs(night_drop[1])} mAP@50 at night (my run)", "Scores poorly calibrated under shift"])]
for i, (ic, name, venue, kind, does, lacks) in enumerate(rw):
    x = 0.33 + i * 3.18
    box(s, x, 1.42, 2.98, 2.95, name=f"Work {i+1}")
    icon(s, ic, x + 0.18, 1.56, 0.46, fill=BLUE)
    text(s, x + 0.76, 1.55, 2.1, 0.26, name, size=13, color=NAVY, bold=True)
    text(s, x + 0.76, 1.82, 2.1, 0.22, venue + "  ·  reproduced ✓", size=9, color=GREEN, bold=True)
    text(s, x + 0.18, 2.17, 2.65, 0.22, kind.upper(), size=9, color=ORANGE, bold=True)
    text(s, x + 0.18, 2.42, 2.65, 0.8, does, size=10, color=SLATE)
    text(s, x + 0.18, 3.25, 2.65, 0.2, "WHY IT IS NOT ENOUGH", size=9, color=RED, bold=True)
    text(s, x + 0.18, 3.47, 2.7, 0.85, [[("✗  ", {"color": RED, "bold": True}), (l, {})] for l in lacks], size=10, color=NAVY, spacing=2)
box(s, 0.33, 4.5, 9.34, 0.45, fill=NAVY, line=None, name="Gap strip")
text(s, 0.5, 4.5, 9.0, 0.45, [[("GAP  ", {"bold": True, "color": GOLD}),
     ("None selects labels for a sequence of camera domains on a real-time open-vocabulary detector while protecting earlier domains.",
      {"color": WHITE})]], size=10.5, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 05 LATEST TWO WORKS (one slide each, with architecture)
# Supervisor: each of the latest two works on its own slide, in detail, with an architecture diagram.
# The second entry is a temporary slot: replace its dict when a newer reproduced paper is ready
# (PPAL then stays on slides 04, 10 and 11 as the key baseline). Diagrams are redrawn from each paper + the authors' code.
def arch_diagram(s, cols, bands, loop, y=1.66, h=1.22):
    """cols: dicts with w, title, body | stack=[(title, body), ...] | inner=dict(top, left, right, note); bands: (i0, i1, label, colour)."""
    gap = (9.34 - sum(c["w"] for c in cols)) / (len(cols) - 1)
    xs = []; x = 0.33
    for c in cols: xs.append(x); x += c["w"] + gap
    for i0, i1, lab, col in bands:
        bx = xs[i0]; bw = xs[i1] + cols[i1]["w"] - bx
        box(s, bx, y - 0.25, bw, 0.19, fill=col, line=None, radius=0.06, name=f"Band {lab}")
        text(s, bx, y - 0.25, bw, 0.19, lab, size=8, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    for i, (c, x) in enumerate(zip(cols, xs)):
        w = c["w"]
        if "stack" in c:
            n = len(c["stack"]); sh = (h - 0.1 * (n - 1)) / n
            for k, (t, b) in enumerate(c["stack"]):
                yy = y + k * (sh + 0.1)
                box(s, x, yy, w, sh, fill=c.get("fill", CARD), name=f"Node {i+1}.{k+1}")
                text(s, x + 0.07, yy + 0.05, w - 0.14, 0.2, t, size=8.5, color=NAVY, bold=True)
                text(s, x + 0.07, yy + 0.24, w - 0.14, sh - 0.27, b, size=7.5, color=SLATE)
        elif "inner" in c:
            inn = c["inner"]
            box(s, x, y, w, h, fill=c.get("fill", LBLUE), name=f"Node {i+1}")
            text(s, x + 0.08, y + 0.05, w - 0.16, 0.2, c["title"], size=8.5, color=NAVY, bold=True)
            box(s, x + 0.08, y + 0.3, w - 0.16, 0.24, fill=WHITE, radius=0.04, name=f"Node {i+1} top")
            text(s, x + 0.08, y + 0.3, w - 0.16, 0.24, inn["top"], size=7.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            hw = (w - 0.24) / 2
            for k, part in enumerate((inn["left"], inn["right"])):
                hx = x + 0.08 + k * (hw + 0.08)
                arrow(s, hx + hw / 2, y + 0.55, hx + hw / 2, y + 0.63, w=1)
                box(s, hx, y + 0.64, hw, 0.36, fill=WHITE, radius=0.04, name=f"Node {i+1} head {k+1}")
                text(s, hx + 0.03, y + 0.64, hw - 0.06, 0.36, part, size=7, color=NAVY, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            text(s, x + 0.08, y + 1.02, w - 0.16, 0.18, inn["note"], size=7, color=MUTED, align=PP_ALIGN.CENTER)
        else:
            box(s, x, y, w, h, fill=c.get("fill", CARD), line=c.get("line", BORDER), name=f"Node {i+1}")
            text(s, x + 0.07, y + 0.05, w - 0.14, 0.34, c["title"], size=8.5, color=c.get("tcol", NAVY), bold=True)
            text(s, x + 0.07, y + 0.4, w - 0.14, h - 0.43, c["body"], size=7.5, color=SLATE)
        if i < len(cols) - 1: arrow(s, x + w + 0.02, y + h / 2, xs[i + 1] - 0.02, y + h / 2, w=1.25)
    # loop back from the last node to the first: next round
    ly = y + h + 0.14; x_end = xs[-1] + cols[-1]["w"] / 2; x_start = xs[0] + cols[0]["w"] / 2
    for x1, y1, x2, y2 in [(x_end, y + h, x_end, ly), (x_end, ly, x_start, ly)]:
        seg = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        seg.line.color.rgb = rgb(GREY); seg.line.width = Pt(1.25); _noshadow(seg); seg.name = "Loop line"
    arrow(s, x_start, ly, x_start, y + h + 0.02, w=1.25)
    text(s, 3.0, ly - 0.075, 4.0, 0.15, loop, size=7.5, color=MUTED, align=PP_ALIGN.CENTER, name="Loop label")
    lb = s.shapes[-1]; lb.fill.solid(); lb.fill.fore_color.rgb = rgb(WHITE)


LATEST_WORKS = [
    dict(name="E²OAL", n="1 / 2", venue="CVPR 2026 · Zong, Chi, Wang, Cui, Huang",
         title="E²OAL: Discover Unknowns, Filter, Then Rank",
         sub="Open-set active learning for image classification: the pool also holds classes nobody wants labeled",
         notes="The newest work I studied and ran. The pool contains unknown classes, so labeling them wastes money. "
               "E2OAL first learns: frozen CLIP features and K-Means discover how many unknown classes exist, and a "
               "classifier with two heads is trained, a normal head for the known classes and a Dirichlet head that also "
               "knows the discovered unknown clusters. Then it queries in two steps: a purity score from the auxiliary head, "
               "split by a three-component GMM, keeps samples that are probably known; among those, a JS-divergence score "
               "picks moderately uncertain samples. I take the filter-then-rank idea, the GMM threshold and query precision; "
               "what it lacks for my thesis is at the bottom right.",
         cols=[dict(w=1.12, stack=[("Labeled pool", "Known samples + labeled unknowns (one 'unknown' tag)"),
                                   ("Unlabeled pool", "Mix of known and unknown classes")]),
               dict(w=1.5, fill=LBLUE, title="① Discover unknowns",
                    body="Frozen CLIP ViT-B/32 features → K-Means. Number of unknown clusters û by F1-product + ternary search → pseudo-labels"),
               dict(w=2.06, inner=dict(top="ResNet-50 backbone (shared)", left=["Primary head", "CE · k known"],
                                       right=["Aux head (Dirichlet)", "EDL · k + û"], note="trained every round"),
                    title="② Dual-head classifier"),
               dict(w=1.5, fill=YEL, line=YELB, title="③ Filter: purity",
                    body="Sₚ = max known logit − max unknown logit (aux head). 3-component GMM → high-purity pool sized for target precision p* = 0.6"),
               dict(w=1.5, fill=YEL, line=YELB, title="④ Rank: informativeness",
                    body="S = JS(p, uniform) × JS(p, one-hot) on primary head: high only if moderately uncertain → top |B| = 1,500"),
               dict(w=1.0, fill=LGREEN, line=GREEN, tcol=GREEN, title="Oracle",
                    body="Labels known class, or 'unknown'; pools updated")],
         bands=[(1, 2, "STAGE 1 · LEARN THE MODEL", BLUE), (3, 4, "STAGE 2 · TWO-STEP QUERY", ORANGE), (5, 5, "HUMAN", GREEN)],
         loop="next round: labeled pool grows, target precision adapted, unknowns re-clustered",
         fig="E²OAL architecture, redrawn by me from the paper and the authors' code (query_strategies.py).",
         details=["Purity from the aux head, informativeness from the primary head: two separate jobs",
                  "GMM sets the cut per round, no hand-tuned threshold",
                  "Pool size chosen so expected knowns ≈ p* × |B|; balanced per predicted class"],
         repro=[f"CIFAR-10, 2 / 3 / 4 known classes, ResNet-50, seed 1",
                "11 rounds × 1,500 queries, ~10.5 h (3 runs in parallel)",
                "Final acc. {acc}; query precision {qp}"],
         take=["✓ Filter, then rank; GMM threshold; query precision",
               "✗ Classification only, no boxes",
               "✗ No domain shift; extra head trained each round"]),
    dict(name="PPAL", n="2 / 2", venue="CVPR 2024 · Yang, Huang, Crowley",
         title="PPAL: Calibrated Uncertainty First, Then Diversity",
         sub="Plug-and-play active learning for object detection: the detector is unchanged, only the image selection changes",
         notes="The second work: active learning for detection, and my key baseline. The detector, RetinaNet in my run, is "
               "trained on the labeled images and predicts on the unlabeled pool. Stage one, DCUS, weights each box's "
               "uncertainty by how hard its class is, so hard classes count more, sums it per image and keeps four times the "
               "budget. Stage two, CCMS, measures how similar two images are by matching each object to the most similar "
               "object of the same class in the other image; k-Means on that similarity picks diverse images. I keep the "
               "two-step structure; PPAL plus LoRA is my main baseline. What it lacks is at the bottom right.",
         cols=[dict(w=1.05, stack=[("Labeled pool", "5% at start, +2.5% per round"),
                                   ("Unlabeled pool", "Rest of VOC 07+12")]),
               dict(w=2.06, inner=dict(top="ResNet-50 + FPN backbone", left=["Cls head", "class scores"],
                                       right=["Box head", "+ difficulty d_c"], note="Any detector works (plug-and-play); RetinaNet in my run"),
                    title="RetinaNet: train, then infer"),
               dict(w=1.55, fill=LBLUE, title="① DCUS: uncertainty",
                    body="Box uncertainty × class weight w_c (higher for hard classes, from EMA difficulty d_c); sum per image → keep top 4 × budget"),
               dict(w=1.55, fill=YEL, line=YELB, title="② CCMS: similarity",
                    body="Each object matched to the most similar same-class object in the other image (cosine of box features) → image–image matrix"),
               dict(w=1.45, fill=YEL, line=YELB, title="③ k-Means++: diversity",
                    body="Cluster the 4× pool into budget-many groups (100 iterations); cluster centres = images to label"),
               dict(w=1.0, fill=LGREEN, line=GREEN, tcol=GREEN, title="Oracle",
                    body="Labels the selected images (boxes + classes)")],
         bands=[(1, 1, "DETECTOR", NAVY), (2, 2, "STAGE 1 · UNCERTAINTY", BLUE), (3, 4, "STAGE 2 · DIVERSITY", ORANGE), (5, 5, "HUMAN", GREEN)],
         loop="next round: retrain the detector on all labels (26 epochs), predict again",
         fig="PPAL architecture, redrawn by me from the paper and the authors' code (DCUS / diversity samplers).",
         details=["w_c = 1 + αβ·log(1 + γ·d_c), γ = e^(1/α) − 1",
                  "α = 0.3, β = 0.2, so w_c runs from 1 to 1.2",
                  "Only boxes with score ≥ 0.05 (authors' config); pool ratio δ = 4",
                  "k-Means starts from farthest-point centres; each centre = most central image of its cluster"],
         repro=["VOC 07+12 (16,551 img) → VOC07 test, RetinaNet R-50",
                "7 rounds, 5% → 20% labels, 26 epochs/round, ~17.5 h",
                "mAP@50 {p0} → {p1}"],
         take=["✓ Uncertainty pool, then a second step; my key baseline (+ LoRA)",
               "✗ One fixed domain, closed-set detector",
               "✗ No forgetting, no FPS analysis"])]

for w in LATEST_WORKS:
    s = new_slide(w["notes"])
    header(s, f"05 · Latest Two Works · {w['n']}  ·  {w['venue']}", w["title"], w["sub"])
    arch_diagram(s, w["cols"], w["bands"], w["loop"])
    caption(s, 0.33, 3.17, 9.34, f"Figure 1{'ab'[LATEST_WORKS.index(w)]}.", w["fig"], h=0.2)
    acc = " / ".join(f"{float(E2[k][-1]['accuracy']):.1f}" for k in "234")
    qp = " / ".join(f"{float(E2[k][-1]['query_precision']):.2f}" for k in "234")
    cards = [("HOW IT WORKS: KEY DETAILS", BLUE, w["details"]),
             ("MY RUN: AUTHORS' CODE, RTX 3060", GREEN, [t.format(acc=acc, qp=qp, p0=PPAL[0], p1=PPAL[-1]) for t in w["repro"]]),
             ("FOR MY THESIS: TAKE ✓ / LACKS ✗", ORANGE, w["take"])]
    for i, (head, col, items) in enumerate(cards):
        x = 0.33 + i * 3.18
        box(s, x, 3.45, 2.98, 1.45, fill=(LBLUE if i == 2 else CARD), name=f"Detail card {i+1}")
        text(s, x + 0.14, 3.53, 2.75, 0.2, head, size=8.5, color=col, bold=True)
        text(s, x + 0.14, 3.78, 2.75, 1.1, [{"runs": [t], "bullet": col} for t in items], size=9, color=NAVY, spacing=3)

# ================================================================ 06 MY TAKE
s = new_slide(
    "My take. The gap: nobody combines label selection, cheap adaptation and forgetting-aware evaluation for a real-time "
    "open-vocabulary detector over a sequence of domains. My method loops over each new domain: frozen YOLO-World predicts, a "
    "two-step selection picks the 2 to 10 percent to label, a small LoRA adapter per domain is trained on the heads only, and "
    "every earlier domain is re-tested. My hypotheses are on the right; my first results already support the motivation.")
header(s, "06 · My Take on the Problem", "Label Few, Adapt Small, Forget Nothing",
       "DIAA loop, repeated for every new camera or condition; orange = thesis contribution")
steps = [("video", BLUE, "New domain", "Unlabeled images arrive"),
         ("snow", BLUE, "Frozen YOLO-World", "Backbone + text encoder frozen"),
         ("target", ORANGE, "Two-step selection", "① Filter useless ② Rank"),
         ("tag", BLUE, "Label 2–10%", "Only the top images"),
         ("puzzle", ORANGE, "Domain LoRA", "Adapter on heads only"),
         ("chart", ORANGE, "Test all domains", "mAP, forgetting, FPS")]
SW = 9.34 / 6
for i, (ic, col, head, desc) in enumerate(steps):
    cx = 0.33 + SW * i + SW / 2
    icon(s, ic, cx - 0.26, 1.42, 0.52, fill=col)
    if i < 5: arrow(s, cx + 0.35, 1.68, cx + SW - 0.35, 1.68)
    text(s, cx - SW / 2 + 0.05, 2.0, SW - 0.1, 0.22, head, size=10.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(s, cx - SW / 2 + 0.1, 2.23, SW - 0.2, 0.25, desc, size=9.5, color=SLATE, align=PP_ALIGN.CENTER)
take = [("GAP I FOCUS ON", BLUE, ["Label selection + cheap adaptation + forgetting check, together",
                                  "On a real-time open-vocabulary detector",
                                  "Over a sequence of camera / condition domains"]),
        ("HYPOTHESES (TESTED IN THESIS-II)", ORANGE, ["H1: two-step selection beats one-step and PPAL at the same budget",
                                                      "H2: per-domain LoRA on the heads keeps real-time FPS",
                                                      "H3: separate adapters forget less than one shared adapter"]),
        ("EARLY EVIDENCE (MY RUNS)", GREEN, [f"Night and fog cost 6–8 mAP@50 for every model size",
                                             f"Zero-shot scores are low: F1 {FS['calibration']['f1_at_default_025']:.2f} → {FS['calibration']['f1_at_chosen']:.2f} after recalibrating",
                                             "So selection must be domain-aware, not a fixed threshold"])]
for i, (head, col, items) in enumerate(take):
    x = 0.33 + i * 3.18
    box(s, x, 2.68, 2.98, 2.17, fill=(LBLUE if i == 1 else CARD), line=BORDER, name=f"Take {i+1}")
    text(s, x + 0.18, 2.8, 2.65, 0.22, head, size=9, color=col, bold=True)
    text(s, x + 0.18, 3.08, 2.68, 1.7, [{"runs": [t], "bullet": col} for t in items], size=10, color=NAVY, spacing=4)

# ================================================================ 07 REPRODUCED
p0, p1 = PPAL[0], PPAL[-1]
e2_final = {k: v[-1] for k, v in E2.items()}
s = new_slide(
    "Three existing methods, all run by me on my RTX 3060. For PPAL and E2OAL I ran the authors' code. For YOLO-World I ran "
    "the existing Ultralytics code; the dataset conversion, the domain split and the evaluation protocol are my own code. "
    "I did not implement the three methods myself. The key result of each is in the coloured box.")
header(s, "07 · Reproduced Results from Existing Methods", "Three Existing Methods I Ran Myself",
       "I ran the authors' / existing code for all three; I did not implement the methods myself")
rep = [("PPAL", "CVPR 2024", "I ran the authors' code (MMDetection)",
        [("Data", "VOC 07+12 trainval → VOC07 test"), ("Model", "RetinaNet R-50, 26 epochs per round"),
         ("Budget", "5% → 20% labels, 7 rounds (+2.5% each)"), ("Time", "~17.5 h, RTX 3060")],
        f"{p0} → {p1}", "mAP@50 with 5% → 20% labels"),
       ("E²OAL", "CVPR 2026", "I ran the authors' code",
        [("Data", "CIFAR-10 open-set, 2 / 3 / 4 known classes"), ("Model", "ResNet-50, 11 rounds × 1,500 queries"),
         ("Seed", "1 (the authors' default)"), ("Time", "3 runs in parallel, ~10.5 h")],
        " / ".join(f"{float(e2_final[k]['accuracy']):.1f}" for k in "234"), "final accuracy (%), 2 / 3 / 4 known classes"),
       ("YOLO-World-v2", "CVPR 2024", "I ran the existing Ultralytics code",
        [("Data", "My BDD100K + Cityscapes eval sets"), ("Model", "S / L / X, zero-shot, FP16, 640 px"),
         ("Setup", "Conversion, split, protocol = my code"), ("Time", "~9 min for all 15 evaluations")],
        f"{d1['mAP50']:.1f} → {d2['mAP50']:.1f}", "mAP@50, L model, day → night")]
for i, (name, venue, who, facts, big, lab) in enumerate(rep):
    x = 0.33 + i * 3.18
    box(s, x, 1.42, 2.98, 3.22, name=f"Reproduced {i+1}")
    text(s, x + 0.18, 1.53, 2.7, 0.28, [[(name, {"bold": True, "color": NAVY, "size": 13}), ("  " + venue, {"color": MUTED, "size": 9})]], size=10)
    box(s, x + 0.18, 1.86, 2.62, 0.3, fill=LGREEN, line=None, radius=0.15, name=f"Who ran {i+1}")
    text(s, x + 0.18, 1.86, 2.62, 0.3, who, size=9, color=GREEN, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    for k, (kk, vv) in enumerate(facts):
        y = 2.26 + k * 0.33
        text(s, x + 0.18, y, 0.6, 0.32, kk, size=9, color=MUTED, bold=True)
        text(s, x + 0.78, y, 2.05, 0.34, vv, size=9.5, color=NAVY)
    box(s, x + 0.18, 3.6, 2.62, 0.9, fill=NAVY, line=None, name=f"Result {i+1}")
    text(s, x + 0.18, 3.64, 2.62, 0.5, big, size=(19 if i != 1 else 16), color=GOLD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 4.12, 2.48, 0.36, lab, size=9, color=LIGHT, align=PP_ALIGN.CENTER)
text(s, 0.33, 4.74, 9.34, 0.25, [[("My own code: ", {"bold": True, "color": NAVY}),
     ("data audit, dataset conversion, domain split, evaluation, latency and figure scripts (scripts/00–05 in the repo).", {})]], size=9, color=SLATE)

# ================================================================ 08 QUANT 1: ZERO-SHOT TABLE
SETS = [("bdd_d1_day_clear_val", "D1 BDD Day / Clear"), ("bdd_d2_night_val", "D2 BDD Night"),
        ("cityscapes_val", "Cityscapes clear (ref.)"), ("foggy_cityscapes_b002_val", "D3 Foggy Cityscapes"),
        ("bdd_d3_rain_val", "BDD Rain/Overcast (tested, not used)")]
s = new_slide(
    "The main quantitative table: zero-shot YOLO-World on every evaluation set, three model sizes, two metrics. Night and fog "
    "are the hard domains, with drops of six to eight points that do not shrink for larger models. "
    "The last row is rain/overcast: it scored above daytime, so it is not a real shift and fog is used instead.")
header(s, "08 · Quantitative Results", "Night and Fog Cost Zero-Shot YOLO-World 6–8 mAP",
       "Lower bound of the thesis: no training, text prompts = class names")
hdr = ["Evaluation set", "Images"] + [f"{m}  mAP@50" for m in "SLX"] + [f"{m}  @50:95" for m in "SLX"]
rows = [hdr]
for k, lab in SETS:
    r = [lab, f"{zs('L', k)['n_images']:,}"] + [f"{zs(m, k)['mAP50']:.1f}" for m in "SLX"] + [f"{zs(m, k)['mAP50_95']:.1f}" for m in "SLX"]
    rows.append(r)
gap_n = [round(zs(m, SETS[1][0])["mAP50"] - zs(m, SETS[0][0])["mAP50"], 1) for m in "SLX"]
gap_f = [round(zs(m, SETS[3][0])["mAP50"] - zs(m, SETS[2][0])["mAP50"], 1) for m in "SLX"]
rows.append(["Night gap (D2 − D1)", ""] + [f"{v:+.1f}" for v in gap_n] + ["", "", ""])
rows.append(["Fog gap (D3 − clear)", ""] + [f"{v:+.1f}" for v in gap_f] + ["", "", ""])
st = {(5, None): {"color": MUTED}, (6, None): {"fill": LRED, "bold": True, "color": RED}, (7, None): {"fill": LRED, "bold": True, "color": RED}}
table(s, 0.33, 1.42, 9.34, rows, [2.92, 0.7, 0.92, 0.92, 0.92, 0.98, 0.98, 1.0], rowh=0.3, size=10, name="Table 2", styles=st)
caption(s, 0.33, 3.92, 9.34, "Table 2.",
        "Zero-shot YOLO-World-v2 on val sets (my runs). imgsz 640, FP16, conf 0.001, IoU 0.7, batch 16, seed 0, RTX 3060. "
        "Results: results/zero_shot/zero_shot.json.")
box(s, 0.33, 4.33, 9.34, 0.55, fill=YEL, line=YELB, name="Table 2 analysis")
text(s, 0.5, 4.33, 9.05, 0.55, [[("ANALYSIS  ", {"bold": True, "color": ORANGE}),
     (f"The gap does not shrink as the model grows (night {gap_n[0]:+.1f} / {gap_n[1]:+.1f} / {gap_n[2]:+.1f}). "
      "Scaling up is not the answer; adapting to each domain is. Rain/overcast scored above day, so it is not a real shift.",
      {"color": NAVY})]], size=10, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 09 QUANT 2: PPAL + E2OAL
s = new_slide(
    f"The two active-learning methods I reproduced. PPAL on Pascal VOC climbs from {p0} to {p1} mAP as labels grow from 5 to 20 "
    f"percent; most of the gain is in the first round. E2OAL on CIFAR-10 reaches above 95 percent accuracy, but its query precision "
    "stays around 0.6 to 0.7: a third of the queried samples are wasted on unknown classes even with a filter. That is why I "
    "report query precision for my own selection.")
header(s, "08 · Quantitative Results", "Active-Learning Baselines Reproduced: PPAL and E²OAL",
       "Label efficiency of PPAL on Pascal VOC, and accuracy vs. query precision of E²OAL on CIFAR-10 (my runs)")
cd = CategoryChartData(); cd.categories = [f"{p:g}%" for p in PPAL_PCT]; cd.add_series("PPAL (RetinaNet R-50)", PPAL)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.33), Inches(1.38), Inches(4.6), Inches(2.15), cd); gf.name = "Figure 2 chart"
ch = gf.chart; style_chart(ch); ch.has_legend = False
ch.has_title = True; ch.chart_title.text_frame.text = "PPAL: mAP@50 on VOC07 test vs. labeled share"
tp = ch.chart_title.text_frame.paragraphs[0]; tp.runs[0].font.size = Pt(10); tp.runs[0].font.bold = True; tp.runs[0].font.color.rgb = rgb(NAVY)
ser = ch.plots[0].series[0]; ser.format.line.color.rgb = rgb(BLUE); ser.format.line.width = Pt(2.25); ser.smooth = False
ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 7
ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(BLUE); ser.marker.format.line.color.rgb = rgb(BLUE)
pl = ch.plots[0]; pl.has_data_labels = True; dl = pl.data_labels; dl.number_format = "0.0"; dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.ABOVE; dl.font.size = Pt(9); dl.font.color.rgb = rgb(NAVY)
va = ch.value_axis; va.minimum_scale = 35; va.maximum_scale = 75; va.major_unit = 10
va.major_gridlines.format.line.color.rgb = rgb(BORDER); va.format.line.fill.background(); va.tick_labels.font.size = Pt(9)
ch.category_axis.tick_labels.font.size = Pt(9); ch.category_axis.format.line.color.rgb = rgb(LIGHT)
rows = [["Round", "1", "2", "3", "4", "5", "6", "7"], ["Labeled"] + [f"{p:g}%" for p in PPAL_PCT], ["mAP@50"] + [f"{v:.1f}" for v in PPAL],
        ["Gain", "—"] + [f"+{PPAL[i] - PPAL[i-1]:.1f}" for i in range(1, 7)]]
table(s, 0.33, 3.58, 4.6, rows, [0.8] + [0.543] * 7, rowh=0.24, size=9, name="Table 3",
      styles={(3, 1): {"bold": True}, (3, 2): {"fill": LGREEN, "bold": True, "color": GREEN}})
caption(s, 0.33, 4.6, 4.6, "Figure 2 / Table 3.", "PPAL, authors' code: biggest gain in round 1.", h=0.2)
rows = [["Known classes", "Round 1 acc. (%)", "Final acc. (%)", "Final query precision"]]
for k in "234":
    rows.append([k, f"{float(E2[k][0]['accuracy']):.1f}", f"{float(E2[k][-1]['accuracy']):.2f}", f"{float(E2[k][-1]['query_precision']):.2f}"])
table(s, 5.13, 1.42, 4.54, rows, [1.05, 1.15, 1.07, 1.27], rowh=0.34, size=9.5, name="Table 4",
      styles={(i, 3): {"fill": YEL, "bold": True} for i in range(1, 4)})
caption(s, 5.13, 2.85, 4.54, "Table 4.", "E²OAL, authors' code, CIFAR-10 open-set, 11 rounds × 1,500 queries, ResNet-50, seed 1.")
box(s, 5.13, 3.33, 4.54, 1.45, fill=NAVY, line=None, name="Quant 2 analysis")
text(s, 5.3, 3.43, 4.2, 0.22, "WHAT THIS TELLS ME", size=9.5, color=GOLD, bold=True)
text(s, 5.3, 3.7, 4.25, 1.1, [{"runs": [f"PPAL: the first +2.5% labels give +{PPAL[1]-PPAL[0]:.1f} mAP; a 2–10% budget per domain captures most of the value"], "bullet": GOLD},
                              {"runs": ["E²OAL: even with a filter, 30–40% of queries are wasted → I will report query precision"], "bullet": GOLD}],
     size=10, color=WHITE, spacing=4)

# ================================================================ 14 HARDWARE & COMPUTE
s = new_slide(
    "Hardware and cost. Everything runs on one RTX 3060 with 12 GB, which is the floor in my proposal. The two active-learning "
    "reproductions took about 17 and 10 hours; all YOLO-World evaluations together take under 20 minutes. On speed: at batch "
    "one, small and large models are limited by the CPU on this machine, so I report both latency and GPU throughput.")
header(s, "08 · Quantitative Results · Hardware & Compute", "One 12 GB GPU: Every Result Here Runs on an RTX 3060",
       "Wall-clock times measured on this machine; speed of the three YOLO-World sizes")
box(s, 0.33, 1.42, 2.9, 3.25, name="Hardware card")
icon(s, "cogs", 0.5, 1.55, 0.4, fill=BLUE, pad=0.25)
text(s, 1.0, 1.55, 2.1, 0.4, "HARDWARE & SOFTWARE", size=9.5, color=BLUE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.5, 2.07, 2.6, 2.7, [{"runs": [("GPU  ", {"bold": True}), "NVIDIA RTX 3060, 12 GB"], "bullet": BLUE},
                              {"runs": [("CPU  ", {"bold": True}), "Xeon E5-2699C v4, 32 threads, 31 GB RAM"], "bullet": BLUE},
                              {"runs": [("Stack  ", {"bold": True}), "Python 3.12, PyTorch 2.15 (CUDA 13.2), Ultralytics 8.4.226"], "bullet": BLUE},
                              {"runs": [("PPAL  ", {"bold": True}), "authors' MMDetection environment"], "bullet": BLUE},
                              {"runs": [("Data  ", {"bold": True}), "~37 GB of public archives"], "bullet": BLUE}], size=9.5, color=NAVY, spacing=4)
rows = [["Experiment", "Setting", "Wall time"],
        ["PPAL reproduction", "VOC, 7 rounds, RetinaNet R-50", "~17.5 h"],
        ["E²OAL reproduction", "CIFAR-10, 3 runs × 11 rounds", "~10.5 h"],
        ["Zero-shot S / L / X", "5 sets, 15 evaluations", "~9 min"],
        ["Per-condition analysis", "8 BDD subsets, model L", "~3 min"],
        ["Qualitative + failures", "~5,000 images + calibration", "~4.5 min"]]
table(s, 3.43, 1.42, 6.24, rows, [2.0, 2.94, 1.3], rowh=0.27, size=9.5, name="Table 5")
rows = [["Model", "Params", "Batch-1 latency", "Batch-1 FPS", "GPU ms/img, b16"]]
for m in "SLX":
    rows.append([f"YOLO-World-v2-{m}", f"{LAT[m]['params_M']} M", f"{LAT[m]['b1_ms']:.1f} ms", f"{LAT[m]['b1_fps']:.0f}", f"{LAT[m]['b16_ms_per_img']:.1f}"])
table(s, 3.43, 3.15, 6.24, rows, [1.7, 0.9, 1.25, 1.05, 1.34], rowh=0.27, size=9.5, name="Table 6")
caption(s, 3.43, 4.3, 6.24, "Tables 5–6.",
        "FP16, 640 px, forward pass only. At batch 1, S and L are limited by the CPU on this machine (GPU 30–66% busy); "
        "batch 16 shows the true GPU cost. results/zero_shot/latency.json.", h=0.55)

# ================================================================ 10 QUALITATIVE
s = new_slide(
    "Qualitative results from zero-shot YOLO-World-L. White boxes are ground truth, coloured boxes are predictions, red boxes "
    "are missed objects. In daylight most cars are found; at night only nearby cars and lit signs survive. The fog pair is the "
    "same street: near cars are still found, far objects disappear. The images are picked by a fixed rule in my script, not by hand.")
header(s, "09 · Qualitative Results", "What the Detector Sees: Day, Night and Fog",
       "Zero-shot YOLO-World-v2-L · white = ground truth · coloured = prediction · red = missed object")
Q = RES / "qualitative"
IW = 2.6
for k, (f, lab) in enumerate([("example_bdd_d1_day_clear_val.jpg", "D1 day: small, distant cars are the misses"),
                              ("example_bdd_d2_night_val.jpg", "D2 night: tail-light-only cars are missed")]):
    y = 1.42 + k * 1.72
    picture(s, Q / f, 0.33, y, IW, f"Qualitative {k+1}")
    text(s, 0.33, y + IW * 9 / 16 + 0.03, IW, 0.2, lab, size=9, color=SLATE)
for k, (f, lab) in enumerate([("clear_vs_fog_clear.jpg", "Cityscapes clear (reference)"),
                              ("clear_vs_fog_fog.jpg", "D3 fog, same scene: far objects vanish")]):
    y = 1.42 + k * 1.56
    picture(s, Q / f, 3.13, y, IW, f"Qualitative {k+3}")
    text(s, 3.13, y + IW / 2 + 0.03, IW, 0.2, lab, size=9, color=SLATE)
box(s, 5.93, 1.42, 3.74, 2.85, name="Qualitative notes")
text(s, 6.1, 1.55, 3.4, 0.22, "OBSERVATIONS", size=9.5, color=BLUE, bold=True)
text(s, 6.1, 1.85, 3.45, 2.35, [{"runs": ["Large, near objects are found in every domain"], "bullet": BLUE},
                               {"runs": ["Misses grow with distance, darkness and fog"], "bullet": BLUE},
                               {"runs": ["Fog removes the far half of the scene: the shift is in the image, not in the labels"], "bullet": BLUE},
                               {"runs": [f"Threshold {FS['conf_threshold']} chosen on D1 train images (best F1), never on test"], "bullet": BLUE}],
     size=10, color=NAVY, spacing=5)
caption(s, 5.93, 4.35, 3.74, "Figure 3.", "results/qualitative/, from scripts/03_qualitative.py. Fixed rule: first val image with 8–20 objects; fog pair: first scene with 15–30.", h=0.5)

# ================================================================ 11 FAILURES & LIMITATIONS
mr = FS["night_miss_rate_by_class"]
cls_sorted = sorted(mr, key=lambda c: mr[c])
s = new_slide(
    "Failure cases. On the left, the worst night image: the cars are only headlights. On the right, the share of missed objects "
    "at night per class. Rider and train are never found, traffic lights mostly missed. Four limitations of zero-shot detection "
    "follow, and each one points to part of my method: domain-aware selection, negative prompts, and adapters.")
header(s, "09 · Qualitative Results · Failure Cases", "Zero-Shot Fails on Small, Dark, Ambiguous Objects",
       f"Miss rate = share of ground-truth objects with no same-class prediction at IoU ≥ 0.5 (threshold {FS['conf_threshold']})")
picture(s, Q / "failure_1.jpg", 0.33, 1.42, 4.3, "Failure 1")
caption(s, 0.33, 1.42 + 4.3 * 9 / 16 + 0.03, 4.3, "Figure 4.", "Worst D2 night image (fixed rule): cars visible only as lights.", h=0.2)
cd = CategoryChartData(); cd.categories = cls_sorted; cd.add_series("Night miss rate", [round(mr[c] * 100, 1) for c in cls_sorted])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(4.83), Inches(1.38), Inches(4.84), Inches(2.3), cd); gf.name = "Figure 5 chart"
ch = gf.chart; style_chart(ch); ch.has_legend = False
ch.has_title = True; ch.chart_title.text_frame.text = f"Missed objects at night (%), {FS['night_images_used']:,} images"
tp = ch.chart_title.text_frame.paragraphs[0]; tp.runs[0].font.size = Pt(10); tp.runs[0].font.bold = True; tp.runs[0].font.color.rgb = rgb(NAVY)
pl = ch.plots[0]; pl.gap_width = 45; pl.has_data_labels = True; dl = pl.data_labels; dl.number_format = "0"; dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END; dl.font.size = Pt(8.5); dl.font.color.rgb = rgb(NAVY)
ser = pl.series[0]
for i, c in enumerate(cls_sorted):
    pt = ser.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(RED if mr[c] >= 0.75 else GREY)
va = ch.value_axis; va.minimum_scale = 0; va.maximum_scale = 110; va.has_major_gridlines = False; va.visible = False
ch.category_axis.tick_labels.font.size = Pt(9); ch.category_axis.format.line.color.rgb = rgb(LIGHT)
lim = [("Poor calibration", f"Correct boxes score 0.05–0.2; default 0.25 hides them (F1 {FS['calibration']['f1_at_default_025']:.2f} vs {FS['calibration']['f1_at_chosen']:.2f})"),
       ("Small objects", "A few pixels off drops IoU below 0.5; far cars dominate misses"),
       ("False positives", "Own car hood → 'car', shop front → 'bus' (Fig. 3, day)"),
       ("Ambiguous prompt", "'rider' never matched: confused with person / bicycle")]
for i, (h, d) in enumerate(lim):
    x = 0.33 + i * 2.36
    box(s, x, 4.12, 2.2, 0.72, fill=(LRED if i < 2 else CARD), line=BORDER, name=f"Limitation {i+1}")
    text(s, x + 0.12, 4.16, 2.0, 0.2, h, size=9.5, color=RED, bold=True)
    text(s, x + 0.12, 4.36, 2.0, 0.46, d, size=8.5, color=NAVY)
caption(s, 4.83, 3.72, 4.84, "Figure 5.", f"failure_stats.json. Mean per-image miss rate: day {FS['day_mean_miss_rate']:.0%}, night {FS['night_mean_miss_rate']:.0%} (images with ≥ 8 objects).", h=0.36)

# ================================================================ 12 EXPERIMENTS & PROGRESS
s = new_slide(
    "What I did so far, what worked and what did not. The data pipeline is complete and audited. Night and fog give a clear gap, "
    "and the evaluation is exactly reproducible. Four things did not work at first; for each I found the reason and fixed it, "
    "and the D3 domain changed because of it.")
header(s, "10 · Your Experiments & Progress", "What I Did, What Worked, What Did Not",
       "Phase 1 of the thesis plan (1–14 Dec): data pipeline and zero-shot baselines")
cols = [("check", BLUE, "DONE", [
            "Downloaded + audited BDD100K (100K img), Cityscapes, Foggy (3 β): all decode, labels 1:1",
            "Converted to one 10-class format; built domain splits",
            "Zero-shot S / L / X on 5 sets (15 runs)",
            "Per-condition breakdown (8 BDD conditions)",
            "Latency + throughput, qualitative + failure figures"]),
        ("flag", GREEN, "WORKED", [
            "Night and fog give a clear 6–8 mAP gap",
            "Re-running S gave identical mAP: evaluation is deterministic",
            "Figures chosen by a fixed rule, not by hand",
            "Scripts save after every step and keep old results"]),
        ("redo", ORANGE, "DID NOT WORK → FIX", [
            "Rain/overcast gave no drop → D3 is now Foggy Cityscapes",
            "Default threshold 0.25 hid most boxes → calibrated on D1 train",
            "First latency script timed Python overhead → fixed, two measures",
            "BDD 2020 labels unavailable → original 2018 labels"])]
for i, (ic, col, head, items) in enumerate(cols):
    x = 0.33 + i * 3.18
    box(s, x, 1.42, 2.98, 3.43, fill=(YEL if i == 2 else CARD), line=(YELB if i == 2 else BORDER), name=f"Progress {i+1}")
    icon(s, ic, x + 0.18, 1.55, 0.42, fill=col)
    text(s, x + 0.72, 1.55, 2.1, 0.42, head, size=11, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.18, 2.1, 2.68, 2.7, [{"runs": [t], "bullet": col} for t in items], size=9.5, color=NAVY, spacing=4)

# ================================================================ 13 ANALYSIS
conds = [("day_clear", "Day clear (D1)"), ("day_overcast", "Day overcast"), ("day_rainy", "Day rainy"), ("day_snowy", "Day snowy"),
         ("dawn_dusk_any", "Dawn / dusk"), ("night_rainy", "Night rainy"), ("night_clear", "Night clear")]
s = new_slide(
    "What the results mean. Left: the same model on each BDD condition. Overcast and rain score higher than clear day, only "
    "night really hurts, so domains must be chosen by measurement, not by weather tags. A bigger model is not the fix: X gains "
    "about two points but keeps the same night gap and is much slower on the GPU. PPAL gains most in its first round, which "
    "supports a small label budget per domain. The limitations of this evidence are at the bottom.")
header(s, "11 · Analysis", "What the Results Mean",
       "Why some conditions hurt and others do not, and what that means for the method")
cd = CategoryChartData(); cd.categories = [l for _, l in conds]; cd.add_series("mAP@50", [WB[c]["mAP50"] for c, _ in conds])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.33), Inches(1.38), Inches(4.5), Inches(2.95), cd); gf.name = "Figure 6 chart"
ch = gf.chart; style_chart(ch); ch.has_legend = False
ch.has_title = True; ch.chart_title.text_frame.text = "YOLO-World-L zero-shot mAP@50 per BDD condition"
tp = ch.chart_title.text_frame.paragraphs[0]; tp.runs[0].font.size = Pt(10); tp.runs[0].font.bold = True; tp.runs[0].font.color.rgb = rgb(NAVY)
pl = ch.plots[0]; pl.gap_width = 45; pl.has_data_labels = True; dl = pl.data_labels; dl.number_format = "0.0"; dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END; dl.font.size = Pt(8.5); dl.font.color.rgb = rgb(NAVY)
base = WB["day_clear"]["mAP50"]
for i, (c, _) in enumerate(conds):
    pt = pl.series[0].points[i]; pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = rgb(BLUE if c == "day_clear" else (RED if WB[c]["mAP50"] < base - 3 else GREY))
va = ch.value_axis; va.minimum_scale = 0; va.maximum_scale = 55; va.visible = False; va.has_major_gridlines = False
ch.category_axis.tick_labels.font.size = Pt(9); ch.category_axis.reverse_order = True; ch.category_axis.format.line.color.rgb = rgb(LIGHT)
caption(s, 0.33, 4.36, 4.5, "Figure 6.", f"BDD100K val split by weather / time tags (n = {min(WB[c]['n_images'] for c, _ in conds)}–{max(WB[c]['n_images'] for c, _ in conds):,} images; day-foggy has only 5 and is left out).")
ins = [("1", "Shift is condition-specific",
        f"Night −{base - WB['night_clear']['mAP50']:.1f} and fog −{round(cs['mAP50'] - fg['mAP50'], 1)} hurt; overcast (+{WB['day_overcast']['mAP50'] - base:.1f}) and rain (+{WB['day_rainy']['mAP50'] - base:.1f}) do not. Choose domains by measurement."),
       ("2", "Scaling is not the fix",
        f"X adds {zs('X','bdd_d1_day_clear_val')['mAP50'] - d1['mAP50']:.1f} mAP on day, keeps the {gap_n[2]:+.1f} night gap, and needs {LAT['X']['b16_ms_per_img']:.0f} vs {LAT['L']['b16_ms_per_img']:.0f} ms/img GPU time."),
       ("3", "Few labels go far",
        f"PPAL's first +2.5% labels give +{PPAL[1]-PPAL[0]:.1f} mAP, later rounds ≤ +4.5: a 2–10% budget per domain is enough to test.")]
for i, (n, h, d) in enumerate(ins):
    y = 1.42 + i * 0.93
    box(s, 5.03, y, 4.64, 0.83, name=f"Insight {i+1}")
    text(s, 5.15, y + 0.1, 0.35, 0.35, n, size=16, color=ORANGE, bold=True)
    text(s, 5.5, y + 0.07, 4.05, 0.22, h, size=10.5, color=NAVY, bold=True)
    text(s, 5.5, y + 0.3, 4.08, 0.5, d, size=9, color=SLATE)
box(s, 5.03, 4.25, 4.64, 0.62, fill=YEL, line=YELB, name="Analysis limitations")
text(s, 5.15, 4.25, 4.45, 0.62, [[("LIMITATIONS  ", {"bold": True, "color": ORANGE}),
     ("Fog is synthetic and D3 also changes the dataset; condition subsets differ in scene mix; labels are simulated; one GPU.", {"color": NAVY})]],
     size=9, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 15 NEXT STEPS
s = new_slide(
    "Next steps. Phase two: LoRA adapters on the detection heads, and check FPS straight away. Phase three: the selection "
    "pilot on night, one-step against two-step, with query precision. Phase four: all domains in sequence with forgetting and "
    "the ablations. Open items are on the right, including possibly reproducing one more recent work if time allows.")
header(s, "12 · Next Steps", "Next: Adapters, the Active Loop, All Domains in Order",
       "What remains for Thesis-II")
nxt = [("puzzle", "Phase 2 · 15–28 Dec", "LoRA adapters on the detection heads",
        "One adapter per domain; measure FPS and memory right away (risk: LoRA slows the detector)."),
       ("target", "Phase 3 · 29 Dec – 18 Jan", "Two-step selection pilot, then the loop",
        "Pilot on D2 night: one-step vs. two-step, check query precision; label-efficiency curves at 2/5/8/10%."),
       ("chart", "Phase 4 · 19 Jan – 8 Feb", "All domains D1 → D4 + ablations",
        "Forgetting (backward transfer), PPAL + LoRA baseline, one- vs. two-step, LoRA vs. full fine-tune.")]
for i, (ic, ph, h, d) in enumerate(nxt):
    y = 1.42 + i * 1.17
    box(s, 0.33, y, 5.9, 1.05, name=f"Next {i+1}")
    icon(s, ic, 0.5, y + 0.22, 0.6, fill=(ORANGE if i == 1 else BLUE))
    text(s, 1.3, y + 0.1, 4.8, 0.2, ph.upper(), size=9, color=ORANGE, bold=True)
    text(s, 1.3, y + 0.32, 4.8, 0.24, h, size=11.5, color=NAVY, bold=True)
    text(s, 1.3, y + 0.58, 4.8, 0.45, d, size=9.5, color=SLATE)
box(s, 6.43, 1.42, 3.24, 3.33, fill=NAVY, line=None, name="Open items")
text(s, 6.6, 1.55, 2.9, 0.22, "OPEN ITEMS", size=9.5, color=GOLD, bold=True)
text(s, 6.6, 1.85, 2.95, 2.85, [{"runs": [("D4 definition: ", {"bold": True, "color": WHITE}), ("GPS region or scene rule; measure its gap first", {})], "bullet": GOLD},
                                {"runs": [("Calibration: ", {"bold": True, "color": WHITE}), ("selection must not rely on a fixed score threshold", {})], "bullet": GOLD},
                                {"runs": [("One more recent work: ", {"bold": True, "color": WHITE}), ("may be reproduced and added if time allows", {})], "bullet": GOLD},
                                {"runs": [("Proposal update: ", {"bold": True, "color": WHITE}), ("D3 fog, 2–10% budget, PPAL baseline", {})], "bullet": GOLD}],
     size=10, color=LIGHT, spacing=6)

# ================================================================ 16 TIMELINE
s = new_slide(
    "The Thesis-II timeline: thirteen weeks from 1 December to the end of February. The dashed line marks where I am today. "
    "Phase one is almost done: data and zero-shot baselines are finished. Contingency: if the active loop is not done by "
    "18 January, I drop the fourth domain; three domains with a full forgetting analysis is still a complete result.")
header(s, "13 · Timeline", "Thesis-II Plan: December 2026 to February 2027",
       "1 Dec 2026 → 28 Feb 2027  ·  paper ready ahead of ICCV 2027 (~7 Mar)  ·  stretch goals off the critical path")
X0, X1 = 3.35, 9.62
START = date(2026, 12, 1); END = date(2027, 3, 1); SPAN = (END - START).days
def dx(d): return X0 + (d - START).days / SPAN * (X1 - X0)
RY0, RP, RH2, NROW = 1.8, 0.37, 0.28, 7
GRID_END = RY0 + NROW * RP - 0.06
text(s, X0 + 0.05, 1.42, 1.0, 0.24, "December", size=9.5, color=MUTED, bold=True)
for d, m in [(date(2027, 1, 1), "January"), (date(2027, 2, 1), "February")]:
    x = dx(d)
    g = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(1.42), Inches(x), Inches(GRID_END))
    g.line.color.rgb = rgb(BORDER); g.line.width = Pt(0.75); _noshadow(g)
    text(s, x + 0.05, 1.42, 1.0, 0.24, m, size=9.5, color=MUTED, bold=True)
for k in range(1, 14):
    x = dx(date.fromordinal(START.toordinal() + 7 * (k - 1)))
    text(s, x, 1.62, 6.27 / 13, 0.16, f"W{k}", size=8, color=GREY, align=PP_ALIGN.CENTER)
phases = [("1", "Data pipeline + zero-shot baselines ✓", date(2026, 12, 1), date(2026, 12, 14), "1–14 Dec", GREEN),
          ("2", "LoRA adapters on heads + FPS check", date(2026, 12, 15), date(2026, 12, 28), "15–28 Dec", BLUE),
          ("3", "Two-step active loop + efficiency curves", date(2026, 12, 29), date(2027, 1, 18), "29 Dec – 18 Jan", BLUE),
          ("4", "All domains in order, forgetting, ablations", date(2027, 1, 19), date(2027, 2, 8), "19 Jan – 8 Feb", BLUE),
          ("5", "Paper drafting (parallel) + final results", date(2027, 1, 26), date(2027, 2, 15), "26 Jan – 15 Feb", NAVY),
          ("6", "Supervisor review, formatting, final polish", date(2027, 2, 16), date(2027, 2, 28), "16–28 Feb", ORANGE),
          ("S", "Stretch: slow drift / new classes", date(2027, 2, 9), date(2027, 2, 28), "if time remains", None)]
for i, (n, lab, a, b, lbl, col) in enumerate(phases):
    y = RY0 + i * RP
    if i % 2 == 0: box(s, 0.33, y - 0.045, X1 - 0.33 + 0.05, RP, fill=CARD, line=None, radius=0, name=f"Gantt band {i+1}")
    text(s, 0.33, y, 3.0, RH2, [[(f"{n}  ", {"bold": True, "color": (MUTED if n == "S" else ORANGE)}),
                                 (lab, {"color": (MUTED if n == "S" else NAVY)})]], size=10, anchor=MSO_ANCHOR.MIDDLE)
    x1 = dx(a); x2 = dx(date.fromordinal(b.toordinal() + 1))
    if col is None:
        box(s, x1, y + 0.02, x2 - x1, RH2 - 0.04, fill=None, line=GREY, dash=True, radius=0.1, name="Stretch bar")
        text(s, x1, y, x2 - x1, RH2, lbl, size=9, color=MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE); continue
    box(s, x1, y + 0.02, x2 - x1, RH2 - 0.04, fill=col, line=None, radius=0.1, name=f"Phase {n} bar")
    text(s, x1, y, x2 - x1, RH2, lbl, size=9, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
today = max(START, min(date.today(), END))
tx = dx(today)
g = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(tx), Inches(1.78), Inches(tx), Inches(GRID_END))
g.line.color.rgb = rgb(RED); g.line.width = Pt(1.25); _noshadow(g)
from pptx.enum.dml import MSO_LINE
g.line.dash_style = MSO_LINE.DASH; g.name = "Today line"
text(s, tx + 0.04, GRID_END - 0.2, 1.2, 0.18, f"today {today.day} {today.strftime('%b')}", size=8, color=RED, bold=True)
CY = RY0 + NROW * RP + 0.06
box(s, 0.33, CY, 9.34, 0.4, fill=YEL, line=YELB, name="Contingency")
text(s, 0.5, CY, 9.05, 0.4, [[("CONTINGENCY  ", {"bold": True, "color": ORANGE, "size": 9.5}),
     ("If the active loop is not done by 18 Jan, drop Domain 4: a 3-domain result with full forgetting analysis is still publishable.",
      {"color": NAVY})]], size=10, anchor=MSO_ANCHOR.MIDDLE)
caption(s, 0.33, CY + 0.44, 9.34, "Figure 7.", "Thesis-II Gantt chart, 13 weeks. Phase 1 results are in this deck; the red line is the build date.", h=0.2)

# ================================================================ 17 REFERENCES
s = new_slide("References for every paper, dataset and tool used in this presentation.")
header(s, "14 · References", "References", "Papers, datasets and software used in this presentation")
refs = [
    "C.-C. Zong, Y.-Q. Chi, X.-Y. Wang, Y. Cui, S.-J. Huang. Revisiting Unknowns: Towards Effective and Efficient Open-Set Active Learning (E²OAL). CVPR 2026.",
    "C. Yang, L. Huang, E. J. Crowley. Plug and Play Active Learning for Object Detection (PPAL). CVPR 2024.",
    "T. Cheng, L. Song, Y. Ge, W. Liu, X. Wang, Y. Shan. YOLO-World: Real-Time Open-Vocabulary Object Detection. CVPR 2024.",
    "E. J. Hu et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022.",
    "T.-Y. Lin, P. Goyal, R. Girshick, K. He, P. Dollár. Focal Loss for Dense Object Detection (RetinaNet). ICCV 2017.",
    "F. Yu et al. BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning. CVPR 2020.",
    "M. Cordts et al. The Cityscapes Dataset for Semantic Urban Scene Understanding. CVPR 2016.",
    "C. Sakaridis, D. Dai, L. Van Gool. Semantic Foggy Scene Understanding with Synthetic Data. IJCV 2018.",
    "M. Everingham et al. The Pascal Visual Object Classes (VOC) Challenge. IJCV 2010.",
    "A. Krizhevsky. Learning Multiple Layers of Features from Tiny Images (CIFAR-10). Tech. report, 2009.",
    "G. Jocher et al. Ultralytics YOLO (software, v8.4.226) · K. Chen et al. MMDetection (software).",
]
for col in range(2):
    part = refs[col * 6:(col + 1) * 6]  # 11 references: 6 + 5
    text(s, 0.33 + col * 4.77, 1.42, 4.57, 3.5,
         [[(f"[{col * 6 + i + 1}]  ", {"bold": True, "color": BLUE}), (r, {})] for i, r in enumerate(part)], size=9, color=NAVY, spacing=7)
text(s, 0.33, 4.72, 9.34, 0.22, "Icons: rendered from open icon sets for the defence deck. All figures and tables in this deck were generated by my own code.",
     size=8.5, color=MUTED)

# ================================================================ A1 APPENDIX: LINKS + TIMELINE BREAKDOWN
s = new_slide("Appendix one: links to the report, the code and the reproduction guide, and when each piece of work was done.", appendix=True)
header(s, "Appendix 1", "Links and Timeline Breakdown", "Report, code, reproduction guide, and when each piece of work was done")
links = [("book", "Overleaf report", "link to be added"), ("db", "GitHub repository", "link to be added (commit history)"),
         ("check", "README: reproduce my results", "README.md (commands: Appendix 3)")]
for i, (ic, h, v) in enumerate(links):
    y = 1.42 + i * 0.72
    box(s, 0.33, y, 3.6, 0.6, name=f"Link {i+1}")
    icon(s, ic, 0.45, y + 0.1, 0.4, fill=BLUE, pad=0.25)
    text(s, 0.98, y + 0.06, 2.9, 0.22, h, size=10.5, color=NAVY, bold=True)
    text(s, 0.98, y + 0.3, 2.9, 0.24, v, size=9.5, color=(ORANGE if "to be added" in v else SLATE), bold=("to be added" in v))
rows = [["When", "What was done"],
        ["Sep 2026", "Proposal draft"],
        ["Oct – Nov 2026", "Exploration with supervisor: PPAL, YOLO-World, E²OAL studied"],
        ["10 – 11 Nov", "PPAL reproduced on Pascal VOC (7 rounds)"],
        ["27 – 28 Nov", "E²OAL reproduced on CIFAR-10 (3 settings)"],
        ["1 Dec", "Repository and design notes set up"],
        ["2 Dec", "BDD100K, Cityscapes, Foggy downloaded and audited"],
        ["3 Dec", "Eval sets built; zero-shot S; defence materials"],
        ["4 Dec", "Zero-shot L / X, condition analysis, latency, figures; D3 → fog"]]
table(s, 4.13, 1.42, 5.54, rows, [1.35, 4.19], rowh=0.33, size=9.5, name="Table A1", align=[PP_ALIGN.LEFT, PP_ALIGN.LEFT])
caption(s, 4.13, 4.5, 5.54, "Table A1.", "Dates from run logs and file times. Thesis-II phases are on the timeline slide.")

# ================================================================ A2 APPENDIX: PER-CLASS AP
s = new_slide("Appendix two: average precision per class for the large model, day against night against fog.", appendix=True)
header(s, "Appendix 2", "Per-Class AP@50: Which Classes Suffer Most",
       "Zero-shot YOLO-World-v2-L, AP@50 per class (my runs)")
pc = {k: zs("L", k)["per_class_AP50"] for k in ["bdd_d1_day_clear_val", "bdd_d2_night_val", "cityscapes_val", "foggy_cityscapes_b002_val"]}
CLS = list(pc["bdd_d1_day_clear_val"])
rows = [["Class", "D1 day", "D2 night", "Night − day", "Cityscapes clear", "D3 fog", "Fog − clear"]]
for c in CLS:
    a, b = pc["bdd_d1_day_clear_val"][c], pc["bdd_d2_night_val"][c]
    cc, ff = pc["cityscapes_val"].get(c), pc["foggy_cityscapes_b002_val"].get(c)
    rows.append([c, f"{a:.1f}", f"{b:.1f}", f"{b - a:+.1f}", f"{cc:.1f}" if cc is not None else "—", f"{ff:.1f}" if ff is not None else "—",
                 f"{ff - cc:+.1f}" if cc is not None else "—"])
st = {}
for i, r in enumerate(rows[1:], 1):
    for j in (3, 6):
        try:
            if float(r[j]) <= -8: st[(i, j)] = {"fill": LRED, "bold": True, "color": RED}
        except ValueError: pass
table(s, 0.33, 1.42, 9.34, rows, [1.84, 1.1, 1.1, 1.3, 1.5, 1.1, 1.4], rowh=0.28, size=9.5, name="Table A2", styles=st)
caption(s, 0.33, 4.6, 9.34, "Table A2.", "Red = drop of 8 points or more. Traffic lights lose the most at night; bus and motorcycle lose the most in fog. "
        "'train' has very few boxes (BDD: 151 in train), so its AP is noisy. Cityscapes has no traffic light / sign labels.")

# ================================================================ A3 APPENDIX: REPRODUCE
s = new_slide("Appendix three: the commands and settings to reproduce every number in this deck.", appendix=True)
header(s, "Appendix 3", "How to Reproduce Every Number in This Deck",
       "Commands from the repo root; configs and splits are in configs/, results in results/")
cmds = [("00_check_data.py", "Audit all images and labels (decode, 1:1 matching)"),
        ("01_build_eval_sets.py", "Convert BDD100K / Cityscapes / Foggy to one 10-class format; write splits"),
        ("02_zero_shot_eval.py --models s l x", "Table 2: zero-shot mAP for every set and model"),
        ("05_extra_analysis.py", "Figure 6 + Table 6: per-condition mAP, latency and throughput"),
        ("03_qualitative.py", "Figures 3–5: calibration on D1 train, examples, failure statistics"),
        ("04_plots.py", "PPAL / E²OAL / zero-shot plots (results/figures/)"),
        ("docs/eval1/build_eval.py", "This deck, numbers read from results/")]
rows = [["Command (.venv/bin/python scripts/…)", "What it produces"]] + [[c, d] for c, d in cmds]
table(s, 0.33, 1.42, 6.0, rows, [2.55, 3.45], rowh=0.33, size=9, name="Table A3", align=[PP_ALIGN.LEFT, PP_ALIGN.LEFT])
box(s, 6.53, 1.42, 3.14, 2.95, name="Settings card")
text(s, 6.7, 1.55, 2.8, 0.22, "FIXED SETTINGS", size=9.5, color=BLUE, bold=True)
text(s, 6.7, 1.85, 2.85, 2.5, [{"runs": ["Image size 640, FP16, batch 16"], "bullet": BLUE},
                               {"runs": ["mAP: conf 0.001, NMS IoU 0.7"], "bullet": BLUE},
                               {"runs": [f"Figures: conf {FS['conf_threshold']} (best F1 on 500 D1 train images, seed 0)"], "bullet": BLUE},
                               {"runs": ["Seed 0 for my scripts; authors' seeds for PPAL / E²OAL"], "bullet": BLUE},
                               {"runs": ["Weights: yolov8{s,l,x}-worldv2.pt (Ultralytics)"], "bullet": BLUE}], size=9.5, color=NAVY, spacing=4)
caption(s, 0.33, 4.5, 9.34, "Table A3.", "Scripts that produce each result. PPAL / E²OAL: authors' repositories with their default configs; my configs and logs are in results/reproduced/.")

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
