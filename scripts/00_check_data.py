"""Full data audit for DIAA: BDD100K, Cityscapes, Foggy Cityscapes-DBF (read-only)."""
import os, glob, json, collections, shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

D = str((Path(__file__).resolve().parents[1] / "data").resolve())  # repo data/ symlink → ../Data

def png_ok(f):
    try:
        with open(f, "rb") as h:
            if h.read(8) != b"\x89PNG\r\n\x1a\n": return f, None
            h.seek(-12, 2)
            if h.read(12)[4:8] != b"IEND": return f, None
        return f, Image.open(f).size
    except Exception:
        return f, None

def jpg_size(f):
    try: return f, Image.open(f).size
    except Exception: return f, None

def stem(f, tag): return os.path.basename(f).split(tag)[0]

def check_files(files, fn, name):
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(fn, files, chunksize=256))
    bad = [f for f, s in res if s is None]
    sizes = collections.Counter(s for _, s in res if s)
    print(f"  {name}: {len(files)} files, broken {len(bad)} {bad[:3]}, sizes {dict(sizes)}")

print("=== BDD100K ===")
B = f"{D}/bdd100k"
for s in ("train", "val", "test"):
    imgs = glob.glob(f"{B}/images/100k/{s}/*.jpg"); lbl = glob.glob(f"{B}/labels/100k/{s}/*.json")
    si, sl = {stem(f, ".jpg") for f in imgs}, {stem(f, ".json") for f in lbl}
    print(f" {s}: images {len(si)}, labels {len(sl)}, img w/o label {len(si - sl)}, label w/o img {len(sl - si)}")
    check_files(imgs, jpg_size, "image decode")
cat = collections.Counter(); bad_box = tiny = 0; per_img = []
for s in ("train", "val"):
    for f in glob.glob(f"{B}/labels/100k/{s}/*.json"):
        d = json.load(open(f)); n = 0
        for fr in d.get("frames", []):
            for o in fr.get("objects", []):
                b = o.get("box2d")
                if not b: continue
                n += 1; cat[o["category"]] += 1
                w, h = b["x2"] - b["x1"], b["y2"] - b["y1"]
                if w <= 0 or h <= 0 or b["x1"] < -1 or b["y1"] < -1 or b["x2"] > 1281 or b["y2"] > 721: bad_box += 1
                if w * h < 16: tiny += 1
        per_img.append(n)
print(f" train+val boxes {sum(cat.values())}, invalid/out-of-image {bad_box}, tiny (<4x4 px) {tiny}, "
      f"boxes/image mean {sum(per_img)/len(per_img):.1f}, max {max(per_img)}")
print(" classes:", dict(cat.most_common()))

print("=== Cityscapes (clear) + gtFine ===")
C = f"{D}/cityscapes"; F = f"{D}/foggy_cityscapes/leftImg8bit_foggyDBF"
CLS = ["person", "rider", "car", "truck", "bus", "train", "motorcycle", "bicycle"]
for s in ("train", "val", "test"):
    imgs = glob.glob(f"{C}/leftImg8bit/{s}/*/*_leftImg8bit.png")
    gts = glob.glob(f"{C}/gtFine/{s}/*/*_gtFine_polygons.json")
    si, sg = {stem(f, "_leftImg8bit") for f in imgs}, {stem(f, "_gtFine") for f in gts}
    line = f" {s}: images {len(si)}, gtFine {len(sg)}, img w/o gt {len(si - sg)}, gt w/o img {len(sg - si)}"
    if s != "test":
        for beta in ("0.005", "0.01", "0.02"):
            sf = {stem(f, "_leftImg8bit") for f in glob.glob(f"{F}/{s}/*/*_beta_{beta}.png")}
            line += f" | foggy β{beta}: {len(sf)}, mismatch {len(sf ^ si)}"
    print(line)
    check_files(imgs, png_ok, "clear PNG")
    cities = sorted({os.path.basename(os.path.dirname(f)) for f in imgs}); print(f"  cities ({len(cities)}): {', '.join(cities)}")
check_files(glob.glob(f"{F}/*/*/*.png"), png_ok, "foggy PNG")
for s in ("train", "val"):
    cnt = collections.Counter(); empty = 0
    for f in glob.glob(f"{C}/gtFine/{s}/*/*_gtFine_polygons.json"):
        objs = [o for o in json.load(open(f))["objects"] if o["label"] in CLS and not o.get("deleted")]
        cnt.update(o["label"] for o in objs); empty += not objs
    print(f" {s} boxes from polygons (8 classes): {dict(cnt)}; images with no target object {empty}")

print("=== Disk ===")
u = shutil.disk_usage(D); print(f" free {u.free/1e9:.0f} GB of {u.total/1e9:.0f} GB")
for p in sorted(glob.glob(f"{D}/archives/*/*.*")): print(f" zip kept: {p} {os.path.getsize(p)/1e9:.2f} GB")
