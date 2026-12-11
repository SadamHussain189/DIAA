"""All result plots for the Thesis-I deck, generated from result files (no screenshots).

Inputs : results/reproduced/ppal_voc/eval_results.txt, results/reproduced/e2oal_cifar10/cifar10_results.csv,
         results/zero_shot/zero_shot.json
Outputs: results/figures/*.png (300 dpi)
Usage  : .venv/bin/python scripts/04_plots.py
"""
import ast, csv, json, re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "results" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
S1, S2, S3 = "#257de0", "#f47230", "#00b894"          # validated categorical slots 1-3 (dataviz default palette)
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight"})


def line(ax, x, y, c, label, end_label=True, fmt="{:.1f}"):
    ax.plot(x, y, color=c, lw=2, marker="o", ms=8, mec="white", mew=2, label=label)
    if end_label: ax.annotate(fmt.format(y[-1]), (x[-1], y[-1]), xytext=(8, 0), textcoords="offset points",
                              va="center", color=TXT, fontsize=10, fontweight="bold")


def ppal():
    txt = (RES / "reproduced/ppal_voc/eval_results.txt").read_text()
    m = [float(v) * 100 for v in re.findall(r"\('AP50', ([0-9.]+)\)", txt)]
    pct = [5 + 2.5 * i for i in range(len(m))]                      # 5% initial + 2.5% (414 images) per round
    fig, ax = plt.subplots(figsize=(5.2, 3.3))
    line(ax, pct, m, S1, "PPAL (RetinaNet R50)")
    ax.annotate(f"{m[0]:.1f}", (pct[0], m[0]), xytext=(8, -4), textcoords="offset points", color=TXT, fontsize=10, fontweight="bold")
    ax.set_xlabel("Labeled images (% of VOC07+12 trainval)"); ax.set_ylabel("mAP@50 on VOC07 test")
    ax.set_xticks(pct); ax.set_xticklabels([f"{p:g}" for p in pct]); ax.set_ylim(35, 75); ax.set_xlim(4, 21.5)
    fig.savefig(FIG / "ppal_voc_curve.png"); plt.close(fig); return m


def e2oal():
    rows = list(csv.DictReader(open(RES / "reproduced/e2oal_cifar10/cifar10_results.csv")))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
    for k, c in zip(("2", "3", "4"), (S1, S2, S3)):
        r = [x for x in rows if x["known_classes"] == k]; rd = [int(x["round"]) for x in r]
        acc, qp = [float(x["accuracy"]) for x in r], [float(x["query_precision"]) for x in r]
        line(a1, rd, acc, c, f"{k} known classes (final {acc[-1]:.1f}%)", end_label=False)
        line(a2, rd, qp, c, f"{k} known classes (final {qp[-1]:.2f})", end_label=False)
    a1.set_ylabel("Accuracy on known classes (%)"); a2.set_ylabel("Query precision")
    for a in (a1, a2): a.set_xlabel("Query round"); a.set_xticks(range(1, 12)); a.set_xlim(0.5, 11.5)
    a2.set_ylim(0, 1); a1.legend(loc="lower right", fontsize=9.5); a2.legend(loc="lower right", fontsize=9.5)
    fig.tight_layout(); fig.savefig(FIG / "e2oal_cifar10_curves.png"); plt.close(fig)


# D3 = Foggy Cityscapes since 4 Dec (BDD rain/overcast showed no zero-shot gap; see design notes §2/§11).
# Cityscapes clear is shown as the reference for the fog gap.
SETS = [("bdd_d1_day_clear_val", "BDD D1\nDay/Clear"), ("bdd_d2_night_val", "BDD D2\nNight"),
        ("cityscapes_val", "Cityscapes clear\n(fog reference)"), ("foggy_cityscapes_b002_val", "D3 Fog\n(Foggy Cityscapes)")]


def zero_shot():
    f = RES / "zero_shot/zero_shot.json"
    if not f.exists(): print("skip zero-shot plots (no results yet)"); return
    R = json.load(open(f))["results"]; get = lambda m, s: next(r for r in R if r["model"].endswith(m) and r["set"] == s)
    fig, ax = plt.subplots(figsize=(8, 3.4)); w = 0.26
    for i, (m, c) in enumerate(zip("SLX", (S1, S2, S3))):
        xs = [j + (i - 1) * w for j in range(len(SETS))]; ys = [get(m, s)["mAP50"] for s, _ in SETS]
        ax.bar(xs, ys, width=w - 0.03, color=c, label=f"YOLO-World-v2-{m}", zorder=2)
        for x, y in zip(xs, ys): ax.text(x, y + 0.6, f"{y:.1f}", ha="center", fontsize=8.5, color=TXT)
    ax.set_xticks(range(len(SETS))); ax.set_xticklabels([l for _, l in SETS]); ax.set_ylabel("mAP@50 (zero-shot)")
    ax.axvline(1.5, color="#bbbbbb", lw=1, ls="--"); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=3, fontsize=10)
    fig.savefig(FIG / "zero_shot_domains.png"); plt.close(fig)
    d, n = get("L", SETS[0][0])["per_class_AP50"], get("L", SETS[1][0])["per_class_AP50"]
    cls = sorted(d, key=lambda c: -d[c]); fig, ax = plt.subplots(figsize=(5.2, 3.6)); y = range(len(cls)); h = 0.38
    ax.barh([i - h / 2 for i in y], [d[c] for c in cls], height=h - 0.04, color=S1, label="D1 Day/Clear", zorder=2)
    ax.barh([i + h / 2 for i in y], [n.get(c, 0) for c in cls], height=h - 0.04, color=S2, label="D2 Night", zorder=2)
    ax.set_yticks(list(y)); ax.set_yticklabels(cls); ax.invert_yaxis(); ax.set_xlabel("AP@50 per class, YOLO-World-v2-L")
    ax.grid(axis="y", visible=False); ax.legend(loc="lower right", fontsize=9.5)
    fig.savefig(FIG / "day_vs_night_per_class_L.png"); plt.close(fig)


if __name__ == "__main__":
    print("PPAL AP50 per round:", ppal()); e2oal(); zero_shot(); print("saved", FIG)
