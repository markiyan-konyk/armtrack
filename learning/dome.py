"""The angle test: how good is each network from every direction? First draw the pictures: python tools/make.py dome

  python learning/dome.py runs/first_S runs/first_M          two networks, the second is compared with the first

Writes score_dome.json into every run and pictures/dome/index.html, a page to turn around and click on.
"Good eyes" is the solver alone, with every visible point 1.5 px off (middle): what the view itself allows, without a network."""
import json
import shutil
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent.parent / "render")]
import numpy as np

import dome
from learning import score
from learning.data import ROOT, read

OUT = ROOT / "pictures" / "dome"
NAMES = dict(first_S="Simple pictures only", first_M="Simple and realistic")


def good_eyes(a):
    off = np.where(a["visible"], 1.3, 1e6)
    true = (a["points"] - a["crop"][:, None, :2]) * 384 / a["crop"][:, None, 2:]
    found = true + np.random.default_rng(0).normal(0, 1.3, true.shape)
    q, _, hand = score.angles(found.astype(np.float32), off, a, 384)
    return dict(error=score.angles_score(q, hand, a)[0], found=found)


def numbers(e):
    """Per picture: the six joints, each error at most 30 degrees, and whether it is clearly wrong."""
    return np.minimum(e[:, :6], 30).mean(1), e[:, :6].mean(1) > 15


def main(runs):
    a = read(OUT)
    tile, pose = np.array([dome.which(int(n)) for n in a["number"]]).T
    if len(tile) != len(dome.TILES) * dome.POSES:
        print(f"WARNING: only {len(tile)} of {len(dome.TILES) * dome.POSES} pictures are there")
    true = (a["points"] - a["crop"][:, None, :2]) * 384 / a["crop"][:, None, 2:]
    data = dict(tiles=[[round(float(v), 2) for v in t] for t in dome.TILES], poses=dome.POSES, tile=tile.tolist(), pose=pose.tolist(),
                number=a["number"].tolist(), seen=a["visible"].sum(1).tolist(), visible=["".join(map(str, v)) for v in a["visible"].astype(int)],
                true=true.round().astype(int).reshape(len(true), -1).tolist(), runs=[])
    for run in runs:
        score.score(run, "dome")
        d = np.load(Path(run) / "score_dome.npz")
        px = [round(float(np.median(w[v])), 1) if v.any() else None for w, v in zip(d["wrong"], a["visible"])]
        data["runs"].append(dict(name=NAMES.get(Path(run).name, Path(run).name), error=np.minimum(d["error"][:, :6], 180).round(1).tolist(), px=px,
                                 found=np.clip(d["found"], -99, 483).round().astype(int).reshape(len(px), -1).tolist()))
        m, bad = numbers(d["error"])
        print(f"{run}: main {m.mean():.2f}, clearly wrong {100 * bad.mean():.1f}% of {len(m)}")
    g = good_eyes(a)
    m, bad = numbers(g["error"])
    print(f"good eyes: main {m.mean():.2f}, clearly wrong {100 * bad.mean():.1f}%")
    data["eyes"] = np.minimum(g["error"][:, :6], 180).round(1).tolist()
    (OUT / "data.js").write_text("const D=" + json.dumps(data, separators=(",", ":")))
    shutil.copy(Path(__file__).with_name("dome.html"), OUT / "index.html")
    print(OUT / "index.html")


if __name__ == "__main__":
    main(sys.argv[1:] or ["runs/first_S", "runs/first_M"])
