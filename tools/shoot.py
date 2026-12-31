"""Take photos with the webcam, exactly as the network will get them.

  python tools/shoot.py private/photos/desk

Space takes a photo, L locks the brightness, Q stops. Keep the arm and the camera still: a photo is the average of 12 pictures,
which removes most of the grain. How grainy a single picture is goes into noise.csv, to set `noise` in render/webcam.py."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np

out = Path(sys.argv[1] if len(sys.argv) > 1 else "private/photos")
found = [f.parent for f in Path("/sys/class/video4linux").glob("video*/name") if "C270" in f.read_text() and (f.parent / "index").read_text().strip() == "0"]
if len(sys.argv) < 3 and not found:
    sys.exit("No C270 found. Plug it in, or give the number of another camera after the folder")
source = sys.argv[2] if len(sys.argv) > 2 else found[0].name[5:]
out.mkdir(parents=True, exist_ok=True)
camera = cv2.VideoCapture(int(source) if source.isdigit() else source)
camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
taken, locked = 0, False
while True:
    ok, picture = camera.read()
    if not ok:
        sys.exit("No picture from the camera")
    if picture.shape[:2] != (720, 1280):
        sys.exit(f"The camera gives {picture.shape[1]} x {picture.shape[0]}, not 1280 x 720")
    shown = picture.copy()
    cv2.putText(shown, f"{taken} photos{'   brightness locked' if locked else ''}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (60, 220, 60), 2)
    cv2.imshow("space: photo   L: lock brightness   Q: stop", shown)
    key = cv2.waitKey(1) & 0xFF
    if key == ord(" "):
        name = time.strftime(f"%m%d_%H%M%S_{taken:03d}.png")
        many = np.stack([picture] + [camera.read()[1] for _ in range(11)]).astype(np.float32)
        middle, grain = many.mean(0), many.std(0, ddof=1)
        cv2.imwrite(str(out / name), middle.round().astype(np.uint8))
        with open(out / "noise.csv", "a") as table:  # typical grain in dark, middle and bright parts, 0..255
            parts = [(middle >= a) & (middle < a + 85) for a in (0, 85, 170)]
            table.write(",".join([name] + [f"{np.sqrt((grain[p] ** 2).mean()):.2f}" if p.any() else "" for p in parts]) + "\n")
        moved = np.abs(cv2.GaussianBlur(many[-1] - many[0], (0, 0), 3)).max()
        print(name, "something moved, take it again" if moved > 25 else "ok")
        taken += 1
    elif key == ord("l"):
        locked = not locked
        now = camera.get(cv2.CAP_PROP_EXPOSURE)
        camera.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1 if locked else 3)
        if locked:
            camera.set(cv2.CAP_PROP_EXPOSURE, now)
    elif key == ord("q"):
        break
print(f"{taken} photos in {out}")
