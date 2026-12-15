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
from mathutils import Matrix, Vector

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
# Keep the pigmented base broad under a tighter clear highlight.
enamel = red.node_tree.nodes.get("Principled BSDF").inputs
enamel["Base Color"].default_value = (0.320, 0.0032, 0.0048, 1)
enamel["Metallic"].default_value = 0.0
enamel["Roughness"].default_value = 0.36
enamel["Specular IOR Level"].default_value = 0.13
enamel["Coat Roughness"].default_value = 0.30
enamel["Coat Weight"].default_value = 0.32
rubber = material("Black impact moulding", (0.006, 0.007, 0.009), 0.49)
black = material("Recess shadow", (0.002, 0.003, 0.005), 0.85)
chrome = material("Bright metal", (0.48, 0.505, 0.54), 0.165, 0.96)
pearlescent = material("Silver enamel", (0.76, 0.78, 0.74), 0.31, 0.25)
blue = material("Cobalt blue enamel", (0.004, 0.018, 0.105), 0.33)
blue.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = 0.18
gold = material("Saga crest enamel", (0.84, 0.465, 0.028), 0.29, 0.42)
# A shared neutral green edge tint keeps the side and rear panes
# consistent. The laminated screen needs less glare over the gauges.
tint = (0.006, 0.016, 0.018)
glass = material("Smoky blue glazing", tint, 0.105, alpha=0.45)
side_glass = material("Side glazing", tint, 0.095, alpha=0.44)
windshield = material("Laminated windscreen", tint, 0.135, alpha=0.34)
for pane, level in ((side_glass, 0.43), (glass, 0.40), (windshield, 0.26)):
    pane.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = level
prism = material("Corner prism", (0.44, 0.47, 0.49), 0.22, 0.38, 0.25)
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
    curve.resolution_u = 5
    curve.materials.append(mat)
    obj = objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, z)
    obj.rotation_euler = (math.pi / 2, 0, math.pi if rear else 0)
    return obj


def emblem(rake):
    # Match the faceted lower shield and curved upper lozenge of the early badge.

    outline = [(0, 0.693), (-0.043, 0.65), (0, 0.548), (0.043, 0.65)]
    panel(
        "Shield plinth",
        [(x * 0.91, 0.63 + (z - 0.63) * 0.91) for x, z in outline],
        lambda x, z: rake(x, z) - 0.020,
        0.006,
        rubber,
        0.001,
    )
    panel("Shield rim", outline, lambda x, z: rake(x, z) - 0.024, 0.003, chrome, 0.0006)
    for s in [-1, 1]:
        verts = [
            (0, rake(0, 0.551) - 0.0265, 0.551),
            (s * 0.041, rake(0, 0.65) - 0.0258, 0.65),
            (0, rake(0, 0.69) - 0.028, 0.69),
        ]
        mesh("Shield facet", verts, [(0, 1, 2) if s > 0 else (2, 1, 0)], chrome)
    # Each of the four sides bows slightly outwards from its chord.
    surround = []
    corners = [(0, 1), (-1, 0), (0, -1), (1, 0)]
    for i, (x, z) in enumerate(corners):
        u, v = corners[(i + 1) % 4]
        for t in np.linspace(0, 1, 12, endpoint=False):
            bulge = 0.46 * t * (1 - t)
            surround.append((x * (1 - t + bulge) + u * (t + bulge), z * (1 - t + bulge) + v * (t + bulge)))
    for radius, depth, mat in [(0.036, 0.028, chrome), (0.034, 0.0295, blue)]:
        panel(
            "Crest inlay",
            [(x * radius, 0.65 + z * radius) for x, z in surround],
            lambda x, z, d=depth: rake(x, z) - d,
            0.003,
            mat,
            0.0005,
        )
    # The two gold inserts use the same lighting circuit as the headlights.
    moon = []
    for t in np.linspace(-1, 1, 49):
        x = 0.023 * t
        outer = 0.654 - 0.029 * math.sqrt(1 - (0.978 * t) ** 2)
        moon.append((x, outer))
    moon.extend(
        (0.023 * t, 0.654 - 0.021 * math.sqrt(1 - (0.966 * t) ** 2)) for t in np.linspace(0.98, -0.98, 49)
    )
    panel("Crescent", moon, lambda x, z: rake(x, z) - 0.031, 0.0015, gold)
    star = [
        (r * math.sin(i * math.pi / 14), 0.657 + r * math.cos(i * math.pi / 14))
        for i in range(28)
        for r in [0.017 if i % 2 == 0 else 0.010]
    ]
    panel("Star", star, lambda x, z: rake(x, z) - 0.031, 0.0015, gold)


def impact_strip(sign, z, height, extent, bow):
    # Sweep a single ribbed profile around both corners into the rubbing
    # strips. Reduce the section depth at the bend to avoid folding it.
    front = sign < 0
    radius = 0.050
    edge = 0.810 if front else 0.820
    x0 = edge - radius
    y0 = extent - bow
    end = 1.680 if front else 1.502
    stations = []
    for x in np.linspace(0, x0, 13):
        stations.append((x, extent - bow * (x / x0) ** 2, 0, 1))
    for a in np.linspace(0, math.pi / 2, 11)[1:]:
        stations.append(
            (x0 + radius * math.sin(a), y0 - radius * (1 - math.cos(a)), math.sin(a), math.cos(a))
        )
    if not front:
        stations.extend([(edge, 1.89, 1, 0), (edge, 1.53, 1, 0)])
    stations.append((edge, end, 1, 0))
    stations = [(-x, y, -nx, ny) for x, y, nx, ny in stations[:0:-1]] + stations
    half = height / 2
    section = [
        (-half, -0.024),
        (-half, -0.006),
        (-half + 0.004, 0),
        (-0.005, 0),
        (-0.003, -0.002),
        (0.003, -0.002),
        (0.005, 0),
        (half - 0.004, 0),
        (half, -0.006),
        (half, -0.024),
    ]
    n = len(section)
    verts, faces = [], []
    for i, (x, y, nx, ny) in enumerate(stations):
        for j, (h, depth) in enumerate(section):
            # Continue the same section all the way to the wheel arch.
            cut = 0.82 * h if not front and y == end and abs(x) == edge else 0
            verts.append((x + nx * depth, sign * (y + ny * depth - cut), z + h))
            if i:
                a, b = n * i + j, n * i + (j + 1) % n
                faces.append((a - n, b - n, b, a))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))])
    strip = mesh("Impact strip", verts, faces if sign > 0 else [f[::-1] for f in faces], rubber)
    strip.data.materials.append(black)
    for f in list(strip.data.polygons)[:-2]:
        f.material_index = int(f.index % n == 4)
    for face in list(strip.data.polygons)[:-2]:
        face.use_smooth = True
    for crease in strip.data.edges:
        a, b = crease.vertices
        crease.use_edge_sharp = a % n == b % n
    # Solid top of the front bumper below the lamp recesses.
    if front:
        pts = []
        for x in [-(edge - 0.013), *np.linspace(-x0, x0, 25), edge - 0.013]:
            y = -extent + bow * (x / x0) ** 2
            start = 0.032 if abs(x) > x0 else 0.014
            pts.extend([(x, y + start, z + half - 0.001), (x, y + 0.181, z + half - 0.001)])
        mesh("Bumper shelf", pts, [(i, i + 2, i + 3, i + 1) for i in range(0, len(pts) - 2, 2)], rubber)


