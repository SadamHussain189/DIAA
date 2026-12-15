"""Load YOLO-World with a fixed class vocabulary (text prompts = class names), ready for adapters / evaluation."""
import copy
from pathlib import Path
import torch, yaml
from ultralytics import YOLOWorld
from ultralytics.cfg import get_cfg
from ultralytics.utils import DEFAULT_CFG

ROOT = Path(__file__).resolve().parents[2]
WEIGHTS = {s: ROOT / "weights" / f"yolov8{s}-worldv2.pt" for s in "slx"}
DEFAULT_SIZE = "l"  # decided 11 Dec 2026: YOLO-World-v2-L for all thesis experiments


def class_names(data_yaml):
    return list(yaml.safe_load(open(data_yaml))["names"].values())


def load(names, size=DEFAULT_SIZE, device="cuda"):
    """Returns (wrapper, model): Ultralytics YOLOWorld wrapper and its WorldModel with CLIP text features for `names`."""
    w = YOLOWorld(str(WEIGHTS[size])); w.set_classes(list(names))
    model = w.model.to(device)
    model.args = get_cfg(DEFAULT_CFG)  # loss hyper-parameters (box / cls / dfl gains) = Ultralytics defaults
    model.txt_feats = model.txt_feats.to(device)
    return w, model


def eval_wrapper(model, size=DEFAULT_SIZE):
    """A YOLOWorld wrapper around a deepcopy of `model` (for .val() / .predict()); the original stays untouched."""
    w = YOLOWorld(str(WEIGHTS[size])); m = copy.deepcopy(model).eval()
    for p in m.parameters(): p.requires_grad_(False)
    w.model = m
    return w
