"""Does a patterned background disturb the network, and does training on patterns cure it? Everything here is simulated.

  python tools/try_patterns.py make /tmp/arms 4300       the arm alone, small, with a mask
  python tools/try_patterns.py train /tmp/arms plain      or: patterned, home
  python tools/try_patterns.py test /tmp/arms [folder of realistic pictures]

All networks see the same arms, in the same order. Only what is behind them differs. The last 300 arms are kept for the test.
The pictures are tiny (128 pixels) and the network is small, so that it runs without a graphics card. Compare, don't admire."""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT / "render"), str(ROOT)]
import cv2
import numpy as np

import backdrop

S, HELD, BATCH = 128, 300, 24


def make(count, part=0, parts=1):
    import mujoco

    import quick
    draw = mujoco.Renderer(quick.model, 2 * quick.N, 2 * quick.N, max_geom=20000)
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(part, count, parts):
        if (folder / f"{i}.npz").exists():
            continue
        photo, mask, a = quick.draw_arm(np.random.default_rng([31, i]), draw)
        left, top, size = a["crop"]
        small = [cv2.resize(x, (S, S), interpolation=cv2.INTER_AREA) for x in (photo, mask)]
        np.savez(folder / f"{i}.npz", photo=small[0].astype(np.float16), mask=small[1].astype(np.float16), points=((a["points"] - [left, top]) * S / size).astype(np.float32),
                 visible=a["visible"], eye=a["eye"], turn=a["turn"], f=a["f"], crop=np.array(a["crop"]))


def behind(rng, a, kind):
    """kind: plain, patterned (never the rug), rug, home (patterned with 30% rug). Training and testing use different patterns."""
    if kind == "home":
        kind = "rug" if rng.random() < 0.3 else "patterned"
    x = backdrop.behind(rng, a, 2 * S, kind, seed=int(what == "test"))
    return cv2.resize(x, (S, S), interpolation=cv2.INTER_AREA)


def picture(rng, a, kind):
    m = a["mask"][..., None].astype(np.float32)
    x = a["photo"].astype(np.float32) * np.exp(rng.normal(0, 0.3)) + (1 - m) * behind(rng, a, kind) * np.exp(rng.normal(0, 0.4))
    x = x * 0.2 / max(x.mean(), 1e-3) * np.exp(rng.normal(0, 0.25)) * (1 + rng.normal(0, 0.06, 3))
    x = cv2.GaussianBlur(x.astype(np.float32), (0, 0), rng.uniform(0.2, 0.7)) + rng.normal(0, rng.uniform(0.002, 0.015), x.shape)
    return np.clip(x, 0, 1).astype(np.float32) ** (1 / 2.2)


def network(points):
    import torch
    from torch import nn

    def step(i, o, stride=1):
        return nn.Sequential(nn.Conv2d(i, o, 3, stride, 1, bias=False), nn.BatchNorm2d(o), nn.ReLU(True))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.a = nn.Sequential(step(3, 24, 2), step(24, 32, 2), step(32, 32))
            self.b = nn.Sequential(step(32, 64, 2), step(64, 64))
            self.c = nn.Sequential(step(64, 128, 2), step(128, 128), step(128, 128))
            self.d = nn.Sequential(step(128, 192, 2), step(192, 192), step(192, 192))
            self.up = nn.ModuleList([step(192 + 128, 128), step(128 + 64, 96), step(96 + 32, 96)])
            self.out = nn.Conv2d(96, points, 1)

        def forward(self, x):
            a = self.a(x - 0.45)
            b = self.b(a)
            c = self.c(b)
            y = self.d(c)
            for up, skip in zip(self.up, (c, b, a)):
                y = up(torch.cat([nn.functional.interpolate(y, scale_factor=2), skip], 1))
            n = S // 4
            h = self.out(y).flatten(2).softmax(2).view(len(x), points, n, n)
            at = (torch.arange(n) + 0.5) * 4
            return torch.stack([(h.sum(2) * at).sum(2), (h.sum(3) * at).sum(2)], 2), h
    return Net()


