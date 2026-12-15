# DIAA Runbook: step-by-step progress tracker

**Last updated:** 15 Dec 2026 · **Thesis window:** 1 Dec 2026 → 28 Feb 2027 (13 weeks)

What this file is for: one place that shows every step of the thesis in order, from the top-level phases down to single
commands. For each step it gives what was done, what went wrong, what was changed, and what comes next.
**Decisions and their reasons live in `DIAA_design_notes.md`** (the single source of truth; § numbers below point there).
This runbook is the checklist. Update both when a step finishes.

Legend: ✅ done · ⏳ in progress / next · ☐ not started · ⚠️ problem found · 🔁 changed from the plan · ❓ open decision

---

## 0. Overview

| # | Phase | Planned | Status | Done on |
|---|---|---|---|---|
| 1 | Data pipeline + zero-shot baselines | 1–14 Dec | ✅ | 11 Dec |
| 2 | LoRA adapters on the head + FPS check | 15–28 Dec | ✅ | 12 Dec (~2 weeks early) |
| 3 | Two-step active loop + label-efficiency curves | 29 Dec – 18 Jan | ⏳ next (can start now) | |
| 4 | All 4 domains in order, forgetting, ablations | 19 Jan – 8 Feb | ☐ | |
| 5 | Thesis / paper writing + final results | 26 Jan – 15 Feb | ☐ | |
| 6 | Supervisor review, formatting, polish | 16–28 Feb | ☐ | |
| S | Stretch: slow drift (β 0.005 → 0.02), new classes | only if time remains | ☐ | |
| – | Side tracks: proposal update, Eval-1 deck, git | ongoing | partly | |

**Progress:** 2 of 6 phases done, roughly a third of the experimental work. The main contribution (two-step active
selection, Phase 3) and the main results (forgetting, ablations, Phase 4) are still ahead.
**Hard gate:** if the active loop is not done by **18 Jan 2027**, drop D4 (3 domains + forgetting is still publishable).

Domain sequence (final, §2): **D1** BDD day/clear city street → **D2** BDD night (all scenes) →
**D3** Foggy Cityscapes β = 0.02 (8 classes) → **D4** BDD day/clear highway. Model: **YOLO-World-v2-L**.

All commands are run from the repo root with `.venv/bin/python`.

---

## Phase 0: Setup and planning (Sept – 1 Dec 2026) ✅

