"""Very many simple pictures, fast, with the same answers as realistic.py.

  python render/quick.py simple 200000            all processor cores. Start it again after a crash: it carries on
  python render/quick.py simple_test 1000 900000 0      first number, and the share of cameras in the good zone

MuJoCo draws the arm and its cables under one to three lamps, in front of a plain or patterned floor and wall.
No shadow on the floor and no real light: that's what the realistic pictures are for.
Files are 384 x 384 and clean: put `webcam` on them while training, with scale = 384 / crop size. The first 100 are also saved with it."""
import json
import multiprocessing
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import cv2
import mujoco
import numpy as np

import cables
from backdrop import behind
from armtrack import camera
from armtrack.arm import FILE, Arm
from webcam import read_clean, webcam, write_clean

N = 384  # pixels of a file
PLUG = np.array([0.0071, 0.0039, 0.00135])  # half its size

arm = Arm()
spec = mujoco.MjSpec.from_file(str(FILE))
spec.worldbody.add_camera(name="webcam")
for k in range(3):
    spec.worldbody.add_light(name=f"lamp{k}", pos=[0, 0, 1], dir=[0, 0, -1])
model = spec.compile()
data = mujoco.MjData(model)
model.vis.quality.shadowsize, model.vis.quality.offsamples = 4096, 0  # drawn twice as big and made smaller
model.light_type[:] = mujoco.mjtLightType.mjLIGHT_SPOT
model.light_cutoff[:] = 14  # a narrow cone, so that the shadows are sharp
model.vis.map.shadowscale = 0.95
model.vis.quality.numslices, model.vis.quality.numstacks = 10, 6
cam = model.camera("webcam").id
show = mujoco.MjvOption()
show.geomgroup[:] = [0, 0, 1, 0, 0, 0]


def smooth(path, rounds=2):
    for _ in range(rounds):
        a, b = path[:-1] * 0.75 + path[1:] * 0.25, path[:-1] * 0.25 + path[1:] * 0.75
        path = np.concatenate([path[:1], np.stack([a, b], 1).reshape(-1, 3), path[-1:]])
    return path


def apart(p, q, a, b):
    """The smallest distance between the line p-q and each of the lines a-b."""
    u, v, w = q - p, b - a, p - a
    uu, uv, vv, uw, vw = u @ u, v @ u, np.maximum((v * v).sum(1), 1e-12), w @ u, (v * w).sum(1)
    s = np.clip((uv * vw - vv * uw) / np.maximum(uu * vv - uv ** 2, 1e-15), 0, 1)
    t = np.clip((uv * s + vw) / vv, 0, 1)
    s = np.clip((uv * t - uw) / uu, 0, 1)
    return np.linalg.norm(w + s[:, None] * u - t[:, None] * v, axis=1)


def behind_cable(eye, at, wires, plugs):
    """Which points have a wire or a plug in front of them."""
    a, b = (np.concatenate([p[c] for p, *_ in wires]) for c in (slice(None, -1), slice(1, None)))
    thick = np.concatenate([[r] * (len(p) - 1) for p, r, _ in wires])
    hidden = np.zeros(len(at), bool)
    for k, p in enumerate(at):
        end = p - 0.003 * (p - eye) / np.linalg.norm(p - eye)
        hidden[k] = (apart(eye, end, a, b) < thick).any()
        for middle, axes, _ in plugs:
            start, way = (eye - middle) @ axes, (end - eye) @ axes
            sides = np.sort(np.stack([(-PLUG - start) / way, (PLUG - start) / way]), 0)
            hidden[k] |= max(sides[0].max(), 0) < min(sides[1].min(), 1)
    return hidden


def add_cables(scene, rng):
    wires, plugs, chosen = cables.paths(arm, rng)
    wires = [(smooth(path), radius, shade) for path, radius, shade in wires]
    for path, radius, shade in wires:
        for a, b in zip(path[:-1], path[1:]):
            g = scene.geoms[scene.ngeom]
            mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.zeros(9), np.array([*np.array(shade) ** (1 / 2.2), 1], np.float32))
            mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, radius, a, b)
            scene.ngeom += 1
    for middle, axes, shade in plugs:
        mujoco.mjv_initGeom(scene.geoms[scene.ngeom], mujoco.mjtGeom.mjGEOM_BOX, PLUG, middle, axes.flatten(), np.array([*np.array(shade) ** (1 / 2.2), 1], np.float32))
        scene.ngeom += 1
    return chosen, wires, plugs


def light_up(rng):
    """One to three lamps in any direction, warm to cold, hard to dim."""
    on = rng.integers(1, 4)
    chosen = []
    for k in range(3):
        lamp = model.light(f"lamp{k}")
        a, u = rng.uniform(0, 2 * np.pi), np.arcsin(rng.uniform(0.14, 1))
        lamp.pos[:] = 1.5 * np.array([np.cos(a) * np.cos(u), np.sin(a) * np.cos(u), np.sin(u)])
        lamp.dir[:] = -lamp.pos / 1.5
        warm = rng.uniform(0, 1)
        power = rng.uniform(0.35, 1.05) * (1 if k == 0 else rng.uniform(0.1, 0.7)) if k < on else 0.0
        lamp.diffuse[:] = power * np.array([1, 0.86 + 0.14 * warm, 0.65 + 0.35 * warm])
        lamp.specular[:] = 0.3 * lamp.diffuse
        if k < on:
            chosen.append(dict(name="lamp", around=float(np.degrees(a)) % 360, up=float(np.degrees(u)), power=float(power)))
    model.vis.headlight.ambient[:], model.vis.headlight.diffuse[:] = np.exp(rng.uniform(np.log(0.05), np.log(0.35))), rng.uniform(0, 0.2)
    return dict(mood=f"{on} lamps", main=max(chosen, key=lambda c: c["power"]), all=chosen)


