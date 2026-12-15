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
  D1 BDD Day/Clear city street (source) → D2 BDD Night → **D3 Fog = Foggy Cityscapes β=0.02** → D4 BDD Day/Clear highway
  ("new location" = new scene type, no GPS; decided 11 Dec, details below).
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
    (§11) → D3 is now Foggy Cityscapes (see top of §2). D4 (new location): **no GPS** (decided 11 Dec, user: not
    needed for the thesis; `bdd100k_info.zip` will not be downloaded). **Decided 11 Dec (user, option A):**
    **D1 = day + clear + scene "city street"** (6,647 train / 933 val) · **D4 = day + clear + scene "highway"** (3,582 / 514)
    → D1 vs D4 differ only in scene type; in the thesis say "new scene type", not "new city". **D2 stays ALL night images**
    (all scenes, incl. highway/residential, 28,028 / 3,929) → say openly that D2 already contains some highway scenes.
    Other day/clear scenes (residential 2,134 / 314, parking lot, tunnel …) are in no domain. Sets: `bdd_d1_day_clear_city_*`,
    `bdd_d4_day_clear_highway_*` (`01_build_eval_sets.py`); old all-scene `bdd_d1_day_clear_*` kept because the Eval-1 deck,
    figures and the §11 numbers use it (deck/figures NOT yet switched to the new D1).
    **D4 gap measured 11 Dec → real shift, D4 kept.** Zero-shot mAP@50 / @50:95 (log `results/zero_shot/run_d1city_d4.log`,
    old json/csv backed up in `results/zero_shot_backup_before_d1city_d4/`):
    new D1 city (933 img) S 32.33/19.02 · L 42.69/25.47 · X 44.51/26.29 — D4 highway (514) S 25.03/15.25 · L 35.52/22.05 · X 36.09/22.40.
    Gaps vs new D1 (mAP@50, S/L/X): **D4 −7.3 / −7.2 / −8.4** (@50:95 only −3.8 / −3.4 / −3.9) · night −10.6 / −12.6 / −13.1 ·
    fog −6.8 / −7.3 / −8.6. D4 has 2 `train` boxes (D1 city: 0) → on the same 9 classes the D4 gap is still −5.0 / −6.1 / −5.8.
    Per class (L): person −19.2, motorcycle −22.5 (few boxes on highway: 103 person, 16 motorcycle), truck −6.7, car −3.8;
    bus +4.5, traffic sign +5.0. Highway boxes are smaller (mean area 0.54% vs 0.72% of image) → D4 shift = small/distant
    objects + different class mix, not only "scene". Say this in the thesis. Gap does not shrink with model size (like night/fog).
    Note: city-only D1 is EASIER than the old all-scene D1 (L 42.69 vs 37.62) → the night gap grows from −7.5 to −12.6 (L).
    Deck / plots / prep guide still show the old D1 and gaps; update them when the deck work resumes.
  - **Training pools BUILT (11 Dec)** — `scripts/06_build_train_pools.py` (seed 0, deterministic) → `configs/splits/*_{pool,dev}.txt`,
    `configs/data/*_{pool,dev}.yaml`, YOLO labels in `data/yolo/<set>/`, summary `configs/splits/pools_summary.json`, log
    `results/build_pools.log`. Labels = ground truth (simulated annotator), same 2 px box rule as the test sets.
    | Part | Images | Boxes | Budgets 2 / 5 / 8 / 10 % |
    |---|---|---|---|
    | D1 dev (tuning only) | 500 | 10,737 | – |
    | D1 pool (day/clear city) | 6,147 | 134,127 | 123 / 307 / 492 / 615 |
    | D2 pool (night, all scenes) | 28,028 | 458,671 | 561 / 1,401 / 2,242 / 2,803 |
    | D3 pool (Foggy CS β=0.02, 8 cls) | 2,975 | 51,961 | 60 / 149 / 238 / 298 |
    | D4 pool (day/clear highway) | 3,582 | 57,673 | 72 / 179 / 287 / 358 |
    **Three parts, one job each:** pool = unlabeled images the method picks from (only picked images get labels);
    D1 dev = labeled, for tuning settings once (lr, epochs, LoRA rank, α/β) → frozen for D2–D4 and for every method;
    test (val) = final results only, never tuning. 20 overlap checks (every part vs every part and vs BDD val / Cityscapes
    val) = all 0. BDD pools have **no** empty images; D3 has 10 → the "≤10% background images" rule (§3) can only apply to D3.
    `train` class is very rare (D1 pool 23 boxes, D4 8, D2 30, D3 168) → per-class AP for train is noise.
    Thesis wording: "Hyperparameters were tuned once on a held-out part of the D1 training split and kept fixed for all
    later domains and all methods; test sets were never used for tuning."
  - `foggy_cityscapes/leftImg8bit_foggyDBF/{train,val}`: official Foggy Cityscapes-DBF (Sakaridis et al.), 2,975 / 500
    images × β ∈ {0.005, 0.01, 0.02}, plus the 550-image refined list;  Standard DA setting uses β = 0.02.
    `cityscapes/gtFine/` (from `gtFine_trainvaltest.zip`, packageID=1, done 2 Dec): 2,975 / 500 / 1,525; matches all 3,475
    foggy train+val images 1:1 (fog images reuse these labels; test labels are placeholders).
    `cityscapes/leftImg8bit/` (from `leftImg8bit_trainvaltest.zip`, packageID=3, done 2 Dec): 2,975 / 500 / 1,525, 2048×1024.
  - **Full audit 2 Dec (`python3 scripts/00_check_data.py`): ALL DATA COMPLETE.** Every image decodes; images ↔ labels 1:1
    in every split; clear ↔ gtFine ↔ foggy (all 3 β) 1:1. Things the data loaders must handle:
    BDD: 447 boxes (0.03%) invalid / outside the 1280×720 image → clip or drop; 680 boxes < 4×4 px (audit count only). **Box rule (decided 11 Dec, user): drop a box if width OR height < 2 px after
    clipping to the image** (`MIN_SIDE = 2.0` in `01_build_eval_sets.py`; same rule for train and test, every domain);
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
  **Happened (4 Dec):** rain/overcast had no gap → fallback applied, D3 = Foggy Cityscapes. Night gap is real. D4 (day/clear highway vs city) gap measured 11 Dec: −7.2 mAP@50 (L) → real, D4 kept (§2).
