"""The training code, without a graphics card and without the folder pictures/."""
import json

import cv2
import numpy as np
import pytest
import torch

from learning import heat, webcam_gpu
from learning.data import Batches, held_out, move, prepare, read, redraw
from learning.nets import Heatmaps, Upsample, find, loss
from learning.score import angles_score, one, points_score, weights


def a_set(folder, numbers, simple=True, size=200, side=200):
    (folder / "clean").mkdir(parents=True)
    rng = np.random.default_rng(0)
    with open(folder / "answers.jsonl", "w") as f:
        for n in numbers:
            name = f"clean/{n:06d}.jpg"
            cv2.imwrite(str(folder / name), rng.integers(0, 255, (side, side, 3), np.uint8))
            points = rng.uniform(50, 150, (36, 2)) + [300, 100]
            f.write(json.dumps(dict(picture=name, clean=name, scene=dict(place="simple" if simple else "desk"), points=points.tolist(), visible=[1] * 36, crop=[300, 100, size],
                                    focal=1400.0, joints=[0.0] * 7, eye=[1, 0, 0], turn=np.eye(3).tolist())) + "\n")
        f.write('{"picture": "clean/half')  # still being written
    return folder


def test_reads_a_set_that_grows(tmp_path):
    a = read(a_set(tmp_path, [5, 3, 4]))
    assert a["number"].tolist() == [3, 4, 5] and a["points"].shape == (3, 36, 2)


def test_test_pictures_are_noticed(tmp_path):
    a = read(a_set(tmp_path / "a", [1, 199999, 900000, 900999, 901000]))
    assert held_out(a).tolist() == [False, False, True, True, False]
    a = read(a_set(tmp_path / "b", [1, 800000, 900000, 950000, 100000], simple=False))
    assert held_out(a).tolist() == [False, False, True, True, True]


def test_batches_depend_only_on_the_step(tmp_path):
    sets = [read(a_set(tmp_path / "a", range(10))), read(a_set(tmp_path / "b", range(7), simple=False))]
    one_, two = Batches(sets, [0.75, 0.25], 8, 1), Batches(sets, [0.75, 0.25], 8, 1)
    assert one_.many.tolist() == [6, 2]
    first = [one_.pick(k) for k in range(12)]
    assert [two.pick(k) for k in (11, 4, 7)] == [first[k] for k in (11, 4, 7)]
    assert sorted(i for k in range(5) for s, i in first[k] if s == 0) == sorted(list(range(10)) * 3)  # each once before any comes again


def test_points_move_with_the_picture():
    """White dots on black: after turning, shifting and zooming they must be where the points say."""
    rng = np.random.default_rng(1)
    n, crop, size = 6, torch.tensor([200.0, 300, 400, 200, 300, 400]), 256
    points = torch.from_numpy(rng.uniform(0.25, 0.75, (n, 4, 2)).astype(np.float32)) * crop[:, None, None]
    x = torch.zeros(n, 3, 400, 400)
    v, u = torch.meshgrid(torch.arange(400) + 0.5, torch.arange(400) + 0.5, indexing="ij")
    for i in range(n):
        for k in range(3):
            x[i, k] = torch.exp(-((u - points[i, k, 0]) ** 2 + (v - points[i, k, 1]) ** 2) / 18)
    m, t = move(points, crop, size, torch.linspace(-0.6, 0.6, n), torch.linspace(0.8, 1.3, n), torch.linspace(-0.1, 0.1, 2 * n).view(n, 2))
    y, p = redraw(x, m, t, size, torch.zeros(n, 3, 1, 1)), points @ m.transpose(1, 2) + t[:, None]
    assert p.min() > 0 and p.max() < size
    v, u = torch.meshgrid(torch.arange(size) + 0.5, torch.arange(size) + 0.5, indexing="ij")
    for i in range(n):
        for k in range(3):
            w = y[i, k] / y[i, k].sum()
            assert abs((w * u).sum() - p[i, k, 0]) < 0.05 and abs((w * v).sum() - p[i, k, 1]) < 0.05


def test_a_whole_batch(tmp_path):
    batches = Batches([read(a_set(tmp_path, range(8), side=384))], [1], 4, 1)
    x, p, v = prepare(batches[2], 128, 1, device="cpu")
    again, *_ = prepare(batches[2], 128, 1, device="cpu")
    assert x.shape == (4, 3, 128, 128) and 0 <= x.min() and x.max() <= 1 and p.min() > 0 and p.max() < 128 and torch.equal(x, again)


