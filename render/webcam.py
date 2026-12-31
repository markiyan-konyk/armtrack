"""What a cheap 720p webcam does to a clean picture."""
import cv2
import numpy as np


def webcam(light, rng, points=None, scale=1.0, fixed={}):
    """`light` is linear RGB from the renderer, at the webcam's own pixel size. Returns a BGR uint8 picture and the settings.

    `clear` says how well the `points` (pixels) stand out: how much the brightness changes around them, against the noise."""
    s = dict(
        exposure=float(np.exp(rng.normal(0, 0.25))), warm=float(rng.normal(0, 0.06)), green=float(rng.normal(0, 0.02)),
        soft=float(rng.uniform(0.45, 1.0)), move=float(rng.uniform(1.2, 3)) if rng.random() < 0.12 else 0.0, noise=float(np.exp(rng.uniform(np.log(0.002), np.log(0.011)))),
        sharpen=float(rng.uniform(0, 1.8)), curve=float(rng.uniform(1.9, 2.5)), quality=int(rng.integers(55, 93)), contrast=float(rng.uniform(1.0, 1.5)), colour=float(rng.uniform(0.5, 1.05)),
        balance=float(rng.uniform(0.3, 0.95)), blotches=float(np.exp(rng.uniform(np.log(0.0015), np.log(0.012)))), patch=float(rng.uniform(1.2, 3)))
    s.update(fixed)
    s["soft"], s["move"] = s["soft"] * scale, s["move"] * scale  # `scale`: file pixels per webcam pixel, if the picture is smaller
    s["noise"], s["patch"] = s["noise"] * scale, s["patch"] * scale
    x = np.clip(np.nan_to_num(light.astype(np.float32)), 0, 50)
    # it sets its own brightness, and in a dark room it turns up the noise too
    grey = x @ np.float32([0.21, 0.72, 0.07])
    gain = 0.17 * s["exposure"] / max(float(np.minimum(grey, np.percentile(grey, 98)).mean()), 1e-4)
    dark = float(np.clip((gain / 1.0) ** 0.35, 0.6, 2))
    s["noise"], s["blotches"] = s["noise"] * dark, s["blotches"] * dark
    average = np.minimum(x, np.percentile(grey, 98)).mean((0, 1))  # it takes most of the lamp's colour away
    x = x * (average.mean() / np.maximum(average, 1e-5)) ** s["balance"]
    x = x * gain * np.float32([1 + s["warm"], 1 + s["green"], 1 - s["warm"]])
    x = cv2.GaussianBlur(x, (0, 0), s["soft"])
    if s["move"] > 1.2 * scale:
        n = int(np.ceil(s["move"])) | 1
        line = np.zeros((n, n), np.float32)
        line[n // 2] = 1
        line = cv2.warpAffine(line, cv2.getRotationMatrix2D((n // 2, n // 2), rng.uniform(0, 180), 1), (n, n))
        x = cv2.filter2D(x, -1, line / line.sum())
    grains = rng.normal(0, 1, x.shape).astype(np.float32)
    clean = x
    x = x + s["noise"] * np.sqrt(np.clip(x, 0, 1) * 0.6 + 0.02) * cv2.GaussianBlur(grains, (0, 0), 0.6) * 1.7
    x = np.clip(x, 0, 1.6)
    x = np.where(x > 0.8, 0.8 + 0.2 * np.tanh((x - 0.8) / 0.2), x) ** (1 / s["curve"])  # bright parts wash out
    x = 0.45 + (x - 0.45) * s["contrast"]  # deep blacks and burnt whites, as in Mark's photos
    stains = cv2.GaussianBlur(rng.normal(0, 1, x.shape).astype(np.float32), (0, 0), s["patch"]) * 3.5 * s["patch"]  # blotches of colour, most in the dark
    x = x + s["blotches"] * (1.3 - np.clip(x.mean(2, keepdims=True), 0, 1)) * (stains - stains.mean(2, keepdims=True))
    pale = x.mean(2, keepdims=True)
    x = pale + (x - pale) * s["colour"]
    x = x + s["sharpen"] * (x - cv2.GaussianBlur(x, (0, 0), 1.2))
    if points is not None:
        clean = 255 * cv2.GaussianBlur(np.clip(0.45 + (np.clip(clean, 0, 1) ** (1 / s["curve"]) - 0.45) * s["contrast"], 0, 1), (0, 0), 1).mean(2)
        grain = 255 * np.abs(cv2.GaussianBlur(np.clip(x, 0, 1).mean(2), (0, 0), 1) - clean / 255)
        h, w = clean.shape
        u, v = np.clip(points[:, 0], 0, w - 1).astype(int), np.clip(points[:, 1], 0, h - 1).astype(int)
        r = 6
        around = [(slice(max(0, b - r), b + r + 1), slice(max(0, a - r), a + r + 1)) for a, b in zip(u, v)]
        last = 255 * np.clip(x, 0, 1).mean(2)
        s["lost"] = float(np.mean([last[k].max() < 40 or last[k].min() > 235 for k in around]))  # share of the points in pure black or white
        s["clear"] = float(np.median([clean[k].std() / np.hypot(2, grain[k].mean()) for k in around]))
    out = (np.clip(x, 0, 1) * 255).astype(np.uint8)[:, :, ::-1]
    return cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, s["quality"]])[1], 1), s


def write_clean(file, light):
    """The renderer's light as a small file: brightness set to 0.17 on average, room for four times white."""
    x = np.nan_to_num(light) * 0.17 / max(float(np.mean(np.minimum(light, np.percentile(light, 98)))), 1e-6)
    cv2.imwrite(str(file), (255 * np.clip(x / 4, 0, 1) ** (1 / 2.2)).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 97])


def read_clean(file):
    return 4 * (cv2.imread(str(file))[:, :, ::-1].astype(np.float32) / 255) ** 2.2