- LoRA slows YOLO-World → benchmark FPS right after Phase 2. **Closed (12 Dec):** merged adapter = 43.7 FPS, identical to the original (unmerged would be −24%), §13.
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
- `docs/RUNBOOK.md` — step-by-step checklist (phases → steps → commands; done / problems / changes / next). Decisions stay
  in this file; update the runbook whenever a step finishes.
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
  archives, `_backup/` folders, caches, secrets, `*.pdf` / `*.pptx` / `*.png`, and `results/reproduced/**/*.log`
  (PPAL / E²OAL run logs stay local, user 11 Dec). Result JSONs and our own run logs ARE tracked (user un-ignored `*.json` / `*log`). `requirements.txt` pins the `.venv` versions. `README.md` skeleton
  (status, domains, layout, setup, reproduce, results, references) is updated at the end of every phase.
  Prep guide/deck work paused 11 Dec. Phase 1 data work DONE 11 Dec (pools built, §2); next = Phase 2 (LoRA on heads + FPS). **Deck to-do when resumed:** slide 4 "< 4 px" → "< 2 px"; switch D1 to city street, add D4 highway, update
  night gap and all D1-based numbers/plots (§2, §12).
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

## 12. Change log (what changed and why; newest first — add an entry for EVERY decision/change)
- **15 Dec 2026 — `docs/RUNBOOK.md` added (user).** Why: one checklist showing what is done, what failed and what was changed,
  and what comes next, step by step. It also lists open decisions for Phase 3/4 (rounds one-shot vs incremental, retrain per
  round, curve domains, adapter choice at test time, new-adapter init). Notes remain the source of truth for decisions.
