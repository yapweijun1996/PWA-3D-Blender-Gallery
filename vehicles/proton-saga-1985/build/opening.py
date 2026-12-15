"""Panel cuts, jambs and rigid motion in the existing body coordinate system."""

import itertools
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def wheel_openings(api, shell):
    """Form the wheelhouse returns and press the outer skin into each wing."""
    mesh, paint, rubber = api["mesh"], api["red"], api["rubber"]
    objects = bpy.data.objects

    def clamp(x):
        return min(1, max(0, x))

    def width(z):
        # Draw the lower corners in toward the sill while keeping the
        # shoulder nearly vertical above the side mouldings.
        return np.interp(
            z, [0.225, 0.31, 0.42, 0.54, 0.66, 0.78], [0.726, 0.761, 0.787, 0.804, 0.803, 0.797]
        )

    for axle, _, y0 in api["sport"].AXLES:
        front = axle == "front"
        ry, rz = (0.355, 0.339) if front else (0.343, 0.322)
        # Retract the rough rim of the scan inside the continuous pressed
        # edge. Keep the cut line of the adjacent moving door untouched.
        liners = ["tripo_part_1"] if front else ["tripo_part_1", "tripo_part_20", "tripo_part_21"]
        for data in [shell, *(objects[k].data for k in liners)]:
            for v in data.vertices:
                x, y, z = v.co
                if abs(x) < 0.48 or abs(y - y0) > 0.48 or z > 0.76 or z < 0.165:
                    continue
                dy, dz = y - y0, max(0, z - 0.289)
                r = math.hypot(dy / ry, dz / rz)
                if front and data != shell and r < 0.92 and abs(x) < 0.645:
                    # Leave the swept inner shoulder of the steered tyre clear.
                    blend = clamp((0.92 - r) / 0.24)
                    v.co.x = math.copysign(abs(x) - blend * max(0, abs(x) - 0.495) * 0.90, x)
                if not 0.72 < r < 1.45:
                    continue
                # Only the painted outer skin and rough liner ends need
                # reshaping. Leave the inner floor and axle mounts intact.
                amount = clamp((abs(x) - 0.48) / 0.09)
                if data == shell and not front and dy < 0 and z > 0.32:
                    amount *= clamp((0.413 - math.hypot(dy, dz)) / 0.029)
                shift = max(0, 1.055 - r) * 0.84 * amount
                v.co.y += shift * dy / r
                v.co.z += shift * dz / r
                if data != shell and abs(x) > 0.68:
                    limit = width(v.co.z) - 0.036
                    v.co.x = math.copysign(
                        abs(x) - clamp((1.39 - r) / 0.21) * max(0, abs(x) - limit) * 0.98, x
                    )
                if data == shell and not front and dy > 0.18 and abs(x) > 0.765:
                    # The old rubbing strip continues around the quarter under
                    # the paint. Fair its tapered end into the new pressing.
                    t = clamp((dy - 0.18) / 0.06) * clamp((0.48 - dy) / 0.08)
                    t *= clamp((0.069 - abs(z - 0.548)) / 0.028)
                    x = math.copysign(abs(x) - t * max(0, abs(x) - width(z)) * 0.96, x)
                    v.co.x = x
                if data == shell and abs(x) > 0.693:
                    limit = width(v.co.z) - 0.009
                    blend = amount * clamp((1.275 - r) / 0.119)
                    v.co.x = math.copysign(abs(x) + blend * min(0, limit - abs(x)), x)
            data.update()

        # Rows run from the dark inner wheelhouse across the hem to the
        # painted shoulder. The last row feathers below the existing wing.
        section = [
            (-0.164, 0.014),
            (-0.031, 0.002),
            (-0.010, 0.000),
            (0.007, 0.000),
            (0.010, 0.001),
            (0.012, 0.004),
            (0.0125, 0.009),
            (0.011, 0.016),
            (0.006, 0.026),
            (0.002, 0.037),
            (0.001, 0.049),
            (0.000, 0.057),
            (-0.022, 0.068),
        ]
        n = len(section)
        for s, side in [(1, "L"), (-1, "R")]:
            points, faces = [], []
            for i, a in enumerate(np.linspace(0, math.pi, 81)):
                for j, (dx, d) in enumerate(section):
                    y = y0 - (ry + d) * math.cos(a)
                    z = 0.289 + (rz + d) * math.sin(a)
                    # A shallow crown and a near-vertical return meet the
                    # original wing along a continuously rounded shoulder.
                    lip = clamp(1 - (d / 0.057) ** 2)
                    cap = (0.305 if front else 0.299) - 0.095 * (y - y0) ** 2
                    excess = rz * math.sin(a) - cap
                    z -= lip * 0.5 * (excess + math.hypot(excess, 0.008))
                    y += (0.029 if front else 0.026) * math.cos(a) ** 7 * lip
                    # Tuck the rear return into the quarter panel at the mudflap.
                    tuck = clamp((0.404 - z) / 0.107) if not front and y > y0 else 0
                    z += 0.036 * tuck
                    if front and y < y0:
                        # The bumper end wraps over the lower front lip.
                        tuck = clamp((0.435 - z) / 0.115)
                        y -= 0.027 * tuck
                    points.append((s * (width(z) + dx - 0.029 * tuck), y, z))
                    if i and j:
                        k = i * n + j
                        face = (k - n - 1, k - n, k, k - 1)
                        faces.append(face[::-1] if s > 0 else face)
            arch = mesh(axle.title() + " arch " + side, points, faces, paint)
            arch.data.materials.append(rubber)
            for f in arch.data.polygons:
                f.material_index = int(f.index % (n - 1) < 3)
                f.use_smooth = True
            for e in arch.data.edges:
                a, b = e.vertices
                e.use_edge_sharp = a % n == b % n and a % n in (3, 11)

            if not front:
                # A shallow inner return closes the scanned seam between
                # the crown of the wheel arch and the door jamb.
                rows = []
                for y in np.linspace(1.085, 1.32, 25):
                    rows.append([(s * x, y, z) for x, z in [
                        (0.761, 0.624), (0.785, 0.668), (0.787, 0.714), (0.771, 0.758)
                    ]])
                pressing(mesh, "Arch return " + side, rows, paint, s < 0)
                # Enclose the wheel well between the seat bolster and the
                # inner tyre wall. Follow the existing lip out to its seam.
                tub = []
                for i, a in enumerate(np.linspace(0, math.pi, 81)):
                    for x, r in ((0.567, 0.300), (0.582, 0.308), (0.608, 0.314)):
                        tub.append((s * x, y0 - r * math.cos(a), 0.289 + r * math.sin(a)))
                    tub.append(points[i * n])
                quads = [(i, i + 4, i + 5, i + 1) for i in range(len(tub) - 4) if i % 4 != 3]
                quads.append(tuple(reversed(range(0, len(tub), 4))))
                liner = mesh(
                    "Rear wheel tub " + side, tub, quads if s > 0 else [q[::-1] for q in quads], rubber
                )
                for f in list(liner.data.polygons)[:-1]:
                    f.use_smooth = True

    # The sill is a separate folded strip below the doors, with a narrow
    # step at the top and a rolled-under return at the pinch weld.
    for s in (-1, 1):
        section = [
            (0.682, 0.322),
            (0.751, 0.322),
            (0.763, 0.318),
            (0.766, 0.309),
            (0.765, 0.302),
            (0.758, 0.295),
            (0.744, 0.245),
            (0.737, 0.232),
            (0.720, 0.225),
            (0.671, 0.225),
        ]
        pts = [(s * x, y, z) for y in (-0.964, 0.713) for x, z in section]
        n = len(section)
        faces = [(j, j + 1, j + 1 + n, j + n) for j in range(n - 1)]
        faces.extend([tuple(reversed(range(n))), tuple(range(n, 2 * n))])
        mesh("Outer sill", pts, faces if s > 0 else [f[::-1] for f in faces], paint)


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
        triangles = set()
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
                # Coincident donor faces remain coincident after clipping.
                # Keep one winding before emitting normals and UVs.
                key = tuple(sorted(ids))
                if key in triangles:
                    continue
                triangles.add(key)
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


def deck_section(x):
    """Longitudinal section common to the lid and the fixed gutter."""
    crown = x * x
    y0 = 2.008 - 0.047 * crown
    z0 = 0.948 - 0.026 * crown

    def rear(z):
        return 2.057 - 0.062 * crown - 0.17 * (z - 0.864)

    # A tangent arc keeps the rear roll continuous across the shut line.
    for t in np.linspace(0, 1, 21):
        yield 1.429 + t * (y0 - 1.429), z0 + 0.024 * (1 - t) + 0.004 * (1 - t**5)
    z1 = z0 - 0.035
    dy = (rear(z0) - y0) / (1 - 0.17 * 0.076)
    for t in np.linspace(0, 1, 17)[1:]:
        yield (
            y0 + 2 * t * (1 - t) * dy + t * t * (rear(z1) - y0),
            z0 - 2 * t * (1 - t) * dy * 0.076 + t * t * (z1 - z0),
        )
    for z in (0.896, 0.854, 0.830):
        yield rear(z), z


def pressing(mesh, name, rows, material, reverse=False):
    n = len(rows[0])
    points = [pt for row in rows for pt in row]
    faces = [(i, i + n, i + n + 1, i + 1) for i in range(len(points) - n) if (i + 1) % n]
    part = mesh(name, points, [q[::-1] for q in faces] if reverse else faces, material)
    part.data.shade_smooth()
    return part


def bonnet_channels(mesh, skin, rubber):
    """Return the fixed wings and scuttle below the moving bonnet."""
    def crown(x, y):
        hit, pos, _, _ = skin.ray_cast((x, y, 1.1), (0, 0, -1))
        assert hit, (x, y)
        return pos.z

    for side in (-1, 1):
        rows = []
        for y in np.linspace(-1.891, -0.949, 145):
            z = crown(side * 0.608, min(-0.951, max(y, -1.888)))
            if y < -1.888:
                z += 1.1 * (y + 1.888)
            rows.append([(side * x, y, z - depth) for x, depth in [
                (0.605, 0.012), (0.608, 0.004), (0.613, 0.004), (0.621, 0.015)
            ]])
        pressing(mesh, "Wing channel", rows, rubber, side > 0)
    rows = []
    for x in np.linspace(-0.615, 0.615, 161):
        z = crown(max(-0.608, min(x, 0.608)), -0.951)
        rows.append([(x, y, z - depth) for y, depth in [
            (-0.954, 0.011), (-0.951, 0.0045), (-0.947, 0.0045), (-0.942, 0.012)
        ]])
    pressing(mesh, "Scuttle channel", rows, rubber)


