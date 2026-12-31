"""The second round of realistic pictures: harder light, new places, new things. Nothing here is modelled after Mark's home.

`realistic.py` uses this when the mix names one of the PLACES below. The first round doesn't touch this file: its pictures stay the same.
The kinds of light themselves are in `rooms.walls_and_light`."""
import bpy
import cv2
import numpy as np

import blend as b
import patterns
import rooms

MOODS = dict(room=0.11, ceiling=0.06, lamp=0.06, lamps=0.06, dim=0.04, both=0.05, sun=0.05,
             harsh=0.14, desk_lamp=0.13, night=0.08, blinds=0.07, strip=0.05, behind=0.05, colours=0.05)
arm = np.zeros((1, 3))  # points on the outside of the arm in this picture, so that nothing stands inside it


def free(x, y, r, low, high):
    """Nothing of the arm is in this upright cylinder, and it isn't in the box or in front of it."""
    if -0.2 - r < x < 0.07 + r and abs(y) < 0.11 + r:
        return False
    near = np.hypot(arm[:, 0] - x, arm[:, 1] - y) < r + 0.02
    return not (near & (arm[:, 2] > low - 0.02) & (arm[:, 2] < high + 0.02)).any()


# ---- surfaces

def mottled(rng, dark, light, scale, rough, bumps=0.1):
    """Concrete, stone, worn paint."""
    look = b.grain(b.material(rough=rough), dark, light, (1, 1, 1), 9, scale)
    return b.smudged(look, bumps)


def stone(rng):
    pale = rng.random() < 0.6
    light = b.colour(rng, (0.55, 0.85) if pale else (0.05, 0.25), (0, 0.15))
    return mottled(rng, light * rng.uniform(0.25, 0.85), light, rng.uniform(2, 25), rng.uniform(0.08, 0.4)), "pale stone" if pale else "dark stone"


def concrete(rng):
    light = rng.uniform(0.2, 0.55) * np.array([1, rng.uniform(0.95, 1), rng.uniform(0.88, 1)])
    return mottled(rng, light * rng.uniform(0.4, 0.8), light, rng.uniform(2, 9), rng.uniform(0.6, 0.95)), "concrete"


def metal(rng):
    return b.smudged(b.material([rng.uniform(0.3, 0.65)] * 3, rng.uniform(0.25, 0.5), 1.0), 0.15, 9), "metal"


def worn_wood(rng):
    light = np.array([[0.45, 0.29, 0.15], [0.3, 0.17, 0.08], [0.55, 0.42, 0.28], [0.2, 0.18, 0.16]][rng.integers(0, 4)]) * rng.uniform(0.6, 1.2)
    return b.smudged(b.planks(rng.uniform(0.06, 0.2), rng.uniform(0.8, 3), light * rng.uniform(0.3, 0.6), light, rng.uniform(0.0005, 0.003), rng.uniform(0.4, 0.8), np.pi / 2, rng.uniform(0.5, 2)), 0.2), "worn wood"