| Step | What | Status | Notes |
|---|---|---|---|
| 0.1 | Proposal written (`docs/proposal/proposal_detection.{tex,pdf}`) | ✅ | Older than the design notes; see side track A |
| 0.2 | Exploration study: E²OAL, PPAL, YOLO-World (`docs/exploration/MS_Thesis_DIAA.pptx`) | ✅ | |
| 0.3 | Reproduce PPAL (authors' code, RetinaNet R50, VOC) | ✅ | 43.9 → 69.2 mAP@50, ~17.5 h → `results/reproduced/` |
| 0.4 | Reproduce E²OAL (authors' code, CIFAR-10) | ✅ | acc 98.75 / 98.17 / 95.50 %, query precision 0.63 / 0.69 / 0.63 |
| 0.5 | Repo reorganised into `DIAA/` (configs, `diaa/` package, numbered scripts, results) | ✅ | 1 Dec |
| 0.6 | Plan change: one-step → **two-step selection** (adapted from E²OAL), add **PPAL baseline**, 13-week timeline, budgets 2–10 % | 🔁 ✅ | §3, §8 |
| 0.7 | Proposal defence (8 Dec), with the prep plan + "changes since proposal" handout | ✅ | `docs/defence/` |

⚠️ **Problems in this phase**
- Roll number written as MSDS26069 in old documents → fixed to **MSDS25069** in the proposal `.tex` and both decks (2 Dec).

---

## Phase 1: Data pipeline + zero-shot baselines (1–11 Dec) ✅

| Step | What | Command | Status | Result / output |
|---|---|---|---|---|
| 1.1 | Download BDD100K images + labels, Cityscapes gtFine + leftImg8bit, Foggy Cityscapes-DBF, weights S/L/X | manual | ✅ 2 Dec | `../Data/` + read-only `archives/` + `SHA256SUMS` |
| 1.2 | Full data audit | `scripts/00_check_data.py` | ✅ 2 Dec | every image decodes, images ↔ labels 1:1 in every split |
| 1.3 | Build domain splits + YOLO eval sets | `scripts/01_build_eval_sets.py` | ✅ | `configs/splits/`, `configs/data/`, `data/yolo/` |
| 1.4 | Zero-shot mAP, S/L/X, all sets | `scripts/02_zero_shot_eval.py --models s l x` | ✅ 4 Dec, D1 city + D4 re-run 11 Dec | `results/zero_shot/zero_shot.{json,csv}` (~9 min) |
| 1.5 | Qualitative + failure figures | `scripts/03_qualitative.py` | ✅ 4 Dec | `results/qualitative/` (~4.5 min) |
| 1.6 | Plots (PPAL / E²OAL curves, zero-shot by domain) | `scripts/04_plots.py` | ✅ | `results/figures/` |
| 1.7 | Per-weather breakdown + latency S/L/X | `scripts/05_extra_analysis.py` | ✅ | `weather_breakdown.json`, `latency.json` |
| 1.8 | Choose D1 / D4 by scene tag | `01_build_eval_sets.py` | ✅ 11 Dec | D1 city 6,647 / 933 · D4 highway 3,582 / 514 |
| 1.9 | Measure D4 gap before committing to it | `02_zero_shot_eval.py` | ✅ 11 Dec | −7.2 mAP@50 (L) → D4 kept |
| 1.10 | Build training pools + D1 dev split (seed 0) | `scripts/06_build_train_pools.py` | ✅ 11 Dec | `configs/splits/pools_summary.json`, 20 overlap checks = 0 |
| 1.11 | Choose model: **YOLO-World-v2-L** | – | ✅ 11 Dec | +10 mAP over S, ~2 below X, 43 FPS |
| 1.12 | Git: first commits, private repo, README skeleton | user | ✅ | `SadamHussain189/DIAA` |

**Key results:** zero-shot mAP@50 (L): D1 city 42.69 · D2 night 30.10 (**−12.6**) · D3 fog 35.42 (−7.3 vs D1; −7.4 vs
clear Cityscapes) · D4 highway 35.52 (**−7.2**). The gaps do not shrink with model size.

| Part | Images | Budgets 2 / 5 / 8 / 10 % |
|---|---|---|
| D1 dev (tuning only) | 500 | – |
| D1 pool | 6,147 | 123 / 307 / 492 / 615 |
| D2 pool | 28,028 | 561 / 1,401 / 2,242 / 2,803 |
| D3 pool | 2,975 | 60 / 149 / 238 / 298 |
| D4 pool | 3,582 | 72 / 179 / 287 / 358 |

⚠️ **Problems found → 🔁 what was changed**

| # | Problem | Change | Date |
|---|---|---|---|
| P1 | `bdd100k_det_20_labels.zip` was the wrong file (2,000 video frames, no labels); det_20 servers unreachable | Used the original 2018 per-image JSON labels (1:1 with all 100k images); bad zip deleted | 2–3 Dec |
| P2 | 447 BDD boxes invalid / outside the image; many tiny boxes | Clip to image, **drop a box if width or height < 2 px** (same rule for train and test, every domain) | 11 Dec |
| P3 | **D3 Rain/Overcast had no domain gap** (+1.5 mAP@50 L, *easier* than day) | **D3 → Foggy Cityscapes β = 0.02** (planned fallback, risk §6). D3 is now a dataset change too, with 8 classes | 4 Dec |
| P4 | Qualitative figures at conf 0.25 made the model look far worse than it is (correct boxes score 0.05–0.2) | Conf **0.04** = F1-optimal on 500 D1 *train* images; old outputs kept in `qualitative_backup_conf025/` | 4 Dec |
| P5 | First latency run was nonsense (X 80 ms: unfused model, text features copied from CPU each forward) | Re-measured fused, text features on GPU | 4 Dec |
| P6 | End-to-end FPS misleading: VM is CPU / launch-bound at batch 1 (X looked as fast as L) | Report **batch-1 latency** (one camera) + **batch-16 throughput** (model cost) | 4 Dec |
| P7 | Old D1 (all day/clear scenes) already contained 3,582 highway images → D4 would not be new | **D1 = city street only, D4 = highway**; new D1 is easier, so the night gap grew −7.5 → −12.6 | 11 Dec |
| P8 | D2 night contains highway scenes too | Kept (user); state openly in the thesis | 11 Dec |
| P9 | No GPS in the labels | D4 = "new scene type", not "new city"; `bdd100k_info.zip` not downloaded | 11 Dec |
| P10 | Git ignored all JSON / logs → Phase 1 commit missed result files | User un-ignored them; PPAL / E²OAL logs stay local | 11 Dec |

Observations kept for the thesis: "rider" never detected zero-shot (prompt ambiguous); ego-vehicle hood detected as
"car"; night misses = cars seen only as lights; small / distant objects dominate misses; `train` class has only ~20–170
boxes, so its AP is noise.

---

## Phase 2: LoRA adapters on the head + FPS (11–14 Dec) ✅

| Step | What | Command | Status | Result |
|---|---|---|---|---|
| 2.1 | LoRA conv, model loader, training loop | `diaa/models/lora.py`, `diaa/models/yolo_world.py`, `diaa/train/adapter_trainer.py` | ✅ 11 Dec | LoRA on the 18 convs of cv2 + cv3; rank 8 = 290 k params (0.62 %) |
| 2.2 | Correctness self-test | `scripts/07_train_adapter.py --selftest` | ✅ | fresh adapter = no-op (diff 0); merged = unmerged; save/load exact; all non-LoRA tensors bit-identical after training |
| 2.3 | Zero-shot reference on D1 dev | – | ✅ | 38.38 / 22.87 |
| 2.4 | Tune on D1 dev, one factor at a time (lr, epochs, rank, 2 % budget) | `scripts/08_tune_d1.py` | ✅ 11 Dec | best lr 3e-3, 30 ep, rank 8 → 46.84 (+8.5) |
| 2.5 | Noise + lr-edge check (3 seeds; lr 1e-2) | `scripts/08_tune_d1.py --check` | ✅ 11 Dec | noise ±0.15 mAP@50; 3e-3 beats 1e-3 by ~3 std; 1e-2 worse |
| 2.6 | **Freeze settings** (lr 3e-3, 30 ep, rank 8, α 16, wd 1e-4, batch 16) | `configs/exp/adapter_frozen.yaml` | ✅ 11 Dec | used unchanged for D2–D4 and every method |
| 2.7 | D2 night adapter, random 10 % (2,803 img), test once | `scripts/07_train_adapter.py --pool bdd_d2_night_pool --budget 10 --val bdd_d2_night_val` | ✅ 12 Dec | **30.10 → 40.16 mAP@50 (+10.1)**; rider +24.8, traffic light +21.5; 23.8 min |
| 2.8 | FPS: original vs unmerged vs merged | `scripts/09_fps_adapter.py` | ✅ 12 Dec | merged **43.7 FPS = original**; unmerged −24 % |
| 2.9 | D3 fog pipeline check, random 2 % (60 img) | `07_train_adapter.py --pool foggy_cityscapes_b002_pool --budget 2 --val foggy_cityscapes_b002_val` | ✅ 14 Dec | 35.42 → 36.73 (+1.3); rare classes drop |
| 2.10 | README Results + Reproduce updated | – | ✅ | |
| 2.11 | **Commit + push Phase 2** | user | ⏳ **not done yet** | `lora.py`, trainer, scripts 07–09, `results/phase2/`, `adapter_frozen.yaml` are untracked |

⚠️ **Problems found → 🔁 what was changed**

| # | Problem | Change | Date |
|---|---|---|---|
| P11 | Training a domain would update BatchNorm running stats → silently changes the shared model (forgetting) | **All BN frozen** (eval mode); checked: 208 BN stats bit-identical after training | 11 Dec |
| P12 | Tuning used single runs; differences ≤ 1.1 mAP; best lr at the grid edge | Added 3-seed noise check + lr 1e-2 → 3e-3 confirmed, then frozen | 11 Dec |
| P13 | Unmerged adapter costs 24 % latency at batch 1 | **Adapters are always merged** for evaluation and deployment → zero speed cost (risk §6 closed) | 12 Dec |
| P14 | D3 at 2 %: bus −10.7, train −12.1, truck −3.9 AP@50; the 60 random images hold only 3 bus / 2 train / 7 truck boxes | Observation, settings stay frozen. Argument for active selection (class balance matters at tiny budgets) | 14 Dec |
| P15 | Fixed 30 epochs = very few updates at tiny budgets (D3 2 %: 120, D1 2 %: 240) → may under-train | Observation only; settings stay frozen | 14 Dec |

Rule of thumb from 2.5: **differences < ~0.5 mAP@50 between single runs are noise; use ≥ 3 seeds when it matters.**

---

## Phase 3: Two-step active loop + label-efficiency curves (planned 29 Dec – 18 Jan) ⏳ NEXT

Phase 2 finished early, so Phase 3 can start now. `diaa/selection/` and `diaa/eval/` are still empty.
Script names below are proposals (continue the numbering).

### ❓ Decide before coding (needs the user)
- **D1. Rounds:** one-shot selection per budget (2, 5, 8, 10 % picked independently), or incremental rounds
  (2 → 5 → 8 → 10 %, each round picks more images using the adapter trained on the previous round)? Incremental is the
  usual AL protocol (PPAL / E²OAL do it) and gives the label-efficiency curve in one run.
- **D2. Retrain per round:** fresh adapter on all labels so far (cleaner), or continue from the last adapter (faster)?
- **D3. Which domain(s) for the curves:** D2 night only (largest pool, pilot domain), or D2 + D3 + D4?

### Steps

| Step | What | Output | Status |
|---|---|---|---|
| 3.0 | Commit Phase 2 (user) | git | ⏳ |
| 3.1 | Let `07_train_adapter.py` train on a **given image list** (`--list file.txt`), not only random | script change | ☐ |
| 3.2 | **Scoring cache:** run the current model (zero-shot or last adapter) over a pool once and save per image: boxes, class scores, region embeddings, region–text similarities | `diaa/selection/score_pool.py` → `runs/phase3/scores/<pool>_<round>.npz` | ☐ |
| 3.3 | **Baselines:** random (exists) + entropy-only (mean / top-k box entropy) | `diaa/selection/{random,entropy}.py` | ☐ |
| 3.4 | Query-precision metric (share of picked images with ≥ 1 target object) + class histogram of picks | `diaa/eval/query.py` | ☐ |
| 3.5 | **Pilot (§3): one round on D2 night with the one-step score** α·BoxEntropy + β·AlignmentDiscrepancy | `scripts/10_pilot_d2.py`, contact sheet of picked images | ☐ |
| 3.6 | Inspect pilot picks: many junk frames (black, blurred, no road users) → step 1 is justified; few → step 1 may not help (still report it) | note in §3 + change log | ☐ |
| 3.7 | **Step 1 filter:** negative prompts (`configs/prompts/negative.yaml`: building, sky, tree, pole, billboard, reflection), region–text margin over top-k boxes, **GMM threshold per domain per round**, shortlist ≈ 3 × budget | `diaa/selection/two_step.py` | ☐ |
| 3.8 | Check the filter: expect ~5–10 % dropped; **look at the dropped images**; if real scenes with objects are dropped (esp. fog / night), loosen it. D3: 3 × 10 % ≈ 900 of 2,975, enough | contact sheet + counts | ☐ |
| 3.9 | **Step 2 rank:** α·BoxEntropy + β·AlignmentDiscrepancy on the shortlist; keep ≤ 10 % background images (only D3 has empty images) | `two_step.py` | ☐ |
| 3.10 | **Tune α / β once on D1 dev**, then freeze (same rule as the adapter settings) | `configs/exp/selection_frozen.yaml` | ☐ |
| 3.11 | **PPAL baseline on YOLO-World:** difficulty-calibrated uncertainty → category-conditioned diversity (port from the authors' code we ran) | `diaa/selection/ppal.py` | ☐ |
| 3.12 | **Label-efficiency curves** at 2 / 5 / 8 / 10 %: random, entropy, PPAL, one-step DIAA, two-step DIAA; ≥ 3 seeds where gaps < 0.5 | `scripts/11_al_curves.py` → `results/phase3/` + plot | ☐ |
| 3.13 | Optional variants: JS-divergence informativeness instead of entropy; "near a negative prompt" false-positive signal | ablation rows | ☐ |
| 3.14 | Notes §3 / §12 / README / this runbook updated; user commits Phase 3 | docs | ☐ |

**Success check:** two-step ≥ one-step and ≥ PPAL at the small budgets (2–5 %), with higher query precision.
**If not (risk §6):** report it in the ablation; contribution 1 falls back to the one-step score.
**Deadline:** 18 Jan 2027, otherwise drop D4.

---

## Phase 4: All domains in order, forgetting, ablations (planned 19 Jan – 8 Feb) ☐

### ❓ Decide before Phase 4 (needs the user)
- **D4. Which adapter at test time?** With one adapter per domain, testing an old domain with its own adapter gives
  zero forgetting by construction. Options: (a) domain ID is known per camera (say so; forgetting then comes only from
  shared parts, and the shared-adapter ablation shows the forgetting that isolation avoids); (b) automatic adapter
  choice (extra work). The thesis must state which one, clearly.
- **D5. Initialising a new adapter:** from zero (fresh) or from the previous domain's adapter?

| Step | What | Output | Status |
|---|---|---|---|
| 4.1 | Evaluation code: mAP@50 and @50:95 per domain after each step → accuracy matrix, **backward transfer**; D3 on 8 classes, D1 / D2 / D4 on 10 | `diaa/eval/forgetting.py` | ☐ |
| 4.2 | Sequential run D1 → D2 → D3 → D4 for every method and budget | `scripts/12_sequence.py` → `results/phase4/` | ☐ |
| 4.3 | Report the D3 gap two ways: vs D1 (total shift) and vs clear Cityscapes (fog only) | table | ☐ |
| 4.4 | Ablation: one-step vs two-step | | ☐ |
| 4.5 | Ablation: with vs without AlignmentDiscrepancy | | ☐ |
| 4.6 | Ablation: LoRA vs **full fine-tune at the same budget** (value of PEFT) | | ☐ |
| 4.7 | Ablation: per-domain adapters vs **one shared adapter** (value of isolation → shows forgetting) | | ☐ |
| 4.8 | FPS of the final system (merged adapter per domain) | `09_fps_adapter.py` | ☐ |
| 4.9 | Secondary benchmark: Cityscapes → Foggy Cityscapes single-step DA vs published numbers (source = clear Cityscapes) | table | ☐ |
| 4.10 | Seeds: ≥ 3 for every headline comparison | | ☐ |
| 4.11 | Optional: negative prompts at final inference (applied to all methods) | ablation | ☐ |
| 4.12 | Stretch: 100 %-label joint training upper bound | | ☐ |

---

## Phase 5: Writing + final results (planned 26 Jan – 15 Feb) ☐

| Step | What | Status |
|---|---|---|
| 5.1 | Confirm target venue (ICCV 2027, deadline ~7 Mar 2027) | ❓ |
| 5.2 | Thesis chapters: intro, related work (E²OAL, PPAL, YOLO-World + others), method, setup, results, limitations | ☐ |
| 5.3 | Final tables / figures generated from `results/` (no screenshots) | ☐ |
| 5.4 | State openly: D3 = dataset change; D2 includes highway; D4 = scene type, not city; `train` AP is noise | ☐ |
| 5.5 | README final, repo clean | ☐ |

## Phase 6: Review + polish (planned 16–28 Feb) ☐
Supervisor review → fixes → formatting → submission. Repo stays private until publication.

## Stretch (only if time remains) ☐
Slow drift (fog β 0.005 → 0.01 → 0.02, test-time adaptation); new classes / open-set (E²OAL-style unknown discovery).

---

## Side tracks

### A. Proposal update (§8): 1 of ~20 items done
- ✅ Roll number MSDS25069 + email in `proposal_detection.tex`
- ☐ Everything else in the §8 table (13-week timeline, RQ3 two-step + PPAL, Stage 4 two-step, PPAL baseline,
  query precision, D3 Fog, budgets 2–10 %, YOLO-World losses, contingency date, risks, hypersetup, …)
- ⚠️ No LaTeX on this machine → PDF not rebuilt (use Overleaf or install texlive)

### B. Thesis-I evaluation deck (`docs/eval1/`): paused 11 Dec
- ✅ 19 main + 3 appendix slides built; prep guide (Claude Doc) written
- ☐ Slide 4: "< 4 px" → "< 2 px"
- ☐ Switch D1 to city street, add D4 highway, update the night gap and every D1-based number / plot
- ☐ Overleaf + GitHub links on Appendix 1 (after the slides are final)
- ☐ Possible newer paper replaces PPAL on slide 7 (user reads / reproduces it first)

### C. Git
- ✅ Phase 1 committed and pushed · ⏳ **Phase 2 not committed** · user commits after each phase; README updated each phase

---

## Change log of this runbook
- 15 Dec 2026: created from the design notes (§2, §5, §11–§13), README and the repo state.
