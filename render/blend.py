"""Small helpers around Blender: shapes, materials, and cleaning up between pictures."""
import bpy
import cv2
import numpy as np
from mathutils import Matrix

made = []  # everything that belongs to one picture only


def start(samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 5
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "16"
    scene.render.use_persistent_data = False
    scene.world = bpy.data.worlds.new("world")
    cards = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            cards.compute_device_type = kind
            cards.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in cards.devices):
            for d in cards.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            scene.cycles.denoising_use_gpu = True
            break
    return scene


def clean():
    while made:
        bpy.data.objects.remove(made.pop())
    for kind in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.materials, bpy.data.images):
        for block in list(kind):
            if block.users == 0:
                kind.remove(block)


def pose(turn, at):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = turn, at
    return Matrix(m.tolist())


def about_z(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def put(name, data, where=None, keep=False):
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    if where is not None:
        thing.matrix_world = where
    if not keep:
        made.append(thing)
    return thing


def solid(name, corners, faces, look, where=None, keep=False, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, c)) for c in corners], [], [tuple(map(int, f)) for f in faces])
    mesh.materials.append(look)
    if smooth:  # round surfaces look round, edges stay sharp
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=np.radians(28))
    return put(name, mesh, where, keep)


def box(size, middle, look, angle=0.0, about=(0, 0, 0), round_=0.0):
    """A box of `size` with its middle at `middle`, all turned by `angle` around the point `about`."""
    x, y, z = np.array(size) / 2
    corners = np.array([[a, b, c] for a in (-x, x) for b in (-y, y) for c in (-z, z)])
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    turn = about_z(angle)
    thing = solid("box", corners, faces, look, pose(turn, np.array(about) + turn @ np.array(middle)))
    if round_:
        edge = thing.modifiers.new("round", "BEVEL")
        edge.width, edge.segments = round_, 3
    return thing


def cylinder(radius, height, middle, look, sides=48):
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.stack([radius * np.cos(a), radius * np.sin(a)], 1)
    corners = [(*p, z) for z in (-height / 2, height / 2) for p in ring]
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    faces += [tuple(range(sides - 1, -1, -1)), tuple(range(sides, 2 * sides))]
    return solid("cylinder", corners, faces, look, pose(np.eye(3), middle), smooth=True)


def lying(radius, height, middle, look, angle):
    """A cylinder on its side: a wheel, a pen, a roll."""
    thing = cylinder(radius, height, (0, 0, 0), look)
    thing.matrix_world = pose(about_z(angle) @ np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), middle)
    return thing


def ball(size, middle, look, angle=0.0, about=(0, 0, 0), low=-1.0, sides=24):
    """A squashed ball `size` big, cut flat at the height `low` (-1 bottom, 0 half)."""
    a, u = np.linspace(0, 2 * np.pi, sides, endpoint=False), np.linspace(np.arcsin(low), np.pi / 2, 9)
    corners = [(np.cos(v) * np.cos(t) * size[0] / 2, np.cos(v) * np.sin(t) * size[1] / 2, np.sin(v) * size[2] / 2) for v in u for t in a]
    faces = [(r * sides + i, r * sides + (i + 1) % sides, (r + 1) * sides + (i + 1) % sides, (r + 1) * sides + i) for r in range(8) for i in range(sides)]
    faces.append(tuple(range(sides - 1, -1, -1)))
    turn = about_z(angle)
    return solid("ball", corners, faces, look, pose(turn, np.array(about) + turn @ np.array(middle)), smooth=True)


