"""`render/webcam.py` for a whole batch on the graphics card, every picture with its own settings.

Works at the webcam's own pixel size, like the original with scale 1. The picture is made smaller afterwards, exactly as
it happens to a real photo. So blur, grain, sharpening and JPEG blocks shrink with it and need no scale of their own."""
import cv2
import numpy as np
import torch
import torch.nn.functional as F

LUMA = np.array([16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77,
                 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99], np.float32).reshape(8, 8)
CHROMA = np.full((8, 8), 99, np.float32)
CHROMA[:4, :4] = [[17, 18, 24, 47], [18, 21, 26, 66], [24, 26, 56, 99], [47, 66, 99, 99]]
DCT = np.array([[np.sqrt((1 if k == 0 else 2) / 8) * np.cos((2 * i + 1) * k * np.pi / 16) for i in range(8)] for k in range(8)], np.float32)


def settings(rng, n):
    """The same dice as the original. `noise` and `blotches` also get the factor for dark rooms (0.6 to 2), because a clean file doesn't know how dark its room was."""
    dark = np.exp(rng.uniform(np.log(0.6), np.log(2), n))
    return dict(
        exposure=np.exp(rng.normal(0, 0.25, n)), warm=rng.normal(0, 0.06, n), green=rng.normal(0, 0.02, n), soft=rng.uniform(0.45, 1.0, n),
        move=np.where(rng.random(n) < 0.12, rng.uniform(1.2, 3, n), 0), angle=rng.uniform(0, 180, n),
        noise=dark * np.exp(rng.uniform(np.log(0.002), np.log(0.011), n)),
        sharpen=rng.uniform(0, 1.8, n), curve=rng.uniform(1.9, 2.5, n), quality=rng.integers(55, 93, n),
        contrast=rng.uniform(1.0, 1.5, n), colour=rng.uniform(0.5, 1.05, n),
        balance=rng.uniform(0.3, 0.95, n), blotches=dark * np.exp(rng.uniform(np.log(0.0015), np.log(0.012), n)), patch=rng.uniform(1.2, 3, n))


def blur(x, sigma, radius):
    """Gaussian blur, one sigma for each picture."""
    n, c, h, w = x.shape
    t = torch.arange(-radius, radius + 1, device=x.device, dtype=torch.float32)
    k = torch.exp(-t ** 2 / (2 * sigma.to(t).view(-1, 1) ** 2))
    k = (k / k.sum(1, keepdim=True)).repeat_interleave(c, 0).to(x)
    x = F.pad(x, (radius,) * 4, "replicate").reshape(1, n * c, h + 2 * radius, w + 2 * radius)
    x = F.conv2d(F.conv2d(x, k[:, None, None, :], groups=n * c), k[:, None, :, None], groups=n * c)
    return x.reshape(n, c, h, w)


def shake(x, move, angle):
    """Motion blur. All kernels of the original are 3 x 3."""
    if not (move > 1.2).any():
        return x
    k = np.zeros((len(move), 3, 3), np.float32)
    k[:, 1, 1] = 1
    for i in np.flatnonzero(move > 1.2):
        line = np.zeros((3, 3), np.float32)
        line[1] = 1
        line = cv2.warpAffine(line, cv2.getRotationMatrix2D((1, 1), float(angle[i]), 1), (3, 3))
        k[i] = line / line.sum()
    n, c, h, w = x.shape
    k = torch.from_numpy(k).to(x).repeat_interleave(c, 0)[:, None]
    return F.conv2d(F.pad(x, (1,) * 4, "replicate").reshape(1, n * c, h + 2, w + 2), k, groups=n * c).reshape(n, c, h, w)


