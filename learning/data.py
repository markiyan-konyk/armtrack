"""Pictures and answers for the networks.

Every picture leaves the loading processes at the webcam's own pixel size, in groups of about the same size,
each in the corner of a square as big as the biggest one of its group.
The webcam's look, all changes and the final size are made on the graphics card (`prepare`).
Points are measured from the picture's edge: the middle of the first pixel is at 0.5."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).parent.parent
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "render"), str(ROOT / "tools")) if p not in sys.path]
from learning import webcam_gpu
from make import SETS

HELD_OUT = {k: SETS[k] for k in ("val", "test", "simple_test", "home_test", "dome", "more_test")}
GROUPS = 4  # of a batch
LIGHT = 4 * (torch.arange(256) / 255) ** 2.2  # a clean file, as linear light
KEYS = ("file", "clean", "number", "simple", "points", "visible", "crop", "focal", "joints", "eye", "turn")


def read(folder):
    """All answers of a folder as arrays, sorted by number. A line that is only half written yet is skipped."""
    folder, rows = Path(folder), {}
    for file in folder.glob("answers*.jsonl"):
        for line in open(file):
            try:
                a = json.loads(line)
            except json.JSONDecodeError:
                continue
            number = int(Path(a["picture"]).stem)
            rows[number] = (str(folder / a["picture"]), str(folder / a["clean"]), number, a["scene"]["place"] == "simple", a["points"], a["visible"],
                            a["crop"], a["focal"], a["joints"], a["eye"], a["turn"])
    if not rows:
        raise FileNotFoundError(f"No answers in {folder}")
    kinds = dict(points=np.float32, visible=bool, crop=np.int32)
    return {k: np.array(v, kinds.get(k)) for k, v in zip(KEYS, zip(*(rows[n] for n in sorted(rows))))}


def held_out(a):
    """Which pictures belong to a set that is never trained on."""
    bad = np.zeros(len(a["number"]), bool)
    for program, many, first, *_ in HELD_OUT.values():
        bad |= (a["simple"] == (program == "quick")) & (a["number"] >= first) & (a["number"] < first + many)
    return bad


def fixed(a, i):
    """What the network is tested on: the picture with its one webcam version. RGB, at the webcam's pixel size."""
    if a["file"][i] != a["clean"][i]:
        return cv2.imread(a["file"][i])[:, :, ::-1]
    from webcam import read_clean, webcam  # a simple picture: always the same version, made from its number
    size = int(a["crop"][i][2])
    light = cv2.resize(read_clean(a["clean"][i]).astype(np.float32), (size, size), interpolation=cv2.INTER_LINEAR)
    return webcam(light, np.random.default_rng([77, int(a["number"][i])]))[0][:, :, ::-1]


def shrink(x, size):
    """A square cut-out at the size of the network. Real photos go this way too."""
    return cv2.resize(x, (size, size), interpolation=cv2.INTER_AREA if len(x) > size else cv2.INTER_LINEAR)


class Fixed(torch.utils.data.Dataset):
    """Pictures for testing, always the same."""
    def __init__(self, answers, size):
        self.a, self.size = answers, size

    def __len__(self):
        return len(self.a["number"])

    def __getitem__(self, i):
        cv2.setNumThreads(1)
        return torch.from_numpy(shrink(fixed(self.a, i), self.size).copy()).permute(2, 0, 1), i


