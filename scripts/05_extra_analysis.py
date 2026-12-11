"""Extra analysis for Thesis-I (zero-shot, I ran the existing Ultralytics code):
 (a) BDD100K val broken down by single condition, YOLO-World-v2-L: which conditions really hurt?
     day+clear, day+overcast, day+rainy, day+snowy, day+foggy, dawn/dusk, night+clear, night+rainy
 (b) Model speed of S/L/X: random 640x640 tensor, FP16, fused, forward only (no decode/NMS): batch-1 latency and
     batch-16 per-image GPU throughput (see latency()).
Writes results/zero_shot/weather_breakdown.json and results/zero_shot/latency.json
Usage: .venv/bin/python scripts/05_extra_analysis.py [--latency-only]
"""
import json, time
from pathlib import Path
import torch, yaml
from ultralytics import YOLOWorld

ROOT = Path(__file__).resolve().parents[1]
DATA = (ROOT / "data").resolve(); OUT = ROOT / "results" / "zero_shot"
SRC = DATA / "yolo"
CONDS = {"day_clear": ("daytime", "clear"), "day_overcast": ("daytime", "overcast"), "day_rainy": ("daytime", "rainy"),
         "day_snowy": ("daytime", "snowy"), "day_foggy": ("daytime", "foggy"), "dawn_dusk_any": ("dawn/dusk", None),
         "night_clear": ("night", "clear"), "night_rainy": ("night", "rainy")}


def build_subsets():
    """Reuse labels already written by 01_build_eval_sets.py where possible; otherwise convert here."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("b", ROOT / "scripts" / "01_build_eval_sets.py"); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    groups = {k: [] for k in CONDS}
    for f in sorted((DATA / "bdd100k/labels/100k/val").glob("*.json")):
        d = json.load(open(f)); a = d.get("attributes", {})
        for k, (t, w) in CONDS.items():
            if a.get("timeofday") == t and (w is None or a.get("weather") == w):
                lines = []
                for fr in d.get("frames", []):
                    for o in fr.get("objects", []):
                        bx = o.get("box2d"); c = b.BDD_MAP.get(o["category"], o["category"])
                        if bx and c in b.CLASSES:
                            l = b.yolo_line(c, bx["x1"], bx["y1"], bx["x2"], bx["y2"], 1280, 720)
                            if l: lines.append(l)
                groups[k].append((DATA / "bdd100k/images/100k/val" / f"{d['name']}.jpg", lines))
    for k, items in groups.items(): b.write_set(f"bdd_cond_{k}_val", items, b.CLASSES)
    return {k: len(v) for k, v in groups.items()}


def weather(counts):
    rows = []
    for k in CONDS:
        cfg = ROOT / "configs" / "data" / f"bdd_cond_{k}_val.yaml"; names = list(yaml.safe_load(open(cfg))["names"].values())
        m = YOLOWorld(str(ROOT / "weights" / "yolov8l-worldv2.pt")); m.set_classes(names)
        r = m.val(data=str(cfg), imgsz=640, batch=16, conf=0.001, iou=0.7, half=True, plots=False, verbose=False,
                  project=str(ROOT / "runs" / "zero_shot"), name=f"l_cond_{k}", exist_ok=True)
        rows.append(dict(condition=k, n_images=counts[k], mAP50=round(r.box.map50 * 100, 2), mAP50_95=round(r.box.map * 100, 2)))
        print(rows[-1], flush=True)
    json.dump(dict(model="YOLO-World-v2-L", imgsz=640, results=rows), open(OUT / "weather_breakdown.json", "w"), indent=1)


def latency():
    """Fused FP16 model, text features already on GPU, 640x640 input, forward pass only (no decode/NMS).
    Two numbers: batch-1 latency (what a single live camera sees; on this VM it is CPU/kernel-launch bound for S and L)
    and batch-16 throughput per image (pure GPU compute, comparable across models)."""
    names = ["person", "rider", "car", "truck", "bus", "train", "motorcycle", "bicycle", "traffic light", "traffic sign"]
    rows = []
    for s in "slx":
        m = YOLOWorld(str(ROOT / "weights" / f"yolov8{s}-worldv2.pt")); m.set_classes(names)
        net = m.model.cuda().half().eval(); net.fuse(); net.txt_feats = net.txt_feats.cuda().half()
        res = {}
        with torch.inference_mode():
            for bs, n in ((1, 1000), (16, 60)):
                x = torch.rand(bs, 3, 640, 640, device="cuda").half()
                for _ in range(100 if bs == 1 else 10): net(x)
                torch.cuda.synchronize(); t = time.perf_counter()
                for _ in range(n): net(x)
                torch.cuda.synchronize(); res[bs] = (time.perf_counter() - t) / n / bs * 1000
        rows.append(dict(model=f"YOLO-World-v2-{s.upper()}", b1_ms=round(res[1], 2), b1_fps=round(1000 / res[1], 1),
                         b16_ms_per_img=round(res[16], 2), b16_img_per_s=round(1000 / res[16], 1),
                         params_M=round(sum(p.numel() for p in net.parameters()) / 1e6, 1)))
        print(rows[-1], flush=True)
    json.dump(dict(gpu=torch.cuda.get_device_name(0),
                   setting="FP16, fused, 640x640, forward pass only (no decode/NMS); b1 = latency, b16 = GPU throughput",
                   results=rows), open(OUT / "latency.json", "w"), indent=1)


if __name__ == "__main__":
    import sys
    if "--latency-only" not in sys.argv: weather(build_subsets())
    latency()
