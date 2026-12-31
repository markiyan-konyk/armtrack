"""What two trainings tell us: losses for each kind of picture, and curves fitted to how the error fell.

  python learning/compare.py runs/first_S runs/first_M           5 minutes, writes runs/compare.json and the page runs/compare.html
  python learning/compare.py page                                only the page again

The loss can't reach 0: a perfect network still pays for the width of the target spot. `FLOOR` is that part, `above` is what is left to learn.
Every fit is also made on the first half only and has to guess the end: that shows how far it can be trusted."""
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import numpy as np

SETS = dict(simple=2400, simple_test=1000, realistic=2400, val=1000, home=2400)
FLOOR = math.log(2 * math.pi * math.e * 1.5 ** 2)


def curve(run):
    rows = list(csv.DictReader(open(Path(run) / "curve.csv")))
    return {k: np.array([float(r[k]) for r in rows]) for k in ("step", "loss", "val_median_px", "val_capped_px")}


def power(n, end, size, speed):
    return end + size * (n / 10000) ** -speed


def fit(n, y):
    """For every speed the best end and size, neither below 0. Then the best speed."""
    best, error = None, np.inf
    for speed in np.arange(0.02, 4, 0.01):
        x = (n / 10000) ** -speed
        size, end = np.polyfit(x, y, 1)
        if end < 0:
            end, size = 0.0, float(x @ y / (x @ x))
        e = np.sqrt(np.mean((end + size * x - y) ** 2))
        if size > 0 and e < error:
            best, error = (end, size, speed), e
    return best, float(error)


def losses(run):
    """The training's own loss, on fixed pictures without the extra changes of the training."""
    import torch
    from learning.data import ROOT, Fixed, read
    from learning.nets import load, loss
    net, s = load(run)
    out = {}
    for name, many in SETS.items():
        a = {k: v[:many] for k, v in read(ROOT / "pictures" / name).items()}
        true = (a["points"] - a["crop"][:, None, :2]) * s["size"] / a["crop"][:, None, 2:]
        total = []
        with torch.inference_mode(), torch.autocast("cuda", torch.bfloat16):
            for x, i in torch.utils.data.DataLoader(Fixed(a, s["size"]), 32, num_workers=4):
                maps = net(x.cuda().to(memory_format=torch.channels_last).float() / 255)
                total += [float(loss(maps[k:k + 1], torch.from_numpy(true[j:j + 1]).float().cuda(), torch.from_numpy(a["visible"][j:j + 1]).cuda(), s["size"], s["spot"], s["hidden"])) for k, j in enumerate(i.tolist())]
        t = np.array(total)
        out[name] = dict(pictures=len(t), loss=float(t.mean()), above=float(t.mean() - FLOOR), middle_above=float(np.median(t) - FLOOR))
    return out


def page(result):
    data = {}
    for run in result:
        c = curve(RUNS / run)
        fits = {}
        for key in ("val_median_px", "val_capped_px"):
            half = len(c["step"]) // 2
            fits[key] = [fit(c["step"], c[key])[0], fit(c["step"][:half], c[key][:half])[0]]
        data[run] = dict(step=c["step"].tolist(), loss=(c["loss"] - FLOOR).tolist(), px=c["val_median_px"].tolist(), capped=c["val_capped_px"].tolist(), fits=fits, kinds=result[run]["loss by kind"])
    (RUNS / "compare.html").write_text(Path(__file__).with_name("compare.html").read_text().replace("DATA", json.dumps(data, default=float)))
    print(RUNS / "compare.html")


RUNS = Path(__file__).parent.parent / "runs"

if __name__ == "__main__":
    if sys.argv[1:] == ["page"]:
        page(json.loads((RUNS / "compare.json").read_text()))
        sys.exit()
    result = {}
    for run in sys.argv[1:]:
        c, r = curve(run), {}
        for what, y in (("loss above the floor", c["loss"] - FLOOR), ("val px, middle", c["val_median_px"]), ("val px, average, at most 20", c["val_capped_px"])):
            n, half = c["step"], len(y) // 2
            (whole, off), (early, _) = fit(n, y), fit(n[:half], y[:half])
            r[what] = dict(end=float(y[-1]), limit=float(whole[0]), speed=float(whole[2]), misses=off, half_guesses_end=float(power(n[-1], *early)), twice_as_long=float(power(2 * n[-1], *whole)))
        r["loss by kind"] = losses(run)
        result[Path(run).name] = r
        print(run, json.dumps(r, indent=1))
    (RUNS / "compare.json").write_text(json.dumps(result, indent=1))
    page(result)
