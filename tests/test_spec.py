"""The published spec must say what the code does."""
import inspect
import re
from pathlib import Path

from armtrack import camera
from armtrack.arm import Arm

ROOT = Path(__file__).parent.parent
SPEC, DRAW, WEBCAM = ((ROOT / f).read_text() for f in ("docs/spec.md", "render/realistic.py", "render/webcam.py"))


def test_limits():
    for name in ("CLEAR", "COVERED"):
        assert re.search(rf"^{name} = ([\d.]+)", SPEC, re.M)[1] == re.search(rf"^{name} = ([\d.]+)", DRAW, re.M)[1]


def test_camera():
    d = {k: v.default for k, v in inspect.signature(camera.random_front_camera).parameters.items()}
    assert (d["around"], d["up"], d["far"], d["margin"]) == ((-90, 90), (0, 85), (0.35, 1.0), 12)
    for text in ("−90° to 90°", "0° to 85°", "0.35 to 1.0 m", "12 pixels"):
        assert text in SPEC


def test_drawing():
    assert "b.start(8)" in DRAW and "8 samples" in SPEC
    assert camera.GOOD == dict(around=(-70, 70), up=(15, 60)) and "70° to either side, 15° to 60° up" in SPEC


def test_webcam():
    for text, code in (("0.45 to 1.0 px", "uniform(0.45, 1.0)"), ("1.2 to 3 px", "uniform(1.2, 3)"), ("0.2% to 1.1%", "np.log(0.002), np.log(0.011)"),
                       ("1.9 to 2.5", "uniform(1.9, 2.5)"), ("0 to 1.8", "uniform(0, 1.8)"), ("30% to 95%", "uniform(0.3, 0.95)"), ("0.15% to 1.2%", "np.log(0.0015), np.log(0.012)"), ("55 to 92", "integers(55, 93)"), ("1.0 to 1.5", "uniform(1.0, 1.5)"), ("0.5 to 1.05", "uniform(0.5, 1.05)"), ("12% of the pictures", "rng.random() < 0.12")):
        assert text in SPEC and code in WEBCAM


def test_arm():
    arm = Arm()
    assert len(arm.names) == 36 and "36 fixed points" in SPEC
    assert abs(arm.model.body_mass.sum() - 0.581) < 0.001 and "581 g" in SPEC


def test_light():
    moods = eval(re.search(r"^MOODS = (.*)$", (ROOT / "render/rooms.py").read_text(), re.M)[1])
    assert abs(sum(moods.values()) - 1) < 1e-9
    for name, share in moods.items():
        assert f"| {name} | {100 * share:.0f}% |" in SPEC


def test_sets_never_share_a_picture():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from make import SETS
    for program in ("quick", "realistic"):
        parts = sorted((first, first + many) for p, many, first, *_ in SETS.values() if p == program)
        assert all(a[1] <= b[0] for a, b in zip(parts, parts[1:]))