def draw_arm(rng, draw, zone=0.6):
    """A random pose, camera and light. Returns the cut-out in linear light, how much of each pixel is arm, and what was chosen."""
    q = arm.random_pose(rng)
    data.qpos[:] = q
    f = camera.focal(rng.normal(55, 1.5))
    at = arm.points(q)
    arm.set(q)
    whole = arm.outline()
    eye, turn, spot = camera.random_front_camera(rng, whole, f, **camera.zone(rng, zone))
    p = camera.project(whole, turn, eye, f)
    size = int(np.clip(np.ptp(p, 0).max() * rng.uniform(1.1, 1.7), 96, camera.HEIGHT))
    corner = (p.min(0) + p.max(0)) / 2 - size / 2 + rng.uniform(-0.08, 0.08, 2) * size
    corner = np.clip(corner, p.max(0) + 4 - size, p.min(0) - 4)
    left, top = (int(v) for v in np.clip(corner, 0, [camera.WIDTH - size, camera.HEIGHT - size]))

    model.cam_pos[cam] = eye
    mujoco.mju_mat2Quat(model.cam_quat[cam], (turn.T @ np.diag([1.0, -1, -1])).flatten())
    lights = light_up(rng)
    grey = np.exp(rng.uniform(np.log(0.1), np.log(0.5)))
    model.mat("printed").rgba[:3] = grey ** (1 / 2.2) * rng.normal(1, 0.02, 3)
    mujoco.mj_forward(model, data)
    arm.set(q)
    draw.update_scene(data, "webcam", show)
    chosen, wires, plugs = add_cables(draw.scene, rng)
    for c in draw.scene.camera:  # draw only the cut-out
        near = c.frustum_near / f
        c.frustum_top, c.frustum_bottom = -near * (top - camera.HEIGHT / 2), -near * (top + size - camera.HEIGHT / 2)
        c.frustum_center, c.frustum_width = near * (left + size / 2 - camera.WIDTH / 2), 0
    photo = draw.render().astype(np.float32) / 255
    depth = np.zeros(photo.shape[:2], np.float32)
    mujoco.mjr_readPixels(None, depth, draw._rect, draw._mjr_context)
    full = (np.abs(depth[::-1] - EMPTY) > 1e-6).astype(np.float32)
    small = [cv2.resize(x, (N, N), interpolation=cv2.INTER_AREA) for x in (photo ** 2.2 * full[..., None], full)]
    arm.set(q)
    seen = arm.visible(eye, at) & ~behind_cable(eye, at, wires, plugs)
    return small[0], small[1], dict(q=q, eye=eye, turn=turn, f=float(f), crop=[left, top, size], points=camera.project(at, turn, eye, f), visible=seen, camera=spot, cables=chosen, lights=lights, grey=float(grey))


EMPTY = 0.0  # depth where nothing was drawn: MuJoCo counts backwards


def work(part, parts, out, count, first, zone, done):
    cv2.setNumThreads(1)
    draw = mujoco.Renderer(model, 2 * N, 2 * N, max_geom=20000)
    file = out / f"answers.{part}.jsonl"
    with open(file, "a") as answers:
        for i in range(first + part, first + count, parts):
            name = f"clean/{i // 1000:03d}/{i:06d}.jpg"
            if name in done:
                continue
            rng = np.random.default_rng([7, i])
            photo, full, a = draw_arm(rng, draw, zone)
            kind = "plain" if rng.random() < 0.15 else "patterned"
            window = i // 400 * 200  # neighbours share a stock of patterns, so that most are drawn only once
            back = behind(rng, a, N, kind, (window, window + 200))
            light = photo * np.exp(rng.normal(0, 0.3)) + (1 - full[..., None]) * back * np.exp(rng.normal(0, 0.4))
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            write_clean(out / name, light)
            if i < first + 100:
                cv2.imwrite(str(out / f"{i:06d}.jpg"), webcam(read_clean(out / name), rng, scale=N / a["crop"][2])[0])
            answers.write(json.dumps(dict(
                picture=name, clean=name, joints=a["q"].round(5).tolist(), eye=a["eye"].round(5).tolist(), turn=a["turn"].round(6).tolist(), focal=round(a["f"], 2),
                crop=a["crop"], points=a["points"].round(2).tolist(), visible=a["visible"].astype(int).tolist(), camera={k: round(float(v), 3) for k, v in a["camera"].items()},
                scene=dict(place="simple", background=kind, cables=a["cables"], arm=dict(grey=a["grey"]), lights=a["lights"])), default=float) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "simple")
    count, first = (int(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((2, 100), (3, 0)))
    zone = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6
    out.mkdir(parents=True, exist_ok=True)
    parts, begin = int(os.environ.get("WORKERS", min(12, os.cpu_count()))), time.time()
    done = {json.loads(line)["picture"] for f in out.glob("answers.*.jsonl") for line in open(f)}
    many = [multiprocessing.Process(target=work, args=(k, parts, out, count, first, zone, done)) for k in range(parts)]
    for w in many:
        w.start()
    for w in many:
        w.join()
    if any(w.exitcode for w in many):
        sys.exit("A worker crashed. Start the same command again: it carries on")
    print(f"{count} pictures in {time.time() - begin:.0f} seconds")
