"""Check exported hinge animations in Blender 5.1 at 30 fps."""

import sys
from collections import Counter
from itertools import combinations, pairwise, product
from math import radians

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
hinges = [o for o in scene.objects if o.name.endswith("Hinge")]
assert len(hinges) == 6
for hinge in hinges:
    anim = hinge.animation_data
    anim.action = None
    (track,) = anim.nla_tracks
    track.mute = False
    assert track.name == "Open" + hinge.name.removesuffix("Hinge")


def tree(meshes):
    points, faces = [], []
    for obj in meshes:
        offset = len(points)
        points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in f.vertices) for f in obj.data.polygons)
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


scene.frame_set(1)
meshes = [o for o in scene.objects if o.type == "MESH"]
wheels = {}
for o in meshes:
    assert all(f.area >= 1e-12 for f in o.data.polygons), o.name
    if o.name.startswith("Sport wheel"):
        points = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        assert abs(points[:, 2].min()) < 0.001
        wheels[o.name.removeprefix("Sport wheel ")] = (points.min(0) + points.max(0)) / 2

assert len(wheels) == 4
for side in ("left", "right"):
    assert abs(wheels["rear " + side][1] - wheels["front " + side][1] - 2.38) < 0.005
for axle, track_width in (("front", 1.39), ("rear", 1.34)):
    assert abs(wheels[axle + " left"][0] - wheels[axle + " right"][0] - track_width) < 0.002

# A seal must have closed returns, meet the pane and follow its own door.
# glTF splits coincident vertices at hard normal boundaries, so weld by
# position before testing whether each triangle edge has two adjacent faces.


def vertex_keys(obj):
    return [tuple(round(c, 6) for c in v.co) for v in obj.data.vertices]


# Both materials must share a closed surface after glTF splits the insert.
pads = [o for o in meshes if o.name.startswith(("Front cushion", "Front backrest", "Rear cushion", "Rear backrest"))]
assert len(pads) == 6
for pad in pads:
    keys = vertex_keys(pad)
    edges = Counter(tuple(sorted((keys[a], keys[b]))) for f in pad.data.polygons for a, b in f.edge_keys)
    assert set(edges.values()) == {2} and len(pad.data.materials) == 2, pad.name
print("Passed six closed upholstered panels.")


for prefix in (
    "Windshield",
    "Rear window",
    "Left front door window",
    "Right front door window",
    "Left rear door window",
    "Right rear door window",
):
    door = "door" in prefix
    seal = scene.objects[prefix + (" seal" if door else " rubber seal")]
    pane = scene.objects[prefix + " glass"]
    assert seal.parent == pane.parent and seal.matrix_world == pane.matrix_world, prefix
    vertices = vertex_keys(seal)
    edges = Counter(
        tuple(sorted((vertices[a], vertices[b]))) for face in seal.data.polygons for a, b in face.edge_keys
    )
    assert set(edges.values()) == {2}, (prefix, "open seal")
    assert len(set(vertex_keys(pane)) - set(vertices)) == 1, (prefix, "detached pane")
    if door:
        side, row = prefix.split()[:2]
        key = row.title() + side
        assert seal.parent == scene.objects[key + "Hinge"], key
        frame = scene.objects[prefix + " seal frame"]
        assert frame.parent == seal.parent, (key, "window frame hinge")
        # The bevelled channel and folded ends must stay watertight through
        # glTF normal splits, including where the material changes.
        for trim in (frame, scene.objects["Window scraper " + key]):
            keys = vertex_keys(trim)
            counts = Counter(
                tuple(sorted((keys[a], keys[b]))) for face in trim.data.polygons for a, b in face.edge_keys
            )
            assert set(counts.values()) == {2}, (key, trim.name, "open trim")
        for neighbor in (seal, scene.objects[key]):
            assert tree([frame]).overlap(tree([neighbor])), (key, "loose frame", neighbor.name)
        scraper = scene.objects["Window scraper " + key]
        assert scraper.parent == seal.parent, key
        for neighbor in [seal, scene.objects[key]]:
            assert tree([scraper]).overlap(tree([neighbor])), (
                key,
                "detached window scraper",
                neighbor.name,
            )
        assert tree([seal]).overlap(tree([scene.objects[key]])), (key, "floating at belt")
        if row == "rear":
            bar = scene.objects["Quarter light " + side]
            assert bar.parent == seal.parent and tree([bar]).overlap(tree([seal])), key
# Test the moving liner as an assembly after export. Each perimeter
# must be closed and seated, including around the rear wheel arch.
for side in ("Left", "Right"):
    for row in ("Front", "Rear"):
        key = row + side
        door = scene.objects[key]
        lining, seal, plate, throat = [
            scene.objects[prefix + key]
            for prefix in ("Inner door ", "Door perimeter ", "Latch plate ", "Latch throat ")
        ]
        assert all(obj.parent == door.parent for obj in (lining, seal, plate, throat)), key
        for obj in (lining, seal):
            vertices = vertex_keys(obj)
            edges = Counter(
                tuple(sorted((vertices[a], vertices[b])))
                for face in obj.data.polygons for a, b in face.edge_keys
            )
            assert set(edges.values()) == {2}, (obj.name, "open edge")
        skin = tree([lining])
        for neighbor in (door, seal, plate):
            assert skin.overlap(tree([neighbor])), (key, "detached", neighbor.name)
        assert tree([plate]).overlap(tree([throat])), key
        screws = [o for o in door.parent.children if o.name.startswith("Latch screw")]
        assert len(screws) == 2 and all(tree([plate]).overlap(tree([o])) for o in screws), key

