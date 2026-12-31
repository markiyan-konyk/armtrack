"""The places the arm stands in. Every function draws from `rng` and returns what it chose.

The arm looks along +x, so what is behind it (x < 0) is what the camera sees. The table, rug or floor it stands on is z = 0.
`home_desk` and `home_floor` are modelled after Mark's room. All the others know nothing about it."""
import glob

import bpy
import cv2
import numpy as np

import blend as b
import patterns


def screen(rng, h=432, w=768):
    """Something on a monitor: code, a web page, a landscape or a desktop with windows."""
    kind = rng.choice(["code", "page", "picture", "desktop"])
    x = np.zeros((h, w, 3), np.float32)
    if kind == "code":
        x[:] = rng.uniform(0.008, 0.03, 3)
        x[:, : int(w * rng.uniform(0.05, 0.2))] *= 1.8
        left, y, step = int(w * 0.22), 14, int(rng.integers(9, 16))
        while y < h - step:
            at = left + 18 * int(rng.integers(0, 5))
            for _ in range(rng.integers(0, 6)):
                long = int(rng.integers(12, 90))
                x[y : y + step // 2, at : min(at + long, w - 8)] = b.colour(rng, (0.35, 0.9), (0.1, 0.7))
                at += long + 7
            y += step
    elif kind == "page":
        x[:] = rng.uniform(0.75, 0.95)
        x[: h // 12] = b.colour(rng, (0.1, 0.9))
        for _ in range(rng.integers(3, 8)):
            u, v, pw, ph = rng.integers(20, w - 200), rng.integers(h // 10, h - 80), rng.integers(80, 320), rng.integers(40, 160)
            if rng.random() < 0.5:
                x[v : v + ph, u : u + pw] = b.colour(rng)
            else:
                for line in range(v, min(v + ph, h - 6), 11):
                    x[line : line + 4, u : u + int(pw * rng.uniform(0.5, 1))] = 0.25
    else:  # a landscape: sky, then hills that get darker towards us
        t = np.linspace(0, 1, h)[:, None, None]
        x[:] = (1 - t) * b.colour(rng, (0.3, 0.9), (0.1, 0.6)) + t * b.colour(rng, (0.6, 1), (0, 0.4))
        hill, count = b.colour(rng, (0.15, 0.6), (0.1, 0.6)), rng.integers(2, 6)
        for k in range(count):
            edge = h * (0.35 + 0.5 * k / count) + sum(rng.uniform(4, 40) * np.sin(np.arange(w) * rng.uniform(0.003, 0.03) + rng.uniform(0, 6)) for _ in range(4))
            x[np.arange(h)[:, None] > edge] = hill * (1 - 0.8 * k / count) * rng.uniform(0.85, 1.1, 3)
        x *= 1 + 0.12 * cv2.resize(rng.normal(0, 1, (h // 4, w // 4)).astype(np.float32), (w, h))[..., None]
        x = x.clip(0, 1)
        if kind == "desktop":
            for _ in range(rng.integers(1, 4)):
                u, v = rng.integers(0, w - 180), rng.integers(0, h - 120)
                x[v : v + rng.integers(60, 180), u : u + rng.integers(90, 260)] = rng.choice([0.03, 0.9])
    return x, kind


# ---- materials

def paint_of(rng):
    """The colour of an ordinary thing: often black, white or grey, sometimes loud."""
    r = rng.random()
    if r < 0.5:
        return np.exp(rng.uniform(np.log(0.01), np.log(0.8))) * rng.uniform([1, 0.95, 0.88], 1)
    return b.colour(rng, (0.03, 0.7), (0.1, 0.5)) if r < 0.8 else b.colour(rng)


def printed(rng, rough=0.5):
    """Packaging, covers, posters: a page, a picture or a pattern on the whole thing."""
    look = b.picture(screen(rng, 216, 384)[0] if rng.random() < 0.6 else patterns.draw(rng, (0.5, 0.7))[0], rough=rough)
    where, = b.nodes(look, "TexCoord")
    b.link(look, where, "Generated", b.pixels_of(look), "Vector")
    return look


def black_brown(rng):
    """Black-brown foil with a fine grain, as on Mark's table."""
    tone = rng.uniform(0.7, 1.6)
    return b.grain(b.material(rough=rng.uniform(0.28, 0.45)), np.array([0.009, 0.007, 0.006]) * tone, np.array([0.017, 0.0132, 0.0105]) * tone,
                   (rng.uniform(1, 3), rng.uniform(40, 90), 1), turn=rng.uniform(-0.05, 0.05))


def table_look(rng):
    kind = str(rng.choice(["white", "black", "oak", "walnut", "pine", "plain", "patterned"], p=[0.2, 0.17, 0.15, 0.1, 0.1, 0.08, 0.2]))
    rough = rng.uniform(0.25, 0.6)
    if kind == "white":
        look = b.bumpy(b.material(rng.uniform(0.68, 0.86) * np.array([1, 0.99, 0.97]), rough), 900, 0.05)
    elif kind == "black":
        look = b.grain(b.material(rough=rough), [0.008] * 3, [0.022, 0.02, 0.019], (rng.uniform(0.6, 2), 30, 1), turn=rng.uniform(0, 0.1))
    elif kind == "plain":
        look = b.bumpy(b.material(b.colour(rng, (0.05, 0.8), (0, 0.6)), rough), 700, 0.05)
    elif kind == "patterned":  # a tablecloth, printed foil, tiles or stone
        x, name = patterns.draw(rng, (1.0, 2.0))
        kind = f"patterned: {name}"
        look = b.woven(x, (1.0, 2.0), rng.uniform(0.0008, 0.002), rng.uniform(0, 0.3), 0.0003) if rng.random() < 0.5 else b.flat_print(x, (1.0, 2.0), rough)
    else:
        dark, light = dict(oak=((0.36, 0.22, 0.11), (0.58, 0.40, 0.23)), walnut=((0.06, 0.028, 0.013), (0.19, 0.10, 0.05)), pine=((0.50, 0.29, 0.12), (0.74, 0.52, 0.28)))[kind]
        look = b.planks(rng.choice([0.04, 0.09, 3]), rng.uniform(0.4, 1.5), np.array(dark) * rng.uniform(0.6, 1), np.array(light) * rng.uniform(0.8, 1.1), 0, rough, np.pi / 2, rng.uniform(0.5, 1.5))
    return b.smudged(look, rng.uniform(0, 0.12)), kind


def floor_look(rng):
    kind = str(rng.choice(["boards", "carpet", "tiles", "patterned"], p=[0.45, 0.15, 0.1, 0.3]))
    if kind == "boards":
        light = np.array([[0.40, 0.21, 0.08], [0.58, 0.40, 0.23], [0.19, 0.10, 0.05], [0.6, 0.52, 0.42], [0.3, 0.28, 0.26]][rng.integers(0, 5)]) * rng.uniform(0.7, 1.2)
        return b.planks(rng.uniform(0.05, 0.2), rng.uniform(0.3, 1.8), light * rng.uniform(0.45, 0.8), light, rng.uniform(0.0003, 0.0015), rng.uniform(0.15, 0.55), rng.uniform(0, 3.2), rng.uniform(0.5, 1.5)), kind
    if kind == "carpet":
        return b.bumpy(b.material(b.colour(rng, (0.08, 0.6), (0, 0.35)), 0.95, shine=0.1), 700, 0.9, 0.003), kind
    if kind == "patterned":
        size = (3.0, 3.0)
        x, name = patterns.draw(rng, size)
        return (b.woven(x, size, rng.uniform(0.003, 0.007), rng.uniform(0.1, 0.8)) if rng.random() < 0.5 else b.flat_print(x, size, rng.uniform(0.15, 0.6))), f"patterned: {name}"
    return b.planks(rng.uniform(0.1, 0.45), rng.uniform(0.1, 0.6), np.full(3, 0.35), rng.uniform(0.4, 0.8) * np.ones(3), 0.003, rng.uniform(0.1, 0.5), rng.uniform(0, 3.2), 4), kind


def flat_thing(rng, size, high, soft, kind=None, angle=None, pile=None):
    """A desk mat or a rug under the arm: the arm still stands at z = 0, so everything else is lowered by `high`."""
    if kind or rng.random() < 0.7:
        x, kind = patterns.draw(rng, size, kind)
        thread, mottled = pile or (rng.uniform(0.002, 0.006), rng.uniform(0.1, 0.95))
        look = b.woven(x, size, thread, mottled, thread * rng.uniform(0.2, 0.6), rng.uniform(0.6, 1.6)) if soft else b.flat_print(x, size, rng.uniform(0.4, 0.8))
    else:
        kind, look = "plain", b.bumpy(b.material(b.colour(rng, (0.01, 0.6), (0, 0.5)), 0.95 if soft else 0.55, shine=0.2), 900, 0.8 if soft else 0.15, 0.002 if soft else 0.0004)
    x, y = rng.uniform(-0.1, 0.1) * size[0] / 0.4, rng.uniform(-0.15, 0.15) * size[1] / 0.8
    b.box((*size, high), (x, y, -high / 2), look, rng.normal(0, 0.12) if angle is None else angle, round_=high * 0.3)
    return kind


# ---- things

def monitor(rng, at, angle, top):
    wide = rng.uniform(0.48, 0.72)
    tall = wide * 9 / 16
    pixels, kind = screen(rng)
    frame = b.material([0.012] * 3 if rng.random() < 0.8 else [0.6] * 3, 0.4)
    middle = top + rng.uniform(0.08, 0.16) + tall / 2
    b.box((0.03, wide + 0.02, tall + 0.03), (0, 0, middle), frame, angle, at, round_=0.004)
    b.panel(wide, tall, (0.0156, 0, middle), b.picture(pixels, glow=float(np.exp(rng.uniform(-1.2, 1.1))), rough=0.35), angle, at)
    b.box((0.02, 0.06, middle - top), (-0.03, 0, (middle + top) / 2), frame, angle, at)
    b.box((0.17, 0.24, 0.012), (0, 0, top + 0.006), frame, angle, at, round_=0.004)
    return kind


def laptop(rng, at, angle, top):
    body = b.material([rng.choice([0.02, 0.4, 0.6])] * 3, 0.35, rng.choice([0, 0.9]))
    open_ = np.radians(rng.uniform(95, 125))
    b.box((0.22, 0.32, 0.013), (0.11, 0, top + 0.008), body, angle, at, round_=0.004)
    b.box((0.10, 0.28, 0.001), (0.075, 0, top + 0.0147), b.material([0.015] * 3, 0.6), angle, at)
    b.box((0.06, 0.10, 0.0006), (0.17, 0, top + 0.0147), b.material([0.3] * 3, 0.3), angle, at)
    lean = np.array([[np.sin(open_), 0, np.cos(open_)], [0, 1, 0], [-np.cos(open_), 0, np.sin(open_)]])
    turn = b.about_z(angle) @ lean
    foot = np.array(at) + b.about_z(angle) @ np.array([0, 0, top + 0.012])
    lid = b.box((0.006, 0.32, 0.21), (0, 0, 0), body, round_=0.002)
    show = b.panel(0.30, 0.19, (0, 0, 0), b.picture(screen(rng)[0], glow=float(np.exp(rng.uniform(-1.5, 0.8))), rough=0.2))
    lid.matrix_world, show.matrix_world = b.pose(turn, foot + turn @ np.array([0, 0, 0.105])), b.pose(turn, foot + turn @ np.array([0.0034, 0, 0.105]))


def keyboard(rng, at, angle, top):
    body, keys = b.material([rng.choice([0.015, 0.7])] * 3, 0.5), b.material([rng.choice([0.02, 0.03, 0.75])] * 3, 0.55)
    b.box((0.135, 0.40, 0.014), (0, 0, top + 0.007), body, angle, at, round_=0.003)
    corners, faces = [], []
    for row in range(6):
        for key in range(20):
            x, y = (row - 2.5) * 0.0195, (key - 9.5) * 0.0195
            i = len(corners)
            corners += [(x + a * 0.008, y + c * 0.008, z) for z in (top + 0.013, top + 0.021) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            faces += [(i + 4, i + 5, i + 6, i + 7), (i, i + 1, i + 5, i + 4), (i + 1, i + 2, i + 6, i + 5), (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7)]
    b.solid("keys", corners, faces, keys, b.pose(b.about_z(angle), at))


def pen_holder(rng, x, y, top):
    wire = b.material([rng.choice([0.02, 0.5])] * 3, 0.35, 0.8)
    a, rows, r, high = np.linspace(0, 2 * np.pi, 56, endpoint=False), 24, 0.04, 0.10
    corners = [(r * np.cos(t + k * 0.056), r * np.sin(t + k * 0.056), high * k / rows) for k in range(rows + 1) for t in a]
    faces = [(k * 56 + i, k * 56 + (i + 1) % 56, (k + 1) * 56 + (i + 1) % 56, (k + 1) * 56 + i) for k in range(rows) for i in range(56)]
    net = b.solid("net", corners, faces, wire, b.pose(np.eye(3), (x, y, top)))
    net.modifiers.new("net", "WIREFRAME").thickness = 0.0012
    b.cylinder(r, 0.003, (x, y, top + 0.0015), wire)
    pens = []
    for _ in range(rng.integers(2, 9)):
        foot, tip = rng.uniform(-0.02, 0.02, 2), rng.uniform(-0.035, 0.035, 2)
        path = [(x + foot[0], y + foot[1], top + 0.004), (x + (foot[0] + tip[0]) / 2, y + (foot[1] + tip[1]) / 2, top + 0.075), (x + tip[0], y + tip[1], top + rng.uniform(0.13, 0.17))]
        pens.append(b.tube([path], rng.uniform(0.003, 0.0055), b.material(paint_of(rng), 0.3)))
    for z in (0.002, high):
        t = np.linspace(0, 2 * np.pi, 20)
        pens.append(b.tube([np.stack([x + 1.02 * r * np.cos(t), y + 1.02 * r * np.sin(t), np.full(20, top + z)], 1)], 0.002, wire))
    for p in pens:
        p.name = "pen"  # not one of the arm's own cables


def mouse(rng, x, y, top, angle):
    b.ball((0.115, 0.062, 0.066), (0, 0, top), b.material(paint_of(rng), rng.uniform(0.2, 0.6)), angle, (x, y, 0), low=0.0)


def lamp_stand(rng, x, y, top):
    look = b.material([rng.choice([0.012, 0.012, 0.6])] * 3, 0.45)
    b.cylinder(0.075, 0.018, (x, y, top + 0.009), look)
    b.cylinder(0.007, 0.4, (x, y, top + 0.21), look)


def crumbs(rng, top, count, far=0.45, on=lambda x, y: True):
    """Dust, crumbs, bits of plastic."""
    pale, dark = b.material([0.16, 0.145, 0.12], 0.9), b.material([0.04] * 3, 0.9)
    heaps = np.stack([rng.uniform(-0.3, far, 4), rng.uniform(-far, far, 4)], 1)
    for _ in range(count):
        x, y = heaps[rng.integers(0, 4)] + rng.normal(0, 0.07, 2) if rng.random() < 0.7 else (rng.uniform(-0.3, far), rng.uniform(-far, far))
        size = np.exp(rng.uniform(np.log(0.0003), np.log(0.0011)))
        if on(x, y):
            b.box(size * rng.uniform(0.5, 1.5, 3), (x, y, top + size / 2), pale if rng.random() < 0.7 else dark, rng.uniform(0, 3))


def drawers(rng, x, y, angle, floor, look=None):
    """A chest of drawers with cut-out handles."""
    wide, deep, rows, high = rng.uniform(0.35, 0.9), 0.45, int(rng.integers(2, 5)), rng.uniform(0.16, 0.3)
    look, black, at = look or b.material(paint_of(rng), 0.35), b.material([0.004] * 3, 0.9), (x, y, 0)
    b.box((deep, wide, rows * high + 0.04), (-deep / 2, 0, floor + (rows * high + 0.04) / 2 + 0.01), look, angle, at)
    for k in range(rows):
        z = floor + 0.03 + high * (k + 0.5)
        b.box((0.002, wide - 0.01, high), (0.001, 0, z), black, angle, at)
        b.box((0.016, wide - 0.012, high - 0.005), (0.008, 0, z), look, angle, at, round_=0.0015)
        b.box((0.018, 0.11, 0.022), (0.0085, 0, z + high / 2 - 0.013), black, angle, at, round_=0.006)


def bed(rng, x, y, angle, floor, cloth=None):
    wide, high, at = rng.uniform(1.2, 1.9), rng.uniform(0.25, 0.4), (x, y, 0)
    if cloth is None:
        size = (2.0, 2.0)
        cloth = b.woven(patterns.draw(rng, size)[0], size, 0.0015, 0.15, 0.0005) if rng.random() < 0.5 else b.material(paint_of(rng), 0.9, shine=0.2)
    folds = b.box((1.4, wide, 0.24), (-0.7, 0, floor + high + 0.12), cloth, angle, at, round_=0.05)
    fine = folds.modifiers.new("fine", "SUBSURF")
    fine.subdivision_type, fine.levels, fine.render_levels = "SIMPLE", 5, 5
    waves = bpy.data.textures.get("folds") or bpy.data.textures.new("folds", "CLOUDS")
    waves.noise_scale = 0.12
    push = folds.modifiers.new("folds", "DISPLACE")
    push.texture, push.strength, push.texture_coords = waves, 0.05, "GLOBAL"
    leg = b.material([rng.choice([0.01, 0.3])] * 3, 0.4)
    b.box((1.3, wide - 0.1, 0.04), (-0.72, 0, floor + high - 0.02), leg, angle, at)
    for side in (-1, 1):
        b.box((0.04, 0.04, high), (-0.12, side * (wide / 2 - 0.12), floor + high / 2), leg, angle, at)


def chair(rng, x, y, floor, look=None):
    """The foot of an office chair: five arms with wheels."""
    look = look or b.material(paint_of(rng), 0.4)
    tyre, hub, start = b.material([0.012] * 3, 0.6), b.material([0.12] * 3, 0.5), rng.uniform(0, 6.3)
    b.cylinder(0.03, 0.35, (x, y, floor + 0.25), look)
    for k in range(5):
        a = start + k * 2 * np.pi / 5
        b.box((0.29, 0.045, 0.03), (0.15, 0, floor + 0.085), look, a, (x, y, 0), round_=0.012)
        spot, roll = np.array([x + 0.29 * np.cos(a), y + 0.29 * np.sin(a), floor + 0.027]), rng.uniform(0, 3.1)
        for side in (-0.016, 0.016):
            away = b.about_z(roll) @ np.array([side, 0, 0])
            b.lying(0.027, 0.014, spot + away, tyre, roll)
            b.lying(0.020, 0.0155, spot + away, hub, roll)
    b.box((0.45, 0.48, 0.08), (x, y, floor + 0.46), look, start, round_=0.03)


def slipper(rng, x, y, floor, look=None):
    look, a = look or b.bumpy(b.material(paint_of(rng), 0.95), 300, 0.5, 0.002), rng.uniform(0, 6.3)
    b.box((0.26, 0.095, 0.018), (0, 0, floor + 0.009), look, a, (x, y, 0), round_=0.008)
    b.ball((0.17, 0.10, 0.11), (0.045, 0, floor + 0.012), look, a, (x, y, 0), low=0.0)


def loose_wire(rng, x, y, top):
    p, r = np.array([x, y]) + np.cumsum(rng.normal(0, 0.09, (9, 2)), 0), rng.uniform(0.0015, 0.003)
    p = [q for q in p if not (abs(q[0] + 0.05) < 0.13 and abs(q[1]) < 0.12)]
    if len(p) > 3:
        b.tube([[(*q, top + r) for q in p]], r, b.material(paint_of(rng), 0.5)).name = "lead"


def supply(rng, x, y, top, angle):
    """A computer's power supply: grey metal, a grille, and a bundle of coloured wires with plugs."""
    case, black = b.material([rng.uniform(0.15, 0.45)] * 3, rng.uniform(0.25, 0.45), 0.8), b.material([0.01] * 3, 0.5)
    b.box((0.14, 0.15, 0.086), (0, 0, top + 0.043), case, angle, (x, y, 0), 0.002)
    holes = np.full((86, 150, 3), 0.3, np.float32)
    for v in range(8, 80, 7):
        for u in range(8 + v % 2 * 3, 144, 7):
            cv2.circle(holes, (u, v), 2, [0.01] * 3, -1)
    b.panel(0.145, 0.082, (0.0705, 0, top + 0.043), b.picture(holes, rough=0.4, true_colours=True), angle, (x, y, 0))
    if rng.random() < 0.6:
        b.box((0.14, 0.12, 0.0004), (0.01, 0, top + 0.0865), printed(rng, 0.8), angle + rng.normal(0, 0.2), (x, y, 0))
    way, start = b.about_z(angle + rng.normal(0, 0.5))[:2, :2] @ [1, 0], np.array([x, y]) + b.about_z(angle)[:2, :2] @ [0.07, 0.05]
    shades = [(0.5, 0.01, 0.01), (0.012, 0.012, 0.012), (0.7, 0.45, 0.02), (0.7, 0.7, 0.68), (0.02, 0.25, 0.04)]
    for k in range(rng.integers(2, 5)):  # bundles
        path, turn = [start], way + rng.normal(0, 0.5, 2)
        for _ in range(rng.integers(3, 7)):
            turn = turn / np.linalg.norm(turn) + rng.normal(0, 0.45, 2)
            path.append(path[-1] + turn / np.linalg.norm(turn) * 0.045)
        if any(-0.17 < p[0] < 0.25 and abs(p[1]) < 0.13 for p in path):
            continue  # not over the arm
        for shade in [shades[i] for i in rng.integers(0, 5, rng.integers(3, 7))]:
            off = rng.normal(0, 0.0035, (len(path), 2))
            b.tube([[(*(p + o), top + 0.0015 + 0.03 * np.exp(-3 * i) + abs(o[0])) for i, (p, o) in enumerate(zip(path, off))]], 0.0011, b.material(shade, 0.45)).name = "lead"
        b.box((0.022, 0.012, 0.009), (0, 0, top + 0.0045), black if rng.random() < 0.6 else b.material([0.7] * 3, 0.5), float(np.arctan2(turn[1], turn[0])), (*path[-1], 0), 0.001)


def clutter(rng, top, count, near=0.17, far=0.6, on=lambda x, y: True):
    """Everyday things lying around, never on the arm or between it and the camera at close range, and only where `on` says there is a table."""
    names = []
    low = ["phone", "tape", "tool", "mouse", "wire", "wire", "paper", "paper", "pen", "cube"]
    for _ in range(count):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(near, far)
        x, y = r * np.cos(a), r * np.sin(a)
        if -0.2 < x < 0.06 and abs(y) < 0.12 or not on(x, y):
            continue
        name = str(rng.choice(low if x > 0.05 else low + ["mug", "books", "box", "bottle", "pens", "lamp", "supply", "supply"]))
        look, turn, spot = b.material(paint_of(rng), rng.uniform(0.15, 0.8)), rng.uniform(0, 3.1), (x, y, 0)
        if name == "mug":
            b.cylinder(0.04, 0.095, (x, y, top + 0.0475), look)
            b.cylinder(0.036, 0.001, (x, y, top + 0.0952), b.material([0.02, 0.01, 0.005], 0.1))
            t = np.linspace(-1.5, 1.5, 9)
            b.tube([np.stack([x + (0.038 + 0.028 * np.cos(t)) * np.cos(turn), y + (0.038 + 0.028 * np.cos(t)) * np.sin(turn), top + 0.05 + 0.03 * np.sin(t)], 1)], 0.005, look).name = "handle"
        elif name == "bottle":
            b.cylinder(0.034, 0.17, (x, y, top + 0.085), look)
            b.cylinder(0.0345, rng.uniform(0.05, 0.1), (x, y, top + 0.09), printed(rng))
            b.ball((0.068, 0.068, 0.06), (x, y, top + 0.17), look, low=0.0)
            b.cylinder(0.014, 0.03, (x, y, top + 0.21), b.material(paint_of(rng), 0.4))
        elif name == "books":
            z = top
            for _ in range(rng.integers(1, 5)):
                high = rng.uniform(0.012, 0.04)
                size, a = (rng.uniform(0.13, 0.2), rng.uniform(0.19, 0.26)), turn + rng.normal(0, 0.15)
                b.box((*size, high), (0, 0, z + high / 2), printed(rng), a, spot, round_=0.001)
                b.box((size[0] - 0.004, size[1] + 0.0008, high - 0.005), (0.004, 0, z + high / 2), b.material((0.7, 0.66, 0.55), 0.9), a, spot)
                z += high
        elif name == "box":
            size = rng.uniform(0.05, 0.2, 3)
            b.box(size, (0, 0, top + size[2] / 2), b.material((0.42, 0.27, 0.15), 0.8) if rng.random() < 0.15 else printed(rng), turn, spot, 0.002)
        elif name == "supply":
            if x > -0.24 and abs(y) < 0.24 or "supply" in names:  # too close, or one already
                continue
            supply(rng, x, y, top, turn)
        elif name == "phone":
            b.box((0.075, 0.155, 0.009), (0, 0, top + 0.0045), b.material([0.01] * 3, 0.1), turn, spot, 0.003)
        elif name == "cube":
            b.box((0.015,) * 3, (0, 0, top + 0.0075), look, turn, spot, 0.0008)
        elif name == "tape":
            b.cylinder(0.035, 0.018, (x, y, top + 0.009), look)
            b.cylinder(0.022, 0.0184, (x, y, top + 0.009), b.material((0.45, 0.3, 0.17), 0.8))
        elif name == "paper":
            b.box((0.297, 0.21, 0.0004), (0, 0, top + 0.0002 + rng.uniform(0, 0.0004)), printed(rng, 0.8) if rng.random() < 0.7 else b.material([0.8] * 3, 0.8), turn, spot)
        elif name == "pen":
            b.lying(0.0045, 0.14, (x, y, top + 0.0045), look, turn)
        elif name == "mouse":
            mouse(rng, x, y, top, turn)
        elif name == "wire":
            for _ in range(rng.choice([1, 1, 2, 5])):
                loose_wire(rng, x + rng.normal(0, 0.01), y + rng.normal(0, 0.01), top)
        elif name == "pens":
            pen_holder(rng, x, y, top)
        elif name == "lamp":
            lamp_stand(rng, x, y, top)
        else:  # a screwdriver
            b.lying(0.011, 0.09, (x, y, top + 0.011), look, turn)
            b.lying(0.003, 0.2, (x, y, top + 0.011), b.material([0.5] * 3, 0.3, 1.0), turn)
        names.append(name)
    return names


def furniture(rng, floor, count, looks=None):
    """Drawers, a bed, a chair, slippers: always behind the arm, 45 cm away or more."""
    names, looks = [], looks or {}
    for name in rng.choice(["drawers", "bed", "chair", "slipper", "leg", "wire"], count, p=[0.28, 0.2, 0.08, 0.14, 0.15, 0.15]):
        a, r = rng.uniform(np.pi / 2, 3 * np.pi / 2), rng.uniform(0.45, 1.5)
        x, y = r * np.cos(a), r * np.sin(a)
        if name == "drawers":
            drawers(rng, x - 0.15, y, rng.normal(0, 0.3), floor, looks.get("drawers"))
        elif name == "bed":
            bed(rng, x - 0.3, y, rng.normal(0, 0.3), floor, looks.get("bed"))
        elif name == "chair":
            chair(rng, x - 0.15, y + 0.3 * np.sign(y), floor, looks.get("chair"))
        elif name == "slipper":
            slipper(rng, x, y, floor, looks.get("slipper"))
        elif name == "wire":
            loose_wire(rng, x, y, floor)
        else:
            b.box((0.045, 0.045, 0.7), (x, y, floor + 0.35), b.material(paint_of(rng), 0.5), rng.uniform(0, 1.5))
        names.append(str(name))
    return names


# ---- walls and light

MOODS = dict(room=0.27, ceiling=0.13, lamp=0.15, lamps=0.13, dim=0.08, both=0.12, sun=0.12)


def walls_and_light(rng, floor, paint=None, paper=None):
    """Four walls, a ceiling, a window, a ceiling lamp and maybe a lamp close by. Returns what is on.

    `mood`: "room" (window, often a ceiling lamp too), "ceiling", "lamp" (one lamp close by, the rest nearly dark), "lamps" (two or three),
    "dim" (weak daylight only), "both" (weak daylight and lamps) or "sun" (a hard beam through the window). Lamps stand in any direction.
    Only in the second round (more.py): "harsh" (a small strong lamp straight at the arm), "desk_lamp" (a real one, shining on the table), "night" (one weak glow),
    "blinds" (sun through slats), "strip" (a long thin light), "behind" (the lamp is behind the arm), "colours" (lamps of different colours).
    `paper`: pixels for the wall behind, 2.4 m wide, and their name."""
    given = paper
    turn = rng.normal(0, 0.35)
    mood = str(rng.choice(list(MOODS), p=list(MOODS.values())))
    back, front, side = -rng.uniform(0.35, 2.8), rng.uniform(1.8, 3.5), rng.uniform(1.2, 2.6)
    shift, high = rng.uniform(-0.7, 0.7), rng.uniform(2.3, 2.7)
    paper = None
    if paint is None:
        paint = rng.uniform(0.6, 0.85) * np.array([1, rng.uniform(0.95, 1), rng.uniform(0.85, 1)]) if rng.random() < 0.6 else b.colour(rng, (0.03, 0.7), (0.05, 0.75))
        paper = rng.random() < 0.15
    wall = b.bumpy(b.material(paint, rng.uniform(0.5, 0.9), shine=0.3), rng.uniform(150, 500), rng.uniform(0.05, 0.4), 0.0006)
    behind = wall
    if paper or given:
        x, paper = given or patterns.draw(rng, (2.4, 2.4))
        behind = b.picture(x, rough=0.8, true_colours=True)
        where, fit, swap, again = b.nodes(behind, "TexCoord", "Mapping", "SeparateXYZ", "CombineXYZ")
        fit.inputs["Scale"].default_value = (1 / 2.4,) * 3
        b.link(behind, where, "Object", swap, 0)
        b.link(behind, swap, "Y", again, "X")
        b.link(behind, swap, "Z", again, "Y")
        b.link(behind, again, "Vector", fit, "Vector")
        b.link(behind, fit, "Vector", b.pixels_of(behind), "Vector")
    white = b.material((0.8, 0.8, 0.78), 0.9, shine=0.2)
    mid, wide, deep = floor + high / 2, 2 * side, front - back
    b.box((0.1, wide, high), (back - 0.05, shift, mid), behind, turn)
    b.box((0.1, wide, high), (front + 0.05, shift, mid), wall, turn)
    b.box((deep, 0.1, high), ((back + front) / 2, shift - side - 0.05, mid), wall, turn)
    b.box((deep, 0.1, high), ((back + front) / 2, shift + side + 0.05, mid), wall, turn)
    b.box((deep, wide, 0.1), ((back + front) / 2, shift, floor + high + 0.05), white, turn)
    b.box((0.015, wide, 0.09), (back + 0.0075, shift, floor + 0.045), white, turn)

    def at(x, y, z):
        return b.about_z(turn) @ np.array([x, y, z])
    lights = []

    def shine(name, spot, power, size, colour, toward=(0, 0, 0), kind="AREA"):
        """Switch a lamp on and write down where it stands, seen from the arm."""
        spot = np.array(spot, float)
        far = np.linalg.norm(spot)
        lamp = b.lamp(kind, spot, np.array(toward, float) + rng.normal(0, 0.12, 3) * [1, 1, 0], power, size, colour)
        lights.append(dict(name=name, around=float(np.degrees(np.arctan2(spot[1], spot[0]))), up=float(np.degrees(np.arcsin(spot[2] / far))), distance=float(far),
                           power=float(power), size=float(np.max(size)), colour=[float(c) for c in colour]))
        return lamp

    def somewhere(low_, high_, near, far):
        """Any direction around the arm, evenly, but inside the room."""
        for _ in range(200):
            a, u, r = rng.uniform(0, 2 * np.pi), np.arcsin(rng.uniform(*np.sin(np.radians((low_, high_))))), rng.uniform(near, far)
            spot = r * np.array([np.cos(a) * np.cos(u), np.sin(a) * np.cos(u), np.sin(u)])
            x, y = (b.about_z(-turn) @ spot)[:2]
            if back + 0.05 < x < front - 0.05 and abs(y - shift) < side - 0.05 and spot[2] < floor + high - 0.05:
                break
        return spot

    def tint():
        r = rng.random()
        return b.warmth(rng.uniform(2700, 3500) if r < 0.4 else rng.uniform(3500, 6800)) if r < 0.92 else 0.35 + 0.65 * b.colour(rng, (0.8, 1), (0.4, 1))  # now and then a coloured LED

    if mood in ("room", "dim", "both", "sun"):  # a window: from one side, from behind the arm (a dark shape) or from behind the camera
        power = np.exp(rng.uniform(np.log(25), np.log(260))) if mood == "room" else np.exp(rng.uniform(np.log(1.5), np.log(20)))
        colour = b.warmth(rng.uniform(5200, 7500)) * (1 if mood == "room" else np.array([rng.uniform(0.75, 1), rng.uniform(0.88, 1), 1]))
        size, z = (rng.uniform(0.7, 1.6), rng.uniform(0.9, 1.4)), floor + rng.uniform(1.3, 1.6)
        place = str(rng.choice(["left", "right", "behind", "front"], p=[0.3, 0.3, 0.2, 0.2]))
        beside = place in ("left", "right")
        x = rng.uniform(back + 0.5, front - 0.5) if beside else (back + 0.02 if place == "behind" else front - 0.02)
        y = shift + (side - 0.02) * (1 if place == "left" else -1) if beside else shift + rng.uniform(-0.6, 0.6)
        inside = at(x, y - np.sign(y - shift), z) if beside else at(x + (1 if place == "behind" else -1), y, z)
        shine("window " + place, at(x, y, z), power, size, colour, inside)
        glow = b.material((0, 0, 0))
        shade = glow.node_tree.nodes["Principled BSDF"]
        shade.inputs["Emission Color"].default_value, shade.inputs["Emission Strength"].default_value = (*map(float, colour), 1), float(power / 40)
        if beside:
            b.box((size[0], 0.01, size[1]), (x, y + np.sign(y - shift) * 0.012, z), glow, turn)
        else:
            b.box((0.01, size[0], size[1]), (x + (-0.012 if place == "behind" else 0.012), y, z), glow, turn)
        if mood == "sun":  # a hard, bright beam through it
            shine("sun", at(x, y, z + rng.uniform(-0.3, 0.6)) * 0.97, np.exp(rng.uniform(np.log(60), np.log(400))), 0.02, b.warmth(rng.uniform(3200, 6000)))
    if mood == "ceiling" or mood == "room" and rng.random() < 0.55:
        spot = at(rng.uniform(max(back + 0.2, -1.4), min(front - 0.2, 2.0)), shift + rng.uniform(-0.8, 0.8) * side, floor + high - 0.04)
        shine("ceiling", spot, np.exp(rng.uniform(np.log(12), np.log(90))), rng.uniform(0.05, 0.6), tint(), spot * [1, 1, 0] + [0, 0, floor])
    if mood in HARD:
        HARD[mood](rng, shine, somewhere, tint)
    for _ in range(dict(lamp=1, lamps=rng.integers(2, 4), both=rng.integers(1, 3), **dict.fromkeys(HARD, 0)).get(mood, int(rng.random() < 0.2))):
        spot = somewhere(8, 85, 0.45, 1.7)
        shine("lamp", spot, np.exp(rng.uniform(np.log(8), np.log(45))) * (spot @ spot), np.exp(rng.uniform(np.log(0.02), np.log(0.5))), tint())
    bright = [k["power"] / k["distance"] ** 2 / (1 + 3 * k["size"] ** 2) for k in lights]
    main = lights[int(np.argmax(bright))]
    lights = dict(mood=mood, main=dict(name=main["name"], around=main["around"], up=main["up"], size=main["size"]), all=lights)
    for _ in range(rng.integers(0, 4)):  # pictures and shelves on the wall behind
        y, z = shift + rng.uniform(-side, side) * 0.8, floor + rng.uniform(1.0, 2.0)
        if rng.random() < 0.7:
            w, h = rng.uniform(0.25, 0.8, 2)
            b.box((0.02, w + 0.04, h + 0.04), (back + 0.011, y, z), b.material(rng.choice([0.02, 0.7]) * np.ones(3), 0.5), turn)
            b.panel(w, h, (back + 0.0225, y, z), b.picture(screen(rng)[0] if rng.random() < 0.5 else patterns.draw(rng, (h, w))[0], rough=0.6), turn)
        else:
            b.box((0.24, 0.9, 0.025), (back + 0.12, y, z), b.material(rng.choice([(0.7, 0.7, 0.68), (0.3, 0.17, 0.08)]), 0.5), turn)
            for k in range(rng.integers(2, 8)):
                size = rng.uniform(0.04, 0.2, 3)
                b.box(size, (back + 0.13, y - 0.4 + 0.1 * k, z + 0.0125 + size[2] / 2), printed(rng) if rng.random() < 0.4 else b.material(paint_of(rng), 0.6), turn)
    world(None, rng, 0.02 if mood == "room" else np.exp(rng.uniform(np.log(0.002), np.log(0.06))) * (0.15 if mood == "night" else 1))
    return dict(paint=[float(c) for c in paint], paper=paper or None, wall_behind=float(-back), turn=float(turn), lights=lights)


# ---- the hard light of the second round

eye = np.array([1.0, 0, 0])  # where the camera stands in this picture


def harsh(rng, shine, somewhere, tint):
    spot = somewhere(4, 85, 0.3, 1.0)
    shine("harsh", spot, np.exp(rng.uniform(np.log(25), np.log(160))) * (spot @ spot), rng.uniform(0.006, 0.04), tint(), (0, 0, 0.14))


def desk_lamp(rng, shine, somewhere, tint):
    """Foot, pole and shade stand beside or behind the arm. The light falls on the table, the arm is in it or at its edge."""
    from more import free
    for _ in range(60):
        a, r = rng.uniform(np.radians(65), np.radians(295)), rng.uniform(0.2, 0.42)
        foot, high = r * np.array([np.cos(a), np.sin(a)]), rng.uniform(0.28, 0.55)
        head = foot * rng.uniform(0.5, 0.95)
        if free(*foot, 0.02, 0, high) and free(*head, 0.08, high - 0.09, high + 0.05):
            break
    else:
        return harsh(rng, shine, somewhere, tint)
    aim, look = rng.normal(0, 0.13, 2), b.material(paint_of(rng), 0.4, rng.choice([0, 0.8]))
    top, target = np.array([*head, high]), np.array([*aim, 0.0])
    b.cylinder(0.07, 0.016, (*foot, 0.008), look)
    b.tube([[(*foot, 0.01), (*foot, high * 0.7), (*(foot * 0.7 + head * 0.3), high + 0.05), (*head, high + 0.03)]], 0.005, look).name = "handle"
    z = (top - target) / np.linalg.norm(top - target)
    x = np.cross([0, 1.0, 0], z)
    x /= np.linalg.norm(x)
    turn, n = np.stack([x, np.cross(z, x), z], 1), 40
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = [np.stack([w * np.cos(t), w * np.sin(t), np.full(n, h)], 1) for w, h in ((0.066, -0.055), (0.05, 0.0), (0.022, 0.035), (0.0215, 0.034), (0.049, -0.001), (0.0645, -0.0545))]
    b.solid("shade", np.concatenate(rings), [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(5) for i in range(n)], look, b.pose(turn, top), smooth=True)
    colour = tint()
    glow = b.material((0, 0, 0))
    shade = glow.node_tree.nodes["Principled BSDF"]
    shade.inputs["Emission Color"].default_value, shade.inputs["Emission Strength"].default_value = (*map(float, colour), 1), float(rng.uniform(5, 40))
    b.ball((0.05, 0.05, 0.05), top - 0.012 * z, glow)
    lamp = shine("desk_lamp", top - 0.045 * z, np.exp(rng.uniform(np.log(4), np.log(40))), rng.uniform(0.01, 0.03), colour, target, "SPOT")
    lamp.data.spot_size, lamp.data.spot_blend = np.radians(rng.uniform(75, 130)), rng.uniform(0.1, 0.6)


def night(rng, shine, somewhere, tint):
    """The glow of a screen or a small light in the next corner."""
    screen_ = rng.random() < 0.6
    shine("glow", somewhere(5, 60, 0.4, 1.3), np.exp(rng.uniform(np.log(0.15), np.log(2))), (0.5, 0.3) if screen_ else rng.uniform(0.03, 0.2),
          b.warmth(7500) * rng.uniform(0.5, 1, 3) if screen_ else tint(), (0, 0, 0.1))


def blinds(rng, shine, somewhere, tint):
    """Sun through slats. The slats only throw shadows: the camera doesn't see them and nothing is behind them."""
    spot = somewhere(15, 65, 1.0, 2.2)
    shine("blinds", spot, np.exp(rng.uniform(np.log(60), np.log(400))) * (spot @ spot), rng.uniform(0.006, 0.02), b.warmth(rng.uniform(3000, 6000)), (0, 0, 0.12))
    z = spot / np.linalg.norm(spot)
    x = np.cross([0, 0, 1.0], z)
    x /= np.linalg.norm(x)
    tilt = rng.normal(0, 0.1) + (np.pi / 2 if rng.random() < 0.2 else 0)
    c, s = np.cos(tilt), np.sin(tilt)
    turn = np.stack([x, np.cross(z, x), z], 1) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    step, look = rng.uniform(0.018, 0.05), b.material([0.5] * 3, 0.9)
    wide = step * rng.uniform(0.35, 0.65)
    for k in np.arange(-0.5, 0.5, step):
        slat = b.box((1.2, wide, 0.001), (0, 0, 0), look)
        slat.matrix_world = b.pose(turn, spot * 0.55 + turn @ [0, k, 0])
        slat.visible_camera, slat.visible_glossy, slat.hide_viewport = False, False, True


def strip(rng, shine, somewhere, tint):
    colour = 0.15 + 0.85 * b.colour(rng, (0.9, 1), (0.5, 1)) if rng.random() < 0.5 else tint()
    spot = somewhere(25, 85, 0.45, 1.3)
    shine("strip", spot, np.exp(rng.uniform(np.log(5), np.log(40))) * (spot @ spot), (rng.uniform(0.6, 1.5), 0.012), colour)


def behind(rng, shine, somewhere, tint):
    away = np.arctan2(eye[1], eye[0]) + np.pi
    for _ in range(100):
        spot = somewhere(4, 50, 0.4, 1.6)
        if abs((np.arctan2(spot[1], spot[0]) - away + np.pi) % (2 * np.pi) - np.pi) < 0.7:
            break
    shine("behind", spot, np.exp(rng.uniform(np.log(12), np.log(90))) * (spot @ spot), np.exp(rng.uniform(np.log(0.02), np.log(0.4))), tint(), (0, 0, 0.12))


def colours(rng, shine, somewhere, tint):
    for _ in range(rng.integers(2, 4)):
        spot = somewhere(8, 85, 0.4, 1.4)
        shine("coloured", spot, np.exp(rng.uniform(np.log(8), np.log(45))) * (spot @ spot), np.exp(rng.uniform(np.log(0.02), np.log(0.4))), 0.1 + 0.9 * b.colour(rng, (0.9, 1), (0.3, 1)))


HARD = dict(harsh=harsh, desk_lamp=desk_lamp, night=night, blinds=blinds, strip=strip, behind=behind, colours=colours)


def world(file, rng, strength):
    w = bpy.context.scene.world
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    out, back = n.new("ShaderNodeOutputWorld"), n.new("ShaderNodeBackground")
    l.new(back.outputs["Background"], out.inputs["Surface"])
    back.inputs["Strength"].default_value = float(strength)
    if file:
        where, turn, photo = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexEnvironment")
        photo.image = bpy.data.images.load(file, check_existing=True)
        turn.inputs["Rotation"].default_value = (0, 0, rng.uniform(0, 6.3))
        l.new(where.outputs["Generated"], turn.inputs["Vector"])
        l.new(turn.outputs["Vector"], photo.inputs["Vector"])
        l.new(photo.outputs["Color"], back.inputs["Color"])


# ---- places

def table(rng, look, drop, edge=0.0025):
    """Returns the height of the floor, and a function that says whether something fits on the table there."""
    deep, wide, thick, angle = rng.uniform(0.58, 0.95), rng.uniform(1.0, 1.9), rng.uniform(0.018, 0.045), rng.normal(0, 0.12)
    x, y = rng.uniform(-0.12, 0.12), rng.uniform(-0.45, 0.45) * (wide / 2 - 0.2)
    b.box((deep, wide, thick), (x, y, -drop - thick / 2), look, angle, round_=edge)
    floor = -rng.uniform(0.70, 0.76)
    leg = b.material(rng.choice([0.02, 0.5, 0.75]) * np.ones(3), 0.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((0.045, 0.045, -floor - thick), (x + sx * (deep / 2 - 0.05), y + sy * (wide / 2 - 0.05), (floor - thick) / 2), leg, angle)

    def on(px, py, room=0.06):
        u, v = b.about_z(angle)[:2, :2].T @ [px, py] - [x, y]
        return abs(u) < deep / 2 - room and abs(v) < wide / 2 - room
    return floor, on


def screens(rng, top, chance, on, laptops=0.25):
    shown = []
    for k in range(rng.choice([1, 1, 2]) if rng.random() < chance else 0):
        x, y = -rng.uniform(0.24, 0.34), rng.uniform(-0.35, 0.35) + 0.65 * k
        if on(x, y):
            shown.append(str(monitor(rng, (x, y, 0), rng.normal(0, 0.25) - 0.3 * np.sign(y) * k, top)))
    if rng.random() < laptops:
        side = rng.choice([-1, 1])
        x, y = -rng.uniform(0.1, 0.35), side * rng.uniform(0.33, 0.55)
        if on(x, y, 0.1):
            laptop(rng, (x, y, 0), rng.normal(0, 0.4) - 0.3 * side, top)
            shown.append("laptop")
    return shown


def desk(rng):
    mat = rng.random() < 0.35
    drop = rng.uniform(0.002, 0.004) if mat else 0.0
    look, kind = table_look(rng)
    floor, on = table(rng, look, drop)
    ground, kind_of_floor = floor_look(rng)
    b.box((9, 9, 0.1), (0, 0, floor - 0.05), ground)
    s = dict(place="desk", table=kind, floor=kind_of_floor, mat=flat_thing(rng, (rng.uniform(0.3, 0.45), rng.uniform(0.6, 0.95)), drop, False) if mat else None)
    s.update(walls_and_light(rng, floor))
    s["screens"] = screens(rng, -drop, 0.55, on)
    x, y = rng.uniform(-0.05, 0.2), rng.choice([-1, 1]) * rng.uniform(0.32, 0.5)
    if rng.random() < 0.35 and on(x, y, 0.1):
        keyboard(rng, (x, y, 0), rng.normal(0, 0.3), -drop)
    s["things"] = clutter(rng, -drop, rng.integers(0, 20), on=on)
    crumbs(rng, -drop, rng.integers(0, 40), on=on)
    return s


def on_the_floor(rng):
    rug = rng.random() < 0.6
    drop = rng.uniform(0.004, 0.014) if rug else 0.0
    ground, kind = floor_look(rng)
    b.box((9, 9, 0.1), (0, 0, -drop - 0.05), ground)
    s = dict(place="floor", floor=kind, rug=flat_thing(rng, rng.uniform(0.8, 2.2, 2), drop, True) if rug else None)
    s.update(walls_and_light(rng, -drop))
    s["furniture"] = furniture(rng, -drop, rng.integers(0, 5))
    s["things"] = clutter(rng, -drop, rng.integers(0, 12), far=0.9)
    return s


def outside(rng):
    files = glob.glob("rooms/*.hdr") + glob.glob("rooms/*.exr") or sorted(glob.glob(bpy.utils.resource_path("LOCAL") + "/datafiles/studiolights/world/*.exr"))
    file = str(rng.choice(files))
    look, kind = table_look(rng)
    deep, wide = rng.uniform(0.6, 2), rng.uniform(1, 2.4)
    b.box((deep, wide, 0.03), (0, 0, -0.015), look, rng.uniform(-0.4, 0.4), round_=0.003)
    world(file, rng, np.exp(rng.uniform(-0.8, 0.6)))
    return dict(place="outside", table=kind, photo=file.split("/")[-1], things=clutter(rng, 0, rng.integers(0, 6), far=0.45, on=lambda x, y: np.hypot(x, y) < min(deep, wide) / 2 - 0.05))


def home_floor(rng):
    """Mark's floor: the patterned rug on oak boards."""
    drop = rng.uniform(0.008, 0.014)
    light = np.array([0.42, 0.22, 0.075]) * rng.uniform(0.8, 1.15)
    b.box((9, 9, 0.1), (0, 0, -drop - 0.05), b.planks(0.057, rng.uniform(0.5, 1.2), light * [0.28, 0.22, 0.16], light, 0.0004, rng.uniform(0.15, 0.3), rng.uniform(0, 3.2)))
    size = (rng.uniform(1.2, 1.7), rng.uniform(1.5, 2.3))
    flat_thing(rng, size, drop, True, "diamonds", rng.choice([0, np.pi / 2]) + rng.normal(0, 0.2), (rng.uniform(0.003, 0.005), rng.uniform(0.85, 0.98)))
    s = dict(place="home_floor", floor="oak strips", rug="diamonds")
    s.update(walls_and_light(rng, -drop, b.colour(rng, (0.03, 0.25), (0.2, 0.5)) if rng.random() < 0.5 else None))
    white = b.material([0.72, 0.71, 0.68], 0.35)
    s["furniture"] = furniture(rng, -drop, rng.integers(1, 5), dict(drawers=white, chair=white, bed=b.material([0.38, 0.36, 0.3], 0.9, shine=0.1), slipper=b.bumpy(b.material([0.16, 0.17, 0.13], 0.95), 300, 0.5, 0.002)))
    s["things"] = clutter(rng, -drop, rng.integers(0, 4), far=0.9)
    return s


def home_desk(rng):
    """Mark's desk: black-brown foil in front of a dark green wall."""
    floor, on = table(rng, b.smudged(black_brown(rng), 0.07), 0.0, 0.001)
    b.box((9, 9, 0.1), (0, 0, floor - 0.05), b.planks(0.057, 0.9, (0.10, 0.045, 0.012), (0.40, 0.21, 0.075), turn=rng.uniform(0, 3)))
    s = dict(place="home_desk", table="black-brown", floor="oak strips", mat=None)
    s.update(walls_and_light(rng, floor, np.array([0.030, 0.055, 0.045]) * rng.uniform(0.6, 1.5)))
    s["screens"] = screens(rng, 0, 0.6, on, 0.6)
    for thing in (pen_holder, lamp_stand):
        x, y = -rng.uniform(0.14, 0.35), rng.choice([-1, 1]) * rng.uniform(0.16, 0.45)
        if rng.random() < 0.6 and on(x, y):
            thing(rng, x, y, 0)
    s["things"] = clutter(rng, 0, rng.integers(1, 16), on=on)
    crumbs(rng, 0, rng.integers(20, 90), on=on)
    return s


PLACES = dict(desk=desk, floor=on_the_floor, outside=outside, home_desk=home_desk, home_floor=home_floor)