def load(i):
    return dict(np.load(folder / f"{i}.npz"))


def train(kind, steps=2400):
    import torch
    torch.set_num_threads(1)
    torch.manual_seed(0)
    arms = [load(i) for i in range(len(list(folder.glob("*.npz"))) - HELD)]
    net = network(len(arms[0]["points"]))
    best = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=0.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(best, 2e-3, steps, pct_start=0.1)
    order, begin = np.random.default_rng(5), time.time()
    grid = (torch.arange(S // 4) + 0.5) * 4
    for k in range(steps):
        rng, pick = np.random.default_rng([k, 9]), order.integers(0, len(arms), BATCH)
        x = torch.from_numpy(np.stack([picture(rng, arms[i], kind) for i in pick]).transpose(0, 3, 1, 2))
        p, v = torch.from_numpy(np.stack([arms[i]["points"] for i in pick])), torch.from_numpy(np.stack([arms[i]["visible"] for i in pick])).float()
        at, h = net(x)
        want = torch.exp(-((grid - p[..., 0:1]) ** 2)[:, :, None, :] / 50 - ((grid - p[..., 1:2]) ** 2)[:, :, :, None] / 50)
        want = want / (want.sum((2, 3), keepdim=True) + 1e-6)
        w = 0.2 + 0.8 * v  # hidden points count a little
        loss = (w * (-(want * (h + 1e-8).log()).sum((2, 3)) + 0.05 * (at - p).abs().sum(2))).mean()
        best.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 5)
        best.step()
        plan.step()
        if k % 100 == 0:
            print(kind, k, round(loss.item(), 3), "error", round((at - p).norm(dim=2)[v > 0].median().item(), 2), "px", round(time.time() - begin), "s", flush=True)
    torch.save(net.state_dict(), folder / f"{kind}.pt")


def test(real=None):
    import torch
    total = len(list(folder.glob("*.npz")))
    arms = [load(i) for i in range(total - HELD, total)]
    sets = {k: (np.stack([picture(np.random.default_rng([i, 77]), a, k) for i, a in enumerate(arms)]), np.stack([a["points"] for a in arms]), np.stack([a["visible"] for a in arms]))
            for k in ("plain", "patterned", "rug")}
    if real:
        for line in map(json.loads, open(Path(real) / "answers.jsonl")):
            c, x = line["crop"], cv2.imread(str(Path(real) / line["picture"]))[:, :, ::-1]
            s = sets.setdefault("Blender " + line["scene"]["place"], ([], [], []))
            for to, one in zip(s, (cv2.resize(x, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (np.array(line["points"]) - c[:2]) * S / c[2], line["visible"])):
                to.append(one)
    for kind in ("plain", "patterned", "home"):
        if not (folder / f"{kind}.pt").exists():
            continue
        net = network(sets["plain"][1].shape[1])
        net.load_state_dict(torch.load(folder / f"{kind}.pt"))
        net.eval()
        for name, (x, p, v) in sets.items():
            with torch.no_grad():
                at = np.concatenate([net(torch.from_numpy(np.stack(x[i : i + 50]).transpose(0, 3, 1, 2)))[0].numpy() for i in range(0, len(x), 50)])
            e = np.linalg.norm(at - np.stack(p), axis=2)[np.stack(v) > 0] / S * 100
            print(f"trained on {kind:10s} tested on {name:20s} {len(x):4d} pictures: typical miss {np.median(e):5.2f}% of the picture, more than 10% off: {100 * (e > 10).mean():4.1f}%")


if __name__ == "__main__":
    what, folder = sys.argv[1], Path(sys.argv[2])
    dict(make=lambda n, *p: make(int(n), *map(int, p)), train=lambda k, *n: train(k, *map(int, n)), test=test)[what](*sys.argv[3:])