for pane, prefixes in [
    ("Windshield glass", ("Roof lining", "Wiper coupler")),
    ("Rear window glass", ("Roof lining", "Quarter lining", "Parcel shelf")),
]:
    pane_tree = tree([scene.objects[pane]])
    for prefix in prefixes:
        parts = [o for o in meshes if o.name.startswith(prefix)]
        assert len(parts) == (2 if prefix in ("Quarter lining", "Wiper coupler") else 1), prefix
        for part in parts:
            assert not pane_tree.overlap(tree([part])), (pane, part.name)
for joint in [o for o in meshes if o.name.startswith("Wiper coupler")]:
    for prefix in ("Blade bridge", "Wiper arm", "Coupler pin"):
        contacts = [o for o in meshes if o.name.startswith(prefix) and tree([joint]).overlap(tree([o]))]
        assert len(contacts) == 1, (joint.name, prefix)
print("Passed door lining, seal, latch, screen clearance and wiper joint checks.")

deps = bpy.context.evaluated_depsgraph_get()

# The original scan used to poke through both sides of the shift gaiter.
# Probe the exposed horizontal ledges and the new insert on the knob.
for xx in (-0.070, 0.070):
    for yy in (-0.319, -0.194, -0.15):
        hit, point, _, _, obj, _ = scene.ray_cast(deps, (xx, yy, 0.735), (0, 0, -1))
        assert hit and obj.name == "Shift console", (xx, yy, obj.name if hit else "gap")
        assert abs(point.z - 0.5005) < 0.0002, point
hit, point, _, _, obj, _ = scene.ray_cast(deps, (0.005, -0.225, 0.75), (0, 0, -1))
selector = scene.objects["Gear selector"]
assert hit and obj.name == "Console shift insert" and obj.parent == selector
assert abs(point.z - 0.6935) < 0.0002, point
assert all(scene.objects[name].parent == selector for name in ("Gear lever", "Shift knob"))
assert len([o for o in selector.children if o.name.startswith("Console gear")]) == 6
assert len([o for o in selector.children if o.name.startswith("Console gate")]) == 4

# Each pressed crease has the same depth on both moving leaves.
for sign in (-1, 1):
    for yy in (-0.54, -0.18, 0.09, 0.195, 0.43, 0.73):
        for z, width in [(0.640, 0.804), (0.657, 0.798)]:
            hit, point, _, _, obj, _ = scene.ray_cast(deps, (sign, yy, z), (-sign, 0, 0))
            assert hit and abs(sign * point.x - width) < 0.0002, (sign, yy, z, point)
print("Passed console, gear insert and pressed door crease checks.")

# Follow the centre shut line from the door shoulder to the roof.
# At every height the two edges must be painted, with a recessed
# stationary post between the moving leaves.
for sign, side in ((1, "Left"), (-1, "Right")):
    for z in np.linspace(0.902, 1.237, 336):
        mid = 0.1555 + 0.2 * (z - 0.877)
        for offset, part in [(-0.012, "front"), (0.012, "rear"), (0, None)]:
            hit, _, _, index, obj, _ = scene.ray_cast(deps, (sign, mid + offset, z), (-sign, 0, 0))
            assert hit, (side, z, "open centre post")
            if part is None:
                assert obj.name.startswith("B pillar trim"), (side, z, obj.name)
            else:
                assert obj.name == side + " " + part + " door window seal frame", (side, z, obj.name)
                assert (
                    obj.data.materials[obj.data.polygons[index].material_index].name
                    == "Refinished bonnet enamel"
                )
    for part, start, end in [("Front", -0.56, 0.147), ("Rear", 0.163, 1.030)]:
        for y in np.linspace(start, end, 400):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (sign, y, 0.885), (-sign, 0, 0))
            assert hit and obj.name == "Window scraper " + part + side, (
                side,
                y,
                obj.name if hit else "gap",
            )
# Follow the view through each front pane to the inside of its own A post.
# The driver's binnacle blends into the padded dash at its toe and
# encloses the gauges at its tall end.
hood = scene.objects["Instrument hood"]
for neighbor in ("Gauge cluster", "Padded dashboard"):
    assert tree([hood]).overlap(tree([scene.objects[neighbor]])), neighbor
for y, lo, hi in ((-0.69, 0.88, 0.9), (-0.6, 0.92, 0.94), (-0.47, 0.94, 0.96)):
    hit, pt, _, _ = hood.ray_cast((-0.317, y, 1.1), (0, 0, -1))
    assert hit and lo < pt.z < hi, (y, "instrument brow")

# Follow the joints through each parked wiper, including the outboard
# yokes. A narrower pressing must still sit on the pivot and blade.
for prefix, mate, count, expected in (
    ("Wiper arm", "Wiper pivot", 2, 1), ("Blade bridge", "Blade yoke", 2, 2),
    ("Blade yoke", "Wiper blade", 4, 1), ("Mirror shoe", "front door window seal frame", 2, 1),
):
    parts = [obj for obj in meshes if obj.name.startswith(prefix)]
    assert len(parts) == count, prefix
    for part in parts:
        joints = [obj.name for obj in meshes if mate in obj.name and tree([part]).overlap(tree([obj]))]
        assert len(joints) == expected, (part.name, joints)
print("Passed instrument brow, wiper linkage and mirror pad contact checks.")

