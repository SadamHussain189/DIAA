import sys, copy
from datetime import date
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.oxml.ns import qn

SRC, OUT, ICONS = sys.argv[1], sys.argv[2], sys.argv[3]

NAVY = "0F172A"; SLATE = "475569"; MUTED = "64748B"; ORANGE = "D97706"; BLUE = "0284C7"
CARD = "F8FAFC"; BORDER = "E2E8F0"; YEL = "FEF3C7"; YELB = "FDE68A"; GREEN = "059669"; RED = "DC2626"
LBLUE = "E0F2FE"; GREY = "94A3B8"; WHITE = "FFFFFF"; LIGHT = "CBD5E1"; GOLD = "FBBF24"

def rgb(h): return RGBColor.from_string(h)

prs = Presentation(SRC)
blank_layout = prs.slides[30].slide_layout

# ---- keep only the cover slide
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst)[1:]:
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)

# ---------------------------------------------------------------- helpers
def _noshadow(shp):
    st = shp._element.find(qn('p:style'))
    if st is not None: shp._element.remove(st)
    shp.shadow.inherit = False

def box(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.08, lw=0.75, dash=False, shape=None, name=None):
    st = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    s = slide.shapes.add_shape(st, Inches(x), Inches(y), Inches(w), Inches(h))
    if st == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
        if dash:
            from pptx.enum.dml import MSO_LINE
            s.line.dash_style = MSO_LINE.DASH
    else:
        s.line.fill.background()
    _noshadow(s)
    s.text_frame.text = ""
    if name: s.name = name
    return s