def nose():
    objects.remove(objects["Grille assembly"], do_unlink=True)

    def rake(x, z):
        return -1.995 + 0.31 * (z - 0.55)

    # Build a single pressed surround with four actual openings. Shared
    # edges between bars are internal and must not form bevel seams.
    # Stop the flare at the top slot so the outer bevel keeps its land.
    def slot(z):
        return 0.007 + 0.57 * (z - 0.55), 0.352 + 0.16 * (min(z, 0.612) - 0.55)

    rows = [0.541, 0.554, 0.580, 0.586, 0.612, 0.697]
    points, faces = [], []
    for z in rows:
        a, b = slot(z)
        c = 0.385 - 0.065 * (z - 0.541)
        for x in (-c, -b, -a, a, b, c):
            points.append((x, rake(x, z) - 0.019, z))
    for j in range(5):
        for i in range(5):
            if i in (1, 3) and j in (1, 3):
                continue
            a = j * 6 + i
            faces.append((a, a + 1, a + 7, a + 6))
    grille = mesh("Painted radiator surround", points, faces, red)
    body = grille.modifiers.new("Recess depth", "SOLIDIFY")
    body.thickness = 0.022
    edge = grille.modifiers.new("Pressed edges", "BEVEL")
    edge.width = 0.0016
    edge.segments = 2
    edge.harden_normals = True
    grille.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    box("Radiator shadow", 0, lambda x, z: rake(x, z) + 0.007, 0.585, 0.74, 0.008, 0.089, black)
    for s in (-1, 1):
        for x in (0.101, 0.195, 0.285):
            box(
                "Slat brace",
                s * x,
                lambda x, z: rake(x, z) - 0.002,
                0.583,
                0.005,
                0.007,
                0.068,
                rubber,
                0.001,
            )
        # The dark return behind each slot ends on the same diagonal
        # as the painted bridge under the crest.
        for z in (0.554, 0.586):
            for name, bottom, top, depth in [
                ("Intake lower lip", z - 0.001, z + 0.004, 0.012),
                ("Intake upper lip", z + 0.022, z + 0.027, 0.009),
            ]:
                lo, hi = slot(bottom)
                left, right = slot(top)
                frame = [(s * lo, bottom), (s * hi, bottom), (s * right, top), (s * left, top)]
                panel(name, frame, lambda x, h: rake(x, h) - 0.008, depth, rubber, 0.0007)
    emblem(rake)
    front_fascia()
    for s in (-1, 1):
        box("Repeater seal", s * 0.810, -1.749, 0.516, 0.007, 0.127, 0.032, rubber, 0.003)
        box("Side repeater", s * 0.814, -1.749, 0.516, 0.006, 0.118, 0.024, amber, 0.002)
        front_corner(s)


def front_fascia():
    # Sweep a continuous painted section under the impact strip. The second
    # step turns back into the intake, then rolls forward into the chin.
    objects.remove(objects["Front bumper fascia"], do_unlink=True)
    objects.remove(objects["tripo_part_5"], do_unlink=True)
    section = [
        (0.506, 0.008),
        (0.494, 0.005),
        (0.486, 0.006),
        (0.477, 0.010),
        (0.466, 0.014),
        (0.387, 0.014),
        (0.375, 0.010),
        (0.367, 0),
        (0.363, -0.016),
        (0.356, -0.025),
        (0.319, -0.042),
        (0.308, -0.043),
        (0.283, -0.037),
        (0.267, -0.038),
        (0.261, -0.045),
        (0.260, -0.064),
        (0.283, -0.079),
        (0.447, -0.079),
        (0.506, -0.045),
    ]
    # For the narrow inside bend, keep the radius positive on every row.
    path = [(x, -2.113 + 0.103 * x * x, 0, -1) for x in np.linspace(0, 0.702, 21)]
    for a in np.linspace(0, math.pi / 2, 15)[1:]:
        path.append(
            (
                0.702 + 0.091 * math.sin(a),
                -1.97124 - 0.091 * math.cos(a),
                math.sin(a),
                -math.cos(a),
            )
        )
    path.extend([(0.794, -1.826, 1, 0), (0.794, -1.684, 1, 0)])
    path = [(-x, y, -nx, ny) for x, y, nx, ny in path[:0:-1]] + path
    verts, faces = [], []
    n = len(section)
    for i, (x, y, nx, ny) in enumerate(path):
        for j, (z, d) in enumerate(section):
            # The lower lip sits behind the black centre insert.
            throat = min(1, max(0, (0.495 - abs(x)) / 0.075)) * min(1, max(0, (0.367 - z) / 0.011))
            verts.append((x + nx * d, y + ny * d + 0.024 * throat, z))
            if i:
                a, b = i * n + j, i * n + (j + 1) % n
                faces.append((a - n, a, b, b - n))
    faces.extend([tuple(range(n)), tuple(reversed(range(len(verts) - n, len(verts))))])
    fascia = mesh("Front bumper fascia", verts, [f[::-1] for f in faces], red)
    fascia.data.shade_smooth()
    fascia.data.materials.append(rubber)
    for f in list(fascia.data.polygons)[-2:]:
        f.material_index = 1
        f.use_smooth = False
    # Keep trim seams sharp without faceting the upper rollover.
    for e in fascia.data.edges:
        a, b = e.vertices
        if a % n == b % n and a % n in (0, 8, 14, 15, 16, 17, 18):
            e.use_edge_sharp = True
    impact_strip(-1, 0.518, 0.050, 2.139, 0.061)
    slot = [(-0.470, 0.316), (0.470, 0.316), (0.424, 0.364), (-0.424, 0.364)]
    panel("Lower air intake", slot, -2.063, 0.035, black, 0.004)
    for z, w in [(0.320, 0.923), (0.339, 0.894), (0.358, 0.850)]:
        box("Valance slat", 0, -2.082, z, w, 0.009, 0.004, rubber, 0.001)
    for s in (-1, 1):
        box("Fog surround", s * 0.320, -2.093, 0.344, 0.126, 0.030, 0.048, rubber, 0.004)
        box("Fog lamp", s * 0.320, -2.108, 0.344, 0.110, 0.007, 0.034, white, 0.003)
        for x in np.linspace(0.275, 0.365, 11):
            box(
                "Fog lamp prism",
                s * x,
                -2.112,
                0.344,
                0.002,
                0.002,
                0.030,
                white,
                0.0006,
            )
        indicator(s)
    display_plate()


