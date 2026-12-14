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
        lathe(
            [
                (-0.085, 0.189),
                (-0.100, 0.208),
                (-0.101, 0.248),
                (-0.095, 0.275),
                (-0.084, 0.283),
                (0.084, 0.283),
                (0.095, 0.275),
                (0.101, 0.248),
                (0.1, 0.212),
                (0.088, 0.19),
            ],
            0,
            60,
        )
        for x, r in [(0.1, 0.217), (0.101, 0.25), (0.098, 0.266)]:
            lathe([(x - 0.001, r + 0.002), (x + 0.0018, r), (x - 0.001, r - 0.002)], 1)
        for i in range(40):
            angle = tau * i / 40
            for row in (-2, -1, 1, 2):
                # Separate shoulder blocks and inner chevrons leave three open rain grooves.
                lo, hi = (0.044, 0.089) if abs(row) == 2 else (0.004, 0.037)
                sign = 1 if row > 0 else -1
                corners = [
                    (sign * x, angle + a + 0.93 * x)
                    for x, a in [(lo, 0), (lo, 0.129), (hi, 0.129), (hi, 0)]
                ]
                if sign < 0:
                    corners.reverse()
                layers = [[point(x, r, a) for x, a in corners] for r in (0.28, 0.289)]
                base, top = layers
                face(top, 1)
                for j in range(4):
                    face([base[j - 1], base[j], top[j], top[j - 1]], 1)
        lathe([(-0.088, 0.192), (0.08, 0.192), (0.086, 0.181), (-0.088, 0.181)], 3)
        lathe(
            [(0.073, 0.191), (0.092, 0.2), (0.099, 0.199), (0.1, 0.188), (0.092, 0.184), (0.078, 0.181)], 5
        )
        lathe([(-0.04, 0.181), (0.025, 0.178), (0.025, 0.005)], 3)
        lathe([(0.025, 0.151), (0.03, 0.146), (0.03, 0.088)], 6, 36)
        lathe([(0.021, 0.067), (0.08, 0.069), (0.088, 0.062), (0.088, 0.001)], 3, 32)
        lathe([(0.087, 0.034), (0.097, 0.032), (0.097, 0.025)], 5, 28)
        lathe([(0.095, 0.026), (0.099, 0.024), (0.099, 0.001)], 4, 24)
        for i in range(6):
            angle = tau * i / 6
            rings = []
            for x, r, width in [
                (0.089, 0.05, 0.024),
                (0.082, 0.109, 0.016),
                (0.094, 0.171, 0.021),
                (0.087, 0.189, 0.032),
            ]:
                rings.append(
                    [
                        point(x + d, r, angle, l)
                        for d, l in [
                            (0, -width + 0.005),
                            (0, width - 0.005),
                            (-0.006, width),
                            (-0.031, width),
                            (-0.031, -width),
                            (-0.006, -width),
                        ]
                    ]
                )
            for a, b in itertools.pairwise(rings):
                for j in range(6):
                    face([a[j - 1], b[j - 1], b[j], a[j]], 2 if j in (0, 1, 2) else 3)
        for i in range(4):
            angle = tau * (i + 0.5) / 4
            rings = [
                [
                    point(x, 0.045 + 0.007 * cos(tau * j / 6), angle, 0.007 * sin(tau * j / 6))
                    for j in range(6)
                ]
                for x in (0.087, 0.095)
            ]
            for j in range(6):
                face([rings[0][j - 1], rings[0][j], rings[1][j], rings[1][j - 1]], 5)
            face(rings[1], 5)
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
