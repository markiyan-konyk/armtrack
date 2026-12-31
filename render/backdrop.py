"""Flat backgrounds for the simple pictures: a table or floor and a wall, plain or with a pattern, seen by the same camera."""
import functools

import cv2
import numpy as np

import patterns
from armtrack import camera


@functools.lru_cache(300)
def cloth(kind, i, seed=0):
    rng = np.random.default_rng([i, seed])
    x, _ = patterns.draw(rng, (1.6, 1.6), kind)
    grain = cv2.resize(rng.normal(0, 1, (400, 400)).astype(np.float32), x.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    return (x * np.exp(rng.uniform(0, 0.6) * grain)[..., None]).astype(np.float16)


def behind(rng, a, n, kind="patterned", which=(0, 250), seed=0):
    """`a` needs crop, f, turn, eye. `kind`: plain, patterned (never Mark's rug) or rug. `which`: the numbers of the patterns to choose from."""
    (left, top, size), eye, wall = a["crop"], a["eye"], -rng.uniform(0.35, 2.5)
    v, u = (np.mgrid[:n, :n] + 0.5) * size / n
    ray = np.stack([(u + left - camera.WIDTH / 2) / a["f"], (v + top - camera.HEIGHT / 2) / a["f"], np.ones((n, n))], 2) @ a["turn"]
    down, back = ray[..., 2] < -1e-4, ray[..., 0] < -1e-4
    t1, t2 = np.where(down, -eye[2] / np.where(down, ray[..., 2], 1), 1e3), np.where(back, (wall - eye[0]) / np.where(back, ray[..., 0], 1), 1e3)
    x = np.zeros((n, n, 3), np.float32)
    lamp, reach = np.array([*rng.uniform(-1, 1, 2), rng.uniform(0.2, 1.8)]), rng.uniform(0.2, 4)
    for k, (t, on, (i, j)) in enumerate(((t1, t1 <= t2, (0, 1)), (t2, t2 < t1, (1, 2)))):
        spot = eye + ray * np.minimum(t, 20)[..., None]
        if kind == "plain" or (k and rng.random() < 0.7):
            look = np.broadcast_to(patterns.palette(rng, 1)[0], (n, n, 3))
        else:
            pattern = cloth("diamonds" if kind == "rug" and not k else None, int(rng.integers(*which)), seed)
            at = ((spot[..., [j, i]] + 0.8 + rng.uniform(-0.3, 0.3, 2)) * 1000 / patterns.MM).astype(np.float32)
            look = cv2.remap(pattern.astype(np.float32), at[..., 0], at[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        x = np.where(on[..., None], look / (1 + np.sum((spot - lamp) ** 2, 2) / reach)[..., None], x)
    return x.astype(np.float32)