def indicator(s):
    side = "Left" if s > 0 else "Right"
    lens = material(side + " indicator 3", (0.45, 0.078, 0.004), 0.24, 0.22, 0.38)
    prism = material(side + " indicator 4", (0.32, 0.043, 0.002), 0.19, 0.32, 0.48)

    # Follow the local tangent to the curved bumper so the gasket sits flush.
    def depth(x):
        return -2.127 + 0.103 * (1.12 * abs(x) - 0.560**2)

    def inset(name, u, w, h, d, t, mat, r, z=0.418):
        outline = [(s * (u + i * w / 2), z + j * h / 2) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        return panel(name, outline, lambda x, _: depth(x) - d, t, mat, r)

    inset("Signal gasket", 0.56, 0.212, 0.071, 0.000, 0.009, rubber, 0.004)
    inset("Signal lens", 0.56, 0.201, 0.061, 0.005, 0.006, prism, 0.002)
    inset("Signal reflector", 0.56, 0.139, 0.050, 0.008, 0.003, lens, 0.001)
    for x in np.linspace(0.494, 0.626, 25):
        inset("Signal flute", x, 0.0024, 0.048, 0.0097, 0.0018, prism, 0.0005)
    for z in [0.403, 0.411, 0.419, 0.427, 0.435]:
        inset("Signal rib", 0.56, 0.135, 0.0014, 0.0106, 0.0009, lens, 0, z)
    for x in (0.473, 0.647):
        for r, d, mat in [(0.009, 0.008, rubber), (0.006, 0.010, chrome)]:
            panel(
                "Indicator fastener",
                [(s * x + r * math.cos(a), 0.418 + r * math.sin(a)) for a in np.arange(16) * math.pi / 8],
                depth(x) - d,
                0.003,
                mat,
                0.0005,
            )
        inset("Fastener slot", x, 0.007, 0.0014, 0.0115, 0.001, black, 0)


def display_plate():
    box("Plate surround", 0, -2.133, 0.377, 0.510, 0.028, 0.151, rubber, 0.009)
    box("Front display plate", 0, -2.147, 0.377, 0.484, 0.005, 0.127, plate, 0.002)
    # Angular strokes on the museum display plate. Both A's have open legs.
    glyphs = {
        "S": [
            (1, 1),
            (0.09, 1),
            (0, 0.87),
            (0, 0.57),
            (0.12, 0.43),
            (0.72, 0.33),
            (0.72, 0.24),
            (0, 0.24),
            (0.09, 0),
            (0.91, 0),
            (1, 0.12),
            (1, 0.45),
            (0.89, 0.56),
            (0.28, 0.67),
            (0.28, 0.76),
            (0.94, 0.76),
        ],
        "A": [(0, 0), (0.38, 1), (0.62, 1), (1, 0), (0.72, 0), (0.5, 0.64), (0.28, 0)],
        "G": [
            (1, 1),
            (0.11, 1),
            (0, 0.86),
            (0, 0.40),
            (0.40, 0),
            (1, 0),
            (1, 0.59),
            (0.42, 0.59),
            (0.54, 0.37),
            (0.74, 0.37),
            (0.74, 0.23),
            (0.51, 0.23),
            (0.26, 0.49),
            (0.26, 0.76),
            (0.92, 0.76),
        ],
    }
    for i, ch in enumerate("SAGA"):
        panel(
            "Display name",
            [((i - 2 + u * 0.96) * 0.041, 0.382 + v * 0.039) for u, v in glyphs[ch]],
            -2.150,
            0.002,
            pearlescent,
        )
    label("Display year", "1985", 0, -2.150, 0.351, 0.051, pearlescent)


def lens_texture(mat, name, socket, values):
    """Pack optical patterns into the GLB so they follow the lamp in orbit."""
    h, w = values.shape[:2]
    pixels = np.ones((h, w, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(values, 0, 1)**(1 / 2.2)
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    graph = mat.node_tree
    tex = graph.nodes.new("ShaderNodeTexImage")
    tex.image = image
    shader = graph.nodes.get("Principled BSDF")
    graph.links.new(tex.outputs["Color"], shader.inputs[socket])
    if socket == "Emission Color":
        # Keep the map in glTF. The Gallery controls intensity per circuit.
        shader.inputs["Emission Strength"].default_value = 0.001


def moulded_lenses():
    # The auxiliary lights and mudflap lettering originally share the
    # rear lens colours. Keep those parts on their plain finishes.
    plain = {}
    for obj in objects:
        if obj.type == "MESH" and not obj.name.startswith("Rear lens"):
            for slot in obj.material_slots:
                mat = slot.material
                if mat in (amber, white):
                    if mat not in plain:
                        plain[mat] = mat.copy()
                        plain[mat].name = "Plain " + mat.name
                    slot.material = plain[mat]
    # The horizontal ridges are geometry. Cross-cut facets scatter light
    # from the reflector and remain visible when the brake circuit is on.
    v, u = (np.indices((128, 256)) + 0.5) / np.array([128, 256])[:, None, None]
    for mat, count in [(prism, 39), (stop, 32), (amber, 36), (white, 9)]:
        a = math.tau * count * u
        b = math.tau * 18 * v
        border = np.minimum(np.minimum(u, 1 - u) * 2, np.minimum(v, 1 - v))
        facets = 0.12 * np.sin(a) + 0.09 * np.cos(b) + 0.09 * np.sin(a + b)
        rim = np.clip(border / 0.055, 0, 1)
        if mat == prism:
            pitch = np.where(v < 0.22, a * 0.72, a)
            shade = (0.75 + 0.17 * np.cos(pitch) + 0.025 * np.sin(b)) * (0.70 + 0.30 * rim)
        else:
            shade = (0.83 + facets) * (0.55 + 0.45 * rim)
        tint = mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value[:3]
        lens_texture(mat, mat.name + " facets", "Base Color", shade[:, :, None] * tint)
        if mat == stop:
            beam = np.exp(-6 * ((u - 0.48)**2 + (v - 0.5)**2))
            glow = (0.38 + 0.58 * beam + facets * 0.55) * (0.55 + 0.45 * rim)
            lens_texture(mat, "Stop lamp diffusion", "Emission Color", glow[:, :, None])

    for obj in objects:
        if obj.type != "MESH" or not obj.name.startswith(("Rear lens", "Fluted corner lens")):
            continue
        data = obj.data
        if obj.name.startswith("Rear lens"):
            # Triangulate concave caps before glTF calculates UV tangents.
            bm = bmesh.new()
            bm.from_mesh(data)
            bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 4])
            bm.to_mesh(data)
            bm.free()
        uv = data.uv_layers.new()
        xyz = np.array([v.co[:] for v in data.vertices])
        # Unfold the corner along its return, preserving pitch around the bend.
        across = abs(xyz[:, 0])
        if obj.active_material == prism:
            across = across + xyz[:, 1]
        elif obj.name.startswith("Rear lens indicator"):
            across = across - xyz[:, 1]
        coords = np.column_stack((across, xyz[:, 2]))
        coords = (coords - coords.min(axis=0)) / np.maximum(np.ptp(coords, axis=0), 0.001)
        for loop in data.loops:
            uv.data[loop.index].uv = coords[loop.vertex_index]


def headlamp_optics():
    # Moulded lens with a fine perimeter, wide lower prisms and two
    # banks of vertical flutes under the brow. Both lamps share the UVs.
    v, u = (np.indices((256, 512)) + 0.5) / np.array([256, 512])[:, None, None]
    edge = np.minimum(np.minimum(u, 1 - u) * 2, np.minimum(v, 1 - v))
    band = np.where(v < 0.36, 27, np.where(v < 0.78, 38, 54))
    phase = math.tau * u * np.where(edge < 0.075, 64, band)
    ribs = np.minimum(abs(v - 0.36), abs(v - 0.78))
    lip = np.maximum(0, 1 - np.minimum(abs(edge - 0.075), ribs) / 0.012)
    # Keep the bulb hot while letting the perimeter and flutes read at night.
    focus = np.exp(-12 * ((u - 0.5)**2 + 0.72 * (v - 0.5)**2))
    glow = (0.10 + 0.88 * focus**1.6 + 0.075 * np.cos(phase)) * np.clip(edge / 0.095, 0.18, 1)
    lens_texture(bpy.data.materials["Fluted clear headlamp lens"], "Dipped beam diffusion",
                 "Emission Color", glow[:, :, None])
    slope = 0.36 * np.sin(phase) + 0.048 * np.sin(3 * phase)
    pitch = lip * 0.24 + np.where(edge < 0.075, 0.21, 0.05) * np.sin(32 * math.tau * v)
    pixels = np.ones((256, 512, 4), dtype=np.float32)
    pixels[:, :, 0] = 0.5 + 0.5 * slope
    pixels[:, :, 1] = 0.5 + 0.5 * pitch
    pixels[:, :, 2] = 0.5 + 0.5 * np.sqrt(1 - slope**2 - pitch**2)
    normal = bpy.data.images.new("Pressed lens normal", 512, 256, alpha=False)
    normal.colorspace_settings.name = "Non-Color"
    normal.pixels.foreach_set(pixels.ravel())
    normal.pack()
    nodes = bpy.data.materials["Fluted clear headlamp lens"].node_tree.nodes
    for node in nodes:
        if node.type == "TEX_IMAGE" and node.image.name.startswith("Fluted headlamp lens normal"):
            node.image = normal
            return
    raise ValueError("Missing optical normal map")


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
        *((0.765 - 0.0016 * (i % 2), y) for i, y in enumerate(np.linspace(-1.936, -1.870, 27))),
        (0.755, -1.868),
    ]:
        a = len(points)
        for j, z in enumerate([0.551, 0.557, 0.682, 0.690]):
            points.append((sign * (x - 0.14 * (z - 0.551)), y + 0.235 * (z - 0.551), z))
            if j:
                faces.append((a + j - 5, a + j - 1, a + j, a + j - 4))
    lens = mesh("Fluted corner lens", points, faces if sign > 0 else [f[::-1] for f in faces], prism)
    # Let the bright facets terminate at a continuous silver return.
    lens.data.materials.append(chrome)
    for face in lens.data.polygons:
        if face.index % 3 != 1:
            face.material_index = 1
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

    # Cap the upper return with one continuous dark lip over the junction
    # of the straight upper reveal and the raked corner gasket.
    # Each row runs from the outside of the seal to its folded inner end.
    rows = [
        (0.654, -1.933, 0.654, -1.899), (0.671, -1.935, 0.668, -1.896),
        (0.689, -1.925, 0.682, -1.891), (0.709, -1.915, 0.697, -1.885),
        (0.722, -1.908, 0.708, -1.881), (0.731, -1.903, 0.714, -1.878),
        (0.736, -1.898, 0.718, -1.875), (0.740, -1.891, 0.721, -1.871),
        (0.742, -1.883, 0.723, -1.866), (0.742, -1.872, 0.725, -1.858),
        (0.741, -1.855, 0.728, -1.846), (0.739, -1.837, 0.730, -1.835),
        (0.736, -1.827, 0.730, -1.826),
    ]
    points = []
    for x, y, u, v in rows:
        for t, h in [(0, 0.692), (0, 0.6975), (0.07, 0.699), (0.88, 0.699), (1, 0.698), (1, 0.693)]:
            points.append((sign * (x + t * (u - x)), y + t * (v - y), h))
    faces = [(i, i + 6, i + 7, i + 1)[::sign] for i in range(len(points) - 6) if i % 6 != 5]
    lip = mesh("Corner lens lip", points, faces, rubber)
    for f in lip.data.polygons:
        f.use_smooth = f.index % 5 != 2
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
        cross = [-0.018, -0.013, -0.008, -0.003, 0, 0.003, 0.008, 0.013, 0.018]
        n = len(cross)
        for i, t in enumerate(np.linspace(0, 1, 81)):
            x = side * (0.366 + 0.077 * t)
            y = -1.899 + 0.936 * t
            fade = min(1, t * 7, (1 - t) * 8)
            rise = 0.005 * fade**2 * (3 - 2 * fade)
            for dx in cross:
                hit, pos, _, _ = body.ray_cast((x + dx, y, 1.12), (0, 0, -1))
                assert hit and pos.z > 0.67
                dz = rise * (1 - (dx / 0.018)**2)**2 - 0.001 * (dx / 0.018)**6
                points.append((x + dx, y, pos.z + dz + 0.0015))
            if i:
                for k in range(n - 1):
                    a = (i - 1) * n + k
                    faces.append((a, a + 1, a + n + 1, a + n))
        mesh("Bonnet swage", points, faces, red).data.shade_smooth()
        x = side * 0.317
        hit, pos, _, _ = body.ray_cast((x, -1.052, 1.12), (0, 0, -1))
        assert hit
        box("Washer jet", x, -1.052, pos.z + 0.004, 0.019, 0.024, 0.010, rubber, 0.004)


