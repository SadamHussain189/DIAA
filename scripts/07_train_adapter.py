"""Phase 2: train one LoRA adapter on the YOLO-World-v2-L head for one domain, on a random label budget.

Selection here is RANDOM (seeded) -- the active-learning methods come in Phase 3 and will reuse diaa.train.
Tuning rule (design notes §2): settings are tuned on the D1 dev split only, then frozen for D2-D4 and all methods.

Examples
  # check the adapter maths first (no training): fresh adapter = no-op, merged = unmerged
  .venv/bin/python scripts/07_train_adapter.py --selftest
  # D1: random 10% of the D1 pool, evaluate on the D1 dev split
  .venv/bin/python scripts/07_train_adapter.py --pool bdd_d1_day_clear_city_pool --budget 10 --val bdd_d1_day_clear_city_dev
Outputs: runs/phase2/<name>/{train_list.txt, adapter.pt, result.json, val/}
"""
import argparse, copy, json, random, sys
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from diaa.models import lora, yolo_world
from diaa.train.adapter_trainer import TrainCfg, train

DATA_YOLO = (ROOT / "data").resolve() / "yolo"


def pool_paths(pool):
    """Image paths of a pool, in the order of configs/splits/<pool>.txt (sorted ids)."""
    files = {p.name.split("_leftImg8bit")[0].rsplit(".", 1)[0]: p for p in (DATA_YOLO / pool / "images" / "train").iterdir()}
    ids = (ROOT / "configs" / "splits" / f"{pool}.txt").read_text().split()
    assert len(files) == len(ids), (len(files), len(ids))
    return [files[i] for i in ids]


def budget_n(pool, pct):
    return json.load(open(ROOT / "configs" / "splits" / "pools_summary.json"))[pool]["budgets"][f"{pct:g}%"]


def selftest(device="cuda"):
    torch.manual_seed(0)
    names = yolo_world.class_names(ROOT / "configs" / "data" / "bdd_d1_day_clear_city_dev.yaml")
    _, base = yolo_world.load(names, device=device); base.eval()
    m = copy.deepcopy(base); wrapped = lora.add_lora(m, r=8, alpha=16); m.eval()
    x = torch.rand(2, 3, 640, 640, device=device)
    with torch.no_grad():
        y0 = base(x)[0]; y1 = m(x)[0]
        print(f"wrapped {len(wrapped)} convs, params {lora.count_params(m)}")
        print("fresh adapter == base model:", torch.allclose(y0, y1, atol=1e-5), f"max diff {float((y0 - y1).abs().max()):.2e}")
        for mod in m.modules():  # pretend-trained adapter
            if isinstance(mod, lora.LoRAConv2d): torch.nn.init.normal_(mod.lora_B.weight, std=0.02)
        y2 = m(x)[0]; mm = copy.deepcopy(m); n = lora.merge_lora(mm); y3 = mm(x)[0]
        print(f"merged {n} convs; adapter changes output: {not torch.allclose(y0, y2, atol=1e-3)}")
        rel = float((y2 - y3).abs().max() / y2.abs().max())
        # fp32 + cuDNN TF32 convs give ~1e-4 rounding; in float64 the difference is ~1e-8 (checked 11 Dec) -> merge is exact
        print(f"merged == unmerged: {rel < 1e-3}  (max rel diff {rel:.2e}, fp32/TF32 rounding)")
    sd = lora.lora_state_dict(m); m2 = copy.deepcopy(base); lora.add_lora(m2, 8, 16); lora.load_lora(m2, sd); m2.eval()
    with torch.no_grad(): print("save/load adapter round-trip:", torch.allclose(m2(x)[0], y2, atol=1e-5))
    trainable = [n for n, p in m.named_parameters() if p.requires_grad]
    print("only LoRA weights trainable:", all("lora_" in n for n in trainable), f"({len(trainable)} tensors)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--pool"); ap.add_argument("--budget", type=float, help="percent of the pool (2/5/8/10)")
    ap.add_argument("--n", type=int, help="number of images instead of --budget")
    ap.add_argument("--sel-seed", type=int, default=0, help="seed of the random selection")
    ap.add_argument("--val", help="dataset yaml name in configs/data (e.g. bdd_d1_day_clear_city_dev)")
    ap.add_argument("--name"); ap.add_argument("--epochs", type=int, default=30); ap.add_argument("--lr", type=float, default=3e-3)  # frozen defaults (notes §13)
    ap.add_argument("--rank", type=int, default=8); ap.add_argument("--alpha", type=float, default=16.0)
    ap.add_argument("--batch", type=int, default=16); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--val-every", type=int, default=0); ap.add_argument("--close-mosaic", type=int, default=5)
    a = ap.parse_args()
    if a.selftest: return selftest()

    paths = pool_paths(a.pool)
    n = a.n or budget_n(a.pool, a.budget)
    sel = sorted(random.Random(a.sel_seed).sample(paths, n))
    name = a.name or f"{a.pool}_rand{n}_s{a.sel_seed}_r{a.rank}_lr{a.lr:g}_e{a.epochs}"
    out = ROOT / "runs" / "phase2" / name
    if (out / "result.json").exists(): sys.exit(f"{out} already has results; choose another --name (no overwrite)")
    out.mkdir(parents=True, exist_ok=True)
    (out / "train_list.txt").write_text("\n".join(map(str, sel)) + "\n")
    cfg = TrainCfg(train_list=str(out / "train_list.txt"), data_yaml=str(ROOT / "configs" / "data" / f"{a.pool}.yaml"),
                   out=str(out), val_yaml=str(ROOT / "configs" / "data" / f"{a.val}.yaml") if a.val else None,
                   rank=a.rank, alpha=a.alpha, epochs=a.epochs, batch=a.batch, lr=a.lr, seed=a.seed,
                   val_every=a.val_every, close_mosaic=a.close_mosaic,
                   extra=dict(selection="random", sel_seed=a.sel_seed, budget_pct=a.budget, pool=a.pool))
    train(cfg)


if __name__ == "__main__":
    main()
