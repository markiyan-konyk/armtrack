"""From points in pictures to joint angles, and to the place of the camera.

The camera stands still while the arm moves, so all pictures share one camera. The angles we asked for
are only a first guess: they are pulled on gently (`trust`, in degrees) and may be far off."""
import cv2
import numpy as np

from .camera import project

JOINTS = 6  # the gripper has its own guess and is solved too, as number 7


def _turn(v):
    return cv2.Rodrigues(np.asarray(v, float))[0]


def _step(residual, slope, damping):
    a = slope.T @ slope
    return np.linalg.solve(a + damping * np.diag(np.diag(a) + 1e-9), -slope.T @ residual)


def _picture(arm, q, turn, eye, f, seen, weight, links=None, local=None):
    """How far the points are from where they were seen, and how that changes with camera and joints."""
    at, slopes = arm.points_and_slopes(q, links, local)
    c = (at - eye) @ turn.T
    z = np.maximum(c[:, 2], 0.02)
    p = f * c[:, :2] / z[:, None]
    d = np.zeros((len(at), 2, 3))
    d[:, 0, 0] = d[:, 1, 1] = f / z
    d[:, :, 2] = -p / z[:, None]
    r = p - seen
    size = np.linalg.norm(r, axis=1) * weight
    w = weight * np.where(size > 3, np.sqrt(3 / np.maximum(size, 1e-9)), 1)  # points that are far off count less
    cross = np.zeros((len(at), 3, 3))  # small turn of the camera
    cross[:, 0, 1], cross[:, 0, 2], cross[:, 1, 2] = c[:, 2], -c[:, 1], c[:, 0]
    cross -= cross.transpose(0, 2, 1)
    by_camera = np.concatenate([np.einsum("nij,njk->nik", d, cross), -np.einsum("nij,jk->nik", d, turn)], 2)
    by_joint = np.einsum("nij,jk,nkl->nil", d, turn, slopes)
    return (r * w[:, None]).ravel(), (by_camera * w[:, None, None]).reshape(-1, 6), (by_joint * w[:, None, None]).reshape(-1, arm.model.nv)


def angles(arm, seen, weight, asked, turn, eye, f, trust=15.0, rounds=30, links=None, local=None):
    """The joint angles in one picture, when the camera is known. `seen` is measured from the picture's middle."""
    pull = 1 / np.radians(trust)
    q, damping, best = asked.copy(), 1e-2, np.inf
    kept = q.copy()
    for _ in range(rounds):
        r, _, s = _picture(arm, q, turn, eye, f, seen, weight, links, local)
        r, s = np.r_[r, (q - asked) * pull], np.r_[s, np.eye(len(q)) * pull]
        cost = r @ r
        if cost < best:
            done = best - cost < 1e-6 * cost
            best, kept, damping = cost, q.copy(), max(damping / 4, 1e-6)
            if done:
                break
            step_from = (r, s)
        else:
            damping *= 6
        q = np.clip(kept + _step(*step_from, damping), arm.low - 0.3, arm.high + 0.3)
    return kept, best


def camera_from(arm, seen, weight, asked, f):
    """First guess of the camera from all points of all pictures, as if the angles we asked for were right."""
    solid = np.concatenate([arm.points(q) for q in asked])
    flat, w = seen.reshape(-1, 2), weight.ravel() > 0
    k = np.array([[f, 0, 0], [0, f, 0], [0, 0, 1.0]])
    ok, v, t, _ = cv2.solvePnPRansac(solid[w], flat[w].astype(float), k, None, iterationsCount=300, reprojectionError=60, flags=cv2.SOLVEPNP_EPNP)
    ok, v, t = cv2.solvePnP(solid[w], flat[w].astype(float), k, None, v, t, True, cv2.SOLVEPNP_ITERATIVE)
    turn = _turn(v)
    return turn, -turn.T @ t.ravel()


def everything(arm, seen, weight, asked, f, trust=15.0, rounds=60, start=None):
    """The camera and the joint angles of many pictures at once. Shapes: (pictures, points, 2), (pictures, points), (pictures, 7).

    Returns the angles, the camera (turn, eye) and the typical distance in pixels that is left: large means don't believe it.
    If the arm stands on something soft, give it one picture at a time: a base that rocks spoils a shared camera."""
    n, joints = len(seen), arm.model.nv
    turn, eye = start or camera_from(arm, seen, weight, asked, f)
    pull = 1 / np.radians(trust)
    q, damping, best = asked.copy(), 1e-2, np.inf
    for _ in range(rounds):
        parts = [_picture(arm, q[i], turn, eye, f, seen[i], weight[i]) for i in range(n)]
        cost = sum(r @ r for r, _, _ in parts) + (((q - asked) * pull) ** 2).sum()
        if cost < best:
            done = best - cost < 1e-6 * cost
            best, damping, kept = cost, max(damping / 4, 1e-6), (q.copy(), turn, eye)
            if done:
                break
            now = parts
        else:
            damping *= 6
        # solve the joints of each picture away, then the camera
        aa, ab = np.zeros((6, 6)), np.zeros(6)
        back = []
        for i, (r, sc, sq) in enumerate(now):
            h = sq.T @ sq + np.eye(joints) * pull**2
            h += damping * np.diag(np.diag(h))
            g = sq.T @ r + (kept[0][i] - asked[i]) * pull**2
            c = sc.T @ sq
            inverse = np.linalg.inv(h)
            aa += sc.T @ sc - c @ inverse @ c.T
            ab += sc.T @ r - c @ inverse @ g
            back.append((inverse, g, c))
        step = np.linalg.solve(aa + damping * np.diag(np.diag(aa) + 1e-9), -ab)
        q = np.stack([kept[0][i] - inv @ (g + c.T @ step) for i, (inv, g, c) in enumerate(back)])
        q = np.clip(q, arm.low - 0.3, arm.high + 0.3)
        turn, eye = _turn(step[:3]) @ kept[1], kept[2] + step[3:]
    q, turn, eye = kept
    left = np.concatenate([np.linalg.norm(project(arm.points(q[i]), turn, eye, f, (0, 0)) - seen[i], axis=1)[weight[i] > 0] for i in range(n)])
    return q, (turn, eye), float(np.median(left))


def blind(arm, seen, weight, f, starts=16, seed=0):
    """One picture, camera unknown, and nobody knows what the arm was asked to do. Tries several random poses and keeps
    the one that fits all points best. Poses the joints can't reach only if there is nothing else."""
    rng, best = np.random.default_rng(seed), (np.inf, None, None, np.inf)
    for _ in range(starts):
        try:
            q, camera, left = everything(arm, seen[None], weight[None], arm.random_pose(rng)[None], f, trust=90, rounds=40)
        except (cv2.error, np.linalg.LinAlgError):
            continue
        r = _picture(arm, q[0], *camera, f, seen, weight)[0]
        cost = r @ r + 1e3 * (np.maximum(arm.low - q[0], q[0] - arm.high).max() > np.radians(3))
        if cost < best[0]:
            best = cost, q[0], camera, left
    return best[1:]