def side_point(sign, y, z, inset=0):
    return (sign * (0.742 - 0.437 * (z - 0.88) - inset), y, z)


def side_panel(name, sign, outline, outside, inside, mat, bevel=0):
    vertices = [side_point(sign, y, z, depth) for depth in (outside, inside) for y, z in outline]
    n = len(outline)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces.extend((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n))
    return mesh(name, vertices, faces if sign > 0 else [f[::-1] for f in faces], mat, bevel)


def round_stations(rows, guide):
    """Round the bends of an open strip without shortening its straight runs."""
    rows = np.asarray(rows)
    result = [rows[0]]
    steps = np.linalg.norm(np.diff(guide, axis=0), axis=1)
    weights = np.minimum(0.46, 0.026 / steps)
    for i, b in enumerate(rows[1:-1], start=1):
        start = b + weights[i - 1] * (rows[i - 1] - b)
        end = b + weights[i] * (rows[i + 1] - b)
        for t in np.linspace(0, 1, 6):
            result.append((1 - t) ** 2 * start + 2 * t * (1 - t) * b + t**2 * end)
    result.append(rows[-1])
    return np.asarray(result)


def door_frame(name, sign, inner, rear):
    """Loft a pressed, painted surround from the glass channel to the door cut."""
    # Matching stations keep the upper division in line with the lower shut line.
    if rear:
        outer = [
            (0.15825, 0.877),
            (0.23025, 1.237),
            (0.237, 1.267),
            (0.241, 1.284),
            (0.251, 1.289),
            (0.719, 1.289),
            (0.766, 1.286),
            (0.799, 1.278),
            (0.821, 1.259),
            (1.071, 0.950),
            (1.081, 0.931),
            (1.084, 0.912),
            (1.084, 0.900),
            (1.083, 0.889),
            (1.082, 0.877),
        ]
    else:
        outer = [
            (-0.668, 0.877),
            (-0.663, 0.924),
            (-0.277, 1.248),
            (-0.248, 1.269),
            (-0.214, 1.281),
            (-0.145, 1.289),
            (0.213, 1.289),
            (0.226, 1.286),
            (0.232, 1.277),
            (0.22475, 1.237),
            (0.15275, 0.877),
        ]
    # Form a rounded shoulder and a recessed dark edge. The inner flange
    # overlaps the rubber on its back, leaving the painted face unbroken.
    section = [
        (0, 0.007),
        (0, -0.002),
        (0.07, -0.004),
        (0.20, -0.005),
        (0.78, -0.005),
        (0.93, -0.004),
        (1, -0.001),
        (1, 0.007),
    ]
    n = len(section)
    # Round all the channels at the same stations as the glass seal.
    rows = round_stations(list(zip(inner, outer, strict=True)), inner)
    points = []
    for (y, z), (u, v) in rows:
        for t, d in section:
            height = z + t * (v - z)
            tuck = 0.009 * max(0, (0.898 - height) / 0.021) ** 2 if rear and y > 1 else 0
            # Carry the exterior paint around the leading radius and leave
            # only a narrow recessed line where the closed door meets the post.
            if not rear and t == 1 and d < 0:
                d += 0.0058 * np.clip((-u - 0.114) / 0.087, 0, 1)
            points.append(side_point(sign, y + t * (u - y), height, d + tuck))
    faces = []
    for i in range(len(rows) - 1):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(points) - n, len(points)))])
    frame = mesh(name + " frame", points, faces if sign < 0 else [f[::-1] for f in faces], red)
    frame.data.materials.append(rubber)
    for f in frame.data.polygons:
        if f.index < len(faces) - 2:
            foot = not rear and f.center.y < -0.622 and f.center.z < 0.918
            f.material_index = int(f.index % n >= 6 and not foot)
            f.use_smooth = 1 <= f.index % n <= 5 or (not rear and f.index % n == 6)
    if not rear:
        # Smooth along the black return without rounding the paint boundary.
        for edge in frame.data.edges:
            a, b = edge.vertices
            if a % n == b % n == 6:
                edge.use_edge_sharp = True


