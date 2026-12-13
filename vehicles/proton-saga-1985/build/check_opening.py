"""Check exported hinge animations in Blender 5.1 at 30 fps."""

import sys
from itertools import combinations, product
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

fixed = tree([o for o in meshes if o.parent not in hinges])
poses = {h: [] for h in hinges}
for frame in range(1, 26):
    scene.frame_set(frame)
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
    for (i, first), (j, second) in product(enumerate(poses[a], 1), enumerate(poses[b], 1)):
        assert not first.overlap(second), (a.name, i, b.name, j)
print("Passed wheel, face and hinge checks for 25 poses and 9375 panel pairs.")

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
