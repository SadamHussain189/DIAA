# DIAA: Domain- and Condition-Incremental Active Adaptation for Real-Time Object Detection

MS Thesis, Information Technology University (ITU), Lahore
**Author:** Sadam Hussain (MSDS25069) · **Supervisor:** Dr. Mohsen Ali

A real-time open-vocabulary detector (YOLO-World) is adapted to each new camera domain (day, night, fog, …)
using only a small labeling budget (2–10% of each domain). Active learning chooses which images to label, and
one small LoRA adapter per domain is trained on the detection heads only, while the backbone and text encoder
stay frozen. After every domain the model is tested on the new domain **and all earlier ones**, which measures
forgetting, and its speed (FPS) is measured as well.

**Contributions**
1. **Two-step active selection:** first filter out useless frames (region–text margin against negative prompts,
   with a per-domain GMM threshold), then rank the rest by box uncertainty plus image–text alignment discrepancy.
2. **Per-domain LoRA adapters** on the detection heads, so earlier domains are protected.
3. **Forgetting-aware evaluation:** backward transfer, FPS, label efficiency, query precision and component ablations.

---

## Status

| Phase | Dates | Status |
|---|---|---|
| 1. Data pipeline + zero-shot baselines | 1–14 Dec 2026 | ✅ done (11 Dec) |
| 2. LoRA adapters on the heads + FPS check | 15–28 Dec 2026 | ✅ done (12 Dec) |
| 3. Two-step active loop + label-efficiency curves | 29 Dec 2026 – 18 Jan 2027 | ⏳ next |
| 4. All domains in order, forgetting, ablations | 19 Jan – 8 Feb 2027 | ☐ |
| 5. Paper drafting + final results | 26 Jan – 15 Feb 2027 | ☐ |
| 6. Supervisor review and polish | 16–28 Feb 2027 | ☐ |

---

## Domains

| Domain | Dataset, rule | Pool (unlabeled) | Budgets 2 / 5 / 8 / 10 % | Test (val) | Classes |
|---|---|---|---|---|---|
| D1 Day / Clear, city | BDD100K, daytime + clear + city street | 6,147 (+ 500 dev) | 123 / 307 / 492 / 615 | 933 | 10 |
| D2 Night | BDD100K, night, any weather and scene | 28,028 | 561 / 1,401 / 2,242 / 2,803 | 3,929 | 10 |
| D3 Fog (β = 0.02) | Foggy Cityscapes-DBF | 2,975 | 60 / 149 / 238 / 298 | 500 | 8 |
| D4 New scene: highway | BDD100K, daytime + clear + highway | 3,582 | 72 / 179 / 287 / 358 | 514 | 10 |

Pools and the dev split come from the training splits only. **Dev split** = 500 random D1 training images (seed 0),
used once to tune settings, which are then kept fixed for all later domains and all methods. Test sets are never used
for tuning. No image is in two parts (checked). D4 has no GPS location: "new location" means a new scene type.
Boxes smaller than 2 px (width or height) are dropped everywhere.

Classes: person, rider, car, truck, bus, train, motorcycle, bicycle, traffic light, traffic sign (Cityscapes: the first 8).
Validation sets are used as test sets and never used for tuning. BDD rain/overcast was tested as a domain and not used,
because zero-shot accuracy there is *higher* than on clear day (see Results).

---

## Repository layout

```
DIAA/
├── diaa/                 Python package (method code)
│   ├── data/             dataset loading, domain pools
│   ├── models/           YOLO-World + LoRA adapters
│   ├── selection/        active selection (random, entropy, PPAL, two-step DIAA)
│   ├── train/            training loop per domain
│   └── eval/             mAP per domain, forgetting, FPS, query precision
├── scripts/              numbered entry points (run in order)
├── configs/
│   ├── data/             Ultralytics dataset YAMLs (generated)
│   ├── splits/           image lists per domain (generated, tracked)
│   └── exp/              one YAML per experiment
├── results/              small result files: JSON / CSV / logs (images are not tracked)
├── notebooks/            exploration only
├── docs/                 proposal, slide decks and their build scripts
├── data -> ../Data       datasets (symlink, not tracked)
├── weights -> ../Data/weights   pretrained YOLO-World weights (symlink, not tracked)
└── runs/                 experiment outputs (not tracked)
```