# Look from both seating positions into the base of the A post. The
# wing and scuttle are behind this corner and must stay hidden.
for sign in (-1, 1):
    eye = np.array((sign * 0.27, 0.143, 1.121))
    forward = np.array((sign * 0.314, -0.425, 0.893)) - eye
    forward /= np.linalg.norm(forward)
    across = np.cross(forward, (0, 0, 1))
    across /= np.linalg.norm(across)
    up = np.cross(across, forward)
    step = np.tan(radians(57 / 2)) / 290
    for row in range(230, 239):
        for col in range(695, 706):
            ray = forward + step * ((290 - row) * up - sign * (col - 500) * across)
            hit, _, _, index, obj, _ = scene.ray_cast(deps, eye, ray)
            assert hit and obj.data.materials[obj.data.polygons[index].material_index].name != (
                "Refinished bonnet enamel"
            ), (sign, row, col, obj.name if hit else "open end")
print("Passed both cabin corner checks.")

# Start both rays at the camera. Advancing past the glass by an
# epsilon can skip the thin lining that sits against the pane.
opaque = [o for o in meshes if o.name != "Windshield glass"]
back = tree(opaque)
names = [o.name for o in opaque for f in o.data.polygons]
# Probe the folds directly behind the windscreen in the high frontal view.
eye = np.array((0.0224, -1.4888, 2.2801))
forward = np.array((0, 0, 0.7)) - eye
forward /= np.linalg.norm(forward)
across = np.cross(forward, (0, 0, 1))
across /= np.linalg.norm(across)
up = np.cross(across, forward)
step = np.tan(radians(22.5104 / 2)) / 290
for sign in (-1, 1):
    samples = 0
    for row in range(254, 590, 3):
        for col in range(134, 322, 2):
            ray = forward + step * ((361 - row) * up + sign * (756 - col) * across)
            hit, _, _, _, obj, _ = scene.ray_cast(deps, eye, ray)
            if not hit or obj.name != "Windshield glass":
                continue
            p, _, index, _ = back.ray_cast(eye, ray)
            if p is not None and p.z > 0.96:
                samples += 1
                assert names[index] != "Shell", (sign, row, col, "exposed front pillar lip")
    assert samples > 500, (sign, samples)
del opaque, back, names
print("Passed front pillar sight lines through the windscreen.")

# A through-view to the far door is normal. A red return on this side is not.
glass = scene.objects["Windshield glass"]
glass_tree = tree([glass])
for prefix in ("Cant rail", "Header lining", "Screen post lining", "Dash end lining"):
    pair = [part for part in meshes if part.name.startswith(prefix)]
    assert len(pair) == 2, prefix
    for part in pair:
        assert not tree([part]).overlap(glass_tree), (part.name, "through windscreen")
for sign, side in [(1, "Left"), (-1, "Right")]:
    # The exposed door top in front of the mirror mount stays painted.
    for y in np.linspace(-0.733, -0.707, 14):
        door = scene.objects["Front" + side]
        hit, _, _, i = door.ray_cast((sign * 0.721, y, 0.95), (0, 0, -1))
        assert hit and door.data.materials[door.data.polygons[i].material_index].name == (
            "Refinished bonnet enamel"
        ), (side, y, "exposed door top")
    for z in (0.959, 1.017, 1.097, 1.187, 1.234, 1.244, 1.248, 1.251):
        rays = 0
        for y in np.linspace(-0.655, 0.119, 259):
            direction = (-sign, 0, 0)
            hit, p, _, _, obj, _ = scene.ray_cast(deps, (sign, y, z), direction)
            if not hit or obj.name != side + " front door window glass":
                continue
            rays += 1
            start = (p.x - 0.002 * sign, p.y, p.z)
            hit, p, _, i, obj, _ = scene.ray_cast(deps, start, direction)
            if hit and p.x * sign > 0.40:
                mat = obj.data.materials[obj.data.polygons[i].material_index]
                assert mat.name != "Refinished bonnet enamel", (side, y, z, obj.name)
        assert rays, (side, z, "no glass")
    for row in ("Front", "Rear"):
        key = row + side
        sill = scene.objects["Inner sill " + key]
        assert sill.parent == scene.objects[key + "Hinge"]
        for neighbor in (scene.objects[key], scene.objects["Window scraper " + key]):
            assert tree([sill]).overlap(tree([neighbor])), (key, neighbor.name, "detached cap")
print("Passed cabin lining, sill and side sight checks.")

# Follow the lower outside corners of the windscreen. The glass or its
# seal must be visible above the old folded lip on both sides.
for sign in (-1, 1):
    for y in np.linspace(-0.738, -0.70, 39):
        for x in np.linspace(0.588, 0.625, 38):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (sign * x, y, 1.5), (0, 0, -1))
            assert hit and obj.name.startswith("Windshield "), (sign, x, y, obj.name if hit else "gap")
    # Inspect the painted land between the windscreen and the front door
    # from the mirror close-up angle, where any exposed black faces show.
    eye = np.array((sign * 1.214, -1.22, 1.04))
    for x, y, z in np.linspace((0.615, -0.540, 1.063), (0.632, -0.590, 1.030), 41):
        direction = np.array((sign * x, y, z)) - eye
        hit, _, _, index, obj, _ = scene.ray_cast(deps, eye, direction)
        assert hit and obj.name == "Shell", (sign, y, z, "pillar")
        material = obj.data.materials[obj.data.polygons[index].material_index]
        assert material.name == "Refinished bonnet enamel", (sign, y, z, material.name)
print("Passed closed perimeter, glazing registration, windscreen and belt contact checks.")

