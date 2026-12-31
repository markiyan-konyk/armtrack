"""Realistic webcam pictures of the arm, with the right answers. Run from the repo folder:

  uv run --no-project --python 3.13 --with bpy --with mujoco --with opencv-python-headless --with numpy render/realistic.py out 100

Options after that: first picture (default 0), the mix of places, for example desk=6,floor=5,outside=1,
and the share of cameras in the good zone (default 0.6). For test pictures use 0: evenly spread cameras.
Picture number i always comes out the same, so a crash or a second computer can just carry on.

out/00000.jpg is the square around the arm, at the webcam's own pixel size. out/clean holds the same without the webcam: `webcam.read_clean`
and `webcam` make a new version of it every time it is trained on. out/answers.jsonl has one line for each picture.
Pictures that a person couldn't read, or with something in front of the arm, are thrown away: out/thrown.jsonl says which and why."""
import json
import os
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import bpy
import cv2
import mujoco
import numpy as np

import blend as b
import cables
import dome
import more
import rooms
from armtrack import camera
from armtrack.arm import Arm
from webcam import webcam, write_clean

out = Path(sys.argv[1] if len(sys.argv) > 1 else "pictures")
count, first = (int(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((2, 10), (3, 0)))
mix = dict(p.split("=") for p in (sys.argv[4] if len(sys.argv) > 4 else "desk=6,floor=5,outside=1").split(","))
mix = {k: float(v) for k, v in mix.items()}
ZONE = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
CLEAR = 4.5  # below this the arm drowns in the dark or in the grain
COVERED = 0.25  # more of the arm than this behind a box or a mug: thrown away
LOST = 0.25  # second round only: more of the points than this in pure black or burnt white
DOME = "dome" in mix  # the angle test: dome.py says where the camera stands
MORE = not DOME and all(k in more.PLACES for k in mix)  # the second round: more.py
if DOME or MORE:
    rooms.MOODS = (dome if DOME else more).MOODS
rooms.PLACES.update(more.PLACES)

scene = b.start(8)  # light samples per pixel: 32 looks the same and takes three times as long
arm = Arm()
model, data = arm.model, arm.data
scene.render.resolution_x, scene.render.resolution_y = camera.WIDTH, camera.HEIGHT
scene.render.use_border = scene.render.use_crop_to_border = True

meshes = {}
for g in arm.solid:
    k = model.geom_dataid[g]
    if k not in meshes:
        v = model.mesh_vert[model.mesh_vertadr[k]:][: model.mesh_vertnum[k]]
        f = model.mesh_face[model.mesh_faceadr[k]:][: model.mesh_facenum[k]]
        meshes[k] = (v, f)


def bolts():
    steel = b.material((0.6, 0.6, 0.62), 0.3, 1.0)
    for g in arm.solid:
        if model.mesh(model.geom_dataid[g]).name == "servo" and model.geom(g).name != "base_servo":
            turn = data.geom_xmat[g].reshape(3, 3)
            tilt = turn @ np.stack([cables.in_mesh(model, "servo", e) - cables.in_mesh(model, "servo", (0, 0, 0)) for e in np.eye(3)], 1)
            for x in (0.00845, -0.01945):
                bolt = b.cylinder(0.0019, 0.0015, (0, 0, 0), steel, 16)
                bolt.matrix_world, bolt.name = b.pose(tilt, data.geom_xpos[g] + turn @ cables.in_mesh(model, "servo", (x, 0, -0.0032))), "bolt"


def labels(rng):
    """The stickers on the servos: purple on Mark's old ones, with a dark bar. Other colours too, and a third has none."""
    if rng.random() < 0.33:
        return None
    purple = rng.random() < 0.6
    page = np.broadcast_to(b.colour(rng, (0.12, 0.5), (0.55, 0.9), (0.8, 0.93)) if purple else b.colour(rng, (0.05, 0.8), (0, 0.8)), (48, 96, 3)).astype(np.float32).copy()
    ink = rng.uniform(0.5, 0.9) if page.mean() < 0.4 else 0.03
    cv2.rectangle(page, (12, 17), (84, 32), [float(rng.choice([0.008, 0.008, 0.6]))] * 3, -1)
    for y in (6, 11, 38, 43):  # print too small to read
        at = int(rng.integers(6, 20))
        while at < 84:
            cv2.line(page, (at, y), (at + int(rng.integers(2, 9)), y), [ink] * 3, 2)
            at += int(rng.integers(6, 16))
    paper, both = b.picture(page, rough=rng.uniform(0.15, 0.5), true_colours=True), rng.random() < 0.6
    where, swap, back = b.nodes(paper, "TexCoord", "SeparateXYZ", "CombineXYZ")
    b.link(paper, where, "Generated", swap, 0)
    b.link(paper, swap, "X", back, "X")
    b.link(paper, swap, "Z", back, "Y")
    b.link(paper, back, "Vector", b.pixels_of(paper), "Vector")
    wide, high, z = rng.uniform(0.017, 0.0218), rng.uniform(0.007, 0.013), rng.uniform(-0.0118, -0.0098)
    for g in arm.solid:
        if model.mesh(model.geom_dataid[g]).name != "servo":
            continue
        turn = data.geom_xmat[g].reshape(3, 3)
        tilt = turn @ np.stack([cables.in_mesh(model, "servo", e) - cables.in_mesh(model, "servo", (0, 0, 0)) for e in np.eye(3)], 1)
        for side in (-1, 1) if both else (rng.choice([-1, 1]),):
            label, crooked = b.box((wide, 0.0003, high), (0, 0, 0), paper), rng.normal(0, 0.03)
            c, s = np.cos(crooked), np.sin(crooked)
            label.matrix_world = b.pose(tilt @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]), data.geom_xpos[g] + turn @ cables.in_mesh(model, "servo", (-0.0055, side * 0.0061, z)))
            label.name = "bolt"
    return "purple" if purple else "other"