---

## Setup

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**Hardware used for all reported numbers:** NVIDIA RTX 3060 (12 GB), CUDA 13.2, Python 3.12.

**Data.** The datasets live next to the repository in `../Data/` and are linked as `data/` and `weights/`:

```bash
ln -s ../Data data
ln -s ../Data/weights weights
```

| Dataset | Source | Used for |
|---|---|---|
| BDD100K 100K images + 2018 per-image labels | https://bdd-data.berkeley.edu | D1, D2 (and D4) |
| Cityscapes `gtFine` + `leftImg8bit` | https://www.cityscapes-dataset.com (login) | labels for D3, clear reference |
| Foggy Cityscapes-DBF | https://www.cityscapes-dataset.com (login) | D3 (β = 0.02) |
| YOLO-World-v2 S / L / X weights | Ultralytics release (`yolov8{s,l,x}-worldv2.pt`) | detector |

---

## Reproduce

Run from the repository root, in this order:

| Step | Command | What it does | Time (RTX 3060) |
|---|---|---|---|
| 0 | `python scripts/00_check_data.py` | checks every image opens and every image has labels | |
| 1 | `python scripts/01_build_eval_sets.py` | domain splits + YOLO-format eval sets → `configs/` | |
| 2 | `python scripts/02_zero_shot_eval.py --models s l x` | zero-shot mAP on every domain → `results/zero_shot/` | ~9 min |
| 3 | `python scripts/03_qualitative.py` | example and failure-case figures → `results/qualitative/` | ~4.5 min |
| 4 | `python scripts/04_plots.py` | result plots → `results/figures/` | |
| 5 | `python scripts/05_extra_analysis.py` | per-weather breakdown and latency → `results/zero_shot/` | |
| 6 | `python scripts/06_build_train_pools.py` | training pools, D1 dev split, budget sizes → `configs/splits/` | ~5 min |
| 7 | `python scripts/07_train_adapter.py --selftest` | checks the adapter maths (no-op, merge, save/load) | ~1 min |
| 8 | `python scripts/08_tune_d1.py` then `--check` | tunes the adapter on the D1 dev split, then a seed-noise check → `results/phase2/` | ~2 h |
| 9 | `python scripts/07_train_adapter.py --pool bdd_d2_night_pool --budget 10 --val bdd_d2_night_val` | D2 night adapter on a random 10% | ~25 min |
| 10 | `python scripts/09_fps_adapter.py` | speed: original vs adapter unmerged vs merged → `results/phase2/` | ~12 min |

_Active-learning steps will be added here in Phase 3._

---

## Results so far

### Zero-shot YOLO-World-v2 (no training, text prompts = class names)

mAP@50 / mAP@50:95 on the validation sets, 640 px, FP16:

| Set (images) | S | L | X |
|---|---|---|---|
| D1 BDD Day / Clear, city street (933) | 32.3 / 19.0 | 42.7 / 25.5 | 44.5 / 26.3 |
| D2 BDD Night (3,929) | 21.8 / 12.2 | 30.1 / 17.6 | 31.4 / 18.4 |
| Cityscapes clear, reference (500) | 31.7 / 19.5 | 42.8 / 27.3 | 43.7 / 28.2 |
| D3 Foggy Cityscapes β = 0.02 (500) | 25.5 / 17.0 | 35.4 / 23.2 | 36.0 / 23.9 |
| D4 BDD Day / Clear, highway (514) | 25.0 / 15.3 | 35.5 / 22.1 | 36.1 / 22.4 |
| BDD Day / Clear, all scenes (1,764), first D1 definition | 28.1 / 16.5 | 37.6 / 22.8 | 39.7 / 23.8 |
| BDD Rain / Overcast, tested, not used (1,672) | 29.0 / 16.8 | 39.1 / 23.6 | 43.0 / 26.7 |
| **Night gap (D2 − D1), mAP@50** | **−10.6** | **−12.6** | **−13.1** |
| **Fog gap (D3 − clear Cityscapes), mAP@50** | **−6.2** | **−7.4** | **−7.7** |
| **Highway gap (D4 − D1), mAP@50** | **−7.3** | **−7.2** | **−8.4** |