# Reconstruct the owner's high oblique view and its reflection. Follow the
# painted frame inwards. A hole here exposes the seat or lower door trim.
for sign, side in ((-1, "Right"), (1, "Left")):
    eye = np.array((sign * 0.5653, -1.5386, 2.237))
    forward = np.array((0.0, 0.0, 0.7)) - eye
    forward /= np.linalg.norm(forward)
    across = np.cross(forward, (0, 0, 1))
    across /= np.linalg.norm(across)
    up = np.cross(across, forward)
    step = np.tan(radians(20.4456 / 2)) / 290
    frame = side + " front door window seal frame"
    for row in range(125, 660, 3):
        start = int(np.interp(row, [125, 170, 290, 650], [278, 280, 275, 259]))
        direction = forward + (265 - row) * step * up
        for col in range(start, start + 22):
            ray = direction + (753 - col) * sign * step * across
            hit, p, _, _, obj, _ = scene.ray_cast(deps, eye, ray)
            assert hit and obj.name.startswith((
                frame, "Front pillar rebate", "Roof edge", "Shell", "Mirror shoe",
                "Mirror plinth lining", "Front pillar return", "Cant rail",
            )), (side, row, col, obj.name if hit else "open A post")
print("Passed both oblique door channel sweeps.")

# Cross the shut line in plan at 1 mm intervals. The fixed roof and
# moving door should be separated by one unbroken dark band. A return
# through the lining shows up as a second painted interval or a reversal.
for sign, side in [(1, "Left"), (-1, "Right")]:
    previous = 0
    frame = side + " front door window seal frame"
    for y in np.linspace(-0.205, -0.310, 106):
        edge = None
        for x in np.arange(0.547, 0.598, 0.00025):
            hit, p, _, index, obj, _ = scene.ray_cast(deps, (sign * x, y, 1.45), (0, 0, -1))
            assert hit and p.z > 1.16, (side, y, x, "gap")
            mat = obj.data.materials[obj.data.polygons[index].material_index]
            if mat.name == "Refinished bonnet enamel":
                if obj.name == frame:
                    break
                assert edge is None, (side, y, x, "split channel")
            elif edge is None:
                edge = x
        else:
            raise AssertionError((side, y, "missing frame"))
        assert edge is not None and edge >= previous, (side, y, previous, edge)
        previous = edge

# The painted flange must cover the dark underside when viewed obliquely
# across the windscreen. Follow the narrow join with the original roof skin.
for sign in (-1, 1):
    eye = np.array((-sign * 0.397, -1.69, 3.03))
    for x, y, z in np.linspace((0.529, -0.251, 1.251), (0.547, -0.289, 1.226), 39):
        for dx in np.linspace(-0.005, 0.005, 21):
            direction = np.array((sign * (x + dx), y, z)) - eye
            hit, _, _, index, obj, _ = scene.ray_cast(deps, eye, direction)
            assert hit and obj.data.materials[obj.data.polygons[index].material_index].name == (
                "Refinished bonnet enamel"
            ), (sign, y, x + dx, "exposed roof return")
print("Passed both front roof channel profiles.")

# Inspect the roof over and around the aerial. A deleted triangle here
# can expose the headlining even though the perimeter is still intact.
for x in np.linspace(0.19, 0.34, 51):
    for y in np.linspace(-0.18, 0.24, 141):
        hit, p, _, _, obj, _ = scene.ray_cast(deps, (x, y, 1.6), (0, 0, -1))
        assert hit and p.z > 1.30 and (obj.name == "Shell" or obj.name.startswith("Aerial")), (x, y, p.z)

for sign in (-1, 1):
    # Sight through the glass from both front three-quarter cameras.
    eye = np.array((sign * 1.58, -1.94, 1.45))
    for x, y, z in np.linspace((0.564, -0.530, 1.077), (0.584, -0.609, 1.018), 31):
        direction = np.array((sign * x, y, z)) - eye
        hit, p, _, _, obj, _ = scene.ray_cast(deps, eye, direction)
        assert hit and obj.name == "Windshield glass", (sign, y, obj.name)
        hit, _, _, index, obj, _ = scene.ray_cast(deps, np.array(p) + 0.002 * direction, direction)
        assert hit and obj.data.materials[obj.data.polygons[index].material_index].name != "Refinished bonnet enamel", (
            sign, y, obj.name
        )
    for x in np.linspace(0.635, 0.676, 42):
        for y in np.linspace(-0.860, -0.813, 48):
            hit, p, _, _, obj, _ = scene.ray_cast(deps, (sign * x, y, 1.25), (0, 0, -1))
            assert hit and p.z > 0.874 and obj.name.startswith("Scuttle"), (sign, x, y, obj.name)
    for y in np.linspace(-0.1, 0.72, 83):
        hit, p, _, _, obj, _ = scene.ray_cast(deps, (sign * 0.544, y, 1.45), (0, 0, -1))
        assert hit and p.z > 1.29 and obj.name.startswith("Roof edge"), (sign, y, obj.name)

for prefix, chain in [
    ("Rearview ", ["mounting pad", "stalk", "housing", "rim", "glass"]),
    ("Aerial ", ["plinth", "ferrule", "mast"]),
]:
    parts = [scene.objects["Shell"]] + [scene.objects[prefix + name] for name in chain]
    surfaces = [tree([part]) for part in parts]
    for i, (a, b) in enumerate(pairwise(surfaces)):
        assert a.overlap(b), (parts[i].name, parts[i + 1].name)
print("Passed roof, aerial, pillar return, scuttle and rearview checks.")