def glazing():
    # Only the six donor surrounds use six vertices per station. Lamp
    # seals are separate folded strips and must keep their original mesh.
    windows = ["Windshield rubber seal", "Rear window rubber seal"]
    windows.extend(
        f"{side} {row} door window seal" for side in ("Left", "Right") for row in ("front", "rear")
    )
    gasket = material("Window weatherseal", (0.0038, 0.0044, 0.005), 0.64)
    for name in windows:
        obj = objects[name]
        side = "door" in name
        rim = np.array([v.co[:] for v in obj.data.vertices]).reshape(-1, 6, 3).mean(axis=1)
        objects.remove(obj, do_unlink=True)
        if side:
            rear = "rear" in name
            sign = 1 if "Left" in name else -1
            if rear:
                outline = [
                    (0.190, 0.879),
                    (0.262, 1.238),
                    (0.268, 1.257),
                    (0.277, 1.266),
                    (0.289, 1.269),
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
                    (0.189, 1.265),
                    (0.195, 1.254),
                    (0.196, 1.238),
                    (0.124, 0.879),
                ]
            door_frame(name, sign, outline, rear)
            rim = np.array([side_point(sign, y, z) for y, z in outline])
        else:
            # Cut the coarse donor corners into short, tangent segments.
            for _ in range(2):
                step = (np.roll(rim, -1, 0) - rim) * 0.18
                rim = np.stack((rim + step, np.roll(rim, -1, 0) - step), axis=1).reshape(-1, 3)
            rim = rim.mean(0) + (rim - rim.mean(0)) * 1.019
            if name.startswith("Rear window"):
                # Seat the upper corners clear of the scanned return. Move
                # the glass and gasket together and keep the base fixed.
                lift = np.clip((np.abs(rim[:, 0]) - 0.42) / 0.07, 0, 1)
                lift *= np.clip((rim[:, 2] - 1.13) / 0.075, 0, 1)
                rim[:, 1] += 0.006 * lift
                rim[:, 2] += 0.003 * lift
        center = rim.mean(axis=0)
        normal = np.cross(rim[1] - center, rim[2] - center)
        if normal @ (center - [0, 0.3, 0.78]) < 0:
            rim = rim[::-1]
        # Offset parallel to both neighbouring edges, preserving the width
        # around acute corners. The reveal has depth and shares its inner
        # contour with the pane, even when viewed through an open door.
        rows, faces = [], []
        # The fixed seals return into the body aperture. The door seals
        # sit in their shallow pressed channels, proud of the recessed glass.
        # One rolled bead per pane. Preserve the front glass seat for
        # wiper contact and the buried flange that closes the door frame.
        width = 0.010 if side else 0.009 if name.startswith("Windshield") else 0.0115
        depth, lip = (0.008, 0.003) if side else (0.023, 0.004)
        rise = 0.0019 if side else 0.0024
        profile = [
            (-lip, -depth), (-lip, 0.0003), (-lip + 0.001, rise * 0.56),
            (-0.001, rise * 0.88), (0.002, rise), (width * 0.59, rise * 0.95),
            (width - 0.002, rise * 0.75), (width - 0.0006, rise * 0.4), (width, 0),
        ]
        seat = len(profile) - 1
        if side:
            profile.append((width, -depth))
        n = len(rim)
        for i, pt in enumerate(rim):
            a, b = pt - rim[i - 1], rim[(i + 1) % n] - pt
            a /= np.linalg.norm(a)
            b /= np.linalg.norm(b)
            normal = np.cross(pt - center, a + b)
            normal /= np.linalg.norm(normal)
            inward = np.cross(normal, a + b) / (1 + a @ b)
            section = [pt + inward * offset + normal * height for offset, height in profile]
            if not side:
                # Keep the hidden lip parallel to the bowed pane. At the
                # rear corners it turns down onto the raised parcel shelf.
                edge = section[seat]
                corner = np.clip((1.075 - edge[2]) / 0.060, 0, 1) if name.startswith("Rear") else 0
                reach = 0.025 + 0.030 * corner
                taper = 1
                if name.startswith("Windshield"):
                    # The cant rail takes over at the top of each A post.
                    post = np.clip((abs(edge[0]) - 0.414) / 0.093, 0, 1)
                    taper -= 0.46 * post
                    reach = (reach + 0.026 * np.clip((edge[2] - 1.18) / 0.065, 0, 1)) * taper
                    # A continuous inner flap along each side bridges the
                    # folded body lip behind the screen into the dash corners.
                    # Run the lining across the folded steel at full depth
                    # until it turns under the headliner. A tapered midsection
                    # would expose the lip as a sliver at oblique angles.
                    header = np.clip((edge[2] - 1.175) / 0.073, 0, 1)
                    reach += header * 0.018
                    reach += post * max(0, 0.069 - reach)
                for fraction, drop in [
                    (0.68, 0.00035), (1, 0.0008), (1.04, 0.003), (1.12, 0.021), (1.16, 0.040)
                ]:
                    section.append(edge + (center - edge) * (reach * fraction) - normal * (drop * taper))
            rows.append(section)
        # Round the already offset sections together. Offsetting a tight
        # bend after subdivision can turn the inner rubber lip inside out.
        if side:
            rows = round_stations(rows, rim[:, 1:])
        else:
            # Round the bend of the entire section so the pane shares
            # the finished seat even at the two tight lower corners.
            rows = np.asarray(rows)
            mid = (rows + np.roll(rows, -1, axis=0)) * 0.5
            rows = np.stack(((np.roll(mid, 1, axis=0) + 6 * rows + mid) / 8,
                             mid), axis=1).reshape(-1, rows.shape[1], 3)
        n = len(rows)
        points = np.asarray(rows).reshape(-1, 3)
        count = len(rows[0])
        inner = [row[seat] for row in rows]
        for i in range(n):
            for j in range(count):
                k = i * count + j
                m = i * count + (j + 1) % count
                faces.append((k, (k + count) % (n * count), (m + count) % (n * count), m))
        seal = mesh(name, points, faces, gasket)
        front = name.startswith("Windshield")
        if front:
            # The liner turns under the pane into the dash and pillars.
            # Its exposed edge is separate from the outer rubber bead.
            liner = material("Windscreen inner trim", (0.031, 0.038, 0.046), 0.81)
            seal.data.materials.append(liner)
        for f in seal.data.polygons:
            j = f.index % count
            f.use_smooth = 1 <= j <= count - 3
            if front and seat <= j < count - 1:
                f.material_index = 1
        pane = mesh(
            name.replace("rubber seal", "glass").replace("seal", "glass"),
            [*inner, center],
            [(i, (i + 1) % n, n) for i in range(n)],
            side_glass if side else windshield if name.startswith("Windshield") else glass,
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
        if v.co.y < -0.544 and v.co.z > 0.866:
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

    # The plenum folds into each wing. Share its last section so the
    # opening is closed even when viewed under the lip with the lid up.
    for side in (-1, 1):
        edge = [(abs(x), y, z) for x, y, z in points[-7:]]
        rows = [edge, [
            (0.650, -0.939, 0.858), (0.650, -0.939, 0.879), (0.650, -0.922, 0.882),
            (0.650, -0.864, 0.887), (0.650, -0.771, 0.908), (0.650, -0.755, 0.911),
            (0.650, -0.755, 0.864),
        ], [
            (0.690, -0.939, 0.852), (0.690, -0.939, 0.872), (0.694, -0.922, 0.876),
            (0.702, -0.864, 0.880), (0.711, -0.781, 0.890), (0.713, -0.758, 0.891),
            (0.713, -0.758, 0.862),
        ]]
        vertices = [(side * x, y, z) for row in rows for x, y, z in row]
        quads = [(i, i + 7, i + 8, i + 1)[::side] for i in range(14) if i % 7 != 6]
        end = mesh("Scuttle return", vertices, quads, red)
        end.data.shade_smooth()
        end.data.normals_split_custom_set_from_vertices([
            Vector((side * 0.08, -0.18, 1)).normalized() for _ in vertices
        ])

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
        # Taper the loaded end of the spring strip into the narrower blade clip.
        vertices, faces = [], [(0, 3, 2, 1)]
        for i, (x, y, z) in enumerate(path):
            w = width[i] if isinstance(width, tuple) else width
            h = thickness[i] if isinstance(thickness, tuple) else thickness
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                # The rubber lip narrows towards the pane.
                scale = 0.48 if name == "Wiper blade" and b < 0 else 1
                vertices.append((x, y + a * w * scale / 2, z + b * h / 2))
            if i:
                for j in range(4):
                    a, b = 4 * i + j, 4 * i + (j + 1) % 4
                    faces.append((a - 4, b - 4, b, a))
        faces.append(tuple(range(len(vertices) - 4, len(vertices))))
        mesh(name, vertices, faces, mat, 0.0008)

    # Right-hand drive tandem pair. Leave enough radial reach for the driver's
    # sight line while keeping both inboard tips apart when parked.
    for pivot, center, span in [(-0.483, -0.143, 0.480), (-0.019, 0.352, 0.456)]:
        base = crown(pivot)
        for r, z, h, mat in [(0.016, base + 0.007, 0.008, rubber), (0.011, base + 0.015, 0.014, steel)]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=h, location=(pivot, -0.868, z))
            obj = bpy.context.object
            obj.data.uv_layers.remove(obj.data.uv_layers.active)
            obj.name = "Wiper pivot"
            obj.data.materials.append(mat)
            bevel = obj.modifiers.new("Rolled rim", "BEVEL")
            bevel.width = 0.002
            bevel.segments = 3
            bevel.harden_normals = True

        def blade(x, lift, screen=glass_obj, passenger=center > 0):
            # Each strip follows one continuous bow above the lower gasket.
            y = -0.795 + 0.247 * x * x if passenger else -0.791 - 0.012 * x + 0.20 * x * x
            hit, point, _, _ = screen.ray_cast((x, y, 1.4), (0, 0, -1))
            assert hit, (x, y)
            return (x, y, point.z + lift)

        arm(
            "Wiper blade",
            [blade(x, 0.005) for x in np.linspace(center - span / 2, center + span / 2, 21)],
            0.009,
            0.009,
            rubber,
        )
        for side in [-1, 1]:
            start = center + side * span * 0.275
            arm(
                "Blade yoke",
                [
                    blade(start + d * span, z)
                    for d, z in [
                        (-0.19, 0.008), (-0.17, 0.011), (-0.07, 0.0165), (0, 0.0175),
                        (0.07, 0.0165), (0.17, 0.011), (0.19, 0.008),
                    ]
                ],
                0.006,
                0.004,
                steel,
            )
        arm(
            "Blade bridge",
            [
                blade(center + d * span, z)
                for d, z in [
                    (-0.28, 0.017), (-0.24, 0.020), (-0.10, 0.026), (-0.04, 0.027),
                    (0.04, 0.027), (0.10, 0.026), (0.24, 0.020), (0.28, 0.017),
                ]
            ],
            0.007,
            0.004,
            steel,
        )
        x, y, z = blade(center, 0.031)
        arm(
            "Wiper arm",
            [
                (pivot - 0.003, -0.868, base + 0.0215),
                (pivot + 0.018, -0.864, base + 0.023),
                (pivot + 0.060, -0.855, base + 0.035),
                (pivot + 0.070, -0.853, base + 0.038),
                (center - 0.085, y - 0.032, z - 0.012),
                (center - 0.055, y - 0.024, z - 0.005),
                (center - 0.030, y - 0.014, z + 0.001),
                (center - 0.012, y - 0.004, z + 0.003),
                (center, y, z + 0.003),
            ],
            (0.016, 0.016, 0.013, 0.010, 0.009, 0.009, 0.008, 0.008, 0.008),
            (0.008, 0.008, 0.008, 0.005, 0.005, 0.005, 0.005, 0.005, 0.005),
            steel,
        )
        box("Wiper coupler", x, y, z, 0.026, 0.014, 0.013, rubber, 0.003)
        box("Coupler pin", x, y, z + 0.006, 0.006, 0.006, 0.003, steel, 0.001)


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
        # Seat the return on top of the actual corner seal.
        if 0.635 < abs(x) < 0.75 and -1.95 < y < -1.82 and 0.685 < z < 0.712:
            limit = np.interp(abs(x), [0.635, 0.662, 0.705, 0.718, 0.73, 0.738],
                              [-1.9, -1.893, -1.879, -1.869, -1.846, -1.818])
            w = min(1, (z - 0.685) / 0.008, (0.712 - z) / 0.009, (abs(x) - 0.635) / 0.023)
            v.co.y += w * max(0, limit - y)
    body.update()
    for f in body.polygons:
        x, y, z = f.center
        if (y > 1.83 and 0.39 < z < 0.631) or (y < -1.65 and 0.34 < z < 0.502):
            f.material_index = 1
        elif y < -1.795 and abs(x) > 0.649 and 0.527 < z < 0.708:
            f.material_index = 2
    mirror = material("Silvered mirror glass", (0.77, 0.84, 0.88), 0.047, 0.96, 0.16)
    for sign, side in [(1, "L"), (-1, "R")]:
        objects.remove(objects["Door mirror " + side], do_unlink=True)
        door_mirror(sign, side, mirror)