class Batches(torch.utils.data.Dataset):
    """Item number `step` is the whole batch of that step. It depends only on the seed and the step: that's how a training carries on exactly."""
    def __init__(self, sets, shares, batch, seed):
        self.sets, self.seed = sets, seed
        many = np.array(shares, float) / sum(shares) * batch
        self.many = np.floor(many).astype(int)
        self.many[np.argsort(self.many - many)[: batch - self.many.sum()]] += 1

    def pick(self, step):
        """(set, picture) for every place of the batch. Every picture of a set comes once before any comes again."""
        out = []
        for k, (a, m) in enumerate(zip(self.sets, self.many)):
            n = len(a["number"])
            for at in range(step * m, (step + 1) * m):
                if getattr(self, "_now", {}).get(k, (None,))[0] != at // n:
                    self._now = {**getattr(self, "_now", {}), k: (at // n, np.random.default_rng([self.seed, k, at // n]).permutation(n))}
                out.append((k, int(self._now[k][1][at % n])))
        return out

    def __getitem__(self, step):
        cv2.setNumThreads(1)
        pick = sorted(self.pick(step), key=lambda p: self.sets[p[0]]["crop"][p[1]][2])
        crop = np.stack([self.sets[k]["crop"][i] for k, i in pick])
        sides = np.concatenate([np.full(len(c), -(-int(c.max()) // 16) * 16) for c in np.array_split(crop[:, 2], GROUPS)])
        x = [np.empty((many, side, side, 3), np.uint8) for side, many in zip(*np.unique(sides, return_counts=True))]
        for to, side, (k, i), (_, _, size) in zip((p for group in x for p in group), sides, pick, crop):
            picture = cv2.imread(self.sets[k]["clean"][i])
            if picture.shape[:2] != (size, size):  # simple ones are 384, and Blender is sometimes one pixel off
                picture = cv2.resize(picture, (int(size), int(size)), interpolation=cv2.INTER_LINEAR)
            cv2.copyMakeBorder(picture, 0, side - size, 0, side - size, cv2.BORDER_REPLICATE, dst=to)
        points = np.stack([self.sets[k]["points"][i] for k, i in pick]) - crop[:, None, :2]
        return step, [torch.from_numpy(group) for group in x], torch.from_numpy(points.astype(np.float32)), torch.from_numpy(np.stack([self.sets[k]["visible"][i] for k, i in pick])), torch.from_numpy(crop[:, 2].copy())


def move(points, crop, size, turn, zoom, shift):
    """Where the changes put everything: a matrix and a shift for each picture, from webcam pixels to network pixels. The arm stays inside."""
    c, s = torch.cos(turn), torch.sin(turn)
    m = torch.stack([torch.stack([c, -s], 1), torch.stack([s, c], 1)], 1) * (zoom * size / crop)[:, None, None]
    p = (points - crop[:, None, None] / 2) @ m.transpose(1, 2)
    low, high = p.amin(1), p.amax(1)
    fit = (0.94 * size / (high - low).amax(1)).clamp(max=1)
    m, low, high = m * fit[:, None, None], low * fit[:, None], high * fit[:, None]
    middle = size / 2 + shift * size
    middle = torch.maximum(torch.minimum(middle, 0.97 * size - high), 0.03 * size - low)
    return m, middle - (m @ (crop / 2)[:, None].expand(-1, 2)[..., None])[..., 0]


def redraw(x, m, t, size, fill):
    """Every picture moved by its matrix and shift. Drawn at twice the size and averaged, so that fine grain shrinks as in a real photo."""
    n, _, h, w = x.shape
    back = torch.linalg.inv(m)
    at = (torch.arange(2 * size, device=x.device, dtype=torch.float32) + 0.5) / 2
    u, v = at.view(1, 1, -1) - t[:, 0].view(-1, 1, 1), at.view(1, -1, 1) - t[:, 1].view(-1, 1, 1)
    grid = torch.stack([(back[:, k, 0].view(-1, 1, 1) * u + back[:, k, 1].view(-1, 1, 1) * v) * (2 / side) - 1 for k, side in enumerate((w, h))], -1)
    return F.avg_pool2d(F.grid_sample(x - fill, grid.to(x), mode="bilinear", padding_mode="zeros", align_corners=False) + fill, 2)


def prepare(batch, size, seed, strong=1.0, device="cuda", dark=0.0):
    """`dark`: share of pictures that stay darker than a webcam likes, with more grain, as at night.
    A batch from the loading processes -> pictures 0..1 with a new webcam and new changes, points in network pixels, which can be seen."""
    step, x, points, visible, crop = batch
    n, rng = len(points), np.random.default_rng([seed, 5, int(step)])
    points, visible, crop = (v.to(device, non_blocking=True) for v in (points, visible, crop))
    exact = torch.float16 if device == "cuda" else torch.float32  # enough for colours, twice as fast. Places need more: see redraw
    table = LIGHT.to(device, exact)

    def some(v):
        return torch.from_numpy(np.asarray(v, np.float32)).to(device)
    # outside of the cut-out there is nothing: one plain colour
    fill = some(rng.uniform(0, 1, (n, 3, 1, 1)))
    m, t = move(points, crop.float(), size, some(np.radians(np.clip(rng.normal(0, 10 * strong, n), -35, 35))), some(np.exp(rng.uniform(-0.2, 0.15, n) * strong)), some(rng.normal(0, 0.04 * strong, (n, 2))))
    points, done, at = points @ m.transpose(1, 2) + t[:, None], [], 0
    for y in x:
        part = slice(at, at := at + len(y))
        y = table[y.to(device, non_blocking=True).permute(0, 3, 1, 2).flip(1).int()]
        look = webcam_gpu.settings(rng, len(y))
        if dark:  # own dice, so that everything else stays the same
            dice = np.random.default_rng([seed, 6, int(step), at])
            on = dice.random(len(y)) < dark
            look["exposure"] = np.where(on, dice.uniform(0.35, 0.9, len(y)), look["exposure"])
            for k in ("noise", "blotches"):
                look[k] = np.where(on, look[k] * dice.uniform(1, 2, len(y)), look[k])
        y = webcam_gpu.webcam(y, crop[part], look, rng)
        inside = torch.arange(y.shape[2], device=device)[None] < crop[part, None]
        y = torch.where(inside[:, None, :, None] & inside[:, None, None, :], y, fill[part].to(y))
        done.append(redraw(y.float(), m[part], t[part], size, fill[part]))
    x = torch.cat(done)
    # colours, on top of the webcam's own
    look = some(rng.uniform(-1, 1, (3, n, 1, 1, 1)) * strong)
    grey = x.mean(1, keepdim=True)
    x = grey + (x - grey) * (1 + 0.3 * look[0])
    x = ((x - 0.5) * (1 + 0.2 * look[1]) + 0.5 + 0.08 * look[2]).clamp(0, 1)
    # covered patches: what is behind them can't be seen
    at = torch.arange(size, device=device) + 0.5
    for _ in range(3):
        on = some(rng.random(n) < 0.3 * strong)
        half, spot = some(rng.uniform(0.02, 0.1, (n, 2)) * size), some(rng.uniform(0, size, (n, 2)))
        u, v = ((at[None] - spot[:, k, None]).abs() < half[:, k, None] for k in (0, 1))
        cover = (v[:, :, None] & u[:, None, :])[:, None] & (on > 0)[:, None, None, None]
        x = torch.where(cover, some(rng.uniform(0, 1, (n, 3, 1, 1))), x)
        visible = visible & ~(((points - spot[:, None]).abs() < half[:, None]).all(-1) & (on > 0)[:, None])
    return x, points, visible