def text(slide, x, y, w, h, paras, size=11, color=SLATE, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=0, name=None, line_spacing=None):
    """paras: str | list of paragraphs; paragraph: str | list of runs; run: str | (str, dict)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing and i < len(paras) - 1: p.space_after = Pt(spacing)
        if line_spacing: p.line_spacing = line_spacing
        bullet = None
        if isinstance(para, dict):
            bullet = para.get("bullet"); para = para["runs"]
        if isinstance(para, (str, tuple)): para = [para]
        for r in para:
            t, o = (r, {}) if isinstance(r, str) else r
            run = p.add_run(); run.text = t
            f = run.font; f.name = "Arial"
            f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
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
    c.fill.solid(); c.fill.fore_color.rgb = rgb(fill); c.line.fill.background(); _noshadow(c)
    c.name = f"icon-bg-{key}"
    p = d * pad
    pic = slide.shapes.add_picture(f"{ICONS}/{key}_{'d' if dark else 'w'}.png",
                                   Inches(x + p), Inches(y + p), Inches(d - 2 * p), Inches(d - 2 * p))
    pic.name = f"icon-{key}"
    return c

def arrow(slide, x1, y1, x2, y2, color=GREY, w=1.5):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = rgb(color); ln.line.width = Pt(w); _noshadow(ln)
    lnxml = ln.line._get_or_add_ln()
    te = etree.SubElement(lnxml, qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    return ln

def header(slide, kicker, title, sub):
    text(slide, 0.33, 0.30, 9.3, 0.25, kicker, size=11, color=ORANGE, bold=True, name="Kicker")
    text(slide, 0.33, 0.53, 9.3, 0.45, title, size=24, color=NAVY, bold=True, name="Title", anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.33, 1.00, 9.3, 0.26, sub, size=12, color=SLATE, name="Subtitle")

def new_slide(notes):
    s = prs.slides.add_slide(blank_layout)
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    s.notes_slide.notes_text_frame.text = notes
    return s

# ================================================================ COVER
cover = prs.slides[0]
for sh in list(cover.shapes):
    if sh.name in ("Google Shape;211;p49", "Google Shape;213;p49", "Google Shape;218;p49"):
        sh._element.getparent().remove(sh._element)
for sh in cover.shapes:
    if sh.name == "Google Shape;214;p49": sh.top = Inches(2.95)
    if sh.name == "Google Shape;215;p49": sh.top = Inches(2.985)
text(cover, 0.33, 1.08, 4.3, 0.22, "MS THESIS PROPOSAL DEFENCE", size=11, color=ORANGE, bold=True, name="Cover kicker")
text(cover, 0.33, 1.36, 4.35, 1.2,
     "Domain- and Condition-Incremental Active Adaptation for Real-Time Open-Vocabulary Object Detection Across Multiple Cameras",
     size=16, color=NAVY, bold=True, name="Thesis title", line_spacing=1.05)
text(cover, 0.33, 2.66, 4.3, 0.22, "Information Technology University, Pakistan",
     size=10.5, color=SLATE, name="Lab line")
box(cover, 0.33, 3.40, 2.3, 1.25, name="Presenter card")
text(cover, 0.52, 3.56, 2.0, 1.0, [
    ("PRESENTER", {"size": 9.5, "bold": True, "color": BLUE}),
    ("Sadam Hussain", {"size": 13, "bold": True, "color": NAVY}),
    ("Roll No: MSDS25069", {"size": 10}),
    ("msds25069@itu.edu.pk", {"size": 10})], spacing=3)
box(cover, 2.78, 3.40, 1.9, 1.25, name="Supervisor card")
text(cover, 2.97, 3.56, 1.65, 1.0, [
    ("SUPERVISOR", {"size": 9.5, "bold": True, "color": BLUE}),
    ("Dr. Mohsen Ali", {"size": 13, "bold": True, "color": NAVY})], spacing=3)
cover.notes_slide.notes_text_frame.text = (
    "Good morning. I am Sadam Hussain, working under Dr. Mohsen Ali in the Intelligent Machines Lab. "
    "In the next 12-15 minutes I will tell one story: real camera systems keep changing, detectors break when they do, "
    "and I propose a cheap, fast way to keep a real-time detector accurate every time a new camera or condition appears. "
    "I will cover the problem, why existing methods are not enough, my proposed method, the data and evaluation, "
    "what I have already done, the timeline, and the risks.")

# ================================================================ 1. PROBLEM
s = new_slide(
    "Start with the real scenario. A company runs object detection (bags, vehicles, boxes) on many cameras. "
    "Over time three things happen. First, new cameras are added: each has a different angle, height and field of view, "
    "so for the model it is a completely new domain. Second, conditions change: day becomes night, it rains, resolution and "
    "compression differ, and these stack on top of the viewpoint change. Third, a camera can slowly drift because of vibration "
    "or re-mounting. My thesis focuses on the first two because they happen most often and cost the most; slow drift is a "
    "stretch goal. "
    "Then read the problem statement: adapt a real-time open-vocabulary detector to each new domain with only a small "
    "fraction of labels, without full retraining, without losing speed, and without forgetting the cameras it already "
    "handles. The three chips on the right are the three hard constraints that every later slide comes back to.")
header(s, "01 · The Problem", "Detectors Break When the Camera Changes",
       "A multi-camera system keeps growing and changing, but a detector tuned on day one does not keep up")
cards = [
    ("video", BLUE, "CORE · THESIS FOCUS", BLUE, "New Cameras Are Added",
     "Each new camera brings a new angle, height and field of view, so the model sees an unseen domain."),
    ("moon", BLUE, "CORE · THESIS FOCUS", BLUE, "Conditions Shift",
     "Day vs. night, rain, fog, resolution and compression change and stack on top of viewpoint differences."),
    ("drift", GREY, "STRETCH GOAL", MUTED, "Cameras Drift Slowly",
     "Vibration or re-mounting moves a camera over weeks, and accuracy declines without anyone noticing."),
]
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
     "real-time speed, and without forgetting the domains it already handles?",
     size=12, color=NAVY, line_spacing=1.05)
chips = [("tag", "≤ 10% labels per new domain"), ("chart", "Real-time speed preserved"),
         ("shield", "No forgetting of earlier cameras")]
for i, (ic, t) in enumerate(chips):
    y = 3.47 + i * 0.44
    box(s, 6.55, y, 2.95, 0.36, fill=WHITE, line=YELB, radius=0.18, name=f"Constraint {i+1}")
    icon(s, ic, 6.62, y + 0.05, 0.26, fill=ORANGE, pad=0.24)
    text(s, 6.98, y, 2.5, 0.36, t, size=10.5, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 2. GAP
s = new_slide(
    "Before proposing anything, I checked what already exists. There are three families of methods. "
    "Domain adaptation handles the shift, but it aligns one source and one target, does not choose which images to label, "
    "and is not built for a chain of cameras. Active learning chooses informative images to label, but existing methods such as "
    "PPAL assume one fixed domain and closed-set detectors. Full fine-tuning adapts to the new camera, "
    "but it needs many labels, is slow, and overwrites what the model knew about earlier cameras. That is catastrophic forgetting. "
    "No row is covered by all three, and nobody combines them for a real-time open-vocabulary detector like YOLO-World. "
    "That is the gap. Note the DIAA column shows my design goals; the experiments will test them.")
header(s, "02 · Research Gap", "Existing Methods Solve Only Part of the Problem",
       "What a growing multi-camera deployment needs, compared with what each family of methods offers")
cols = [["Domain", "Adaptation"], ["Active", "Learning"], ["Full", "Fine-Tuning"], ["DIAA", "(this thesis)"]]
rows = [("Chooses which images to label", "✗✓✗✓"),
        ("Adapts to camera / condition shift", "✓✗✓✓"),
        ("Handles a sequence of domains without forgetting", "✗✗✗✓"),
        ("Parameter-efficient, keeps real-time speed", "––✗✓"),
        ("Works with an open-vocabulary detector", "✗✗✓✓")]
TX, TY, LW, CW, HH, RH = 0.33, 1.42, 2.55, 0.94, 0.55, 0.5
box(s, TX + LW + 3 * CW, TY, CW, HH + RH * 5, fill=LBLUE, line=None, radius=0.06, name="Ours column")
for j, c in enumerate(cols):
    text(s, TX + LW + j * CW, TY + 0.06, CW, HH - 0.1, c, size=9.5, bold=True,
         color=(BLUE if j == 3 else NAVY), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
symc = {"✓": GREEN, "✗": RED, "–": GREY}
for i, (req, marks) in enumerate(rows):
    y = TY + HH + i * RH
    if i % 2 == 0:
        box(s, TX, y, LW + 3 * CW, RH, fill=CARD, line=None, radius=0, name=f"Row band {i+1}")
    text(s, TX + 0.12, y, LW - 0.2, RH, req, size=10.5, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    for j, m in enumerate(marks):
        text(s, TX + LW + j * CW, y, CW, RH, m, size=16, bold=True, color=symc[m],
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, TX, TY + HH + 5 * RH + 0.1, 6.3, 0.22,
     "✓ addressed   ✗ not addressed   – not the focus   ·   DIAA column = design goals, verified by experiments",
     size=9.5, color=MUTED)
box(s, 6.83, 1.42, 2.84, 3.43, fill=NAVY, line=None, name="Gap panel")
text(s, 7.05, 1.6, 2.45, 0.22, "THE GAP", size=9.5, color=GOLD, bold=True)
text(s, 7.05, 1.86, 2.45, 0.5, "Nobody combines all three for a real-time open-vocabulary detector",
     size=13, color=WHITE, bold=True)
text(s, 7.05, 2.55, 2.45, 0.85,
     "Active selection, parameter-efficient adaptation and forgetting-aware evaluation exist separately, but not together.",
     size=10.5, color=LIGHT)
text(s, 7.05, 3.46, 2.45, 0.22, "KEY PAPERS STUDIED", size=9.5, color=GOLD, bold=True)
text(s, 7.05, 3.72, 2.5, 1.05, [
    {"runs": [("E²OAL", {"bold": True, "color": WHITE}), (" — open-set active learning, CVPR '26", {"color": LIGHT})], "bullet": GOLD},
    {"runs": [("PPAL", {"bold": True, "color": WHITE}), (" — AL baseline, CVPR '24", {"color": LIGHT})], "bullet": GOLD},
    {"runs": [("YOLO-World", {"bold": True, "color": WHITE}), (" — real-time open-vocab, CVPR '24", {"color": LIGHT})], "bullet": GOLD},
], size=10, spacing=3)

# ================================================================ 3. METHOD
s = new_slide(
    "This is my proposed method, DIAA. Follow the six circles left to right; this loop runs every time a new camera or "
    "condition arrives. One: we get unlabeled images from the new domain. Two: YOLO-World, a real-time open-vocabulary "
    "detector, runs on them; its backbone and text encoder are frozen and never retrained. Three: we select images in two steps. "
    "Step one filters out useless frames, for example images that are almost black, blurred, or have no road users, using "
    "how strongly the detected regions match our class prompts. This idea is adapted from E2OAL, which filters before it "
    "ranks. Step two ranks the remaining images by a dual-modality score: box entropy, meaning how unsure the detector is, "
    "plus alignment discrepancy, meaning how badly the image regions match the text prompts, which catches objects the "
    "detector silently misses. Four: a human labels only the top 2 to 10 percent. Five: we train a small LoRA adapter, a few megabytes, only "
    "on the detection heads, one adapter per domain, so old knowledge is never overwritten. Six: we test on the new domain "
    "and on every earlier domain, and measure speed. "
    "The orange circles are my three contributions, shown in the cards below with the research question each one answers. "
    "The novelty is the combination and its evaluation, and an ablation will test each part separately.")
header(s, "03 · Proposed Method", "DIAA: Label Few, Adapt Small, Forget Nothing",
       "Domain- and Condition-Incremental Active Adaptation, repeated every time a new camera or condition appears")
steps = [("video", BLUE, "New domain arrives", "Unlabeled images from a new camera or condition"),
         ("snow", BLUE, "Frozen YOLO-World", "Predicts boxes; backbone & text encoder stay frozen"),
         ("target", ORANGE, "Two-step selection", "① Filter useless frames ② Rank uncertain or missed"),
         ("tag", BLUE, "Label top 2–10%", "Annotator boxes only the most informative images"),
         ("puzzle", ORANGE, "Train domain LoRA", "Small adapter on detection heads only"),
         ("chart", ORANGE, "Evaluate all domains", "New + every earlier domain: mAP, forgetting, FPS")]
SW = 9.34 / 6
for i, (ic, col, head, desc) in enumerate(steps):
    cx = 0.33 + SW * i + SW / 2
    icon(s, ic, cx - 0.29, 1.42, 0.58, fill=col)
    if i < 5:
        arrow(s, cx + 0.38, 1.71, cx + SW - 0.38, 1.71)
    text(s, cx - SW / 2 + 0.05, 2.08, SW - 0.1, 0.24, head, size=10.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(s, cx - SW / 2 + 0.1, 2.33, SW - 0.2, 0.5, desc, size=9.5, color=SLATE, align=PP_ALIGN.CENTER)
box(s, 2.0, 2.93, 6.0, 0.32, fill=LBLUE, line=None, radius=0.16, name="Loop pill")
icon(s, "redo", 2.08, 2.965, 0.25, fill=BLUE, pad=0.25)
text(s, 2.4, 2.93, 5.5, 0.32, "Repeat for every new camera or condition  ·  orange = thesis contribution",
     size=10, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
contrib = [("CONTRIBUTION 1 · ANSWERS RQ3", "Two-Step Active Selection",
            "Filter useless frames (dark, blurred, empty), then rank the rest by box uncertainty + visual–text mismatch."),
           ("CONTRIBUTION 2 · ANSWERS RQ2", "Per-Domain LoRA Adapters",
            "Backbone frozen; a few-MB adapter per domain on the heads keeps real-time speed and protects old knowledge."),
           ("CONTRIBUTION 3 · ANSWERS RQ4–5", "Forgetting-Aware Evaluation",
            "After each new domain, re-test all earlier domains (backward transfer), measure FPS, and ablate each component.")]
for i, (tag, head, desc) in enumerate(contrib):
    x = 0.33 + i * 3.18
    box(s, x, 3.45, 2.98, 1.4, name=f"Contribution {i+1}")
    text(s, x + 0.2, 3.57, 2.6, 0.2, tag, size=9.5, color=ORANGE, bold=True)
    text(s, x + 0.2, 3.8, 2.65, 0.25, head, size=12, color=NAVY, bold=True)
    text(s, x + 0.2, 4.1, 2.62, 0.7, desc, size=10)

# ================================================================ 4. DATA & EVAL
s = new_slide(
    "To test this, I need data where cameras and conditions change in sequence and results are reproducible. "
    "The primary benchmark is BDD100K: 100 thousand driving images with native boxes for 10 classes. I split it into four "
    "domains that arrive one after another: daytime clear as the source, then night, then rain or overcast, then a new "
    "geographic location. That simulates cameras being added over time. "
    "The secondary benchmark is Cityscapes to Foggy Cityscapes. It is the most cited benchmark in detection domain "
    "adaptation, so I can compare directly against published numbers. Its labels are masks, and I convert them to boxes "
    "the standard way used in that literature. "
    "On the right: I report mAP per domain, a forgetting score, a label-efficiency curve, and FPS. I compare against "
    "zero-shot YOLO-World as the lower bound, random, entropy-only and PPAL selection, and full fine-tuning as the upper "
    "bound. PPAL matters most here: it also selects in two steps, uncertainty then diversity, so it is the fairest test of "
    "my two-step selection. The ablation compares one-step against two-step selection, and I also report query precision: "
    "the share of selected images that actually contain the target objects. "
    "Company data is used only privately as a sanity check and is not published.")
header(s, "04 · Data & Evaluation", "Public Benchmarks That Mimic Adding Cameras",
       "Public data keeps results reproducible and comparable; company data is used only as a private sanity check")
box(s, 0.33, 1.42, 5.6, 3.43, name="Datasets panel")
text(s, 0.53, 1.55, 5.2, 0.22, [[("PRIMARY · BDD100K", {"color": ORANGE, "bold": True}),
                                 ("   four domains arrive in sequence (RQ1: measure the drop)", {"color": MUTED})]], size=9.5)
doms = [("D1 · SOURCE", "Day / Clear"), ("D2", "Night"), ("D3", "Rain / Overcast"), ("D4", "New Location")]
DW, DG = 1.12, 0.2
for i, (k, n) in enumerate(doms):
    x = 0.53 + i * (DW + DG)
    box(s, x, 1.85, DW, 0.62, fill=(LBLUE if i == 0 else WHITE), line=BORDER, name=f"Domain {i+1}")
    text(s, x, 1.9, DW, 0.2, k, size=9, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    text(s, x, 2.1, DW, 0.32, n, size=10.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < 3:
        arrow(s, x + DW + 0.02, 2.16, x + DW + DG - 0.02, 2.16, w=1.25)
stats = [("100K", "images"), ("70/10/20K", "train / val / test"), ("10", "object classes"), ("~1.8M", "bounding boxes")]
for i, (n, l) in enumerate(stats):
    x = 0.53 + i * (DW + DG)
    text(s, x, 2.62, DW + 0.15, 0.32, n, size=17, color=NAVY, bold=True)
    text(s, x, 2.94, DW + 0.15, 0.2, l, size=9.5, color=MUTED)
ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.53), Inches(3.33), Inches(5.73), Inches(3.33))
ln.line.color.rgb = rgb(BORDER); ln.line.width = Pt(0.75); _noshadow(ln)
text(s, 0.53, 3.45, 5.2, 0.22, [[("SECONDARY · CITYSCAPES → FOGGY CITYSCAPES", {"color": ORANGE, "bold": True})]], size=9.5)
text(s, 0.53, 3.72, 5.25, 1.05, [
    {"runs": ["2,975 train / 500 val images, 8 shared classes"], "bullet": BLUE},
    {"runs": ["Instance masks → boxes (standard convention in DA-detection papers)"], "bullet": BLUE},
    {"runs": ["Most-cited DA benchmark: direct comparison with published 2024–26 results"], "bullet": BLUE},
], size=10.5, spacing=4)
box(s, 6.13, 1.42, 3.54, 1.62, name="Metrics card")
icon(s, "chart", 6.3, 1.55, 0.36, fill=BLUE, pad=0.25)
text(s, 6.76, 1.55, 2.8, 0.36, "WHAT WE MEASURE", size=9.5, color=BLUE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.3, 2.02, 3.25, 1.0, [
    {"runs": ["mAP@50 and mAP@50:95 per domain"], "bullet": BLUE},
    {"runs": ["Forgetting (backward transfer)"], "bullet": BLUE},
    {"runs": ["Label efficiency: mAP vs. % labeled"], "bullet": BLUE},
    {"runs": ["Inference speed (FPS)"], "bullet": BLUE},
    {"runs": ["Query precision of selected images"], "bullet": BLUE}], size=10.5, spacing=1)
box(s, 6.13, 3.2, 3.54, 1.65, name="Baselines card")
icon(s, "cogs", 6.3, 3.33, 0.36, fill=ORANGE, pad=0.25)
text(s, 6.76, 3.33, 2.8, 0.36, "COMPARED AGAINST", size=9.5, color=ORANGE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.3, 3.8, 3.25, 1.0, [
    {"runs": ["Zero-shot YOLO-World (lower bound)"], "bullet": ORANGE},
    {"runs": ["Random · Entropy-only · PPAL (+ LoRA)"], "bullet": ORANGE},
    {"runs": ["Full fine-tune (upper bound)"], "bullet": ORANGE},
    {"runs": ["Ablation: one vs. two-step; drop each part"], "bullet": ORANGE}], size=10.5, spacing=2)

# ================================================================ 5. EXPLORATION
s = new_slide(
    "Before writing the proposal I explored existing work with my supervisor. These are exploration studies, not thesis "
    "results; the thesis experiments themselves start in December 2026. Each row shows what I explored, what I learned, and the "
    "design decision it led to. "
    "First, the most recent: E2OAL, open-set active learning from CVPR 2026, reproduced on CIFAR-10. Its key idea is two-step selection: "
    "first filter out samples that are not useful, then rank the rest by informativeness. But it is image classification "
    "only and ignores camera and environment shift. So I adapt its two-step idea to object detection: filter useless "
    "frames first, then rank by my dual-modality score. "
    "Second, PPAL, an active learning method for detection. I reproduced it on Pascal VOC: 43.9 mAP with 5 percent labels, "
    "69.2 with 20 percent. Most of the gain came in the first rounds, and plain uncertainty tends to pick redundant images. "
    "So DIAA uses a small 2 to 10 percent budget per new domain and a selection score that goes beyond plain entropy, "
    "and PPAL becomes a baseline, since it is also two-step. "
    "Third, YOLO-World. It is open-vocabulary and real-time because text embeddings are folded into the detection heads. "
    "So I keep it frozen, adapt only the heads with LoRA, and use its text embeddings for the alignment-discrepancy score.")
header(s, "05 · Work So Far", "Exploration So Far Shaped the Design",
       "Papers explored and reproduced in supervisor meetings; thesis experiments begin in December 2026")
CX = [0.33, 3.55, 6.77]; CWD = 2.9
for x, h, c in zip(CX, ["EXPLORED", "WHAT I LEARNED", "DESIGN DECISION IN DIAA"], [MUTED, MUTED, BLUE]):
    text(s, x, 1.42, CWD, 0.22, h, size=9.5, color=c, bold=True)
rows5 = [("images", "E²OAL", "CVPR '26",
          "Reproduced on CIFAR-10: 98.75% accuracy with 2 known classes",
          "Two-step selection (filter, then rank) keeps queries clean, but it is classification only, with no domain shift.",
          "Adapt its two-step selection to detection: filter useless frames, then rank."),
         ("target", "PPAL", "CVPR '24",
          "Reproduced on Pascal VOC: 43.9 → 69.2 mAP with 5% → 20% labels",
          "Most of the gain comes in the first rounds; uncertainty alone picks redundant images.",
          "Small 2–10% budget per domain; selection beyond plain entropy; PPAL as a baseline."),
         ("snow", "YOLO-World", "CVPR '24",
          "Studied: 35.4 AP zero-shot on LVIS at 52 FPS (paper result)",
          "Text embeddings are folded into the heads, which keeps open-vocabulary detection real-time.",
          "Freeze it and adapt only the heads with LoRA; its text embeddings power the alignment score.")]
for i, (ic, name, venue, did, learned, decision) in enumerate(rows5):
    y = 1.7 + i * 0.95
    box(s, CX[0], y, CWD, 0.85, name=f"Explored {i+1}")
    icon(s, ic, CX[0] + 0.13, y + 0.14, 0.4, fill=BLUE, pad=0.25)
    text(s, CX[0] + 0.65, y + 0.1, CWD - 0.75, 0.22, [[(name, {"bold": True, "color": NAVY, "size": 11}),
                                                      ("  " + venue, {"color": MUTED, "size": 9})]], size=10)
    text(s, CX[0] + 0.65, y + 0.34, CWD - 0.75, 0.48, did, size=9.5, color=SLATE)
    arrow(s, CX[0] + CWD + 0.04, y + 0.425, CX[1] - 0.04, y + 0.425, w=1.25)
    box(s, CX[1], y, CWD, 0.85, fill=WHITE, line=BORDER, name=f"Learned {i+1}")
    text(s, CX[1] + 0.15, y, CWD - 0.3, 0.85, learned, size=10, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    arrow(s, CX[1] + CWD + 0.04, y + 0.425, CX[2] - 0.04, y + 0.425, w=1.25)
    box(s, CX[2], y, CWD, 0.85, fill=LBLUE, line=None, name=f"Decision {i+1}")
    text(s, CX[2] + 0.15, y, CWD - 0.3, 0.85, decision, size=10, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.33, 4.6, 9.34, 0.25, [[("ALSO  ", {"bold": True, "color": GREEN}),
     ("Literature review of 5 core papers  ·  dataset analysis: BDD100K vs. Cityscapes → Foggy  ·  compute plan: 12 GB floor, 24 GB comfortable",
      {"color": SLATE})]], size=9.5)

# ================================================================ 6. TIMELINE
s = new_slide(
    "This is the updated plan: thirteen weeks, from 1 December 2026 to the end of February 2027, so the paper is ready "
    "ahead of the ICCV 2027 deadline in early March. "
    "Phases 1 to 4 are the experiments. In the first two weeks of December I build the BDD100K domain pipeline and measure "
    "the zero-shot baselines. In the second half of December I add the LoRA adapters and check that speed stays real-time. "
    "From the end of December to mid-January I build the two-step active selection loop and the label-efficiency curves. "
    "I first run one selection round on the Night domain with the one-step score, check how many selected images are "
    "useless, and then add the filter step and compare. Then, until "
    "early February, the full four-domain sequential run with the forgetting analysis and ablations. "
    "Paper drafting starts in late January, in parallel with the final experiments, and the second half of February is for "
    "supervisor review, formatting and final polish. "
    "The grey dashed bar is stretch work, slow camera drift and new object classes, only if the core finishes early. "
    "Contingency: if the active loop is not done by 18 January, I drop the fourth domain. A three-domain result with a full "
    "forgetting analysis is still a complete, publishable claim.")
header(s, "06 · Plan & Timeline", "13 Weeks: December 2026 to February 2027",
       "1 Dec 2026 → 28 Feb 2027  ·  paper ready ahead of ICCV 2027 (~7 Mar)  ·  stretch goals off the critical path")
X0, X1 = 3.35, 9.62
START = date(2026, 12, 1); END = date(2027, 3, 1)
SPAN = (END - START).days
def dx(d): return X0 + (d - START).days / SPAN * (X1 - X0)
RY0, RP, RH2 = 1.8, 0.37, 0.28
NROW = 7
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
phases = [("1", "Data pipeline + zero-shot baselines", date(2026, 12, 1), date(2026, 12, 14), "1–14 Dec", BLUE),
          ("2", "LoRA adapters on heads + FPS check", date(2026, 12, 15), date(2026, 12, 28), "15–28 Dec", BLUE),
          ("3", "Two-step active loop + efficiency curves", date(2026, 12, 29), date(2027, 1, 18), "29 Dec – 18 Jan", BLUE),
          ("4", "4-domain sequential run, forgetting, ablations", date(2027, 1, 19), date(2027, 2, 8), "19 Jan – 8 Feb", BLUE),
          ("5", "Paper drafting (parallel) + final results", date(2027, 1, 26), date(2027, 2, 15), "26 Jan – 15 Feb", NAVY),
          ("6", "Supervisor review, formatting, final polish", date(2027, 2, 16), date(2027, 2, 28), "16–28 Feb", ORANGE),
          ("S", "Stretch: slow drift / new classes", date(2027, 2, 9), date(2027, 2, 28), "if time remains", None)]
for i, (n, lab, a, b, lbl, col) in enumerate(phases):
    y = RY0 + i * RP
    if i % 2 == 0:
        box(s, 0.33, y - 0.045, X1 - 0.33 + 0.05, RP, fill=CARD, line=None, radius=0, name=f"Gantt band {i+1}")
    text(s, 0.33, y, 3.0, RH2, [[(f"{n}  ", {"bold": True, "color": (MUTED if n == "S" else ORANGE)}),
                                 (lab, {"color": (MUTED if n == "S" else NAVY)})]], size=10, anchor=MSO_ANCHOR.MIDDLE)
    x1 = dx(a); x2 = dx(b + (date(2027, 1, 2) - date(2027, 1, 1)))
    if col is None:
        box(s, x1, y + 0.02, x2 - x1, RH2 - 0.04, fill=None, line=GREY, dash=True, radius=0.1, name="Stretch bar")
        text(s, x1, y, x2 - x1, RH2, lbl, size=9, color=MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        continue
    box(s, x1, y + 0.02, x2 - x1, RH2 - 0.04, fill=col, line=None, radius=0.1, name=f"Phase {n} bar")
    text(s, x1, y, x2 - x1, RH2, lbl, size=9, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
CY = RY0 + NROW * RP + 0.06
box(s, 0.33, CY, 9.34, 0.4, fill=YEL, line=YELB, name="Contingency")
text(s, 0.5, CY, 9.05, 0.4, [[("CONTINGENCY  ", {"bold": True, "color": ORANGE, "size": 9.5}),
     ("If the active loop is not done by 18 Jan, drop Domain 4: a 3-domain result with full forgetting analysis is still publishable.",
      {"color": NAVY})]], size=10, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 7. RISKS & ASK
s = new_slide(
    "Last slide: what could go wrong, and what you get at the end. "
    "If the BDD100K splits do not give a big enough domain gap, I find out in the first two weeks of December with the zero-shot pilot, "
    "and Foggy Cityscapes is a guaranteed strong gap. If LoRA slows the detector, I measure FPS right after Phase 2 instead of "
    "assuming. If forgetting still happens, that is still a valid scientific finding and the thesis explains it. If the two-step filter "
    "gives no gain, the ablation reports it honestly and contribution one falls back to the one-step dual-modality score. "
    "And if time slips, the contingency rule removes Domain 4. "
    "The deliverables are the DIAA framework with public code, a label-efficiency and forgetting benchmark on public data, an "
    "ICCV 2027 submission, and the thesis. "
    "Close with the request: I ask the panel to approve this scoped core plan. Thank you; I am happy to take questions.")
header(s, "07 · Risks & Outcomes", "Risks Are Planned For, Outcomes Are Defined",
       "What could go wrong, how it is handled, and what this thesis will deliver")
risks = [("BDD100K splits give too small a domain gap",
          "Pilot zero-shot transfer in the first two weeks; Foggy Cityscapes is a guaranteed strong-gap fallback."),
         ("LoRA slows YOLO-World below real-time",
          "Benchmark FPS right after Phase 2; measured, not assumed."),
         ("Forgetting still happens",
          "Still a valid result: the thesis then quantifies and explains the forgetting pattern."),
         ("Two-step filter gives no gain",
          "Reported honestly in the ablation; contribution 1 falls back to the one-step dual-modality score."),
         ("Timeline slips",
          "Drop Domain 4 if the active loop is not done by 18 Jan; stretch goals stay off the critical path.")]
for i, (rk, mt) in enumerate(risks):
    y = 1.42 + i * 0.69          # 5 cards fit between 1.42 and 4.85 (same bottom as the right column)
    box(s, 0.33, y, 5.72, 0.62, name=f"Risk {i+1}")
    icon(s, "shield", 0.48, y + 0.12, 0.38, fill=BLUE)
    text(s, 1.02, y + 0.06, 4.9, 0.22, rk, size=10.5, color=NAVY, bold=True)
    text(s, 1.02, y + 0.29, 4.9, 0.31, mt, size=9.5, color=SLATE)
box(s, 6.25, 1.42, 3.42, 1.93, name="Deliverables")
icon(s, "flag", 6.42, 1.55, 0.36, fill=ORANGE, pad=0.25)
text(s, 6.88, 1.55, 2.7, 0.36, "DELIVERABLES", size=9.5, color=ORANGE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.42, 2.02, 3.15, 1.3, [
    {"runs": ["DIAA framework + public code (GitHub)"], "bullet": ORANGE},
    {"runs": ["Label-efficiency & forgetting benchmark on BDD100K and Foggy Cityscapes"], "bullet": ORANGE},
    {"runs": ["ICCV 2027 paper submission"], "bullet": ORANGE},
    {"runs": ["MS thesis"], "bullet": ORANGE}], size=10.5, spacing=3)
box(s, 6.25, 3.5, 3.42, 1.35, fill=NAVY, line=None, name="Panel ask")
text(s, 6.42, 3.62, 3.1, 0.22, "REQUEST TO THE PANEL", size=9.5, color=GOLD, bold=True)
text(s, 6.42, 3.86, 3.1, 0.62, "Approve the scoped core plan: 4 BDD100K domains + Foggy Cityscapes, 3 contributions, Dec 2026 – Feb 2027.",
     size=11, color=WHITE, bold=True)
text(s, 6.42, 4.52, 3.1, 0.24, "Thank you. Questions are welcome.", size=10, color=LIGHT, bold=False)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
