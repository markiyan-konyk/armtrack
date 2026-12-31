"""The wires: nine servo cables of three wires each, their extension plugs, USB and power."""
import mujoco
import numpy as np

CHAIN = ["shoulder_link", "upper_arm_link", "elbow_link", "forearm_link", "wrist_link", "hand_link"]
# spots along the back of every link where a cable passes, in the link's own frame. The back is +z when the arm lies flat
BACK = {"hand_link": [(0.006, 0.024)], "wrist_link": [(-0.002, 0.030)], "forearm_link": [(0.022, 0.022), (0.004, 0.030)],
        "elbow_link": [(-0.004, 0.034)], "upper_arm_link": [(0.030, 0.020), (0.006, 0.022)], "shoulder_link": [(-0.034, 0.018)]}
# servo, link, plug on the board, needs an extension
SERVOS = [("base_servo", "base_link", 8, False), ("shoulder_servos_0", "upper_arm_link", 7, False), ("shoulder_servos_1", "upper_arm_link", 6, False),
          ("elbow_servo", "upper_arm_link", 5, False), ("elbow_servo_r", "upper_arm_link", 4, False), ("forearm_servo", "elbow_link", 3, False),
          ("wrist_servo", "forearm_link", 2, True), ("tool_servo", "wrist_link", 1, True), ("gripper_servo", "hand_link", 0, True)]
EXIT = np.array([0.0062, 0, -0.0155])  # where the cable leaves a servo, in the frame of servo.stl


def in_mesh(model, mesh, point):
    """From the frame of an STL file to the frame MuJoCo gives its mesh."""
    k, turned = model.mesh(mesh).id, np.zeros(9)
    mujoco.mju_quat2Mat(turned, model.mesh_quat[k])
    return (np.asarray(point, float) - model.mesh_pos[k]) @ turned.reshape(3, 3)


