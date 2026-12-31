"""How good is a network?

  python learning/score.py runs/first val            a set of pictures/, or any folder with answers
  python learning/score.py true val                  the right points instead of a network: must give about 0 degrees

Points: pixels of the 384 cut-out, only points that can be seen. Angles: `solve.blind`, one picture alone, nothing known but the lens.
Writes score_<set>.json and score_<set>.npz (every picture) into the run."""
import json
import multiprocessing
import os
import sys
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "1")
sys.path.insert(0, str(Path(__file__).parent.parent))
import numpy as np

from armtrack import camera, solve
from armtrack.arm import Arm

MIDDLE = np.array([camera.WIDTH / 2, camera.HEIGHT / 2])
JOINTS = ["base", "shoulder", "elbow", "forearm", "wrist", "tool"]
UNSURE, KEEP = 16.0, 12  # points that may be more pixels wrong than this don't count, but the best 12 always do


def predict(net, answers, size, batch=32, workers=4, device="cuda"):
    """Points in pixels of the network's square, and how wrong they may be."""
    import torch
    from learning.data import Fixed
    from learning.nets import find
    places, offs = [], []
    with torch.inference_mode(), torch.autocast(device, torch.bfloat16, enabled=device == "cuda"):
        for x, _ in torch.utils.data.DataLoader(Fixed(answers, size), batch, num_workers=workers):
            place, off = find(net(x.to(device, memory_format=torch.channels_last).float() / 255), size)
            places.append(place.float().cpu().numpy())
            offs.append(off.float().cpu().numpy())
    return np.concatenate(places), np.concatenate(offs)


def weights(off):
    """What the solver gets: 1 / pixels a point may be wrong. Nothing for lost points."""
    worst = np.maximum(UNSURE, np.sort(off, 1)[:, KEEP - 1: KEEP])
    return np.where(off <= worst, 1 / np.maximum(off, 0.5), 0)


_arm = None


def one(job):
    global _arm
    _arm = _arm or Arm()
    seen, weight, f, true = job
    q, _, left = solve.blind(_arm, seen, weight, f)
    if q is None:
        q, left = _arm.home, np.inf
    tips = [_arm.points(np.r_[a[:6], true[6]])[-4:].mean(0) for a in (q, true)]  # the middle of the fingertips, the gripper equally open
    return q, left, 1000 * np.linalg.norm(tips[0] - tips[1])


def angles(found, off, a, size):
    """Solve every picture. Returns the angles, the pixels left over and the error of the hand in mm."""
    k = (a["crop"][:, 2] / size)[:, None]
    seen = found * k[..., None] + a["crop"][:, None, :2] - MIDDLE
    jobs = [(s.astype(float), w.astype(float), float(f), q) for s, w, f, q in zip(seen, weights(off) / k, a["focal"], a["joints"])]
    with multiprocessing.get_context("spawn").Pool(min(12, os.cpu_count())) as pool:
        out = pool.map(one, jobs, chunksize=4)
    return (np.array(v) for v in zip(*out))


def points_score(found, a, size):
    true = (a["points"] - a["crop"][:, None, :2]) * 384 / a["crop"][:, None, 2:]
    wrong = np.linalg.norm(found * 384 / size - true, axis=2)
    w = wrong[a["visible"]]
    return wrong, dict(median=float(np.median(w)), mean=float(w.mean()), capped=float(np.minimum(w, 20).mean()), within5=float((w < 5).mean()),
                       hidden_median=float(np.median(wrong[~a["visible"]])))


def angles_score(q, hand, a):
    e = np.degrees(np.abs(q - a["joints"]))
    six = e[:, :6]
    mean = six.mean(1)
    return e, dict(main=float(np.minimum(six, 30).mean()), mean=float(six.mean()), median=float(np.median(six)), median_picture=float(np.median(mean)),
                   failed=float((mean > 15).mean()), joints={j: float(np.minimum(six[:, i], 30).mean()) for i, j in enumerate(JOINTS)},
                   joints_median={j: float(np.median(six[:, i])) for i, j in enumerate(JOINTS)}, gripper=float(np.minimum(e[:, 6], 30).mean()), hand_mm_median=float(np.median(hand)), hand_mm_mean=float(hand.mean()))


def score(run, name, which="best", limit=None):
    from learning.data import ROOT, read
    folder = ROOT / "pictures" / name if (ROOT / "pictures" / name).exists() else Path(name)
    a = read(folder)
    if limit:
        a = {k: v[:limit] for k, v in a.items()}
    if run == "true":
        size, out = 384, ROOT / "runs" / "true"
        found, off = (a["points"] - a["crop"][:, None, :2]) * size / a["crop"][:, None, 2:], np.where(a["visible"], 1.0, 1e6)
    else:
        from learning.nets import load
        net, s = load(run, which)
        size, out = s["size"], Path(run)
        found, off = predict(net, a, size)
    out.mkdir(parents=True, exist_ok=True)
    wrong, p = points_score(found, a, size)
    begin = time.time()
    q, left, hand = angles(found, off, a, size)
    e, d = angles_score(q, hand, a)
    result = dict(run=str(run), weights=which, set=name, pictures=len(e), simulated=True, solver="solve.blind", seconds_solving=round(time.time() - begin, 1), points_px_at_384=p, degrees=d)
    (out / f"score_{Path(name).name}.json").write_text(json.dumps(result, indent=1))
    np.savez(out / f"score_{Path(name).name}.npz", number=a["number"], found=found * 384 / size, off=off * 384 / size, wrong=wrong, joints=q, error=e, left=left, hand=hand)
    return result


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    extra = dict(x[2:].split("=") for x in sys.argv[1:] if x.startswith("--"))
    print(json.dumps(score(args[0], args[1], extra.get("which", "best"), int(extra.get("limit", 0)) or None), indent=1))
