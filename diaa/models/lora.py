"""LoRA adapters for the YOLO-World detection head (DIAA contribution 2).

One adapter = low-rank updates on the conv layers of the detection head only:
  cv2.* (box branch, 9 convs)  +  cv3.* (class-embedding branch, 9 convs)  = 18 convs for YOLO-World-v2.
Backbone, neck, text encoder (CLIP text features) and the contrastive head cv4 stay frozen; so do all BatchNorm layers
(weights AND running statistics), so training a new domain never changes the shared model -> earlier domains are only
affected through their own adapter file.

A k x k conv W (out, in, k, k) gets   W x + scale * B(A(x)),   A: conv in -> r (k x k, same stride/padding),
B: 1 x 1 conv r -> out (zero-initialised, so a fresh adapter is an exact no-op), scale = alpha / r.
Because both are linear, the adapter merges into W exactly:  W' = W + scale * (B @ A)  -> no extra cost at inference.
"""
import math
import torch
import torch.nn as nn

TARGETS = ("cv2", "cv3")  # head branches that get adapters


class LoRAConv2d(nn.Module):
    def __init__(self, base: nn.Conv2d, r: int = 8, alpha: float = 16.0):
        super().__init__()
        assert base.groups == 1, "LoRA conv only for groups=1"
        self.base, self.r, self.alpha, self.scale = base, r, alpha, alpha / r
        for p in self.base.parameters(): p.requires_grad_(False)
        self.lora_A = nn.Conv2d(base.in_channels, r, base.kernel_size, base.stride, base.padding, base.dilation, bias=False)
        self.lora_B = nn.Conv2d(r, base.out_channels, 1, bias=False)
        nn.init.kaiming_uniform_(self.lora_A.weight, a=math.sqrt(5))
        nn.init.zeros_(self.lora_B.weight)
        self.to(device=base.weight.device, dtype=base.weight.dtype)

    def forward(self, x):
        return self.base(x) + self.lora_B(self.lora_A(x)) * self.scale

    def delta_weight(self):
        A = self.lora_A.weight.flatten(1)                       # (r, in*k*k)
        B = self.lora_B.weight.flatten(1)                       # (out, r)
        return (B @ A).view_as(self.base.weight) * self.scale

    def merged(self) -> nn.Conv2d:
        """Plain Conv2d with the adapter folded in (a new module; self is unchanged)."""
        c = self.base
        m = nn.Conv2d(c.in_channels, c.out_channels, c.kernel_size, c.stride, c.padding, c.dilation, c.groups,
                      bias=c.bias is not None).to(c.weight.device, c.weight.dtype)
        with torch.no_grad():
            m.weight.copy_(c.weight + self.delta_weight().to(c.weight.dtype))
            if c.bias is not None: m.bias.copy_(c.bias)
        m.requires_grad_(False)
        return m


def _head(model):
    return model.model[-1]


def _target_convs(model, targets=TARGETS):
    """(parent module, attribute name, full name) of every nn.Conv2d inside the targeted head branches."""
    head, out = _head(model), []
    for t in targets:
        for name, mod in getattr(head, t).named_modules():
            for child_name, child in mod.named_children():
                if isinstance(child, (nn.Conv2d, LoRAConv2d)):
                    out.append((mod, child_name, f"{t}.{name}.{child_name}".replace("..", ".")))
    return out


def add_lora(model, r=8, alpha=16.0, targets=TARGETS):
    """Freeze the whole model, then wrap every target conv with a fresh adapter. Returns the wrapped names."""
    for p in model.parameters(): p.requires_grad_(False)
    names = []
    for parent, attr, full in _target_convs(model, targets):
        conv = getattr(parent, attr)
        if isinstance(conv, LoRAConv2d): raise RuntimeError(f"{full} already has an adapter")
        setattr(parent, attr, LoRAConv2d(conv, r, alpha)); names.append(full)
    for n, p in model.named_parameters(): p.requires_grad_("lora_" in n)
    return names


def freeze_bn(model):
    """Put every BatchNorm in eval mode (use stored statistics, never update them). Call after every model.train()."""
    for m in model.modules():
        if isinstance(m, nn.modules.batchnorm._BatchNorm): m.eval()
    return model


def lora_state_dict(model):
    """The adapter = only the LoRA weights (this is what is saved per domain)."""
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items() if "lora_" in k}


def load_lora(model, sd):
    missing = [k for k in sd if k not in model.state_dict()]
    if missing: raise KeyError(f"adapter keys not in model (add_lora first?): {missing[:3]}")
    model.load_state_dict(sd, strict=False)
    return model


def merge_lora(model):
    """In place: replace every LoRAConv2d by its merged plain Conv2d (use on a deepcopy to keep the trainable model)."""
    n = 0
    for mod in list(model.modules()):
        for child_name, child in list(mod.named_children()):
            if isinstance(child, LoRAConv2d):
                setattr(mod, child_name, child.merged()); n += 1
    return n


def count_params(model):
    tot = sum(p.numel() for p in model.parameters())
    lora = sum(p.numel() for n, p in model.named_parameters() if "lora_" in n)
    head = sum(p.numel() for n, p in _head(model).named_parameters() if "lora_" not in n)
    return dict(total=tot, lora=lora, head_base=head, lora_pct_of_total=round(100 * lora / tot, 3))
