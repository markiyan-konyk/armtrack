"""Both networks on the webcam, side by side.

  python tools/live.py                                      the C270
  python tools/live.py runs/first_M                         only one network, or others
  python tools/live.py --camera 2 | --photo some.png        another camera, or a photo of 1280 x 720

Drag a square around the whole arm with the mouse, with a little room on every side. The networks only see what is inside.
Dots: green is sure, yellow half sure, red a guess. Blue lines: the arm at the angles that were found, drawn on top. They should lie on the real arm.
Trust the lines, not "misses the points by": on simulated pictures that number is as small for wrong poses as for right ones.

  space  keep this picture and its angles      N  the arm has a new pose now
  F      freeze                                L  lines on or off              R  square back to the start              Q  stop

A real test without measuring anything: leave the arm as it is, put the camera in five or more places, press space at each. Then move the arm, press N, again.
The angles of one pose must be the same from everywhere. How far they spread is printed at the end. An error that is always the same can't be seen this way.
Everything stays in private/live/."""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "1")
sys.path.insert(0, str(Path(__file__).parent.parent))
import cv2
import numpy as np

from armtrack import camera, solve
from armtrack.arm import JOINTS, Arm

ROOT = Path(__file__).parent.parent
NAMES = dict(first_S="Simple only", first_M="Simple + realistic")
F, SIDE = camera.focal(), 480
MIDDLE = np.array([camera.WIDTH / 2, camera.HEIGHT / 2])
_arm = None


def angles(seen, weight):
    """Angles in radians, the lines of the arm there, and the pixels left over. In its own process: it takes a moment."""
    global _arm
    _arm = _arm or Arm()
    q, place, left = solve.blind(_arm, seen, weight, F)
    if q is None:
        return None
    _arm.set(q)
    lines, m, d = [], _arm.model, _arm.data
    for g in _arm.solid:
        p = d.geom_xpos[g] + _arm.far[m.geom_dataid[g]] @ d.geom_xmat[g].reshape(3, 3).T
        lines.append((m.geom_bodyid[g], cv2.convexHull(camera.project(p, *place, F).astype(np.float32))[:, 0]))
    return q, lines, left


class Network:
    def __init__(self, folder):
        from learning.nets import load
        self.name = NAMES.get(Path(folder).name, Path(folder).name)
        self.net, s = load(folder)
        self.size = s["size"]

    def points(self, picture, square):
        """Points in pixels of the whole picture, and how many pixels wrong each may be."""
        import torch
        from learning.data import shrink
        from learning.nets import find
        x, y, side = square
        cut = shrink(picture[y:y + side, x:x + side, ::-1], self.size)
        with torch.inference_mode():  # exact numbers: with 16 bits the points are up to 0.1 px worse
            place, off = find(self.net(torch.from_numpy(cut.copy()).permute(2, 0, 1)[None].cuda().float() / 255), self.size)
        k = side / self.size
        return place[0].float().cpu().numpy() * k + [x, y], off[0].float().cpu().numpy(), k


def question(found, off, k):
    """What the solver gets, the same way as in learning/score.py."""
    from learning.score import weights
    return (found - MIDDLE).astype(float), (weights(off[None])[0] / k).astype(float)


def write(x, text, at, size=0.55, colour=(255, 255, 255)):
    for shift, c in ((1, (0, 0, 0)), (0, colour)):
        cv2.putText(x, text, (at[0] + shift, at[1] + shift), 0, size, c, 1, cv2.LINE_AA)


