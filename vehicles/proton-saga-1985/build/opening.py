"""Panel cuts, jambs and rigid motion in the existing body coordinate system."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def split_shell(body, regions):
    """Clip the donor against convex panel boundaries, preserving UVs and split normals."""
    src = body.data
    vertices = np.array([v.co[:] for v in src.vertices])
    uv = src.uv_layers.active.data
    normals = src.corner_normals
    groups = {key: [] for key in ["Shell", *regions]}
    # Most triangles do not cross a cut. Classify them once in bulk.
    indices = np.array([f.vertices[:] for f in src.polygons])
    candidates = []
    for key, planes in regions.items():
        distance = vertices @ planes[:, :3].T + planes[:, 3]
        candidates.append(
            (
                key,
                planes,
                np.all(distance[indices].max(axis=1) >= 0, axis=1),
                np.all(distance[indices].min(axis=1) >= 0, axis=1),
            )
        )

    def cut(poly, plane):
        inside, outside = [], []
        prev = poly[-1]
        d = prev[:3] @ plane[:3] + plane[3]
        for point in poly:
            t = point[:3] @ plane[:3] + plane[3]
            if (t < 0) != (d < 0):
                cross = prev + (point - prev) * (d / (d - t))
                inside.append(cross)
                outside.append(cross)
            (inside if t >= 0 else outside).append(point)
            prev, d = point, t
        return inside, outside

    for i, f in enumerate(src.polygons):
        poly = [
            np.array((*vertices[vi], *uv[li].uv, *normals[li].vector))
            for vi, li in zip(f.vertices, f.loop_indices)
        ]
        parts = [poly]
        for key, planes, near, full in candidates:
            if not near[i]:
                continue
            remaining = []
            for piece in parts:
                if not full[i]:
                    for plane in planes:
                        piece, scrap = cut(piece, plane)
                        if len(scrap) >= 3:
                            remaining.append(scrap)
                        if len(piece) < 3:
                            break
                if len(piece) >= 3:
                    groups[key].append((piece, f.material_index))
            parts = remaining
        groups["Shell"].extend((part, f.material_index) for part in parts)
    result = {}
    for name, polys in groups.items():
        pts, faces, splits, tex, materials = [], [], [], [], []
        lookup = {}
        for poly, mat in polys:
            for j in range(1, len(poly) - 1):
                tri = [poly[0], poly[j], poly[j + 1]]
                ids = []
                for v in tri:
                    key = tuple(v[:3].round(7))
                    if key not in lookup:
                        lookup[key] = len(pts)
                        pts.append(v[:3])
                    ids.append(lookup[key])
                a, b, c = (v[:3] for v in tri)
                if len(set(ids)) < 3 or np.linalg.norm(np.cross(b - a, c - a)) < 2e-11:
                    continue
                faces.append(ids)
                materials.append(mat)
                splits.extend(v[5:] for v in tri)
                tex.extend(v[3:5] for v in tri)
        data = bpy.data.meshes.new(name)
        data.from_pydata(pts, [], faces)
        for mat in src.materials:
            data.materials.append(mat)
        data.polygons.foreach_set("material_index", materials)
        data.uv_layers.new().data.foreach_set("uv", np.array(tex, dtype=np.float32).ravel())
        data.shade_smooth()
        data.normals_split_custom_set(splits)
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        result[name] = obj
    bpy.data.objects.remove(body, do_unlink=True)
    return result


def tilt(obj, axis, angle):
    center = sum((v.co for v in obj.data.vertices), Vector()) / len(obj.data.vertices)
    obj.data.transform(
        Matrix.Translation(center) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-center)
    )


def build(api):
    box, mesh, paint, black, rubber, material = [
        api[k] for k in ("box", "mesh", "red", "black", "rubber", "material")
    ]
    objects = bpy.data.objects
    hinges = {}

    def pivot(name, p, axis, angle):
        o = objects.new(name, None)
        bpy.context.collection.objects.link(o)
        o.location = p
        hinges[name] = (o, axis, math.radians(angle))
        return o

    def attach(obj, parent):
        obj.parent = parent
        obj.location -= parent.location
        return obj

    def grouped(parent, fn, *args, **kwargs):
        return attach(fn(*args, **kwargs), parent)

    def tube(name, points, r, mat, parent=None, closed=False):
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions = "3D"
        data.bevel_depth = r
        data.bevel_resolution = 0
        spline = data.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for p, v in zip(spline.points, points):
            p.co = (*v, 1)
        spline.use_cyclic_u = closed
        data.materials.append(mat)
        obj = objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        if parent:
            attach(obj, parent)
        return obj

    # A side opening stops below the fixed roof pillars. The diagonal trailing
    # edge follows the rear wheel well, leaving it on the chassis.
    regions = {
        "Bonnet": np.array(
            [[1, 0, 0, 0.613], [-1, 0, 0, 0.613], [0, 1, 0, 1.931], [0, -1, 0, -0.947], [0, 0, 1, -0.703]]
        )
    }
    for s, side in [(1, "Left"), (-1, "Right")]:
        common = [[s, 0, 0, -0.608], [0, 0, 1, -0.326], [0, 0, -1, 0.899]]
        regions["Front" + side] = np.array(common + [[0, 1, 0, 0.756], [0.132 * s, -1, 0, 0.0254]])
        regions["Rear" + side] = np.array(
            common + [[0, 1, 0, -0.155], [0.68 * s, -1, 0.91, -0.219], [0, -1, 0, 1.089]]
        )
        # Replace the fixed divider embedded in the donor with a moving quarter-light bar.
        regions["Divider" + side] = np.array(
            [[s, 0, 0, -0.49], [0, 1, 0, -0.74], [0, -1, 0, 0.847], [0, 0, 1, -0.899], [0, 0, -1, 1.215]]
        )
        # The donor has a thin fixed shelf below each quarter light. Remove
        # it with the divider so it cannot protrude through the open window.
        regions["Shelf" + side] = np.array(
            [[s, 0, 0, -0.60], [0, 1, 0, -0.79], [0, -1, 0, 1.06], [0, 0, 1, -0.899], [0, 0, -1, 0.934]]
        )
    panels = split_shell(objects["tripo_part_0"], regions)
    for name in [
        "ShelfLeft",
        "ShelfRight",
        "DividerLeft",
        "DividerRight",
        "tripo_part_29",
        "tripo_part_37",
    ]:
        objects.remove(objects[name], do_unlink=True)

    # Remove the painted-in seam left by the scan and restore the raised side strips separately.
    shell = panels["Shell"].data
    shell.materials.append(paint)
    for f in shell.polygons:
        x, y, z = f.center
        if f.material_index == 0 and (
            (abs(x) > 0.64 and 0.32 < z < 0.9 and -0.94 < y < 1.5 and not 0.50 < z < 0.585)
            or (y < -0.92 and z > 0.69)
            or (
                0.897 < z < 1.34
                and abs(x) > 0.48
                and -0.75 < y < 1.25
                and abs(x) > 0.66 - 0.42 * (z - 0.90)
            )
        ):
            f.material_index = len(shell.materials) - 1
    # Smooth only the pillar interiors. Preserve all boundary vertices at panel cuts.
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(shell)
    pillars = [v for v in bm.verts if abs(v.co.x) > 0.48 and 0.905 < v.co.z < 1.31 and not v.is_boundary]
    for _ in range(6):
        bmesh.ops.smooth_vert(
            bm, verts=pillars, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True
        )
    bm.to_mesh(shell)
    bm.free()
    normals = [n.vector[:] for n in shell.corner_normals]
    for i, loop in enumerate(shell.loops):
        v = shell.vertices[loop.vertex_index]
        if abs(v.co.x) > 0.48 and 0.907 < v.co.z < 1.31:
            x, y, z = v.co
            if abs(x) > 0.68 - 0.415 * (z - 0.9) and abs(v.normal.x) > 0.18:
                normals[i] = Vector((math.copysign(1, x), 0, 0.415)).normalized()[:]
            else:
                normals[i] = v.normal[:]
    shell.normals_split_custom_set(normals)
    shell.materials.append(rubber)
    for f in shell.polygons:
        x, y, z = f.center
        if 0.905 < z < 1.26 and abs(x) > 0.47 and 0.143 < y < 0.265:
            f.material_index = len(shell.materials) - 1
    panels["Bonnet"].data.materials[0] = paint
    hood = pivot("BonnetHinge", (0, -0.947, 0.9), "X", -48)
    boot = pivot("BootHinge", (0, 1.425, 0.991), "X", 56)
    # Connect the folded lips to the actual crown instead of leaving a thin floating skin.
    skin = panels["Bonnet"]
    for v in skin.data.vertices:
        v.co.z += 0.0015
    bpy.context.view_layer.update()
    for side in [-1, 1]:
        points = []
        for y in np.linspace(-1.88, -1.005, 16):
            x = side * 0.558
            hit, pos, _, _ = skin.ray_cast((x, y, 1.1), (0, 0, -1))
            assert hit
            points.extend([(x, y, pos.z - 0.001), (x, y, 0.772 + 0.175 * (y + 1.409))])
        grouped(
            hood, mesh, "Bonnet lip", points, [(i, i + 1, i + 3, i + 2) for i in range(0, 30, 2)], paint
        )
    attach(skin, hood)
    for m in panels["Bonnet"].data.materials:
        m.use_backface_culling = False
    for m in objects["tripo_part_17"].data.materials:
        m.use_backface_culling = False
    deck = split_shell(objects["tripo_part_17"], {"Deck": np.array([[0, 1, 0, -1.425]])})
    for v in deck["Deck"].data.vertices:
        v.co.z += 0.003
        if v.co.y > 1.98:
            v.co.x *= 0.996
        if v.co.y < 1.47:
            v.co.y += 0.003
            v.co.x *= 0.993
    deck["Deck"].data.materials[0] = paint
    attach(deck["Deck"], boot)
    for obj in list(objects):
        if obj.name.startswith("Bonnet swage"):
            attach(obj, hood)
        if obj.name in ("Manufacturer", "Model", "Boot latch"):
            attach(obj, boot)
    grouped(boot, box, "Boot return", 0, 2.015, 0.881, 1.095, 0.038, 0.108, paint, 0.006)
    for name, y, z, w in [("Radiator support", -1.79, 0.613, 1.16), ("Firewall", -0.98, 0.727, 1.24)]:
        box(name, 0, y, z, w, 0.062, 0.095, rubber, 0.012)
    for s in [-1, 1]:
        box("Bonnet gutter", s * 0.616, -1.419, 0.668, 0.049, 0.895, 0.044, paint, 0.008)
        box("Inner wing", s * 0.456, -1.398, 0.487, 0.053, 0.838, 0.266, rubber, 0.014)
        box("Luggage side", s * 0.597, 1.688, 0.647, 0.073, 0.59, 0.52, rubber, 0.018)
        box("Deck lip", s * 0.626, 1.71, 0.899, 0.044, 0.54, 0.025, paint, 0.008)
    box("Luggage carpet", 0, 1.674, 0.445, 1.19, 0.628, 0.042, rubber, 0.008)
    box("Luggage bulkhead", 0, 1.392, 0.674, 1.22, 0.045, 0.51, rubber)
    box("Rear inner valance", 0, 1.973, 0.622, 1.23, 0.045, 0.38, rubber)
    grouped(boot, box, "Boot liner", 0, 1.747, 0.922, 1.146, 0.518, 0.025, rubber, 0.012)
    # The existing lid terminates just above the lamps. Its rear face carries the badges.
    for s in [-1, 1]:
        grouped(boot, box, "Deck stiffener", s * 0.453, 1.755, 0.91, 0.039, 0.465, 0.017, paint, 0.006)

    # Fill the bay with a transverse four-cylinder layout. Estimated mechanical shapes.
    charcoal = material("Cast iron", (0.045, 0.05, 0.054), 0.59, 0.44)
    alloy = material("Cast aluminium", (0.27, 0.28, 0.29), 0.45, 0.63)
    box("Bay floor", 0, -1.43, 0.332, 0.964, 0.9, 0.044, black)
    box("Block", 0.068, -1.402, 0.475, 0.62, 0.372, 0.306, charcoal, 0.025)
    box("Cam cover", 0.068, -1.412, 0.657, 0.52, 0.2, 0.083, alloy, 0.021)
    for i in range(5):
        box("Cooling fin", 0.068, -1.479 + 0.033 * i, 0.702, 0.46, 0.008, 0.012, charcoal, 0.002)
    for i in range(4):
        x = -0.106 + 0.115 * i
        tube(
            "Exhaust runner",
            [(x, -1.51, 0.608), (x, -1.579, 0.592), (x, -1.595, 0.521), (0.06 + 0.038 * i, -1.58, 0.398)],
            0.027,
            alloy,
        )
        tube(
            "Ignition lead",
            [(x, -1.34, 0.698), (x, -1.31, 0.735), (-0.196, -1.26, 0.727), (-0.23, -1.28, 0.59)],
            0.008,
            black,
        )
    box("Radiator", 0, -1.77, 0.495, 0.822, 0.055, 0.32, charcoal, 0.012)
    for i in range(16):
        box("Radiator fin", -0.387 + i * 0.052, -1.738, 0.53, 0.01, 0.012, 0.247, alloy)
    tube("Hose", [(0.35, -1.426, 0.55), (0.4, -1.59, 0.658), (0.329, -1.77, 0.649)], 0.026, black)
    box("Battery", -0.394, -1.593, 0.564, 0.202, 0.285, 0.236, black, 0.013)
    for k, mat in [(-1, paint), (1, alloy)]:
        box("Terminal", -0.394 + 0.062 * k, -1.69, 0.694, 0.023, 0.032, 0.026, mat, 0.004)
    for r, z, mat in [
        (0.179, 0.685, black),
        (0.173, 0.731, charcoal),
        (0.156, 0.74, rubber),
        (0.018, 0.749, alloy),
    ]:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32, radius=r, depth=0.068 if z < 0.7 else 0.012, location=(0.08, -1.18, z)
        )
        obj = bpy.context.object
        obj.data.uv_layers.remove(obj.data.uv_layers.active)
        obj.name = "Air cleaner"
        obj.data.materials.append(mat)
    # A dark pressed undertray follows the slope and gives the lid a return.
    liner = grouped(hood, box, "Hood liner", 0, -1.409, 0.772, 1.141, 0.904, 0.022, rubber, 0.01)
    tilt(liner, "X", 0.175)
    for x in [-0.53, 0.53]:
        panel = grouped(
            hood, box, "Bonnet reinforcement", x, -1.412, 0.756, 0.036, 0.901, 0.028, paint, 0.006
        )
        tilt(panel, "X", 0.177)

    cloth = material("Smoke grey cloth", (0.076, 0.083, 0.091), 0.87)
    vinyl = material("Slate vinyl", (0.044, 0.054, 0.066), 0.60)
    soft = material("Upholstery inserts", (0.142, 0.15, 0.16), 0.92)
    for s, side in [(1, "Left"), (-1, "Right")]:
        # Door seal, glass, handle and mirror travel with their respective leaf.
        for rear in [False, True]:
            key = ("Rear" if rear else "Front") + side
            y0 = 0.155 if rear else -0.756
            y1 = 1.089 if rear else 0.131
            leaf = pivot(key + "Hinge", (s * 0.823, y0, 0.59), "Z", -s * (54 if rear else 62))
            # The donor has a second baked seam and uneven handle recesses. Loft a clean
            # pressed panel between the sill and belt, with an inner return at each jamb.
            objects.remove(panels[key], do_unlink=True)
            profile = [
                (0.327, 0.754),
                (0.36, 0.768),
                (0.43, 0.787),
                (0.5, 0.799),
                (0.545, 0.807),
                (0.595, 0.805),
                (0.69, 0.801),
                (0.78, 0.797),
                (0.819, 0.795),
                (0.831, 0.791),
                (0.846, 0.779),
                (0.875, 0.747),
                (0.89, 0.73),
            ]
            points = []
            for z, x in profile:
                if rear:
                    x += 0.005
                end = min(1.075, 0.68 * x + 0.91 * z - 0.228) if rear else 0.132 * x + 0.016
                for y in (y0 + 0.004, end):
                    points.extend([(s * x, y, z), (s * (x - 0.046), y - (0.016 if y == end else 0), z)])
            if rear:
                # Close the back of the shut line against the C pillar above the wheel arch.
                jamb = [(s * (x - 0.054), y, z) for z, x in profile if z >= 0.78 for y in (1.047, 1.13)]
                quads = [(i, i + 1, i + 3, i + 2) for i in range(0, len(jamb) - 2, 2)]
                mesh("Rear jamb backing", jamb, quads if s > 0 else [f[::-1] for f in quads], paint)
            if not rear:
                # A recessed pillar backing closes the light gap between the two door skins.
                jamb = [(s * (x - 0.01), y, z) for z, x in profile for y in (0.132 * x + 0.0136, 0.158)]
                quads = [(i, i + 1, i + 3, i + 2) for i in range(0, len(jamb) - 2, 2)]
                mesh("Jamb backing", jamb, quads if s > 0 else [f[::-1] for f in quads], paint)
            faces = []
            for i in range(0, len(points) - 4, 4):
                faces.extend(
                    [
                        (i, i + 2, i + 6, i + 4),
                        (i, i + 4, i + 5, i + 1),
                        (i + 2, i + 3, i + 7, i + 6),
                        (i + 1, i + 5, i + 7, i + 3),
                    ]
                )
            n = len(points)
            faces.extend([(0, 1, 3, 2), (n - 4, n - 2, n - 1, n - 3)])
            obj = grouped(leaf, mesh, key, points, [f if s > 0 else f[::-1] for f in faces], paint)
            for f in obj.data.polygons:
                if f.index % 4 == 0 and f.index < len(faces) - 2:
                    f.use_smooth = True
            for e in obj.data.edges:
                a, b = e.vertices
                if a % 2 == 0 and b % 2 == 0 and abs(a - b) == 4:
                    e.use_edge_sharp = True
            end = 0.80 if rear else 0.119
            grouped(
                leaf,
                box,
                "Door protection",
                s * 0.814,
                (y0 + end) / 2,
                0.545,
                0.018,
                end - y0 - 0.013,
                0.047,
                rubber,
                0.004,
            )
            window = side + (" rear" if rear else " front") + " door window "
            seal = objects[window + "seal"]
            if rear:
                tube(
                    "Quarter light",
                    [(s * 0.74, 0.762, 0.89), (s * 0.575, 0.788, 1.259)],
                    0.006,
                    rubber,
                    leaf,
                )
            attach(seal, leaf)
            attach(objects[window + "glass"], leaf)
            attach(objects["Door handle " + str((1 if s == 1 else 3) + int(rear))], leaf)
            if not rear:
                for obj in list(objects):
                    if (
                        obj.name.startswith("Mirror ")
                        and obj.type == "MESH"
                        and obj.data.vertices[0].co.x * s > 0
                    ):
                        attach(obj, leaf)
            edge = [(y0 + 0.027, 0.364), (0.518 if rear else y1 - 0.045, 0.364)]
            if rear:
                edge.extend([(0.594, 0.637), (0.905, 0.828)])
            edge.extend([(y1 - (0.115 if rear else 0.053), 0.85), (y0 + 0.04, 0.85)])

            def card(name, x, depth, outline, mat, s=s, leaf=leaf):
                n = len(outline)
                points = [(s * (x + d), y, z) for d in [0, depth] for y, z in outline]
                faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
                faces.extend((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n))
                return grouped(leaf, mesh, name, points, [f if s == 1 else f[::-1] for f in faces], mat)

            card("Inner door", 0.654, 0.070, edge, vinyl)

            mid = (y0 + y1) / 2
            card(
                "Door insert",
                0.64,
                0.016,
                [
                    (y0 + 0.069, 0.535),
                    (y1 - (0.514 if rear else 0.074), 0.535),
                    (y1 - (0.23 if rear else 0.078), 0.795),
                    (y0 + 0.072, 0.795),
                ],
                cloth,
            )
            grouped(
                leaf, box, "Door pull", s * 0.609, mid - 0.037, 0.634, 0.066, 0.213, 0.046, rubber, 0.012
            )
            grouped(
                leaf, box, "Release trim", s * 0.63, mid - 0.115, 0.736, 0.029, 0.117, 0.054, black, 0.006
            )
            grouped(leaf, box, "Release", s * 0.614, mid - 0.11, 0.736, 0.013, 0.076, 0.017, alloy, 0.004)
            tube(
                "Window crank",
                [
                    (s * 0.646, mid - 0.16, 0.652),
                    (s * 0.582, mid - 0.16, 0.652),
                    (s * 0.582, mid - 0.102, 0.615),
                    (s * 0.55, mid - 0.102, 0.615),
                ],
                0.012,
                rubber,
                leaf,
            )
            for z in [0.441, 0.739]:
                grouped(
                    leaf, box, "Hinge barrel", s * 0.704, y0 + 0.053, z, 0.051, 0.039, 0.066, paint, 0.005
                )
            # The return bridges the upholstered panel to the tapered pressed outer edge.
            contour = [(y0 + 0.009, 0.333), (0.586 if rear else y1 - 0.032, 0.333)]
            if rear:
                contour.extend([(0.853, 0.623), (1.044, 0.828)])
            contour.extend([(y1 - 0.027, 0.855), (y0 + 0.01, 0.855)])
            for i, (a, b) in enumerate(zip(edge, edge[1:] + edge[:1])):
                if a[1] >= 0.85 and b[1] >= 0.85:
                    continue
                c, d = contour[i], contour[(i + 1) % len(edge)]
                points = [(s * x, y, z) for x, yz in [(0.666, (a, b)), (0.742, (c, d))] for y, z in yz]
                grouped(leaf, mesh, "Door hem", points, [(0, 1, 3, 2)], paint)
        # A straight satin pillar cover bridges the gap between the two moving panes.
        for name, profile in [
            ("B pillar trim", [(0.136, 0.895), (0.244, 0.895), (0.317, 1.276), (0.218, 1.276)]),
            ("Sail trim", [(1.05, 0.902), (1.143, 0.9), (0.86, 1.253), (0.812, 1.253)]),
        ]:
            vertices = [(s * (0.738 - 0.437 * (z - 0.88)), y, z) for y, z in profile]
            mesh(name, vertices, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], rubber)
        tube(
            "Pillar seal",
            [(s * 0.626, 0.137, 0.806), (s * 0.610, 0.155, 0.954), (s * 0.531, 0.217, 1.226)],
            0.018,
            vinyl,
        )
        box("B pillar post", s * 0.683, 0.143, 0.598, 0.088, 0.016, 0.534, rubber, 0.006)
        box("Front jamb", s * 0.668, -0.783, 0.583, 0.105, 0.037, 0.507, paint, 0.006)
        box("Rocker step", s * 0.668, -0.031, 0.293, 0.126, 1.391, 0.044, vinyl, 0.007)
        tube("Wheelhouse seal", [(s * 0.693, 0.636, 0.34), (s * 0.693, 1.044, 0.846)], 0.017, black)
    # Shade the opening on the underside of the B pillars and the firewall.
    box("Cowl lining", 0, -0.829, 0.809, 1.249, 0.171, 0.134, vinyl, 0.009)
    for part in ["tripo_part_1", "tripo_part_13"]:
        floor = objects[part].data
        floor.materials[0] = rubber
        floor.uv_layers.remove(floor.uv_layers.active)
    objects["tripo_part_13"].scale.x = 0.935
    cabin(api, tube, vinyl, cloth, soft, alloy)
    contact_shadow(api)
    return hinges


def cabin(api, tube, vinyl, cloth, soft, alloy):
    box, black, rubber, material = [api[k] for k in ("box", "black", "rubber", "material")]
    objects = bpy.data.objects
    for i in [2, 8, 10, 11, 14, 15, 30, 33]:
        objects.remove(objects[f"tripo_part_{i}"], do_unlink=True)
    warm = material("Warm instrument print", (0.9, 0.813, 0.63), 0.48)
    gold = material("Horn pad emblem", (0.71, 0.36, 0.054), 0.31, 0.4)
    orange = material("Needle", (0.93, 0.146, 0.021), 0.39)
    # The rectangular padded dash, paired air outlets and low twin spokes
    # follow the early right-hand-drive car. Negative X is the driver side.
    box("Parcel shelf", 0, 1.18, 0.89, 1.157, 0.438, 0.069, vinyl, 0.019)
    box("Rear cushion", 0, 0.645, 0.475, 1.126, 0.435, 0.164, cloth, 0.045)
    rear = box("Seat back", 0, 0.923, 0.727, 1.13, 0.174, 0.59, cloth, 0.052)
    tilt(rear, "X", -0.22)
    for s in [-1, 1]:
        x = s * 0.346
        for y, z, w, d, h, mat in [
            (0, 0.495, 0.482, 0.435, 0.156, cloth),
            (0.016, 0.57, 0.308, 0.385, 0.036, soft),
            (0.218, 0.765, 0.469, 0.122, 0.5, cloth),
            (0.15, 0.769, 0.294, 0.065, 0.427, soft),
            (0.283, 1.055, 0.274, 0.128, 0.15, cloth),
        ]:
            part = box("Fabric cushion", x, y, z, w, d, h, mat, min(h * 0.36, d * 0.34, 0.045))
            if 0.65 < z < 1:
                tilt(part, "X", -0.213)
        for k in [-1, 1]:
            box("Head restraint stay", x + k * 0.076, 0.268, 0.989, 0.014, 0.014, 0.101, alloy)
            tube(
                "Seat piping",
                [
                    (x + 0.156 * k, -0.17, 0.566),
                    (x + 0.156 * k, 0.134, 0.57),
                    (x + 0.156 * k, 0.081, 0.59),
                    (x + 0.156 * k, 0.164, 0.942),
                ],
                0.006,
                vinyl,
            )
        box("Lap buckle", s * 0.093, 0.056, 0.549, 0.042, 0.049, 0.071, rubber, 0.006)
        box("Release button", s * 0.093, 0.056, 0.585, 0.031, 0.037, 0.009, api["red"])
        for i in range(4):
            box("Seat pleat", x, -0.119 + 0.071 * i, 0.588, 0.28, 0.003, 0.002, cloth)
            seam = box("Seat seam", x, 0.087 + i * 0.019, 0.63 + i * 0.087, 0.276, 0.006, 0.005, cloth)
            tilt(seam, "X", -0.21)
            tube(
                "Rear stitch",
                [
                    (x - 0.15 + i * 0.091, 0.442, 0.49),
                    (x - 0.15 + i * 0.091, 0.49, 0.557),
                    (x - 0.15 + i * 0.091, 0.784, 0.56),
                    (x - 0.15 + i * 0.091, 0.889, 0.948),
                ],
                0.004,
                vinyl,
            )
    box("Carpet", 0, 0.076, 0.371, 1.126, 1.52, 0.033, rubber, 0.009)
    box("Firewall lining", 0, -0.75, 0.603, 1.247, 0.07, 0.55, black, 0.014)
    box("Padded dashboard", 0, -0.623, 0.805, 1.181, 0.348, 0.148, vinyl, 0.031)
    box("Lower fascia", 0, -0.597, 0.685, 1.132, 0.268, 0.171, rubber, 0.021)
    box("Glove compartment", 0.341, -0.452, 0.681, 0.416, 0.034, 0.127, vinyl, 0.01)
    box("Glove latch", 0.361, -0.427, 0.714, 0.077, 0.018, 0.024, black, 0.004)
    box("Instrument hood", -0.317, -0.561, 0.86, 0.445, 0.255, 0.172, rubber, 0.022)
    box("Gauge cluster", -0.317, -0.426, 0.856, 0.41, 0.024, 0.131, black, 0.008)
    for x in [-0.408, -0.239]:
        for i in range(4):
            angle = 0.14 + i * 0.94
            api["label"](
                "Gauge numerals",
                str(i * 40),
                x + 0.038 * math.cos(angle),
                -0.409,
                0.849 + 0.036 * math.sin(angle),
                0.011,
                warm,
                True,
            )
        tube(
            "Gauge ring",
            [
                (x + 0.057 * math.cos(a), -0.41, 0.849 + 0.057 * math.sin(a))
                for a in np.linspace(0, math.tau, 32, endpoint=False)
            ],
            0.002,
            alloy,
            closed=True,
        )
        for i in range(15):
            a = -0.58 + 4.3 * i / 14
            tick = box(
                "Dial marking",
                x + 0.05 * math.cos(a),
                -0.411,
                0.849 + 0.05 * math.sin(a),
                0.003,
                0.003,
                0.01,
                warm,
            )
            tilt(tick, "Y", math.pi / 2 - a)
        tube("Gauge pointer", [(x, -0.406, 0.849), (x + 0.039, -0.406, 0.832)], 0.0025, orange)
    for x in [-0.551, -0.055, 0.055, 0.541]:
        w = 0.078 if abs(x) > 0.56 else 0.104
        box("Air outlet", x, -0.442, 0.805, w, 0.023, 0.074, black, 0.005)
        for i in range(4):
            box("Vent blade", x, -0.427, 0.779 + 0.016 * i, w - 0.007, 0.006, 0.004, alloy)
    box("Centre controls", 0, -0.448, 0.647, 0.22, 0.065, 0.16, black, 0.006)
    for z in [0.63, 0.677, 0.712]:
        box("Radio slot", 0, -0.412, z, 0.15, 0.008, 0.007, alloy)
    for i in range(6):
        box("Radio preset", -0.075 + 0.03 * i, -0.409, 0.599, 0.022, 0.012, 0.014, vinyl)
    for x in [-0.07, 0.07]:
        tube(
            "Heater bezel",
            [
                (x + 0.021 * math.cos(a), -0.402, 0.685 + 0.021 * math.sin(a))
                for a in np.linspace(0, math.tau, 21, endpoint=False)
            ],
            0.005,
            vinyl,
            closed=True,
        )
        tube("Heater marker", [(x, -0.397, 0.685), (x - 0.01, -0.397, 0.697)], 0.002, orange)
    box("Clock housing", 0, -0.565, 0.893, 0.137, 0.08, 0.043, rubber, 0.007)
    api["label"]("Digital clock", "12:00", 0, -0.522, 0.892, 0.026, warm, True)
    for x in [-0.105, -0.033, 0.039]:
        box("Pedal", x - 0.294, -0.612, 0.451, 0.046, 0.025, 0.071, rubber, 0.006)
    tube("Steering shaft", [(-0.334, -0.445, 0.745), (-0.334, -0.29, 0.822)], 0.048, black)

    def wheel(x, z):
        return (-0.334 + x, -0.287 - 0.39 * z, 0.826 + z)

    tube(
        "Steering rim",
        [
            wheel(0.174 * math.cos(a), 0.163 * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)
        ],
        0.016,
        rubber,
        closed=True,
    )
    for s in [-1, 1]:
        tube(
            "Steering spoke",
            [wheel(0.136 * s, -0.102), wheel(0.061 * s, -0.066), wheel(0.035 * s, 0.03)],
            0.03,
            vinyl,
        )
        tube("Column stalk", [(-0.33, -0.36, 0.794), (-0.33 + s * 0.177, -0.35, 0.825)], 0.009, rubber)
    pad = box("Horn pad", -0.334, -0.277, 0.827, 0.109, 0.067, 0.126, vinyl, 0.012)
    tilt(pad, "X", 0.372)
    box("Steering crest", -0.334, -0.237, 0.819, 0.026, 0.009, 0.031, gold, 0.003)
    api["label"]("Horn logo", "PROTON", -0.334, -0.224, 0.793, 0.012, warm, True)
    box("Shift console", 0, -0.166, 0.443, 0.168, 0.488, 0.115, vinyl, 0.011)
    for k in range(4):
        box(
            "Shift gaiter",
            0,
            -0.256,
            0.512 + 0.012 * k,
            0.115 - 0.018 * k,
            0.113 - 0.017 * k,
            0.017,
            black,
            0.004,
        )
    tube("Gear lever", [(0, -0.256, 0.545), (0, -0.222, 0.659)], 0.011, alloy)
    box("Shift knob", 0, -0.219, 0.664, 0.054, 0.054, 0.056, rubber, 0.022)
    tube("Parking brake", [(0, 0.077, 0.467), (0, -0.077, 0.551)], 0.018, rubber)
    # Project a woven pattern in local metres, shared across seat and door panels.
    yy, xx = np.indices((128, 128))
    yarn = (
        0.74
        + 0.12 * np.sin(xx * math.pi / 2)
        + 0.09 * np.cos(yy * math.pi / 2)
        + 0.05 * np.cos((xx - yy) * math.pi / 8)
    )
    for mat, tint in [(cloth, (0.106, 0.117, 0.131)), (soft, (0.168, 0.176, 0.19))]:
        swatch = bpy.data.images.new(mat.name, 128, 128, alpha=False)
        pixels = np.ones((128, 128, 4), dtype=np.float32)
        pixels[:, :, :3] = np.power(yarn[:, :, None] * tint, 1 / 2.2)
        swatch.pixels.foreach_set(pixels.ravel())
        swatch.pack()
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = swatch
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        for obj in list(objects):
            if obj.type != "MESH" or obj.active_material != mat:
                continue
            data = obj.data
            uv = data.uv_layers.new()
            for f in data.polygons:
                axes = [k for k in (0, 1, 2) if k != np.argmax(np.abs(f.normal[:]))]
                for li in f.loop_indices:
                    pt = data.vertices[data.loops[li].vertex_index].co
                    uv.data[li].uv = (pt[axes[0]] * 6, pt[axes[1]] * 6)
    camera = bpy.data.cameras.new("Cabin")
    camera.lens = 19
    obj = objects.new("Cabin", camera)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.046, 0.361, 1.107)
    obj.rotation_euler = (Vector((-0.086, -0.47, 0.76)) - obj.location).to_track_quat("-Z", "Y").to_euler()


def animate(hinges):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 25
    scene.render.fps = 30
    for name, (obj, axis, angle) in hinges.items():
        obj.rotation_mode = "QUATERNION"
        for f in (1, 7, 13, 19, 25):
            t = (f - 1) / 24
            obj.rotation_quaternion = Quaternion(
                (1, 0, 0) if axis == "X" else (0, 0, 1), angle * t * t * (3 - 2 * t)
            )
            obj.keyframe_insert(data_path="rotation_quaternion", frame=f)
        obj.animation_data.action.name = "Open" + name.removesuffix("Hinge")
    scene.frame_set(1)


def contact_shadow(api):
    # A soft, one-sided contact patch keeps the tyres grounded in unlit viewers.
    mat = api["material"]("Contact shadow", (0.002, 0.003, 0.005), 1, alpha=0.7)
    mat.use_backface_culling = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = 0
    y, x = np.mgrid[-2.13:2.13:256j, -0.89:0.89:128j]
    alpha = 0.43 * np.exp(-((x / 0.674) ** 4 + (y / 1.74) ** 6))
    for axle, track in [(-1.355, 0.695), (1.025, 0.67)]:
        alpha += 0.65 * np.exp(-(((abs(x) - track) / 0.104) ** 2) - ((y - axle) / 0.235) ** 2)
    alpha *= np.clip((0.89 - abs(x)) / 0.116, 0, 1) * np.clip((2.13 - abs(y)) / 0.24, 0, 1)
    pixels = np.ones((256, 128, 4), dtype=np.float32)
    pixels[:, :, 3] = alpha.clip(0, 1)
    image = bpy.data.images.new("Tyre contact", 128, 256, alpha=True)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    mat.node_tree.links.new(
        tex.outputs["Alpha"], mat.node_tree.nodes.get("Principled BSDF").inputs["Alpha"]
    )
    obj = api["mesh"](
        "Contact patch",
        [(-0.89, -2.13, 0), (0.89, -2.13, 0), (0.89, 2.13, 0), (-0.89, 2.13, 0)],
        [(0, 1, 2, 3)],
        mat,
    )
    uv = obj.data.uv_layers.new()
    uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
