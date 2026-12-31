"""The webcam: its lens, where it stands, and where things show up in its picture."""
import numpy as np

WIDTH, HEIGHT = 1280, 720
SHOULDER = np.array([0.0, 0.0, 0.080])


def focal(diagonal_view=55.0):
    """Focal length in pixels. A Logitech C270 is listed with a 55 degree diagonal view: measure yours."""
    return np.hypot(WIDTH, HEIGHT) / 2 / np.tan(np.radians(diagonal_view) / 2)


def look(eye, target, roll=0.0):
    """Room to camera (3x3): x to the right, y down, z forward, as in OpenCV."""
    z = (target - eye) / np.linalg.norm(target - eye)
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    c, s = np.cos(roll), np.sin(roll)
    return np.stack([c * x + s * y, c * y - s * x, z])


def project(points, turn, eye, f, middle=(WIDTH / 2, HEIGHT / 2)):
    seen = (points - eye) @ turn.T
    return f * seen[:, :2] / seen[:, 2:] + middle


GOOD = dict(around=(-70, 70), up=(15, 60))  # where the joints are easiest to read, and where people put a webcam


def zone(rng, share):
    """`share` of the cameras in the good zone, the others anywhere in front."""
    return GOOD if rng.random() < share else {}


def random_front_camera(rng, whole, f, around=(-90, 90), up=(0, 85), far=(0.35, 1.0), margin=12):
    """Somewhere on the front half of a sphere around the shoulder, with the whole arm in the picture.

    `whole` are points that must all be visible in the frame, for example the corners of every part."""
    while True:
        a, u = np.radians(rng.uniform(*around)), np.arcsin(rng.uniform(*np.sin(np.radians(up))))
        distance = np.exp(rng.uniform(*np.log(far)))
        eye = SHOULDER + distance * np.array([np.cos(u) * np.cos(a), np.cos(u) * np.sin(a), np.sin(u)])
        if eye[2] < 0.03:
            continue
        for _ in range(20):
            target = SHOULDER + rng.normal(0, 0.12 * distance, 3)
            turn = look(eye, target, np.radians(rng.normal(0, 4)))
            seen = (whole - eye) @ turn.T
            if seen[:, 2].min() < 0.05:
                continue
            p = project(whole, turn, eye, f)
            fits = np.ptp(p, 0).max() < 0.93 * HEIGHT  # the square around the arm must fit too
            if fits and p.min() > margin and p[:, 0].max() < WIDTH - margin and p[:, 1].max() < HEIGHT - margin:
                return eye, turn, dict(around=np.degrees(a), up=np.degrees(u), distance=distance)
