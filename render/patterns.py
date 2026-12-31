"""Patterns for rugs, mats, tablecloths, tiles and wallpaper, drawn in millimetres. Linear RGB, 0..1.

draw(rng, (length, width) in metres) returns (pixels, kind), one pixel per `MM` millimetres."""
import cv2
import numpy as np

MM = 2.0


def palette(rng, count):
    """Colours that go together. Often greys, blacks and creams: the colours of the arm."""
    if rng.random() < 0.45:
        v = np.exp(rng.uniform(np.log(0.012), np.log(0.8), count))[:, None]
        return (v * np.array([1, 1, 1]) * rng.uniform([1, 0.93, 0.8], 1, (count, 3))).astype(np.float32)
    hue, spread = rng.random(), rng.choice([0.06, 0.2, 1])
    hsv = np.stack([360 * ((hue + spread * rng.random(count)) % 1), rng.uniform(0.05, 0.85, count), rng.uniform(0.04, 0.85, count)], 1).astype(np.float32)
    return cv2.cvtColor(hsv[None], cv2.COLOR_HSV2RGB)[0]


def turned(rng, h, w, angle=None):
    """Where every pixel lies, in millimetres, on axes turned by an angle."""
    a = rng.choice([0, np.pi / 2, np.pi / 4, rng.uniform(0, np.pi)]) if angle is None else angle
    v, u = np.mgrid[:h, :w].astype(np.float32) * MM
    return u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)


def bands(rng, at, count):
    """Numbers 0..count-1 in stripes of different widths that repeat."""
    widths = np.exp(rng.uniform(np.log(5), np.log(90), rng.integers(2, 9)))
    edge, ids = np.cumsum(widths), rng.integers(0, count, len(widths))
    ids[1:] = np.where(ids[1:] == ids[:-1], (ids[1:] + 1) % count, ids[1:])
    return ids[np.searchsorted(edge, at % edge[-1]).clip(0, len(ids) - 1)]


def stripes(rng, h, w):
    c = palette(rng, 4)
    return c[bands(rng, turned(rng, h, w)[0], 4)]


def checks(rng, h, w):
    c, (u, v) = palette(rng, 3), turned(rng, h, w)
    state = rng.bit_generator.state
    a = bands(rng, u, 3)
    rng.bit_generator.state = state  # the same stripes both ways, as in a tartan
    return (c[a] + c[bands(rng, v, 3)]) / 2


def lattice(rng, h, w):
    """Lines that cross: trellis, Moroccan, diamonds, tile joints."""
    c, step, thick = palette(rng, 3), rng.uniform(40, 220), rng.uniform(4, 32)
    a, lean = rng.uniform(0, np.pi), rng.uniform(0.5, np.pi / 2)
    wave, x = rng.choice([0, rng.uniform(0.05, 0.25)]) * step, np.broadcast_to(c[0], (h, w, 3)).copy()
    gap = rng.choice([0, 0, thick * rng.uniform(1.5, 2.5)])
    for angle in (a, a + lean):
        u, v = turned(rng, h, w, angle)
        d = np.abs((u + wave * np.sin(v * 2 * np.pi / step)) % step - step / 2)
        x[(d < thick / 2) | (np.abs(d - gap) < thick / 4) * (gap > 0)] = c[1]
    return x


def zigzag(rng, h, w):
    c, (u, v), step = palette(rng, 4), turned(rng, h, w), rng.uniform(25, 200)
    z = np.abs(v % step - step / 2) * rng.uniform(0.3, 1.8)
    if rng.random() < 0.4:
        stair = rng.uniform(6, 25)
        z = np.floor(z / stair) * stair
    return c[bands(rng, u + z, 4)]


