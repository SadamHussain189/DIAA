"""Zero-shot YOLO-World evaluation on every DIAA domain + FPS benchmark (I ran the existing Ultralytics code;
the dataset conversion, domain split and evaluation protocol are mine).

For each model in {s, l, x} (yolov8*-worldv2.pt) and each eval set in configs/data/*.yaml:
  - text prompts = the dataset's class names (set_classes), no training
  - Ultralytics DetectionValidator: mAP@50, mAP@50:95, per-class AP@50
  - FPS: batch 1, imgsz 640, FP16, 50 warm-up + 300 timed images (end-to-end predict incl. pre/post-processing)
Writes results/zero_shot/zero_shot.json and results/zero_shot/zero_shot.csv
Usage: .venv/bin/python scripts/02_zero_shot_eval.py [--models s l x] [--sets ...]
"""
import argparse, json, time, glob, platform
from pathlib import Path
import torch, yaml, ultralytics
from ultralytics import YOLOWorld

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "zero_shot"
SETS = ["bdd_d1_day_clear_val", "bdd_d1_day_clear_city_val", "bdd_d2_night_val", "bdd_d3_rain_val", "bdd_d4_day_clear_highway_val", "cityscapes_val", "foggy_cityscapes_b002_val"]
IMGSZ, SEED = 640, 0


def fps(model, images, n_warm=50, n=300):
    for f in images[:n_warm]: model.predict(f, imgsz=IMGSZ, half=True, verbose=False)
    torch.cuda.synchronize(); t = time.perf_counter()
    for f in images[n_warm:n_warm + n]: model.predict(f, imgsz=IMGSZ, half=True, verbose=False)
    torch.cuda.synchronize(); return n / (time.perf_counter() - t)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", default=["s", "l", "x"])
    ap.add_argument("--sets", nargs="+", default=SETS); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True); rows = []
    # keep earlier results for models/sets not re-run now (results are saved after every set, so a pause loses nothing)
    old = json.load(open(OUT / "zero_shot.json"))["results"] if (OUT / "zero_shot.json").exists() else []
    old = [r for r in old if not (r["model"][-1].lower() in a.models and r["set"] in a.sets)]
    env = dict(gpu=torch.cuda.get_device_name(0), torch=torch.__version__, ultralytics=ultralytics.__version__,
               python=platform.python_version(), imgsz=IMGSZ, seed=SEED, conf=0.001, iou=0.7, batch=16)
    for m in a.models:
        w = ROOT / "weights" / f"yolov8{m}-worldv2.pt"
        for s in a.sets:
            cfg = ROOT / "configs" / "data" / f"{s}.yaml"; names = list(yaml.safe_load(open(cfg))["names"].values())
            model = YOLOWorld(str(w)); model.set_classes(names)
            t0 = time.time()
            r = model.val(data=str(cfg), imgsz=IMGSZ, batch=16, conf=0.001, iou=0.7, half=True, seed=SEED,
                          plots=False, verbose=False, project=str(ROOT / "runs" / "zero_shot"), name=f"{m}_{s}", exist_ok=True)
            per_cls = {names[c]: round(float(r.box.ap50[i]) * 100, 2) for i, c in enumerate(r.box.ap_class_index)}
            row = dict(model=f"YOLO-World-v2-{m.upper()}", set=s, mAP50=round(r.box.map50 * 100, 2),
                       mAP50_95=round(r.box.map * 100, 2), per_class_AP50=per_cls,
                       n_images=len(glob.glob(str(Path(yaml.safe_load(open(cfg))["path"]) / "images/val/*"))),
                       eval_seconds=round(time.time() - t0, 1))
            rows.append(row); print(json.dumps({k: v for k, v in row.items() if k != "per_class_AP50"}), flush=True)
            save(env, old + rows)
        imgs = sorted(glob.glob(str(ROOT / "data/yolo/bdd_d1_day_clear_val/images/val/*")))
        model = YOLOWorld(str(w)); model.set_classes(list(yaml.safe_load(open(ROOT / "configs/data/bdd_d1_day_clear_val.yaml"))["names"].values()))
        f = round(fps(model, imgs), 1); print(f"FPS {m}: {f}", flush=True)
        for r_ in rows:
            if r_["model"].endswith(m.upper()): r_["fps_b1_fp16"] = f
        save(env, old + rows)
    print("saved", OUT)


def save(env, rows):
    rows = sorted(rows, key=lambda r: ("SLX".index(r["model"][-1]), SETS.index(r["set"]) if r["set"] in SETS else 99))
    json.dump(dict(env=env, results=rows), open(OUT / "zero_shot.json", "w"), indent=1)
    with open(OUT / "zero_shot.csv", "w") as fh:
        fh.write("model,set,mAP50,mAP50_95,fps_b1_fp16,n_images\n")
        for r_ in rows: fh.write(f"{r_['model']},{r_['set']},{r_['mAP50']},{r_['mAP50_95']},{r_.get('fps_b1_fp16')},{r_['n_images']}\n")


if __name__ == "__main__":
    main()