def draw_arm(rng, fixed=None):
    grey, tint = np.exp(rng.uniform(np.log(0.15), np.log(0.6))), rng.normal(1, 0.025, 3) * [1, 1, rng.uniform(1, 1.12)]
    grey = fixed or grey
    body = np.array([(0.012, 0.012, 0.013), (0.045, 0.030, 0.014), (0.040, 0.034, 0.022), (0.018, 0.024, 0.022)][rng.integers(0, 4)]) * rng.uniform(0.5, 1.5)  # black, or smoky brown and green
    smoky = b.grain(b.material(rough=rng.uniform(0.1, 0.45)), body * 0.5, body * 1.4, (1, 1, 1), 3, rng.uniform(90, 220))  # hints of what is inside
    plastic = b.bumpy(b.material(grey * tint, rng.uniform(0.55, 0.9), shine=0.35), 1, 0.6, 0.0003, (3, 3, 3300))  # layer lines
    looks = dict(printed=plastic, servo=smoky, horn=b.material([rng.uniform(0.6, 0.85)] * 3, 0.4),
                 pca=b.material((0.01, 0.04, 0.22), 0.35), nano=b.material((0.01, 0.06, 0.2), 0.35), breadboard=b.material([0.75] * 3, 0.5), plug=b.material([0.012] * 3, 0.5))
    for g in arm.solid:
        name = model.geom(g).name
        where = b.pose(data.geom_xmat[g].reshape(3, 3), data.geom_xpos[g])
        b.solid(name, *meshes[model.geom_dataid[g]], looks[model.mat(model.geom_matid[g]).name], where, smooth=True)
    bolts()
    return dict(grey=float(grey), labels=labels(rng))


def in_the_way(eye, at, shown):
    """Which of the shown points are behind a cable, and which behind something else in the room."""
    ready, mine = bpy.context.evaluated_depsgraph_get(), {model.geom(g).name for g in arm.solid}
    cable, thing = np.zeros(len(at), bool), np.zeros(len(at), bool)
    for k in np.flatnonzero(shown):
        ray = at[k] - eye
        far = np.linalg.norm(ray)
        hit, *_, what, _ = scene.ray_cast(ready, eye.tolist(), (ray / far).tolist(), distance=float(far - 0.003))
        name = what.name.split(".")[0] if hit else ""
        cable[k], thing[k] = name in ("wire", "plug"), hit and name not in mine and name not in ("wire", "plug", "bolt")
    return cable, thing


(out / "clean").mkdir(parents=True, exist_ok=True)
done = set()
for f in ("answers.jsonl", "thrown.jsonl"):
    for line in open(out / f) if (out / f).exists() else ():
        try:
            done.add(json.loads(line)["picture"])
        except ValueError:
            pass  # half written in a power cut
answers, thrown = open(out / "answers.jsonl", "a"), open(out / "thrown.jsonl", "a")
about = dict(command=sys.argv[1:], seed=[2026, "picture number"], samples=scene.cycles.samples, zone=ZONE, clear=CLEAR, covered=COVERED, mix=mix, blender=bpy.app.version_string,
             mujoco=mujoco.__version__, numpy=np.__version__, opencv=cv2.__version__, commit=os.popen("git rev-parse --short HEAD 2>/dev/null").read().strip(), when=time.strftime("%Y-%m-%d %H:%M"))
with open(out / "about.jsonl", "a") as file:
    print(json.dumps(about), file=file)