# The pivot must carry the case without entering the visible face of the
# glass. Verify each junction on the imported mesh as well as its parent.
for side in ("Left", "Right"):
    parts = {
        k: scene.objects["Mirror " + k + " " + side[0]] for k in ("shell", "pane", "bezel", "shoe", "pivot")
    }
    assert all(o.parent == scene.objects["Front" + side + "Hinge"] for o in parts.values())
    trees = {k: tree([v]) for k, v in parts.items()}
    assert trees["pivot"].overlap(trees["shoe"]), side
    assert trees["pivot"].overlap(trees["shell"]), side
    assert trees["pane"].overlap(trees["bezel"]), side
    assert not trees["pivot"].overlap(trees["pane"]), side
    assert not trees["shell"].overlap(trees["pane"]), side

for name in ("Manufacturer", "Model", "Boot latch", "Lock barrel", "Lock barrel.001", "Boot key slot"):
    assert scene.objects[name].parent == scene.objects["BootHinge"], name

star, moon = [scene.objects[k] for k in ("Star", "Crescent")]
assert min(v.co.z for v in star.data.vertices) > max(
    v.co.z for v in moon.data.vertices if abs(v.co.x) < 0.002
)
assert not tree([star]).overlap(tree([moon]))
for insert in (star, moon):
    assert insert.data.materials[0].name == "Saga crest enamel"
grille = scene.objects["Painted radiator surround"]
for side in (-1, 1):
    for x in np.linspace(0.065, 0.340, 24):
        for z in (0.566, 0.600):
            assert not grille.ray_cast((side * x, -2.2, z), (0, 1, 0))[0], (side, x, z, "blocked slot")
        assert grille.ray_cast((side * x, -2.2, 0.583), (0, 1, 0))[0], (side, x, "missing bar")
# View the key barrel from both sides of the closed car. A raised door
# strip must leave visible paint between the lock and the rubber.
for sign in (-1, 1):
    for z, prefix in [(0.701, "Door protection"), (0.716, "Front"), (0.720, "Door lock"),
                      (0.730, "Key slot"), (0.740, "Door lock"), (0.744, "Front")]:
        hit, _, _, _, obj, _ = scene.ray_cast(deps, (sign, 0.060, z), (-sign, 0, 0))
        assert hit and obj.name.startswith(prefix), (sign, z, prefix, obj.name if hit else "gap")
    for y, prefix in [(-0.851, "Wing moulding"), (-0.54, "Door protection"),
                      (0.50, "Door protection"), (1.19, "Quarter moulding"), (1.71, "Quarter moulding")]:
        hit, _, _, _, obj, _ = scene.ray_cast(deps, (sign, y, 0.701), (-sign, 0, 0))
        assert hit and obj.name.startswith(prefix), (sign, y, prefix, obj.name if hit else "gap")
print("Passed mirror joints, boot hardware, crest, grille and door lock checks.")

# Probe both painted shoulders where folded donor faces were removed.
shell = scene.objects["Shell"]
for sign in (-1, 1):
    for y in np.linspace(1.100, 1.165, 131):
        for z in np.linspace(0.872, 0.912, 81):
            hit, point, _, _ = shell.ray_cast((sign, y, z), (-sign, 0, 0))
            assert hit and sign * point.x > 0.674, (sign, y, z, "open quarter")
print("Passed 21222 quarter panel probes.")


# Both sides of the boot use a 5 mm reveal. Follow the lid, the recessed
# channel and the fixed shoulder across the crown and down the rear face.
def deck_gap(sign, y, z, direction):
    depths = []
    for x, name in [(0.626, "Deck"), (0.6305, "Boot gutter"), (0.634, "Rear shoulder")]:
        hit, point, _, _, obj, _ = scene.ray_cast(deps, (sign * x, y, z), direction)
        assert hit and obj.name.startswith(name), (sign, x, y, z, obj.name if hit else "gap")
        depths.append(point.z if direction[2] else point.y)
    lid, channel, wing = depths
    assert abs(lid - wing) < 0.002, (sign, y, z, "stepped edge", depths)
    assert 0.006 < lid - channel < 0.016, (sign, y, z, "exposed channel", depths)


for sign in (-1, 1):
    for y in np.linspace(1.44, 2.002, 282):
        deck_gap(sign, y, 1.2, (0, 0, -1))
    for z in np.linspace(0.83, 0.911, 82):
        deck_gap(sign, 2.2, z, (0, -1, 0))

    # Look for a break or sudden step where each pressing meets the C post.
    for x in np.linspace(0.642, 0.757, 116):
        last = None
        for y in np.linspace(1.412, 1.44, 29):
            hit, point, _, _, obj, _ = scene.ray_cast(deps, (sign * x, y, 1.25), (0, 0, -1))
            assert hit and point.z > 0.84, (sign, x, y, "open shoulder")
            if last is not None:
                assert abs(point.z - last) < 0.002, (sign, x, y, last, point.z, "shoulder step")
            last = point.z

    # Use the rear three-quarter camera. A narrow crack at the cut can be
    # invisible from directly above but show the jamb through the paint.
    eye = np.array([sign * 1.32, 3.18, 1.15])
    for x in np.linspace(0.765, 0.787, 89):
        for z in np.linspace(0.810, 0.85, 41):
            direction = np.array((sign * x, 1.425, z)) - eye
            hit, point, _, _, obj, _ = scene.ray_cast(deps, eye, direction)
            assert hit and abs(point.x) > 0.745, (sign, x, z, "quarter opening", obj.name if hit else None)
    for x in np.linspace(0.595, 0.638, 44):
        for z in np.linspace(0.974, 0.986, 13):
            direction = np.array((sign * x, 1.365, z)) - eye
            hit, point, _, _, obj, _ = scene.ray_cast(deps, eye, direction)
            assert hit and point.y > 1.31, (sign, x, z, "screen opening", obj.name if hit else None)

