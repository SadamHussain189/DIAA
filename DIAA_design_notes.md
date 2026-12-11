# DIAA — Thesis Design Notes (reference for implementation)

Decisions agreed during defence preparation (Dec 2026). Source docs: `proposal_detection.pdf`,
`MS_Thesis_DIAA_Defence_7slides.pptx`. Where this file differs from the proposal, this file is newer.

## 1. Thesis in one paragraph
DIAA = Domain- and Condition-Incremental Active Adaptation. A frozen real-time open-vocabulary detector
(YOLO-World) is adapted to each new camera/condition with a small label budget (2–10% per domain)
chosen by active learning, using one LoRA adapter per domain on the detection heads only. After each
domain: evaluate on the new domain and all earlier domains (forgetting) and measure FPS.

Three contributions:
1. **Two-step dual-modality active selection** (RQ3) — new vs. proposal, see §3.
2. **Per-domain LoRA adapters on detection heads** (RQ2); backbone + text encoder frozen.
3. **Forgetting-aware evaluation**: backward transfer, FPS, component ablation (RQ4–5).

Novelty claim = the combination + its evaluation, not two-stage selection itself and not LoRA itself.

## 2. Data
- **Domain sequence (decided 4 Dec 2026, replaces D3 Rain/Overcast):**
  D1 BDD Day/Clear (source) → D2 BDD Night → **D3 Fog = Foggy Cityscapes β=0.02** → D4 BDD New Location.
  Why: zero-shot showed BDD rain/overcast is *easier* than day (+0.9 / +1.5 / +3.2 mAP@50 S/L/X; per-condition breakdown in §11),
  so it is not a domain shift; fog gives a real gap (−6.2 / −7.4 / −7.7 vs clear Cityscapes). This is risk §6.1 materialising and
  the planned fallback being used.
  Consequences for implementation:
  - D3 is a **different dataset**: new camera, cities (Germany vs. US), label protocol (masks → boxes) AND fog. Report the D3 gap
    two ways: vs. D1 (total shift the system faces) and vs. clear Cityscapes val (fog-only component). Say this openly.
  - D3 has **8 classes** (no traffic light / sign): D3 adapter is trained and evaluated on the 8 Cityscapes classes; D1/D2/D4
    keep 10 (open-vocabulary prompts make this natural). Forgetting on D1/D2 is still measured on 10 classes.
  - D3 pool = Foggy Cityscapes train β=0.02 (2,975 img) → budgets 2/5/8/10% = 60 / 149 / 238 / 298 images; test = foggy val (500).
    Small pool: check that step-1 filter + 3× shortlist still leave enough candidates (3× of 10% ≈ 900, fine).
  - D4 (BDD) comes after D3 (Cityscapes) → stream returns to BDD; forgetting on D1/D2 after D3 is then especially informative.
  - Optional (stretch "slow drift"): β 0.005 → 0.01 → 0.02 as gradually thickening fog.
  - BDD rain/overcast split files (`configs/splits/bdd_d3_rain_*`, `configs/data/bdd_d3_rain_val.yaml`) kept only as evidence
    for the zero-shot analysis; not a domain.
- **Secondary: Cityscapes → Foggy Cityscapes** (8 classes, instance masks → boxes, standard DA convention), still run as the
  standard single-step DA comparison with published numbers (source = clear Cityscapes, not BDD D1).
