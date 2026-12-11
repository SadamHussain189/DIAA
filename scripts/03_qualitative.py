"""Qualitative + failure-case figures for zero-shot YOLO-World-v2-L (imgsz 640, FP16).

Confidence threshold: zero-shot YOLO-World is poorly calibrated on driving data (most correct BDD detections score
0.05-0.2), so the Ultralytics default 0.25 hides most of them. The threshold is therefore chosen as the one that maximises
F1 (IoU >= 0.5, class-aware, one-to-one matching) on 500 random D1 *train* images (seed 0) - never on val (= our test set) -
and the same threshold is used for every domain (as a deployed system calibrated on its source domain would).

Drawing: ground truth = thin white box; prediction = coloured box; missed ground truth (no same-class prediction
with IoU >= 0.5) = red box. Images are chosen by a FIXED rule, not by hand:
  - examples: first image (sorted by name) with 8-20 ground-truth objects in D1 and D2
  - clear vs fog (D3): the same Cityscapes val scene, first one with 15-30 objects
  - failure cases: the 3 D2-night val images with the highest miss rate among images with >= 8 objects
Writes results/qualitative/*.jpg and results/qualitative/failure_stats.json
Usage: .venv/bin/python scripts/03_qualitative.py
"""
import json
from pathlib import Path
import numpy as np, yaml
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLOWorld

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "qualitative"; OUT.mkdir(parents=True, exist_ok=True)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
COL = [(0, 200, 255), (255, 170, 0), (60, 220, 60), (200, 120, 255), (255, 230, 0), (255, 105, 180),
       (0, 255, 200), (150, 200, 255), (255, 140, 90), (180, 255, 120)]


def load_set(name):
    cfg = yaml.safe_load(open(ROOT / "configs" / "data" / f"{name}.yaml")); base = Path(cfg["path"])
    names = list(cfg["names"].values()); items = []
    for img in sorted((base / "images" / "val").iterdir()):
        lines = (base / "labels" / "val" / (img.stem + ".txt")).read_text().split()
        items.append((img, np.array(lines, dtype=float).reshape(-1, 5)))
    return names, items


def to_xyxy(g, W, H):
    c, x, y, w, h = g.T
    return c.astype(int), np.stack([(x - w / 2) * W, (y - h / 2) * H, (x + w / 2) * W, (y + h / 2) * H], 1)


def iou(a, b):
    lt = np.maximum(a[:, None, :2], b[None, :, :2]); rb = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.prod(np.clip(rb - lt, 0, None), 2)
    ar = lambda z: (z[:, 2] - z[:, 0]) * (z[:, 3] - z[:, 1])
    return inter / (ar(a)[:, None] + ar(b)[None] - inter + 1e-9)


CONF = None  # set by calibrate()


def predict(model, img, conf=None):
    r = model.predict(str(img), imgsz=640, conf=CONF if conf is None else conf, half=True, verbose=False)[0]
    return r.boxes.cls.cpu().numpy().astype(int), r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy()


def match_counts(gc, gb, pc, pb, ps):
    """One-to-one greedy matching (highest score first, same class, IoU >= 0.5) -> (TP, FP, FN)."""
    if len(pb) == 0: return 0, 0, len(gb)
    if len(gb) == 0: return 0, len(pb), 0
    m = iou(pb, gb) >= 0.5; used = np.zeros(len(gb), bool); tp = 0
    for i in np.argsort(-ps):
        j = np.where(m[i] & (gc == pc[i]) & ~used)[0]
        if len(j): used[j[0]] = True; tp += 1
    return tp, len(pb) - tp, len(gb) - tp


def calibrate(model, n=500, seed=0):
    """F1-optimal confidence on n random D1 train images (labels read from the original BDD JSON)."""
    import importlib.util, random
    spec = importlib.util.spec_from_file_location("b", ROOT / "scripts" / "01_build_eval_sets.py")
    b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    ids = (ROOT / "configs/splits/bdd_d1_day_clear_train.txt").read_text().split(); random.Random(seed).shuffle(ids)
    model.set_classes(b.CLASSES); grid = np.round(np.arange(0.02, 0.51, 0.01), 2); cnt = np.zeros((len(grid), 3))
    for i in ids[:n]:
        d = json.load(open(b.DATA / "bdd100k/labels/100k/train" / f"{i}.json")); g = []
        for fr in d.get("frames", []):
            for o in fr.get("objects", []):
                bx = o.get("box2d"); c = b.BDD_MAP.get(o["category"], o["category"])
                if bx and c in b.CLASSES:
                    l = b.yolo_line(c, bx["x1"], bx["y1"], bx["x2"], bx["y2"], 1280, 720)
                    if l: g.append([float(v) for v in l.split()])
        gc, gb = to_xyxy(np.array(g).reshape(-1, 5), 1280, 720)
        pc, pb, ps = predict(model, b.DATA / "bdd100k/images/100k/train" / f"{i}.jpg", conf=grid[0])
        for k, t in enumerate(grid):
            keep = ps >= t; cnt[k] += match_counts(gc, gb, pc[keep], pb[keep], ps[keep])
    tp, fp, fn = cnt.T; f1 = 2 * tp / np.maximum(2 * tp + fp + fn, 1); k = int(np.argmax(f1))
    curve = {f"{t:.2f}": round(float(v), 4) for t, v in zip(grid, f1)}
    return float(grid[k]), dict(chosen_on=f"{n} random BDD D1 train images (seed {seed})", f1_at_chosen=round(float(f1[k]), 4),
                                f1_at_default_025=curve["0.25"], f1_curve=curve)