for x in np.linspace(-0.618, 0.618, 619):
    hit, point, _, _, obj, _ = scene.ray_cast(deps, (x, 2.2, 0.8165), (0, -1, 0))
    assert hit and point.y > 2.02, (x, "open sill")
print("Passed boot channel, sill and shoulder continuity checks.")

# The top border of the backlight must not retain the donor's painted-in
# rubber texture on the roof sheet above the actual extruded seal.
for x in np.linspace(-0.45, 0.45, 301):
    for y in np.linspace(1.018, 1.039, 8):
        hit, point, _, index, obj, _ = scene.ray_cast(deps, (x, y, 1.5), (0, 0, -1))
        assert hit and obj.name == "Shell", (x, y, "roof edge")
        material = obj.data.materials[obj.data.polygons[index].material_index]
        assert material.name == "Refinished bonnet enamel", (x, y, material.name)

# Sample the repaired boot face and both washer recesses at 2 x 1 mm.
deck = scene.objects["Deck"]
bonnet = scene.objects["Bonnet"]
for mm in range(-570, 571, 2):
    for z in range(836, 928):
        hit, point, _, _ = deck.ray_cast((mm / 1000, 2.2, z / 1000), (0, -1, 0))
        assert hit and point.y > 2.0, (mm, z, "open boot skin")
    if abs(abs(mm) - 316) <= 35:
        for y in range(-1065, -984):
            hit, point, _, _ = bonnet.ray_cast((mm / 1000, y / 1000, 1.2), (0, 0, -1))
            assert hit and point.z > 0.868, (mm, y, "open bonnet skin")

# Check for folds and ripples in the rolled transition from deck to rear
# face. Each longitudinal section should turn down progressively.
for x in np.linspace(-0.60, 0.60, 41):
    previous = 0
    last = 0
    for y in np.arange(1.90, 2.035 - 0.062 * x * x, 0.001):
        hit, pt, _, _ = deck.ray_cast((x, y, 1.2), (0, 0, -1))
        assert hit and pt.z > 0.895, (x, y, "missing deck")
        slope = (last - pt.z) * 1000
        if last:
            assert -0.001 < slope < 3.5 and slope >= previous - 0.02, (x, y, slope, "uneven lid")
        previous = slope
        last = pt.z

blades = [o for o in meshes if o.name.startswith("Wiper blade")]
assert len(blades) == 2
screen = scene.objects["Windshield glass"]
for blade in blades:
    xs = [v.co.x for v in blade.data.vertices]
    assert max(xs) - min(xs) > 0.45
    # Recover the actual centreline of the 21 exported sections, independently
    # of the builder's park curve. Sample just inside the bevels on both ends.
    stations = np.linspace(min(xs), max(xs), 21)
    centres = []
    for station in stations:
        ys = [v.co.y for v in blade.data.vertices if abs(v.co.x - station) < 0.003]
        centres.append((min(ys) + max(ys)) / 2)
    for x in np.linspace(min(xs) + 0.005, max(xs) - 0.005, 21):
        y = np.interp(x, stations, centres)
        assert 0.772 < -y + 0.20 * x * x < 0.802, (blade.name, x, y, "park height")
        origin = (x, y, 1.4)
        glass_hit, glass_pt, _, _ = screen.ray_cast(origin, (0, 0, -1))
        hit, pt, _, _ = blade.ray_cast(origin, (0, 0, -1))
        assert hit and glass_hit and 0.008 < pt.z - glass_pt.z < 0.011, (blade.name, x)

# A lower corner gasket once went through the window builder. Check the
# lower edge and side return as well as the centre of each fluted lens.
assert "Corner lens glass" not in scene.objects
for side in (-1, 1):
    for z in np.linspace(0.554, 0.571, 18):
        for x in np.linspace(0.681, 0.732, 52):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (side * x, -2.2, z), (0, 1, 0))
            assert hit and obj.name.startswith("Fluted corner lens"), (
                side,
                x,
                z,
                obj.name if hit else "gap",
            )
        for y in np.linspace(-1.925, -1.883, 43):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (side, y, z), (-side, 0, 0))
            assert hit and obj.name.startswith("Fluted corner lens"), (
                side,
                y,
                z,
                obj.name if hit else "gap",
            )


# A visually plausible fit from above can still leave daylight between a
# mudflap and the liner. Check contact on both sides of the imported car.
def parts(prefix):
    return [o for o in meshes if o.name.startswith(prefix)]