def tube(points, radius, look):
    """A bent wire through soft control points."""
    curve = bpy.data.curves.new("wire", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = "3D", radius, 2, 6
    curve.materials.append(look)
    for path in points:
        line = curve.splines.new("NURBS")
        line.points.add(len(path) - 1)
        for p, xyz in zip(line.points, path):
            p.co = (*map(float, xyz), 1)
        line.use_endpoint_u, line.order_u = True, 4
    return put("wire", curve)


def material(colour=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, shine=0.5, name="look"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*map(float, colour), 1)
    b.inputs["Roughness"].default_value = float(rough)
    b.inputs["Metallic"].default_value = float(metal)
    b.inputs["Specular IOR Level"].default_value = float(shine)
    return m


def nodes(m, *kinds):
    return [m.node_tree.nodes.new("ShaderNode" + k) for k in kinds]


def link(m, a, out, b, into):
    m.node_tree.links.new(a.outputs[out], b.inputs[into])


def pixels_of(m):
    return next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")


def bumpy(m, scale, strength, distance=0.0005, stretch=(1, 1, 1)):
    where, size, noise, bump = nodes(m, "TexCoord", "Mapping", "TexNoise", "Bump")
    size.inputs["Scale"].default_value = stretch
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 6
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, distance
    link(m, where, "Object", size, "Vector")
    link(m, size, "Vector", noise, "Vector")
    link(m, noise, "Fac", bump, "Height")
    link(m, bump, "Normal", m.node_tree.nodes["Principled BSDF"], "Normal")
    return m


def smudged(m, much=0.15, scale=6):
    """Shine that isn't even: wiped tables, fingerprints, dust."""
    b = m.node_tree.nodes["Principled BSDF"]
    where, noise, to = nodes(m, "TexCoord", "TexNoise", "MapRange")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Distortion"].default_value = scale, 4, 0.5
    rough = b.inputs["Roughness"].default_value
    to.inputs["From Min"].default_value, to.inputs["From Max"].default_value = 0.35, 0.65
    to.inputs["To Min"].default_value, to.inputs["To Max"].default_value = max(0.05, rough - much), min(1, rough + much)
    link(m, where, "Object", noise, "Vector")
    link(m, noise, "Fac", to, "Value")
    link(m, to, "Result", b, "Roughness")
    return m


def grain(m, dark, light, stretch, detail=8, scale=5.0, turn=0.0):
    """Wood: long streaks between two colours."""
    where, size, noise, ramp = nodes(m, "TexCoord", "Mapping", "TexNoise", "ValToRGB")
    size.inputs["Scale"].default_value = stretch
    size.inputs["Rotation"].default_value = (0, 0, turn)
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, detail
    noise.inputs["Distortion"].default_value = 0.4
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.7
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*map(float, dark), 1), (*map(float, light), 1)
    link(m, where, "Object", size, "Vector")
    link(m, size, "Vector", noise, "Vector")
    link(m, noise, "Fac", ramp, "Fac")
    link(m, ramp, "Color", m.node_tree.nodes["Principled BSDF"], "Base Color")
    return m


def _lay_flat(m, start, out, size):
    """Lay the picture of a material flat over `size` = (length along x, width along y) in metres, around the object's middle."""
    fit, swap, back = nodes(m, "Mapping", "SeparateXYZ", "CombineXYZ")
    fit.inputs["Scale"].default_value, fit.inputs["Location"].default_value = (1 / size[1], 1 / size[0], 1), (0.5, 0.5, 0)
    link(m, start, out, swap, 0)
    link(m, swap, "Y", back, "X")
    link(m, swap, "X", back, "Y")
    link(m, back, "Vector", fit, "Vector")
    link(m, fit, "Vector", pixels_of(m), "Vector")