def rear_valance(mesh, paint):
    """Sweep the bumper and its turned lower edge around both rear corners."""
    # Profile stations give height, half width and distance to the back face.
    profile = [
        (0.346, 0.653, 1.824), (0.348, 0.688, 1.852),
        (0.360, 0.718, 1.882), (0.376, 0.748, 1.978), (0.389, 0.759, 2.034),
        (0.397, 0.765, 2.051), (0.408, 0.771, 2.060), (0.442, 0.788, 2.077),
        (0.458, 0.796, 2.086), (0.468, 0.799, 2.097), (0.476, 0.801, 2.108),
        (0.487, 0.803, 2.116), (0.525, 0.806, 2.128), (0.570, 0.807, 2.140),
        (0.591, 0.806, 2.144), (0.601, 0.804, 2.144), (0.608, 0.802, 2.141),
        (0.613, 0.799, 2.134), (0.616, 0.795, 2.120), (0.617, 0.792, 2.086),
        (0.619, 0.789, 2.074), (0.624, 0.787, 2.071), (0.636, 0.786, 2.070),
        (0.643, 0.785, 2.068), (0.651, 0.770, 2.045),
    ]
    rows = []
    for z, width, y in profile:
        radius = 0.052
        cx, cy = width - radius, y - 0.026 - radius
        half = [(cx * t, y - 0.026 * t * t) for t in np.linspace(0, 1, 22)]
        for a in np.linspace(0, math.pi / 2, 17)[1:]:
            half.append((cx + radius * math.sin(a), cy + radius * math.cos(a)))
        # Fade the step beneath the tail lamps into the quarter before the arch.
        for yy in np.linspace(cy, 1.51, 28)[1:]:
            target = quarter_section(z)
            if z < 0.36:
                target -= 0.035 if z < 0.347 else 0.009
            t = np.clip((yy - 1.55) / 0.33, 0, 1)
            x = target + t * t * (3 - 2 * t) * (width - target)
            half.append((x - max(0, 1.56 - yy) ** 2 * 3.5, yy))
        path = [(-px, py) for px, py in half[:0:-1]] + half
        # The sill descends towards the flap. Turn its bottom edge in to
        # meet the wheelhouse instead of exposing the floor from below.
        row = []
        for x, yy in path:
            drop = np.clip((1.93 - yy) / 0.32, 0, 1) * np.clip((0.404 - z) / 0.058, 0, 1)
            row.append((x, yy, z - 0.025 * drop))
        rows.append(row)
    panel = pressing(mesh, "Rear valance", rows, paint)
    normals = []
    for v in panel.data.vertices:
        x, y, z = v.co
        t = min(1, max(0, (1.91 - y) / 0.215))
        target = quarter_normal(x, y, z)
        normal = v.normal
        if abs(x) > 0.71 and y > 1.89 and z > 0.49:
            # Use the same section through the corner. The outer bend of
            # the shelf turns through 90 degrees in a much shorter run.
            theta = np.clip((v.index % len(rows[0]) - len(rows[0]) // 2), -37, 37)
            theta = math.copysign(max(0, abs(theta) - 21) * math.pi / 32, theta)
            lift = np.interp(z, [0.49, 0.558, 0.591, 0.601, 0.608, 0.613, 0.616, 0.617, 0.619, 0.624, 0.636],
                             [-0.29, -0.17, -0.038, 0.08, 0.38, 0.94, 1.72, 2.0, 1.5, 0.22, 0])
            radial = Vector((math.sin(theta), math.cos(theta), lift)).normalized()
            w = min(1, (abs(x) - 0.71) / 0.049, (z - 0.49) / 0.032, (y - 1.89) / 0.069)
            normal = normal.lerp(radial, w)
        normals.append(normal.lerp(target, t).normalized())
    panel.data.normals_split_custom_set_from_vertices(normals)


def quarter_normal(x, y, z):
    # Match the reflection across the join between the bumper and quarter.
    slope = np.interp(z, [0.34, 0.418, 0.455, 0.49, 0.55, 0.59, 0.625, 0.65],
                      [-0.71, -0.56, -0.36, -0.12, 0, 0.05, 0.085, 0.07])
    return Vector((math.copysign(1, x), 0.044 * (y - 1.65), slope)).normalized()


def quarter_section(z):
    return np.interp(z, [0.35, 0.41, 0.455, 0.49, 0.53, 0.57, 0.595, 0.625, 0.65],
                     [0.735, 0.771, 0.793, 0.801, 0.803, 0.804, 0.803, 0.799, 0.794])


def boot_skin(mesh, paint):
    rows = []
    for x in np.linspace(-0.628, 0.628, 65):
        path = list(deck_section(x))
        y, _ = path[-1]
        path.extend(
            [
                (y - 0.0003, 0.827),
                (y - 0.0015, 0.825),
                (y - 0.004, 0.824),
                (y - 0.010, 0.824),
                (2.011 - 0.03 * x * x, 0.824),
            ]
        )
        rows.append([(x, y, z) for y, z in path])
    lid = pressing(mesh, "Deck", rows, paint)
    hem = lid.modifiers.new("Folded rim", "SOLIDIFY")
    hem.thickness = 0.003
    return lid


def wing_width(t):
    return 0.145 - 0.012 * t - 0.004 * t**9


def wing_fall(u):
    return 0.035 * u + 0.965 * u**2.8


def wing_normal(x, y):
    t = min(1, max(0, (y - 1.429) / 0.608))
    u = min(1, max(0, (abs(x) - 0.633) / wing_width(t)))
    slope = (0.150 - 0.027 * t) * (0.035 + 2.702 * u**1.8) / wing_width(t)
    return Vector((math.copysign(slope, x), 0.043 * (1 - wing_fall(u)) + 0.02 * slope * u, 1)).normalized()


def fit_shoulders(shell):
    # Match both cut edges to the new skin. Blend the adjustment into the
    # retained C post and lower quarter so neither lip sits above the other.
    for v in shell.vertices:
        x, y, z = v.co
        if 1.349 < y < 1.426 and 0.816 <= z < 0.998 and abs(x) > 0.63:
            u = min(1, max(0, (abs(x) - 0.633) / wing_width(0)))
            target = 0.966 - 0.15 * wing_fall(u)
            weight = min(1, (y - 1.349) / 0.076, (0.998 - z) / 0.020)
            v.co.z += (target - z) * weight**2
        if 1.425 <= y < 1.964 and 0.753 < z < 0.818 and abs(x) > 0.75:
            t = (y - 1.429) / 0.608
            t += 0.042 * t**4 / 0.608
            target = 0.633 + wing_width(t) + (0.816 - z) * 0.345
            weight = min(1, (z - 0.753) / 0.060, (1.964 - y) / 0.046)
            v.co.x += (math.copysign(target, x) - x) * weight**2
    shell.update()


def rear_pressings(mesh, paint, rubber):
    # Sweep the fixed shoulder from the same section as the boot. The
    # outboard edge turns in to follow the lamp instead of ending square.
    inner = 0.633
    path = list(deck_section(inner))
    path.append((path[-1][0] + 0.002, 0.817))
    for sign in (-1, 1):
        rows = []
        for u in np.linspace(0, 1, 33):
            row = []
            fall = wing_fall(u)
            for y, z in path:
                t = (y - 1.429) / 0.608
                width = wing_width(t)
                x = inner + width * u
                h = z - (z - 0.816) * fall
                row.append((sign * x, y - 0.042 * t**4 * u**6, h))
            rows.append(row)
        # Fold under the adjoining metal to close both cut edges.
        for row in rows:
            x, _, z = row[0]
            row[:0] = [
                (x - sign * 0.006, 1.396, z - 0.012),
                (x + sign * 0.0006, 1.419, z + 0.0007),
                (x, 1.425, z + 0.0002),
            ]
            x, y, z = row[-1]
            row.append((x, y - 0.002, 0.806))
        rows.append([(x + sign * 0.002, y, z - 0.008) for x, y, z in rows[-1]])
        shoulder = pressing(mesh, "Rear shoulder", rows, paint, sign < 0).data
        normals = [n.vector[:] for n in shoulder.corner_normals]
        for i, loop in enumerate(shoulder.loops):
            x, y, z = shoulder.vertices[loop.vertex_index].co
            weight = min(1, max(0, (1.967 - y) / 0.052))
            weight = weight * weight * (3 - 2 * weight)
            normals[i] = Vector(normals[i]).lerp(wing_normal(x, y), weight).normalized()[:]
        shoulder.normals_split_custom_set(normals)
        channel = []
        for x, depth in [(0.6285, 0.001), (0.629, 0.011), (0.638, 0.011)]:
            row = []
            for y, z in path:
                # Drop the lip behind the lid, then turn down behind its face.
                tilt = np.clip((y - 1.981) / 0.043, 0, 1)
                row.append((sign * x, y - 1.18 * depth * tilt, z - depth * (1 - tilt)))
            channel.append(row)
        pressing(mesh, "Boot gutter", channel, rubber, sign < 0)

    # Full-width sill above the light housings and registration plate.
    rows = []
    for x in np.linspace(-0.636, 0.636, 49):
        y = 2.061 - 0.06 * x * x
        rows.append(
            [
                (x, y - 0.065, 0.812),
                (x, y - 0.017, 0.818),
                (x, y, 0.818),
                (x, y + 0.003, 0.815),
                (x, y + 0.003, 0.803),
            ]
        )
    pressing(mesh, "Boot sill", rows, rubber)
    rows = []
    for x in np.linspace(-0.649, 0.649, 61):
        z = 0.976 - 0.026 * x * x
        # Rise into the outboard corners of the seal as it curves forward.
        lift = 0.016 * min(1, max(0, (abs(x) - 0.475) / 0.12)) ** 2
        rows.append(
            [
                (x, 1.325, z - 0.009),
                (x, 1.351, z + 0.009 + lift),
                (x, 1.367, z + 0.009 + 0.70 * lift),
                (x, 1.392, z + 0.004 + 0.27 * lift),
                (x, 1.418, z + 0.0005),
                (x, 1.424, z),
                (x, 1.425, z - 0.012),
            ]
        )
    apron = pressing(mesh, "Rear screen apron", rows, paint).data
    normals = [n.vector[:] for n in apron.corner_normals]
    for i, loop in enumerate(apron.loops):
        x, y, _ = apron.vertices[loop.vertex_index].co
        weight = min(1, max(0, (abs(x) - 0.53) / 0.058))
        normals[i] = Vector(normals[i]).lerp(wing_normal(x, y), weight).normalized()[:]
    apron.normals_split_custom_set(normals)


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
            [[1, 0, 0, 0.613], [-1, 0, 0, 0.613], [0, 1, 0, 1.95], [0, -1, 0, -0.947], [0, 0, 1, -0.7115]]
        )
    }
    profile = [
        (0.327, 0.754),
        (0.36, 0.768),
        (0.43, 0.787),
        (0.5, 0.799),
        (0.545, 0.807),
        (0.595, 0.805),
        # The pressed shoulder under the black strip follows the shut line.
        (0.634, 0.804),
        (0.644, 0.804),
        (0.647, 0.8035),
        (0.653, 0.7985),
        (0.657, 0.798),
        (0.67, 0.800),
        (0.69, 0.801),
        (0.78, 0.797),
        (0.819, 0.795),
        (0.831, 0.791),
        (0.846, 0.779),
        (0.875, 0.747),
        (0.89, 0.73),
    ]
    # A rear door follows the wheel arch, then turns up into the C pillar.
    # Use the same stations to clip the body, loft the door and fit its return.
    rear_edge = [
        (0.326, 0.626),
        (0.43, 0.650),
        (0.50, 0.682),
        (0.545, 0.718),
        (0.595, 0.768),
        (0.63, 0.818),
        (0.66, 0.879),
        (0.685, 0.948),
        (0.697, 0.991),
        (0.705, 1.035),
        (0.708, 1.048),
        (0.712, 1.058),
        (0.717, 1.066),
        (0.723, 1.071),
        (0.730, 1.074),
        (0.739, 1.076),
        (0.899, 1.089),
    ]
    stations, offsets = zip(*rear_edge)

    def trailing_edge(z):
        return np.interp(z, stations, offsets)

    heights, widths = zip(*profile)
    profile = [(z, np.interp(z, heights, widths)) for z in sorted(set(heights) | set(stations[1:-1]))]
    rear_cuts = []
    for s, side in [(1, "Left"), (-1, "Right")]:
        common = [[s, 0, 0, -0.608], [0, 0, 1, -0.326], [0, 0, -1, 0.899]]
        regions["Front" + side] = np.array(common + [[0, 1, 0, 0.756], [0, -1, 0, 0.155]])
        for i, ((z0, y0), (z1, y1)) in enumerate(itertools.pairwise(rear_edge)):
            slope = (y1 - y0) / (z1 - z0)
            key = "Rear" + side + str(i)
            rear_cuts.append(key)
            regions[key] = np.array(
                [
                    common[0],
                    [0, 1, 0, -0.155],
                    [0, 0, 1, -z0],
                    [0, 0, -1, z1],
                    [0, -1, slope, y0 - z0 * slope],
                ]
            )
        # The scanned centre pillar has jagged, doubled edges visible
        # through the glass. Keep the roof and the post below the belt.
        regions["Old post " + side] = np.array(
            [[s, 0, 0, -0.43], [0, 1, 0, -0.053], [0, -1, 0, 0.369], [0, 0, 1, -0.899], [0, 0, -1, 1.252]]
        )
        # Cut the duplicate inner A post back to the same line as the
        # headlining. Its lower edge used to end in mid-air at the B cut.
        regions["Old lining " + side] = np.array([
            [s, 0, 0, -0.41], [0, 1, -1.18, 1.715], [0, -1, 0, 0.053],
            [0, 0, 1, -0.899], [0, 0, -1, 1.252],
        ])
        # Replace the fixed divider embedded in the donor with a moving quarter-light bar.
        regions["Divider" + side] = np.array(
            [[s, 0, 0, -0.49], [0, 1, 0, -0.74], [0, -1, 0, 0.847], [0, 0, 1, -0.899], [0, 0, -1, 1.215]]
        )
        # The donor has a thin fixed shelf below each quarter light. Remove
        # it with the divider so it cannot protrude through the open window.
        regions["Shelf" + side] = np.array(
            [[s, 0, 0, -0.60], [0, 1, 0, -0.79], [0, -1, 0, 1.06], [0, 0, 1, -0.899], [0, 0, -1, 0.934]]
        )
    regions["Old bumper"] = np.array([[0, 1, 0, -1.595], [0, 0, -1, 0.638]])
    regions["Old quarters"] = np.array([[0, 1, 0, -1.425], [0, 0, 1, -0.817]])
    regions["Old sill"] = np.array([[0, 1, 0, -1.96], [0, 0, 1, -0.801], [1, 0, 0, 0.636], [-1, 0, 0, 0.636]])
    # The old glass, housing and stalk were all fused to the headliner.
    regions["Old rearview"] = np.array([
        [1, 0, 0, 0.15], [-1, 0, 0, 0.15], [0, 1, 0, 0.355], [0, -1, 0, -0.209],
        [0, 0, 1, -1.12], [0, 0, -1, 1.251],
    ])
    panels = split_shell(objects["tripo_part_0"], regions)
    for name in [
        *rear_cuts,
        "Old quarters",
        "Old bumper",
        "Old rearview",
        "Old sill",
        "Old lining Left",
        "Old lining Right",
        "Old post Left",
        "Old post Right",
        "ShelfLeft",
        "ShelfRight",
        "DividerLeft",
        "DividerRight",
        "tripo_part_29",
        "tripo_part_37",
    ]:
        objects.remove(objects[name], do_unlink=True)

    # The donor folds back on itself just above both headlamps. Give the
    # fixed panel and the rising bonnet a shared leading edge above the fold.
    def leading_edge(x):
        return -1.931 + 0.107 * x * x

    for panel in ("Bonnet", "Shell"):
        for v in panels[panel].data.vertices:
            x, y, z = v.co
            if abs(x) < 0.721 and 0.693 < z < 0.749 and y < -1.81:
                edge = leading_edge(x)
                weight = min(1, (z - 0.693) / 0.017, (0.749 - z) / 0.032,
                             (0.721 - abs(x)) / 0.106, max(0, (edge + 0.046 - y) / 0.022))
                v.co.y += weight * (edge + (z - 0.7115) * 0.87 - y)
            # Both halves of the cut inherit a small dent just ahead of
            # the scuttle. Fair the shared crown before setting the gap.
            if 0.575 < abs(x) < 0.653 and -1.024 < y < -0.9 and z > 0.849:
                weight = min(1, (abs(x) - 0.575) / 0.025, (0.653 - abs(x)) / 0.027,
                             (y + 1.024) / 0.045, (-0.9 - y) / 0.037)
                crown = 0.8786 + 0.049 * (y + 0.96) - 0.102 * (abs(x) - 0.613)
                v.co.z += weight**2 * (3 - 2 * weight) * (crown - z)

    rows = []
    for x in np.linspace(-0.613, 0.613, 125):
        y = leading_edge(x)
        rows.append([(x, y - 0.0018, 0.710), (x, y - 0.0003, 0.7123), (x, y + 0.008, 0.7123)])
    pressing(mesh, "Bonnet leading seal", rows, rubber)

    # Fold the wing back behind the outer lens where the scan is open.
    for side in [-1, 1]:
        rows = []
        for x in np.linspace(0.635, 0.699, 9):
            y = -1.881 + 0.32 * (x - 0.666)
            rows.append([(side * x, y, 0.694), (side * x, y + 0.003, 0.711)])
        wing = pressing(mesh, "Wing return", rows, paint, side < 0)
        wing.data.normals_split_custom_set_from_vertices(
            [Vector((side, -1.32, 3.3)).normalized()] * len(wing.data.vertices)
        )

    # Remove the painted-in seam left by the scan and restore the raised side strips separately.
    shell = panels["Shell"].data
    # Fair the cut edges into the pressed doors. Keep the original arch outside
    # the blend and leave the wheel well and inside faces untouched.
    for v in shell.vertices:
        x, y, z = v.co
        if not 0.326 <= z <= 0.899 or abs(x) < 0.685:
            continue
        edge = trailing_edge(z)
        distance = min(abs(y + 0.756), abs(y - edge))
        if 1.385 < y < 1.848 and 0.468 < z < 0.614 and abs(x) > 0.77:
            weight = min(1, (y - 1.385) / 0.045, (z - 0.468) / 0.044, (0.614 - z) / 0.039)
            v.co.x = math.copysign(abs(x) + weight * min(0, 0.799 - 0.04 * (y - 1.55) - abs(x)), x)
        if -0.99 < y < -0.755 and 0.432 < z < 0.61 and abs(x) > 0.757:
            # Fair out the two slices of the donor rubbing strip.
            target = np.interp(z, heights, widths)
            weight = min(1, (y + 0.99) / 0.027, (z - 0.432) / 0.044, (0.61 - z) / 0.036)
            v.co.x = math.copysign(abs(x) + weight * (target - abs(x)), x)
            x = v.co.x
        if 0.65 < y < 0.83 and 0.505 < z < 0.60 and abs(x) > 0.79:
            v.co.x = math.copysign(min(0.807, abs(x)), x)
            x = v.co.x
        if -1.20 < y < -0.755 and z > 0.58 and abs(x) > 0.69:
            # Blend the wing into the front door across the full shoulder.
            # A hard cutoff here folds the steep area below the mirror.
            t = min(1, (y + 1.20) / 0.444)
            weight = t * t * (3 - 2 * t) * min(1, (z - 0.58) / 0.065, (abs(x) - 0.69) / 0.032)
            if abs(x) > 0.716 and y > -0.79:
                weight = 1.0
            target = np.interp(z, heights, widths)
            v.co.x = math.copysign(abs(x) + weight * (target - abs(x)), x)
        elif distance < 0.095:
            blend = (1 - distance / 0.095) ** 2
            target = np.interp(z, heights, widths)
            if abs(x) > target - 0.053:
                v.co.x = math.copysign(abs(x) + blend * (target - abs(x)), x)
    rear_valance(mesh, paint)
    # Press the sides of the rear bumper into one continuous curved land.
    # Match the leading edge of the bumper to the retained lower quarter.
    for v in shell.vertices:
        x, y, z = v.co
        if 1.47 < y < 1.596 and 0.351 < z < 0.655 and abs(x) > 0.695:
            t = min(1, (y - 1.47) / 0.08, (z - 0.351) / 0.056,
                    (0.655 - z) / 0.026, (abs(x) - 0.695) / 0.047)
            width = quarter_section(z) - 0.007 * max(0, (y - 1.548) / 0.047)
            v.co.x = math.copysign(abs(x) + t * (width - abs(x)), x)
    shell.update()
    shell.materials.append(paint)
    for f in shell.polygons:
        x, y, z = f.center
        if f.material_index == 0 and (
            (
                abs(x) > 0.64
                and 0.32 < z < 0.9
                and -0.94 < y < 1.5
                and (0.61 < y < 0.88 or not 0.50 < z < 0.585)
            )
            or (-1.963 < y < -0.753 and 0.30 < z < 0.90 and abs(x) > 0.68)
            or (1.36 < y < 2.12 and 0.314 < z < 0.824 and abs(x) > 0.665)
            or (-0.984 < y < -0.75 and 0.457 < z < 0.611 and abs(x) > 0.78)
            or (1.22 < y < 1.842 and 0.458 < z < 0.630 and abs(x) > 0.72)
            or (1.40 < y < 1.9 and 0.664 < z < 0.824 and abs(x) > 0.74)
            or (y < -0.92 and z > 0.69)
            # The whole roof needs the same finish. A texture boundary on
            # the crown breaks the reflection into visible triangles.
            or (-0.29 < y < 1.22 and 1.252 < z < 1.368)
            or (1.07 < y < 1.43 and z > 0.845 and abs(x) > 0.49)
            or (1.36 < y < 1.94 and z > 0.596 and abs(x) > 0.70)
            # Remove the remnants of the scan's painted-in window surround.
            or (-0.951 < y < -0.65 and 0.865 < z < 0.975 and abs(x) > 0.588)
            or (-0.32 < y < -0.173 and 1.236 < z < 1.321 and abs(x) > 0.36)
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
    # Replace the bent aerial above its mounting foot.
    old_mast = [v for v in bm.verts if 0.24 < v.co.x < 0.30 and -0.16 < v.co.y < 0.07 and v.co.z > 1.346]
    bmesh.ops.delete(bm, geom=old_mast, context="VERTS")
    for v in bm.verts:
        x, y, z = v.co
        if 0.23 < x < 0.30 and -0.17 < y < -0.10 and z > 1.32:
            v.co.z = min(z, 1.322 + (y + 0.15) * 0.105)
    pillars = [v for v in bm.verts if abs(v.co.x) > 0.48 and 0.905 < v.co.z < 1.31 and not v.is_boundary]
    for _ in range(6):
        bmesh.ops.smooth_vert(
            bm, verts=pillars, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True
        )
    bm.to_mesh(shell)
    bm.free()
    # The donor has a folded lip below the rear quarter glass. Fair the
    # shoulder after smoothing to keep the edge just under the sail trim.
    for v in shell.vertices:
        x, y, z = v.co
        if 1.055 < y < 1.24 and 0.855 < z < 0.96 and abs(x) > 0.674:
            target = np.interp(z, [0.855, 0.875, 0.89, 0.9, 0.96], [0.769, 0.747, 0.724, 0.719, 0.69])
            blend = min(1, (1.24 - y) / 0.08, (z - 0.855) / 0.025, (0.96 - z) / 0.045)
            v.co.x = math.copysign(abs(x) + blend * (target - abs(x)), x)
    shell.update()
    # A few triangles of the folded scan double back onto the painted face
    # after projection. Remove the inverted layer to avoid coplanar flicker.
    bm = bmesh.new()
    bm.from_mesh(shell)
    bm.normal_update()
    folded = []
    for face in bm.faces:
        x, y, z = face.calc_center_median()
        if 0.642 < abs(x) < 0.705 and -0.70 < y < -0.59 and 0.933 < z < 0.99 and face.normal.x * x < 0.16:
            folded.append(face)
        if 1.091 < y < 1.165 and 0.872 < z < 0.912 and abs(x) > 0.693 and face.normal.x * x < 0:
            folded.append(face)
    bmesh.ops.delete(bm, geom=folded, context="FACES")
    bm.to_mesh(shell)
    bm.free()
    # Recess the folded edge of the scan behind the actual windscreen.
    # Only vertices in the aperture should be adjusted, never the glass.
    screen = objects["Windshield glass"]
    # A vertical ray misses the rolled edge immediately outside the
    # pane. Recess that last strip under the gasket too, so triangles
    # spanning the boundary cannot poke through the rubber or the glass.
    header = sorted(tuple(v.co) for v in screen.data.vertices if v.co.z > 1.214)
    across, fore, height = zip(*header)
    for vertex in shell.vertices:
        x, y, z = vertex.co
        # The folded scuttle rises through the outer skirt of the lower
        # glass corners. Roll the shoulder down before the pane begins.
        if 0.55 < abs(x) < 0.70 and -0.83 < y < -0.63 and 0.89 < z < 1.02:
            weight = min(1, (abs(x) - 0.55) / 0.052, (0.70 - abs(x)) / 0.039,
                         (y + 0.83) / 0.05, (-0.63 - y) / 0.10, (z - 0.89) / 0.018)
            vertex.co.z -= weight * (0.0055 + 0.009 * np.clip((-y - 0.733) / 0.023, 0, 1))
        if 0.69 < abs(x) < 0.75 and -0.80 < y < -0.717 and 0.89 < z < 0.93:
            # Stop the shoulder at the crease below the angled shut line.
            weight = min(1, (abs(x) - 0.69) / 0.027, (y + 0.80) / 0.035, (-0.717 - y) / 0.026)
            vertex.co.z -= weight * max(0, z - 0.893)
        if -0.88 < y < -0.22 and 0.89 < z < 1.325:
            hit, point, _, _ = screen.ray_cast((x, y, 1.5), (0, 0, -1))
            if hit and point.z - 0.009 < z < point.z + 0.03:
                vertex.co.z = point.z - 0.009
            if abs(x) < 0.515 and z > 1.220:
                run = y - np.interp(x, across, fore)
                if -0.045 < run < 0.024:
                    rise = max(0, run - 0.007)
                    limit = np.interp(x, across, height) - 0.009 + min(0, run * 0.68) + 1.6 * rise
                    # Keep the folded sheet's two surfaces distinct.
                    vertex.co.z -= 0.81 * max(0, vertex.co.z - limit)
    shell.update()
    shell.materials.append(rubber)
    for face in shell.polygons:
        x, y, z = face.center
        if -0.85 < y < -0.245 and 0.895 < z < 1.281:
            hit, point, _, _ = screen.ray_cast((x, y, 1.5), (0, 0, -1))
            if hit and abs(z - point.z) < 0.051:
                face.material_index = len(shell.materials) - 1
        if -0.24 < y < 1.017 and 1.225 < z < 1.32 and abs(x) < 0.49 and face.normal.z < -0.36:
            face.material_index = len(shell.materials) - 1
        if -0.276 < y < -0.135 and 1.215 < z < 1.275 and abs(x) < 0.475:
            face.material_index = len(shell.materials) - 1
        # The return faces the cabin even where the rolled paint outside
        # and the folded jamb inside came from a single scanned surface.
        depth = 0.742 - 0.437 * (z - 0.88) - abs(x)
        if -0.716 < y < 1.02 and 0.897 < z < 1.284 and (
            (z > 1.241 and depth > 0.054 and face.normal.z < 0.3)
            or (-0.682 < y < 0.08 and z < 1.249 and y > 1.18 * z - 1.733 and depth > 0.038 and face.normal.x * x < 0.10)
        ):
            face.material_index = len(shell.materials) - 1
        if -0.72 < y < -0.22 and 0.90 < z < 1.246 and 0.435 < abs(x) and depth > 0.065:
            face.material_index = len(shell.materials) - 1
        # Outward faces under the lower windscreen turn belong to the
        # painted A post, even when a triangle spans the inner fold.
        if -0.73 < y < -0.64 and 0.926 < z < 1.01 and abs(x) > 0.625 and face.normal.z > 0.42:
            face.material_index = len(shell.materials) - 2
        if -0.34 < y < -0.26 and 1.204 < z < 1.27 and abs(x) > 0.498 and face.normal.z > 0.20:
            face.material_index = len(shell.materials) - 2
        if -0.285 < y < 1.02 and 1.233 < z < 1.302 and abs(x) > 0.398 and face.normal.z > 0.31:
            face.material_index = len(shell.materials) - 2
        if -0.255 < y < -0.18 and z > 1.279:
            face.material_index = len(shell.materials) - 2
        if -0.21 < y < 0.73 and 1.23 < z < 1.268 and abs(x) < 0.551:
            face.material_index = len(shell.materials) - 1
    wheel_openings(api, shell)
    # Both halves of the scanned quarter meet the new rolled lip. Keep
    # their cut boundaries on one surface after forming the wheel well.
    for v in shell.vertices:
        x, y, z = v.co
        if 0.76 < y < 1.02 and 0.56 < z < 0.74 and abs(x) > 0.77:
            weight = min(1, (y - 0.76) / 0.05, (1.02 - y) / 0.08,
                         (z - 0.56) / 0.045, (0.74 - z) / 0.06)
            target = 0.799 - 0.042 * (z - 0.64)
            v.co.x += weight * (math.copysign(target, x) - x)
    shell.update()
    fit_shoulders(shell)

    def smooth_step(t):
        u = max(0, min(1, t))
        return u * u * (3 - 2 * u)

    def crown_normal(x, y):
        # A shallow transverse arch rolls progressively into the drip rail.
        u = min(1.03, abs(x) / 0.56)
        lateral = 0.155 * u + 0.134 * u**5 + 1.31 * u**17
        rake = np.interp(y, [-0.28, -0.235, -0.2, -0.08, 0.75, 0.98, 1.025, 1.062],
                         [-0.95, -0.46, -0.19, -0.08, 0.06, 0.15, 0.32, 0.83])
        return Vector((math.copysign(lateral, x), rake, 1)).normalized()

    def roof_normal(sign, y, z):
        slope = np.interp(z, [1.26, 1.284, 1.296, 1.312, 1.328], [0.415, 0.56, 0.90, 2.50, 5.5])
        rake = np.interp(y, [-0.29, -0.08, 0.75, 0.99], [-0.65, -0.04, 0.03, 0.49])
        return Vector((sign, rake * slope, slope)).normalized()

    def front_corner_normal(x, y, z, base):
        # The two overlapping skins have different depths at the shoulder.
        # Match their reflections in plan as the A post turns into the roof.
        if -0.39 < y < -0.12 and 1.155 < z < 1.338 and 0.413 < abs(x) < 0.645:
            weight = min(1, (y + 0.39) / 0.066, (-0.12 - y) / 0.067,
                         (z - 1.155) / 0.046, (1.338 - z) / 0.037,
                         (abs(x) - 0.413) / 0.062, (0.645 - abs(x)) / 0.057)
            lateral = np.interp(abs(x), [0.41, 0.47, 0.505, 0.53, 0.55, 0.57, 0.60],
                                [0.14, 0.215, 0.355, 0.67, 1.16, 1.6, 1.78])
            rake = np.interp(y, [-0.35, -0.29, -0.263, -0.233, -0.196, -0.12],
                             [-0.58, -0.66, -0.59, -0.41, -0.19, -0.10])
            target = Vector((math.copysign(lateral, x), rake, 1)).normalized()
            return base.lerp(target, weight).normalized()
        return base

    normals = [n.vector[:] for n in shell.corner_normals]
    for i, loop in enumerate(shell.loops):
        v = shell.vertices[loop.vertex_index]
        if abs(v.co.x) > 0.48 and 0.907 < v.co.z < 1.31:
            x, y, z = v.co
            if abs(x) > 0.68 - 0.415 * (z - 0.9) and abs(v.normal.x) > 0.18:
                normals[i] = Vector((math.copysign(1, x), 0, 0.415)).normalized()[:]
            else:
                normals[i] = v.normal[:]
        x, y, z = v.co
        if (-0.989 < y < -0.755 and 0.45 < z < 0.61 and abs(x) > 0.777) or (
            0.65 < y < 0.83 and 0.50 < z < 0.60 and abs(x) > 0.788
        ):
            normals[i] = (math.copysign(1, x), 0, 0)
        if 1.391 < y < 1.847 and 0.48 < z < 0.612 and abs(x) > 0.768:
            normals[i] = Vector((math.copysign(1, x), 0.04, 0.02)).normalized()[:]
        if -1.395 < y < -0.755 and 0.58 < z < 0.899 and abs(x) > 0.691:
            slope = np.interp(
                z, [0.58, 0.78, 0.815, 0.83, 0.846, 0.89], [0.04, 0.05, 0.11, 0.6, 1.02, 1.10]
            )
            # Preserve the rolled arch lip. The shoulder transitions from a
            # rounder crown at the arch to the straighter pressed door.
            arch = min(1, max(0, (-y - 0.936) / 0.208))
            slope += arch * np.interp(z, [0.62, 0.71, 0.78, 0.825, 0.86], [0, 0.27, 0.47, 0.62, 0.4])
            t = min(
                1, (y + 1.395) / 0.142, max(0, (z - 0.58 - 0.062 * arch)) / 0.046, (abs(x) - 0.691) / 0.028
            )
            target = Vector(
                (math.copysign(1, x), -0.15 * max(0, min(1, (-y - 0.76) / 0.15)) * (1 - 0.78 * arch), slope)
            ).normalized()
            normals[i] = Vector(normals[i]).lerp(target, t).normalized()[:]
        # Fair the dimple above the corner lens into the wing crown.
        if y < -1.79 and 0.63 < abs(x) < 0.76 and 0.68 < z < 0.77:
            weight = min(
                1, (abs(x) - 0.63) / 0.03, (-1.79 - y) / 0.072, (0.77 - z) / 0.035, (z - 0.68) / 0.012
            )
            slope = np.interp(abs(x), [0.63, 0.69, 0.715, 0.74, 0.76], [0.18, 0.29, 0.64, 1.85, 3.6])
            target = Vector((math.copysign(slope, x), -0.64, 1)).normalized()
            normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        # Blend out the scanned seam normals behind the quarter light.
        if abs(x) > 0.636 and 0.70 < z < 0.975 and 0.94 < y < 1.31:
            slope = np.interp(
                z, [0.70, 0.81, 0.831, 0.855, 0.89, 0.93], [0.04, 0.05, 0.52, 1.02, 0.83, 0.44]
            )
            weight = min(1, (1.31 - y) / 0.09, (z - 0.70) / 0.04, (0.975 - z) / 0.035)
            target = Vector((math.copysign(1, x), 0, slope)).normalized()
            normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        # The old painted side strips left a crease in the donor normals.
        # Match the pressed surface above each arch and taper the normal
        # field out before the door cuts and the shoulder break.
        if abs(x) > 0.715 and 0.33 < z < 0.873:
            for axle, _, y0 in api["sport"].AXLES:
                front = axle == "front"
                if abs(y - y0) > 0.595:
                    continue
                crown = 0.721 + 0.166 * (y + 1.92) if front else 0.842
                height = crown - z
                weight = min(
                    1,
                    (0.595 - abs(y - y0)) / 0.105,
                    (height + 0.007) / 0.052,
                    (abs(x) - 0.715) / 0.059,
                    (z - 0.33) / 0.084,
                )
                if weight <= 0:
                    continue
                slope = np.interp(height, [0, 0.026, 0.058, 0.11, 0.19], [1.15, 0.48, 0.19, 0.09, 0.04])
                slope -= np.interp(z, [0.33, 0.42, 0.49, 0.55], [0.38, 0.24, 0.144, 0])
                rake = -0.17 * max(0, slope) + 0.085 * (y - y0) if front else 0.052 * (y - y0)
                target = Vector((math.copysign(1, x), rake, slope)).normalized()
                normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        # Fair the rippled highlights between the cant rail and roof crown.
        if 1.24 < z < 1.345 and abs(x) > 0.38 and -0.295 < y < 1.01:
            weight = min(
                1,
                (abs(x) - 0.38) / 0.08,
                (z - 1.24) / 0.032,
                (1.345 - z) / 0.017,
                (y + 0.295) / 0.10,
                (1.01 - y) / 0.095,
            )
            target = roof_normal(math.copysign(1, x), y, z)
            normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        if 0.877 < z < 1.047 and 0.60 < abs(x) < 0.728 and -0.82 < y < -0.533:
            # Blend the cowl into the raked pillar without the scanned crease.
            falloff = min(
                1,
                (z - 0.877) / 0.018,
                (1.047 - z) / 0.062,
                (abs(x) - 0.60) / 0.025,
                (0.728 - abs(x)) / 0.033,
                (y + 0.82) / 0.038,
                (-0.533 - y) / 0.05,
            )
            slope = np.interp(z, [0.89, 0.914, 0.946, 1.04], [2.3, 1.45, 0.78, 0.51])
            target = Vector((math.copysign(1, x), -0.33, slope)).normalized()
            normals[i] = Vector(normals[i]).lerp(target, falloff).normalized()[:]
        # Measure progress towards the backlight along its rake. Lateral
        # scan noise otherwise bends the reflected strip at each triangle.
        if 0.795 < y < 1.43 and 0.795 < z < 1.335 and abs(x) > 0.45:
            station = y + 1.06 * (z - 1)
            wrap = smooth_step((station - 1.085) / 0.326)
            slope = np.interp(z, [0.795, 0.89, 0.963, 1.08, 1.22, 1.305],
                              [0.24, 0.55, 0.64, 0.49, 0.46, 0.68])
            target = Vector((math.copysign(1 - 0.71 * wrap, x), 0.70 * wrap, slope + 0.39 * wrap))
            reach = max((station - 1.017) / 0.138, (y - 1.09) / 0.103, (z - 1.034) / 0.097)
            weight = smooth_step(min((y - 0.795) / 0.121, (z - 0.795) / 0.088, reach))
            normals[i] = Vector(normals[i]).lerp(target.normalized(), weight).normalized()[:]
        # Match the apron over its full overlap with the lower screen
        # corners. Otherwise the C-post highlight ends at a triangle edge.
        if 1.19 < y < 1.945 and 0.74 < z < 1.10 and abs(x) > 0.539:
            weight = min(
                1,
                (y - 1.19) / 0.155,
                (z - 0.74) / 0.071,
                (1.10 - z) / 0.108,
                (1.945 - y) / 0.045,
                (abs(x) - 0.539) / 0.049,
            )
            weight = weight * weight * (3 - 2 * weight)
            normals[i] = Vector(normals[i]).lerp(wing_normal(x, y), weight).normalized()[:]
        # Match the cross-car crown and the front and rear rolled edges
        # with one continuous field across the scanned triangle splits.
        if -0.32 < y < 1.12 and 1.235 < z < 1.37 and abs(x) < 0.585:
            weight = min(1, (z - 1.235) / 0.038, (0.585 - abs(x)) / 0.044,
                         (y + 0.32) / 0.041, (1.12 - y) / 0.065)
            target = crown_normal(x, y)
            normals[i] = Vector(normals[i]).lerp(target, smooth_step(weight)).normalized()[:]
        if -0.64 < y < -0.30 and 0.975 < z < 1.218 and abs(x) > 0.5:
            weight = min(1, (z - 0.975) / 0.054, (1.218 - z) / 0.057, (y + 0.64) / 0.07, (-0.3 - y) / 0.07)
            target = Vector((math.copysign(1, x), -0.27, 0.64)).normalized()
            normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        if abs(x) <= 0.625 and y < -1.87 and 0.698 < z < 0.712:
            normals[i] = Vector((0.17 * x, -0.86, 1)).normalized()[:]
        # The wing shoulder follows the curved bonnet line, with a
        # progressively tighter roll as it approaches the headlamp.
        if -1.933 < y < -0.825 and 0.548 < z < 0.885 and abs(x) > 0.603:
            crown = np.interp(y, [-1.93, -1.85, -1.75, -1.65, -1.46, -1.30, -1.10, -0.96, -0.81],
                              [0.698, 0.728, 0.755, 0.776, 0.811, 0.833, 0.864, 0.879, 0.896])
            delta = crown - z
            shoulder = np.interp(delta, [-0.005, 0.004, 0.018, 0.039, 0.068, 0.115, 0.190],
                                 [4.9, 3.2, 1.4, 0.72, 0.42, 0.19, 0.10])
            roll = np.interp(abs(x), [0.61, 0.687, 0.729, 0.76, 0.79], [12, 3.1, 1.2, 0.48, 0.06])
            slope = min(shoulder * 1.35, max(roll, shoulder * 0.8))
            rake = np.interp(y, [-1.93, -1.79, -1.43, -1.1], [0.38, 0.265, 0.155, 0.124])
            target = Vector((math.copysign(1, x), -rake * (slope + 0.32), slope)).normalized()
            w = min(1, (y + 1.933) / 0.033, (-0.825 - y) / 0.205, (z - 0.548) / 0.08,
                    (abs(x) - 0.603) / 0.018)
            normals[i] = Vector(normals[i]).lerp(target, w).normalized()[:]
        if 1.415 < y < 2.09 and 0.315 < z < 0.658 and abs(x) > 0.685:
            t = min(1, (y - 1.415) / 0.08, (2.09 - y) / 0.062, (z - 0.315) / 0.048,
                    (0.658 - z) / 0.021, (abs(x) - 0.685) / 0.036)
            target = quarter_normal(x, y, z)
            normals[i] = Vector(normals[i]).lerp(target, t).normalized()[:]
        normals[i] = front_corner_normal(x, y, z, Vector(normals[i]))[:]
    shell.normals_split_custom_set(normals)
    bpy.context.view_layer.update()
    # Follow the actual curvature of the left quarter instead of floating a
    # flat disc off the paint. The narrow dark gap outlines the filler door.
    ring = []
    for i in range(48):
        a = i * math.tau / 48
        for radius in (0.066, 0.0695):
            y, z = 1.344 + radius * math.cos(a), 0.796 + radius * math.sin(a)
            hit, point, _, _ = panels["Shell"].ray_cast((1, y, z), (-1, 0, 0))
            assert hit and point.x > 0.72
            ring.append((point.x + 0.0014, y, z))
    mesh(
        "Fuel door reveal", ring, [(i, i + 1, (i + 3) % 96, (i + 2) % 96) for i in range(0, 96, 2)], rubber
    )
    panels["Bonnet"].data.materials[0] = paint
    hood = pivot("BonnetHinge", (0, -0.947, 0.9), "X", -48)
    boot = pivot("BootHinge", (0, 1.425, 0.991), "X", 56)
    # Connect the folded lips to the actual crown instead of leaving a thin floating skin.
    skin = panels["Bonnet"]
    for v in skin.data.vertices:
        x, y, _ = v.co
        v.co.x -= math.copysign(0.0042 * max(0, (abs(x) - 0.55) / 0.063), x)
        v.co.y -= 0.0036 * max(0, (y + 0.99) / 0.043)
        v.co.z += 0.0015
    # Blend the old washer dimples into the bonnet crown.
    for v in skin.data.vertices:
        x, y, z = v.co
        if abs(abs(x) - 0.316) < 0.05 and -1.083 < y < -0.966 and z > 0.864:
            weight = min(1, (0.05 - abs(abs(x) - 0.316)) / 0.024, (y + 1.083) / 0.028, (-0.966 - y) / 0.03)
            v.co.z += (0.891 + 0.092 * (y + 1.02) - 0.036 * (abs(x) - 0.316) - z) * weight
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
    bonnet_channels(mesh, skin, rubber)
    attach(skin, hood)
    for m in panels["Bonnet"].data.materials:
        m.use_backface_culling = False
    objects.remove(objects["tripo_part_17"], do_unlink=True)
    rear_pressings(mesh, paint, rubber)
    attach(boot_skin(mesh, paint), boot)

    # Remove the inverted layer in the two washer recesses.
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bm.normal_update()
    folded = []
    for f in bm.faces:
        x, y, z = f.calc_center_median()
        if f.normal.z < 0 and abs(abs(x) - 0.316) < 0.03 and -1.065 < y < -0.984 and z > 0.868:
            folded.append(f)
    bmesh.ops.delete(bm, geom=folded, context="FACES")
    bm.to_mesh(skin.data)
    bm.free()
    paint_normals = [n.vector[:] for n in skin.data.corner_normals]
    for i, loop in enumerate(skin.data.loops):
        x, y, z = skin.data.vertices[loop.vertex_index].co

        if y < -0.946 and z > 0.70:
            slope = np.interp(y, [-1.931, -1.895, -1.81, -1.67, -1.4, -1.1, -0.945],
                              [0.74, 0.45, 0.30, 0.21, 0.14, 0.11, 0.10])
            roll = np.interp(abs(x), [0, 0.33, 0.462, 0.6], [0, 0.037, 0.061, 0.028])
            paint_normals[i] = Vector((math.copysign(roll, x), -slope, 1)).normalized()[:]
    skin.data.normals_split_custom_set(paint_normals)
    for obj in list(objects):
        if obj.name.startswith("Washer jet"):
            # Both nozzle feet seat on the refinished pressing.
            obj.location.z += 0.006
        if obj.name.startswith(("Bonnet swage", "Washer jet")):
            attach(obj, hood)
        if obj.name in ("Manufacturer", "Model", "Boot latch", "Boot key slot") or obj.name.startswith(
            "Lock barrel"
        ):
            attach(obj, boot)
    grouped(boot, box, "Boot return", 0, 1.986, 0.875, 1.095, 0.038, 0.096, paint, 0.006)
    for name, y, z, w in [("Radiator support", -1.79, 0.613, 1.16), ("Firewall", -0.98, 0.727, 1.24)]:
        box(name, 0, y, z, w, 0.062, 0.095, rubber, 0.012)
    for s in [-1, 1]:
        box("Headlamp backing", s * 0.624, -1.873, 0.664, 0.093, 0.012, 0.044, api["pearlescent"], 0.003)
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
    # The fixed outer lip and lining share the same three-dimensional
    # seam around the A post. Two independent sweeps cross at the bend.
    front_seam = [
        (0.573, -0.296, 1.224), (0.570, -0.282, 1.237),
        (0.565, -0.258, 1.257), (0.5625, -0.237, 1.2695),
    ]

    def join_front_seam(rows, sign, start, column):
        bend = slice(start, start + len(front_seam))
        for row, (x, y, z) in zip(rows[bend], front_seam, strict=True):
            row[column] = (sign * x, y, z)
        rows[bend] = api["round_stations"](rows[bend], front_seam)

    channel = material("Recessed door weatherstrip", (0.003, 0.004, 0.005), 0.86)
    channel.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = 0.045
    soft = material("Upholstery inserts", (0.142, 0.15, 0.16), 0.92)
    def rubbing_strip(s, name, start, end, width, parent=None):
        # Each end follows the door cut independently at every height.
        # The lower bright edge is recessed into the dark extrusion.
        section = [(0.683, -0.012), (0.683, 0.006), (0.685, 0.010),
                   (0.688, 0.010), (0.690, 0.011), (0.710, 0.011),
                   (0.714, 0.007), (0.714, -0.012)]
        n = len(section)
        points = []
        faces = []
        for i in range(9):
            for j, (z, depth) in enumerate(section):
                y = start(z) + (end(z) - start(z)) * i / 8
                points.append((s * (width(y) + depth), y, z))
                if i:
                    a = (i - 1) * n + j
                    b = (i - 1) * n + (j + 1) % n
                    faces.append((a, a + n, b + n, b)[::s])
        faces.extend([tuple(range(n))[::s], tuple(range(8 * n, 9 * n))[::-s]])
        part = mesh(name, points, faces, rubber)
        part.data.materials.append(alloy)
        for f in part.data.polygons:
            f.material_index = int(f.index < 8 * n and f.index % n == 2)
        if parent:
            attach(part, parent)

    for s, side in [(1, "Left"), (-1, "Right")]:
        rubbing_strip(s, "Wing moulding", lambda z: -0.951, lambda z: -0.760,
                      lambda y: 0.801 + (y + 0.76) * 0.054)
        rubbing_strip(s, "Quarter moulding", lambda z: trailing_edge(z) + 0.006, lambda z: 1.787,
                      lambda y: np.interp(y, [0.93, 1.14, 1.35, 1.787], [0.801, 0.802, 0.797, 0.784]))
        # Raised 1.5 S plaque on the forward wing, following its taper.
        frame = box("Wing badge bezel", s * 0.795, -0.851, 0.752, 0.012, 0.142, 0.054, alloy, 0.002)
        tilt(frame, "Z", -s * 0.065)
        plaque = box("Wing badge", s * 0.796, -0.851, 0.752, 0.013, 0.137, 0.049, black, 0.002)
        tilt(plaque, "Z", -s * 0.065)
        script = api["label"]("Wing lettering", "1.5 S", s * 0.804, -0.851, 0.752, 0.045, alloy)
        script.rotation_euler.z = s * (math.pi / 2 - 0.065)
        script.data.shear = 0.07
        # Door seal, glass, handle and mirror travel with their respective leaf.
        for rear in [False, True]:
            key = ("Rear" if rear else "Front") + side
            y0 = 0.155 if rear else -0.756
            y1 = 1.089 if rear else 0.131
            leaf = pivot(key + "Hinge", (s * 0.823, y0, 0.59), "Z", -s * (54 if rear else 62))
            # The donor has a second baked seam and uneven handle recesses. Loft a clean
            # pressed panel between the sill and belt, with an inner return at each jamb.
            if not rear:
                objects.remove(panels[key], do_unlink=True)
            points = []
            for z, x in profile:
                end = trailing_edge(z) - 0.005 if rear else 0.15275
                for y in (y0 + (0.00325 if rear else 0.004), end):
                    points.extend([(s * x, y, z), (s * (x - 0.046), y - (0.016 if y == end else 0), z)])
            # A recessed return follows the whole rear cut and the narrow shut
            # line between the two doors, including the shoulder above the arch.
            jamb = []
            for z, x in profile:
                if rear:
                    cut = trailing_edge(z)
                    jamb.extend(
                        [
                            (s * (x - d), cut + y, z)
                            for d, y in [(0.003, -0.004), (0.003, 0.002), (x - 0.66, 0.012)]
                        ]
                    )
                else:
                    jamb.extend([(s * (x - 0.009), y, z) for y in (0.1523, 0.1555, 0.158)])
            quads = [
                (i + j, i + j + 1, i + j + 4, i + j + 3)
                for i in range(0, len(jamb) - 3, 3)
                for j in range(2)
            ]
            backing = mesh(
                "Rear jamb backing" if rear else "Jamb backing",
                jamb,
                quads if s > 0 else [f[::-1] for f in quads],
                rubber if rear else channel,
            )
            if rear:
                backing.data.materials.append(paint)
                for f in backing.data.polygons:
                    f.material_index = int(f.index % 2 and f.center.z < 0.826)
                    f.use_smooth = True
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
            faces.append((0, 1, 3, 2))
            if rear:
                faces.append((n - 4, n - 2, n - 1, n - 3))
            else:
                # Stop the vinyl under the mirror shoe. The forward
                # part of the folded door top is visible exterior paint.
                points.extend([(s * x, -0.589, z), (s * (x - 0.046), -0.589, z)])
                faces[-5] = (*faces[-5][:3], n, n - 4)
                faces[-2] = (*faces[-2][:2], n + 1, n - 1, n - 5)
                faces.extend([(n - 4, n, n + 1, n - 3), (n, n - 2, n - 1, n + 1)])
            obj = grouped(leaf, mesh, key, points, [f if s > 0 else f[::-1] for f in faces], paint)
            # The inner flange rolls into the upholstered door card.
            obj.data.materials.append(vinyl)
            obj.data.materials.append(channel)
            for f in obj.data.polygons:
                if f.index == len(faces) - 1 or (f.index % 4 == 3 and f.index < n - 4):
                    f.material_index = 1
                elif rear and f.index % 4 == 1:
                    f.material_index = 2 if f.index < n - 4 else 1
                if f.index % 4 == 0 and f.index < len(faces) - 2:
                    f.use_smooth = True
            for e in obj.data.edges:
                a, b = e.vertices
                if a % 2 == 0 and b % 2 == 0 and abs(a - b) == 4:
                    e.use_edge_sharp = True
            rubbing_strip(s, "Door protection", lambda z: y0 + 0.008,
                          lambda z: trailing_edge(z) - 0.010 if rear else 0.148, lambda y: 0.801, leaf)
            # Cap the painted belt at the base of each pane and continue
            # it across the foot of the pillar, stopping at the shut line.
            start, end = (0.159, 1.040) if rear else (-0.591, 0.152)
            # Rounded outer edge on the waist strip, with a thin wiping
            # lip at the glass and a buried flange in the door top.
            section = [
                (0.878, 0.009),
                (0.878, -0.005),
                (0.879, -0.007),
                (0.881, -0.0075),
                (0.889, -0.0075),
                (0.8905, -0.0065),
                (0.891, -0.004),
                (0.893, -0.0025),
                (0.894, 0.0005),
                (0.889, 0.008),
            ]
            n = len(section)
            # Turn each end back into the door instead of a square cut.
            pts = []
            stops = [
                (start, 0.003),
                (start + 0.001, 0.001),
                (start + 0.003, 0),
                (end - 0.003, 0),
                (end - 0.001, 0.001),
                (end, 0.003),
            ]
            for y, tuck in stops:
                for z, d in section:
                    pts.append(api["side_point"](s, y, z, d + tuck))
            quads = []
            for i in range(len(pts) - n):
                j = i + 1 if i % n != n - 1 else i + 1 - n
                quads.append((i, j, j + n, i + n))
            quads.extend([tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))])
            scraper = grouped(
                leaf,
                mesh,
                "Window scraper " + key,
                pts,
                quads if s < 0 else [q[::-1] for q in quads],
                rubber,
            )
            scraper.data.materials.append(api["chrome"])
            for f in scraper.data.polygons:
                if f.index < len(quads) - 2 and f.index % n == 5:
                    f.material_index = 1
                f.use_smooth = f.index < len(quads) - 2 and 1 <= f.index % n <= 7
            # Rounded cap between the glass scraper and the cabin.
            section = [(0.733, 0.886), (0.726, 0.889), (0.721, 0.890), (0.694, 0.890),
                       (0.687, 0.888), (0.681, 0.884), (0.678, 0.875), (0.677, 0.846)]
            stops = (0.161, 1.019) if rear else (-0.592, 0.133)
            rows = [[(s * x, y, z) for x, z in section] for y in stops]
            attach(pressing(mesh, "Inner sill " + key, rows, vinyl, s < 0), leaf)
            window = side + (" rear" if rear else " front") + " door window "
            seal = objects[window + "seal"]
            if rear:
                attach(objects["Quarter light " + side], leaf)
            frame = attach(objects[window + "seal frame"], leaf)
            frame.data.materials[1] = channel
            attach(seal, leaf)
            attach(objects[window + "glass"], leaf)
            objects.remove(objects["Door handle " + str((1 if s == 1 else 3) + int(rear))], do_unlink=True)
            # The lever sits above a finger recess with a narrow bright sill.
            y = 0.908 if rear else 0.009
            grouped(leaf, box, "Handle pocket", s * 0.797, y, 0.776, 0.016, 0.150, 0.060, black, 0.005)
            grouped(leaf, box, "Lift handle", s * 0.808, y, 0.789, 0.018, 0.139, 0.026, rubber, 0.004)
            grouped(leaf, box, "Handle lip", s * 0.814, y, 0.778, 0.006, 0.131, 0.006, alloy, 0.001)
            grouped(leaf, box, "Handle lower edge", s * 0.805, y, 0.749, 0.006, 0.144, 0.005, paint, 0.001)
            grouped(leaf, box, "Handle recess", s * 0.805, y, 0.761, 0.005, 0.134, 0.019, rubber, 0.0018)
            if not rear:
                lock_z = 0.730
                for radius, x, mat in [(0.011, 0.800, rubber), (0.009, 0.804, api["chrome"])]:
                    bpy.ops.mesh.primitive_cylinder_add(
                        vertices=24,
                        radius=radius,
                        depth=0.006,
                        location=(s * x, y + 0.051, lock_z),
                        rotation=(0, math.pi / 2, 0),
                    )
                    lock = bpy.context.object
                    lock.name = "Door lock"
                    lock.data.uv_layers.remove(lock.data.uv_layers.active)
                    lock.data.materials.append(mat)
                    attach(lock, leaf)
                grouped(leaf, box, "Key slot", s * 0.807, y + 0.051, lock_z, 0.002, 0.002, 0.011, black)
            if not rear:
                for obj in list(objects):
                    if (
                        obj.name.startswith("Mirror ")
                        and obj.parent is None
                        and obj.type == "MESH"
                        and obj.data.vertices[0].co.x * s > 0
                    ):
                        attach(obj, leaf)

            def card(name, x, depth, outline, mat, s=s, leaf=leaf):
                # Tangent corners on the cloth insert, with straight edges retained.
                padded = np.asarray([outline[-1], *outline, outline[0]])
                outline = api["round_stations"](padded, padded)[1:-1]
                n = len(outline)
                points = [(s * (x + d), y, z) for d in [0, depth] for y, z in outline]
                faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
                faces.extend((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n))
                panel = grouped(leaf, mesh, name, points, [f if s == 1 else f[::-1] for f in faces], mat)
                # Resolve the concave caps before the exporter computes cloth tangents.
                panel.modifiers.new("Insert caps", "TRIANGULATE").min_vertices = 5
                return panel

            # Roll the door lining back onto the pressing at each height.
            # The arch, inner panel and closing seal share the same cut line.
            rows, seal_path = [], []
            levels = {0.343, 0.351, 0.363, 0.840, 0.853, 0.861}
            levels.update(h for h, _ in profile if 0.363 < h < 0.840)
            for z in sorted(levels):
                roll = max(0.363 - z, z - 0.840, 0)
                leading = y0 + 0.022 + roll
                trailing = (trailing_edge(z) - 0.044 if rear else 0.116) - roll
                depth = np.interp(z, heights, widths) - 0.044
                run = [
                    (0.654, leading + 0.012), (0.654, trailing - 0.012),
                    (0.655, trailing - 0.005), (0.659, trailing),
                    (0.668, trailing + 0.004), (0.679, trailing + 0.005),
                    (0.694, trailing + 0.008), (depth, trailing + 0.013),
                    (depth, leading - 0.009), (0.680, leading - 0.007),
                    (0.665, leading - 0.005), (0.657, leading),
                    (0.655, leading + 0.005),
                ]
                rows.append([(s * (x + max(roll - 0.010, 0) * 0.8), y, z) for x, y in run])
                # Tuck the bulb into the rolled edge for clearance as
                # the rear door swings past the wheelhouse.
                seal_path.append([(s * 0.667, leading - 0.005, z),
                                  (s * 0.660, trailing - 0.001, z)])
            count = len(rows[0])
            points = [p for row in rows for p in row]
            faces = [(j, j + count, k + count, k)
                     for i in range(0, len(points) - count, count)
                     for j in range(i, i + count) for k in [i + (j - i + 1) % count]]
            faces.extend([tuple(range(count)), tuple(reversed(range(len(points) - count, len(points))))])
            lining = grouped(leaf, mesh, "Inner door " + key, points,
                             faces if s > 0 else [q[::-1] for q in faces], vinyl)
            for poly in lining.data.polygons:
                poly.use_smooth = poly.index < len(faces) - 2 and poly.index % count not in (0, 7)
            loop = [p[0] for p in seal_path] + [p[1] for p in reversed(seal_path)]
            seal = tube("Door perimeter " + key, loop, 0.0045, rubber, leaf, True)
            seal.data.bevel_resolution = 2

            # A recessed keeper and two retaining screws on the trailing land.
            z = 0.777 if rear else 0.704
            land = trailing_edge(z) - 0.033 if rear else 0.127
            grouped(leaf, box, "Latch plate " + key, s * 0.717, land, z,
                    0.052, 0.013, 0.075, rubber, 0.005)
            grouped(leaf, box, "Latch throat " + key, s * 0.710, land + 0.006, z,
                    0.039, 0.005, 0.023, black, 0.002)
            for offset in (-0.024, 0.024):
                grouped(leaf, box, "Latch screw", s * 0.724, land + 0.006, z + offset,
                        0.008, 0.004, 0.008, alloy, 0.0015)


            mid = (y0 + y1) / 2
            card(
                "Door insert",
                0.64,
                0.016,
                [
                    (y0 + 0.069, 0.535),
                    (y1 - (0.520 if rear else 0.074), 0.535),
                    *([(0.648, 0.626), (0.756, 0.705), (0.946, 0.778)] if rear else []),
                    (y1 - (0.132 if rear else 0.078), 0.795),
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
            crank_y = mid if rear else mid + 0.027
            for name, path, radius in [
                ("Crank boss", [(0.645, 0.206, 0.659), (0.626, 0.206, 0.659)], 0.024),
                ("Window crank", [(0.635, 0.206, 0.659), (0.610, 0.206, 0.659),
                                  (0.603, 0.202, 0.653), (0.600, 0.178, 0.601),
                                  (0.597, 0.177, 0.597), (0.577, 0.177, 0.597)], 0.010),
                ("Crank grip", [(0.588, 0.177, 0.597), (0.567, 0.177, 0.597)], 0.015),
            ]:
                stem = tube(name, [(s * x, crank_y - d, z) for x, d, z in path], radius, rubber, leaf)
                stem.data.bevel_resolution = 3
                stem.data.use_fill_caps = True
            for z in [0.441, 0.739]:
                grouped(
                    leaf, box, "Hinge barrel", s * 0.704, y0 + 0.053, z, 0.051, 0.039, 0.066, paint, 0.005
                )
        # Recess solid pillar linings behind the movable glass. Each has an
        # inner return to the shell, including the base of the quarter light.
        api["side_panel"](
            "B pillar trim", s,
            [(0.122, 0.891), (0.196, 0.891), (0.272, 1.264), (0.197, 1.264)],
            0.012, 0.069, rubber,
        )
        # A single rolled lining runs from behind the mirror plinth up
        # the windscreen rake and around the bend into the headlining.
        path = [
            (-0.61, 0.95), (-0.579, 0.972),
            (-0.365, 1.15), (-0.289, 1.215), (-0.275, 1.227), (-0.252, 1.243),
            (-0.233, 1.253), (-0.204, 1.261), (-0.169, 1.265),
            (-0.105, 1.266), (0.18, 1.266), (0.74, 1.266), (0.774, 1.263),
        ]
        rows = []
        for i, (y, z) in enumerate(path):
            dy, dz = np.subtract(path[min(i + 1, len(path) - 1)], path[max(0, i - 1)])
            length = math.hypot(dy, dz)
            dy, dz = dy / length, dz / length
            rows.append([api["side_point"](s, y + dz * offset, z - dy * offset, depth)
                         for offset, depth in [(-0.011, 0.019), (0.002, 0.017), (0.007, 0.022),
                                               (0.013, 0.049), (0.014, 0.066), (0.013, 0.074),
                                               (0.010, 0.081), (0.004, 0.093), (-0.009, 0.107)]])
        # Roll the outer lip inboard just before it meets the roof seam.
        for i in (1, 2):
            for j in (0, 1):
                x, y, z = rows[i][j]
                rows[i][j] = (x - s * 0.005, y, z)
        join_front_seam(rows, s, start=3, column=0)
        # The outer fold belongs to the seal channel. Upholstery starts
        # behind the turn where it faces into the cabin.
        for row in rows:
            for j in (0, 1, 2):
                x, y, z = row[j]
                row[j] = (x, y, z - 0.016 * np.clip((y + 0.371) / 0.05, 0, 1)
                          * np.clip((-y - 0.207) / 0.037, 0, 1))
        rail = pressing(mesh, "Cant rail", rows, vinyl, s > 0)
        rail.data.materials.append(channel)
        for face in rail.data.polygons:
            face.material_index = int(face.index % 8 < 2)
        # Tuck the inner edge of the headlining into the channel above
        # the door. Keep the front corner behind the glass.
        rows = []
        for y, lift in [(-0.241, -0.013), (-0.221, -0.005), (-0.202, 0),
                        (-0.155, -0.004), (0.19, 0.004), (0.72, 0.003), (0.795, -0.001)]:
            rows.append([(s * x, y, z + lift) for x, z in [
                (0.551, 1.254), (0.522, 1.247), (0.489, 1.243), (0.461, 1.244),
                (0.433, 1.245), (0.398, 1.241), (0.365, 1.243), (0.311, 1.257), (0.265, 1.272),
            ]])
        pressing(mesh, "Header lining", rows, vinyl, s > 0)
        api["side_panel"](
            "Quarter return",
            s,
            [(1.062, 0.891), (1.119, 0.896), (0.862, 1.253), (0.793, 1.253)],
            0.044,
            0.122,
            vinyl,
        )
        tube(
            "Pillar seal",
            [(s * 0.626, 0.137, 0.806), (s * 0.610, 0.155, 0.954), (s * 0.531, 0.217, 1.226)],
            0.018,
            vinyl,
        )
        box("B pillar post", s * 0.650, 0.143, 0.616, 0.068, 0.016, 0.572, rubber, 0.006)
        box("B pillar lower trim", s * 0.626, 0.143, 0.618, 0.030, 0.068, 0.563, vinyl, 0.010)
        # Recess the front shut line so the pressed edge has a dark return.
        points = [
            (s * (x - d), y, z)
            for z, x in profile
            for d, y in [(0.001, -0.757), (0.001, -0.753), (0.060 if z < 0.875 else 0.040, -0.753 if z < 0.875 else -0.760)]
        ]
        faces = [(i, i + 1, i + 4, i + 3) for i in range(len(points) - 3) if i % 3 != 2]
        shut = mesh("Front shut line", points, faces if s > 0 else [f[::-1] for f in faces], rubber)
        shut.data.materials.append(paint)
        for face in shut.data.polygons:
            face.material_index = face.index % 2
        # Return the wing into the A post. The dark hem follows the outer
        # edge up from the vertical door cut to the mirror mounting pad.
        rows = []
        for y, x, z in [
            (-0.757, 0.734, 0.894), (-0.755, 0.733, 0.897),
            (-0.753, 0.731, 0.899),
            (-0.750, 0.730, 0.903), (-0.746, 0.728, 0.905),
            (-0.736, 0.727, 0.907), (-0.716, 0.725, 0.910),
            (-0.691, 0.722, 0.914), (-0.672, 0.721, 0.920),
            (-0.657, 0.719, 0.925), (-0.645, 0.716, 0.931), (-0.642, 0.714, 0.934),
        ]:
            rows.append([(s * (x - d), y, max(0.8906, z - drop)) for d, drop in [
                (0.061, -0.001), (0.024, -0.001), (0.008, 0.001),
                (0.0048, 0.0025), (0.003, 0.006), (0.0035, 0.008),
                (0.006, 0.013), (0.048, 0.026), (0.072, 0.029),
            ]])
        rows = api["round_stations"](rows, [row[3] for row in rows])
        foot = pressing(mesh, "Wing post fold", rows, paint, s > 0)
        foot.data.materials.append(channel)
        for face in foot.data.polygons:
            face.material_index = int(face.index % 8 == 3)
        # Close the underside of the post with a rolled flange just
        # above the door top. Turn down only forward of the hinge cut.
        rows = []
        for y, x, z in [
            (-0.759, 0.725, 0.878), (-0.756, 0.725, 0.889),
            (-0.752, 0.725, 0.891), (-0.737, 0.729, 0.891),
            (-0.704, 0.731, 0.891), (-0.668, 0.728, 0.891),
            (-0.646, 0.727, 0.891), (-0.626, 0.721, 0.891),
            (-0.596, 0.718, 0.891), (-0.580, 0.714, 0.893),
        ]:
            rows.append([(s * (x - inset), y, z + rise) for inset, rise in [
                (0.064, 0), (0.009, 0), (0.004, 0.0006),
                (0.002, 0.002), (0.003, 0.004), (0.011, 0.007),
            ]])
        rows = api["round_stations"](rows, [row[3] for row in rows])
        pressing(mesh, "Pillar flange", rows, paint, s < 0)
        # Roll the outer wing back to the donor above the wheel. The
        # vertical return inside the gap must not double as exterior paint.
        lip = []
        for z, x in profile:
            if z < 0.78:
                continue
            for t in np.linspace(0, 1, 9):
                depth = (0.049 + max(0, z - 0.818) * 0.46) * t ** (4 if z < 0.87 else 2)
                lip.append((s * (x + 0.0006 - depth), -0.756 - 0.074 * t, z))
        quads = [(a, a + 9, a + 10, a + 1) for a in range(len(lip) - 9) if a % 9 != 8]
        wing = mesh("Wing shoulder", lip, quads if s > 0 else [q[::-1] for q in quads], paint)
        wing.data.shade_smooth()
        wing.data.normals_split_custom_set_from_vertices(
            [
                Vector(
                    (
                        s,
                        -0.16 * min(1, (-y - 0.756) / 0.08),
                        np.interp(z, [0.78, 0.819, 0.831, 0.846, 0.89], [0.05, 0.12, 0.6, 1.02, 1.1]),
                    )
                ).normalized()
                for _, y, z in lip
            ]
        )
        # Close the narrow ledge under the fixed A pillar above the shut line.
        cap = lip[-9:] + [(s * 0.628, -0.830, 0.888), (s * 0.647, -0.756, 0.890)]
        mesh("Wing top return", cap, [tuple(range(len(cap)))[::-s]], paint)
        box("Front jamb", s * 0.668, -0.777, 0.607, 0.105, 0.027, 0.555, paint, 0.006)
        box("Rocker step", s * 0.668, -0.031, 0.293, 0.126, 1.391, 0.044, vinyl, 0.007)
        # Seat the inner weatherstrip along the return all the way to the C pillar.
        rail = [
            (s * x, trailing_edge(z) + y, z)
            for z, _ in profile
            for x, y in [(0.657, 0.011), (0.676, 0.007), (0.685, 0.012)]
        ]
        mesh(
            "Wheelhouse seal",
            rail,
            [
                (i + j, i + j + 1, i + j + 4, i + j + 3)
                for i in range(0, len(rail) - 3, 3)
                for j in range(2)
            ],
            rubber,
        )
        # Wrap the pillar continuously behind the mirror shoe. The
        # plinth and mirror pivot move with the door in front of this fold.
        points = []
        for z, y in [(0.891, -0.697), (0.913, -0.678), (0.964, -0.613), (1.020, -0.548), (1.082, -0.475)]:
            for dy, inset in [
                (0.052, 0.081),
                (0.026, 0.041),
                (0, 0.036),
                (-0.018, 0.041),
                (-0.044, 0.064),
                (-0.050, 0.072),
            ]:
                # A wider painted return at the shoe prevents an oblique
                # sight line through to the back of the windscreen seal.
                if dy < -0.03 and 0.913 < z < 1.020:
                    inset -= 0.019
                points.append(api["side_point"](s, y + dy, z, inset))
        faces = [(i, i + 6, i + 7, i + 1) for i in range(len(points) - 6) if i % 6 != 5]
        pillar = mesh("Front pillar return", points, faces if s > 0 else [q[::-1] for q in faces], paint)
        pillar.data.materials.append(rubber)
        for f in pillar.data.polygons:
            f.material_index = int(f.index % 5 < 2 or (f.index % 5 == 4 and f.center.z > 1.01))
            f.use_smooth = not f.material_index
        # Roll the fixed jamb into the cant rail. Its outer face follows
        # the moving frame, with a continuous recessed land behind the gap.
        rows = []
        for z in [0.891, 0.894, 0.901, 0.914, 0.925, 0.932, 0.948, 0.959, 0.964, 0.976,
                  0.989, 1.005, 1.044, 1.1, 1.16, 1.19, 1.201, 1.21, 1.22, 1.232, 1.244, 1.255, 1.263, 1.270]:
            y = -0.663 + (z - 0.924) * 0.386 / 0.324
            turn = np.clip((z - 1.179) / 0.037, 0, 1)
            gap = 0.0084
            seal_edge = 0.0055 + 0.0055 * np.clip((z - 0.914) / 0.018, 0, 1)
            rows.append([api["side_point"](s, y + dy, z - turn * min(0.024, d * 2.0),
                                           gap + d + turn * min(d, 0.012))
                         for dy, d in [
                (0.049, 0.034), (0.033, 0.004), (0.024, 0.0004),
                (seal_edge, 0), (0.005, 0.0005), (0.001, 0.003),
                (-0.004, 0.008), (-0.009, 0.016), (-0.012, 0.027),
            ]])
        # At the bend the outer edge continues to follow the moving
        # frame. Roll the inside of the pressing under the roof flange.
        for row in rows:
            for j, (x, y, z) in enumerate(row):
                if j >= 3:
                    roll = np.clip((y + 0.298) / 0.065, 0, 1)
                    z -= 0.008 * roll ** 2
                    x -= s * 0.0021 * np.clip((y + 0.259) / 0.019, 0, 1)
                row[j] = (x, y, z)
        jamb = pressing(mesh, "Front pillar rebate", rows, paint, s < 0)
        jamb.data.materials.append(channel)
        for face in jamb.data.polygons:
            # Carry the seal around the foot until it meets the wing cut.
            face.material_index = int(face.index % 8 < 3 and face.center.z > 0.914)
        # A painted gusset continues the fixed pillar to the scuttle.
        # A single black pad remains on the moving door under the mirror.
        rows = []
        for z, start, end in [
            (0.8905, -0.728, -0.604), (0.893, -0.728, -0.587),
            (0.896, -0.728, -0.579), (0.900, -0.726, -0.571),
            (0.906, -0.722, -0.566), (0.924, -0.686, -0.566),
            (0.945, -0.659, -0.566), (0.958, -0.635, -0.568),
            (0.972, -0.614, -0.562), (0.990, -0.587, -0.565),
        ]:
            rows.append([api["side_point"](s, y, z, inset) for y, inset in [
                (end, 0.071), (end, 0.025), (start + 0.028, 0.017),
                (start + 0.019, 0.016), (start + 0.013, 0.017),
                (start + 0.008, 0.020), (start + 0.002, 0.028),
                (start, 0.042), (start, 0.063), (end, 0.071),
            ]])
        plinth = pressing(mesh, "Mirror plinth lining", rows, paint, s < 0)
        plinth.data.materials.append(channel)
        for face in plinth.data.polygons:
            face.material_index = int(face.index % 9 in (0, 8))
        mesh("Pillar foot", rows[0][:-1], [tuple(range(8))[::s]], paint)
        # Sweep the upholstered edge under the screen. The narrow lower
        # section overlaps the dashboard and the upper end enters the header.
        rows = []
        for z, x, y in [
            (0.868, 0.576, -0.677), (0.889, 0.581, -0.673),
            (0.916, 0.595, -0.653), (0.944, 0.599, -0.629),
            (0.991, 0.579, -0.568), (1.112, 0.529, -0.418),
            (1.189, 0.496, -0.316), (1.219, 0.481, -0.274),
            (1.238, 0.469, -0.243), (1.255, 0.457, -0.218),
        ]:
            # Bring the inner lip ahead of the folded sheet under the glass.
            lead = 0.004 * np.interp(z, [1.01, 1.102, 1.189, 1.225], [0, 1, 1, 0])
            rows.append([(s * (x + dx), y + dy - lead, z) for dx, dy in [
                (0.027, -0.056), (0.011, -0.052), (-0.002, -0.038),
                (-0.004, -0.018), (0, 0.006), (0.008, 0.023),
                (0.024, 0.036), (0.046, 0.041),
            ]])
        # Ease the bottom of the post into the ends of the padded dash.
        rows = api["round_stations"](rows, [row[3] for row in rows])
        pressing(mesh, "Screen post lining", rows, vinyl, s > 0)
        # Bridge the gap between the dashboard end and the mirror base.
        rows = []
        for y, height in [(-0.763, 0.883), (-0.704, 0.884), (-0.625, 0.884),
                          (-0.570, 0.881), (-0.516, 0.87), (-0.478, 0.852)]:
            # Turn up beneath the sail trim to close the view from the seats.
            lift = np.interp(y, [-0.755, -0.686, -0.622, -0.578, -0.54], [0, 0.025, 0.034, 0.026, 0])
            rows.append([(s * x, y, height - fall + rise * lift) for x, fall, rise in [
                (0.562, 0.012, 0), (0.574, 0.007, 0), (0.585, 0.005, 0.02),
                (0.600, 0.003, 0.19), (0.611, 0.002, 0.54), (0.623, 0.001, 0.9),
                (0.636, 0, 1), (0.647, 0.006, 1), (0.649, 0.033, 0.65),
            ]])
        pressing(mesh, "Dash end lining", rows, vinyl, s > 0)
        # Wrap the exposed end of the instrument panel back under the
        # fixed post, leaving clearance for the window crank and door card.
        rows = []
        for z, end in [(0.69, -0.655), (0.74, -0.589), (0.78, -0.496),
                       (0.81, -0.439), (0.84, -0.428), (0.863, -0.446),
                       (0.876, -0.483), (0.89, -0.556), (0.895, -0.602)]:
            rows.append([(s * x, y, z) for x, y in [
                (0.611, -0.749), (0.636, -0.731), (0.638, end - 0.029),
                (0.636, end - 0.008), (0.628, end), (0.589, end - 0.002),
            ]])
        rows = api["round_stations"](rows, [row[3] for row in rows])
        pressing(mesh, "Dash end return", rows, vinyl, s > 0)
        # The fixed quarter face starts across a narrow reveal from the rear
        # frame. Roll it into the pillar instead of showing the trim end-on.
        rail = [
            (1.088, 0.8905),
            (1.090, 0.912),
            (1.087, 0.933),
            (1.076, 0.954),
            (0.841, 1.241),
            (0.825, 1.257),
            (0.813, 1.268),
            (0.800, 1.276),
            (0.781, 1.284),
        ]
        section = [
            (-0.003, 0.020),
            (-0.003, 0.011),
            (0, 0.009),
            (0.003, 0.007),
            (0.012, 0.007),
            (0.030, 0.009),
            (0.052, 0.019),
            (0.068, 0.049),
        ]
        # Sink both ends into the fixed skin. Match its normals across the
        # overlap to avoid a second highlight parallel to the door edge.
        points, normals = [], []
        # Continue the return below the belt to cover both cut ends of
        # the shell and the jamb at different heights.
        lower = [(trailing_edge(z), z) for z in (0.853, 0.867, 0.875, 0.882)]
        for y, z in [*lower, *rail, (0.772, 1.291)]:
            tuck = np.interp(
                z,
                [0.853, 0.867, 0.875, 0.882, 0.8905, 0.912, 1.263, 1.282, 1.291],
                [-0.009, -0.017, -0.015, -0.010, -0.005, 0, 0, 0.012, 0.043],
            )
            slope = np.interp(z, [0.831, 0.855, 0.89, 0.93, 1.291], [0.52, 1.02, 0.83, 0.44, 0.415])
            for dy, d in section:
                # The lip stops just inside the door cut at the shoulder.
                # Retreat behind the weatherstrip along the raked pillar.
                if dy < 0:
                    dy *= np.interp(z, [0.912, 0.933], [1, 0])
                # Roll into the upper channel before the seal turns down.
                shift = np.interp(z, [1.235, 1.257, 1.267, 1.279, 1.29], [0, 0.002, 0.004, 0.001, 0])
                points.append(api["side_point"](s, y + dy - shift, z, d + tuck - shift * 0.6))
                normal = roof_normal(s, y + dy, z) if z > 1.25 else Vector((s, 0, slope)).normalized()
                if z > 1.25:
                    x = points[-1][0]
                    blend = min(1, (z - 1.25) / 0.023, max(0, (0.585 - abs(x)) / 0.044))
                    normal = normal.lerp(crown_normal(x, y + dy), blend).normalized()
                normals.append(normal)
        n = len(section)
        faces = [(i, i + 1, i + n + 1, i + n) for i in range(len(points) - n) if i % n != n - 1]
        fold = mesh("Quarter fold", points, faces if s > 0 else [q[::-1] for q in faces], paint)
        fold.data.materials.append(rubber)
        for f in fold.data.polygons:
            f.material_index = int(f.index % (n - 1) < 2)
            f.use_smooth = not f.material_index
        fold.data.normals_split_custom_set_from_vertices(normals)
        api["side_panel"](
            "Sail trim",
            s,
            [
                (1.014, 0.8905),
                (1.084, 0.8905),
                *rail[1:4],
                (0.842, 1.232),
                (0.812, 1.249),
                (0.768, 1.249),
            ],
            0.010,
            0.069,
            rubber,
        )
    # Shade the opening on the underside of the B pillars and the firewall.
    box("Cowl lining", 0, -0.829, 0.809, 1.249, 0.171, 0.134, vinyl, 0.009)
    for part in ["tripo_part_1", "tripo_part_13"]:
        floor = objects[part].data
        floor.materials[0] = rubber
        floor.uv_layers.remove(floor.uv_layers.active)
    objects["tripo_part_13"].scale.x = 0.935
    roof_trim(api, tube, vinyl, front_seam, join_front_seam, crown_normal, roof_normal, front_corner_normal)
    cabin(api, tube, vinyl, cloth, soft, alloy)
    fair_front_joints()
    contact_shadow(api)
    return hinges


def fair_front_joints():
    """Match the visible crown across the meeting edges of the separate stampings."""
    stampings = (
        "FrontLeft", "FrontRight", "Shell", "Wing shoulder", "Wing top return",
        "Wing post fold", "Pillar flange", "Scuttle return", "Front pillar return",
        "Front pillar rebate", "Mirror plinth lining", "Pillar foot",
    )
    for part in bpy.context.scene.objects:
        if part.type != "MESH" or not part.name.startswith(stampings):
            continue
        data = part.data
        normals = [n.vector[:] for n in data.corner_normals]
        for i, loop in enumerate(data.loops):
            x, y, z = data.vertices[loop.vertex_index].co
            if part.name in ("FrontRight", "FrontLeft") and z < 0.83:
                continue
            if part.name.startswith("Front pillar rebate"):
                target = Vector((math.copysign(1, x), -0.27, 0.64)).normalized()
                upper = Vector((math.copysign(1.75, x), -0.60, 1)).normalized()
                normals[i] = target.lerp(upper, np.clip((z - 1.155) / 0.06, 0, 1)).normalized()[:]
            if not (0.625 < abs(x) < 0.81 and -1.079 < y < -0.54 and 0.767 < z < 1.029):
                continue
            weight = min(1, (abs(x) - 0.625) / 0.040, (y + 1.079) / 0.141,
                         (z - 0.767) / 0.049, (-0.54 - y) / 0.108, (1.029 - z) / 0.068)
            roll = np.interp(abs(x), [0.632, 0.677, 0.713, 0.732, 0.762, 0.79, 0.80],
                             [0.08, 0.23, 0.425, 0.79, 1.03, 1.92, 5.6])
            climb = np.clip((z - 0.895) / 0.066, 0, 1)
            lateral = roll + (1.54 - roll) * climb
            target = Vector((math.copysign(lateral, x), -0.17 - 0.22 * climb, 1)).normalized()
            normals[i] = Vector(normals[i]).lerp(target, weight).normalized()[:]
        if part.name.startswith("Wing post fold"):
            for face in data.polygons:
                if face.normal.z < -0.5:
                    for i in face.loop_indices:
                        normals[i] = (-Vector(normals[i]))[:]
        if part.name == "Shell":
            # Keep the folded underside of the scuttle facing down.
            # The viewer reverses normals on the back of a two-sided face.
            for face in data.polygons:
                x, y, z = face.center
                if 0.69 < abs(x) < 0.73 and -0.75 < y < -0.70 and 0.895 < z < 0.92 and face.normal.z < -0.5:
                    for i in face.loop_indices:
                        normals[i] = (-Vector(normals[i]))[:]
        data.normals_split_custom_set(normals)


def roof_trim(api, tube, vinyl, front_seam, join_front_seam, crown_normal, roof_normal, front_corner_normal):
    mesh, paint, rubber, box = [api[k] for k in ("mesh", "red", "rubber", "box")]
    # The rail turns down behind the moving door tops. Its dark outer
    # fold is separate from the seals and stays with the body.
    edging = api["material"]("Graphite window channel", (0.009, 0.010, 0.012), 0.78)
    for part in bpy.context.scene.objects:
        if part.name.startswith("Sail trim"):
            part.data.materials[0] = edging
    for sign in (-1, 1):
        rows = []
        for y, height in [
            (-0.327, 1.175), (-0.311, 1.198), *((y, z) for _, y, z in front_seam),
            (-0.215, 1.278), (-0.191, 1.285), (-0.153, 1.291), (-0.09, 1.294),
            (0.16, 1.296), (0.50, 1.296), (0.705, 1.295), (0.741, 1.294),
            (0.762, 1.292), (0.779, 1.288), (0.790, 1.284), (0.799, 1.279),
            (0.806, 1.271), (0.813, 1.257),
        ]:
            x = api["side_point"](1, y, height)[0]
            x -= np.interp(y, [-0.327, -0.311, -0.296, -0.215, 0.790, 0.799, 0.806, 0.813],
                           [0.033, 0.02, 0.012, 0, 0, 0.001, 0.005, 0.016])
            # Continue the painted land through the bend before turning
            # the dark return below the fixed quarter.
            drop = np.interp(y, [0.747, 0.772, 0.795, 0.813], [0, 0, -0.001, 0.003])
            # Narrow the underside at the A post so it stays behind the headlining.
            return_width = np.interp(y, [-0.292, -0.262, -0.23], [0.032, 0.039, 0.063])
            # Lap the painted skin under the windscreen surround. The
            # narrower underside must stay behind it at oblique angles.
            overlap = np.interp(y, [-0.327, -0.296, -0.258, -0.23], [0, 0.016, 0.016, 0])
            drop += np.interp(y, [0.699, 0.764, 0.813], [0, 0.002, 0.007])
            # Reduce the depth of the return as the pressing merges
            # with the raked front post above the cabin lining.
            depth = np.interp(y, [-0.278, -0.252, -0.215, -0.17], [0.08, 0.28, 0.72, 1])
            rows.append([(sign * (x - inset), y, height + rise * depth - drop) for inset, rise in [
                (return_width + overlap, -0.003), (min(0.040, return_width - 0.009), 0.001), (0.018, 0.003), (0.008, 0.001),
                (0.007, -0.004 - 0.005 * np.clip((y - 0.748) / 0.047, 0, 1)), (0.009, -0.020), (0.013, -0.036), (return_width, -0.035)
            ]])
        join_front_seam(rows, sign, start=2, column=4)
        rail = pressing(mesh, "Roof edge", rows, paint, sign > 0)
        rail.data.materials.append(edging)
        for f in rail.data.polygons:
            f.material_index = int(f.index % 7 >= 4)
        # Blend the painted lip into the curved quarter at the rear corner.
        normals = []
        for v in rail.data.vertices:
            x, y, z = v.co
            blend = np.clip((0.585 - abs(x)) / 0.044, 0, 1)
            normal = roof_normal(sign, y, z).lerp(crown_normal(x, y), blend)
            normals.append(front_corner_normal(x, y, z, normal.normalized()))
        rail.data.normals_split_custom_set_from_vertices(normals)

    # Gently rounded black housing, inset rear-facing glass and dipping tab.
    glass = api["material"]("Interior silvered glass", (0.30, 0.38, 0.42), 0.16, 0.52, 0.35)
    for name, y, width, depth, height, radius, mat in [
        ("Rearview housing", -0.286, 0.226, 0.031, 0.069, 0.013, rubber),
        ("Rearview rim", -0.271, 0.222, 0.008, 0.066, 0.003, edging),
        ("Rearview glass", -0.266, 0.209, 0.004, 0.054, 0.0016, glass),
    ]:
        obj = box(name, 0, y, 1.198, width, depth, height, mat, radius)
        obj.modifiers[0].segments = 5
    box("Rearview dip tab", 0, -0.275, 1.160, 0.034, 0.018, 0.008, vinyl, 0.003)
    box("Rearview mounting pad", 0, -0.249, 1.259, 0.057, 0.057, 0.028, rubber, 0.007)
    tube("Rearview stalk", [(0, -0.242, 1.256), (0, -0.256, 1.241), (0, -0.285, 1.222)], 0.009, rubber)
    box("Aerial plinth", 0.264, -0.135, 1.328, 0.048, 0.067, 0.029, rubber, 0.009)
    ferrule = tube("Aerial ferrule", [(0.264, -0.135, 1.339), (0.265, -0.121, 1.366)], 0.009, rubber)
    mast = tube("Aerial mast", [(0.265, -0.121, 1.36), (0.273, 0.048, 1.544)], 0.0025, vinyl)
    for part in (ferrule, mast):
        part.data.use_fill_caps = True
        part.data.bevel_resolution = 2


def instruments(api, tube, warm, orange, alloy):
    box, panel, black, rubber = (api[k] for k in ("box", "panel", "black", "rubber"))
    label = api["label"]
    dial = api["material"]("Midnight dial", (0.009, 0.014, 0.022), 0.78)
    warning = api["material"]("Redline", (0.78, 0.038, 0.015), 0.53)
    box("Gauge cluster", -0.317, -0.426, 0.856, 0.41, 0.024, 0.131, black, 0.008)

    def circle(x, z, r):
        return [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.arange(64) * math.tau / 64]

    def dial_print(text, x, z, size):
        obj = label("Gauge print", text, x, -0.409, z, size, warm, True)
        obj.data.extrude = 0.00035

    for speed, x in [(True, -0.239), (False, -0.408)]:
        z = 0.854
        panel("Dial face", circle(x, z, 0.058), -0.413, 0.003, dial)
        tube("Gauge ring", [(u, -0.411, v) for u, v in circle(x, z, 0.058)], 0.0016, alloy, closed=True)
        divisions = 9 if speed else 8
        # Recess the face inside a rolled graphite rim and a thin polished lip.
        tube("Gauge ring", [(u, -0.409, v) for u, v in circle(x, z, 0.061)], 0.0025, rubber, closed=True)
        # The gallery drives the two pointers from this zero over a 240 degree sweep.
        subdivisions = 10 if speed else 5
        for i in range(subdivisions * divisions + 1):
            a = math.radians(-30 + 240 * i / (divisions * subdivisions))
            c, s = math.cos(a), math.sin(a)
            major = i % subdivisions == 0
            mid = speed and i % subdivisions == 5
            length = 0.008 if major else 0.005 if mid else 0.0027
            r = 0.054 - length / 2
            ink = warning if not speed and i >= 6.5 * subdivisions else warm
            tick = box("Gauge tick", x + r * c, -0.410, z + r * s,
                       0.0018 if major else 0.00085, 0.001, length, ink)
            tilt(tick, "Y", math.pi / 2 - a)
            if major:
                dial_print(str((i // subdivisions) * (20 if speed else 1)), x + 0.038 * c, z + 0.038 * s, 0.010)
        if not speed:
            for i in range(28):
                a = math.radians(165 + 45 * i / 27)
                tick = box("Gauge tick", x + 0.044 * math.cos(a), -0.410, z + 0.044 * math.sin(a),
                           0.0015, 0.001, 0.002, warning)
                tilt(tick, "Y", math.pi / 2 - a)
        dial_print("km/h" if speed else "x1000 r/min", x, z + 0.016, 0.0075)
        if speed:
            box("Odometer recess", x, -0.410, z - 0.016, 0.052, 0.001, 0.014, black, 0.0004)
            digits = label("Odometer digits", "01985.0", x, -0.409, z - 0.016, 0.009, warm, True)
            digits.data.extrude = 0.00035
        # Model the pointer in pivot space, preserving the origin through glTF export.
        pointer = panel("Speed needle" if speed else "Tach needle",
                        [(-0.010, -0.002), (0.048, -0.0006), (0.048, 0.0006), (-0.010, 0.002)],
                        0, 0.002, orange)
        pointer.data.transform(Matrix.Rotation(math.pi / 6, 4, "Y"))
        pointer.location = (x, -0.405, z)
        tube("Gauge ring", [(u, -0.404, v) for u, v in circle(x, z, 0.007)], 0.0009, alloy, closed=True)
        panel("Needle cap", circle(x, z, 0.006), -0.403, 0.004, rubber, 0.001)
    for x, high, low in [(-0.488, "H", "C"), (-0.158, "F", "E")]:
        # The two short pointers sweep 1.92 radians around an offset hub.
        pivot = x + 0.009
        for dz, value in [(0.031, high), (-0.031, low)]:
            dial_print(value, x - 0.003, 0.852 + dz, 0.010)
        arc = [(pivot - 0.025 * math.cos(a), -0.412, 0.852 + 0.025 * math.sin(a))
               for a in np.linspace(-1, 1, 25)]
        tube("Gauge ring", arc, 0.0007, alloy)
        for i in range(9):
            a = (i / 8 - 0.5) * 1.92
            length = 0.005 if i % 2 == 0 else 0.0025
            r = 0.024 - length / 2
            danger = i < 2 if high == "F" else i > 6
            tick = box("Gauge tick", pivot - r * math.cos(a), -0.410, 0.852 + r * math.sin(a),
                       length, 0.001, 0.0016, warning if danger else warm)
            tilt(tick, "Y", a)
        panel("Needle cap", circle(pivot, 0.852, 0.0038), -0.405, 0.003, rubber)
        name = "Fuel needle" if high == "F" else "Temperature needle"
        pointer = tube(name, [(0, 0, 0), (-0.019, 0, 0)], 0.0015, orange)
        pointer.location = (x + 0.009, -0.407, 0.852)
    for side, sign in [("left", 1), ("right", -1)]:
        arrow = [(0.008, 0), (0.001, 0.006), (0.001, 0.0025), (-0.007, 0.0025),
                 (-0.007, -0.0025), (0.001, -0.0025), (0.001, -0.006)]
        panel("Tell " + side, [(-0.3235 + sign * (0.018 + u), 0.898 + v) for u, v in arrow],
              -0.410, 0.002, rubber)
    for key, z, glyph in [("head", 0.879, "LIGHT"), ("fog", 0.866, "FOG")]:
        label("Tell " + key, glyph, -0.324, -0.409, z,
              0.008, rubber, True)


def centre_stack(api, tube, warm, orange, vinyl, alloy):
    box, black, rubber = (api[k] for k in ("box", "black", "rubber"))
    label = api["label"]
    blue = api["material"]("Cool air band", (0.025, 0.32, 0.48), 0.44)
    for x in [-0.551, -0.055, 0.055, 0.541]:
        w = 0.078 if abs(x) > 0.5 else 0.104
        box("Vent surround", x, -0.446, 0.805, w + 0.009, 0.019, 0.081, alloy, 0.005)
        box("Air outlet", x, -0.442, 0.805, w, 0.023, 0.074, black, 0.005)
        for i in range(5):
            blade = box("Vent blade", x, -0.427, 0.779 + 0.013 * i, w - 0.009,
                        0.010, 0.0024, vinyl, 0.0007)
            tilt(blade, "X", -0.24)
        for s in (-1, 1):
            box("Vent fin", x + s * w * 0.19, -0.430, 0.805, 0.002, 0.005, 0.061, vinyl)
        box("Vent tab", x, -0.421, 0.805, 0.023, 0.009, 0.009, rubber, 0.002)
        for k in range(-2, 3):
            box("Vent grip", x + 0.0037 * k, -0.416, 0.805, 0.0013, 0.0016, 0.006, alloy, 0.0004)
        tab = x + (w / 2 - 0.008) * (1 if x > 0 else -1)
        box("Vent track", tab, -0.423, 0.805, 0.009, 0.009, 0.067, rubber, 0.001)
        box("Vent roller", tab, -0.418, 0.811, 0.007, 0.005, 0.026, alloy, 0.001)
        for dz in range(-2, 3):
            box("Vent knurl", tab, -0.415, 0.811 + dz * 0.004, 0.007, 0.001, 0.0015, black)
    box("Centre controls", 0, -0.448, 0.647, 0.22, 0.065, 0.168, rubber, 0.006)
    box("Radio fascia", 0, -0.412, 0.609, 0.197, 0.012, 0.074, black, 0.004)
    box("Radio slot", 0, -0.404, 0.631, 0.11, 0.006, 0.016, vinyl, 0.002)
    for i, frequency in enumerate(range(88, 109, 4)):
        glyph = label("Radio scale", str(frequency), 0.045 - i * 0.018, -0.400, 0.632, 0.008, warm, True)
        glyph.data.extrude = 0.0002
    box("Radio index", 0.018, -0.399, 0.631, 0.0012, 0.002, 0.014, orange)
    box("Cassette bezel", 0, -0.405, 0.611, 0.108, 0.008, 0.014, alloy, 0.002)
    box("Cassette slot", 0, -0.400, 0.611, 0.102, 0.003, 0.010, black)
    for i in range(6):
        glyph = label("Radio preset number", str(i + 1), 0.05 - 0.020 * i, -0.395, 0.588, 0.008, warm, True)
        glyph.data.extrude = 0.00025
        box("Radio preset", -0.05 + 0.020 * i, -0.402, 0.588, 0.016, 0.013, 0.010, vinyl, 0.002)
    for x, z, r in [(0.078, 0.612, 0.014), (-0.078, 0.612, 0.014), (-0.074, 0.689, 0.021), (-0.016, 0.689, 0.021)]:
        circle = [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.arange(28) * math.tau / 28]
        tube("Control bezel", [(u, -0.401, v) for u, v in circle], 0.002, alloy, closed=True)
        api["panel"]("Control knob", circle, -0.402, 0.024, vinyl, 0.002)
        tube("Control marker", [(x, -0.389, z), (x - 0.42*r, -0.389, z + 0.74*r)], 0.0011, warm)
        if z > 0.65:
            for j in range(19):
                a = math.radians(-25 + j * 230 / 18)
                ink = warm if x < -0.05 else blue if j < 13 else orange
                mark = box("Control scale", x + 0.025 * math.cos(a), -0.414, z + 0.025 * math.sin(a),
                           0.0016, 0.003, 0.004 if j % 3 == 0 else 0.002, ink)
                tilt(mark, "Y", math.pi / 2 - a)
    for i, ink in enumerate([blue, orange]):
        box("Temperature scale", 0.068 - i * 0.032, -0.413, 0.701, 0.032, 0.004, 0.005, ink)
    for i in range(7):
        box("Slider mark", 0.021 + 0.0104 * i, -0.413, 0.695, 0.001, 0.004, 0.003, warm)
    box("Slider track", 0.052, -0.412, 0.683, 0.064, 0.007, 0.009, black)
    box("Slider lever", 0.059, -0.402, 0.683, 0.013, 0.019, 0.014, alloy, 0.002)
    for text, x, z in [("TEMP", 0.052, 0.715), ("FAN", -0.074, 0.723)]:
        glyph = label("Heater print", text, x, -0.414, z, 0.008, warm, True)
        glyph.data.extrude = 0.0002


def fascia_details(api, vinyl, alloy):
    box, black, rubber, panel = (api[k] for k in ("box", "black", "rubber", "panel"))
    # The upper pad overhangs a continuous shadow line. It terminates
    # against the instrument hood, which projects farther into the cabin.
    for left, right in [(-0.584, -0.528), (-0.111, 0.573)]:
        x, span = (left + right) / 2, right - left
        box("Fascia reveal", x, -0.448, 0.857, span, 0.014, 0.012, black, 0.002)
        box("Fascia return", x, -0.447, 0.852, span, 0.016, 0.003, rubber)
        box("Fascia overhang", x, -0.457, 0.868, span, 0.041, 0.014, vinyl, 0.004)
    box("Fascia glove seam", 0.341, -0.457, 0.677, 0.425, 0.016, 0.135, black, 0.006)
    box("Fascia glove recess", 0.344, -0.435, 0.694, 0.088, 0.008, 0.047, black, 0.0025)
    box("Fascia glove pull", 0.344, -0.426, 0.706, 0.081, 0.018, 0.019, rubber, 0.003)
    box("Fascia glove lip", 0.344, -0.424, 0.696, 0.074, 0.012, 0.002, alloy)
    # Two blank switches and an ignition barrel flanking the column.
    box("Fascia ignition panel", -0.487, -0.444, 0.714, 0.143, 0.044, 0.077, vinyl, 0.005)
    for x in (-0.539, -0.509):
        box("Fascia blank rim", x, -0.422, 0.713, 0.028, 0.006, 0.045, black, 0.002)
        box("Fascia switch", x, -0.418, 0.713, 0.024, 0.009, 0.041, rubber, 0.002)
    for r, y, mat in [(0.027, -0.420, black), (0.022, -0.414, alloy), (0.014, -0.408, rubber)]:
        circle = [(-0.458 + r * math.cos(a), 0.713 + r * math.sin(a)) for a in np.arange(40) * math.tau / 40]
        panel("Fascia ignition", circle, y, 0.008, mat, 0.001)
    box("Fascia key slot", -0.458, -0.404, 0.713, 0.019, 0.002, 0.004, black)
    for i in range(4):
        a = i * math.pi / 4
        x, z = -0.458 + 0.018 * math.cos(a), 0.713 + 0.018 * math.sin(a)
        box("Fascia barrel mark", x, -0.410, z, 0.002, 0.001, 0.002, black)
    for s in (-1, 1):
        x = -0.317 + s * 0.193
        for z in (0.858, 0.890):
            box("Fascia pod switch", x, -0.405, z, 0.017, 0.014, 0.026, vinyl, 0.002)
            for k in range(3):
                box("Fascia pod grip", x, -0.397, z + k * 0.004 - 0.004, 0.013, 0.002, 0.001, black)


def console_details(api, tube, warm, vinyl, alloy):
    box, black, rubber = (api[k] for k in ("box", "black", "rubber"))
    # Retain the floor pan, sinking the baked tunnel under the new console.
    def clamp(value):
        return min(1, max(0, value))

    floor = bpy.data.objects["tripo_part_13"].data
    for vertex in floor.vertices:
        x, y, z = vertex.co
        if abs(x) < 0.153 and -0.53 < y < 0.39 and z > 0.381:
            blend = clamp((0.153 - abs(x)) / 0.045)
            blend *= clamp((y + 0.53) / 0.08) * clamp((0.39 - y) / 0.16)
            vertex.co.z -= blend * (z - 0.381) * 0.985
    floor.update()
    box("Shift console", 0, -0.166, 0.443, 0.168, 0.488, 0.115, vinyl, 0.011)
    box("Console tray", 0, -0.365, 0.500, 0.143, 0.073, 0.006, black, 0.002)
    for s in (-1, 1):
        box("Console tray rail", s * 0.074, -0.366, 0.509, 0.010, 0.083, 0.035, vinyl, 0.003)
    box("Console tray back", 0, -0.402, 0.513, 0.142, 0.009, 0.038, vinyl, 0.003)
    for i in range(12):
        box("Console tray rib", (i - 5.5) * 0.011, -0.365, 0.504, 0.003, 0.059, 0.002, rubber)
    box("Console boot bezel", 0, -0.256, 0.503, 0.132, 0.132, 0.009, rubber, 0.003)
    for k in range(5):
        w = 0.118 - k * 0.016
        box("Shift gaiter", 0, -0.256, 0.512 + k * 0.010, w, w, 0.013, black, 0.004)
    tube("Gear lever", [(0, -0.256, 0.527), (0, -0.222, 0.659)], 0.010, rubber)
    box("Shift knob", 0, -0.219, 0.664, 0.055, 0.055, 0.056, rubber, 0.016)
    # Print the shift gate on a horizontal insert, facing the seats.
    disc = [(0.020 * math.cos(a), 0.020 * math.sin(a)) for a in np.arange(40) * math.tau / 40]
    part = api["panel"]("Console shift insert", disc, 0, 0.003, black, 0.0005)
    part.rotation_euler.x = math.pi / 2
    part.location = (0, -0.219, 0.692)
    for x, pair in [(0.010, "12"), (0, "34"), (-0.010, "5R")]:
        tube("Console gate", [(x, -0.225, 0.6936), (x, -0.213, 0.6936)], 0.00055, warm)
        for i, glyph in enumerate(pair):
            text = api["label"]("Console gear", glyph, x, -0.2295 + i * 0.021, 0.6936, 0.007, warm)
            text.rotation_euler = (0, 0, math.pi)
            text.data.extrude = 0.00012
    tube("Console gate", [(-0.010, -0.219, 0.6936), (0.010, -0.219, 0.6936)], 0.00055, warm)
    # Keep the lettering, insert and stick rigid about one socket.
    # The five rubber pleats are separate so the viewer can flex them.
    selector = bpy.data.objects.new("Gear selector", None)
    bpy.context.collection.objects.link(selector)
    selector.location = (0, -0.256, 0.510)
    for part in bpy.context.scene.objects:
        if part.name.startswith(("Gear lever", "Shift knob", "Console shift insert", "Console gate", "Console gear")):
            part.parent = selector
            part.location -= selector.location
    box("Console brake recess", 0, -0.027, 0.500, 0.056, 0.181, 0.007, black, 0.003)
    tube("Parking brake", [(0, 0.077, 0.467), (0, -0.077, 0.551)], 0.016, rubber)
    tube("Console brake tip", [(0, -0.077, 0.551), (0, -0.087, 0.556)], 0.007, alloy)


def steering_grip(mesh, rubber):
    """Mould the grip about the viewer's inclined steering axis."""
    center = Vector((-0.334, -0.287, 0.826))
    up = Vector((0, -0.39, 1)).normalized()
    axis = Vector((0, 1, 0.39)).normalized()
    points, faces = [], []
    segments, section = 128, 16
    for i in range(segments):
        a = math.tau * i / segments
        radial = Vector((math.cos(a), 0, 0)) + up * math.sin(a)
        thumb = math.exp(-((math.sin(a) - 0.29) / 0.16)**2)
        for j in range(section):
            b = math.tau * j / section
            inside = max(0, -math.cos(b))
            # The inside swells above each spoke. A shallow parting line
            # runs along the inside of the moulded rubber.
            r = 0.015 + inside * (0.004 * thumb + 0.001 * math.cos(32 * a))
            if j == section // 2:
                r -= 0.0014
            points.append(center + (0.174 + r * math.cos(b)) * radial + 0.017 * math.sin(b) * axis)
            row, following = i * section, (i + 1) % segments * section
            k = (j + 1) % section
            faces.append((row + j, row + k, following + k, following + j))
    rim = mesh("Steering rim", points, faces, rubber)
    rim.data.shade_smooth()


def seating(api, cloth, soft, alloy):
    """Loft each squab and back as one piece, including the folded edges."""
    box, rubber = api["box"], api["rubber"]

    def pad(cx, rear, upright):
        # Work in the plane of the cloth. The same profile wraps over the
        # shoulders of the backrest and around the front of the cushion.
        half = 0.56 if rear else 0.232 if upright else 0.239
        depth = 0.158 if rear or not upright else 0.138
        if upright:
            start, end = (0.49, 1.015) if rear else (0.527, 1.008)
        else:
            start, end = (0.431, 0.855) if rear else (-0.217, 0.195)

        def point(x, t, height):
            if upright:
                y = (0.832 if rear else 0.119) + 0.216 * (t - 0.765)
                return (cx + x, y - height, t)
            return (cx + x, t, (0.557 if rear else 0.575) + height)

        def bell(distance, width):
            return math.exp(-(distance / width)**2)

        def relief(x, t):
            u = abs(abs(x) - 0.31) if rear else abs(x)
            v = (t - start) / (end - start)
            inset = min(1, max(0, (0.15 - u) / 0.014))
            # Upholstery is pulled into the seam on both sides of each rib.
            rib = math.sin(math.pi * (v * 5 - 0.15))**2
            pleat = 0.008 * rib**0.5 - 0.004 * (1 - rib)**5
            bolster = (0.014 if rear else 0.037 if upright else 0.029) * bell(u - 0.193, 0.041)
            seam = 0.009 * bell(u - 0.147, 0.006)
            crown = 0.014 * bell(v - (0.33 if upright else 0.19), 0.26)
            fade = min(1, v * 6, (1 - v) * 6)
            return fade * (crown + bolster - seam + inset * pleat)

        xs = {0}
        for center in ([0.31, -0.31] if rear else [0]):
            for sign in (-1, 1):
                for u in [0, 0.065, 0.121, 0.136, 0.143, 0.147, 0.151, 0.158, 0.17, 0.187, 0.2, 0.214]:
                    xs.add(round(center + sign * u, 5))
        radius = 0.035
        xs = {x for x in xs if abs(x) < half - radius}
        for sign in (-1, 1):
            for a in np.linspace(0, math.pi / 2, 6):
                xs.add(sign * (half - radius + radius * math.sin(a)))
        xs = sorted(xs)
        points, faces, inserts = [], [], []
        for i, x in enumerate(xs):
            u = max(0, abs(x) - half + radius)
            roll = radius - math.sqrt(max(0, radius**2 - u**2))
            lo, hi = start + roll * 0.7, end - roll * 0.7
            r = radius - roll * 0.55
            profile = []
            for a in np.linspace(0, math.pi / 2, 6):
                profile.append((lo + r * (1 - math.sin(a)), -depth + r * (1 - math.cos(a))))
            for a in np.linspace(0, math.pi / 2, 6):
                profile.append((lo + r * (1 - math.cos(a)), -r * (1 - math.sin(a))))
            for t in np.linspace(lo + r, hi - r, 55)[1:-1]:
                profile.append((t, 0))
            for a in np.linspace(0, math.pi / 2, 6):
                profile.append((hi - r * (1 - math.sin(a)), -r * (1 - math.cos(a))))
            for a in np.linspace(0, math.pi / 2, 6):
                profile.append((hi - r * (1 - math.cos(a)), -depth + r * (1 - math.sin(a))))
            n = len(profile)
            for j, (t, h) in enumerate(profile):
                lift = relief(x, t) * min(1, (half - abs(x)) / 0.024) if h > -r else 0
                height = h + (lift - roll) * (1 + h / depth) - h / depth * roll
                points.append(point(x, t, height))
                if i:
                    a = (i - 1) * n + j
                    b = (i - 1) * n + (j + 1) % n
                    mid = abs((xs[i - 1] + x) / 2)
                    if (abs(mid - 0.31) if rear else mid) < 0.147 and 8 <= j < n - 9:
                        inserts.append(len(faces))
                    faces.append((a, a + n, b + n, b))
        # Close the cheek with a fan so the curved welt is not triangulated
        # across the concave surface of the pleated panel.
        for sign, offset in [(-1, 0), (1, len(points) - n)]:
            center = len(points)
            points.append(point(sign * half, (start + end) / 2, -depth / 2))
            for j in range(n):
                f = (center, offset + j, offset + (j + 1) % n)
                faces.append(f if sign < 0 else f[::-1])
        name = ("Rear" if rear else "Front") + (" backrest" if upright else " cushion")
        data = api["mesh"](name, points, faces, cloth).data
        data.shade_smooth()
        data.materials.append(soft)
        for idx in inserts:
            data.polygons[idx].material_index = 1

    for upright in [False, True]:
        pad(0, True, upright)
    for s in [-1, 1]:
        x = s * 0.346
        for upright in [False, True]:
            pad(x, False, upright)
        head = box("Head restraint", x, 0.273, 1.085, 0.267, 0.124, 0.142, cloth, 0.048)
        head.modifiers[0].segments = 6
        tilt(head, "X", -0.12)
        for k in [-1, 1]:
            box("Head restraint stay", x + k * 0.076, 0.254, 1.012, 0.013, 0.013, 0.075, alloy, 0.005)
            box("Seat runner", x + k * 0.154, -0.009, 0.411, 0.034, 0.449, 0.05, rubber, 0.006)
        box("Lap buckle", s * 0.093, 0.056, 0.549, 0.042, 0.049, 0.071, rubber, 0.006)
        box("Release button", s * 0.093, 0.056, 0.585, 0.031, 0.037, 0.009, api["red"], 0.003)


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
    # Support the edges of the screen from inside, with a shelf that
    # rises to the glazing pocket rather than ending below the rear apron.
    rows = []
    for x in np.linspace(-0.608, 0.608, 49):
        inset = 0.025 * (abs(x) / 0.608) ** 4
        rows.append([(x, y - inset * t, z) for y, z, t in [
            (1.037, 0.898, 0), (1.048, 0.925, 0), (1.068, 0.941, 0),
            (1.113, 0.947, 0), (1.267, 0.959, 0.4), (1.318, 0.987, 0.8),
            (1.339, 0.996, 1), (1.366, 0.996, 1), (1.374, 0.992, 1),
        ]])
    pressing(api["mesh"], "Parcel shelf", rows, vinyl)
    for sign in (-1, 1):
        rows = []
        for z, edge, end in [
            (0.857, 0.633, 1.323), (0.930, 0.611, 1.334),
            (0.991, 0.580, 1.349), (1.013, 0.574, 1.338), (1.031, 0.564, 1.318),
            (1.079, 0.559, 1.258), (1.142, 0.532, 1.191),
            (1.203, 0.501, 1.129), (1.237, 0.478, 1.093),
            (1.251, 0.457, 1.071), (1.260, 0.428, 1.046),
        ]:
            start = 1.084 - 0.72 * (z - 0.89)
            front = 0.742 - 0.437 * (z - 0.88) - 0.096
            rows.append([(sign * x, start + t * (end - start), z) for x, t in [
                (front + 0.024, 0), (front, 0.045), (front - 0.014, 0.12),
                ((front + edge) / 2 - 0.017, 0.52), (edge - 0.011, 0.91),
                (edge - 0.007, 0.98), (edge, 1), (edge + 0.032, 1.014),
            ]])
        pressing(api["mesh"], "Quarter lining", rows, vinyl, sign < 0)
    # Roll the front header under the cabin side of the aperture.
    rows = []
    for x in np.linspace(-0.488, 0.488, 53):
        drop = 0.018 * (x / 0.488) ** 2
        rows.append([(x, y, z - drop) for y, z in [
            (-0.247, 1.285), (-0.239, 1.268), (-0.234, 1.256),
            (-0.223, 1.248), (-0.210, 1.246), (-0.181, 1.246),
            (-0.152, 1.248), (-0.117, 1.253), (-0.051, 1.261),
            (0.075, 1.266), (0.219, 1.270), (0.739, 1.274), (0.986, 1.252),
            (1.022, 1.256), (1.045, 1.274),
        ]])
    pressing(api["mesh"], "Roof lining", rows, vinyl, True)
    seating(api, cloth, soft, alloy)
    # End the wider carpet under the bench, ahead of the rear wheel tubs.
    box("Carpet", 0, 0.028, 0.371, 1.199, 1.424, 0.033, rubber, 0.009)
    for side in (-1, 1):
        box("Fascia kick panel", side * 0.598, -0.620, 0.523, 0.042, 0.232, 0.330, rubber, 0.012)
        box("Fascia mat", side * 0.334, -0.405, 0.388, 0.415, 0.501, 0.009, black, 0.004)
        for i in range(21):
            box("Fascia mat rib", side * 0.334 + (i - 10) * 0.018, -0.405, 0.393, 0.004, 0.45, 0.003, rubber, 0.001)
    # Stop below the rounded dashboard corners at the base of the screen.
    box("Firewall lining", 0, -0.75, 0.594, 1.247, 0.07, 0.532, black, 0.014)
    box("Padded dashboard", 0, -0.623, 0.805, 1.181, 0.348, 0.148, vinyl, 0.031)
    for sign in (-1, 1):
        for i in range(28):
            x = sign * (0.136 + 0.014 * i)
            box("Fascia demister", x, -0.746, 0.879, 0.008, 0.026, 0.0014, black, 0.0005)
    box("Lower fascia", 0, -0.597, 0.685, 1.132, 0.268, 0.171, rubber, 0.021)
    box("Glove compartment", 0.341, -0.452, 0.681, 0.416, 0.034, 0.127, vinyl, 0.01)
    fascia_details(api, vinyl, alloy)
    # Sweep the instrument brow forward from the cluster. The narrow
    # nose blends into the padded dash below the driver's sight line.
    rows = []
    for y, half, top, radius in [
        (-0.733, 0.159, 0.867, 0.018), (-0.709, 0.182, 0.880, 0.018),
        (-0.676, 0.198, 0.899, 0.023), (-0.636, 0.209, 0.919, 0.029),
        (-0.594, 0.217, 0.933, 0.034), (-0.546, 0.223, 0.942, 0.036),
        (-0.492, 0.225, 0.946, 0.036), (-0.447, 0.224, 0.947, 0.032),
        (-0.435, 0.223, 0.946, 0.029), (-0.429, 0.220, 0.942, 0.026),
        (-0.427, 0.216, 0.936, 0.022),
    ]:
        shoulder = [(half, 0.800), (half, top - radius - 0.017)]
        shoulder.extend((half - radius + radius * math.cos(a), top - radius - 0.008 + radius * math.sin(a))
                        for a in np.linspace(0, math.pi / 2, 8))
        shoulder.extend([(0.72 * half, top - 0.003), (0.42 * half, top - 0.0007)])
        section = [(-x, z) for x, z in shoulder] + [(0, top)] + shoulder[::-1]
        rows.append([(x - 0.317, y, z) for x, z in section])
    width = len(rows[0])
    points = [p for row in rows for p in row]
    faces = [(i, i + 1, i + 1 + width, i + width)
             for i in range(len(points) - width) if (i + 1) % width]
    for i in range(0, len(points) - width, width):
        faces.append((i + width - 1, i, i + width, i + 2 * width - 1))
    faces.extend([tuple(reversed(range(width))), tuple(range(len(points) - width, len(points)))])
    hood = api["mesh"]("Instrument hood", points, faces, rubber)
    for face in hood.data.polygons:
        face.use_smooth = face.index < (len(rows) - 1) * (width - 1)
    instruments(api, tube, warm, orange, alloy)
    centre_stack(api, tube, warm, orange, vinyl, alloy)
    box("Clock housing", 0, -0.565, 0.893, 0.137, 0.08, 0.043, rubber, 0.007)
    box("Fascia clock aperture", 0, -0.525, 0.893, 0.103, 0.004, 0.031, black, 0.0015)
    for s in (-1, 1):
        box("Fascia clock button", s * 0.058, -0.524, 0.893, 0.006, 0.006, 0.011, vinyl, 0.002)
    api["label"]("Digital clock", "12:00", 0, -0.522, 0.892, 0.026, warm, True)
    for x in [-0.105, -0.033, 0.039]:
        tube("Fascia pedal arm", [(x - 0.294, -0.668, 0.637), (x - 0.294, -0.612, 0.451)], 0.008, black)
        box("Pedal", x - 0.294, -0.612, 0.451, 0.046, 0.025, 0.071, rubber, 0.006)
        for i in range(6):
            box("Fascia pedal rib", x - 0.294, -0.599, 0.426 + i * 0.010, 0.039, 0.004, 0.004, black, 0.001)
    tube("Steering shaft", [(-0.334, -0.445, 0.745), (-0.334, -0.29, 0.822)], 0.048, black)

    steering_grip(api["mesh"], rubber)
    # The rim, flat spokes and horn pad share the inclined steering shaft.
    for s in [-1, 1]:
        spoke = [(0.029, 0.016), (0.058, -0.033), (0.082, -0.063),
                 (0.159, -0.061), (0.135, -0.110), (0.076, -0.110),
                 (0.055, -0.101), (0.026, -0.066)]
        api["panel"]("Steering spoke", [(-0.334 + s * x, 0.826 + z) for x, z in spoke],
                     lambda x, z: -0.287 - 0.39 * (z - 0.826), 0.036, vinyl, 0.006)
        # A shallow rib and end return follow each spoke into the grip.
        moulding = [(0.07, -0.073), (0.15, -0.071), (0.14, -0.091),
                    (0.084, -0.091), (0.076, -0.087)]
        api["panel"]("Steering spoke rib", [(-0.334 + s * x, 0.826 + z) for x, z in moulding],
                     lambda x, z: -0.269 - 0.39 * (z - 0.826), 0.004, rubber, 0.0017)
        tube("Column stalk", [(-0.33, -0.36, 0.794), (-0.33 + s * 0.177, -0.35, 0.825)], 0.007, rubber)
        tube("Column grip", [(-0.33 + s * 0.133, -0.35, 0.817), (-0.33 + s * 0.181, -0.35, 0.826)], 0.012, black)
        for k in (0.14, 0.165):
            tube("Stalk collar", [(-0.33 + s * k, -0.35, 0.82), (-0.33 + s * (k + 0.002), -0.35, 0.82)],
                 0.0125, alloy)
    def centre(name, x, z, lift, width, depth, height, mat, bevel):
        part = box(name, -0.334 + x, -0.287 - 0.39 * z + lift, 0.826 + z, width, depth, height, mat, bevel)
        tilt(part, "X", 0.372)
        part.modifiers[0].segments = 4 if bevel >= 0.004 else 1
        return part

    centre("Horn pad", 0, -0.017, 0.007, 0.096, 0.062, 0.127, rubber, 0.012)
    centre("Horn pad edge", 0, -0.017, 0.035, 0.090, 0.009, 0.118, black, 0.004)
    centre("Horn pad face", 0, -0.017, 0.040, 0.085, 0.012, 0.112, vinyl, 0.005)
    for side in (-1, 1):
        for i in range(6):
            centre("Horn pad grip", side * 0.030, -0.036 + 0.007 * i,
                   0.046, 0.012, 0.002, 0.002, rubber, 0.0006)
    centre("Horn pad inset", 0, -0.019, 0.047, 0.041, 0.003, 0.056, rubber, 0.0006)
    api["panel"]("Steering crest", [(-0.334 + x, 0.821 + z) for x, z in
                 [(0, 0.015), (-0.014, 0.002), (0, -0.021), (0.014, 0.002)]],
                 lambda x, z: -0.236 - 0.39 * (z - 0.826), 0.003, gold, 0.0007)
    api["panel"]("Steering crest enamel",
                 [(-0.334 + 0.009 * math.cos(a), 0.823 + 0.009 * math.sin(a))
                  for a in np.arange(36) * math.tau / 36],
                 lambda u, v: -0.234 - 0.39 * (v - 0.826), 0.001, rubber)
    for name, outline in [
        ("crescent", [(r * math.cos(a), dy + r * math.sin(a))
                      for r, dy, start, end in [(0.008, 0, math.pi, math.tau), (0.0068, 0.002, math.tau, math.pi)]
                      for a in np.linspace(start, end, 25)]),
        ("star", [(r * math.sin(a), 0.002 + r * math.cos(a)) for i in range(28)
                  for r, a in [(0.0023 if i % 2 else 0.0048, i * math.pi / 14)]]),
    ]:
        api["panel"]("Steering crest " + name, [(-0.334 + x, 0.823 + z) for x, z in outline],
                     lambda u, v: -0.233 - 0.39 * (v - 0.826), 0.0007, gold)
    logo = api["label"]("Horn logo", "PROTON", -0.334, -0.222, 0.788, 0.009, warm, True)
    logo.rotation_euler.x -= 0.372
    console_details(api, tube, warm, vinyl, alloy)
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
        weave = yarn.copy()
        if mat == soft:
            weave += 0.062 * np.cos((xx + yy) * math.pi / 4)
            weave -= 0.125 * (xx % 16 < 2)
        pixels[:, :, :3] = np.power(weave[:, :, None] * tint, 1 / 2.2)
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
                if f.material_index == 1 and soft.name in data.materials:
                    axes = (0, 2 if "backrest" in obj.name else 1)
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
    for _, track, axle in api["sport"].AXLES:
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