def door_mirror(sign, side, mirror):
    # The base is flush with the triangular door sail. A short folding
    # knuckle supports the housing without carrying the paint onto the glass.
    side_panel(
        "Mirror shoe " + side,
        sign,
        [(-0.668, 0.899), (-0.658, 0.894), (-0.591, 0.889),
         (-0.58, 0.891), (-0.573, 0.898), (-0.571, 0.909),
         (-0.571, 0.953), (-0.575, 0.960), (-0.584, 0.963),
         (-0.595, 0.960), (-0.661, 0.929), (-0.671, 0.920),
         (-0.674, 0.912), (-0.673, 0.905)],
        -0.009,
        0.0075,
        rubber,
        bevel=0.003,
    )
    # Loft a waisted mounting boss from the triangular shoe into the cap.
    rings = []
    for x, radius in [(0.727, 0.025), (0.737, 0.026), (0.743, 0.025),
                      (0.750, 0.021), (0.758, 0.021), (0.767, 0.025), (0.776, 0.026)]:
        rings.append([(sign * x, -0.654 + radius * 0.98 * math.cos(a),
                       0.920 + radius * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]])
    points = [p for ring in rings for p in ring]
    faces = [(j, k, k + 24, j + 24) for i in range(0, len(points) - 24, 24)
             for j in range(i, i + 24) for k in [i + (j - i + 1) % 24]]
    faces.extend([tuple(reversed(range(24))), tuple(range(len(points) - 24, len(points)))])
    boss = mesh("Mirror pivot " + side, points, faces if sign > 0 else [q[::-1] for q in faces], rubber)
    for face in boss.data.polygons:
        face.use_smooth = face.index < len(faces) - 2
    # Loft the convex painted cap into a turned lip. Each row specifies
    # scale and setback from the edge of the glass.
    outline = []
    for i, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        r = 0.012 if sx > 0 else 0.008
        for a in np.linspace(i * math.pi / 2, (i + 1) * math.pi / 2, 7):
            u = sx * (0.091 - r) + r * math.cos(a)
            h = sz * (0.050 - r) + r * math.sin(a)
            outline.append((u + 0.056 * h, h * (1 - 0.84 * u) + 0.044 * u))
    n = len(outline)

    def shell(name, rings, mat, front=False, back=False):
        points, faces = [], []
        for i, (scale, depth) in enumerate(rings):
            for j, (u, h) in enumerate(outline):
                x = scale * u
                points.append((sign * (0.834 + x), -0.587 + 0.32 * x + depth, 0.934 + h * scale))
                if i:
                    a = i * n + j
                    b = i * n + (j + 1) % n
                    faces.append((a - n, a, b, b - n))
        if front:
            faces.append(tuple(range(n)))
        if back:
            faces.append(tuple(reversed(range(len(points) - n, len(points)))))
        obj = mesh(
            "Mirror " + name + " " + side, points, faces if sign > 0 else [f[::-1] for f in faces], mat
        )
        obj.data.shade_smooth()
        if back:
            # A single convex normal field across the cap and the rings
            # prevents the central polygon from reflecting as a flat disc.
            obj.data.normals_split_custom_set_from_vertices([
                Vector((-sign * (0.32 - 1.32 * (sign * v.co.x - 0.834)), 1,
                        1.72 * (v.co.z - 0.934))).normalized() for v in obj.data.vertices
            ])
        if front:
            # A shallow compound crown avoids diagonal reflections from
            # the triangulated end cap of the rounded rectangle.
            normals = []
            for v in obj.data.vertices:
                x, y, z = v.co
                u = x * sign - 0.834
                depth = y + 0.587 - 0.32 * u
                target = Vector((sign * (0.32 + 2.4 * u), -1, 6.1 * (z - 0.934))).normalized()
                weight = np.interp(depth, [-0.081, -0.052], [1, 0])
                normals.append(v.normal.lerp(target, weight).normalized())
            obj.data.normals_split_custom_set_from_vertices(normals)
        return obj

    shell(
        "shell",
        [
            (0.12, -0.088),
            (0.39, -0.087),
            (0.71, -0.081),
            (0.88, -0.069),
            (0.95, -0.052),
            (0.997, -0.021),
            (1, -0.012),
            (0.982, -0.008),
            (0.949, -0.007),
        ],
        red,
        front=True,
    )
    shell(
        "bezel",
        [
            (0.949, -0.007),
            (0.969, -0.006),
            (0.974, -0.003),
            (0.954, 0),
            (0.901, 0),
            (0.882, -0.003),
            (0.882, -0.011),
            (0.825, -0.013),
        ],
        rubber,
    )
    shell("pane", [(0.884, -0.009), (0.86, -0.007), (0.72, -0.006), (0.46, -0.0045), (0.19, -0.004)], mirror, back=True)


