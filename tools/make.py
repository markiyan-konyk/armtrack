"""Draws all the picture sets of the plan, one after the other. Start it again after a crash or a restart: it carries on.

  python tools/make.py              everything, in this order
  python tools/make.py simple       only one set, or several names
  python tools/make.py status       what is there already

Needs the graphics card for itself. BLENDERS=2 draws with two Blenders at once, if that turns out to be faster."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

GENERAL, HOME = "desk=6,floor=5,outside=1", "home_floor=1,home_desk=1"
SETS = dict(  # name: (program, how many, first number, places, share of cameras in the good zone)
    simple=("quick", 200000, 0, "", 0.6),
    simple_test=("quick", 1000, 900000, "", 0),
    val=("realistic", 1000, 800000, GENERAL, 0),        # to choose with
    test=("realistic", 1000, 900000, GENERAL, 0),       # looked at only at the end
    realistic=("realistic", 20000, 0, GENERAL, 0.6),
    home_test=("realistic", 500, 950000, HOME, 0),
    home=("realistic", 5000, 100000, HOME, 0.6),
    dome=("realistic", 4160, 2000000, "dome=1", 0),     # the angle test, render/dome.py: 104 directions, 40 poses
)
BLENDER = "uv run --no-project --python 3.13 --with bpy --with mujoco --with opencv-python-headless --with numpy render/realistic.py".split()
CHUNK, FREE = 200, 15  # pictures for one start of Blender, and gigabytes that stay free
OUT = Path("pictures")


def lines(folder):
    return sum(1 for f in (*folder.glob("answers*.jsonl"), *folder.glob("thrown.jsonl")) for _ in open(f))


def status():
    for name, (_, many, *_) in SETS.items():
        print(f"{name:12s} {min(lines(OUT / name), many):7d} of {many}")


def enough_space():
    free = shutil.disk_usage(".").free / 1e9
    if free < FREE:
        sys.exit(f"Only {free:.0f} GB free: stopped")


def draw(name):
    kind, many, first, places, zone = SETS[name]
    folder, begin, before = OUT / name, time.time(), lines(OUT / name)
    if before >= many:
        return
    enough_space()
    if kind == "quick":
        for k in range(0, many, 20000):
            enough_space()
            subprocess.run([sys.executable, "render/quick.py", str(folder), str(min(20000, many - k)), str(first + k), str(zone)], check=True)
            print(name, lines(folder), "of", many, flush=True)
        return
    todo, running, tries = list(range(first, first + many, CHUNK)), [], {}
    have = {int(str(json.loads(line)["picture"]).split(".")[0]) for f in ("answers.jsonl", "thrown.jsonl") if (folder / f).exists() for line in open(folder / f)}
    todo = [k for k in todo if any(i not in have for i in range(k, min(k + CHUNK, first + many)))]
    while todo or running:
        while todo and len(running) < int(os.environ.get("BLENDERS", 1)):
            enough_space()
            k = todo.pop(0)
            log = open(OUT / f"{name}.log", "a")
            running.append((k, subprocess.Popen([*BLENDER, str(folder), str(min(CHUNK, first + many - k)), str(k), places, str(zone)], stdout=log, stderr=log)))
        time.sleep(1)
        for k, p in list(running):
            if p.poll() is None:
                continue
            running.remove((k, p))
            if p.returncode:
                tries[k] = tries.get(k, 0) + 1
                if tries[k] > 2:
                    sys.exit(f"{name}: pictures from {k} on crash three times. See {OUT / name}.log")
                todo.insert(0, k)
            now = lines(folder)
            each = (time.time() - begin) / max(now - before, 1)
            print(f"{name}: {now} of {many}, {each:.1f} s each, {each * (many - now) / 3600:.1f} hours left", flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] == ["status"]:
        status()
    else:
        for name in sys.argv[1:] or SETS:
            draw(name)
        status()
