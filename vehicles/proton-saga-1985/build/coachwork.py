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
    for h, offset, depth, mat in [(height, 0, 0.064, rubber), (0.007, 0.003, 0.005, black)]:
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
    impact_strip(-1, 0.516, 0.044, 2.139, 0.080)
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

        # Taper the sidelight back to meet the existing wing at the corner.
        def corner(x, z):
            return -1.996 + 0.35 * (z - 0.55) + 0.37 * (abs(x) - 0.672)

        panel(
            "Sidelight gasket",
            [(s * 0.664, 0.546), (s * 0.761, 0.546), (s * 0.743, 0.688), (s * 0.660, 0.688)],
            lambda x, z: corner(x, z) + 0.022,
            0.068,
            white,
            0.004,
        )
        panel(
            "Clear sidelight",
            [(s * 0.674, 0.552), (s * 0.752, 0.552), (s * 0.736, 0.682), (s * 0.670, 0.682)],
            lambda x, z: corner(x, z) - 0.014,
            0.01,
            white,
            0.003,
        )
        for i in range(9):
            x = s * (0.681 + i * 0.0065)
            box(
                "Sidelight flute", x, lambda x, z: corner(x, z) - 0.019, 0.617, 0.0016, 0.002, 0.118, chrome
            )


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


def trim():
    # The scanned bumper corners and the tail bumper belong to the shell.
    body = objects["tripo_part_0"].data
    body.materials.append(white)
    for f in body.polygons:
        x, y, z = f.center
        if (y > 1.83 and 0.39 < z < 0.631) or (y < -1.65 and 0.34 < z < 0.502):
            f.material_index = 1
        elif y < -1.823 and abs(x) > 0.666 and 0.542 < z < 0.686:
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
    box("Rear plate recess", 0, 2.066, 0.73, 0.626, 0.018, 0.164, rubber, 0.004)
    box("Rear exhibition plate", 0, 2.078, 0.73, 0.57, 0.009, 0.139, plate, 0.003)
    label("Rear display", "SAGA  1985", 0, 2.085, 0.729, 0.080, pearlescent, True)
    label("Manufacturer", "PROTON", 0.468, 2.064, 0.862, 0.055, pearlescent, True).data.shear = 0.2
    label("Model", "SAGA", -0.502, 2.064, 0.862, 0.055, pearlescent, True).data.shear = 0.2
    lock = [
        (0.014 * math.cos(a), 0.864 + 0.014 * math.sin(a))
        for a in np.linspace(0, math.tau, 24, endpoint=False)
    ]
    panel("Boot latch", lock, 2.060, 0.024, chrome, 0.002)
    box("Boot key slot", 0, 2.072, 0.864, 0.003, 0.002, 0.015, black)
    for s in (-1, 1):
        box("Rear return", s * 0.793, 1.976, 0.546, 0.049, 0.304, 0.043, rubber, 0.01)

        def line(x, z):
            return 2.079 - 0.06 * (z - 0.65) - 0.123 * max(0, abs(x) - 0.48)

        box("Tail lamp housing", s * 0.542, line, 0.733, 0.467, 0.024, 0.169, rubber, 0.005)
        for a, b, m in [(0.318, 0.383, white), (0.389, 0.638, stop), (0.644, 0.770, amber)]:
            box(
                "Rear lens",
                s * (a + b) / 2,
                lambda x, z: line(x, z) + 0.014,
                0.733,
                b - a,
                0.015,
                0.152,
                m,
                0.005,
            )
        for z in (0.674, 0.699, 0.724, 0.749, 0.774, 0.799):
            for a, b, m in [(0.389, 0.638, stop), (0.644, 0.770, amber)]:
                box(
                    "Lens prism",
                    s * (a + b) / 2,
                    lambda x, h: line(x, h) + 0.022,
                    z,
                    b - a - 0.01,
                    0.003,
                    0.004,
                    m,
                    0.001,
                )
        # The forward edge of the amber return slopes back toward the boot.
        wrap = panel(
            "Corner wrap",
            [(s * 0.75, 0.653), (s * 0.795, 0.653), (s * 0.785, 0.81), (s * 0.75, 0.81)],
            1.981,
            0.157,
            amber,
            0.007,
        )
        for v in wrap.data.vertices:
            if v.co.y < 1.981:
                v.co.y += 0.18 * (v.co.z - 0.73)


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
            "tripo_part_27",
            "tripo_part_36",
        ]:
            ratio = 0.38
        else:
            continue
        decimate = obj.modifiers.new("Web mesh", "DECIMATE")
        decimate.ratio = ratio


nose()
bonnet()
glazing()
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