def tail():
    impact_strip(1, 0.545, 0.046, 2.156, 0.027)
    box("Rear plate recess", 0, 2.069, 0.73, 0.626, 0.033, 0.164, rubber, 0.004)
    box("Rear exhibition plate", 0, 2.088, 0.73, 0.57, 0.009, 0.139, plate, 0.003)
    for sign in (-1, 1):
        for h in (0.672, 0.788):
            circle = [
                (sign * 0.264 + 0.004 * math.cos(a), h + 0.004 * math.sin(a))
                for a in np.linspace(0, math.tau, 16, endpoint=False)
            ]
            panel("Plate screw", circle, 2.094, 0.003, chrome, 0.0006)
    label("Rear display", "SAGA  1985", 0, 2.093, 0.729, 0.080, pearlescent, True)
    for name, text, x in [("Manufacturer", "PROTON", 0.468), ("Model", "SAGA", -0.502)]:
        badge = label(name, text, x, 2.05, 0.866, 0.040, chrome, True)
        badge.data.bevel_depth = 0.00045
        badge.data.bevel_resolution = 1
        badge.data.offset = 0.0006
        badge.data.shear = 0.15
        badge.data.extrude = 0.0025
    lock = [
        (0.014 * math.cos(a), 0.864 + 0.014 * math.sin(a))
        for a in np.linspace(0, math.tau, 24, endpoint=False)
    ]
    panel("Boot latch", lock, 2.056, 0.019, chrome, 0.002)
    for radius, y, mat in [(0.76, 2.066, black), (0.68, 2.067, pearlescent)]:
        panel(
            "Lock barrel",
            [(x * radius, 0.864 + (z - 0.864) * radius) for x, z in lock],
            y,
            0.0015,
            mat,
            0.0003,
        )
    reflector = material("Amber reflector", (0.42, 0.045, 0.001), 0.2, 0.21, 0.38)
    box("Boot key slot", 0, 2.068, 0.864, 0.003, 0.002, 0.015, black)
    for s in (-1, 1):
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