def woven(pixels, size, thread=0.0045, mottled=0.7, deep=0.003, stretch=1.0, turn=0.0):
    """Cloth or a rug with a pattern: every loop of thread has one colour, its own brightness and a dark edge."""
    m = picture(pixels, rough=0.95, true_colours=True)
    b, show = m.node_tree.nodes["Principled BSDF"], pixels_of(m)
    b.inputs["Specular IOR Level"].default_value = 0.15
    where, lay, loops, one = nodes(m, "TexCoord", "Mapping", "TexVoronoi", "SeparateColor")
    lay.inputs["Rotation"].default_value, lay.inputs["Scale"].default_value = (0, 0, float(turn)), (1, float(stretch), 1)
    loops.inputs["Scale"].default_value, loops.inputs["Randomness"].default_value = 1 / thread, 0.9
    curl, bend, curled = nodes(m, "TexNoise", "VectorMath", "VectorMath")  # curled threads, not round pebbles
    curl.inputs["Scale"].default_value, curl.inputs["Detail"].default_value = 0.7 / thread, 2
    bend.operation = "MULTIPLY_ADD"
    bend.inputs[1].default_value, bend.inputs[2].default_value = (thread * 3.2,) * 3, (-thread * 1.6,) * 3
    link(m, where, "Object", lay, "Vector")
    link(m, lay, "Vector", curl, "Vector")
    link(m, curl, "Color", bend, 0)
    link(m, lay, "Vector", curled, 0)
    link(m, bend, "Vector", curled, 1)
    link(m, curled, "Vector", loops, "Vector")
    link(m, loops, "Color", one, "Color")
    # the pattern is read a little off, thread by thread, so its edges are as ragged as the thread
    noise, wobble, cell, add = nodes(m, "TexNoise", "VectorMath", "VectorMath", "VectorMath")
    noise.inputs["Scale"].default_value = 0.5 / thread
    wobble.operation, cell.operation = "MULTIPLY_ADD", "SNAP"
    wobble.inputs[1].default_value, wobble.inputs[2].default_value = (thread * 1.1,) * 3, (-thread * 0.55,) * 3
    cell.inputs[1].default_value = (thread / 2, thread / 2, 10)
    link(m, where, "Object", noise, "Vector")
    link(m, noise, "Color", wobble, 0)
    link(m, where, "Object", cell, 0)
    link(m, cell, "Vector", add, 0)
    link(m, wobble, "Vector", add, 1)
    _lay_flat(m, add, "Vector", size)
    # brightness: a little more than half from the loop, the rest from its fibres
    split, fibre, half, both, bright = nodes(m, "MapRange", "TexNoise", "MapRange", "Math", "MapRange")
    split.interpolation_type = "SMOOTHSTEP"
    split.inputs["From Min"].default_value, split.inputs["From Max"].default_value = 0.25, 0.95
    fibre.inputs["Scale"].default_value, fibre.inputs["Detail"].default_value = 2.5 / thread, 2
    half.inputs["From Min"].default_value, half.inputs["From Max"].default_value, half.inputs["To Max"].default_value = 0.36, 0.64, 0.5
    both.operation = "MULTIPLY_ADD"
    both.inputs[1].default_value = 0.5
    bright.inputs["To Min"].default_value, bright.inputs["To Max"].default_value = 1 - mottled, 1 + 1.7 * mottled
    link(m, one, "Red", split, "Value")
    link(m, where, "Object", fibre, "Vector")
    link(m, fibre, "Fac", half, "Value")
    link(m, split, "Result", both, 0)
    link(m, half, "Result", both, 2)
    link(m, both, "Value", bright, "Value")
    less, lift, hollow, dark, bump = nodes(m, "MixRGB", "MixRGB", "MapRange", "MixRGB", "Bump")
    less.inputs["Color2"].default_value = (1, 1, 1, 1)  # pale thread is more even than dark thread
    link(m, show, "Color", less, "Fac")
    link(m, bright, "Result", less, "Color1")
    for n in (lift, dark):
        n.blend_type = "MULTIPLY"
        n.inputs["Fac"].default_value = 1
    link(m, show, "Color", lift, "Color1")
    link(m, less, "Color", lift, "Color2")
    hollow.inputs["From Min"].default_value, hollow.inputs["From Max"].default_value = 0.35, 0.8
    hollow.inputs["To Min"].default_value, hollow.inputs["To Max"].default_value = 1, 0.3
    link(m, loops, "Distance", hollow, "Value")
    link(m, lift, "Color", dark, "Color1")
    link(m, hollow, "Result", dark, "Color2")
    link(m, dark, "Color", b, "Base Color")
    round_, = nodes(m, "MapRange")  # every loop is a little hill
    round_.interpolation_type = "SMOOTHSTEP"
    round_.inputs["From Min"].default_value, round_.inputs["From Max"].default_value = 0, 0.8
    round_.inputs["To Min"].default_value, round_.inputs["To Max"].default_value = 1, 0
    link(m, loops, "Distance", round_, "Value")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.9, deep * 1.5
    link(m, round_, "Result", bump, "Height")
    link(m, bump, "Normal", b, "Normal")
    return m


def flat_print(pixels, size, rough):
    """The same without thread: foil, paper, tiles, a printed mat. Edges are drawn finer first, so that no pixels of the pattern show."""
    pixels = pixels.astype(np.float32)
    for _ in range(2 if max(pixels.shape) < 700 else 1):
        pixels = cv2.medianBlur(cv2.resize(pixels, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR), 5)
    m = picture(pixels, rough=rough, true_colours=True)
    _lay_flat(m, nodes(m, "TexCoord")[0], "Object", size)
    return m