- Labeling is simulated from ground truth. Budget milestones: 2%, 5%, 8%, 10% of each new domain.
- Company data: private sanity check only, never published.
- **On disk (checked 2 Dec 2026), under `/home/devops/devops/sadam/Data/` (repo symlink `data/` → `../Data`):**
  - `bdd100k/images/100k/{train,val,test}`: official 100K images, 70,000 / 10,000 / 20,000 JPEGs, 1280×720, none corrupt.
    **Labels (done 2 Dec):** `bdd100k/labels/100k/{train,val,test}/<image>.json` = original BDD100K release (2018 per-image
    JSON, from http://128.32.162.150/bdd100k/bdd100k_labels.zip, 190 MB). 1:1 with all 100k images; box2d for the 10
    classes (old names: `bike`, `motor`, `person`); attributes weather / timeofday / scene. The file served as
    `bdd100k_det_20_labels.zip` is WRONG (2,000 video frames, no labels): unusable, deleted 3 Dec; det_20 (2020 relabel) not obtainable
    here (dl.cv.ethz.ch / doc.bdd100k.com do not resolve from this machine). Use val (10k) as the test set; don't tune on it.
    First-pass domain rule (train / val images): D1 daytime+clear 12,477 / 1,764 · D2 night (any weather) 28,028 / 3,929 ·
    D3 day or dawn/dusk + rainy/overcast 11,573 / 1,672. Rejected 4 Dec: zero-shot shows it is NOT a hard domain
    (§11) → D3 is now Foggy Cityscapes (see top of §2). D4 (new location) needs GPS from
    `bdd100k_info.zip` (5.1 GB, same server) or a scene rule (city street / highway / residential); still to decide.
  - `foggy_cityscapes/leftImg8bit_foggyDBF/{train,val}`: official Foggy Cityscapes-DBF (Sakaridis et al.), 2,975 / 500
    images × β ∈ {0.005, 0.01, 0.02}, plus the 550-image refined list;  Standard DA setting uses β = 0.02.
    `cityscapes/gtFine/` (from `gtFine_trainvaltest.zip`, packageID=1, done 2 Dec): 2,975 / 500 / 1,525; matches all 3,475
    foggy train+val images 1:1 (fog images reuse these labels; test labels are placeholders).
    `cityscapes/leftImg8bit/` (from `leftImg8bit_trainvaltest.zip`, packageID=3, done 2 Dec): 2,975 / 500 / 1,525, 2048×1024.
  - **Full audit 2 Dec (`python3 scripts/00_check_data.py`): ALL DATA COMPLETE.** Every image decodes; images ↔ labels 1:1
    in every split; clear ↔ gtFine ↔ foggy (all 3 β) 1:1. Things the data loaders must handle:
    BDD: 447 boxes (0.03%) invalid / outside the 1280×720 image → clip or drop; 680 boxes < 4×4 px → drop;
    class `train` has only 151 boxes (Cityscapes: 171 / 23) → report per-class AP but expect noise (many DA papers drop it);
    old BDD names `bike`/`motor` = Cityscapes `bicycle`/`motorcycle` → one shared class map + text prompts.
    Cityscapes boxes come from `*_gtFine_polygons.json` (8 instance classes, skip `*group` labels); 10 train / 8 val images
    have no target object (keep, they are background). Cityscapes test labels are placeholders → use val as test.
    **Layout (3 Dec):** ONE data folder `../Data/` = unzipped working copy (`bdd100k/ cityscapes/ foggy_cityscapes/`) +
    `weights/` + `archives/` (all original downloads, read-only, ~37 GB; BDD images repacked as `bdd100k_images_100k.tar`
    since no original zip existed) + `README.md` (sources, restore steps) + `SHA256SUMS`. `~/data` and `~/weights` no longer
    exist. Same virtual disk, but the VM storage is RAID (user, 3 Dec) → no external copy needed.

## 3. Active learning step (two-step selection, adapted from E²OAL CVPR'26)
Only the selection step changes; LoRA / domain sequence / evaluation stay as in the proposal.

**Step 1 — Filter (loose).** Remove only useless frames: almost black, extremely blurred, no road users.
- Score per image: region–text margin =
  max similarity to the 10 class prompts − max similarity to *negative prompts*
  (e.g. "building", "sky", "tree", "pole", "billboard", "reflection"), averaged over top-k boxes.
- Threshold: fit a GMM on the scores **per domain, per round** (fog compared with fog, night with night).
- Keep a shortlist of ~3× the round's label budget. Expect to drop only ~5–10% of images.
- Must NOT remove hard conditions (fog, night, rain, low resolution). Those are the domain shift and
  should rank high in step 2. Visually inspect dropped images; if real scenes with visible objects
  are dropped, loosen the filter.

**Step 2 — Rank.** On the shortlist:
`Score(I) = α · BoxEntropy(I) + β · AlignmentDiscrepancy(I)`
- Optional variant: E²OAL-style JS-divergence informativeness in place of plain entropy
  (prefers moderately uncertain boxes).
- Optional signal: boxes close to both a target class and a negative prompt (e.g. person vs.
  "poster of a person") = likely false positives → informative, rank higher.

Notes:
- No extra Dirichlet/auxiliary head (training-free selection). Selection is offline → no FPS impact.
- Negative prompts are used **inside selection only**. Do not train them as classes (BDD has no labels
  for them). Using them at final inference is an optional ablation only, applied to all methods.
- Don't remove images just because they contain confusing objects (hard negatives are valuable).
  Keep a small share (≤ ~10%) of pure background images in the labeled set.
- Augmentation (synthetic fog/blur/downscale) is separate from selection; if used, apply identically
  to every method.

**Pilot first (early Phase 3):** run one round on D2 Night with the one-step score, inspect selected
images. Many junk picks → step 1 is justified. Few junk picks → step 1 may not help; still report it.

## 4. Baselines, ablations, metrics
Baselines (all + LoRA unless noted):
- Zero-shot YOLO-World (lower bound)
- Random selection
- Entropy-only selection
- **PPAL** (CVPR'24; also two-stage: uncertainty → diversity) — the key comparison for step 1/2
- Full fine-tune (upper bound; stretch in proposal)

Ablations (change one factor at a time):
- one-step vs. two-step selection
- with vs. without AlignmentDiscrepancy
- LoRA vs. full fine-tune (value of PEFT)
- per-domain adapters vs. single shared adapter (value of isolation)

Metrics: mAP@50 and mAP@50:95 per domain · forgetting (backward transfer) · label efficiency
(mAP vs. % labeled) · FPS · **query precision** (share of selected images containing ≥1 target object).

## 5. Timeline (1 Dec 2026 → 28 Feb 2027, 13 weeks)
| # | Phase | Dates |
|---|---|---|
| 1 | Data pipeline + zero-shot baselines | 1–14 Dec |
| 2 | LoRA adapters on heads + FPS check | 15–28 Dec |
| 3 | Two-step active loop + label-efficiency curves | 29 Dec – 18 Jan |
| 4 | 4-domain sequential run, forgetting, ablations | 19 Jan – 8 Feb |
| 5 | Paper drafting (parallel) + final results | 26 Jan – 15 Feb |
| 6 | Supervisor review, formatting, polish | 16–28 Feb |
| S | Stretch: slow drift (test-time adaptation) / new classes (open-set) | only if time remains |

**Proposal defence: Tuesday 8 Dec 2026** (moved from 4 Dec; prep plan: `docs/defence/DIAA_Defence_Preparation_Plan.pdf`,
6-day schedule 2–8 Dec). Bring the one-page "Changes since the proposal" handout. Updating the proposal PDF before
the defence is optional (only if it doesn't cost rehearsal time); otherwise update it after, with panel feedback.

Contingency: if the active loop is not done by 18 Jan, drop D4 (3 domains + forgetting is still publishable).
Target venue: ICCV 2027 (~7 Mar 2027) — confirm.

## 6. Risks
- Too small domain gap in BDD splits → zero-shot pilot in first two weeks; Foggy Cityscapes as fallback.
  **Happened (4 Dec):** rain/overcast had no gap → fallback applied, D3 = Foggy Cityscapes. Night gap is real. D4 gap still unmeasured.
- LoRA slows YOLO-World → benchmark FPS right after Phase 2.
- Forgetting still happens → valid finding; quantify and explain.
- Two-step filter gives no gain → report in ablation; contribution 1 falls back to one-step score.

## 7. Open items
- Proposal PDF and old deck say roll number MSDS26069; correct is **MSDS25069**.
- Proposal Stage 4 / comparison table do not yet include two-step selection or PPAL baseline.
- Full open-set (E²OAL-style unknown discovery) for detection = future work / stretch with new-classes RQ6.

## 8. Proposal updates to make (do this first on the new machine)
The proposal PDF is older than these notes. Update its source (LaTeX / Overleaf) as follows:

| Proposal section | Change |
|---|---|
| Title page | Roll No: MSDS26069 → **MSDS25069**. Email → **msds25069@itu.edu.pk** (both **done** in `.tex` 2 Dec; email also in both decks) |
| Abstract | "approximately 23-week core timeline" → 13-week timeline, 1 Dec 2026 – 28 Feb 2027 |
| 1.2 Research Questions, RQ3 | Add: "…and does a two-step selection (filter useless frames, then rank) outperform one-step selection and PPAL?" |
| 1.3 Contributions, (1) | Rename to **Two-Step Dual-Modality Active Acquisition**: step 1 loose filter (region–text margin vs. negative prompts, per-domain GMM), step 2 rank by α·BoxEntropy + β·AlignmentDiscrepancy. Cite E²OAL (CVPR'26) as inspiration; novelty = criteria for detection under domain shift, not two-stage itself |
| 2. Methodology, Stage 4 | Replace the single score with the two-step procedure from §3 of these notes (shortlist ≈ 3× budget, per-domain threshold, no extra head, offline → no FPS cost) |
| 2. Methodology, Stage 5 | Baselines: add **PPAL** (two-stage uncertainty → diversity). Ablation: add one-step vs. two-step |
| 4.1 Metrics | Add **query precision** (share of selected images with ≥1 target object) |
| 4.2 Comparison Table | Add rows: PPAL + LoRA (CORE baseline); Two-step DIAA (proposed); keep one-step DIAA as ablation row |
| 5.2 Timeline | Replace "Starting September 22, 2026 … 23 weeks" and the phase table with the 13-week table in §5 |
| 5.2 Contingency | "if Stage 4 is not complete by week 13" → "by 18 January 2027" |
| 6. Risks | Add: two-step filter gives no gain → report in ablation, fall back to one-step score |
| 7. Summary | "compressed 23-week core timeline" → 13-week timeline |
| 2. Methodology intro | "[CORE] items alone (Problems B and C …)" → **Problems A and B** (C = stretch) |
| 2. Stage 1 | Class list "(car, bus, truck, person, bicycle, traffic light/sign)" → all 10 BDD100K classes |
| 2. Stage 3 | Training objective "Focal Loss + GIoU" → YOLO-World's own losses (region–text classification loss, IoU box loss, DFL), same for every method |
| 2. Stage 1 domains, RQ1, §3 figure | D3 Rain/Overcast → **D3 Fog (Foggy Cityscapes β=0.02)**; give the reason (no zero-shot gap for rain, §11); RQ1 "in rain" → "in fog"; note D3 = 8 classes and a dataset change |
| RQ2, §3 figure, §4.2 table | Label budget "5–10%" → **2–10%** (milestones 2/5/8/10%) |
| 4.2 Comparison Table | Name the two full-FT variants apart: same-budget full FT = CORE ablation (value of PEFT); 100%-label joint training = STRETCH upper bound. Expand "ADA" (active domain adaptation) |
| 6. Risks | "Phases 5 and 7 are explicitly optional" → "stretch phase S is optional; drop D4 by 18 Jan" |
| Abstract | Order of (a)(b)(c) should match Problems A/B/C in §1 |
| hypersetup | `pdftitle` → full thesis title |

## 9. Folder contents (repo `DIAA/`, reorganised 1 Dec 2026 from the old `Thesis1_Defence/` folder; all its files are
in DIAA, so the old-layout backup and pre-change deck copies were deleted 3 Dec)
- `docs/proposal/proposal_detection.pdf` — original proposal (older; see §8). Its source is `proposal_detection.tex`
  (email + roll number fixed there 2 Dec; PDF not rebuilt — no LaTeX installed on this machine; use Overleaf or install texlive).
- `docs/proposal/Thesis_Proposal_Detection_MultiCamera.docx` — earliest Word draft (Sept 2026), history only. Has errors
  not in the PDF ("without *needing* real-time speed", no supervisor name, different novelty claim). Never hand it out.
- Exploration deck email fixed 2 Dec (its cover still says MSDS26069 — historical deck, left as is).
- `docs/exploration/MS_Thesis_DIAA.pptx` — exploration deck shown to supervisor (E²OAL, PPAL, YOLO-World studies), not thesis results
- `docs/defence/MS_Thesis_DIAA_Defence_7slides.pptx` — defence deck (cover + 7 slides, speaker notes), includes two-step selection
  Slide 07 now lists 5 risks (added "two-step filter gives no gain", 2 Dec).
- `docs/defence/DIAA_Changes_Since_Proposal.pdf` — one-page panel handout (proposal vs. current plan); rebuild with
  `python3 docs/defence/build_handout.py docs/defence/DIAA_Changes_Since_Proposal.pdf`
- `docs/defence/slides_build/build.py` + `icons/` — regenerates the defence deck (python-pptx, lxml):
  `cd docs/defence/slides_build && python3 build.py ../../exploration/MS_Thesis_DIAA.pptx ../MS_Thesis_DIAA_Defence_7slides.pptx icons`
- `docs/defence/DIAA_Defence_Preparation_Plan.pdf` — 15-page defence prep guide (pitch, idea in easy words, talk plan,
  27 likely panel questions with answers incl. 7 ★ tough ones, fix list, 6-day schedule to 8 Dec, cheat sheet). Rebuild (needs reportlab):
  `python3 docs/defence/build_plan.py docs/defence/DIAA_Defence_Preparation_Plan.pdf`
- `configs/` (domains, class + negative prompts, `exp/` one yaml per experiment) · `diaa/` Python package
  (`data/ models/ selection/ train/ eval/`) · `scripts/` numbered entry points · `notebooks/` · `results/` (tracked)
  · `runs/` (not tracked)
- `data` → `../Data` (bdd100k/, cityscapes/, foggy_cityscapes/, archives/) and `weights` → `../Data/weights`
  (yolov8{s,l,x}-worldv2.pt, copied from `../yolo_world_inference/`) — relative symlinks, git-ignored (`/data`, `/weights`
  anchored in `.gitignore` so the code package `diaa/data/` is NOT ignored). Datasets go in `../Data`, never in `diaa/data/`.
- `DIAA_design_notes.md` — this file (single source of truth; keep it updated)
- `CLAUDE.md` — loads this file automatically in Claude Code
- `../Data/` — the only data folder: working copy + weights + read-only `archives/` backup (see §2); restore steps in `../Data/README.md`.
- Never copy company data (e.g. `../yolo_world_inference/`) into this repo.

**Hardware (confirmed on this machine):** RTX 3060, 12 GB VRAM (= proposal floor), Python 3.12. All FPS numbers on this GPU.

## 10. Where to start on the new machine
1. Update the proposal (§8).
2. Phase 1 (1–14 Dec): BDD100K domain split D1–D4, Foggy Cityscapes boxes, YOLO-World zero-shot mAP per domain
   (answers RQ1 and checks the domain gap is large enough).
3. Then Phase 2 (LoRA on heads + FPS), Phase 3 (pilot on D2 Night, then two-step loop).

## 11. Thesis-I evaluation deck (started 3 Dec 2026, PAUSED by user)
Supervisor's general instructions: `docs/defence/Thesis-1 _ Thesis-2 Presentation.pdf`. Max 20 slides, 10 min; must show
≥3 SOTA works, latest two works, ≥3 results the student computed by running existing methods (say "I ran the authors'/existing
code"), ≥1 quantitative table, ≥1 qualitative slide, ≥1 failure/limitation slide, hardware + compute cost, Thesis-II timeline,
references, appendix (Overleaf, GitHub, README, timeline breakdown). No screenshots of tables/plots; file name
`SadamHussain_Final-Eval-1.pptx`. Also requires GitHub repo + commit history (no commits made yet: ask user).
- **Literature plan (decided 4 Dec):** only papers the user has studied AND run: E²OAL (CVPR'26), PPAL (CVPR'24), YOLO-World
  (CVPR'24). Order newest first. Slide 5 (≥3 SOTA) = E²OAL → PPAL → YOLO-World. Slide 6 (latest two) = E²OAL + **PPAL as a
  temporary slot**: the user is reproducing a newer paper that will replace PPAL on slide 6 (PPAL then stays on slides 5 and 8 as
  key baseline → 4 reproduced results). Build the deck so this swap is a one-place change. Not used (user hasn't studied them):
  PAL (CVPR'26, beats PPAL on BDD, no public code), ABME (ICLR'26), CDIOD (CVPR'26), and the HSA-DINO / OW-OVD / ContinualTTA /
  UPRE list from the exploration deck. If the panel asks "PPAL is from 2024, is there newer work?": E²OAL is the newest
  studied; PPAL chosen because it is reproducible.
- **Deck BUILT (4 Dec, first full draft; 7 Dec: 19 main + 3 appendix):** `docs/eval1/SadamHussain_Final-Eval-1.pptx`, 18 main + 3 appendix slides, sections in
  the supervisor's order (08 Quantitative = zero-shot table, PPAL/E²OAL, hardware & cost; 09 Qualitative = examples + failure
  cases). Rebuild: `.venv/bin/python docs/eval1/build_eval.py docs/exploration/MS_Thesis_DIAA.pptx docs/eval1/SadamHussain_Final-Eval-1.pptx`
  (numbers read from results/ at build time; native tables/charts; slide 06 second paper = `LATEST_WORKS` in the script).
  **7 Dec, supervisor:** each of the latest two works on its OWN slide with details + architecture diagram → slide 6 = E²OAL,
  slide 7 = PPAL (Figure 1a/1b, native shapes redrawn from paper + authors' code; cards: key details / my run / take-lacks).
  Swapping PPAL = replace its dict in `LATEST_WORKS` (incl. diagram columns). Slides 7–18 → 8–19; prep guide renumbered.
  7 Dec (user): D4 removed from the DATA slide only (3-box sequence, Table 1 without D4) because its rule is not fixed;
  plan unchanged (D4 still on Next steps / Timeline, contingency cut). Prep guide slide 4 + Q13 updated.
  Slide 4 title → "Three Domains, Two Real Shifts: Night and Fog"; subtitle no longer claims SOTA splits (only the fog
  setting is standard); D1 box no longer labelled "source" (all three boxes plain). Guide updated.
  Table 1 caption → "Domains in order of arrival. Each domain was tested first: night and fog lower zero-shot accuracy;
  rain does not" (decision framed as measured, not as a correction); data-audit line moved to speaker notes; notes say "My domains arrive one after another" (no "chain"). Guide updated.
  PPAL slide 7 uses the paper's notation (Eq. 4): w_c = 1 + αβ·log(1 + γ·d_c), γ = e^(1/α) − 1, α = 0.3, β = 0.2, d_c = EMA
  class difficulty (code: quality q_c = 1 − d_c, β called u; same formula). Score ≥ 0.05 marked "authors' config" (not in paper).
  PPAL detector box titled "RetinaNet: train, then infer" (paper's figure shows a generic detector; we show the one we ran); note under it: "Any detector works (plug-and-play); RetinaNet in my run".
  Rain wording framed as tested, not as a correction: slide 4 notes "Rain was tested too but showed no drop, so fog is used";
  slide 10 (zero-shot table) row "BDD Rain/Overcast (tested, not used)" (first column widened to fit) + notes reworded. Guide updated.
  Slide 17 (Next steps): title "Next: Adapters, the Active Loop, All Domains in Order", card "All domains D1 → D4 + ablations",
  notes "all domains in sequence" (no "chain"). Slide 18 timeline row → "All domains in order, forgetting, ablations". The word "chain" is now gone from the deck and the prep guide.
  Slide 17 subtitle → "What remains for Thesis-II" ("in order" removed; it repeated the title).
- **Git (11 Dec 2026):** GitHub repo `SadamHussain189/DIAA` (origin/main), to be kept **private** (supervisor added as
  collaborator when needed; public only after publication). The user commits and pushes after each phase (not Claude).
  `.gitignore` excludes data/weights symlinks, runs/, model files, ALL images/videos (except `docs/defence/slides_build/icons/`),
  archives, `_backup/` folders, caches and secrets. `requirements.txt` pins the `.venv` versions. `README.md` skeleton
  (status, domains, layout, setup, reproduce, results, references) is updated at the end of every phase.
  Prep guide/deck work paused 11 Dec; next = Phase 1 finish (training pools, 2 px vs 4 px box rule: code drops < 2 px,
  slide 4 says < 4 px) then Phase 2.
  Still open: Overleaf + GitHub links (shown "to be added" on Appendix 1; do after the slides are final), user review of the
  draft, possible newer paper (user reads/reproduces it first; FairFAL results exist in ../FairFAL/results but NOT used).
  Visual QA: LibreOffice AppImage in the session scratchpad (no system install; sudo needs a terminal).
  **Prep guide (4 Dec):** Claude Doc "DIAA Thesis-I Evaluation: Defence Preparation Guide" (https://claude.ai/artifact/2ko1zGEQjE1zzLkJgDbWt5):
  thesis end to end, talk plan, every slide point explained, A1–A3, numbers cheat sheet, 50 Q&A, glossary.
  A2 caption fixed 4 Dec ("bus and motorcycle lose the most in fog"; bus −14.2, motorcycle −13.2); old deck in `docs/eval1/_backup/`.
- Reproduced results available (real, RTX 3060): PPAL (authors' code, RetinaNet R50, VOC07+12, 5%→20%: 43.9→69.2 mAP@50, ~17.5 h)
  and E²OAL (authors' code, CIFAR-10, 2/3/4 known classes, 11 rounds: final acc 98.75/98.17/95.50%, query precision
  0.63/0.69/0.63). Copied to `results/reproduced/`.
- Third method = YOLO-World-v2 zero-shot on our domains (`scripts/01_build_eval_sets.py`, `02_zero_shot_eval.py`).
  **COMPLETE (4 Dec)** — `results/zero_shot/zero_shot.{json,csv}` (incl. per-class AP@50), logs `run_s.log`, `run_lx.log`.
  mAP@50 / mAP@50:95, val sets, imgsz 640, FP16, conf 0.001, iou 0.7, text prompts = class names, no training:

  | Set (n img) | S | L | X |
  |---|---|---|---|
  | D1 day/clear (1,764) | 28.12 / 16.54 | 37.62 / 22.78 | 39.74 / 23.83 |
  | D2 night (3,929) | 21.78 / 12.16 | 30.10 / 17.65 | 31.40 / 18.40 |
  | D3 rain/overcast (1,672) | 29.04 / 16.79 | 39.15 / 23.65 | 42.95 / 26.70 |
  | Cityscapes (500) | 31.66 / 19.51 | 42.81 / 27.32 | 43.66 / 28.17 |
  | Foggy β=0.02 (500) | 25.50 / 16.99 | 35.42 / 23.22 | 35.96 / 23.91 |

  Gap (mAP@50) S / L / X: night −6.3 / −7.5 / −8.3 vs D1; fog −6.2 / −7.4 / −7.7 vs Cityscapes; **D3 +0.9 / +1.5 / +3.2 (no gap)**.
  → Night and fog are real shifts and do NOT shrink with model size (argument for per-domain adaptation).
  S mAP identical to the paused 3 Dec run (deterministic). Wall time on RTX 3060: S ~2 min, L ~3 min, X ~3.5 min (all 3 ≈ 9 min);
  D2 night is the longest set (26 / 49 / 69 s).
- **Speed** (`scripts/05_extra_analysis.py --latency-only` → `results/zero_shot/latency.json`; FP16, fused, 640×640, forward only):
  S / L / X batch-1 latency 16.6 / 23.3 / 23.9 ms (60 / 43 / 42 FPS) · batch-16 GPU throughput 3.3 / 12.4 / 21.2 ms/img
  (299 / 81 / 47 img/s) · params 12.7 / 46.8 / 72.9 M. End-to-end `predict()` FPS (incl. decode/pre/post): S 40.6 · L 28.2 · X 30.3
  (S was 38.6 on 3 Dec → ±5% run-to-run noise).
  **Caveat:** at batch 1 this VM is CPU / kernel-launch bound for S and L (enqueue time = total time, GPU util ~30% S, ~66% L);
  only X saturates the GPU (100%, hits the 170 W power cap, 88 °C). That is why X looks as fast as L end-to-end. For the deck
  quote batch-1 latency (= one live camera) and batch-16 throughput (= model cost), not end-to-end FPS. The first latency run
  (unfused, text features on CPU → copied every forward) gave nonsense (X 80 ms) and was replaced. The GPU idles at ~68 °C;
  watch temperatures in long LoRA runs.
- **Per-condition breakdown, YOLO-World-v2-L** (`05_extra_analysis.py` → `results/zero_shot/weather_breakdown.json`), mAP@50 / @50:95:
  day clear 37.62 / 22.78 (1,764) · day overcast **46.53** / 30.14 (1,039) · day rainy **42.06** / 25.67 (396) · day snowy 36.29 / 21.64 (422)
  · day foggy 54.95 / 29.42 (only 5 img, ignore) · dawn/dusk 34.24 / 19.58 (778) · night clear 29.66 / 17.21 (3,274) · night rainy 32.92 / 21.26 (286).
  → Rain and overcast are EASIER than day/clear; snow ≈ −1.3; dawn/dusk −3.4; only night hurts (−8). The BDD weather tags give
  no hard daytime domain. Caveat: subsets differ in object mix/size and scene, so cross-subset mAP is not a pure weather effect
  (not analysed). **Decided 4 Dec (user): option (a), D3 = Foggy Cityscapes β=0.02** (details §2). Rejected: synthetic rain/fog on BDD (would
  clash with augmentation), dawn/dusk + snowy (small gap, ~1.2k val img), rain/overcast as a "mild shift" control domain.
  `04_plots.py` / `03_qualitative.py` updated (D1, D2, Cityscapes-clear reference, D3 Fog); `zero_shot_domains.png` regenerated.
- **Qualitative figures DONE (4 Dec)** — `scripts/03_qualitative.py` → `results/qualitative/` (YOLO-World-v2-L zero-shot, ~4.5 min):
  examples D1 / D2, same Cityscapes scene clear vs. D3 fog (`frankfurt_000000_000576`), 3 worst D2-night failures,
  `failure_stats.json`. Images picked by a fixed rule (see script docstring), not by hand.
  **Confidence threshold = 0.04**, chosen as F1-optimal (IoU ≥ 0.5, class-aware, one-to-one) on 500 random D1 *train* images
  (seed 0), never on val; same value for every domain. F1 0.545 at 0.04 vs. 0.395 at the Ultralytics default 0.25.
  First run used 0.25 → model looked far worse than it is (correct BDD detections mostly score 0.05–0.2); those outputs are
  kept in `results/qualitative_backup_conf025/` (do not use in slides). mAP numbers are unaffected (computed over all thresholds).
  Results at 0.04 — mean per-image miss rate (images with ≥ 8 GT): day 50.1% (1,595 img) vs. night 64.0% (3,314 img).
  Night miss rate per class: rider 100%, train 100%, traffic light 78.5%, traffic sign 67%, car 62.6%, bicycle 61%,
  person 49.7%, motorcycle 47.2%, truck 47%, bus 40.9%.
  Findings for the analysis / limitation slides:
  (1) **Poor score calibration under shift** — zero-shot scores on driving data are very low; a default threshold hides most
      correct boxes. Relevant to selection (box entropy uses these scores).
  (2) **Small / distant objects** dominate misses; for tiny boxes a few-pixel offset drops IoU below 0.5.
  (3) **Ego-vehicle hood detected as "car"** and storefront as "bus" (D1 example) → typical false positives, motivates
      negative prompts / hard-negative selection.
  (4) **"rider" is never correctly detected** (100% missed) — the prompt is ambiguous vs. person / bicycle; prompt wording or
      adaptation needed.
  (5) Night failures = cars visible only as headlights / tail lights.
  Caveat: "missed" = no same-class prediction with IoU ≥ 0.5 (not one-to-one), a per-image recall-style measure, not mAP.
- Done: `04_plots.py` (PPAL / E²OAL curves in `results/figures/`), `05_extra_analysis.py`. `02_zero_shot_eval.py` now saves after every set and merges with earlier models'
  results (re-running one model keeps the others). `.venv` created (torch 2.15 cu132, ultralytics 8.4.226, peft, python-pptx).