def lower_trim():
    # The rear wheel liners include rough stubs of the original mudflaps.
    # Tuck the stubs inside the new rubber and retain the upper arch lining.
    for name in ("tripo_part_20", "tripo_part_21"):
        liner = objects[name].data
        liner.materials[0] = rubber
        for v in liner.vertices:
            x, y, z = v.co
            if y > 1.33 and z < 0.395:
                v.co.x = math.copysign(min(abs(x), 0.760 + max(0, z - 0.32) * 0.81), x)
                v.co.y = min(y, 1.391 + (0.395 - z) * 0.10)
    for name in ("tripo_part_31", "tripo_part_34"):
        objects.remove(objects[name], do_unlink=True)
    for s in (-1, 1):
        for rear in (False, True):
            # A wider lower tongue follows the tread. The top sits inside
            # the wheelhouse, swept back at the sill as on the saloon.
            y0 = 1.397 if rear else -0.994
            x0 = 0.798 if rear else 0.802
            z0 = 0.140 if rear else 0.171
            outline = [
                (0.582, z0 + 0.019),
                (0.600, z0),
                (x0 - 0.012, z0),
                (x0, z0 + 0.012),
                (x0, 0.294),
                (x0 - 0.010, 0.349),
                (0.745, 0.379),
                (0.618, 0.341),
            ]

            def rake(x, z, origin=y0, slope=0.29 if rear else 0.12):
                return origin + slope * (0.36 - z)

            if not rear:
                # Return the upper edge into the wheel well behind the rubber.
                # The uneven stamped sill needs a deeper mount than the rear.
                # Moulded return tapers down the outside of the rocker.
                edge = [
                    (-0.985, 0.257),
                    (-0.955, 0.262),
                    (-0.919, 0.344),
                    (-0.918, 0.374),
                    (-0.936, 0.385),
                    (-0.995, 0.385),
                ]
                vertices = [(s * x, y, z) for x in (0.803, 0.631) for y, z in edge]
                n = len(edge)
                faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
                faces.extend((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n))
                mesh(
                    "Front flap mount",
                    vertices,
                    faces if s > 0 else [f[::-1] for f in faces],
                    rubber,
                    0.006,
                )

            panel(
                "Rear mudflap" if rear else "Front mudflap",
                [(s * x, z) for x, z in outline],
                rake,
                0.012,
                rubber,
                0.003,
            )
            for x in (0.655, 0.752):
                panel(
                    "Flap fixing",
                    [
                        (s * x + 0.005 * math.cos(a), 0.283 + 0.005 * math.sin(a))
                        for a in np.arange(12) * math.pi / 6
                    ],
                    rake(0, 0.283) + 0.006,
                    0.003,
                    black,
                    0.0005,
                )
            if rear:
                marking = label(
                    "Mudflap script",
                    "PROTON",
                    s * 0.696,
                    rake(0, z0 + 0.041) + 0.007,
                    z0 + 0.041,
                    0.021,
                    white,
                    True,
                )
                marking.rotation_euler.x -= math.atan(0.29)

    # One understated steel outlet on the right, with a rolled edge and
    # a blackened bore. The far end is seated inside the back box.
    steel = material("Exhaust steel", (0.055, 0.054, 0.050), 0.54, 0.54)
    iron = material("Silencer casing", (0.018, 0.018, 0.017), 0.67, 0.31)
    box("Rear silencer", -0.430, 1.721, 0.315, 0.164, 0.406, 0.110, iron, 0.036)
    profile = [
        (1.899, 0.304, 0.024),
        (1.96, 0.289, 0.024),
        (2.023, 0.283, 0.024),
        (2.105, 0.275, 0.024),
        (2.111, 0.275, 0.026),
        (2.113, 0.275, 0.025),
        (2.113, 0.275, 0.021),
        (2.109, 0.275, 0.020),
        (2.016, 0.283, 0.020),
    ]
    n = 32
    pts = [
        (-0.430 + r * math.cos(a), y, z + r * math.sin(a))
        for y, z, r in profile
        for a in np.arange(n) * math.tau / n
    ]
    faces = []
    for k in range(len(profile) - 1):
        for i in range(n):
            a = k * n + i
            b = k * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    faces.append(tuple(reversed(range(len(pts) - n, len(pts)))))
    pipe = mesh("Tailpipe", pts, faces, steel)
    pipe.data.materials.append(black)
    for f in pipe.data.polygons:
        f.material_index = int(f.index >= 7 * n)
        f.use_smooth = f.index < 5 * n


def combine_lamp_parts():
    # Batch the fine optical ribs by circuit. The viewer infers the side
    # from each mesh's bounds, so never join left and right together.
    for s in (-1, 1):
        for key, parts in [
            ("Fog lamp", ("Fog lamp",)),
            ("Signal lens", ("Signal lens", "Signal reflector", "Signal flute", "Signal rib")),
        ]:
            group = [o for o in objects if o.name.startswith(parts) and s * o.data.vertices[0].co.x > 0]
            bpy.ops.object.select_all(action="DESELECT")
            for o in group:
                o.select_set(True)
            bpy.context.view_layer.objects.active = next(o for o in group if o.name.split(".")[0] == key)
            bpy.ops.object.join()


def combine_dashboard():
    # Keep the horn ribs with the moving pad in one draw call.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name.startswith(("Horn pad grip", "Horn pad edge", "Horn pad face")):
            obj.select_set(True)
    bpy.context.view_layer.objects.active = objects["Horn pad face"]
    bpy.ops.object.join()
    # Batch fixed details after text conversion. Leave all four pointer pivots,
    # lamps and steering column separate for runtime animation.
    prefixes = ("Gauge tick", "Gauge print", "Gauge ring", "Dial face", "Needle cap",
                "Control ", "Radio ", "Vent ", "Cassette ", "Heater print",
                "Console ", "Fascia ", "Slider ", "Temperature scale", "Column stalk", "Column grip", "Stalk collar")
    group = [o for o in objects if o.name.startswith(prefixes) and not o.parent]
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects["Dial face"]
    bpy.ops.object.join()
    dash = bpy.context.view_layer.objects.active
    dash.name = "Dashboard details"
    # Converted labels bring unused UVs into the untextured, bevelled dial faces.
    while dash.data.uv_layers:
        dash.data.uv_layers.remove(dash.data.uv_layers[0])


def optimize():
    # Keep the v3 albedo. Matte cabin trim needs no metal maps.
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
            "tripo_part_17",
        ]:
            ratio = 0.38
        else:
            continue
        decimate = obj.modifiers.new("Web mesh", "DECIMATE")
        decimate.ratio = ratio


nose()
headlamp_optics()
bonnet()
glazing()
scuttle()
trim()
lower_trim()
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
combine_lamp_parts()
combine_dashboard()
moulded_lenses()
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
assert not objects["Shell"].data.validate()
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
