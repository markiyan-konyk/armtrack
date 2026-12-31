import numpy as np

from armtrack import camera, solve
from armtrack.arm import Arm

arm = Arm()


def test_size():
    """The CAD says: shoulder 80 mm up, reach 144 mm to the end of the fingers."""
    at = dict(zip(arm.names, arm.points(np.zeros(7))))
    assert abs(max(p[0] for p in at.values()) - 0.144) < 0.002
    assert abs(arm.model.body("shoulder_link").pos[2] + arm.model.body("upper_arm_link").pos[2] - 0.080) < 1e-6


def test_slopes():
    q = arm.random_pose(np.random.default_rng(1))
    at, slopes = arm.points_and_slopes(q)
    for j in range(7):
        step = np.zeros(7)
        step[j] = 1e-5
        assert np.allclose((arm.points(q + step) - at) / 1e-5, slopes[:, :, j], atol=1e-4)


def test_camera_is_in_front():
    rng = np.random.default_rng(2)
    for _ in range(50):
        p = arm.points(arm.random_pose(rng))
        eye, turn, _ = camera.random_front_camera(rng, p, camera.focal())
        assert eye[0] >= -1e-9 and eye[2] > 0
        seen = camera.project(p, turn, eye, camera.focal())
        assert seen.min() > 0 and (seen < [camera.WIDTH, camera.HEIGHT]).all()


def test_finds_camera_and_angles():
    """20 pictures, asked angles up to 20 degrees wrong, points 1.5 pixels off."""
    rng = np.random.default_rng(3)
    f = camera.focal()
    true = np.array([arm.random_pose(rng) for _ in range(20)])
    eye, turn, _ = camera.random_front_camera(rng, np.concatenate([arm.points(q) for q in true]), f, far=(0.5, 0.8), up=(15, 50))
    seen = np.array([camera.project(arm.points(q), turn, eye, f, (0, 0)) for q in true]) + rng.normal(0, 1.5, (20, len(arm.names), 2))
    weight = np.zeros(seen.shape[:2])
    for i, q in enumerate(true):
        arm.set(q)
        weight[i] = arm.visible(eye, arm.points(q)) / 1.5
    asked = true + np.radians(rng.uniform(-20, 20, 7))
    found, (_, where), left = solve.everything(arm, seen, weight, asked, f)
    assert np.linalg.norm(where - eye) < 0.01
    assert np.degrees(np.abs(found - true)[:, :6]).mean() < 2
    assert left < 3


def test_one_picture_without_a_guess():
    rng, f, good = np.random.default_rng(4), camera.focal(), 0
    for i in range(10):
        q = arm.random_pose(rng)
        p = arm.points(q)
        eye, turn, _ = camera.random_front_camera(rng, p, f, far=(0.5, 0.8), up=(15, 50))
        arm.set(q)
        weight = arm.visible(eye, p) / 1.5
        found, _, _ = solve.blind(arm, camera.project(p, turn, eye, f, (0, 0)) + rng.normal(0, 1.5, (len(p), 2)), weight, f, seed=i)
        good += np.degrees(np.abs(found - q)[:6]).mean() < 4
    assert good >= 9