def _squash(x, table):
    """Round the 8 x 8 cosine waves of one colour channel (n, h, w), as JPEG does."""
    n, h, w = x.shape
    d = torch.from_numpy(DCT).to(x)

    def waves(x, d):  # along the rows, then along the columns
        for _ in range(2):
            x = (x.reshape(-1, 8) @ d.T).reshape(n, x.shape[1], x.shape[2]).transpose(1, 2)
        return x
    table = table.view(-1, 1, 8, 1, 8)
    x = waves(x, d).reshape(n, h // 8, 8, w // 8, 8)
    return waves((torch.round(x / table) * table).reshape(n, h, w), d.T)


def jpeg(x, quality):
    """Saved as JPEG and read again: x is RGB 0..1, its sides divisible by 16. Colours at half size, as OpenCV does."""
    x = (x.clamp(0, 1) * 255).floor()
    r, g, b = x.unbind(1)
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb, cr = 0.564334 * (b - y), 0.713267 * (r - y)
    q = torch.as_tensor(quality, device=x.device, dtype=x.dtype)
    q = torch.where(q < 50, 5000 / q, 200 - 2 * q).view(-1, 1, 1)
    light, colour = (torch.floor((torch.from_numpy(t).to(x.device) * q.float() + 50) / 100).clamp(1, 255).to(x) for t in (LUMA, CHROMA))
    y = _squash(y - 128, light) + 128
    c = F.avg_pool2d(torch.stack([cb, cr], 1), 2).round()
    c = torch.stack([_squash(c[:, 0], colour), _squash(c[:, 1], colour)], 1)
    cb, cr = F.interpolate(c, scale_factor=2, mode="bilinear", align_corners=False).unbind(1)
    return (torch.stack([y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb], 1).round() / 255).clamp(0, 1)


_stock = {}


def noise(h, w, sigmas, levels, dice, x):
    """Noise blurred by each picture's sigma. Drawn once for eight widths, then cut out at random places, with the colours swapped: much faster than new noise every time."""
    side = 1536 if x.is_cuda else 512 + max(h, w)
    key = (len(levels), side, str(x.device), x.dtype)
    if key not in _stock:
        new = torch.randn((len(levels), 3, side, side), device=x.device, generator=torch.Generator(x.device).manual_seed(len(levels)))
        _stock[key] = blur(new, torch.from_numpy(levels).float(), 6).to(x)
    out = []
    for sigma in sigmas:
        k = int(np.abs(levels - sigma).argmin())
        v, u = dice.integers(0, side - h), dice.integers(0, side - w)
        out.append(_stock[key][k, torch.from_numpy(dice.permutation(3)).to(x.device), v:v + h, u:u + w])
    return torch.stack(out)


def webcam(x, size, s, dice):
    """x: linear RGB light (n, 3, h, w), each picture fills the first `size` x `size` pixels, the rest repeats its edge.
    s: from `settings`, or the settings the original returned. dice: a numpy Generator. Returns RGB 0..1."""
    n, _, h, w = x.shape
    patch, move, angle = np.asarray(s["patch"]), np.asarray(s["move"]), np.asarray(s.get("angle", np.zeros(n)))
    s = {k: torch.as_tensor(np.asarray(v), device=x.device, dtype=x.dtype).view(-1, 1, 1, 1) for k, v in s.items()}
    at = ((torch.arange(96, device=x.device) + 0.5) / 96 * size.to(x.device)[:, None]).long()  # 96 x 96 spots tell how bright it is
    spots = x[torch.arange(n, device=x.device)[:, None, None], :, at[:, :, None], at[:, None, :]].flatten(1, 2)
    grey = spots @ torch.tensor([0.21, 0.72, 0.07]).to(x)
    top = torch.quantile(grey.float(), 0.98, 1, keepdim=True).to(x)
    mean = torch.minimum(grey, top).mean(1).clamp(min=1e-4)
    average = torch.minimum(spots, top[..., None]).mean(1)  # its white balance takes most of the lamp's colour away
    tint = torch.cat([1 + s["warm"], 1 + s["green"], 1 - s["warm"]], 1)
    x = x * (average.mean(1, keepdim=True) / average.clamp(min=1e-5))[:, :, None, None] ** s["balance"]
    x = x * tint * (0.17 * s["exposure"] / mean.view(-1, 1, 1, 1))
    x = shake(blur(x, s["soft"], 4), move, angle)
    grain = noise(h, w, [0.6] * n, np.array([0.6]), dice, x)
    stains = noise(h // 2, w // 2, patch / 2, np.linspace(0.6, 1.5, 8), dice, x)
    return develop(x, grain, stains / stains.std((1, 2, 3), keepdim=True), *(s[k] for k in ("noise", "curve", "contrast", "blotches", "colour", "sharpen", "quality")))


def develop(x, grain, stains, noise, curve, contrast, blotches, colour, sharpen, quality):
    """The second half of the webcam: grain, tone, blotches of colour, sharpening, JPEG. No dice, so that it can be compiled."""
    x = (x + noise * torch.sqrt(x.clamp(0, 1) * 0.6 + 0.02) * grain * 1.7).clamp(0, 1.6)
    x = torch.where(x > 0.8, 0.8 + 0.2 * torch.tanh((x - 0.8) / 0.2), x) ** (1 / curve)
    x = 0.45 + (x - 0.45) * contrast
    stains = F.interpolate(stains, scale_factor=2.0, mode="bilinear", align_corners=False)
    x = x + blotches * (1.3 - x.mean(1, keepdim=True).clamp(0, 1)) * (stains - stains.mean(1, keepdim=True))
    pale = x.mean(1, keepdim=True)
    x = pale + (x - pale) * colour
    x = x + sharpen * (x - blur(x, torch.full((x.shape[0],), 1.2, device=x.device), 5))
    return jpeg(x, quality.flatten())