Night, fog and highway are real domain shifts, and the gaps do not shrink for larger models. The highway gap comes
mostly from smaller, more distant objects and a different class mix (person and motorcycle drop most).

### Speed (RTX 3060, FP16, 640 × 640)

| Model | Params | Latency, batch 1 | Throughput, batch 16 |
|---|---|---|---|
| YOLO-World-v2 S | 12.7 M | 16.6 ms (60 FPS) | 299 img/s |
| YOLO-World-v2 L | 46.8 M | 23.3 ms (43 FPS) | 81 img/s |
| YOLO-World-v2 X | 72.9 M | 23.9 ms (42 FPS) | 47 img/s |

### Reproduced baselines (authors' code, RTX 3060)

| Method | Setting | Result |
|---|---|---|
| PPAL (CVPR 2024) | RetinaNet R-50 + FPN, VOC 07+12, 7 rounds, 5% → 20% labels | mAP@50 43.9 → 69.2 (~17.5 h) |
| E²OAL (CVPR 2026) | CIFAR-10, 2 / 3 / 4 known classes, 11 rounds | accuracy 98.75 / 98.17 / 95.50%; query precision 0.63 / 0.69 / 0.63 |

### LoRA adapter on the detection head (Phase 2)

One adapter per domain on the 18 conv layers of the YOLO-World-v2-L head (rank 8, 0.29 M parameters = 0.6% of the
model, about 1.2 MB per domain). Backbone, neck, text features and all BatchNorm layers stay frozen (checked: after
training, every non-adapter weight is bit-identical). Settings were tuned once on the D1 dev split and then frozen:
learning rate 3e-3, 30 epochs, rank 8, α 16 (`configs/exp/adapter_frozen.yaml`).

| Experiment (random image selection) | Zero-shot | With adapter |
|---|---|---|
| D1 dev, 10% labels (615 img), 3 seeds | 38.4 | **46.7 ± 0.1** |
| D1 dev, 2% labels (123 img) | 38.4 | **44.1** |
| **D2 night test, 10% labels (2,803 img)** | 30.1 | **40.2** |

mAP@50. The biggest night gains are on the classes that were worst before: rider 6 → 31, traffic light 15 → 37.

**Speed (RTX 3060, FP16, 640 × 640, forward only):** the adapter is merged into the conv weights before inference, so the
deployed model has exactly the original architecture.

| Variant | Batch-1 latency | Batch-16 throughput |
|---|---|---|
| Original YOLO-World-v2-L | 22.9 ms (43.7 FPS) | 84.5 img/s |
| Adapter not merged | 28.3 ms (35.4 FPS) | 79.2 img/s |
| **Adapter merged (DIAA)** | **22.9 ms (43.7 FPS)** | **84.5 img/s** |

_Active-learning and forgetting results will be added in Phases 3 and 4._

---

## References

- C.-C. Zong, Y.-Q. Chi, X.-Y. Wang, Y. Cui, S.-J. Huang. *Revisiting Unknowns: Towards Effective and Efficient Open-Set Active Learning (E²OAL).* CVPR 2026.
- C. Yang, L. Huang, E. J. Crowley. *Plug and Play Active Learning for Object Detection (PPAL).* CVPR 2024.
- T. Cheng, L. Song, Y. Ge, W. Liu, X. Wang, Y. Shan. *YOLO-World: Real-Time Open-Vocabulary Object Detection.* CVPR 2024.
- F. Yu et al. *BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning.* CVPR 2020.
- M. Cordts et al. *The Cityscapes Dataset for Semantic Urban Scene Understanding.* CVPR 2016.
- C. Sakaridis, D. Dai, L. Van Gool. *Semantic Foggy Scene Understanding with Synthetic Data.* IJCV 2018.
- E. J. Hu et al. *LoRA: Low-Rank Adaptation of Large Language Models.* ICLR 2022.
- T.-Y. Lin, P. Goyal, R. Girshick, K. He, P. Dollár. *Focal Loss for Dense Object Detection (RetinaNet).* ICCV 2017.
- M. Everingham et al. *The Pascal Visual Object Classes (VOC) Challenge.* IJCV 2010.

## Acknowledgements

Supervised by Dr. Mohsen Ali, Information Technology University (ITU), Lahore.