def planks(wide, long, dark, light, gap=0.0006, rough=0.25, turn=0.0, grain_size=1.0):
    """A floor of boards: every board has its own shade and its own grain."""
    m = material(rough=rough)
    where, lay, board, seam, shift, move, streak, pores, ramp, pore, over, shade, tone, joint, bump = nodes(
        m, "TexCoord", "Mapping", "TexBrick", "TexBrick", "VectorMath", "VectorMath", "TexNoise", "TexNoise", "ValToRGB", "ValToRGB", "MixRGB", "MapRange", "MixRGB", "MixRGB", "Bump")
    lay.inputs["Rotation"].default_value = (0, 0, float(turn))
    link(m, where, "Object", lay, "Vector")
    for n in (board, seam):
        n.offset, n.offset_frequency, n.squash = 0.37, 3, 1
        n.inputs["Scale"].default_value, n.inputs["Brick Width"].default_value, n.inputs["Row Height"].default_value = 1, float(long), float(wide)
        link(m, lay, "Vector", n, "Vector")
    board.inputs["Mortar Size"].default_value, seam.inputs["Mortar Size"].default_value = 0, float(gap)
    board.inputs["Color1"].default_value, board.inputs["Color2"].default_value = (0, 0, 0, 1), (1, 1, 1, 1)
    shift.operation = "SCALE"
    shift.inputs["Scale"].default_value = 37
    link(m, board, "Color", shift, 0)
    link(m, lay, "Vector", move, 0)
    link(m, shift, "Vector", move, 1)
    for n, stretch, scale, detail, twist in ((streak, (1.3, 16, 1), 2.2 / grain_size, 5, 1.6), (pores, (6, 260, 1), 2.0, 3, 0.2)):
        size, = nodes(m, "Mapping")
        size.inputs["Scale"].default_value = stretch
        link(m, move, "Vector", size, "Vector")
        link(m, size, "Vector", n, "Vector")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = scale, detail, twist
    rings, = nodes(m, "Math")  # repeat the soft noise a few times: this makes the rings of the tree
    rings.operation = "PINGPONG"
    rings.inputs[1].default_value = 0.055
    link(m, streak, "Fac", rings, 0)
    for n, a, z, x, y in ((ramp, 0.0, 0.055, dark, light), (pore, 0.36, 0.52, (0.65,) * 3, (1,) * 3)):
        n.color_ramp.elements[0].position, n.color_ramp.elements[1].position = a, z
        n.color_ramp.elements[0].color, n.color_ramp.elements[1].color = (*map(float, x), 1), (*map(float, y), 1)
    link(m, rings, "Value", ramp, "Fac")
    link(m, pores, "Fac", pore, "Fac")
    for n in (over, tone, joint):
        n.blend_type = "MULTIPLY"
        n.inputs["Fac"].default_value = 1
    link(m, ramp, "Color", over, "Color1")
    link(m, pore, "Color", over, "Color2")
    shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = 0.7, 1.3
    link(m, board, "Color", shade, "Value")
    link(m, over, "Color", tone, "Color1")
    link(m, shade, "Result", tone, "Color2")
    seam.inputs["Color1"].default_value = seam.inputs["Color2"].default_value = (1, 1, 1, 1)
    seam.inputs["Mortar"].default_value = (0.15, 0.12, 0.1, 1)
    link(m, tone, "Color", joint, "Color1")
    link(m, seam, "Color", joint, "Color2")
    b = m.node_tree.nodes["Principled BSDF"]
    link(m, joint, "Color", b, "Base Color")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.12, 0.0006
    link(m, pore, "Color", bump, "Height")
    link(m, bump, "Normal", b, "Normal")
    return m


def picture(pixels, glow=0.0, rough=0.4, true_colours=False):
    """A material that shows an image (height, width, 3; 0..1), and glows if it's a screen. `true_colours`: the pixels are linear."""
    h, w = pixels.shape[:2]
    image = bpy.data.images.new("image", w, h, float_buffer=False)
    if true_colours:
        image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.dstack([pixels[::-1], np.ones((h, w))]).astype(np.float32).ravel())
    m = material(rough=rough)
    show, = nodes(m, "TexImage")
    show.image = image
    b = m.node_tree.nodes["Principled BSDF"]
    link(m, show, "Color", b, "Base Color")
    if glow:
        link(m, show, "Color", b, "Emission Color")
        b.inputs["Emission Strength"].default_value = glow
    return m


def panel(width, height, middle, look, angle=0.0, about=(0, 0, 0)):
    """An upright rectangle with its image the right way up, facing +x before the turn."""
    y, z = width / 2, height / 2
    mesh = bpy.data.meshes.new("panel")
    mesh.from_pydata([(0, -y, -z), (0, y, -z), (0, y, z), (0, -y, z)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new()
    for corner, at in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        corner.uv = at
    mesh.materials.append(look)
    turn = about_z(angle)
    return put("panel", mesh, pose(turn, np.array(about) + turn @ np.array(middle)))


def lamp(kind, at, toward, power, size, colour):
    light = bpy.data.lights.new("lamp", kind)
    light.energy, light.color = float(power), tuple(map(float, colour))
    if kind == "AREA":
        light.shape = "RECTANGLE"
        light.size, light.size_y = map(float, np.broadcast_to(size, 2))
    else:
        light.shadow_soft_size = float(np.max(size))
    back = np.array(at, float) - np.array(toward, float)
    back /= np.linalg.norm(back)
    side = np.cross([0, 0, 1.0], back) if abs(back[2]) < 0.999 else np.array([1.0, 0, 0])
    side /= np.linalg.norm(side)
    return put("lamp", light, pose(np.stack([side, np.cross(back, side), back], 1), at))


def colour(rng, bright=(0.03, 0.9), strong=(0, 1), hue=(0, 1)):
    hsv = np.float32([[[360 * rng.uniform(*hue), rng.uniform(*strong), rng.uniform(*bright)]]])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0, 0]


def warmth(kelvin):
    """The colour of a lamp, roughly, from 2700 (warm) to 7500 (daylight)."""
    t = np.clip((kelvin - 2700) / (7500 - 2700), 0, 1)
    return np.array([1.0, 0.72 + 0.26 * t, 0.42 + 0.6 * t]) if t < 0.9 else np.array([0.92, 0.96, 1.0])