# Check the oblique views below the rear lamps and above the front arches.
# Every shot must hit enamel, including triangles that used to retain the
# donor's baked lighting. The waist rib and the face above it are separate.
for sign in (-1, 1):
    for y in np.linspace(1.55, 2.035, 98):
        for z in (0.528, 0.545, 0.562):
            hit, p, _, _, obj, _ = scene.ray_cast(deps, (sign, y, z), (-sign, 0, 0))
            assert hit and obj.name.startswith("Impact strip") and abs(p.x) > 0.815, (sign, y, z)
        for z in (0.49, 0.584, 0.60, 0.625):
            hit, p, _, index, obj, _ = scene.ray_cast(deps, (sign, y, z), (-sign, 0, 0))
            assert hit and abs(p.x) > 0.755 and obj.data.materials[obj.data.polygons[index].material_index].name == (
                "Refinished bonnet enamel"
            ), (sign, y, z, obj.name if hit else "gap")
    for y in np.linspace(-1.797, -0.965, 105):
        for z in np.linspace(0.685, 0.715, 7):
            hit, p, _, index, obj, _ = scene.ray_cast(deps, (sign, y, z), (-sign, 0, 0))
            assert hit and abs(p.x) > 0.693 and obj.data.materials[obj.data.polygons[index].material_index].name == (
                "Refinished bonnet enamel"
            ), (sign, y, z, obj.name if hit else "gap")

    # Look past each clear main lens towards the gutter at the outer corner.
    eye = np.array((sign * 1.32, -2.96, 0.764))
    direction = np.array((sign * 0.606, -1.879, 0.6653)) - eye
    hit, p, _, _, obj, _ = scene.ray_cast(deps, eye, direction)
    assert hit and "indicator lens" in obj.name, (sign, obj.name)
    hit, _, _, _, obj, _ = scene.ray_cast(deps, np.array(p) + direction * 0.002, direction)
    assert hit and obj.name.startswith("Headlamp backing"), (sign, obj.name)
# Look through the cut from above. A closed bonnet must expose a narrow
# fixed channel between two painted edges, with no sightline to the engine.
def check_gap(x, y, dx, dy, channel):
    for offset, expected in [(-1, "Bonnet"), (0, channel), (1, "Shell")]:
        eye = (x + dx * offset, y + dy * offset, 1.2)
        hit, point, _, _, part, _ = scene.ray_cast(deps, eye, (0, 0, -1))
        assert hit and part.name.startswith(expected), (eye, expected, part.name if hit else None)


for side in (-1, 1):
    for y in np.linspace(-1.885, -0.964, 160):
        check_gap(side * 0.611, y, side * 0.0035, 0, "Wing channel")
for x in np.linspace(-0.6, 0.6, 201):
    check_gap(x, -0.949, 0, 0.0035, "Scuttle channel")
print("Passed 521 bonnet channel cross-sections.")

# A gap can pass the top-down test but kink in a grazing view. Check
# both shoulders every millimetre as they approach the scuttle.
for side in (-1, 1):
    for x, expected in [(0.608, "Bonnet"), (0.614, "Shell")]:
        heights = []
        for mm in range(952, 979):
            eye = (side * x, -mm / 1000, 1.2)
            hit, point, _, _, part, _ = scene.ray_cast(deps, eye, (0, 0, -1))
            assert hit and part.name == expected, (eye, expected, part.name if hit else None)
            heights.append(point.z)
        assert max(abs(np.diff(heights))) < 0.0002, (side, x, "kink at scuttle")
print("Passed all four scuttle edge profiles.")

# A missing section of the shut line exposes the radiator or the bonnet gutter.
for x in np.linspace(-0.612, 0.612, 613):
    hit, _, _, _, obj, _ = scene.ray_cast(deps, (x, -2.1, 0.7116), (0, 1, 0))
    assert hit and obj.name == "Bonnet leading seal", (x, obj.name if hit else "gap")
jets = parts("Washer jet")
assert len(jets) == 2
for jet in jets:
    assert jet.parent == scene.objects["BonnetHinge"] and tree([jet]).overlap(tree([bonnet])), jet.name
print("Passed rear strip, valance, wing paint, lamp backing and washer jet checks.")

liners = tree([scene.objects["tripo_part_" + i] for i in ("1", "20", "21")] + [shell])
for axle in ("Front", "Rear"):
    flaps = parts(axle + " mudflap")
    assert len(flaps) == 2
    for flap in flaps:
        if axle == "Front":
            mounts = [o for o in parts("Front flap mount") if tree([o]).overlap(tree([flap]))]
            assert len(mounts) == 1 and tree(mounts).overlap(liners), flap.name
        else:
            assert tree([flap]).overlap(liners), flap.name

silencer = tree(parts("Rear silencer"))
assert silencer.overlap(liners) and silencer.overlap(tree(parts("Tailpipe")))
assert tree(parts("Front bumper fascia")).overlap(tree(parts("Impact strip")))
for side in (-1, 1):
    # Both bumper corners must stay behind the continuous black strip.
    for x in np.linspace(0.08, 0.78, 71):
        for z in (0.499, 0.504, 0.510, 0.518, 0.533):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (side * x, -2.35, z), (0, 1, 0))
            assert hit and obj.name.startswith("Impact strip"), (side, x, z, obj.name)
    direction = "Left" if side > 0 else "Right"
    for x, z, name in [
        (0.32, 0.344, "Fog lamp"),
        (0.409, 0.339, "Valance slat"),
        (0.56, 0.418, "Signal lens"),
        (0.56, 0.400, "Signal lens"),
        (0.473, 0.421, "Indicator fastener"),
        (0.647, 0.421, "Indicator fastener"),
    ]:
        hit, _, _, index, obj, _ = scene.ray_cast(deps, (side * x, -2.35, z), (0, 1, 0))
        assert hit and obj.name.startswith(name), (side, x, z, obj.name if hit else "gap")
        if name == "Signal lens":
            mat = obj.data.materials[obj.data.polygons[index].material_index]
            assert mat.name.startswith(direction + " indicator"), mat.name
    for x, prefix in [(0.53, "headlamp and indicator lens"), (0.694, "Fluted corner lens")]:
        for z in np.linspace(0.57, 0.665, 20):
            hit, _, _, _, obj, _ = scene.ray_cast(deps, (side * x, -2.35, z), (0, 1, 0))
            assert hit and prefix in obj.name, (side, x, z, "obscured front lamp")
    for x, circuit, material in [
        (0.34, "reverse", "Clear corner reflector"),
        (0.50, "brake", "Ruby lens"),
        (0.69, "indicator", "Tangerine lens"),
    ]:
        for z in np.linspace(0.66, 0.79, 27):
            hit, _, _, index, obj, _ = scene.ray_cast(deps, (side * x, 2.35, z), (0, -1, 0))
            assert hit and obj.name.startswith("Rear lens " + circuit), (side, x, z)
            assert obj.data.materials[obj.data.polygons[index].material_index].name == material
