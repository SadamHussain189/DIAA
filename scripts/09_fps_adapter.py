"""Phase 2, step 4: does the LoRA adapter slow YOLO-World-v2-L down? (risk "LoRA slows YOLO-World", notes §6)

Same protocol as Phase 1 (05_extra_analysis.py latency()): FP16, 640x640 random input, text features on GPU, forward pass
only (no decode/NMS). Two numbers: batch-1 latency (one live camera) and batch-16 per-image GPU throughput.
Three variants, with the trained D2 night adapter (runs/phase2/d2_night_rand2803_frozen_s0/adapter.pt):
  original : YOLO-World-v2-L, Conv+BN fused (= Phase-1 setting)
  unmerged : adapter attached as a side branch on the 18 head convs; those Conv+BN stay unfused (BN cannot be folded
             through an extra branch without changing it), everything else fused  -> naive LoRA deployment
  merged   : adapter folded into the conv weights (W' = W + scale*B@A), then fused like the original  -> DIAA deployment
Variants are measured interleaved, 5 repeats each; the median is reported (run-to-run noise on this VM is ~±5%).
Writes results/phase2/fps_adapter.json
Usage: .venv/bin/python scripts/09_fps_adapter.py
"""
import copy, json, statistics, sys, time
from pathlib import Path
import torch, torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultralytics.nn.modules import Conv, Detect
from ultralytics.utils.torch_utils import fuse_conv_and_bn
from diaa.models import lora, yolo_world

ADAPTER = ROOT / "runs/phase2/d2_night_rand2803_frozen_s0/adapter.pt"
OUT = ROOT / "results/phase2/fps_adapter.json"
REPEATS = 5


def fuse_except_lora(net):
    """Ultralytics-style Conv+BN fusion, skipping Conv modules whose conv carries an adapter."""
    for m in net.modules():
        if isinstance(m, Conv) and hasattr(m, "bn") and isinstance(m.conv, nn.Conv2d):
            m.conv = fuse_conv_and_bn(m.conv, m.bn); delattr(m, "bn"); m.forward = m.forward_fuse
        if isinstance(m, Detect): m.fuse()
    return net


def prepare(base, variant, ck):
    net = copy.deepcopy(base)
    if variant != "original":
        lora.add_lora(net, ck["rank"], ck["alpha"]); lora.load_lora(net, ck["adapter"])
    if variant == "merged": lora.merge_lora(net)
    net = net.cuda().eval()
    net = fuse_except_lora(net) if variant == "unmerged" else net.fuse(verbose=False)
    net = net.half(); net.txt_feats = net.txt_feats.cuda().half()
    for p in net.parameters(): p.requires_grad_(False)
    return net


def time_once(net, bs, n, warm):
    x = torch.rand(bs, 3, 640, 640, device="cuda").half()
    with torch.inference_mode():
        for _ in range(warm): net(x)
        torch.cuda.synchronize(); t = time.perf_counter()
        for _ in range(n): net(x)
        torch.cuda.synchronize()
    return (time.perf_counter() - t) / n / bs * 1000  # ms per image


def main():
    ck = torch.load(ADAPTER, map_location="cpu")
    _, base = yolo_world.load(ck["classes"], device="cpu")
    nets = {v: prepare(base, v, ck) for v in ("original", "unmerged", "merged")}
    x = torch.rand(2, 3, 640, 640, device="cuda").half()
    with torch.inference_mode():
        y = {v: nets[v](x)[0].float() for v in nets}
    rel = float((y["merged"] - y["unmerged"]).abs().max() / y["unmerged"].abs().max())
    times = {v: {1: [], 16: []} for v in nets}
    for r in range(REPEATS):
        for v in nets:
            times[v][1].append(time_once(nets[v], 1, 1000, 100))
            times[v][16].append(time_once(nets[v], 16, 60, 10))
        print(f"repeat {r + 1}: " + "  ".join(f"{v} {times[v][1][-1]:.2f}/{times[v][16][-1]:.2f} ms" for v in nets), flush=True)
    rows = []
    for v, net in nets.items():
        b1, b16 = statistics.median(times[v][1]), statistics.median(times[v][16])
        rows.append(dict(variant=v, b1_ms=round(b1, 2), b1_fps=round(1000 / b1, 1), b16_ms_per_img=round(b16, 2),
                         b16_img_per_s=round(1000 / b16, 1), b1_all=[round(t, 2) for t in times[v][1]],
                         b16_all=[round(t, 2) for t in times[v][16]],
                         params=sum(p.numel() for p in net.parameters())))
        print(json.dumps({k: rows[-1][k] for k in ("variant", "b1_ms", "b1_fps", "b16_ms_per_img", "b16_img_per_s", "params")}), flush=True)
    o = {r["variant"]: r for r in rows}
    summary = dict(unmerged_vs_original_b1_pct=round(100 * (o["unmerged"]["b1_ms"] / o["original"]["b1_ms"] - 1), 1),
                   unmerged_vs_original_b16_pct=round(100 * (o["unmerged"]["b16_ms_per_img"] / o["original"]["b16_ms_per_img"] - 1), 1),
                   merged_vs_original_b1_pct=round(100 * (o["merged"]["b1_ms"] / o["original"]["b1_ms"] - 1), 1),
                   merged_vs_original_b16_pct=round(100 * (o["merged"]["b16_ms_per_img"] / o["original"]["b16_ms_per_img"] - 1), 1),
                   merged_vs_unmerged_output_max_rel_diff_fp16=rel)
    print("SUMMARY", json.dumps(summary), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(gpu=torch.cuda.get_device_name(0), adapter=str(ADAPTER.relative_to(ROOT)),
                   setting="FP16, 640x640, forward only (no decode/NMS); median of 5 interleaved repeats; b1 = latency, b16 = GPU throughput",
                   results=rows, summary=summary), open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