def panel(picture, square, name, found, off, answer, lines=True):
    x, y, side = square
    k = SIDE / side
    out = cv2.resize(picture[y:y + side, x:x + side], (SIDE, SIDE), interpolation=cv2.INTER_AREA if side > SIDE else cv2.INTER_LINEAR)
    if answer and lines:
        for link in {b for b, _ in answer[1]}:  # one outline for each moving part
            shape = np.zeros((SIDE, SIDE), np.uint8)
            for b, l in answer[1]:
                if b == link:
                    cv2.fillConvexPoly(shape, np.round((l - [x, y]) * k).astype(np.int32), 255)
            cv2.drawContours(out, cv2.findContours(shape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 160, 40), 2, cv2.LINE_AA)
    for p, o in zip((found - [x, y]) * k, off):
        cv2.circle(out, tuple(int(v) for v in np.round(p * 8)), 8 * 4, (80, 220, 60) if o < 4 else (0, 210, 255) if o < 16 else (50, 50, 235), -1, cv2.LINE_AA, 3)
    foot = np.full((120, SIDE, 3), 30, np.uint8)
    write(out, name, (10, 26), 0.75)
    write(foot, f"{(off < 4).sum()} points sure, {((off >= 4) & (off < 16)).sum()} half sure, {(off >= 16).sum()} guessed", (10, 24), 0.5)
    if answer:
        write(foot, f"the arm misses the points by {answer[2] * 384 / side:.1f} px", (10, 48), 0.5)
        for i, (j, a) in enumerate(zip(JOINTS, np.degrees(answer[0]))):
            write(foot, f"{j} {a:.0f}", (10 + 118 * (i % 4), 78 + 26 * (i // 4)), 0.5)
    return np.vstack([out, foot])


def spread(kept):
    """For every network: how far the angles of one pose are from their middle, each at most 30 degrees. Poses with at least 3 pictures."""
    for name in {n: 0 for r in kept for n in r["degrees"]}:
        poses = [np.array([r["degrees"][name][:6] for r in kept if r["pose"] == p and r["degrees"][name]]) for p in sorted({r["pose"] for r in kept})]
        off = [np.minimum(np.abs(p - np.median(p, 0)), 30) for p in poses if len(p) >= 3]
        if off:
            print(f"{name}: angles of one pose spread by {np.mean([o.mean() for o in off]):.1f} degrees ({len(off)} poses, {sum(map(len, off))} pictures).", " ".join(f"{j} {v:.1f}" for j, v in zip(JOINTS, np.mean([o.mean(0) for o in off], 0))))
    if not any(sum(r["pose"] == p for r in kept) >= 3 for p in {r["pose"] for r in kept}):
        print("For the spread it takes at least 3 pictures of one pose, from different places")


def main(runs, number, photo):
    nets = [Network(r) for r in runs]
    source = None if photo else camera.webcam(number)
    still = cv2.imread(photo) if photo else None
    start = [(camera.WIDTH - camera.HEIGHT) // 2, 0, camera.HEIGHT]
    square, drag, frozen, lines, pose, kept, last = list(start), None, None, True, 1, [], {}
    out, title = ROOT / "private" / "live" / time.strftime("%m%d_%H%M%S"), "armtrack: drag a square around the arm"
    wide = 640

    def mouse(event, x, y, *_):
        nonlocal drag, square
        p = np.array([np.clip(x, 0, wide), np.clip(y, 0, 360)]) * 2
        if event == cv2.EVENT_LBUTTONDOWN and x < wide and y < 360:
            drag = p
        elif drag is not None and event in (cv2.EVENT_MOUSEMOVE, cv2.EVENT_LBUTTONUP):
            side = int(min(max(np.abs(p - drag)), camera.HEIGHT))
            corner = np.where(p >= drag, drag, drag - side)
            if side >= 96:
                square = [int(np.clip(corner[0], 0, camera.WIDTH - side)), int(np.clip(corner[1], 0, camera.HEIGHT - side)), side]
                last.clear()
            if event == cv2.EVENT_LBUTTONUP:
                drag = None

    cv2.namedWindow(title, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(title, wide + SIDE * len(nets), SIDE + 120)
    cv2.setMouseCallback(title, mouse)
    waiting, note = {}, ""
    with ProcessPoolExecutor(len(nets), get_context("spawn")) as pool:
        while True:
            if frozen is None:
                ok, picture = (True, still.copy()) if photo else source.read()
                if not ok or picture is None:
                    raise SystemExit("No picture")
                if picture.shape[:2] != (camera.HEIGHT, camera.WIDTH):
                    raise SystemExit(f"The picture is {picture.shape[1]} x {picture.shape[0]}, not 1280 x 720")
            else:
                picture = frozen
            now = tuple(square)
            seen = [n.points(picture, now) for n in nets]
            for n, s in zip(nets, seen):
                if n.name in waiting and waiting[n.name][0].done():
                    job, where = waiting.pop(n.name)
                    if where == now:
                        last[n.name] = job.result()
                if n.name not in waiting:
                    waiting[n.name] = pool.submit(angles, *question(*s)), now
            view = cv2.resize(picture, (wide, 360), interpolation=cv2.INTER_AREA)
            cv2.rectangle(view, (now[0] // 2, now[1] // 2), ((now[0] + now[2]) // 2 - 1, (now[1] + now[2]) // 2 - 1), (80, 220, 60), 2)
            left = np.full((SIDE + 120, wide, 3), 30, np.uint8)
            left[:360] = view
            for i, text in enumerate(("Drag a square around the whole arm, with a little room", "space: keep    N: the arm has a new pose    F: freeze", "L: lines    R: square back    Q: stop",
                                      f"pose {pose}: {sum(r['pose'] == pose for r in kept)} pictures kept, {len(kept)} in all", note)):
                write(left, text, (14, 396 + 30 * i))
            cv2.imshow(title, np.hstack([left] + [panel(picture, now, n.name, s[0], s[1], last.get(n.name), lines) for n, s in zip(nets, seen)]))
            key = cv2.waitKey(1) & 0xFF
            if key == ord(" "):  # exactly this picture, so wait for its own angles
                jobs = [pool.submit(angles, *question(*s)) for s in seen]
                found = {n.name: j.result() for n, j in zip(nets, jobs)}
                out.mkdir(parents=True, exist_ok=True)
                file = f"{len(kept):03d}.png"
                cv2.imwrite(str(out / file), picture)
                kept.append(dict(picture=file, pose=pose, square=now, degrees={k: v and np.degrees(v[0]).round(2).tolist() for k, v in found.items()}, left={k: v and round(v[2], 2) for k, v in found.items()},
                                 points={n.name: s[0].round(2).tolist() for n, s in zip(nets, seen)}, off={n.name: s[1].round(2).tolist() for n, s in zip(nets, seen)}))
                (out / "kept.jsonl").write_text("".join(json.dumps(r) + "\n" for r in kept))
                note = f"kept {file}"
            elif key == ord("n"):
                pose, note = pose + 1, "new pose"
            elif key == ord("f"):
                frozen = None if frozen is not None else picture
            elif key == ord("l"):
                lines = not lines
            elif key == ord("r"):
                square = list(start)
                last.clear()
            elif key == ord("q") or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                break
    if kept:
        print(f"{len(kept)} pictures in {out}")
        spread(kept)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="*", default=["runs/first_S", "runs/first_M"])
    p.add_argument("--camera", type=int)
    p.add_argument("--photo")
    a = p.parse_args()
    main(a.runs, a.camera, a.photo)
