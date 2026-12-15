"""Symmetric road tyres with directional tread and machined six-spoke rims."""

import itertools
from math import cos, sin, tau

import bpy

AXLES = (("front", 0.695, -1.318), ("rear", 0.670, 1.062))


def fit_wheels(material):
    # Move the donor front axle components with the new wheel pivots.
    for index in (18, 24, 26, 28):
        bpy.data.objects[f"tripo_part_{index}"].location.y += AXLES[0][2] - (-1.35507)

    rubber = material("Graphite sidewall", (0.012, 0.014, 0.017), 0.71)
    tread = material("Tread blocks", (0.021, 0.024, 0.027), 0.79)
    alloy = material("Satin silver", (0.41, 0.445, 0.49), 0.315, 0.84)
    barrel = material("Gunmetal", (0.045, 0.052, 0.064), 0.36, 0.78)
    red = material("Hub enamel", (0.46, 0.004, 0.01), 0.3, 0.23)
    polished = material("Machined alloy", (0.52, 0.55, 0.59), 0.195, 0.94)
    disc = material("Brake disc steel", (0.19, 0.195, 0.20), 0.44, 0.84)
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Steel wheel"):
            bpy.data.objects.remove(obj, do_unlink=True)

    def build_side(s, side):
        vertices, faces, indices, smooth = [], [], [], []

        def point(x, r, angle, lateral=0):
            vertices.append(
                (s * x, r * cos(angle) - lateral * sin(angle), r * sin(angle) + lateral * cos(angle))
            )
            return len(vertices) - 1

        def face(points, mat, rounded=False):
            faces.append(points if s > 0 else points[::-1])
            indices.append(mat)
            smooth.append(rounded)

        def lathe(profile, mat, n=48, rounded=True):
            rings = [[point(x, r, tau * i / n) for i in range(n)] for x, r in profile]
            for a, b in itertools.pairwise(rings):
                for j in range(n):
                    face([a[j - 1], a[j], b[j], b[j - 1]], mat, rounded)

        # All dimensions are in metres. Keep the original rolling radius and track.
        # Round each shoulder into the sidewall and turn the bead back
        # behind the alloy lip without changing the contact radius.
        shoulder = [(0.085, 0.189), (0.095, 0.201), (0.100, 0.214),
                    (0.101, 0.231), (0.100, 0.250), (0.098, 0.263),
                    (0.094, 0.273), (0.087, 0.280), (0.079, 0.282)]
        lathe([(-x, r) for x, r in shoulder] + list(reversed(shoulder)), 0, 80)
        for x, r in [(0.100, 0.218), (0.100, 0.248), (0.098, 0.261)]:
            lathe([(x - 0.001, r + 0.002), (x + 0.0013, r), (x - 0.001, r - 0.002)], 1, 80)
        for i in range(40):
            angle = tau * i / 40
            for sign in (-1, 1):
                # The inner and outer blocks are staggered. The outer row
                # curls down the shoulder, leaving three open rain grooves.
                for profile, offset in [
                    ([(0.004, 0.289), (0.026, 0.289), (0.038, 0.288)], 0),
                    ([(0.045, 0.288), (0.076, 0.287), (0.087, 0.284), (0.094, 0.276)], 0.037),
                ]:
                    rows = []
                    for x, radius in profile:
                        start = angle + offset + 1.18 * x
                        rows.append([point(sign * x, r, start + a) for r, a in [
                            (radius - 0.009, -0.006), (radius, 0),
                            (radius, 0.127), (radius - 0.009, 0.133)
                        ]])
                    if sign < 0:
                        rows.reverse()
                    for a, b in itertools.pairwise(rows):
                        for j in range(3):
                            face([a[j], a[j + 1], b[j + 1], b[j]], 1)
                    face(rows[0][::-1], 1)
                    face(rows[-1], 1)
        # Fine raised mould marks follow the sidewall between the bead rings.
        for i in range(80):
            a = tau * i / 80
            rings = [[point(x - drop, r, a + v) for x, r, v in [
                (0.1006, 0.251, 0), (0.0995, 0.258, 0.018),
                (0.0995, 0.258, 0.028), (0.1006, 0.251, 0.010)
            ]] for drop in (0.002, 0)]
            base, crest = rings
            face(crest, 1)
            for j in range(4):
                face([base[j - 1], base[j], crest[j], crest[j - 1]], 1)
        lathe([(-0.088, 0.192), (0.08, 0.192), (0.086, 0.181), (-0.088, 0.181)], 3)
        lathe(
            [(0.073, 0.191), (0.092, 0.2), (0.098, 0.199), (0.100, 0.197),
             (0.100, 0.194), (0.098, 0.192), (0.093, 0.190), (0.092, 0.184), (0.078, 0.181)], 5, 80
        )
        lathe([(0.096, 0.191), (0.097, 0.188), (0.096, 0.186), (0.091, 0.184)], 3, 80)
        lathe([(-0.04, 0.181), (0.025, 0.178), (0.025, 0.005)], 3)
        lathe([(0.025, 0.151), (0.03, 0.146), (0.03, 0.088)], 6, 36)
        for radius in (0.104, 0.131, 0.143):
            lathe([(0.0295, radius + 0.001), (0.0304, radius), (0.0295, radius - 0.001)], 3, 64)
        lathe([(0.021, 0.067), (0.08, 0.069), (0.088, 0.062), (0.088, 0.001)], 3, 32)
        lathe([(0.087, 0.034), (0.097, 0.032), (0.097, 0.025)], 5, 28)
        lathe([(0.095, 0.026), (0.099, 0.024), (0.099, 0.001)], 4, 24)
        lathe([(0.098, 0.020), (0.0997, 0.019), (0.0997, 0.017), (0.098, 0.016)], 5, 36)
        for i in range(6):
            angle = tau * i / 6
            rings = []
            # Two machined shoulders flank a satin recess. The spoke
            # narrows at the waist and flares into the turned outer lip.
            for x, r, width in [
                (0.084, 0.053, 0.020), (0.092, 0.070, 0.022),
                (0.085, 0.102, 0.017), (0.086, 0.137, 0.016),
                (0.094, 0.172, 0.022), (0.089, 0.189, 0.030),
            ]:
                section = [
                    (0, -width + 0.004), (0, -0.48 * width), (-0.003, -0.32 * width),
                    (-0.003, 0.32 * width), (0, 0.48 * width), (0, width - 0.004),
                    (-0.005, width), (-0.027, width), (-0.027, -width), (-0.005, -width)
                ]
                rings.append([point(x + d, r, angle, l) for d, l in section])
            for a, b in itertools.pairwise(rings):
                for j, mat in enumerate((2, 5, 2, 3, 2, 5, 2, 3, 3, 3)):
                    face([a[j - 1], b[j - 1], b[j], a[j]], mat)
            face(rings[0], 3)
            face(rings[-1][::-1], 3)
        for i in range(4):
            angle = tau * (i + 0.5) / 4
            rings = [
                [
                    point(x, 0.045 + radius * cos(tau * j / 6), angle, radius * sin(tau * j / 6))
                    for j in range(6)
                ]
                for x, radius in [(0.087, 0.011), (0.090, 0.010), (0.091, 0.008),
                                  (0.096, 0.008), (0.097, 0.006)]
            ]
            for k, (a, b) in enumerate(itertools.pairwise(rings)):
                for j in range(6):
                    face([a[j - 1], a[j], b[j], b[j - 1]], 3 if k == 0 else 5)
            face(rings[-1], 2)
        data = bpy.data.meshes.new("Sport wheel " + side)
        data.from_pydata(vertices, [], faces)
        for mat in (rubber, tread, alloy, barrel, red, polished, disc):
            data.materials.append(mat)
        for f, idx, rounded in zip(data.polygons, indices, smooth):
            f.material_index = idx
            f.use_smooth = rounded
        for axle, x, y in AXLES:
            obj = bpy.data.objects.new(f"Sport wheel {axle} {side}", data)
            bpy.context.collection.objects.link(obj)
            obj.location = (s * x, y, 0.289)

    build_side(1, "left")
    build_side(-1, "right")