- **12 Dec 2026 — Phase 2 complete; adapters are always merged for evaluation and deployment.** Why: FPS check (§13)
  shows merged = original speed (43.7 FPS), unmerged = −24% at batch 1. The D2 night adapter (random 10%) gives +10.1 mAP@50
  on D2 test (30.10 → 40.16). Risk §6 "LoRA slows YOLO-World" closed.
- **11 Dec 2026 — Adapter settings FROZEN (user): lr 3e-3, 30 epochs, rank 8, α 16** (wd 1e-4, batch 16, AdamW, warm-up +
  cosine, AMP, grad clip 10). Why: best on D1 dev; noise check (3 seeds) shows 3e-3 > 1e-3 by ~3 std on both metrics and 1e-2
  is worse (§13). Stored in `configs/exp/adapter_frozen.yaml`; code defaults (`adapter_trainer.py`, `07_train_adapter.py`)
  changed 1e-3 → 3e-3 to match. Used unchanged for D2–D4 and all methods. Next: step 3 = D2 night adapter, random 10%.
- **11 Dec 2026 — D1 tuning done; provisional settings lr 3e-3, 30 epochs, rank 8, α 16.** Why: best mAP@50 on D1 dev
  (46.84 vs zero-shot 38.38) in a one-factor-at-a-time search (§13). Not frozen yet: differences are ≤ 1.1 mAP from single
  runs and the best lr is at the edge of the grid → user to decide on a noise / lr-edge check before freezing.
- **11 Dec 2026 — Phase 2 starts on D1 (not D2).** Why: settings are tuned on the D1 dev split only (decision above), so
  the first adapter runs must be on D1; D2 comes after the settings are frozen.
- **11 Dec 2026 — YOLO-World-v2-L for all thesis experiments (user).** Why: +10 mAP@50 over S, only ~2 below X, 43 FPS at
  batch 1 on the RTX 3060, X costs ~1.7× GPU time per image (batch 16) for ~2 mAP. Fits training in 12 GB easily.
- **11 Dec 2026 — Git: result JSONs and our own logs now tracked; PPAL / E²OAL logs kept local.** User commented out the
  `*.json` / `*log` ignore rules (Phase 1 commit had left out zero_shot.json per-class AP, latency, weather breakdown,
  pools_summary, run logs; ~2 MB, all regenerable) and asked to keep `results/reproduced/**/*.log` out of GitHub.