def test_webcam_is_the_original():
    """Same settings, same picture: brightness, colours and fine grain."""
    from webcam import webcam
    rng = np.random.default_rng(2)
    light = cv2.resize(np.exp(rng.normal(-2, 1, (12, 12, 3))).astype(np.float32), (256, 256), interpolation=cv2.INTER_CUBIC).clip(0.001, 3)
    for seed in range(6):
        old, s = webcam(light, np.random.default_rng(seed))
        assert set(webcam_gpu.settings(rng, 2)) - {"angle"} == set(s), "render/webcam.py has other settings now: change webcam_gpu.py too"
        if s["move"]:
            continue
        new = webcam_gpu.webcam(torch.from_numpy(light).permute(2, 0, 1)[None], torch.tensor([256]), {k: np.array([v]) for k, v in s.items()}, np.random.default_rng(seed))
        old, new = old[:, :, ::-1].astype(np.float32), new[0].permute(1, 2, 0).numpy() * 255
        soft = [cv2.GaussianBlur(x, (0, 0), 6) for x in (old, new)]
        fine = [(x - cv2.GaussianBlur(x, (0, 0), 1.5)).std() for x in (old, new)]
        assert np.abs(soft[0] - soft[1]).mean() < 1.5 and 0.93 < fine[1] / fine[0] < 1.07


def test_finds_the_middle_of_a_spot():
    size, points = 384, torch.rand(2, 36, 2) * 300 + 40
    g = (torch.arange(96) + 0.5) * 4
    maps = -((g[None, None, None, :] - points[..., 0, None, None]) ** 2 + (g[None, None, :, None] - points[..., 1, None, None]) ** 2) / (2 * 6 ** 2)
    place, off = find(maps, size)
    assert (place - points).norm(dim=-1).max() < 0.02 and off.max() < 1.5
    two = torch.maximum(maps, maps.roll(20, 3))  # two possible places, 80 pixels apart
    assert find(two, size)[1].median() > 20


def test_right_maps_have_the_lowest_loss():
    points, seen = torch.rand(2, 36, 2) * 300 + 40, torch.ones(2, 36, dtype=bool)
    maps = torch.zeros(2, 36, 96, 96, requires_grad=True)
    opt = torch.optim.Adam([maps], 0.5)
    for _ in range(150):
        opt.zero_grad()
        loss(maps, points, seen, 384).backward()
        opt.step()
    assert (find(maps.detach(), 384)[0] - points).norm(dim=-1).max() < 0.5


def test_neck_and_head():
    assert Heatmaps(32)(Upsample([64, 128], 3, 32)([torch.rand(1, 64, 24, 24), torch.rand(1, 128, 12, 12)])).shape == (1, 36, 96, 96)


def test_true_points_give_true_angles():
    from armtrack import camera
    from armtrack.arm import Arm
    from learning.score import MIDDLE
    arm, rng, f = Arm(), np.random.default_rng(5), camera.focal()
    q = arm.random_pose(rng)
    p = arm.points(q)
    eye, turn, _ = camera.random_front_camera(rng, p, f, far=(0.5, 0.8), up=(15, 50))
    arm.set(q)
    off = np.where(arm.visible(eye, p), 1.0, 1e6)
    found, _, hand = one((camera.project(p, turn, eye, f) - MIDDLE, weights(off[None])[0], f, q))
    a = dict(joints=q[None], points=camera.project(p, turn, eye, f)[None], crop=np.array([[0, 0, 384]]), visible=arm.visible(eye, p)[None])
    assert angles_score(found[None], np.array([hand]), a)[1]["main"] < 0.1 and hand < 1
    assert points_score(a["points"], a, 384)[1]["median"] == 0


def test_heat():
    now = [60, 70]
    w = heat.Watch.__new__(heat.Watch)
    w.look, w.since, w.hot, w.highest = lambda: tuple(now), None, False, [0, 0]
    w.step(0)
    now[0] = 90
    w.step(10)
    w.step(60)
    assert not w.hot
    now[0] = 80
    w.step(65)
    now[1] = 99
    w.step(70)
    w.step(129)
    assert not w.hot
    w.step(130)
    assert w.hot and w.highest == [90, 99] and not w.blind.__func__(type("", (), dict(seen=heat.time.time())))
    now[:] = [None, None]
    w.seen = 0
    w.step(200)
    assert w.blind()


@pytest.mark.parametrize("shares, batch", [([0.5, 0.5], 32), ([0.9, 0.1], 32), ([1, 1, 1], 32)])
def test_shares(shares, batch, tmp_path):
    a = dict(number=np.arange(5))
    assert Batches([a] * len(shares), shares, batch, 0).many.sum() == batch
