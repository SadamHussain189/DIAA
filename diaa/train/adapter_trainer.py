"""Train one LoRA adapter on the YOLO-World head for one domain (labels = the selected images only).

Loss = YOLO-World's own detection losses (Ultralytics v8DetectionLoss: region-text classification BCE, CIoU box loss,
DFL), the same for every method. Text prompts are fixed to the domain's class names; only adapter weights train.
Data augmentation = Ultralytics defaults (mosaic, HSV, flip, scale/translate), mosaic switched off for the last
`close_mosaic` epochs -- identical for every method. Optimiser: AdamW + linear warm-up + cosine decay, AMP (fp16),
gradient clipping at 10 (as Ultralytics).
"""
import copy, json, math, random, time
from dataclasses import dataclass, asdict, field
from pathlib import Path
import numpy as np, torch, yaml
from ultralytics.cfg import get_cfg
from ultralytics.data.build import build_dataloader, build_yolo_dataset
from ultralytics.utils import DEFAULT_CFG

from diaa.models import lora, yolo_world


@dataclass
class TrainCfg:
    train_list: str                 # txt file with image paths (symlinks under data/yolo/<set>/images/...)
    data_yaml: str                  # dataset yaml of the pool (class names)
    out: str                        # run folder
    val_yaml: str | None = None     # evaluated at the end (and every `val_every` epochs if > 0)
    size: str = yolo_world.DEFAULT_SIZE
    rank: int = 8
    alpha: float = 16.0
    epochs: int = 30
    batch: int = 16
    imgsz: int = 640
    lr: float = 3e-3                # FROZEN 11 Dec 2026 (tuned on D1 dev, notes §13): lr 3e-3, 30 ep, rank 8, alpha 16
    weight_decay: float = 1e-4
    warmup_epochs: float = 1.0
    close_mosaic: int = 5
    workers: int = 6
    seed: int = 0
    val_every: int = 0
    extra: dict = field(default_factory=dict)  # free-form notes saved with the run


def seed_all(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


def evaluate(model, val_yaml, size, project, name, batch=16, imgsz=640):
    """mAP of the MERGED model (adapter folded into the convs = what is deployed). Returns dict."""
    w = yolo_world.eval_wrapper(model, size); lora.merge_lora(w.model)
    r = w.val(data=str(val_yaml), imgsz=imgsz, batch=batch, conf=0.001, iou=0.7, half=True, plots=False,
              verbose=False, project=str(project), name=name, exist_ok=True)
    names = yolo_world.class_names(val_yaml)
    return dict(mAP50=round(r.box.map50 * 100, 2), mAP50_95=round(r.box.map * 100, 2),
                per_class_AP50={names[c]: round(float(r.box.ap50[i]) * 100, 2) for i, c in enumerate(r.box.ap_class_index)})


def train(cfg: TrainCfg, device="cuda"):
    out = Path(cfg.out); out.mkdir(parents=True, exist_ok=True)
    seed_all(cfg.seed)
    names = yolo_world.class_names(cfg.data_yaml)
    _, model = yolo_world.load(names, cfg.size, device)
    wrapped = lora.add_lora(model, cfg.rank, cfg.alpha)
    params = lora.count_params(model)

    hyp = get_cfg(DEFAULT_CFG, dict(imgsz=cfg.imgsz, batch=cfg.batch, workers=cfg.workers, seed=cfg.seed))
    data = dict(names=dict(enumerate(names)), nc=len(names), channels=3)
    ds = build_yolo_dataset(hyp, cfg.train_list, cfg.batch, data, mode="train", stride=int(model.stride.max()))
    dl = build_dataloader(ds, cfg.batch, cfg.workers, shuffle=True, rank=-1)
    n_img, nb = len(ds), len(dl)

    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=cfg.lr, weight_decay=cfg.weight_decay)
    total, warm = cfg.epochs * nb, max(1, int(cfg.warmup_epochs * nb))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda it: (it + 1) / warm if it < warm else 0.5 * (1 + math.cos(math.pi * (it - warm) / max(1, total - warm))))
    scaler = torch.amp.GradScaler("cuda")
    meta = dict(cfg=asdict(cfg), classes=names, n_train_images=n_img, iters_per_epoch=nb, wrapped_convs=wrapped,
                params=params, gpu=torch.cuda.get_device_name(0))
    print(json.dumps({k: v for k, v in meta.items() if k != "wrapped_convs"}), flush=True)
    log, t0 = [], time.time()

    for ep in range(cfg.epochs):
        if cfg.close_mosaic and ep == cfg.epochs - cfg.close_mosaic:
            ds.close_mosaic(hyp)  # last epochs without mosaic (Ultralytics practice)
        model.train(); lora.freeze_bn(model)
        sums, n = torch.zeros(3, device=device), 0
        for batch in dl:
            img = batch["img"].to(device, non_blocking=True).float() / 255
            b = {k: (v.to(device, non_blocking=True) if isinstance(v, torch.Tensor) else v) for k, v in batch.items()}
            b["img"] = img
            b["txt_feats"] = model.txt_feats.expand(img.shape[0], -1, -1)
            with torch.autocast("cuda", dtype=torch.float16):
                loss, items = model.loss(b)
            loss = loss.sum()
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(trainable, 10.0)
            scaler.step(opt); scaler.update(); sched.step()
            it = items if isinstance(items, torch.Tensor) else torch.stack([items[k] for k in items])
            sums += it.detach().float()[:3]; n += 1
        rec = dict(epoch=ep + 1, box=round(float(sums[0] / n), 4), cls=round(float(sums[1] / n), 4),
                   dfl=round(float(sums[2] / n), 4), lr=opt.param_groups[0]["lr"], min=round((time.time() - t0) / 60, 2))
        if cfg.val_yaml and cfg.val_every and (ep + 1) % cfg.val_every == 0 and ep + 1 < cfg.epochs:
            rec["val"] = {k: v for k, v in evaluate(model, cfg.val_yaml, cfg.size, out / "val", f"ep{ep + 1}").items()
                          if k != "per_class_AP50"}
        log.append(rec); print(json.dumps(rec), flush=True)

    torch.save(dict(adapter=lora.lora_state_dict(model), rank=cfg.rank, alpha=cfg.alpha, targets=lora.TARGETS,
                    classes=names, size=cfg.size), out / "adapter.pt")
    res = dict(meta=meta, log=log, train_minutes=round((time.time() - t0) / 60, 2),
               peak_gpu_mem_gb=round(torch.cuda.max_memory_allocated() / 1e9, 2))
    if cfg.val_yaml:
        res["val"] = evaluate(model, cfg.val_yaml, cfg.size, out / "val", "final"); print(json.dumps(res["val"]), flush=True)
    json.dump(res, open(out / "result.json", "w"), indent=1)
    return model, res