print("Passed painted surface, wiper profile and rear lens checks.")


# Match the silhouette on both sides of each axle. Cast from outside the
# car at the same height on the leading and trailing halves of the opening.
for key, (x, y, z) in wheels.items():
    axle, side = key.split()
    sign = 1 if x > 0 else -1
    arch = scene.objects[axle.title() + " arch " + side[0].upper()]
    radii = []
    for angle in range(40, 141, 10):
        a = radians(angle)
        for mm in range(292, 430):
            origin = (sign, y - mm * 0.001 * np.cos(a), z + mm * 0.001 * np.sin(a))
            hits = [o.ray_cast(origin, (-sign, 0, 0)) for o in (arch, shell)]
            if any(h[0] and h[1].x * sign > 0.730 for h in hits):
                radii.append(mm)
                break
    assert len(radii) == 11 and radii == radii[::-1], (axle, side, radii)
    assert min(radii) > 289 and radii[5] == min(radii)
    print(arch.name, "radii in mm", radii)
    # Check the painted band all the way around the crown. At the lower
    # ends it intentionally joins the bumper and the mudflap hardware.
    for angle in range(30, 161):
        a = radians(angle)
        for offset in (0.002, 0.006, 0.012, 0.022, 0.030, 0.038, 0.048, 0.054):
            ry, rz = (0.355, 0.339) if axle == "front" else (0.343, 0.322)
            origin = (sign, y - (ry + offset) * np.cos(a), z + (rz + offset) * np.sin(a))
            hit, _, _, index, obj, _ = scene.ray_cast(deps, origin, (-sign, 0, 0))
            assert hit and obj == arch, (arch.name, angle, offset, obj.name if hit else "gap")
            mat = obj.data.materials[obj.data.polygons[index].material_index]
            assert mat.name == "Refinished bonnet enamel", mat.name
    if axle == "rear":
        # The camera must see the closed wheelhouse, never the seat fabric.
        tub = scene.objects["Rear wheel tub " + side[0].upper()]
        for angle in range(15, 166):
            a = radians(angle)
            origin = (sign, y - 0.296 * np.cos(a), z + 0.296 * np.sin(a))
            hit, point, _, _ = tub.ray_cast(origin, (-sign, 0, 0))
            assert hit and 0.565 < point.x * sign < 0.569, (side, angle)
        # This transition used to expose a triangle of the scan's dark trim.
        for yy in np.linspace(1.337, 1.365, 29):
            for zz in np.linspace(0.576, 0.59, 15):
                hit, _, _, index, obj, _ = scene.ray_cast(deps, (sign, yy, zz), (-sign, 0, 0))
                assert hit and obj in (shell, arch), (side, yy, zz)
                assert (
                    obj.data.materials[obj.data.polygons[index].material_index].name
                    == "Refinished bonnet enamel"
                )
print("Passed paired wheel opening radii, 4192 outer lip and 870 quarter trim probes.")

fixed = tree([o for o in meshes if o.parent not in hinges])
poses = {h: [] for h in hinges}
# Check midpoint poses between the original 30 fps samples as well.
for step in range(49):
    frame = 1 + step / 2
    scene.frame_set(int(frame), subframe=frame % 1)
    for h in hinges:
        if frame == 1:
            assert h.rotation_quaternion.angle < 1e-4
        if frame == 25:
            assert h.rotation_quaternion.angle > 0.8
        pose = tree([o for o in h.children if o.type == "MESH"])
        poses[h].append(pose)
        assert not pose.overlap(fixed), (h.name, frame, "fixed body")

# Independent controls allow any two panels to be at different times.
for a, b in combinations(hinges, 2):
    for (i, first), (j, second) in product(enumerate(poses[a]), enumerate(poses[b])):
        assert not first.overlap(second), (a.name, 1 + i / 2, b.name, 1 + j / 2)
print("Passed wheel, face and hinge checks for 49 poses and 36015 panel pairs.")

# Wheel axes in Blender are X (roll) and Z (steer). Sample just beyond the
# viewer's maximum inside-wheel angle, including intermediate tread phases.

scene.frame_set(1)
tyres = [o for o in meshes if o.name.startswith("Sport wheel")]
body = tree([o for o in meshes if o not in tyres and o.name != "Contact patch"])
for tyre in tyres:
    origin = tyre.matrix_world.copy()
    angles = range(-25, 26, 5) if "front" in tyre.name else (0,)
    for steer in angles:
        for roll in (0, 3, 6):
            tyre.matrix_world = (
                origin @ Matrix.Rotation(radians(steer), 4, "Z") @ Matrix.Rotation(radians(roll), 4, "X")
            )
            bpy.context.view_layer.update()
            assert not tree([tyre]).overlap(body), (tyre.name, steer, roll)
    tyre.matrix_world = origin
print("Passed tyre clearance at 72 wheel poses.")