def paths(arm, rng, mess=None):
    """Where every wire runs. Returns wires (path, radius, colour), plugs (middle, axes, colour) and how messy it is."""
    data, model = arm.data, arm.model
    drawn = float(rng.beta(1.6, 2.2))  # 0: neatly tied, 1: a jungle
    mess = drawn if mess is None else mess
    side = rng.choice([-1, 1]) * rng.uniform(0, 0.012)
    wires = {"brown": [], "red": [], "orange": []}
    black, white = (0.02, 0.02, 0.022), (0.75, 0.74, 0.7)
    plugs, tails = [], []

    def on(link, x, y, z):
        i = model.body(link).id
        return data.xpos[i] + data.xmat[i].reshape(3, 3) @ np.array([x, y, z])

    for number, (servo, link, plug, extended) in enumerate(SERVOS):
        g = model.geom(servo).id
        turn = data.geom_xmat[g].reshape(3, 3)
        start = data.geom_xpos[g] + turn @ in_mesh(model, "servo", EXIT)
        away = turn @ (in_mesh(model, "servo", EXIT + [0.02, 0, 0]) - in_mesh(model, "servo", EXIT)) / 0.02
        flat = turn @ (in_mesh(model, "servo", EXIT + [0, 0.02, 0]) - in_mesh(model, "servo", EXIT)) / 0.02
        path = [start, start + away * rng.uniform(0.007, 0.011), start + away * rng.uniform(0.010, 0.020) + rng.normal(0, 0.002 + 0.005 * mess, 3)]
        lane = side + (number - 4) * 0.0022 * (1 - 0.5 * mess)
        if link != "base_link":
            for name in reversed(CHAIN[:CHAIN.index(link) + 1]):
                for x, z in BACK[name]:
                    if name == link and name in ("hand_link", "wrist_link") and rng.random() < 0.5:
                        continue
                    lift = z + abs(rng.normal(0, 0.003 + 0.012 * mess))
                    path.append(on(name, x + rng.normal(0, 0.002 + 0.006 * mess), lane + rng.normal(0, 0.001 + 0.007 * mess), lift))
                if name in ("elbow_link", "shoulder_link") and rng.random() < 0.3 + 0.6 * mess:  # some spare length so the joint can turn
                    path.append(path[-1] + np.array([-rng.uniform(0.01, 0.02 + 0.03 * mess), rng.normal(0, 0.012), rng.uniform(-0.01, 0.02)]))
            path.append(np.array([-0.045 + rng.normal(0, 0.006), lane * 1.5 + rng.normal(0, 0.006), 0.060 + rng.uniform(0, 0.02 * mess)]))
        else:
            path = [np.array([-0.035, rng.normal(0, 0.006), 0.036]), np.array([-0.05, rng.normal(0, 0.008), 0.036])]
        for _ in range(rng.integers(1, 4 + int(3 * mess))):  # what is left over lies in the open bay, or sticks out of it
            path.append(np.array([rng.uniform(-0.108, -0.045), rng.uniform(-0.026, 0.026), rng.uniform(0.02, 0.05 + 0.035 * mess)]))
        top = data.geom_xpos[model.geom(f"servo_plugs_{plug}").id] + [0, 0, 0.007]
        path += [top + [rng.normal(0, 0.003), rng.normal(0.006, 0.003), 0.018 + 0.008 * rng.random()], top + [0, 0, 0.006], top]
        path = np.array(path)
        path[3:-3, 2] = np.maximum(path[3:-3, 2], 0.006)
        for k, name in enumerate(wires):
            across = np.outer(np.linspace(1, 0, len(path)), flat) + np.outer(np.linspace(0, 1, len(path)), [0, 1.0, 0])
            wires[name].append(path + (k - 1) * 0.00125 * across)
        if extended:  # the plug and socket where the extension begins
            i = rng.integers(3, max(4, len(path) - 5))
            way = path[i + 1] - path[i]
            way /= np.linalg.norm(way)
            other = np.cross(way, [0.3, 0.5, 0.8])
            other /= np.linalg.norm(other)
            for shift, shade in ((-0.0072, black), (0.0072, black if rng.random() < 0.5 else white)):
                plugs.append(((path[i] + path[i + 1]) / 2 + way * shift, np.stack([way, other, np.cross(way, other)], 1), shade))
    shades = dict(brown=(0.10, 0.035, 0.015), red=(0.45, 0.012, 0.01), orange=(0.72, 0.20, 0.01))
    for name in wires:
        shades[name] = tuple(np.array(shades[name]) * rng.uniform(0.7, 1.4))

    # USB and power leave through the wall at the back and lie on the table
    def tail(start, radius, shade):
        p = [np.array(start), np.array(start) + [-0.02, 0, 0]]
        way = np.array([-1.0, rng.normal(0, 0.5)])
        spot = p[-1][:2]
        for _ in range(rng.integers(3, 7)):
            way = way / np.linalg.norm(way) + rng.normal(0, 0.45, 2)
            spot = spot + way / np.linalg.norm(way) * rng.uniform(0.04, 0.12)
            p.append(np.array([*spot, radius]))
        tails.append((np.array(p), radius, shade))
    tail((-0.118, 0.0195, 0.0155), 0.0019, tuple(rng.choice([(0.02, 0.02, 0.02), (0.7, 0.7, 0.7), (0.02, 0.08, 0.35)])))
    y = rng.uniform(-0.011, -0.006)
    tail((-0.118, y, 0.012), 0.0012, (0.4, 0.01, 0.01))
    tail((-0.118, y - 0.003, 0.012), 0.0012, black)
    wires = [(path, 0.00062, shades[name]) for name in wires for path in wires[name]] + tails
    return wires, plugs, dict(mess=mess, side=float(side))


def draw(arm, rng, mess=None):
    """In Blender."""
    import blend as b
    wires, plugs, chosen = paths(arm, rng, mess)
    looks, pale, yellow = {}, rng.uniform(0.05, 0.35), rng.uniform(1, 1.7)
    for path, radius, shade in wires:
        if radius > 0.001:  # USB and power run on until they leave the picture
            way = path[-1] - path[-2]
            for _ in range(8):
                way = way / np.linalg.norm(way) * 0.12 + np.array([*rng.normal(0, 0.05, 2), 0])
                path = np.concatenate([path, [path[-1] + way]])
        else:
            shade = np.array(shade) * [1, yellow, 1]
            shade = tuple(shade * (1 - pale) + shade.mean() * pale)
        looks.setdefault((radius, shade), []).append(path)
    for (radius, shade), same in looks.items():
        b.tube(same, radius, b.material(shade, rng.uniform(0.3, 0.6)))
    for middle, axes, shade in plugs:
        plug = b.box((0.0142, 0.0078, 0.0027), (0, 0, 0), b.material(shade, 0.45), round_=0.0003)
        plug.matrix_world, plug.name = b.pose(axes, middle), "plug"
    return chosen
