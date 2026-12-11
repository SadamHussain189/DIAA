"""One-page handout for the panel: what changed since the written proposal (Sept 2026).
Usage: python3 build_handout.py DIAA_Changes_Since_Proposal.pdf   (needs reportlab)"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")

NAVY = colors.HexColor("#1F3A5F"); ORANGE = colors.HexColor("#E07A1F"); LIGHT = colors.HexColor("#EEF3F8")
CREAM = colors.HexColor("#FFF4E8"); GREY = colors.HexColor("#5A6470"); LINE = colors.HexColor("#C9D3DE")

body = ParagraphStyle("b", fontName="Sans", fontSize=9, leading=12.5)
cell = ParagraphStyle("c", fontName="Sans", fontSize=8.2, leading=10.8)
cellb = ParagraphStyle("cb", parent=cell, fontName="Sans-Bold", textColor=NAVY)
cellh = ParagraphStyle("ch", parent=cell, fontName="Sans-Bold", textColor=colors.white)

story = [
    Paragraph("MS THESIS PROPOSAL DEFENCE · 8 DECEMBER 2026",
              ParagraphStyle("k", fontName="Sans-Bold", fontSize=8.5, textColor=ORANGE, spaceAfter=3)),
    Paragraph("DIAA — Changes Since the Written Proposal",
              ParagraphStyle("t", fontName="Sans-Bold", fontSize=17, leading=21, textColor=NAVY, spaceAfter=2)),
    Paragraph("Domain- and Condition-Incremental Active Adaptation for Real-Time Open-Vocabulary Object Detection Across Multiple Cameras",
              ParagraphStyle("s", fontName="Sans", fontSize=8.8, leading=11.5, textColor=GREY, spaceAfter=2)),
    Paragraph("Sadam Hussain · MSDS25069 · Supervisor: Dr. Mohsen Ali · Information Technology University",
              ParagraphStyle("a", fontName="Sans", fontSize=8.8, leading=11.5, spaceAfter=8)),
    Paragraph("The written proposal was submitted in September 2026. While preparing for this defence the design was refined. "
              "<b>The slides show the current plan.</b> This page lists what changed, and why.", body),
    Spacer(1, 7),
]

rows = [
    ["#", "Topic", "Written proposal (Sept 2026)", "Current plan (slides)", "Why"],
    ["1", "Active selection",
     "One-step score:<br/>α·BoxEntropy + β·AlignmentDiscrepancy",
     "<b>Two steps.</b> (1) Loose filter removes only useless frames (near-black, very blurred, no road users) using a "
     "region–text margin vs. negative prompts (\"sky\", \"building\", …); threshold = GMM fitted per domain. "
     "(2) Rank the shortlist (≈3× budget) by the same α·BoxEntropy + β·AlignmentDiscrepancy score.",
     "Spends the label budget on useful images. \"Filter, then rank\" adapted from E²OAL (CVPR'26). "
     "Training-free and offline → no FPS cost."],
    ["2", "Research question 3",
     "Dual-modality vs. random / entropy-only",
     "Adds: \"…and does two-step selection outperform one-step selection and PPAL?\"",
     "Tests the new step directly."],
    ["3", "Baselines",
     "Zero-shot, random, entropy-only, full fine-tune",
     "<b>+ PPAL (CVPR'24) + LoRA</b> as the key baseline",
     "PPAL is also two-stage (uncertainty → diversity): the fairest test of the two-step design."],
    ["4", "Ablations",
     "± AlignmentDiscrepancy, − active selection, − PEFT, − per-domain isolation",
     "<b>+ one-step vs. two-step</b> selection",
     "Isolates the value of the filter step."],
    ["5", "Metrics",
     "mAP@50, mAP@50:95, forgetting, label efficiency, FPS",
     "<b>+ query precision</b>: share of selected images with ≥ 1 target object",
     "Shows whether selection wastes labels on empty frames."],
    ["6", "Timeline",
     "~23 weeks from 22 Sept 2026; contingency at week 13",
     "<b>13 weeks, 1 Dec 2026 – 28 Feb 2027</b>; drop Domain 4 if the active loop is not done by <b>18 Jan 2027</b>",
     "Actual start date. ICCV 2027 target (~7 Mar) unchanged."],
    ["7", "Risks",
     "Five risks (adapter storage, speed, forgetting, domain gap, timeline)",
     "<b>+ two-step filter gives no gain</b> → reported in the ablation; contribution 1 falls back to the one-step score",
     "Honest fallback for the new step."],
    ["8", "Corrections",
     "Roll No. MSDS26069 · email msds25069@itudu.pk · §2 intro: core = \"Problems B and C\" · Stage 1 lists 6 classes · "
     "budget \"5–10%\" in RQ2, figure and table",
     "Roll No. <b>MSDS25069</b> · email <b>msds25069@itu.edu.pk</b> · core = <b>Problems A and B</b> (new cameras, condition shift; "
     "C = stretch) · all <b>10</b> BDD100K classes · budget <b>2–10%</b> everywhere (milestones 2, 5, 8, 10%)",
     "Typos / inconsistencies in the written text."],
]
data = []
for i, r in enumerate(rows):
    if i == 0:
        data.append([Paragraph(c, cellh) for c in r])
    else:
        data.append([Paragraph(r[0], cellb), Paragraph(r[1], cellb)] + [Paragraph(c, cell) for c in r[2:]])
t = Table(data, colWidths=[6 * mm, 22 * mm, 40 * mm, 62 * mm, 40 * mm], repeatRows=1)
st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
      ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
      ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
      ("BACKGROUND", (3, 1), (3, -1), CREAM)]
for i in range(2, len(rows), 2):
    st.append(("BACKGROUND", (0, i), (2, i), LIGHT)); st.append(("BACKGROUND", (4, i), (4, i), LIGHT))
t.setStyle(TableStyle(st))
story += [t, Spacer(1, 9)]

unchanged = Table([[[
    Paragraph("UNCHANGED", ParagraphStyle("u", fontName="Sans-Bold", fontSize=8.5, textColor=NAVY, spaceAfter=3)),
    Paragraph("Problem statement · frozen YOLO-World backbone and text encoder · per-domain LoRA adapters on the detection heads only · "
              "BDD100K sequence D1 Day/Clear → D2 Night → D3 Rain/Overcast → D4 New Location, plus Cityscapes → Foggy Cityscapes · "
              "2–10% label budget per domain · forgetting (backward transfer) and FPS after every domain · the three contributions · "
              "ICCV 2027 target.", body),
    Spacer(1, 4),
    Paragraph("The written proposal will be updated after this defence, together with the panel's feedback.",
              ParagraphStyle("n", parent=body, fontName="Sans-Bold")),
]]], colWidths=[170 * mm])
unchanged.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, NAVY),
                               ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                               ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
story.append(unchanged)

doc = SimpleDocTemplate(sys.argv[1], pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm, bottomMargin=14 * mm,
                        title="DIAA — Changes Since the Written Proposal", author="Sadam Hussain")
doc.build(story)
print("ok", sys.argv[1])
