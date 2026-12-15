"""Phase 2, step 2: tune the adapter settings on the D1 dev split, one factor at a time (random selection).

Stages (each keeps the best of the previous stage, criterion = mAP@50 on D1 dev, the thesis' main metric):
  1. learning rate  3e-4 / 1e-3 / 3e-3          (rank 8, 30 epochs, 10% budget = 615 images)
  2. epochs         15 / 30 / 60                 (best lr)
  3. LoRA rank      4 / 8 / 16  (alpha = 2*rank)  (best lr, epochs)
  4. small budget   best settings at 2% (123 images) -> must still beat zero-shot (38.38)
Test sets are never used here. Same random image selection (sel_seed 0) in every run of a budget.
A run that already has result.json is reused, not retrained.
Writes runs/phase2/tune_*/ and results/phase2/tuning_d1.json
Usage: .venv/bin/python scripts/08_tune_d1.py
       .venv/bin/python scripts/08_tune_d1.py --check   # noise + lr-edge check (after the staged search)
  --check: lr 1e-2 (seed 0) and training seeds 1, 2 for lr 1e-3 and 3e-3 (same 615 images, 30 ep, rank 8)
           -> mean +- std per lr; writes results/phase2/tuning_d1_check.json
"""
import importlib.util, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("ta", ROOT / "scripts" / "07_train_adapter.py")
ta = importlib.util.module_from_spec(spec); spec.loader.exec_module(ta)
from diaa.train.adapter_trainer import TrainCfg, train

POOL, VAL = "bdd_d1_day_clear_city_pool", "bdd_d1_day_clear_city_dev"
ZERO_SHOT_DEV = dict(mAP50=38.38, mAP50_95=22.87)
OUT = ROOT / "results" / "phase2" / "tuning_d1.json"
runs = []


def run(budget, lr, epochs, rank, stage, seed=0):
    n = ta.budget_n(POOL, budget)
    name = f"tune_d1_rand{n}_lr{lr:g}_e{epochs}_r{rank}" + (f"_seed{seed}" if seed else "")
    out = ROOT / "runs" / "phase2" / name
    if (out / "result.json").exists():
        res = json.load(open(out / "result.json"))
    else:
        out.mkdir(parents=True, exist_ok=True)
        sel = sorted(random.Random(0).sample(ta.pool_paths(POOL), n))
        (out / "train_list.txt").write_text("\n".join(map(str, sel)) + "\n")
        cfg = TrainCfg(train_list=str(out / "train_list.txt"), data_yaml=str(ROOT / f"configs/data/{POOL}.yaml"), out=str(out),
                       val_yaml=str(ROOT / f"configs/data/{VAL}.yaml"), lr=lr, epochs=epochs, rank=rank, alpha=2.0 * rank, seed=seed,
                       extra=dict(selection="random", sel_seed=0, budget_pct=budget, pool=POOL, stage=stage))
        _, res = train(cfg)
    r = dict(stage=stage, seed=seed, budget_pct=budget, n_images=n, lr=lr, epochs=epochs, rank=rank, alpha=2 * rank,
             mAP50=res["val"]["mAP50"], mAP50_95=res["val"]["mAP50_95"], train_minutes=res["train_minutes"],
             peak_gpu_mem_gb=res["peak_gpu_mem_gb"], run=name)
    runs.append(r); save(); print("RESULT", json.dumps(r), flush=True)
    return r


def save(best=None):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(val_set=VAL, criterion="mAP50 on D1 dev", zero_shot_dev=ZERO_SHOT_DEV, runs=runs, best=best),
              open(OUT, "w"), indent=1)


def best_of(rs):
    return max(rs, key=lambda r: r["mAP50"])


def main():
    s1 = [run(10, lr, 30, 8, "1_lr") for lr in (3e-4, 1e-3, 3e-3)]
    lr = best_of(s1)["lr"]
    s2 = [run(10, lr, e, 8, "2_epochs") for e in (15, 30, 60)]
    ep = best_of(s2)["epochs"]
    s3 = [run(10, lr, ep, r, "3_rank") for r in (4, 8, 16)]
    rk = best_of(s3)["rank"]
    s4 = run(2, lr, ep, rk, "4_small_budget")
    best = dict(lr=lr, epochs=ep, rank=rk, alpha=2 * rk, dev_mAP50_10pct=best_of(s3)["mAP50"], dev_mAP50_2pct=s4["mAP50"])
    save(best); print("BEST", json.dumps(best), flush=True)


def check():
    global OUT
    OUT = ROOT / "results" / "phase2" / "tuning_d1_check.json"
    import statistics as st
    run(10, 1e-2, 30, 8, "5_lr_edge")
    for lr in (1e-3, 3e-3):
        for seed in (0, 1, 2): run(10, lr, 30, 8, "6_noise", seed)
    summ = {}
    for lr in (1e-3, 3e-3):
        rs = [r for r in runs if r["lr"] == lr]
        for k in ("mAP50", "mAP50_95"):
            v = [r[k] for r in rs]
            summ[f"lr{lr:g}_{k}"] = dict(values=v, mean=round(st.mean(v), 2), std=round(st.stdev(v), 2))
    summ["lr0.01_mAP50"] = [r["mAP50"] for r in runs if r["lr"] == 1e-2]
    save(summ); print("CHECK", json.dumps(summ), flush=True)


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