def shapes(rng, h, w):
    """Circles, triangles, bars, crosses, in rows or thrown around."""
    c = palette(rng, 5)
    x, step, big = np.broadcast_to(c[0], (h, w, 3)).copy(), rng.uniform(45, 200) / MM, rng.uniform(0.2, 0.55)
    kind, rows, line = rng.choice(["circle", "poly", "bar", "cross"]), rng.random() < 0.5, rng.choice([-1, -1, int(rng.integers(2, 8))])
    angle, sides = rng.uniform(0, 6.3), rng.integers(3, 7)
    for i in range(int(h / step) + 2):
        for j in range(int(w / step) + 2):
            at = np.array([(j + 0.5 * (i % 2)) * step, i * step]) if rows else rng.uniform(0, [w, h])
            a, r, look = angle if rows else rng.uniform(0, 6.3), step * big * (1 if rows else rng.uniform(0.4, 1.4)), c[rng.integers(1, 5)].tolist()
            if kind == "circle":
                cv2.circle(x, at.astype(int).tolist(), int(r), look, int(line))
            elif kind == "poly":
                t = a + np.arange(sides) * 2 * np.pi / sides
                p = (at + r * np.stack([np.cos(t), np.sin(t)], 1)).astype(np.int32)
                cv2.polylines(x, [p], True, look, int(line)) if line > 0 else cv2.fillPoly(x, [p], look)
            else:
                for t in (a, a + np.pi / 2)[: 1 + (kind == "cross")]:
                    d = r * np.array([np.cos(t), np.sin(t)])
                    cv2.line(x, (at - d).astype(int).tolist(), (at + d).astype(int).tolist(), look, max(2, int(r * 0.35)))
    return x


