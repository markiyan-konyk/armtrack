"""The worst pictures of a run on one sheet, after score.py. Red: found, green: right, a line between them. Hidden points are thin.

  python learning/worst.py runs/first val [how many]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import cv2
import numpy as np

from learning.data import ROOT, fixed, read, shrink

S = 480


def tile(a, i, found, text):
    x = shrink(fixed(a, i), S)[:, :, ::-1].copy()
    true = (a["points"][i] - a["crop"][i][:2]) * S / a["crop"][i][2]
    for t, f, seen in zip(true, found * S / 384, a["visible"][i]):
        t, f = (tuple(int(round(8 * float(v))) for v in p) for p in (t, f))
        cv2.line(x, t, f, (0, 220, 255), 1, cv2.LINE_AA, 3)
        cv2.circle(x, t, 8 * 4, (60, 220, 60), -1 if seen else 1, cv2.LINE_AA, 3)
        cv2.circle(x, f, 8 * 3, (40, 40, 235), -1 if seen else 1, cv2.LINE_AA, 3)
    for thick, look in ((4, (0, 0, 0)), (1, (255, 255, 255))):
        cv2.putText(x, text, (8, 20), 0, 0.5, look, thick, cv2.LINE_AA)
    return x


if __name__ == "__main__":
    run, name, many = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12
    folder = ROOT / "pictures" / name if (ROOT / "pictures" / name).exists() else Path(name)
    a, s = read(folder), np.load(run / f"score_{Path(name).name}.npz")
    at = {int(n): i for i, n in enumerate(a["number"])}
    mean = s["error"][:, :6].mean(1)
    tiles = [tile(a, at[int(s["number"][k])], s["found"][k], f"{s['number'][k]}: {mean[k]:.0f} deg, {np.median(s['wrong'][k]):.1f} px") for k in np.argsort(-mean)[:many]]
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 4)
    out = run / f"worst_{Path(name).name}.jpg"
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)]))
    print(out)