begin, unclear, covered = time.time(), 0, 0
for i in range(first, first + count):
    if f"{i:05d}.jpg" in done or i in done:
        continue  # drawn already: just start it again after a crash
    tile, pose = dome.which(i) if DOME else (None, None)
    rng = np.random.default_rng([2026, dome.FIRST, pose] if DOME else [2026, i])
    b.clean()
    q = arm.random_pose(rng)
    arm.set(q)
    f = camera.focal(55 if DOME else rng.normal(55, 1.5))
    whole = arm.outline()
    eye, turn, spot = dome.place(tile, whole, f) if DOME else camera.random_front_camera(rng, whole, f, **camera.zone(rng, ZONE))
    more.arm, rooms.eye = whole, eye
    place = str(rng.choice(list(mix), p=np.array(list(mix.values())) / sum(mix.values())))
    chosen = rooms.PLACES["home_desk" if DOME else place](rng)
    chosen["arm"] = draw_arm(rng, dome.GREY if DOME else None)
    chosen["cables"] = cables.draw(arm, rng, dome.MESS if DOME else None)

    # the square to draw: the whole arm with some room around it, never outside the webcam's picture
    p = camera.project(whole, turn, eye, f)
    size = int(np.clip(np.ptp(p, 0).max() * rng.uniform(1.1, 1.7), 96, camera.HEIGHT))
    corner = (p.min(0) + p.max(0)) / 2 - size / 2 + rng.uniform(-0.08, 0.08, 2) * size
    corner = np.clip(corner, p.max(0) + 4 - size, p.min(0) - 4)
    left, top = (int(v) for v in np.clip(corner, 0, [camera.WIDTH - size, camera.HEIGHT - size]))
    r = scene.render
    in_ = 0.25 if MORE else 0  # a quarter pixel inwards: the first round sits on the edge, where Blender sometimes rounds to the wrong row
    r.border_min_x, r.border_max_x = (left + in_) / camera.WIDTH, (left + size + in_) / camera.WIDTH
    r.border_min_y, r.border_max_y = 1 - (top + size - in_) / camera.HEIGHT, 1 - (top - in_) / camera.HEIGHT

    arm.set(q)
    at = arm.points(q)
    arm.set(q)
    seen, shown = camera.project(at, turn, eye, f), arm.visible(eye, at) > 0
    bpy.context.view_layer.update()
    cable, thing = in_the_way(eye, at, shown)
    if DOME:
        chosen.update(tile=tile, pose=pose, covered=round(float(thing.sum() / max(shown.sum(), 1)), 2))
    elif thing.sum() > COVERED * shown.sum():
        covered += 1
        print(json.dumps(dict(picture=i, why="covered", share=round(float(thing.sum() / shown.sum()), 2), place=place)), file=thrown, flush=True)
        continue
    shown &= ~(cable | thing)

    see = b.put("webcam", bpy.data.cameras.new("webcam"), b.pose(turn.T @ np.diag([1.0, -1, -1]), eye))
    see.data.angle = 2 * np.arctan(camera.WIDTH / 2 / f)
    see.data.clip_start = 0.01
    scene.camera = see
    scene.cycles.seed = i
    r.filepath = f"/tmp/armtrack_{os.getpid()}.exr"
    bpy.ops.render.render(write_still=True)
    drawn = bpy.data.images.load(r.filepath)
    light = np.empty(4 * drawn.size[0] * drawn.size[1], np.float32)
    drawn.pixels.foreach_get(light)
    light = light.reshape(drawn.size[1], drawn.size[0], 4)[::-1, :, :3]
    bpy.data.images.remove(drawn)
    if MORE and light.shape[:2] != (size, size):
        sys.exit(f"Picture {i} came out {light.shape[:2]}, not {size}")
    if MORE:
        chosen["level"] = float(np.mean(light))  # how bright the room really is: the files don't show it
    dark = dict(exposure=float(rng.uniform(0.35, 0.9))) if MORE and chosen["lights"]["mood"] in ("night", "dim") else {}  # a webcam can't turn a dark room bright
    photo, look = webcam(light, rng, (seen - [left, top])[shown], fixed=dome.WEBCAM if DOME else dark)
    if (look["clear"] < CLEAR or MORE and look["lost"] > LOST) and not DOME:
        unclear += 1
        print(json.dumps(dict(picture=i, why="not readable", clear=round(look["clear"], 2), lost=round(look["lost"], 2), place=place, **({"mood": chosen["lights"]["mood"]} if MORE else {}))), file=thrown, flush=True)
        continue
    write_clean(out / "clean" / f"{i:05d}.jpg", light)
    cv2.imwrite(str(out / f"{i:05d}.jpg"), photo, [cv2.IMWRITE_JPEG_QUALITY, 95])

    answers.write(json.dumps(dict(
        picture=f"{i:05d}.jpg", clean=f"clean/{i:05d}.jpg", joints=q.round(5).tolist(), eye=eye.round(5).tolist(), turn=turn.round(6).tolist(), focal=round(float(f), 2),
        crop=[left, top, size], points=seen.round(2).tolist(), visible=shown.astype(int).tolist(),
        camera={k: round(float(v), 3) for k, v in spot.items()}, scene=chosen, webcam=look), default=float) + "\n")
    answers.flush()
print(f"{count - unclear - covered} pictures in {time.time() - begin:.0f} seconds, drawn by the {scene.cycles.device}. Thrown away: {unclear} not readable, {covered} with something in front")