def missed(gc, gb, pc, pb):
    if len(gb) == 0: return np.zeros(0, bool)
    if len(pb) == 0: return np.ones(len(gb), bool)
    m = iou(gb, pb) >= 0.5
    return ~np.array([(m[i] & (pc == gc[i])).any() for i in range(len(gb))])


def draw(img, gt, pred, names, title, width=1280):
    im = Image.open(img).convert("RGB"); W, H = im.size; d = ImageDraw.Draw(im)
    gc, gb = to_xyxy(gt, W, H); pc, pb = pred[:2]; miss = missed(gc, gb, pc, pb); s = W / width
    for b in gb: d.rectangle(list(b), outline=(255, 255, 255), width=max(1, int(2 * s)))
    for c, b in zip(pc, pb): d.rectangle(list(b), outline=COL[c % 10], width=max(2, int(4 * s)))
    for b in gb[miss]: d.rectangle(list(b), outline=(255, 30, 30), width=max(2, int(5 * s)))
    im = im.resize((width, int(H * width / W))); d = ImageDraw.Draw(im)
    txt = f"{title}  |  GT {len(gb)}  pred {len(pb)}  missed {int(miss.sum())}"
    d.rectangle([0, 0, d.textlength(txt, font=FONT) + 20, 36], fill=(0, 0, 0)); d.text((10, 6), txt, fill=(255, 255, 255), font=FONT)
    return im, int(miss.sum()), len(gb)


def main():
    global CONF
    model = YOLOWorld(str(ROOT / "weights" / "yolov8l-worldv2.pt"))
    CONF, cal = calibrate(model); stats = dict(conf_threshold=CONF, calibration=cal)
    print(f"conf threshold {CONF} (F1 {cal['f1_at_chosen']} vs {cal["f1_at_default_025"]} at 0.25)", flush=True)
    for name, title in [("bdd_d1_day_clear_val", "D1 Day/Clear"), ("bdd_d2_night_val", "D2 Night")]:
        names, items = load_set(name); model.set_classes(names)
        img, gt = next(x for x in items if 8 <= len(x[1]) <= 20)
        im, _, _ = draw(img, gt, predict(model, img), names, title); im.save(OUT / f"example_{name}.jpg", quality=90)
        print("example", name, img.name)
    names, cs = load_set("cityscapes_val"); _, fg = load_set("foggy_cityscapes_b002_val"); model.set_classes(names)
    k = next(i for i, x in enumerate(cs) if 15 <= len(x[1]) <= 30)
    for (img, gt), tag in [(cs[k], "Cityscapes (clear)"), (fg[k], "D3 Fog: Foggy Cityscapes (beta 0.02)")]:
        im, _, _ = draw(img, gt, predict(model, img), names, tag)
        im.save(OUT / f"clear_vs_fog_{'fog' if 'Foggy' in tag else 'clear'}.jpg", quality=90)
    print("clear-vs-fog scene", cs[k][0].name)
    def miss_rates(name):
        names, items = load_set(name); model.set_classes(names); rates = []
        for img, gt in items:
            if len(gt) < 8: continue
            W, H = Image.open(img).size; gc, gb = to_xyxy(gt, W, H); pc, pb, _ = predict(model, img)
            m = missed(gc, gb, pc, pb); rates.append((m.mean(), img.name, img, gt, m, gc))
        return names, sorted(rates, key=lambda r: (-r[0], r[1]))
    _, day = miss_rates("bdd_d1_day_clear_val")
    stats["day_images_used"] = len(day); stats["day_mean_miss_rate"] = round(float(np.mean([r[0] for r in day])), 4)
    names, rates = miss_rates("bdd_d2_night_val")
    for i, (rate, n, img, gt, _, _) in enumerate(rates[:3]):
        im, mi, ng = draw(img, gt, predict(model, img), names, f"Failure {i+1}: D2 Night, {rate:.0%} missed")
        im.save(OUT / f"failure_{i+1}.jpg", quality=90)
    # which classes are missed most at night (all images with >= 8 objects)
    tot, mis = np.zeros(len(names)), np.zeros(len(names))
    for _, _, _, _, m, gc in rates:
        np.add.at(tot, gc, 1); np.add.at(mis, gc[m], 1)
    stats["night_images_used"] = len(rates)
    stats["night_mean_miss_rate"] = round(float(np.mean([r[0] for r in rates])), 4)
    stats["night_miss_rate_by_class"] = {names[c]: round(float(mis[c] / tot[c]), 3) for c in range(len(names)) if tot[c]}
    stats["failure_images"] = [r[1] for r in rates[:3]]
    json.dump(stats, open(OUT / "failure_stats.json", "w"), indent=1); print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
