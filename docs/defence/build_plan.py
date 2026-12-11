"""Build the DIAA defence preparation plan PDF (easy wording)."""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, KeepTogether, CondPageBreak)

OUT = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")

NAVY = colors.HexColor("#1F3A5F")
ORANGE = colors.HexColor("#E07A1F")
LIGHT = colors.HexColor("#EEF3F8")
CREAM = colors.HexColor("#FFF4E8")
GREY = colors.HexColor("#5A6470")
LINE = colors.HexColor("#C9D3DE")

body = ParagraphStyle("body", fontName="Sans", fontSize=10, leading=14.5, spaceAfter=5)
small = ParagraphStyle("small", parent=body, fontSize=8.8, leading=12, spaceAfter=0)
cell = ParagraphStyle("cell", parent=body, fontSize=8.8, leading=12, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Sans-Bold")
cellh = ParagraphStyle("cellh", parent=cell, fontName="Sans-Bold", textColor=colors.white)
h1 = ParagraphStyle("h1", fontName="Sans-Bold", fontSize=17, leading=22, textColor=NAVY, spaceBefore=4, spaceAfter=8)
h2 = ParagraphStyle("h2", fontName="Sans-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=5)
h3 = ParagraphStyle("h3", fontName="Sans-Bold", fontSize=10.5, leading=14, textColor=ORANGE, spaceBefore=6, spaceAfter=3)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=3, spaceAfter=3)
qstyle = ParagraphStyle("q", parent=body, fontName="Sans-Bold", textColor=NAVY, spaceBefore=6, spaceAfter=2)
astyle = ParagraphStyle("a", parent=body, leftIndent=12, spaceAfter=4)

story = []
P = lambda t, s=body: story.append(Paragraph(t, s))


def bullets(items, style=bullet):
    for it in items:
        story.append(Paragraph(it, style, bulletText="•"))


def box(paras, bg=LIGHT, border=NAVY, title=None):
    inner = []
    if title:
        inner.append(Paragraph(title, ParagraphStyle("bt", parent=body, fontName="Sans-Bold", textColor=border, spaceAfter=3)))
    for p in paras:
        inner.append(Paragraph(p, ParagraphStyle("bb", parent=body, spaceAfter=3)) if isinstance(p, str) else p)
    t = Table([[inner]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, border),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.append(t)
    story.append(Spacer(1, 7))


def table(rows, widths, header=True, zebra=True, boldfirst=True):
    data = []
    for i, r in enumerate(rows):
        st = cellh if (header and i == 0) else cell
        data.append([Paragraph(c, cellb if (boldfirst and j == 0 and not (header and i == 0)) else st) if isinstance(c, str) else c
                     for j, c in enumerate(r)])
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    s = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
         ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
         ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        s.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                s.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(s))
    story.append(t)
    story.append(Spacer(1, 8))


def qa(q, a):
    story.append(KeepTogether([Paragraph(q, qstyle), Paragraph(a, astyle)]))


# ------------------------------------------------------------------ cover
story.append(Spacer(1, 45 * mm))
story.append(Paragraph("MS THESIS PROPOSAL DEFENCE", ParagraphStyle("k", fontName="Sans-Bold", fontSize=11, textColor=ORANGE, alignment=TA_CENTER, spaceAfter=10)))
story.append(Paragraph("DIAA — Defence Preparation Plan", ParagraphStyle("t", fontName="Sans-Bold", fontSize=26, leading=32, textColor=NAVY, alignment=TA_CENTER, spaceAfter=12)))
story.append(Paragraph("Domain- and Condition-Incremental Active Adaptation for Real-Time<br/>Open-Vocabulary Object Detection Across Multiple Cameras",
                       ParagraphStyle("st", fontName="Sans", fontSize=11.5, leading=16, textColor=GREY, alignment=TA_CENTER, spaceAfter=30)))
story.append(Paragraph("Sadam Hussain · MSDS25069 · Information Technology University<br/>Supervisor: Dr. Mohsen Ali<br/><br/>Defence: Tuesday 8 December 2026 · Updated 2 December 2026",
                       ParagraphStyle("au", fontName="Sans", fontSize=10.5, leading=16, alignment=TA_CENTER, spaceAfter=30)))
toc = [["Part", "What is inside", "Use it for"],
       ["1", "Your thesis in one minute", "Memorise this pitch"],
       ["2", "The complete idea in easy words", "Understand every part deeply"],
       ["3", "Slide-by-slide talk plan (14 minutes)", "Rehearsal"],
       ["4", "27 questions the panel may ask, with short answers", "Q&amp;A practice"],
       ["5", "Things to fix before the defence", "To-do list"],
       ["6", "6-day preparation schedule (2–8 Dec)", "Daily plan"],
       ["7", "On the day: checklist and Q&amp;A tips", "Defence morning"],
       ["8", "Cheat sheet: key numbers", "Last look before you enter"]]
table(toc, [14, 95, 61])
story.append(PageBreak())

# ------------------------------------------------------------------ part 1
P("Part 1 — Your thesis in one minute", h1)
P("Learn this by heart. Use it to open the talk, to answer \"so what is your thesis about?\", and to recover if you lose your place.")
box(["Companies run object detectors on many cameras. Every time a <b>new camera</b> is added, or the "
     "<b>conditions change</b> (night, rain, fog), the detector gets worse. Retraining the whole model each time is slow, "
     "needs many labels, and makes the model <b>forget</b> the old cameras.",
     "My thesis, <b>DIAA</b>, keeps one fast open-vocabulary detector, <b>YOLO-World</b>, frozen. For each new camera or condition it: "
     "<b>(1)</b> picks only the most useful <b>2–10%</b> of images for a person to label, using a <b>two-step selection</b>; "
     "<b>(2)</b> trains a tiny <b>LoRA adapter</b> on the detection heads only; and "
     "<b>(3)</b> tests on the new domain <b>and all earlier domains</b>, and measures speed.",
     "The goal: good accuracy with few labels, real-time speed, and no forgetting. "
     "I test it on BDD100K (day → night → rain → new location) and Cityscapes → Foggy Cityscapes."],
    bg=CREAM, border=ORANGE, title="The 1-minute pitch")
P("Three words to remember the whole thesis", h3)
P("<b>Label few</b> (active selection) · <b>Adapt small</b> (LoRA on heads) · <b>Forget nothing</b> (test all old domains). "
  "This is also the title of your method slide.")

# ------------------------------------------------------------------ part 2
story.append(PageBreak())
P("Part 2 — The complete idea in easy words", h1)

P("2.1 The problem", h2)
P("A detector is trained once, but the world around the camera keeps changing. There are three kinds of change:")
table([["Problem", "What happens", "In thesis?"],
       ["A. New cameras are added", "Each new camera has a new angle, height and view. For the model it is an unseen \"domain\".", "CORE"],
       ["B. Conditions shift", "Day → night, rain, fog, lower resolution, compression. These stack on top of the camera change.", "CORE"],
       ["C. Cameras drift slowly", "Vibration or re-mounting moves the camera a little over weeks. Accuracy drops quietly.", "Stretch goal"]],
      [45, 95, 30])
P("<b>Problem statement (say it like this):</b> \"Given a real-time open-vocabulary detector and a stream of new cameras or conditions, "
  "how can we adapt it to each new one using only a small fraction of labeled images, without full retraining, without losing "
  "real-time speed, and without forgetting the cameras it already handles?\"")
P("Three hard limits come back on every slide: <b>≤ 10% labels</b> per new domain · <b>real-time speed kept</b> · <b>no forgetting</b>.")

P("2.2 Why existing methods are not enough", h2)
table([["Family", "What it does well", "What it misses"],
       ["Domain adaptation", "Handles the shift from one source to one target.", "Does not choose which images to label. Built for one pair, not a chain of cameras."],
       ["Active learning (e.g. PPAL)", "Chooses useful images to label.", "Assumes one fixed domain and a closed-set (fixed classes) detector."],
       ["Full fine-tuning", "Adapts well to the new camera.", "Needs many labels, slow, changes all weights → forgets old cameras (\"catastrophic forgetting\")."],
       ["DIAA (this thesis)", "Combines all three ideas for a real-time open-vocabulary detector.", "— (these are design goals; the experiments test them)"]],
      [40, 60, 70])
P("<b>The gap in one line:</b> active selection, parameter-efficient adaptation and forgetting-aware evaluation exist separately, "
  "but nobody has put them together for a real-time open-vocabulary detector.")

P("2.3 The method — a loop that runs for every new camera or condition", h2)
table([["Step", "What happens", "Simple meaning"],
       ["1. New domain arrives", "Unlabeled images from a new camera or condition.", "We get a pile of new photos, no labels yet."],
       ["2. Frozen YOLO-World", "The detector predicts boxes. Backbone and text encoder never change.", "The \"big brain\" stays as it is."],
       ["3. Two-step selection", "Step 1 removes useless frames. Step 2 ranks the rest.", "Choose which photos are worth a person's time."],
       ["4. Label top 2–10%", "A person draws boxes on the chosen images (simulated from ground truth).", "Only a few photos are labeled."],
       ["5. Train domain LoRA", "A small adapter (a few MB) on the detection heads only.", "Add a tiny \"add-on\" for this camera."],
       ["6. Evaluate all domains", "Test on the new domain and every earlier one: mAP, forgetting, FPS.", "Check it learned the new one and kept the old ones, and is still fast."]],
      [37, 72, 61])

P("2.4 The two-step selection, explained simply", h2)
P("Think of a teacher with limited time who must choose which homework to check. First she throws away blank pages. "
  "Then, from the rest, she checks the ones where the student seems most confused.")
P("Step 1 — Filter (loose)", h3)
bullets(["Remove only <b>useless frames</b>: almost black, extremely blurred, or no road users at all.",
         "How: for each image, YOLO-World compares its detected regions with the 10 class names (car, person, …) and with "
         "<b>negative prompts</b> (\"sky\", \"building\", \"tree\", \"pole\", \"billboard\", \"reflection\"). "
         "Score = how much more the regions look like a class than like background (\"region–text margin\").",
         "Threshold: a <b>GMM</b> (Gaussian mixture model) is fitted on the scores <b>separately for each domain and round</b>, "
         "so night images are compared with night images, fog with fog. A single fixed threshold would throw away most night images.",
         "Keep a shortlist of about <b>3× the label budget</b>. Expect to drop only ~5–10% of images.",
         "Rule: <b>never</b> remove hard conditions (night, fog, rain, low resolution). They are exactly the domain shift we want to learn. "
         "I look at dropped images by eye; if real scenes are dropped, I make the filter looser."])
P("Step 2 — Rank", h3)
box(["<b>Score(I) = α · BoxEntropy(I) + β · AlignmentDiscrepancy(I)</b>",
     "<b>BoxEntropy</b> = how unsure the detector is about its boxes (e.g. \"car 51% or truck 49%?\").",
     "<b>AlignmentDiscrepancy</b> = how badly the image regions match the text prompts. It catches objects the detector <b>silently misses</b> "
     "— a region that looks like an object but does not match any class name well.",
     "The images with the highest score are sent for labeling."])
P("Important points to say if asked:")
bullets(["No extra network or head is trained for selection — it is <b>training-free</b>.",
         "Selection runs <b>offline</b>, before training, so it does <b>not</b> slow down the detector (no FPS cost).",
         "Negative prompts are used <b>only inside selection</b>, never trained as classes (BDD100K has no labels for them).",
         "Idea of \"filter first, then rank\" is adapted from <b>E²OAL (CVPR 2026)</b>. What is new is the criteria, designed for detection under domain shift.",
         "<b>Pilot first:</b> one round on D2 Night with the one-step score. If many junk images are picked, step 1 is justified. If not, I still report it honestly."])

P("2.5 LoRA, explained simply", h2)
P("A full fine-tune rewrites the whole model — like rewriting a whole textbook for every new class of students. "
  "<b>LoRA</b> keeps the textbook and adds a <b>small sticky-note booklet</b> for each new camera. "
  "Technically, it adds two small low-rank matrices next to existing weights and trains only those.")
bullets(["Only on the <b>detection heads</b> (classification + box regression). Backbone and text encoder are frozen.",
         "One adapter <b>per domain</b>: adapting to Rain does not touch the Night adapter, so old knowledge is protected.",
         "Each adapter is only a few MB, so storing one per camera is cheap.",
         "Real-time speed must be <b>measured, not assumed</b> — FPS is checked right after Phase 2."])

P("2.6 The three contributions (and which research question each answers)", h2)
table([["#", "Contribution", "Answers"],
       ["1", "<b>Two-step dual-modality active selection</b> — filter useless frames, then rank by box uncertainty + visual–text mismatch.", "RQ3"],
       ["2", "<b>Per-domain LoRA adapters on the detection heads</b> — backbone frozen, small, keeps speed, protects old domains.", "RQ2"],
       ["3", "<b>Forgetting-aware evaluation</b> — after each domain, re-test all earlier domains (backward transfer), measure FPS, ablate each part.", "RQ4–5"]],
      [10, 140, 20])
box(["<b>Novelty = the combination and its evaluation.</b> I do not claim that two-step selection is new, or that LoRA is new. "
     "I claim this is the first work to combine them for a real-time open-vocabulary detector across a sequence of domains, "
     "and to measure forgetting and speed together."], bg=CREAM, border=ORANGE)

P("2.7 Research questions in plain words", h2)
table([["RQ", "Plain question"],
       ["RQ1", "How much does zero-shot YOLO-World drop at night, in rain, at a new location?"],
       ["RQ2", "Can a small LoRA on the heads, with 5–10% labels, recover most of the accuracy and keep real-time speed?"],
       ["RQ3", "Does my two-step dual-modality selection pick better images than random, entropy-only, one-step and PPAL?"],
       ["RQ4", "After 3–4 domains in a row, does the model still work on the old ones?"],
       ["RQ5", "Does each part (selection, LoRA, per-domain isolation) really help on its own? (ablation)"],
       ["RQ6–7", "Stretch only: new object classes; slow camera drift without labels."]],
      [18, 152])

P("2.8 Data", h2)
table([["Dataset", "Role", "Details"],
       ["BDD100K", "Primary", "100K driving images (70K train / 10K val / 20K test), 10 classes, ~1.8M boxes. "
        "Domains in order: <b>D1 Day/Clear</b> (source) → <b>D2 Night</b> → <b>D3 Rain/Overcast</b> → <b>D4 New Location</b>."],
       ["Cityscapes → Foggy Cityscapes", "Secondary", "2,975 train / 500 val, 8 classes. Masks converted to boxes (standard in DA papers). "
        "Most-cited DA benchmark, so results can be compared with published work."],
       ["Company data", "Private check", "Sanity check only. Never published."]],
      [42, 25, 103])
P("Labels are <b>simulated</b>: the ground truth of an image is revealed only when the method selects it. "
  "Budget milestones: <b>2%, 5%, 8%, 10%</b> of each new domain.")

P("2.9 How it is measured", h2)
table([["Metric", "Meaning in easy words"],
       ["mAP@50, mAP@50:95", "Accuracy. @50 = found the object; @50:95 = also drew a tight box."],
       ["Forgetting (backward transfer)", "How much accuracy on old domains drops after learning a new one."],
       ["Label efficiency", "mAP vs. % labeled — a curve; higher and earlier is better."],
       ["FPS", "Frames per second — proof the detector is still real-time."],
       ["Query precision", "Share of selected images that contain at least one target object (are we wasting labels?)."]],
      [50, 120])
P("Baselines and ablations", h3)
table([["Compared against (baselines)", "Ablations (change one thing at a time)"],
       ["• Zero-shot YOLO-World (lower bound)<br/>• Random selection + LoRA<br/>• Entropy-only selection + LoRA<br/>"
        "• <b>PPAL + LoRA</b> (CVPR'24, also two-stage — the key comparison)<br/>• Full fine-tune (upper bound)",
        "• One-step vs. two-step selection<br/>• With vs. without AlignmentDiscrepancy<br/>• LoRA vs. full fine-tune (value of PEFT)<br/>"
        "• Per-domain adapters vs. one shared adapter (value of isolation)"]],
      [85, 85], zebra=False)

P("2.10 Timeline — 13 weeks, 1 Dec 2026 → 28 Feb 2027", h2)
table([["#", "Phase", "Dates"],
       ["1", "Data pipeline + zero-shot baselines", "1–14 Dec"],
       ["2", "LoRA adapters on heads + FPS check", "15–28 Dec"],
       ["3", "Two-step active loop + label-efficiency curves", "29 Dec – 18 Jan"],
       ["4", "4-domain sequential run, forgetting, ablations", "19 Jan – 8 Feb"],
       ["5", "Paper drafting (in parallel) + final results", "26 Jan – 15 Feb"],
       ["6", "Supervisor review, formatting, polish", "16–28 Feb"],
       ["S", "Stretch: slow drift / new classes", "only if time remains"]],
      [12, 110, 48])
P("<b>Contingency:</b> if the active loop is not done by <b>18 January</b>, drop D4. Three domains with a full forgetting analysis is still publishable. "
  "Target: ICCV 2027 (~7 March 2027).")

P("2.11 Risks and what I do about them", h2)
table([["Risk", "Plan"],
       ["BDD100K splits give too small a domain gap", "Zero-shot pilot in the first two weeks; Foggy Cityscapes is a guaranteed strong gap."],
       ["LoRA slows YOLO-World", "Measure FPS right after Phase 2."],
       ["Forgetting still happens", "Still a valid finding: quantify and explain it."],
       ["Two-step filter gives no gain", "Report it in the ablation; contribution 1 falls back to the one-step score."],
       ["Timeline slips", "Drop D4 by 18 Jan; stretch goals stay off the critical path."]],
      [60, 110])

P("2.12 Words you must be able to explain in one sentence", h2)
table([["Term", "One-sentence meaning"],
       ["Domain", "A setting with its own look: one camera, or one condition like night."],
       ["Open-vocabulary detector", "Detects objects named by text prompts, not only a fixed list learned in training."],
       ["YOLO-World", "Fast open-vocabulary detector (CVPR'24); text embeddings are folded into the heads, so it runs in real time."],
       ["Zero-shot", "Using the model on new data with no extra training."],
       ["Active learning", "Letting the model choose which images a human should label."],
       ["Entropy", "A number for uncertainty: high when the model's class probabilities are spread out."],
       ["Alignment discrepancy", "Mismatch between what a region looks like and the text prompts — hints at missed objects."],
       ["Negative prompts", "Background words (sky, building…) used only to tell objects from background during selection."],
       ["GMM", "Gaussian mixture model: finds natural groups in scores, used here to set the filter threshold per domain."],
       ["LoRA / PEFT", "Train a tiny add-on instead of the whole model (parameter-efficient fine-tuning)."],
       ["Catastrophic forgetting", "Learning a new task destroys performance on old ones."],
       ["Backward transfer", "Change in accuracy on old domains after learning a new one (negative = forgetting)."],
       ["Ablation", "Remove or change one part to see how much it matters."],
       ["PPAL", "Active learning for detection (CVPR'24): uncertainty (DCUS) first, then diversity (CCMS + k-Means++)."],
       ["E²OAL", "Open-set active learning for classification (CVPR'26): filter for purity first, then rank by informativeness."]],
      [45, 125])

# ------------------------------------------------------------------ part 3
story.append(PageBreak())
P("Part 3 — Slide-by-slide talk plan (target 14 minutes)", h1)
P("Your deck: <b>docs/defence/MS_Thesis_DIAA_Defence_7slides.pptx</b> (cover + 7 slides, speaker notes inside). "
  "The panel expects 12–15 minutes. Use the times below; if you run long, shorten 02 Gap and 05 Work so far, never 03 Method.")
table([["Slide", "Time", "Main message (one line)", "Must say"],
       ["Cover", "0:30", "Who I am, what the talk covers.", "Name, supervisor, lab. \"One story: cameras change, detectors break, I keep them accurate cheaply.\""],
       ["01 Problem", "2:00", "Detectors break when the camera changes.", "Problems A, B (core) and C (stretch). Read the problem statement. Point to the three limits: ≤10% labels, real-time, no forgetting."],
       ["02 Gap", "2:00", "Existing methods solve only part.", "Go through the table row by row. \"No column has all ticks except DIAA — and those are design goals that experiments will test.\""],
       ["03 Method", "3:00", "Label few, adapt small, forget nothing.", "Walk the 6 circles left to right. Explain step 1 filter and step 2 rank with one example. Orange = my contributions. Novelty = the combination."],
       ["04 Data &amp; Eval", "2:00", "Public benchmarks that mimic adding cameras.", "D1→D4 on BDD100K; Foggy Cityscapes for comparison. Metrics incl. forgetting, FPS, query precision. PPAL is the key baseline."],
       ["05 Work so far", "1:30", "Exploration shaped the design.", "\"These are exploration studies, not thesis results.\" E²OAL → two-step; PPAL → small budget + baseline; YOLO-World → freeze + LoRA heads."],
       ["06 Timeline", "1:30", "13 weeks, Dec–Feb.", "Phases 1–6, pilot on Night first, contingency: drop D4 by 18 Jan."],
       ["07 Risks", "1:30", "Risks planned, outcomes defined.", "Five risks, one line each (incl. two-step gives no gain → report it). Deliverables. Request to the panel. \"Thank you.\""]],
      [22, 13, 45, 90])
box(["Practise the <b>transition sentences</b> between slides — that is where people lose time.",
     "01 Problem → 02 Gap: \"So if detectors break, why not use existing methods?\"",
     "02 Gap → 03 Method: \"That gap is what DIAA fills. Here is how.\"",
     "03 Method → 04 Data: \"To test this I need data where cameras and conditions change in sequence.\"",
     "04 Data → 05 Work so far: \"Before designing this, I studied and reproduced three key papers.\"",
     "05 Work so far → 06 Timeline: \"With that, here is the plan to finish in 13 weeks.\"",
     "06 Timeline → 07 Risks: \"Finally, what could go wrong, and what you will get at the end.\""], title="Transitions")

# ------------------------------------------------------------------ part 4
story.append(PageBreak())
P("Part 4 — Questions the panel may ask, with short answers", h1)
P("Answer in 30–60 seconds. Start with a direct answer, then one reason, then stop. Practise them out loud. "
  "The <b>tough questions</b> (marked ★) are the ones a careful examiner is most likely to push on — prepare them best.")

P("A. Novelty and positioning", h2)
qa("Q1. What exactly is new in your thesis?",
   "The combination and its evaluation. Active selection designed for an open-vocabulary detector under domain shift, per-domain LoRA on a "
   "real-time detector, and a forgetting + speed evaluation across a sequence of domains. Each piece exists alone; nobody has combined them "
   "for a real-time open-vocabulary detector. I do not claim LoRA or two-step selection themselves are new.")
qa("Q2. How is this different from PPAL?",
   "PPAL uses a closed-set detector on one fixed domain; its two stages are uncertainty, then diversity. Mine uses an open-vocabulary detector "
   "across a chain of domains; step 1 removes useless frames using vision–text margin, step 2 ranks by uncertainty plus vision–text mismatch. "
   "That is why PPAL is my main baseline — it is the fairest comparison.")
qa("Q3. How is this different from E²OAL?",
   "E²OAL is image classification with unknown classes and trains an extra Dirichlet head. Mine is detection under domain shift, training-free, "
   "no extra head. I borrow only the idea \"filter first, then rank\" and optionally its JS-divergence score.")
qa("Q4. Why not just use unsupervised domain adaptation, with no labels at all?",
   "UDA needs heavy training for every target and still trails supervised results. A few well-chosen labels give a big jump at low cost, "
   "which matches how companies actually work. Label-free adaptation for slow drift is my stretch goal.")

P("B. Method", h2)
qa("Q5. Why YOLO-World and not Grounding DINO or OWL-ViT?",
   "The deployment needs real time. YOLO-World-L gets 35.4 AP zero-shot on LVIS at 52 FPS (V100); heavier detectors run at a few FPS "
   "(e.g. DetCLIP-T 2.3 FPS). Its text embeddings are folded into the heads, so open-vocabulary costs almost no speed.")
qa("Q6. ★ Night and fog change low-level features in the backbone. Why adapt only the heads?",
   "Heads-only keeps the adapter tiny, keeps real-time speed, and lets all domains share one backbone. Whether it is enough is a question "
   "my experiments answer: the LoRA vs. full fine-tune ablation shows how much accuracy heads-only leaves behind. If the gap is large, "
   "adding LoRA to the neck is the natural next step.")
qa("Q7. ★ At test time, how does the model know which adapter to use?",
   "In a camera system every frame comes with its camera ID, so a new camera uses its own adapter. For conditions, time of day and weather "
   "are usually known from the clock or metadata. In my experiments the domain is given, which is the standard setting for adapter-based "
   "domain-incremental learning. The shared-adapter ablation shows what happens with no domain ID; automatic domain detection is future work.")
qa("Q8. ★ If adapters are separate and the backbone is frozen, forgetting is zero by design. What is there to measure?",
   "Yes — when the domain is known, isolation protects old domains, and that is the benefit I want to show by measurement, not by assumption. "
   "Forgetting is real for the shared adapter and full fine-tune, so the comparison shows the price of each choice: accuracy, storage, speed. "
   "That is why per-domain vs. shared is an ablation row.")
qa("Q9. What is AlignmentDiscrepancy exactly?",
   "YOLO-World compares each region's visual embedding with the text embeddings of the class names. Discrepancy is high when a region looks "
   "like an object but matches no class prompt well, or when the detector's confidence and the text match disagree. These are likely missed "
   "or confused objects — exactly the ones worth labeling. The exact formula is fixed in the Phase 3 pilot.")
qa("Q10. Won't the filter throw away the hard images you need?",
   "It is deliberately loose — only near-black, very blurred or empty frames, about 5–10%. The threshold is set per domain, so night is "
   "only compared with night. I inspect dropped images by eye and loosen the filter if real scenes are dropped.")
qa("Q11. Why a GMM, and why per domain?",
   "Scores are lower overall in hard domains. One fixed threshold would remove most night images. A GMM finds the natural split between "
   "\"useless\" and \"useful\" scores inside each domain. E²OAL uses a GMM in the same way for its purity filter.")
qa("Q12. How do you choose α and β?",
   "Both scores are normalised to 0–1. I start with equal weights, tune once on the D2 validation set, keep them fixed for later domains, "
   "and report a small sensitivity study.")
qa("Q13. Why LoRA and not other adapters or prompt tuning?",
   "LoRA is small (a few MB), well supported (HuggingFace PEFT), and can be merged into the weights for zero extra inference cost. "
   "Prompt tuning only changes the text side; the heads also do box regression, which LoRA covers.")
qa("Q14. You have only 10 fixed classes. Why does open-vocabulary matter?",
   "The text embeddings power both selection scores (class prompts vs. negative prompts), and they let the system add new classes later "
   "without retraining — my stretch goal RQ6.")

P("C. Data and evaluation", h2)
qa("Q15. Labels are simulated. Is that realistic?",
   "It is the standard protocol in active-learning research — PPAL and E²OAL do the same. Ground truth is revealed only for selected images, "
   "exactly like a real annotator. Real annotation cost is checked privately on company data.")
qa("Q16. ★ How exactly do you define D4 \"New Location\"?",
   "From BDD100K's location metadata I take a region that is not used in D1–D3, and I check there is no overlap. The exact split is fixed in "
   "the first week of Phase 1 and documented. (Be honest: this is finalised in Phase 1.)")
qa("Q17. What if the BDD100K gap is too small?",
   "I measure the zero-shot drop in the first two weeks. If the gap is small, Foggy Cityscapes is a guaranteed strong gap and becomes the "
   "main sequence.")
qa("Q18. Why a 2–10% budget?",
   "In my PPAL reproduction the biggest gain came early: 43.9 → 59.4 mAP when going from 5% to 7.5%, then gains shrank. "
   "Real teams can label a few hundred images per camera, not thousands. I report curves at 2, 5, 8 and 10%.")
qa("Q19. Why both mAP@50 and mAP@50:95?",
   "@50 says whether the object was found; @50:95 also rewards tight boxes. Both are the COCO standard and allow comparison with other papers.")
qa("Q20. What is query precision and why report it?",
   "The share of selected images that contain at least one target object. It shows the selection is not wasting the label budget on empty "
   "frames — the main thing step 1 is supposed to improve. The idea comes from E²OAL.")
qa("Q21. Will you compare with published Foggy Cityscapes numbers?",
   "Yes, as a reference. But most published methods use Faster R-CNN, the whole unlabeled target set, and are not real-time, so the main "
   "comparison is under the same detector and the same label budget.")

P("D. Feasibility", h2)
qa("Q22. Can you finish in 13 weeks on a 12 GB GPU?",
   "Yes: heads-only LoRA is light, YOLO-World fits in 12 GB with a small batch, and the plan has a hard contingency (drop D4 by 18 Jan). "
   "Stretch goals are off the critical path and paper writing runs in parallel.")
qa("Q23. ★ What if your method does not beat PPAL?",
   "That is still a valid result. The ablation shows which part helps and which does not; contribution 1 falls back to the one-step score, "
   "and the LoRA + forgetting evaluation stands on its own.")
qa("Q24. Where is the company data used?",
   "Only as a private sanity check. It is never published, and all reported results are on public data.")

P("E. Questions about the written proposal", h2)
qa("Q25. ★ Your proposal trains with Focal Loss + GIoU, but YOLO-World is trained with a region–text contrastive loss, "
   "IoU loss and distribution focal loss. Why different?",
   "Good catch — the adapters will be trained with YOLO-World's <b>own</b> losses (classification via region–text similarity, "
   "IoU-based box loss and distribution focal loss), so they learn the same way the detector was trained. The wording in the "
   "written proposal is from an early draft and will be corrected. What matters for the thesis is that every method uses the same loss.")
qa("Q26. ★ Full fine-tuning is marked STRETCH in your comparison table, but it is a CORE row in your ablation matrix. Which is it?",
   "They are two different experiments. The <b>ablation row</b> (core) fine-tunes the whole detector with the <b>same small budget</b> "
   "and the same selection, to measure the value of LoRA and its speed and forgetting cost. The <b>upper bound</b> (stretch) trains on "
   "<b>100% of the labels</b> of all domains, only as a reference ceiling. I will name them separately in the thesis.")
qa("Q27. Your proposal says 5–10% budget in some places and 2% in others.",
   "The budget milestones are 2, 5, 8 and 10% of each new domain; 5–10% in RQ2 and the comparison table is the range where I expect "
   "LoRA to recover most of the accuracy. I will write 2–10% consistently.")

# ------------------------------------------------------------------ part 5
story.append(CondPageBreak(110 * mm))
P("Part 5 — Things to fix before the defence", h1)
P("The panel may read your <b>proposal PDF</b>, which is older than your slides. Any mismatch looks careless. Fix these, or at least know them.")
table([["#", "Item", "Where", "Action"],
       ["1", "Roll number shows <b>MSDS26069</b> (correct: MSDS25069)", "Proposal title page; exploration deck cover", "Fix in proposal source"],
       ["2", "Email was <b>msds25069@itudu.pk</b> (correct: msds25069@itu.edu.pk)", "Proposal + both decks", "<b>Done</b> in both decks and .tex (2 Dec); printed PDF still old"],
       ["3", "Proposal still says <b>23-week timeline, starting 22 Sept</b>", "Abstract, 5.2, Summary", "Update to 13 weeks, 1 Dec – 28 Feb"],
       ["4", "Proposal has <b>one-step selection only</b>, no PPAL, no query precision", "1.2 RQ3, 1.3, Stage 4–5, 4.1, 4.2", "Update (design notes §8)"],
       ["5", "Proposal §2 says core = \"Problems <b>B and C</b>\"; §1 says A and B", "Proposal §2 intro", "Change to A and B"],
       ["6", "Risk table says \"Phases 5 and 7 are optional\"", "Proposal §6", "Change to \"Stretch phase S is optional\""],
       ["7", "Stage 1 lists only 6 classes", "Proposal Stage 1", "Use the full 10 BDD100K classes"],
       ["8", "5th risk (two-step gives no gain) was only in speaker notes", "Defence slide \"07 Risks\"", "<b>Done</b> — added to the slide (2 Dec)"],
       ["9", "No plan for D4 definition and domain-ID questions", "—", "Learn answers Q7, Q8, Q16"],
       ["10", "Training loss written as Focal + GIoU — not YOLO-World's own losses", "Proposal Stage 3", "Learn answer Q25; fix after defence"],
       ["11", "Budget \"5–10%\" vs. milestones 2–10%", "RQ2, figure, §4.2 table", "In handout; learn Q27"],
       ["12", "Full fine-tune is STRETCH (§4.2) but a CORE ablation row (Stage 5.1)", "Proposal §4.2 vs 5.1", "Learn answer Q26"],
       ["13", "Word draft (.docx) says \"without <b>needing</b> real-time speed\", no supervisor name", "Thesis_Proposal_…docx", "Never hand it out — PDF only"]],
      [8, 70, 47, 45])
box(["The one-page handout is ready: <b>docs/defence/DIAA_Changes_Since_Proposal.pdf</b>. Print one copy per panel member. It says:",
     "1. Selection is now two-step: filter useless frames, then rank (inspired by E²OAL, CVPR'26).",
     "2. PPAL (CVPR'24) added as the key baseline; one-step vs. two-step added as an ablation.",
     "3. Query precision added as a metric.",
     "4. Timeline: 13 weeks, 1 Dec 2026 – 28 Feb 2027; contingency date 18 Jan 2027.",
     "5. Corrections: Roll No. MSDS25069, email msds25069@itu.edu.pk, core = Problems A and B, all 10 classes, budget 2–10%.",
     "Showing the panel what changed and why reads as careful work, not as a mistake."], bg=CREAM, border=ORANGE, title="Quick fix: a one-page handout")

# ------------------------------------------------------------------ part 6
story.append(CondPageBreak(150 * mm))
P("Part 6 — 6-day preparation schedule (defence: Tuesday 8 December)", h1)
P("You have six days. Each day has <b>one main goal</b> (about 2–3 focused hours). The talk and the answers are practised "
  "<b>out loud</b> — reading silently is not practice. Sunday is lighter on purpose: rest is part of the plan.")
table([["Day", "Goal", "Tasks"],
       ["Wed 2 Dec<br/>(today)", "Know the story",
        "Read Parts 1–2 of this guide. Memorise the 1-minute pitch. Draw the 6-step loop from memory until you can do it without looking. "
        "Open the defence deck once and check the cover (new email) and slide 07 (five risks)."],
       ["Thu 3 Dec", "Know it deeply",
        "Explain the two-step selection and LoRA to a non-expert friend in your own words. Re-read the key slides on PPAL, E²OAL and "
        "YOLO-World in the exploration deck. Read the handout (DIAA_Changes_Since_Proposal.pdf) so you can explain each change. "
        "<b>Send the slides to Dr. Mohsen Ali</b> — this gives him time to reply before the weekend."],
       ["Fri 4 Dec", "Rehearsal 1",
        "Full talk alone with a timer, recorded. Watch it once: where do you rush, say \"umm\", or run long? Target 13–14 min. "
        "Then write the seven ★ answers (Part 4) in your own words."],
       ["Sat 5 Dec", "Answer anything",
        "Answer all 27 questions in Part 4 out loud, 30–60 s each. Apply feedback from the supervisor and your recording "
        "(small changes only). <b>Freeze the slides tonight</b> — no new slides after Saturday."],
       ["Sun 6 Dec", "Mock defence (light day)",
        "Rehearsal 2 in front of a labmate or friend; ask them to interrupt with questions. Note the ones you could not answer "
        "and prepare short answers. Rest for the rest of the day."],
       ["Mon 7 Dec", "Final run and pack",
        "Rehearsal 3 — final timed run. Export the slides to PDF. Print the handout and the proposal (one per panel member); "
        "pack using the Part 7 checklist. Evening: no more rehearsing; read the cheat sheet once; sleep early."],
       ["Tue 8 Dec", "Defence day",
        "Arrive 30 minutes early. Test the projector and clicker with your laptop. Read the cheat sheet (Part 8) once. "
        "Open with the 1-minute pitch. Breathe."]],
      [22, 30, 118])
box(["<b>Optional, if Thursday goes well:</b> with the extra days you could update the proposal itself (Overleaf, using the list in "
     "the design notes §8) and give the panel the new PDF. If not, the one-page handout already covers every change — "
     "do not let the proposal edit eat into rehearsal time."], bg=CREAM, border=ORANGE)

# ------------------------------------------------------------------ part 7
P("Part 7 — On the day", h1)
P("Checklist", h2)
table([["Bring / check", "✓"],
       ["Laptop, charged, with the .pptx <b>and</b> a PDF copy of the slides", "☐"],
       ["Same files on a USB stick and in your email / cloud", "☐"],
       ["HDMI / USB-C adapter and charger", "☐"],
       ["Printed proposal + printed \"Changes since the proposal\" handout (one per panel member)", "☐"],
       ["Speaker notes printed or on phone (only as a backup — do not read from them)", "☐"],
       ["Clicker (if you have one), water, pen and paper to write down questions", "☐"],
       ["Phone on silent", "☐"]],
      [155, 15], boldfirst=False)
P("How to handle questions", h2)
bullets(["<b>Listen to the whole question.</b> Pause one or two seconds before answering — it looks confident, not slow.",
         "<b>Answer first, then explain.</b> \"Yes, because …\" or \"No — the reason is …\". Keep it under a minute.",
         "<b>Use your plan.</b> Many hard questions are already answered by your ablations: \"That is exactly what my per-domain vs. shared adapter ablation tests.\"",
         "<b>Do not bluff.</b> If you do not know: \"That's a good point. I have not tested that yet; I will check it and include it in the thesis.\"",
         "<b>Write down</b> every suggestion from the panel. After the defence, add the decisions to <b>DIAA_design_notes.md</b>.",
         "<b>Be thankful, not defensive.</b> A critical question means they are taking your work seriously."])

# ------------------------------------------------------------------ part 8
story.append(PageBreak())
P("Part 8 — Cheat sheet: key numbers", h1)
P("Look at this page once, just before you walk in.")
table([["Topic", "Number / fact"],
       ["Label budget per new domain", "2%, 5%, 8%, 10%"],
       ["Domain sequence (BDD100K)", "D1 Day/Clear → D2 Night → D3 Rain/Overcast → D4 New Location"],
       ["BDD100K", "100K images · 70K / 10K / 20K · 10 classes · ~1.8M boxes"],
       ["Cityscapes → Foggy", "2,975 train / 500 val · 8 classes · masks → boxes"],
       ["Step 1 filter", "Drops ~5–10% · shortlist ≈ 3× budget · GMM per domain, per round"],
       ["Step 2 rank", "α · BoxEntropy + β · AlignmentDiscrepancy"],
       ["YOLO-World-L (paper)", "35.4 AP zero-shot on LVIS at 52 FPS (V100) · DetCLIP-T 34.4 AP at 2.3 FPS"],
       ["PPAL reproduction (VOC)", "43.9 → 69.2 mAP with 5% → 20% labels; biggest jump +15.5 (5% → 7.5%)"],
       ["E²OAL reproduction (CIFAR-10)", "98.75% with 2 known classes (paper reference 95.94%)"],
       ["Timeline", "13 weeks · 1 Dec 2026 → 28 Feb 2027 · contingency 18 Jan · ICCV 2027 ~7 Mar"],
       ["Hardware", "RTX 3060, 12 GB (proposal floor); 24 GB comfortable"],
       ["Baselines", "Zero-shot · Random · Entropy · PPAL (all + LoRA) · Full fine-tune"],
       ["Ablations", "1-step vs 2-step · ± AlignmentDiscrepancy · LoRA vs full FT · per-domain vs shared"],
       ["Metrics", "mAP@50, mAP@50:95 · forgetting · label efficiency · FPS · query precision"],
       ["Contributions → RQ", "Selection → RQ3 · LoRA heads → RQ2 · Forgetting-aware evaluation → RQ4–5"]],
      [55, 115])
box(["<b>Label few. Adapt small. Forget nothing.</b>"], bg=CREAM, border=ORANGE)


def deco(c, d):
    c.saveState()
    c.setFont("Sans", 8)
    c.setFillColor(GREY)
    if d.page > 1:
        c.drawString(20 * mm, 287 * mm, "DIAA — Defence Preparation Plan")
        c.drawRightString(190 * mm, 287 * mm, "Sadam Hussain · MSDS25069")
        c.setStrokeColor(LINE)
        c.line(20 * mm, 285 * mm, 190 * mm, 285 * mm)
        c.drawCentredString(105 * mm, 10 * mm, str(d.page))
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=16 * mm,
                      title="DIAA — Defence Preparation Plan", author="Sadam Hussain")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 16 * mm, 170 * mm, 263 * mm, id="f")], onPage=deco)])
doc.build(story)
print("ok", OUT)
