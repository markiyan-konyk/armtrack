"""The angle test: the same poses, each on its own desk like Mark's, seen from every direction on the front half of a sphere.
Only the direction changes. Everything else stands in the middle of its range, and no picture is thrown away."""
import numpy as np

from armtrack import camera

FIRST, POSES, STEP = 2_000_000, 40, 10  # number of the first picture, poses per direction, degrees between directions
GREY, MESS, FAR = 0.30, 0.40, 0.60  # the arm, its cables, metres from the shoulder: more only if the arm doesn't fit
MOODS = dict(lamps=1.0)  # two or three lamps: neither the easiest light nor the hardest
WEBCAM = dict(exposure=1.0, warm=0.0, green=0.0, soft=0.72, move=0.0, noise=0.0047, sharpen=0.9, curve=2.2, quality=74, contrast=1.25, colour=0.78, balance=0.63, blotches=0.0042, patch=2.1)


def tiles():
    """Pieces of about the same size: (around, up, half its width), in degrees. Up means the middle of a ring."""
    out = []
    for up in range(STEP // 2, 90, STEP):
        n = max(1, round(180 * np.cos(np.radians(up)) / STEP))
        out += [(-90 + (k + 0.5) * 180 / n, up, 90 / n) for k in range(n)]
    return out


TILES = tiles()


def which(i):
    """Picture number to (tile, pose)."""
    return divmod(i - FIRST, POSES)


def place(tile, whole, f, margin=12):
    around, up, _ = TILES[tile]
    a, u, far = np.radians(around), np.radians(up), FAR
    while True:
        eye = camera.SHOULDER + far * np.array([np.cos(u) * np.cos(a), np.cos(u) * np.sin(a), np.sin(u)])
        turn = camera.look(eye, (whole.min(0) + whole.max(0)) / 2)
        p = camera.project(whole, turn, eye, f)
        if ((whole - eye) @ turn.T)[:, 2].min() > 0.05 and np.ptp(p, 0).max() < 0.93 * camera.HEIGHT and (p > margin).all() and (p < [camera.WIDTH - margin, camera.HEIGHT - margin]).all():
            return eye, turn, dict(around=around, up=up, distance=far)
        far *= 1.03