- **11 Dec 2026 — Training pools built; dev split from D1 only (500 img, seed 0); D2/D3/D4 pool = whole train split.**
  Why D1-only dev: a labeled dev set in every domain (e.g. 500 img when D4's 2% budget is 72) would hide the real label
  cost and invite reviewer criticism; no dev set at all would mean guessing settings. Tuning once on the source domain and
  freezing settings is realistic (no time to re-tune for a new camera) and fair (same settings for all methods). D3 budgets
  stay as planned (60/149/238/298). Dev and pools come from TRAIN only; test sets untouched. Budgets rounded half up.
- **11 Dec 2026 — Minimum box size = 2 px (not 4 px).** Boxes with width or height < 2 px (after clipping) are dropped.
  Why: all results were already computed with 2 px; 4 px would drop only 0.13–0.23% more boxes per test set (D1 city 26,
  D2 night 84, D4 highway 18, D3 fog 23) → no real effect, but would force re-running every number; 2 px is closer to the
  standard benchmark practice (keep all boxes); boxes this small vanish at 640 px input anyway (BDD ×0.5, Cityscapes ×0.31).
  To do: slide 4 says "< 4 px" → fix to "< 2 px" when deck work resumes.
- **11 Dec 2026 — D4 zero-shot gap measured → D4 kept.** Day/clear highway vs day/clear city: −7.3 / −7.2 / −8.4 mAP@50
  (S/L/X), −5.0 / −6.1 / −5.8 on the same 9 classes. Why measured: rain had turned out to be no shift (4 Dec); D4 needed the same
  check before committing. Shift = smaller objects + different class mix (person, motorcycle drop most). Details §2.
- **11 Dec 2026 — D1 = day/clear CITY STREET only (was all day/clear scenes); D4 = day/clear HIGHWAY.** Why: D4 "new location"
  is defined by BDD's scene tag; if D1 kept all scenes it would already contain 3,582 highway images and D4 would not be new.
  Keeping D1 and D4 both day/clear means only the scene changes. Option A of three (B = highway + residential, C = residential).
  Side effects: new D1 is easier (L 42.69 vs 37.62) → night gap grows to −12.6 (L); old all-scene D1 sets kept for the
  Eval-1 deck until it is updated.
- **11 Dec 2026 — D2 stays ALL night images (all scenes).** Why (user): keep D2 as it is. Consequence, to state openly:
  D2 contains some highway/residential scenes, so D4 is not fully unseen by the time it arrives.
- **11 Dec 2026 — No GPS for D4.** Why (user): the thesis does not need real geographic locations; GPS would have needed
  `bdd100k_info.zip` (5.1 GB). In the thesis, D4 = "new scene type", not "new city".
- **4 Dec 2026 — D3 Rain/Overcast → D3 Fog (Foggy Cityscapes β=0.02).** Why: zero-shot showed rain/overcast is easier than
  day/clear (no shift); fog has a real gap. Details §2, §11.
- **4 Dec 2026 — Qualitative confidence threshold 0.25 → 0.04.** Why: 0.25 hid most correct boxes; 0.04 is F1-optimal on
  D1 train images (never val). Details §11.
- **2 Dec 2026 — Roll number MSDS26069 → MSDS25069, email fixed** in proposal `.tex` and decks. Why: typo in old documents.
- Earlier plan changes vs the proposal (two-step selection, PPAL baseline, 13-week timeline, 2–10% budgets): see §8.

## 13. Phase 2 — LoRA adapters on the head (started 11 Dec 2026)
**Step 1 DONE (11 Dec): adapter + training code, verified.**
- Code: `diaa/models/lora.py` (own LoRAConv2d, add / freeze_bn / save / load / merge), `diaa/models/yolo_world.py` (load L
  with fixed class prompts), `diaa/train/adapter_trainer.py` (training loop), `scripts/07_train_adapter.py` (random budget
  from a pool, `--selftest`). Runs go to `runs/phase2/<name>/` (adapter.pt, result.json, train_list.txt); never overwritten.
- Head of YOLO-World-v2-L = 6.0 M of 46.8 M params: box branch cv2 (0.86 M) + class-embedding branch cv3 (5.12 M) + cv4
  contrastive head (BN + scale/bias). **LoRA on the 18 convs of cv2 + cv3**; cv4, backbone, neck, text features frozen.
  Rank 8 → 290,304 adapter params = 0.62% of the model (≈ 1.2 MB per domain in fp32).
- LoRA conv: A = k×k conv in→r (same stride/padding), B = 1×1 conv r→out, B zero-init (fresh adapter = exact no-op),
  scale = α/r (default α = 16, r = 8). **Merged into the conv weights for evaluation/deployment → same architecture and
  speed as the original model** (FPS check = step 4).
- **All BatchNorm frozen (eval mode, stats never updated)** — otherwise training a domain would silently change the shared
  model and cause forgetting.
- Training: YOLO-World's own losses via Ultralytics v8DetectionLoss (cls BCE on region-text scores, CIoU, DFL; default
  gains); fixed vocabulary = domain class names (not Ultralytics' multimodal random-negative text sampling); Ultralytics
  default augmentation (mosaic off for the last 5 epochs); AdamW, 1-epoch linear warm-up + cosine, AMP fp16, grad clip 10.
  Defaults (to be tuned on D1 dev): lr 1e-3, wd 1e-4, 30 epochs, batch 16, r 8, α 16.
- Evaluation = merged copy of the model, same protocol as zero-shot (imgsz 640, FP16, conf 0.001, iou 0.7).
- **Checks passed:** fresh adapter output == base (max diff 0); merged == unmerged (float64 rel diff 1e-8; fp32 ~1e-4 is
  cuDNN TF32 rounding); adapter save/load round-trip exact; only the 36 LoRA tensors are trainable; after training, all 652
  non-LoRA tensors incl. 208 BN running stats are bit-identical to the original; fresh-adapter eval on D1 test = 42.69 =
  the Phase-1 zero-shot number (eval path correct).
- **Zero-shot reference on the D1 dev split (500 img), L: mAP@50 38.38 / mAP@50:95 22.87** (the number tuning must beat).
- Smoke run (64 img, 2 epochs): 38.65 / 22.44 on dev, peak GPU memory 1.4 GB at batch 16, ~1 s per iteration incl. data.

**Step 2 DONE (11 Dec, 22:59): tuning on D1 dev** — `scripts/08_tune_d1.py` → `results/phase2/tuning_d1.{json,log}`, runs in
`runs/phase2/tune_*`. Random selection (sel seed 0), one factor at a time, criterion = mAP@50 on D1 dev (zero-shot 38.38 / 22.87).
| Stage | Setting (others fixed) | dev mAP@50 / @50:95 | Train min |
|---|---|---|---|
| 1 lr (r8, 30 ep, 615 img) | 3e-4 · 1e-3 · **3e-3** | 45.19 / 26.54 · 46.35 / 27.04 · **46.84** / 26.87 | 5.3 each |
| 2 epochs (lr 3e-3) | 15 · **30** · 60 | 45.71 / 26.61 · **46.84** / 26.87 · 45.83 / 26.53 | 2.7 · 5.3 · 10.6 |
| 3 rank (α = 2r) | 4 · **8** · 16 | 45.74 / 26.84 · **46.84** / 26.87 · 46.77 / 26.94 | 5.3 each |
| 4 small budget (2% = 123 img) | best settings | 44.12 / 25.51 | 1.1 |
**Provisional best: lr 3e-3, 30 epochs, rank 8, α 16** (wd 1e-4, batch 16, rest as step 1). Adapter at 10% = +8.5 mAP@50
over zero-shot on dev; at 2% = +5.7. Peak GPU memory 1.55 GB. Caveats: (1) one seed per run → all settings lie within
~1.1 mAP, probably near run-to-run noise, i.e. the adapter is NOT sensitive to these settings (good: robust); (2) best lr is
at the top edge of the grid; (3) @50:95 is best at lr 1e-3 (27.04), not 3e-3. Not yet frozen — see change log.

**Step 2b DONE (11 Dec, finished ~23:45): noise + lr-edge check** — `scripts/08_tune_d1.py --check` →
`results/phase2/tuning_d1_check.{json,log}`. Same 615 images, 30 ep, rank 8; only the training seed changes.
| lr | dev mAP@50 (seeds 0/1/2) | mean ± std | mAP@50:95 mean ± std |
|---|---|---|---|
| 1e-3 | 46.35 / 46.14 / 46.16 | 46.22 ± 0.12 | 26.89 ± 0.21 |
| **3e-3** | 46.84 / 46.56 / 46.64 | **46.68 ± 0.14** | **27.10 ± 0.20** |
| 1e-2 | 46.03 (seed 0) | – | 26.48 |
→ **Training noise ≈ ±0.15 mAP@50** (std over seeds, same images). 3e-3 beats 1e-3 by 0.46 (~3 std) on BOTH metrics; 1e-2 is
worse → 3e-3 is a real optimum, not a grid-edge artefact. Epoch/rank results re-read with this noise level: 15 / 60 epochs
(−1.1 / −1.0) and rank 4 (−1.1) are really worse; rank 16 (−0.07) = rank 8 within noise → rank 8 (half the size) kept.
Rule of thumb for later comparisons: differences < ~0.5 mAP@50 between single runs are noise; use ≥ 3 seeds when it matters.
**Settings FROZEN (11 Dec, user)** → `configs/exp/adapter_frozen.yaml`. Step 3 (D2 night adapter, random 10% = 2,803 img,
test once on D2 test, zero-shot reference 30.10 / 17.65) started 12 Dec → `runs/phase2/d2_night_rand2803_frozen_s0/`,
log `results/phase2/d2_night_rand10.log`.

**Step 3 DONE (12 Dec): D2 night adapter, random 10% (2,803 img), frozen settings, tested once on D2 test (3,929 img).**
Result copied to `results/phase2/d2_night_rand10_result.json`. Train 23.8 min, peak GPU 1.5 GB.
**D2 test mAP@50 30.10 → 40.16 (+10.1); mAP@50:95 17.65 → 22.00 (+4.4).** Night gap vs D1 city zero-shot (42.69) shrinks
from −12.6 to −2.5. Per class AP@50 (zero-shot → adapter): rider 6.3 → 31.1 (+24.8, the "rider never detected" failure is
largely fixed), traffic light 15.1 → 36.5 (+21.5), traffic sign +14.3, car +12.9, person +10.2, truck +9.9, bus +4.3,
motorcycle +2.2, bicycle +0.9, train 0.4 → 0.1 (30 train boxes in the pool: noise). Biggest gains = classes that were
worst at night zero-shot (small lights/signs, ambiguous rider prompt). Single run (seed 0); noise ≈ ±0.15 on D1 dev.
Next: step 4 = FPS (original vs adapter unmerged vs merged).

**Step 4 DONE (12 Dec): FPS with adapter** — `scripts/09_fps_adapter.py` → `results/phase2/fps_adapter.{json,log}`. Same
protocol as Phase 1 (FP16, 640×640, forward only), D2 adapter, median of 5 interleaved repeats:
| Variant | Batch-1 latency | Batch-16 GPU throughput | Params |
|---|---|---|---|
| Original L (fused) | 22.89 ms = **43.7 FPS** | 11.84 ms/img = 84.5 img/s | 46.81 M |
| Adapter unmerged (side branch) | 28.29 ms = 35.4 FPS (**+23.6%**) | 12.63 ms/img (+6.7%) | 47.10 M |
| **Adapter merged (DIAA)** | 22.88 ms = **43.7 FPS (±0%)** | 11.83 ms/img (±0%) | 46.81 M |
→ **Risk "LoRA slows YOLO-World" closed: merged adapter = zero speed cost and zero extra parameters**; a naive unmerged
adapter would cost 24% latency at batch 1 (extra branch + 18 head Conv+BN left unfused; the VM is launch-bound at batch 1,
so extra small kernels hurt latency more than throughput). Merged vs unmerged output in fp16: max rel diff 1.6e-3 (fp16
rounding). Original matches Phase 1 (23.3 ms, ±5% noise).
**PHASE 2 COMPLETE (12 Dec 2026, planned 15–28 Dec → ~2 weeks ahead).** Next: Phase 3 (pilot on D2 night with one-step
score, then the two-step active loop).

**D3 pipeline check (14 Dec): PASSED.** Foggy Cityscapes (8 classes, PNG 2048×1024) runs end to end with the frozen settings.
Random 2% = 60 img, 4 it/epoch → only 120 updates, 0.6 min; tested once on foggy val (500) → `results/phase2/d3_fog_rand2_result.json`.
**mAP@50 35.42 → 36.73 (+1.3); mAP@50:95 23.22 → 22.77 (−0.5).** Per class AP@50: rider +18.8, person +7.9, motorcycle +6.4,
car +5.1, bicycle −0.9, truck −3.9, bus −10.7, train −12.1. Boxes in the 60 images: person 402, car 486, bicycle 69, rider 30,
motorcycle 19, **truck 7, bus 3, train 2** → the classes that DROP are exactly those with almost no labels: with so few
examples the adapter shifts their scores and loses some zero-shot knowledge ("rare-class forgetting" inside a domain).
Points for Phase 3/thesis: (1) at tiny budgets class balance of the selected set matters → argument for active selection
over random (random picks almost no truck/bus/train); (2) fixed 30 epochs = very few updates for tiny budgets (D3 2%: 120,
D1 2%: 240) — may under-train; observation only, settings stay frozen. Single run, no conclusions on D3 gains yet.
