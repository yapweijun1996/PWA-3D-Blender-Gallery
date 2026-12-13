"""Rebuild the interactive gallery car from its pinned v3 mesh in Blender 5.1."""

import hashlib
import json
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
ASSET = "public/models/proton-saga-1985-coachwork.glb"
SOURCE = "b2a21a6:" + ASSET
V3 = "0f0bcbf9f47d53b9e97b882e383d1339dface8e0e6160e2f9f7f3da3b3f59cfe"
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
source = subprocess.check_output(["git", "show", SOURCE], cwd=ROOT)
assert hashlib.sha256(source).hexdigest() == V3
bpy.ops.wm.read_factory_settings(use_empty=True)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "baseline.glb"
    path.write_bytes(source)
    bpy.ops.import_scene.gltf(filepath=str(path))

objects = bpy.data.objects
for obj in list(objects):
    if obj.type == "MESH":
        transform = obj.matrix_world.copy()
        obj.parent = None
        # Four instances share one wheel mesh. Keep their transforms intact.
        if obj.name.startswith("Steel wheel"):
            obj.matrix_world = transform
        else:
            obj.data.transform(transform)
            obj.matrix_world = Matrix.Identity(4)
bpy.data.objects.remove(objects["ROOT"], do_unlink=True)


def material(name, rgb, roughness, metal=0.0, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    if not m.use_nodes:
        m.use_nodes = True
    inputs = m.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value = (*rgb, 1.0)
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = roughness
    inputs["Coat Weight"].default_value = coat
    inputs["Coat Roughness"].default_value = 0.22
    if alpha < 1:
        inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m


red = bpy.data.materials["Refinished bonnet enamel"]
rubber = material("Black impact moulding", (0.006, 0.007, 0.009), 0.49)
black = material("Recess shadow", (0.002, 0.003, 0.005), 0.85)
chrome = material("Bright metal", (0.63, 0.65, 0.67), 0.26, 0.76)
pearlescent = material("Silver enamel", (0.76, 0.78, 0.74), 0.31, 0.25)
blue = material("Cobalt blue enamel", (0.004, 0.018, 0.105), 0.24)
gold = material("Golden yellow enamel", (1, 0.54, 0.008), 0.24, 0.15)
glass = material("Smoky blue glazing", (0.038, 0.092, 0.14), 0.17, 0.13, 0.45, 0.33)
white = material("Clear corner reflector", (0.26, 0.29, 0.32), 0.41, 0.33, 0.18)
stop = material("Ruby lens", (0.35, 0.002, 0.004), 0.24, 0.25, 0.54)
amber = material("Tangerine lens", (0.69, 0.122, 0.003), 0.27, 0.22, 0.42)
plate = material("Display plate", (0.006, 0.009, 0.014), 0.42)


def mesh(name, points, faces, mat, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(mat)
    obj = objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if bevel:
        edge = obj.modifiers.new("Moulded edge", "BEVEL")
        edge.width = bevel
        edge.segments = 1 if bevel <= 0.004 else 2
        edge.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def panel(name, outline, y, depth, mat, bevel=0):
    """Extrude an x/z outline. y can follow the rake or wrap of the body."""
    xy = list(outline)
    if sum(a * d - b * c for (a, b), (c, d) in zip(xy, xy[1:] + xy[:1])) < 0:
        xy.reverse()
    pts = [(x, (y(x, z) if callable(y) else y) + dy, z) for dy in (-depth / 2, depth / 2) for x, z in xy]
    n = len(xy)
    sides = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return mesh(name, pts, [tuple(range(n)), tuple(reversed(range(n, 2 * n))), *sides], mat, bevel)


def box(name, x, y, z, width, depth, height, mat, bevel=0):
    return panel(
        name,
        [(x + u * width / 2, z + v * height / 2) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
        y,
        depth,
        mat,
        bevel,
    )


def label(name, text, x, y, z, height, mat, rear=False):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = text
    curve.align_x = curve.align_y = "CENTER"
    curve.size = height
    curve.extrude = 0.0015
    curve.resolution_u = 2
    curve.materials.append(mat)
    obj = objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, z)
    obj.rotation_euler = (math.pi / 2, 0, math.pi if rear else 0)
    return obj


def emblem():
    # Early kite-shaped emblem with a crescent and fourteen-point star.
    shape = [(0, 0.692), (0.048, 0.653), (0, 0.551), (-0.048, 0.653)]

    def rake(x, z):
        return -2.036 + 0.31 * (z - 0.55)

    panel("Shield rim", shape, rake, 0.012, chrome, 0.002)
    panel(
        "Shield enamel",
        [(x * 0.89, 0.631 + (z - 0.631) * 0.91) for x, z in shape],
        lambda x, z: rake(x, z) - 0.007,
        0.003,
        pearlescent,
    )

    def arc(cx, cz, r, start, end, n):
        return [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(start, end, n)]

    panel(
        "Blue roundel",
        arc(0, 0.651, 0.028, 0, math.tau, 33)[:-1],
        lambda x, z: rake(x, z) - 0.010,
        0.002,
        blue,
    )
    moon = arc(-0.002, 0.651, 0.026, 0.78, math.tau - 0.78, 24)
    moon += arc(0.005, 0.651, 0.021, -0.96, -math.tau + 0.96, 20)
    panel("Crescent", moon, lambda x, z: rake(x, z) - 0.012, 0.001, gold)
    star = [
        (0.007 + r * math.sin(a), 0.651 + r * math.cos(a))
        for i in range(28)
        for a, r in [(i * math.pi / 14, 0.016 if i % 2 == 0 else 0.007)]
    ]
    panel("Star", star, lambda x, z: rake(x, z) - 0.013, 0.001, gold)
    # Align the lettering with the sloped face of the badge.
    label("Shield wordmark", "PROTON", 0, -2.028, 0.608, 0.009, blue).rotation_euler.x -= 0.30


def impact_strip(sign, z, height, extent, bow):
    # Match the ends of the strip to the v3 bumper returns, including the
    # slight crown across the front. A straight beam overhangs both corners.
    for h, offset, depth, mat in [
        (height, 0, 0.147 if sign < 0 else 0.064, rubber),
        (0.007, 0.003, 0.005, black),
    ]:
        pts, faces = [], []
        for i, x in enumerate(np.linspace(-0.798, 0.798, 13)):
            y = sign * (extent + offset - bow * (x / 0.798) ** 2)
            pts.extend(
                [(x, y - sign * d, z + k * h / 2) for d, k in [(0, -1), (0, 1), (depth, 1), (depth, -1)]]
            )
            if i:
                for j in range(4):
                    a = 4 * (i - 1) + j
                    b = 4 * (i - 1) + (j + 1) % 4
                    faces.append((a, b, b + 4, a + 4))
        faces.extend([(3, 2, 1, 0), (48, 49, 50, 51)])
        if sign < 0:
            faces = [f[::-1] for f in faces]
        mesh("Impact strip", pts, faces, mat, min(0.006, depth / 3))


def nose():
    objects.remove(objects["Grille assembly"], do_unlink=True)

    def rake(x, z):
        return -1.995 + 0.31 * (z - 0.55)

    grille_red = material("Radiator enamel", (0.442, 0.006, 0.012), 0.49, 0.09, 0.05)
    panel(
        "Painted radiator surround",
        [(-0.385, 0.541), (0.385, 0.541), (0.375, 0.697), (-0.375, 0.697)],
        rake,
        0.038,
        grille_red,
        0.004,
    )
    for s in (-1, 1):
        for z in (0.557, 0.590):
            slot = [(s * (0.018 + (h - 0.55) * 0.47), h) for h in (z, z + 0.023)]
            slot += [(s * (0.354 + (h - 0.55) * 0.24), h) for h in (z + 0.023, z)]
            panel("Grille aperture", slot, lambda x, h: rake(x, h) - 0.020, 0.005, black, 0.001)
            lo, hi = sorted((slot[0][0], slot[3][0]))
            box("Intake lower lip", (lo + hi) / 2, rake(0, z) - 0.023, z, hi - lo, 0.004, 0.003, rubber)
            for x in (0.125, 0.234, 0.314):
                box(
                    "Slat brace",
                    s * x,
                    lambda x, h: rake(x, h) - 0.023,
                    z + 0.012,
                    0.004,
                    0.003,
                    0.021,
                    rubber,
                )
    emblem()
    bumper = objects["Front bumper fascia"]
    bumper.data.materials[0] = red
    bumper.data.materials[1] = rubber
    bumper.data.materials[3] = amber
    # Separate the left and right bumper circuits, including the lens ribs.
    for idx in (3, 4):
        for side in ("Left", "Right"):
            lens = bumper.data.materials[idx].copy()
            lens.name = side + " indicator " + str(idx)
            bumper.data.materials.append(lens)
            for f in bumper.data.polygons:
                if f.material_index == idx and (f.center.x > 0) == (side == "Left"):
                    f.material_index = len(bumper.data.materials) - 1
    # Round the formerly vertical lower edge back toward the valance.
    for v in bumper.data.vertices:
        x, _, z = v.co
        if z < 0.39 and abs(x) > 0.67:
            v.co.y += (0.39 - z) * 0.65
    # Seat the outboard ends of the indicator lenses against the curved fascia.
    lens_vertices = {i for f in bumper.data.polygons if f.material_index >= 2 for i in f.vertices}
    for i in lens_vertices:
        v = bumper.data.vertices[i]
        v.co.y += 0.17 * (abs(v.co.x) - 0.515)
    impact_strip(-1, 0.518, 0.050, 2.139, 0.080)
    box("Lower air intake", 0, -2.079, 0.339, 0.818, 0.022, 0.067, black, 0.006)
    for z in (0.322, 0.344, 0.366):
        box("Valance slat", 0, -2.093, z, 0.813, 0.010, 0.008, rubber, 0.002)
    box("Plate surround", 0, -2.127, 0.386, 0.51, 0.02, 0.154, rubber, 0.008)
    box("Front display plate", 0, -2.139, 0.386, 0.487, 0.006, 0.132, plate, 0.002)
    label("Display name", "SAGA", 0, -2.144, 0.410, 0.073, pearlescent).data.shear = 0.21
    label("Display year", "1985", 0, -2.144, 0.357, 0.054, pearlescent)
    for s in (-1, 1):
        box("Fog surround", s * 0.315, -2.102, 0.351, 0.153, 0.037, 0.064, rubber, 0.009)
        box("Fog lamp", s * 0.315, -2.123, 0.351, 0.128, 0.009, 0.044, white, 0.004)
        box("Wing moulding", s * 0.804, -0.866, 0.545, 0.032, 0.208, 0.047, rubber, 0.004)
        box("Side rubbing strip", s * 0.787, -1.868, 0.516, 0.041, 0.390, 0.041, rubber, 0.009)
        box("Side repeater", s * 0.808, -1.749, 0.516, 0.008, 0.122, 0.027, amber, 0.003)
        for x in (0.464, 0.636):
            box(
                "Indicator screw",
                s * x,
                -2.115 + 0.17 * (x - 0.515),
                0.408,
                0.008,
                0.005,
                0.008,
                chrome,
                0.002,
            )

        front_corner(s)


def front_corner(sign):
    # The lamp meets a narrow dark reveal below the bonnet, continuing
    # around the clear corner. The outer face sweeps back into the wing.
    def brow(x, z):
        return -1.944 + 0.091 * (abs(x) - 0.38) + 0.32 * (z - 0.681)

    box("Headlamp upper reveal", sign * 0.525, brow, 0.691, 0.295, 0.041, 0.016, rubber, 0.002)
    box(
        "Headlamp sill",
        sign * 0.524,
        lambda x, z: -1.978 + 0.085 * (abs(x) - 0.38),
        0.544,
        0.292,
        0.064,
        0.007,
        rubber,
        0.002,
    )

    def corner(x, z):
        return -1.985 + 0.32 * (z - 0.55) + 0.48 * (abs(x) - 0.676)

    outline = [(0.666, 0.542), (0.754, 0.542), (0.729, 0.698), (0.666, 0.698)]
    panel(
        "Sidelight gasket",
        [(sign * x, z) for x, z in outline],
        lambda x, z: corner(x, z) + 0.032,
        0.062,
        rubber,
        0.004,
    )
    # Each optical flute runs between the sloping edges. The side return
    # is part of the lens so the corner has no opaque end plate.
    points, faces = [], []
    for i, t in enumerate(np.linspace(0, 1, 33)):
        for z in [0.551, 0.557, 0.682, 0.690]:
            x = sign * (0.672 + t * (0.076 - 0.16 * (z - 0.551)))
            depth = 0.009 + (0.002 * (i % 2) + 0.003 if 0.557 <= z <= 0.682 else 0)
            points.append((x, corner(x, z) - depth, z))
        if i:
            for j in range(3):
                a = 4 * i + j
                faces.append((a - 4, a, a + 1, a - 3))
    for x, y in [
        (0.757, -1.951),
        (0.763, -1.945),
        (0.765, -1.936),
        (0.765, -1.914),
        (0.765, -1.888),
        (0.765, -1.870),
        (0.755, -1.868),
    ]:
        a = len(points)
        for j, z in enumerate([0.551, 0.557, 0.682, 0.690]):
            points.append((sign * (x - 0.14 * (z - 0.551)), y + 0.235 * (z - 0.551), z))
            if j:
                faces.append((a + j - 5, a + j - 1, a + j, a + j - 4))
    mesh("Fluted corner lens", points, faces if sign > 0 else [f[::-1] for f in faces], white)
    # Fold the backing around the top and bottom of the lens return.
    for row, z in [(0, 0.542), (3, 0.697)]:
        rim, quads = [], []
        for edge in points[row::4]:
            x, y, h = edge
            i = len(rim)
            rim.extend(
                [(x, y + 0.001, h), (x - 0.003 * sign, y + 0.002, z), (x - 0.015 * sign, y + 0.018, z)]
            )
            if i:
                for a in [i - 3, i - 2]:
                    quads.append((a, a + 3, a + 4, a + 1))
        mesh("Corner lens seal", rim, quads if sign * (z - 0.62) > 0 else [q[::-1] for q in quads], rubber)

    # A shallow reflector shield sits just ahead of the bulb inside the lens.
    contour = [
        (sign * 0.526 + 0.014 * math.cos(t), 0.617 + 0.012 * math.sin(t))
        for t in np.linspace(0, math.tau, 24, endpoint=False)
    ]
    panel("Headlamp shield", contour, -1.924, 0.003, chrome, 0.001)


def bonnet():
    body = objects["tripo_part_0"]
    for side in (-1, 1):
        # Pressed bonnet creases fade out just above the grille.
        points, faces = [], []
        for i, t in enumerate(np.linspace(0, 1, 38)):
            x = side * (0.366 + 0.077 * t)
            y = -1.918 + 0.955 * t
            rise = 0.0055 * min(1, t * 13, (1 - t) * 10)
            for dx, dz in [(-0.014, -0.002), (-0.002, rise), (0.002, rise), (0.017, -0.002)]:
                hit, pos, _, _ = body.ray_cast((x + dx, y, 1.12), (0, 0, -1))
                assert hit and pos.z > 0.67
                points.append((x + dx, y, pos.z + dz + 0.0018))
            if i:
                for k in range(3):
                    a = (i - 1) * 4 + k
                    faces.append((a, a + 1, a + 5, a + 4))
        mesh("Bonnet swage", points, faces, red)
        x = side * 0.317
        hit, pos, _, _ = body.ray_cast((x, -1.052, 1.12), (0, 0, -1))
        assert hit
        box("Washer jet", x, -1.052, pos.z + 0.004, 0.019, 0.024, 0.010, rubber, 0.004)


def side_point(sign, y, z, inset=0):
    return (sign * (0.742 - 0.437 * (z - 0.88) - inset), y, z)


def side_panel(name, sign, outline, outside, inside, mat):
    vertices = [side_point(sign, y, z, depth) for depth in (outside, inside) for y, z in outline]
    n = len(outline)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces.extend((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n))
    return mesh(name, vertices, faces if sign > 0 else [f[::-1] for f in faces], mat)


def glazing():
    # Use one thin, flat reveal on the same surface as each pane.
    for obj in list(objects):
        if not obj.name.endswith("seal"):
            continue
        name = obj.name
        side = "door" in name
        rim = np.array([v.co[:] for v in obj.data.vertices]).reshape(-1, 6, 3).mean(axis=1)
        objects.remove(obj, do_unlink=True)
        if side:
            rear = "rear" in name
            sign = 1 if "Left" in name else -1
            if rear:
                outline = [
                    (0.241, 0.879),
                    (0.313, 1.238),
                    (0.322, 1.257),
                    (0.335, 1.266),
                    (0.352, 1.269),
                    (0.713, 1.269),
                    (0.761, 1.265),
                    (0.784, 1.257),
                    (0.801, 1.242),
                    (1.044, 0.949),
                    (1.053, 0.931),
                    (1.053, 0.906),
                    (1.047, 0.891),
                    (1.035, 0.882),
                    (1.02, 0.879),
                ]
                side_panel(
                    "Quarter light " + name.split()[0],
                    sign,
                    [(0.745, 0.885), (0.765, 0.885), (0.788, 1.255), (0.768, 1.255)],
                    -0.003,
                    0.005,
                    rubber,
                )
            else:
                outline = [
                    (-0.65, 0.879),
                    (-0.632, 0.917),
                    (-0.26, 1.231),
                    (-0.236, 1.247),
                    (-0.208, 1.257),
                    (-0.144, 1.268),
                    (0.174, 1.269),
                    (0.193, 1.265),
                    (0.203, 1.254),
                    (0.206, 1.238),
                    (0.132, 0.879),
                ]
            rim = np.array([side_point(sign, y, z) for y, z in outline])
        else:
            rim = (np.roll(rim, 1, 0) + rim * 6 + np.roll(rim, -1, 0)) / 8
            rim = rim.mean(0) + (rim - rim.mean(0)) * 1.019
        center = rim.mean(axis=0)
        normal = np.cross(rim[1] - center, rim[2] - center)
        if normal @ (center - [0, 0.3, 0.78]) < 0:
            rim = rim[::-1]
        # Offset parallel to both neighbouring edges, preserving the width
        # around acute corners. The reveal has depth and shares its inner
        # contour with the pane, even when viewed through an open door.
        inner, back = [], []
        for i, pt in enumerate(rim):
            a, b = pt - rim[i - 1], rim[(i + 1) % len(rim)] - pt
            a /= np.linalg.norm(a)
            b /= np.linalg.norm(b)
            normal = np.cross(pt - center, a + b)
            normal /= np.linalg.norm(normal)
            inward = np.cross(normal, a + b)
            width = 0.017 if side else 0.014
            inner.append(pt + inward * width / (1 + a @ b))
            back.append(pt - normal * (0.008 if side else 0.005))
        n = len(rim)
        points = [*rim, *inner, *back, *(np.array(back) + inner - rim)]
        faces = []
        for u, v in [(0, 1), (1, 3), (3, 2), (2, 0)]:
            for i in range(n):
                j = (i + 1) % n
                faces.append((u * n + i, u * n + j, v * n + j, v * n + i))
        mesh(name, points, faces, rubber)
        pane = mesh(
            name.replace("rubber seal", "glass").replace("seal", "glass"),
            [*inner, center],
            [(i, (i + 1) % n, n) for i in range(n)],
            glass,
        )
        pane.data.shade_smooth()
        if name.startswith("Rear window"):
            demister(inner, center)


def demister(inner, center):
    # Intersect the fan triangulation at each height, following its shallow bow.
    copper = material("Heater traces", (0.093, 0.049, 0.024), 0.65, 0.25)
    points, faces = [], []
    for z in np.linspace(1.022, 1.257, 11):
        line = []
        for i, a in enumerate(inner):
            for b in [center, inner[i - 1]]:
                if min(a[2], b[2]) < z <= max(a[2], b[2]):
                    line.append(a + (b - a) * ((z - a[2]) / (b[2] - a[2])))
        line.sort(key=lambda p: p[0])
        for i, (x, y, _) in enumerate(line):
            n = len(points)
            points.extend([(x, y + 0.0005, z + d) for d in (-0.0005, 0.0005)])
            if i:
                faces.append((n - 2, n - 1, n + 1, n))
    mesh("Heated rear screen", points, faces, copper)


def scuttle():
    # The old blades are separate pieces, but the driver's arm and the
    # ventilation trough are also baked into the top of the dash scan.
    for name in ["Wiper cowl leading edge", "tripo_part_27", "tripo_part_36"]:
        objects.remove(objects[name], do_unlink=True)
    for v in objects["tripo_part_13"].data.vertices:
        if v.co.y < -0.665 and v.co.z > 0.866:
            v.co.z = 0.866 + 0.08 * (v.co.z - 0.866)

    def crown(x):
        return 0.903 - 0.054 * x * x

    # Pressed plenum with a curved rear flange beneath the screen.
    points, faces = [], []
    for i, x in enumerate(np.linspace(-0.632, 0.632, 49)):
        z = crown(x)
        rear = -0.83 + 0.193 * x * x
        points.extend(
            [
                (x, -0.939, z - 0.024),
                (x, -0.939, z - 0.002),
                (x, -0.922, z),
                (x, -0.864, z + 0.006),
                (x, rear, 0.914),
                (x, rear + 0.021, 0.917),
                (x, rear + 0.021, 0.864),
            ]
        )
        if i:
            for j in range(6):
                a = (i - 1) * 7 + j
                faces.append((a, a + 7, a + 8, a + 1))
    plenum = mesh("Scuttle", points, faces, red)
    plenum.data.shade_smooth()
    plenum.data.materials.append(rubber)
    for face in plenum.data.polygons:
        face.material_index = int(face.index % 6 >= 4)

    for side in (-1, 1):
        box("Scuttle end cap", side * 0.637, -0.839, 0.886, 0.029, 0.162, 0.019, red, 0.007)

    slots, faces = [], []
    for sign in (-1, 1):
        for x in np.linspace(0.065, 0.396, 24) * sign:
            n = len(slots)
            for dx, dy in [(-0.004, -0.018), (0.004, -0.018), (0.004, 0.018), (-0.004, 0.018)]:
                slots.append((x + dx, -0.892 + dy, crown(x + dx) + 0.004 + dy * 0.103))
            faces.append((n, n + 1, n + 2, n + 3))
    mesh("Scuttle vents", slots, faces, black)

    steel = material("Satin wiper steel", (0.032, 0.036, 0.041), 0.34, 0.47)
    glass_obj = objects["Windshield glass"]
    bpy.context.view_layer.update()

    def arm(name, path, width, thickness, mat):
        vertices, faces = [], [(0, 3, 2, 1)]
        for i, (x, y, z) in enumerate(path):
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                vertices.append((x, y + a * width / 2, z + b * thickness / 2))
            if i:
                for j in range(4):
                    a, b = 4 * i + j, 4 * i + (j + 1) % 4
                    faces.append((a - 4, b - 4, b, a))
        faces.append(tuple(range(len(vertices) - 4, len(vertices))))
        mesh(name, vertices, faces, mat, 0.001)

    for pivot, center in [(-0.536, -0.298), (0.014, 0.272)]:
        base = crown(pivot) + 0.006
        for r, z, h, mat in [(0.024, base, 0.017, rubber), (0.014, base + 0.015, 0.022, steel)]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=h, location=(pivot, -0.868, z))
            obj = bpy.context.object
            obj.data.uv_layers.remove(obj.data.uv_layers.active)
            obj.name = "Wiper pivot"
            obj.data.materials.append(mat)

        # Use the exported pane profile instead of a flat approximation.
        def blade(x, lift, screen=glass_obj):
            y = -0.771 + 0.204 * x * x
            hit, point, _, _ = screen.ray_cast((x, y, 1.4), (0, 0, -1))
            assert hit, (x, y)
            return (x, y, point.z + lift)

        arm(
            "Wiper blade",
            [blade(x, 0.005) for x in np.linspace(center - 0.23, center + 0.23, 21)],
            0.010,
            0.009,
            rubber,
        )
        for side in [-1, 1]:
            start = center + side * 0.126
            arm(
                "Blade yoke",
                [blade(start + d, z) for d, z in [(-0.085, 0.008), (0, 0.021), (0.085, 0.008)]],
                0.009,
                0.006,
                steel,
            )
        arm(
            "Blade bridge",
            [
                blade(center + d, z)
                for d, z in [(-0.13, 0.020), (-0.035, 0.030), (0.035, 0.030), (0.13, 0.020)]
            ],
            0.012,
            0.007,
            steel,
        )
        arm(
            "Wiper arm",
            [
                (pivot - 0.009, -0.868, base + 0.019),
                (pivot + 0.05, -0.845, base + 0.028),
                (center - 0.036, -0.801, blade(center, 0.031)[2]),
                blade(center, 0.034),
            ],
            0.017,
            0.012,
            steel,
        )


def trim():
    # The scanned bumper corners and the tail bumper belong to the shell.
    body = objects["tripo_part_0"].data
    body.materials.append(red)
    # Recess the painted scan below the clear return of each corner lens.
    for v in body.vertices:
        x, y, z = v.co
        if abs(x) > 0.723 and -1.95 < y < -1.796 and 0.543 < z < 0.697:
            limit = 0.757 - 0.14 * (z - 0.551)
            blend = min(1, (z - 0.543) / 0.01, (0.697 - z) / 0.009, (-1.796 - y) / 0.031)
            v.co.x = math.copysign(abs(x) - blend * max(0, abs(x) - limit), x)
    body.update()
    for f in body.polygons:
        x, y, z = f.center
        if (y > 1.83 and 0.39 < z < 0.631) or (y < -1.65 and 0.34 < z < 0.502):
            f.material_index = 1
        elif y < -1.795 and abs(x) > 0.649 and 0.527 < z < 0.708:
            f.material_index = 2
    apron = objects["tripo_part_5"].data
    apron.materials[0] = red
    apron.uv_layers.remove(apron.uv_layers.active)
    mirror = material("Silvered mirror glass", (0.38, 0.47, 0.53), 0.19, 0.83)
    for s, side in [(1, "L"), (-1, "R")]:
        objects.remove(objects["Door mirror " + side], do_unlink=True)
        panel(
            "Mirror mounting foot",
            [(s * 0.696, 0.852), (s * 0.724, 0.854), (s * 0.720, 0.934), (s * 0.702, 0.95)],
            -0.635,
            0.063,
            rubber,
            0.012,
        )
        box("Mirror neck", s * 0.724, -0.658, 0.909, 0.057, 0.033, 0.065, rubber, 0.009)

        def sweep(x, z):
            return -0.635 + 0.33 * (abs(x) - 0.79)

        def mirror_layer(name, width, height, radius, offset, depth, mat, bevel, s=s, side=side):
            contour = []
            for i, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
                for a in np.linspace(i * math.pi / 2, (i + 1) * math.pi / 2, 6):
                    x = s * 0.803 + sx * (width / 2 - radius) + radius * math.cos(a)
                    z = 0.926 + sz * (height / 2 - radius) + radius * math.sin(a)
                    contour.append((x, z))
            panel(
                "Mirror " + name + " " + side, contour, lambda x, z: sweep(x, z) + offset, depth, mat, bevel
            )

        mirror_layer("shell", 0.175, 0.106, 0.017, 0, 0.074, red, 0.006)
        mirror_layer("bezel", 0.168, 0.099, 0.014, 0.037, 0.006, rubber, 0.001)
        mirror_layer("pane", 0.16, 0.091, 0.010, 0.040, 0.002, mirror, 0)


def tail():
    impact_strip(1, 0.546, 0.043, 2.156, 0.027)
    box("Rear plate recess", 0, 2.069, 0.73, 0.626, 0.033, 0.164, rubber, 0.004)
    box("Rear exhibition plate", 0, 2.088, 0.73, 0.57, 0.009, 0.139, plate, 0.003)
    label("Rear display", "SAGA  1985", 0, 2.093, 0.729, 0.080, pearlescent, True)
    for name, text, x in [("Manufacturer", "PROTON", 0.468), ("Model", "SAGA", -0.502)]:
        badge = label(name, text, x, 2.05, 0.864, 0.052, pearlescent, True)
        badge.data.shear = 0.23
        badge.data.extrude = 0.0025
    lock = [
        (0.014 * math.cos(a), 0.864 + 0.014 * math.sin(a))
        for a in np.linspace(0, math.tau, 24, endpoint=False)
    ]
    panel("Boot latch", lock, 2.056, 0.019, chrome, 0.002)
    reflector = material("Amber reflector", (0.42, 0.045, 0.001), 0.2, 0.21, 0.38)
    box("Boot key slot", 0, 2.066, 0.864, 0.003, 0.002, 0.015, black)
    for s in (-1, 1):
        strip = box("Rear moulding", s * 0.806, 1.685, 0.545, 0.030, 0.332, 0.047, rubber, 0.004)
        for v in strip.data.vertices:
            if v.co.y < 1.6:
                v.co.y -= 0.101 + (v.co.z - 0.545) * 0.82
        box("Rear return", s * 0.793, 1.976, 0.546, 0.049, 0.304, 0.043, rubber, 0.01)

        # The three optics share one raked perimeter. Stations progress from
        # the number plate to the curved return along the rear wing.
        reverse = [(0.316, 2.089), (0.379, 2.089)]
        brake = [(0.384, 2.089), (0.485, 2.087), (0.562, 2.081), (0.639, 2.075)]
        corner = [
            (0.644, 2.074),
            (0.716, 2.068),
            (0.76, 2.061),
            (0.778, 2.053),
            (0.786, 2.044),
            (0.791, 2.03),
            (0.792, 2.010),
            (0.793, 1.94),
            (0.793, 1.887),
        ]

        def lamp(name, stations, mat, backing=False, sign=s):
            points, faces = [], []
            if backing:
                profile = [
                    (0.644, -0.022),
                    (0.644, -0.004),
                    (0.650, 0),
                    (0.81, 0),
                    (0.817, -0.004),
                    (0.817, -0.022),
                ]
            else:
                profile = [(0.651, -0.006), (0.651, 0.002), (0.655, 0.006)]
                for h in np.linspace(0.663, 0.799, 17):
                    profile.extend([(h - 0.002, 0.006), (h, 0.00645), (h + 0.002, 0.006)])
                profile.extend([(0.806, 0.006), (0.810, 0.002), (0.810, -0.006)])
            count = len(profile)
            for i, (x, y) in enumerate(stations):
                blend = min(1, max(0, (x - 0.751) / 0.04))
                theta = blend * math.pi / 2
                for h, depth in profile:
                    u = x + depth * math.sin(theta) - (h - 0.65) * 0.070 * blend
                    v = (
                        y
                        + depth * math.cos(theta)
                        + (h - 0.65) * (-0.078 + 0.35 * max(0, min(1, (2.02 - y) / 0.133)))
                    )
                    points.append((sign * u, v, h))
                if i:
                    for j in range(count):
                        a, b = i * count + j, i * count + (j + 1) % count
                        faces.append((a - count, b - count, b, a))
            faces.extend([tuple(reversed(range(count))), tuple(range(len(points) - count, len(points)))])
            obj = mesh(name, points, faces if sign > 0 else [f[::-1] for f in faces], mat)
            return obj

        lamp("Tail lamp housing", [(0.31, 2.089), *reverse, *brake, *corner, (0.793, 1.879)], rubber, True)
        lamp("Rear lens reverse", reverse, white)
        lamp("Rear lens brake", brake, stop)
        lamp("Rear lens indicator", corner, amber)
        for x in (0.382, 0.6415):
            box(
                "Lens divider",
                s * x,
                lambda x, z: 2.09 - 0.055 * (abs(x) - 0.38) - 0.078 * (z - 0.65),
                0.73,
                0.004,
                0.010,
                0.156,
                rubber,
                0.001,
            )
        # Small recessed reflectors are visible on the outboard faces.
        inset = [(1.914, 0.672), (2.002, 0.672), (2.016, 0.744), (1.939, 0.744)]
        for name, margin, offset, mat in [
            ("Repeater rim", 0, 0.000, amber),
            ("Repeater reflector", 0.006, 0.002, reflector),
        ]:
            points = []
            for d in [0.004, 0.009]:
                for y, z in inset:
                    h = z + math.copysign(margin, 0.71 - z)
                    points.append(
                        (
                            s * (0.793 + d + offset - (h - 0.65) * 0.07),
                            y + math.copysign(margin, 1.96 - y),
                            h,
                        )
                    )
            faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            mesh(name, points, faces if s > 0 else [f[::-1] for f in faces], mat, 0.001)


def optimize():
    # Keep the v3 albedo and optical maps. Matte cabin trim needs no metal maps.
    for m in bpy.data.materials:
        if not m.name.startswith(("Material_tripo", "Sedan Atlas")):
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if not m.name.endswith("_0"):
            for link in list(bsdf.inputs["Normal"].links):
                m.node_tree.links.remove(link)
        for key, value in [
            ("Metallic", 0.035),
            ("Roughness", 0.305 if m.name.endswith("_0") else 0.68),
            ("Coat Weight", 0.58 if m.name.endswith("_0") else 0.0),
        ]:
            socket = bsdf.inputs[key]
            for link in list(socket.links):
                m.node_tree.links.remove(link)
            socket.default_value = value
    for obj in list(objects):
        if obj.type != "MESH":
            continue
        if obj.name.startswith("tripo_part_") and obj.name not in [
            "tripo_part_0",
            "tripo_part_5",
            "tripo_part_17",
        ]:
            ratio = 0.38
        else:
            continue
        decimate = obj.modifiers.new("Web mesh", "DECIMATE")
        decimate.ratio = ratio


nose()
bonnet()
glazing()
scuttle()
trim()
tail()
sys.path.insert(0, str(Path(__file__).parent))
import opening
import sport

sport.fit_wheels(material)

hinges = opening.build(globals())
optimize()
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = objects["Shell"]
bpy.ops.object.convert(target="MESH")
# Set the backs of the raised letters into the actual curved boot surface.
deck = objects["Deck"]
for name in ("Manufacturer", "Model"):
    badge = objects[name]
    for v in badge.data.vertices:
        x, y, z = badge.matrix_world @ v.co
        hit, pt, _, _ = deck.ray_cast((x, 2.2, z), (0, -1, 0))
        assert hit and pt.y > 2.0
        v.co.z += pt.y + 0.001 - badge.matrix_world.translation.y
# The underbody donor contains zero-area triangles, also after decimation.
underbody = objects["tripo_part_7"].data
bm = bmesh.new()
bm.from_mesh(underbody)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-12], context="FACES")
bm.to_mesh(underbody)
bm.free()
opening.animate(hinges)
bpy.ops.export_scene.gltf(
    export_cameras=True,
    export_animation_mode="ACTIONS",
    export_force_sampling=False,
    filepath=str(out),
    export_format="GLB",
    export_apply=True,
    export_tangents=True,
    export_image_format="AUTO",
)


# The imported scan has folded UVs at a few seam vertices. When opposite
# derivatives cancel, MikkTSpace writes a zero tangent. Supply an orthogonal
# fallback only there, retaining the handedness and all valid tangents.
def repair_tangents(path):
    data = bytearray(path.read_bytes())
    size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + size])

    def attribute(index, width):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        assert acc["componentType"] == 5126
        offset = 28 + size + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.ndarray(
            (acc["count"], width), "<f4", data, offset, strides=(view.get("byteStride", 4 * width), 4)
        )

    for group in doc["meshes"]:
        for prim in group["primitives"]:
            attrs = prim["attributes"]
            if "TANGENT" not in attrs:
                continue
            tangents = attribute(attrs["TANGENT"], 4)[:, :3]
            bad = np.linalg.norm(tangents, axis=1) < 1e-6
            if bad.any():
                normals = attribute(attrs["NORMAL"], 3)[bad]
                axes = np.eye(3)[np.argmin(abs(normals), axis=1)]
                vectors = np.cross(normals, axes)
                tangents[bad] = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    path.write_bytes(data)


repair_tangents(out)
