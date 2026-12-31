"""Networks: encoder + neck + head. The pieces can be swapped, so that every family of docs/training.md shares data, loss and scoring.

All heads of the heatmap kind give one map for each point, as logits: the softmax over a map says how likely the point is in each cell."""
import os

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")  # the weights are public: an old login on this computer must not get in the way
import timm
import torch
import torch.nn.functional as F
from torch import nn

POINTS = 36
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


class Upsample(nn.Module):
    """The neck of SimpleBaseline: the last map of the encoder, made twice as big a few times."""
    def __init__(self, channels, layers=3, wide=256):
        super().__init__()
        steps, c = [], channels[-1]
        for _ in range(layers):
            steps += [nn.ConvTranspose2d(c, wide, 4, 2, 1, bias=False), nn.BatchNorm2d(wide), nn.ReLU(True)]
            c = wide
        self.steps, self.out = nn.Sequential(*steps), wide

    def forward(self, maps):
        return self.steps(maps[-1])


class Heatmaps(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.last = nn.Conv2d(channels, POINTS, 1)
        nn.init.normal_(self.last.weight, std=0.001)
        nn.init.zeros_(self.last.bias)

    def forward(self, x):
        return self.last(x)


class Net(nn.Module):
    def __init__(self, encoder="resnet18.a1_in1k", layers=3, wide=256, pretrained=True):
        super().__init__()
        self.encoder = timm.create_model(encoder, features_only=True, pretrained=pretrained)
        self.neck = Upsample(self.encoder.feature_info.channels(), layers, wide)
        self.head = Heatmaps(self.neck.out)
        self.register_buffer("mean", torch.tensor(MEAN).view(1, 3, 1, 1), persistent=False)
        self.register_buffer("std", torch.tensor(STD).view(1, 3, 1, 1), persistent=False)

    def forward(self, x):
        """x: RGB 0..1"""
        return self.head(self.neck(self.encoder((x - self.mean) / self.std)))


def loss(maps, points, visible, size, spot=1.5, hidden=0.3):
    """Cross entropy between each map and a round spot, `spot` cells wide, around the right place. Hidden points count less."""
    n, k, h, w = maps.shape
    at = points * w / size
    u, v = (torch.arange(m, device=maps.device) + 0.5 for m in (w, h))
    a, b = (torch.exp(-(g - at[..., j, None]) ** 2 / (2 * spot ** 2)) for j, g in ((0, u), (1, v)))
    a, b = a / a.sum(-1, keepdim=True).clamp(min=1e-6), b / b.sum(-1, keepdim=True).clamp(min=1e-6)
    log = F.log_softmax(maps.float().flatten(2), 2).view(n, k, h, w)
    each = -torch.einsum("nkhw,nkh,nkw->nk", log, b, a)
    weight = torch.where(visible, 1.0, hidden)
    return (each * weight).sum() / weight.sum()


def find(maps, size, spot=1.5):
    """The place of every point in pixels, between the cells, and `off`: how many pixels wrong the network thinks it may be.

    The place is the top of a parabola through the highest cell and its neighbours in the logarithm of the map, which is exact for a round spot.
    `off` is how wide the map spreads around that place, without the width of the spot itself. Two possible places far apart make it large."""
    maps = maps.float()
    n, k, h, w = maps.shape
    top = maps.flatten(2).argmax(2)
    y, x = (top // w).clamp(1, h - 2), (top % w).clamp(1, w - 2)
    around = lambda dy, dx: maps.flatten(2).gather(2, ((y + dy) * w + x + dx)[..., None])[..., 0]
    c, l, r, u, d = around(0, 0), around(0, -1), around(0, 1), around(-1, 0), around(1, 0)
    dx, dy = ((0.5 * (a - b) / (a - 2 * c + b).clamp(max=-1e-4)).clamp(-1, 1) for a, b in ((l, r), (u, d)))
    place = torch.stack([x + 0.5 + dx, y + 0.5 + dy], -1)
    p = maps.flatten(2).softmax(2).view(n, k, h, w)
    g, f = (torch.arange(m, device=maps.device) + 0.5 for m in (w, h))
    spread = ((g - place[..., 0, None]) ** 2 * p.sum(2)).sum(-1) + ((f - place[..., 1, None]) ** 2 * p.sum(3)).sum(-1)
    off = (spread / 2 - spot ** 2).clamp(min=0.05).sqrt()
    return place * size / w, off * size / w


def load(folder, which="best", device="cuda"):
    """The averaged weights of a run, ready to use, and its settings."""
    kept = torch.load(f"{folder}/{which}.pt", map_location=device, weights_only=False)
    s = kept["settings"]
    net = Net(s["encoder"], s["layers"], s["wide"], pretrained=False).to(device, memory_format=torch.channels_last)
    net.load_state_dict(kept["average"])
    return net.eval(), s
