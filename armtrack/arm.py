"""The arm: where its parts and its points are for any joint angles."""
import json
from pathlib import Path

import mujoco
import numpy as np

ROBOT = Path(__file__).parent.parent / "robot"
FILE = ROBOT / "arm.xml"
JOINTS = ["base", "shoulder", "elbow", "forearm", "wrist", "tool", "gripper"]


class Arm:
    def __init__(self, file=FILE, points=ROBOT / "points.json"):
        self.model = mujoco.MjModel.from_xml_path(str(file))
        self.data = mujoco.MjData(self.model)
        self.low, self.high = self.model.jnt_range.T
        self.home = self.model.key("home").qpos.copy()
        points = json.loads(Path(points).read_text())
        self.names = [p["name"] for p in points]
        self.links = np.array([self.model.body(p["link"]).id for p in points])
        self.local = np.array([p["xyz"] for p in points])
        self.solid = [g for g in range(self.model.ngeom) if self.model.geom_group[g] == 2]
        self.far = {}  # the outermost corners of every mesh
        for k in {self.model.geom_dataid[g] for g in self.solid}:
            v = self.model.mesh_vert[self.model.mesh_vertadr[k]:][: self.model.mesh_vertnum[k]]
            self.far[k] = v[np.unique((v @ np.random.default_rng(0).normal(size=(60, 3)).T).argmax(0))]

    def set(self, q):
        self.data.qpos[:] = q
        mujoco.mj_forward(self.model, self.data)

    def outline(self):
        """Points on the outside of every part, to see whether the whole arm is in the picture. Call set(q) first."""
        d, m = self.data, self.model
        return np.concatenate([d.geom_xpos[g] + self.far[m.geom_dataid[g]] @ d.geom_xmat[g].reshape(3, 3).T for g in self.solid])

    def points(self, q, links=None, local=None):
        """Where the points are, in metres, in the frame of the base."""
        links = self.links if links is None else links
        local = self.local if local is None else local
        self.data.qpos[:] = q
        mujoco.mj_kinematics(self.model, self.data)
        turn = self.data.xmat[links].reshape(-1, 3, 3)
        return self.data.xpos[links] + np.einsum("nij,nj->ni", turn, local)

    def points_and_slopes(self, q, links=None, local=None):
        """The points, and how they move with each joint: (n, 3) and (n, 3, 7)."""
        links = self.links if links is None else links
        at = self.points(q, links, local)
        mujoco.mj_comPos(self.model, self.data)
        slopes = np.zeros((len(at), 3, self.model.nv))
        for i, (p, link) in enumerate(zip(at, links)):
            mujoco.mj_jac(self.model, self.data, slopes[i], None, p, link)
        return at, slopes

    def possible(self, q, tiles=False):
        """No part touches another part or goes below the table."""
        if tiles and q[2] < np.radians(-95):
            return False
        if q[4] < np.radians(-75) and abs(q[3]) > np.radians(45):
            return False
        self.set(q)
        if self.data.ncon:
            return False
        return self.points(q)[8:, 2].min() > 0.004

    def random_pose(self, rng, tiles=False):
        while True:
            q = rng.uniform(self.low, self.high)
            if self.possible(q, tiles):
                return q

    def visible(self, eye, targets):
        """Which targets the camera sees with no part in between. Call set(q) first."""
        seen = np.zeros(len(targets), bool)
        groups = np.array([0, 0, 1, 0, 0, 0], np.uint8)
        hit = np.zeros(1, np.int32)
        for i, p in enumerate(targets):
            way = p - eye
            far = np.linalg.norm(way)
            d = mujoco.mj_ray(self.model, self.data, eye, way / far, groups, 1, -1, hit)
            seen[i] = d < 0 or d > far - 0.0025
        return seen