def cutting_mat(rng, size, high):
    """The mat of every maker: one colour with a fine grid and numbers too small to read."""
    ground, scale = b.colour(rng, (0.08, 0.4), (0.4, 0.9)) if rng.random() < 0.75 else np.full(3, 0.02), 2000  # pixels per metre
    h, w = int(size[0] * scale), int(size[1] * scale)
    x = np.broadcast_to(ground, (h, w, 3)).astype(np.float32).copy()
    ink = (ground + (0.35 if ground.mean() < 0.3 else -0.1)).clip(0, 0.8).tolist()
    for step, thick in ((10, 1), (50, 2)):
        for k in range(0, max(h, w), step * scale // 1000):
            cv2.line(x, (k, 0), (k, h), ink, thick)
            cv2.line(x, (0, k), (w, k), ink, thick)
    b.box((*size, high), (rng.uniform(-0.05, 0.08), rng.uniform(-0.1, 0.1), -high / 2), b.flat_print(x, size, rng.uniform(0.5, 0.8)), rng.normal(0, 0.15), round_=high * 0.3)
    return "cutting mat"


def wall_tiles(rng):
    n, wide = 1200, int(rng.uniform(0.05, 0.2) * 500)
    high = wide if rng.random() < 0.5 else wide // 2
    face, joint = b.colour(rng, (0.4, 0.85), (0, 0.4)), rng.choice([0.08, 0.6])
    x = np.full((n, n, 3), joint, np.float32)
    for r, v in enumerate(range(0, n, high)):
        for u in range(-(wide // 2) * (r % 2) * (high != wide), n, wide):
            x[v : v + high - 2, max(u, 0) : max(u + wide - 2, 0)] = face * rng.uniform(0.85, 1.05)
    return x.clip(0, 1), "tiles"


def pegboard(rng):
    n, step = 1200, 12
    x = np.broadcast_to(b.colour(rng, (0.2, 0.8), (0, 0.5)), (n, n, 3)).astype(np.float32).copy()
    x[step // 2 :: step, step // 2 :: step] = 0.01
    x[step // 2 + 1 :: step, step // 2 :: step] = 0.01
    for _ in range(rng.integers(3, 25)):  # tools hang on it, drawn flat
        u, v, long = rng.integers(0, n), rng.integers(0, n), int(rng.integers(40, 160))
        ink = rooms.paint_of(rng)
        cv2.line(x, (u, v), (u, v + long), [float(c) for c in ink], int(rng.integers(4, 14)))
        cv2.circle(x, (u, v + long), int(rng.integers(6, 22)), [float(c) for c in rooms.paint_of(rng)], -1)
    return x, "pegboard"


# ---- things

def spool(rng, x, y, top):
    r, wide, flat = rng.uniform(0.08, 0.1), rng.uniform(0.045, 0.07), rng.random() < 0.6
    if not free(x, y, r + 0.01, top, top + (wide if flat else 2 * r)):
        return False
    side, wound, turn = b.material(rng.choice([0.015, 0.4, 0.75]) * np.ones(3), 0.4), b.bumpy(b.material(rooms.paint_of(rng), 0.35), 40, 0.6, 0.001, (1, 1, 14)), rng.uniform(0, 3)
    parts = ((r, 0.004, -wide / 2, side), (r * rng.uniform(0.6, 0.95), wide - 0.005, 0, wound), (r, 0.004, wide / 2, side), (0.027, wide + 0.006, 0, b.material([0.01] * 3, 0.9)))
    for radius, high, off, look in parts:
        if flat:
            b.cylinder(radius, high, (x, y, top + wide / 2 + off + 0.002), look)
        else:
            b.lying(radius, high, (x + off * np.cos(turn), y + off * np.sin(turn), top + r), look, turn)
    return True


def plant(rng, x, y, top):
    r, high = rng.uniform(0.04, 0.09), rng.uniform(0.07, 0.14)
    if not free(x, y, 0.17, top, top + 0.45):
        return False
    b.cylinder(r, high, (x, y, top + high / 2), b.material(rooms.paint_of(rng), 0.7))
    b.cylinder(r * 0.93, 0.002, (x, y, top + high), b.material([0.02, 0.012, 0.007], 0.95))
    green, corners, faces = b.material(b.colour(rng, (0.05, 0.35), (0.5, 0.9), (0.2, 0.4)), rng.uniform(0.3, 0.7)), [], []
    long, wide = rng.uniform(0.08, 0.2), rng.uniform(0.008, 0.035)
    for _ in range(rng.integers(12, 60)):  # every leaf is a bent strip
        a, up = rng.uniform(0, 2 * np.pi), rng.uniform(0.3, 1.45)
        out, side, n, i = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]), 5, len(corners)
        l = long * rng.uniform(0.6, 1.3)
        for k in range(n):
            t = k / (n - 1)
            at, z = np.array([x, y]) + out * l * t * np.cos(up) * 0.8, top + high + l * (t * np.sin(up) - 0.6 * t**2 * np.cos(up))
            w = wide * np.sin(np.pi * min(0.12 + t * 0.88, 0.999))
            corners += [(*(at - side * w), max(z, top)), (*(at + side * w), max(z, top))]
        faces += [(i + 2 * k, i + 2 * k + 1, i + 2 * k + 3, i + 2 * k + 2) for k in range(n - 1)]
    b.solid("leaves", corners, faces, green, smooth=True)
    return True


def printed_part(rng, x, y, top):
    """Grey plastic parts, like pieces of the arm. The network must learn that they aren't."""
    if not free(x, y, 0.05, top, top + 0.09):
        return False
    look = b.bumpy(b.material(np.exp(rng.uniform(np.log(0.15), np.log(0.6))) * np.ones(3) if rng.random() < 0.75 else rooms.paint_of(rng), rng.uniform(0.5, 0.9), shine=0.35), 1, 0.6, 0.0003, (3, 3, 3300))
    turn, spot, kind = rng.uniform(0, 3.1), (x, y, 0), rng.integers(0, 4)
    long, wide, high = rng.uniform(0.04, 0.09), rng.uniform(0.02, 0.04), rng.uniform(0.004, 0.03)
    if kind == 0:  # a U, like the parts that hold a servo
        b.box((long, wide, 0.004), (0, 0, top + 0.002), look, turn, spot, 0.0008)
        for s in (-1, 1):
            b.box((0.004, wide, 0.02 + high), (s * (long / 2 - 0.002), 0, top + 0.01 + high / 2), look, turn, spot, 0.0008)
    elif kind == 1:
        b.box((long, wide, high), (0, 0, top + high / 2), look, turn, spot, 0.003)
        for s in (-1, 1):
            b.cylinder(wide * 0.3, 0.0004, (x + s * long * 0.3 * np.cos(turn), y + s * long * 0.3 * np.sin(turn), top + high + 0.0002), b.material([0.01] * 3, 0.9))
    elif kind == 2:
        b.cylinder(wide, high, (x, y, top + high / 2), look)
        b.cylinder(wide * 0.5, high + 0.0006, (x, y, top + high / 2), b.material([0.015] * 3, 0.9))
    else:
        b.box((long * 1.6, 0.018, 0.012), (0, 0, top + 0.006), look, turn, spot, 0.002)
        b.box((0.03, 0.03, 0.02), (long * 0.7, 0, top + 0.01), look, turn, spot, 0.002)
    return True


def loose_servo(rng, x, y, top):
    if not free(x, y, 0.03, top, top + 0.04):
        return False
    look, turn, spot = b.material(rng.uniform(0.3, 2) * np.array([0.014, 0.013, 0.014]) if rng.random() < 0.7 else (0.02, 0.05, 0.35), rng.uniform(0.15, 0.4)), rng.uniform(0, 6.2), (x, y, 0)
    b.box((0.0228, 0.0122, 0.0225), (0, 0, top + 0.01125), look, turn, spot, 0.0005)
    b.box((0.0322, 0.0122, 0.0025), (0, 0, top + 0.0172), look, turn, spot, 0.0003)
    way = b.about_z(turn)[:2, :2]
    b.cylinder(0.0058, 0.004, (*(np.array([x, y]) + way @ [0.0055, 0]), top + 0.0245), look)
    if rng.random() < 0.6:
        b.box((0.02, 0.005, 0.0016), (0.0055, 0, top + 0.029), b.material([0.75] * 3, 0.4), turn + rng.uniform(0, 3), (*(np.array([x, y]) + way @ [0.0055, 0]) - way @ [0.0055, 0], 0))
    path = np.array([x, y]) + way @ [-0.0115, 0] + np.r_[[[0, 0]], np.cumsum((way @ [-1, 0]) * 0.012 + rng.normal(0, 0.012, (6, 2)), 0)]
    if all(free(*p, 0.004, top, top + 0.01) for p in path):
        for k, shade in enumerate(((0.09, 0.03, 0.01), (0.5, 0.02, 0.01), (0.75, 0.25, 0.02))):
            b.tube([[(*(p + (k - 1) * 0.0013), top + 0.0012) for p in path]], 0.0007, b.material(shade, 0.5)).name = "lead"
    return True


def jar(rng, x, y, top):
    r, high = rng.uniform(0.025, 0.055), rng.uniform(0.06, 0.22)
    if not free(x, y, r, top, top + high + 0.02):
        return False
    b.cylinder(r, high, (x, y, top + high / 2), rooms.printed(rng, rng.uniform(0.1, 0.6)) if rng.random() < 0.5 else b.material(rooms.paint_of(rng), rng.uniform(0.05, 0.5), rng.choice([0, 0, 0.9])))
    b.cylinder(r * rng.uniform(0.7, 1.03), 0.014, (x, y, top + high + 0.007), b.material(rooms.paint_of(rng), 0.35))
    return True


def plate(rng, x, y, top):
    r = rng.uniform(0.06, 0.13)
    if not free(x, y, r, top, top + 0.02):
        return False
    look = b.material(rooms.paint_of(rng) if rng.random() < 0.5 else np.full(3, 0.75), 0.15)
    b.cylinder(r * 0.6, 0.006, (x, y, top + 0.003), look)
    b.cylinder(r, 0.005, (x, y, top + 0.0105), look)
    b.cylinder(r * 0.8, 0.0005, (x, y, top + 0.0133), b.material(rooms.paint_of(rng), 0.3))
    return True


def headphones(rng, x, y, top):
    if not free(x, y, 0.1, top, top + 0.05):
        return False
    look, turn, t = b.material(rooms.paint_of(rng), 0.45), rng.uniform(0, 6.2), np.linspace(0, np.pi, 9)
    way = b.about_z(turn)[:2, :2]
    b.tube([[(*(np.array([x, y]) + way @ [0.08 * np.cos(a), 0.09 * np.sin(a)]), top + 0.02) for a in t]], 0.006, look).name = "handle"
    for s in (-1, 1):
        b.lying(0.036, 0.03, (*(np.array([x, y]) + way @ [0.08 * s, 0]), top + 0.036), look, turn)
    return True


def toolbox(rng, x, y, top):
    size, turn = rng.uniform((0.12, 0.2, 0.06), (0.22, 0.4, 0.2)), rng.normal(0, 0.4)
    if not free(x, y, 0.22, top, top + size[2]):
        return False
    look, dark = b.material(b.colour(rng, (0.1, 0.8), (0.4, 1)) if rng.random() < 0.6 else rooms.paint_of(rng), 0.4), b.material([0.015] * 3, 0.5)
    b.box(size, (0, 0, top + size[2] / 2), look, turn, (x, y, 0), 0.006)
    b.box((0.01, size[1] * 0.3, 0.02), (size[0] / 2, 0, top + size[2] * 0.7), dark, turn, (x, y, 0), 0.002)
    return True


THINGS = dict(spool=spool, plant=plant, part=printed_part, servo=loose_servo, jar=jar, plate=plate, headphones=headphones, toolbox=toolbox)


def add(rng, top, kinds, count, on, near=0.16, far=0.6):
    """Some of these things. Tall ones only beside or behind the arm."""
    names = []
    for _ in range(count):
        name, a, r = str(rng.choice(kinds)), rng.uniform(0, 2 * np.pi), rng.uniform(near, far)
        x, y = r * np.cos(a), r * np.sin(a)
        if x > 0.05 and name not in ("part", "servo", "plate") or not on(x, y):
            continue
        if THINGS[name](rng, x, y, top):
            names.append(name)
    return names


def sofa(rng, x, y, angle, floor):
    size, wide, at = (2.0, 2.0), rng.uniform(1.4, 2.4), (x, y, 0)
    cloth = b.woven(patterns.draw(rng, size)[0], size, 0.002, 0.3, 0.0006) if rng.random() < 0.3 else b.bumpy(b.material(rooms.paint_of(rng), 0.95, shine=0.15), 500, 0.5, 0.001)
    b.box((0.85, wide, 0.42), (-0.42, 0, floor + 0.21), cloth, angle, at, 0.05)
    b.box((0.25, wide, 0.85), (-0.75, 0, floor + 0.43), cloth, angle, at, 0.08)
    for s in (-1, 1):
        b.box((0.85, 0.2, 0.62), (-0.42, s * wide / 2, floor + 0.31), cloth, angle, at, 0.07)
    for _ in range(rng.integers(0, 4)):
        b.box((0.14, 0.42, 0.42), (-0.5, rng.uniform(-0.4, 0.4) * wide, floor + 0.62), rooms.printed(rng, 0.95) if rng.random() < 0.5 else b.material(rooms.paint_of(rng), 0.95), angle + rng.normal(0, 0.2), at, 0.06)


def curtain(rng, x, turn, floor):
    wide, n = rng.uniform(1.2, 3), 160
    y, deep, waves = np.linspace(-wide / 2, wide / 2, n), rng.uniform(0.015, 0.04), rng.uniform(25, 70)
    fold = deep * np.sin(y * waves + 1.5 * np.sin(y * 3.1)) + x + 0.05
    corners = [(a, c, z) for z in (floor + 0.03, floor + 2.25) for a, c in zip(fold, y)]
    b.solid("curtain", corners, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], b.material(rooms.paint_of(rng), 0.95, shine=0.1), b.pose(b.about_z(turn), (0, rng.uniform(-0.6, 0.6), 0)), smooth=True)


def shelves(rng, x, y, turn, floor):
    """A rack with boxes and cans."""
    look, high, wide, at = b.material(rng.choice([0.03, 0.4, 0.7]) * np.ones(3), 0.4, rng.choice([0, 0.8])), rng.uniform(1.2, 2), rng.uniform(0.7, 1.2), (x, y, 0)
    for sx in (-0.38, -0.02):
        for sy in (-1, 1):
            b.box((0.03, 0.03, high), (sx, sy * wide / 2, floor + high / 2), look, turn, at)
    for z in np.linspace(0.12, high, int(rng.integers(3, 6))):
        b.box((0.4, wide, 0.02), (-0.2, 0, floor + z), look, turn, at)
        for k in np.arange(-wide / 2 + 0.1, wide / 2 - 0.08, 0.19):
            if rng.random() < 0.7:
                s = rng.uniform((0.1, 0.07, 0.05), (0.3, 0.17, 0.28))
                b.box(s, (-0.18, k, floor + z + 0.01 + s[2] / 2), rooms.printed(rng) if rng.random() < 0.5 else b.material(rooms.paint_of(rng), 0.6), turn, at, 0.003)


# ---- places

def _bench(rng, name, look, kind, mat, paper, count, kinds, screens=0.0, usual=8):
    drop = 0.0 if mat is None else rng.uniform(0.002, 0.004)
    floor, on = rooms.table(rng, look, drop, rng.uniform(0.001, 0.006))
    ground, kind_of_floor = concrete(rng) if name in ("workshop", "garage") and rng.random() < 0.6 else rooms.floor_look(rng)
    b.box((9, 9, 0.1), (0, 0, floor - 0.05), ground)
    s = dict(place=name, table=kind, floor=kind_of_floor, mat=mat(rng, (rng.uniform(0.3, 0.45), rng.uniform(0.45, 0.9)), drop) if mat else None)
    s.update(rooms.walls_and_light(rng, floor, paper=paper))
    s["screens"] = rooms.screens(rng, -drop, screens, on, screens / 2) if screens else []
    s["things"] = rooms.clutter(rng, -drop, rng.integers(0, usual), on=on) + add(rng, -drop, kinds, rng.integers(0, count), on)
    rooms.crumbs(rng, -drop, rng.integers(0, 50), on=on)
    return s, floor


def workshop(rng):
    look, kind = [worn_wood, metal, rooms.table_look][rng.choice(3, p=[0.55, 0.2, 0.25])](rng)
    s, floor = _bench(rng, "workshop", look, kind, cutting_mat if rng.random() < 0.5 else None, pegboard(rng) if rng.random() < 0.6 else None, 16, ["spool", "part", "part", "servo", "servo", "toolbox", "jar"], 0.2)
    if rng.random() < 0.4:
        shelves(rng, -rng.uniform(0.7, 1.2), rng.uniform(-1, 1), rng.normal(0, 0.1), floor)
    return s


def kitchen(rng):
    look, kind = stone(rng) if rng.random() < 0.6 else (metal(rng) if rng.random() < 0.2 else rooms.table_look(rng))
    return _bench(rng, "kitchen", look, kind, None, wall_tiles(rng) if rng.random() < 0.8 else None, 14, ["jar", "jar", "plate", "plate", "plant"], usual=5)[0]


def lab(rng):
    look = b.smudged(b.bumpy(b.material(rng.uniform(0.3, 0.8) * np.ones(3), rng.uniform(0.2, 0.6)), 900, 0.05), 0.08)
    return _bench(rng, "lab", look, "grey", cutting_mat if rng.random() < 0.25 else None, None, 12, ["part", "servo", "servo", "toolbox", "headphones", "jar"], 0.6)[0]


def living(rng):
    look, kind = rooms.table_look(rng) if rng.random() < 0.75 else stone(rng)
    s, floor = _bench(rng, "living", look, kind, None, None, 8, ["plant", "plate", "jar", "headphones"], 0.1, 7)
    back = -s["wall_behind"]
    if rng.random() < 0.7 and back < -1.3:
        sofa(rng, rng.uniform(back + 0.9, -0.4), rng.uniform(-0.6, 0.6), rng.normal(0, 0.15), floor)
    if rng.random() < 0.5:
        curtain(rng, back, s["turn"], floor)
    return s


def garage(rng):
    """On the bare floor of a garage or a cellar."""
    look, kind = concrete(rng) if rng.random() < 0.7 else worn_wood(rng)
    mat = rng.random() < 0.3
    drop = rng.uniform(0.003, 0.006) if mat else 0.0
    b.box((9, 9, 0.1), (0, 0, -drop - 0.05), look)
    s = dict(place="garage", floor=kind, mat=rooms.flat_thing(rng, rng.uniform(0.5, 1.2, 2), drop, rng.random() < 0.5) if mat else None)
    s.update(rooms.walls_and_light(rng, -drop, paper=pegboard(rng) if rng.random() < 0.15 else None))
    anywhere = lambda x, y: x > -s["wall_behind"] + 0.25
    s["things"] = rooms.clutter(rng, -drop, rng.integers(0, 8), far=0.9, on=anywhere) + add(rng, -drop, ["toolbox", "spool", "part", "servo", "jar"], rng.integers(0, 12), anywhere, far=0.9)
    if rng.random() < 0.5 and s["wall_behind"] > 1:
        shelves(rng, -s["wall_behind"] + 0.5, rng.uniform(-1, 1), s["turn"], -drop)
    return s


def studio(rng):
    """One colour everywhere, like a photo box."""
    paint = b.colour(rng, (0.05, 0.85), (0, 0.8)) if rng.random() < 0.5 else rng.uniform(0.02, 0.85) * np.ones(3)
    b.box((9, 9, 0.1), (0, 0, -0.05), b.material(paint * rng.uniform(0.85, 1.1), rng.uniform(0.3, 0.95)))
    s = dict(place="studio")
    s.update(rooms.walls_and_light(rng, 0.0, paint))
    s["things"] = add(rng, 0, list(THINGS), rng.integers(0, 4), lambda x, y: True)
    return s


def garden(rng):
    """Outdoors: a sky with or without clouds, a sun, a table or paving, a hedge, a fence or a house behind."""
    sunny, up, around = rng.random() < 0.65, np.degrees(np.arcsin(rng.uniform(0.08, 0.95))), rng.uniform(0, 360)
    on_table = rng.random() < 0.6
    floor, on, s = 0.0, (lambda x, y: True), dict(place="garden")
    if on_table:
        look, s["table"] = [worn_wood, metal, stone, rooms.table_look][rng.integers(0, 4)](rng)
        floor, on = rooms.table(rng, look, 0.0, rng.uniform(0.001, 0.006))
    grass = on_table and rng.random() < 0.6
    green = b.colour(rng, (0.08, 0.3), (0.5, 0.9), (0.2, 0.32))
    ground, s["floor"] = (b.bumpy(mottled(rng, green * 0.4, green, 40, 0.9), 300, 1.0, 0.02), "grass") if grass else (concrete(rng) if rng.random() < 0.5 else rooms.floor_look(rng))
    b.box((40, 40, 0.1), (0, 0, floor - 0.05), ground)
    far, kind = -rng.uniform(1.0, 5), str(rng.choice(["hedge", "fence", "house", "open"]))
    if kind == "hedge":
        b.box((0.6, 30, rng.uniform(1, 2.5)), (far, 0, floor + 0.6), b.bumpy(mottled(rng, green * 0.15, green * 0.8, 60, 0.9), 25, 1.0, 0.08), rng.normal(0, 0.2))
    elif kind == "fence":
        look, high, turn = worn_wood(rng)[0], rng.uniform(1, 2), rng.normal(0, 0.2)
        for y in np.arange(-5, 5, 0.13):
            b.box((0.02, rng.uniform(0.095, 0.12), high), (far, y, floor + high / 2), look, turn)
    elif kind == "house":
        b.box((0.3, 30, 6), (far - 0.15, 0, floor + 3), concrete(rng)[0] if rng.random() < 0.5 else b.bumpy(b.material(rooms.paint_of(rng), 0.9), 80, 0.6, 0.003), rng.normal(0, 0.2))
    w = bpy.context.scene.world
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    out, back, where, split, ramp = (n.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexCoord", "SeparateXYZ", "ValToRGB"))
    low, high = (np.array([0.75, 0.82, 0.92]), np.array([0.12, 0.28, 0.65])) if sunny else (np.full(3, 0.75), np.full(3, 0.6))
    warm = np.array([1.0, 0.7, 0.45]) if up < 15 else np.ones(3)
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*map(float, low * warm), 1), (*map(float, high), 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.0, 0.6
    l.new(where.outputs["Generated"], split.inputs[0])
    l.new(split.outputs["Z"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], back.inputs["Color"])
    l.new(back.outputs["Background"], out.inputs["Surface"])
    back.inputs["Strength"].default_value = float(rng.uniform(0.6, 1.2))
    size = 0.0
    if sunny:
        light = bpy.data.lights.new("lamp", "SUN")
        size = float(np.radians(rng.uniform(0.5, 4)))
        light.energy, light.angle, light.color = float(np.exp(rng.uniform(np.log(1.5), np.log(14)))), size, [float(c) for c in b.warmth(np.interp(up, (4, 35), (2700, 5800)))]
        a, u = np.radians(around), np.radians(up)
        z = np.array([np.cos(a) * np.cos(u), np.sin(a) * np.cos(u), np.sin(u)])
        x = np.cross([0, 0, 1.0], z)
        x /= np.linalg.norm(x)
        b.put("lamp", light, b.pose(np.stack([x, np.cross(z, x), z], 1), 3 * z))
    main = dict(name="sun" if sunny else "sky", around=float(around if sunny else 0), up=float(up if sunny else 90), size=size)
    s.update(behind=kind, lights=dict(mood="sunny" if sunny else "cloudy", main=main, all=[main]))
    s["things"] = rooms.clutter(rng, 0, rng.integers(0, 6), on=on) + add(rng, 0, ["plant", "plate", "jar", "part", "servo", "toolbox"], rng.integers(0, 6), on)
    return s


def new_desk(rng):
    """The desk of the first round, with the new light and things."""
    s = rooms.desk(rng)
    s["place"] = "new_desk"
    return s


def new_floor(rng):
    s = rooms.on_the_floor(rng)
    s["place"] = "new_floor"
    return s


PLACES = dict(workshop=workshop, kitchen=kitchen, lab=lab, living=living, garage=garage, studio=studio, garden=garden, new_desk=new_desk, new_floor=new_floor)