def oriental(rng, h, w):
    """A mirrored middle with borders around it."""
    c = palette(rng, 6)
    q = (h // 2 + 1, w // 2 + 1)
    n = sum(cv2.resize(rng.random((k, max(2, k * w // h))).astype(np.float32), q[::-1], interpolation=cv2.INTER_CUBIC) * s for k, s in ((5, 1), (14, 0.8), (40, 0.5)))
    ids = np.digitize(n, np.quantile(n, [0.45, 0.6, 0.72, 0.84, 0.93]))
    ids = np.block([[ids, ids[:, ::-1]], [ids[::-1], ids[::-1, ::-1]]])[:h, :w]
    x, at = c[ids], 0
    for _ in range(rng.integers(2, 6)):
        wide = int(rng.uniform(8, 60) / MM)
        cv2.rectangle(x, (at + wide // 2, at + wide // 2), (w - at - wide // 2, h - at - wide // 2), c[rng.integers(0, 6)].tolist(), wide)
        at += int(wide * rng.uniform(1, 2))
    return x


def mosaic(rng, h, w):
    """Every spot takes the colour of the nearest of many points: stones, terrazzo, patchwork."""
    c, many = palette(rng, 6), int(np.exp(rng.uniform(np.log(30), np.log(2500))))
    p = rng.uniform(0, [w, h], (many, 2))
    seeds = np.ones((h, w), np.uint8)
    seeds[p[:, 1].astype(int), p[:, 0].astype(int)] = 0
    _, ids = cv2.distanceTransformWithLabels(seeds, int(rng.choice([cv2.DIST_L1, cv2.DIST_L2])), 5, labelType=cv2.DIST_LABEL_PIXEL)
    return c[rng.integers(0, 6, ids.max() + 1)][ids]


def print_(rng, h, w):
    """Blobs in a few colours: flowers from far away, marble, camouflage."""
    c = palette(rng, 5)
    n = sum(cv2.resize(rng.random((max(2, int(h * MM / s)), max(2, int(w * MM / s)))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * a
            for s, a in ((rng.uniform(80, 300), 1), (rng.uniform(25, 80), 0.7), (rng.uniform(8, 25), 0.35)))
    return c[np.digitize(n, np.sort(np.quantile(n, rng.uniform(0.1, 0.9, 4))))]


def lookalike(rng, h, w):
    """The nasty one: grey bars as wide as the arm, black blocks as big as a servo, white discs like its horns."""
    x = np.broadcast_to(np.float32(rng.choice([0.02, 0.2, 0.45, 0.7])) * np.ones(3, np.float32), (h, w, 3)).copy()
    for _ in range(int(h * w * MM * MM / 1e6 * rng.uniform(40, 160))):
        at, a, kind = rng.uniform(0, [w, h]), rng.uniform(0, 180), rng.choice(["bar", "servo", "disc"])
        if kind == "disc":
            cv2.circle(x, at.astype(int).tolist(), int(rng.uniform(5, 14) / MM), [float(rng.uniform(0.5, 0.85))] * 3, -1)
            continue
        size, look = ((rng.uniform(40, 130), rng.uniform(14, 40)), np.exp(rng.uniform(np.log(0.09), np.log(0.5)))) if kind == "bar" else ((23, 12.5), rng.uniform(0.006, 0.03))
        cv2.fillPoly(x, [cv2.boxPoints((at.tolist(), (size[0] / MM, size[1] / MM), a)).astype(np.int32)], [float(look)] * 3)
    return x


def diamonds(rng, h, w):
    """After Mark's rug: chains of diamonds cut into triangles and squares, with stairs running along them. For `home` only."""
    grey, cream = np.float32([0.18, 0.183, 0.185]) * rng.uniform(0.75, 1.3), np.float32([1, 0.92, 0.78]) * rng.uniform(0.68, 0.85)
    side, thick, a, lean = rng.uniform(260, 340), rng.uniform(10, 14), rng.uniform(0, 2 * np.pi), rng.uniform(1.35, 1.8)
    ex, ey = (np.array([np.cos(t), np.sin(t)]) * side / MM for t in (a, a + lean))
    line, middle, many = np.zeros((h, w), np.uint8), rng.uniform(0.3, 0.7, 2) * [w, h], int(np.hypot(h, w) * MM / side) + 2

    def draw(o, *path):
        p = np.array([middle + ex * (o[0] + u) + ey * (o[1] + v) for u, v in path])
        cv2.polylines(line, [np.round(p * 8).astype(np.int32)], False, 255, max(2, int(round(thick / MM))), cv2.LINE_AA, 3)

    def stairs(o, start, end, n=6, deep=0.05):
        s, e = np.array(start), np.array(end)
        across = np.array([-(e - s)[1], (e - s)[0]]) * deep
        draw(o, *(p for k in range(n) for p in (s + (e - s) * (k + 0.1) / n - across, s + (e - s) * (k + 0.75) / n + across)), end)
    for j in range(-many, many):
        for i in range(-2 * many, 2 * many):
            o = (i + 1.65 * j, i - 0.65 * j)
            if np.abs(ex * (o[0] + 0.5) + ey * (o[1] + 0.5)).max() > max(h, w):
                continue
            draw(o, (0, 0), (1, 0), (1, 1), (0, 1), (0, 0))
            draw(o, (0, 0.36), (0.36, 0.36), (0.36, 0), (1, 0.62))
            draw(o, (1, 0.64), (0.64, 0.64), (0.64, 1), (0, 0.38))
            draw(o, (0.75, 0), (0.71, 0.33), (1, 0.25))
            draw(o, (0, 0.75), (0.31, 0.71), (0.27, 1))
            for g in (0.21, 0.43):
                stairs(o, (-g, g), (-g, 1 + g))
                stairs(o, (-g, 1 + g), (1 - g, 1 + g))
    m = (line[..., None] / 255).astype(np.float32)
    return grey * (1 - m) + cream * m


KINDS = dict(stripes=stripes, checks=checks, lattice=lattice, zigzag=zigzag, shapes=shapes, oriental=oriental, mosaic=mosaic, print=print_, lookalike=lookalike)


def draw(rng, size, kind=None):
    h, w = (max(8, int(round(s * 1000 / MM))) for s in size)
    kind = kind or str(rng.choice(list(KINDS)))
    return dict(KINDS, diamonds=diamonds)[kind](rng, h, w).astype(np.float32).clip(0, 1), kind
