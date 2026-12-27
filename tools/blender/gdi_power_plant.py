"""Builds the GDI Power Plant body and its turbine.

blender -b --factory-startup --python gdi_power_plant.py -- shape|bake|export <work folder> all|body|damaged|turbine|lights [size]
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402
from gdi_power_plant_spec import (  # noqa: E402
    BODY_PARTS, BREAKS, CONE_BOTTOM, CONE_TOP, D, LAMP_HALF_ANGLE, LAMP_ROWS, LID_HEIGHT, TURBINE_PARTS,
    TURBINE_RIBS, TURBINE_TURN_SECONDS, WALL_TOP, WORKING_LAMPS, base_radius, broken_top, cone_radius,
)

TOWER, RIGHT, LEFT, FRONT = (-D, D, 0), (D, D, 0), (-D, -D, 0), (D, -D, 0)


def polar(center, radius, azimuth, z):
    a = math.radians(azimuth)
    return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)


def wreck(b):
    """Breaks the finished body: chimney top and rubble."""
    rng = random.Random(5)
    for v in b.bm.verts:
        x, y = v.co.x - TOWER[0], v.co.y - TOWER[1]
        r, azimuth = math.hypot(x, y), math.degrees(math.atan2(y, x))
        if v.co.z > 2.8:
            inside = r < 0.345
            v.co.z = broken_top(azimuth) - (0.03 if inside else 0)
            r = cone_radius(v.co.z) - (0.045 if inside else 0)
            v.co.x, v.co.y, _ = polar(TOWER, r, azimuth, 0)
        elif abs(v.co.z - 1.9) < 1e-4 and r < 0.41:
            v.co.z = 1.6
    # Bent rods in the gap and rubble on the ground.
    for azimuth, z, lean in ((-102, 2.32, 0.05), (-74, 2.24, -0.09), (-52, 2.34, 0.08)):
        r = cone_radius(z) - 0.03
        b.tube([polar(TOWER, r, azimuth, z - 0.1), polar(TOWER, r, azimuth + 2, z + 0.16),
                polar(TOWER, r + lean, azimuth + 12, z + 0.33)], 0.012, 3, "pipe")
    for x, y, size, part in ((-1.80, -1.62, 0.13, "concrete"), (-1.55, -1.86, 0.09, "concrete"),
                             (-0.20, -1.30, 0.10, "rim"), (0.18, -1.52, 0.08, "concrete"),
                             (1.78, -1.72, 0.11, "concrete"), (1.86, 0.10, 0.10, "concrete"),
                             (1.62, -1.87, 0.09, "rim"), (-1.33, -1.90, 0.07, "rim"),
                             (-0.50, -0.42, 0.10, "cone"), (-0.36, 0.30, 0.07, "cone")):
        z = 0.06 if abs(x) < 1 and abs(y) < 1 else 0.0
        b.box((x, y, z + size * 0.3), (size, size * 0.8, size * 0.6), part, yaw=rng.uniform(0, 90),
              taper=size * 0.16)


def shards(seed, impact, radius=0.57, count=11):
    """Cuts a disc into the cells of points that lie close together around the impact: straight cracks that spread from it."""
    rng = random.Random(seed)
    points = [(impact[0] + 0.02, impact[1])]
    for i in range(count):
        a, d = math.tau * (i * 0.382 + rng.uniform(-0.05, 0.05)), 0.13 + 0.80 * (i / count) ** 1.3
        x, y = impact[0] + d * math.cos(a), impact[1] + d * math.sin(a)
        if math.hypot(x, y) < radius * 0.93:
            points.append((x, y))
    out = []
    for i, (px, py) in enumerate(points):
        cell = [(radius * math.cos(math.tau * k / 36), radius * math.sin(math.tau * k / 36)) for k in range(36)]
        for j, (qx, qy) in enumerate(points):
            if i == j:
                continue
            nx, ny = qx - px, qy - py
            limit = (qx * qx + qy * qy - px * px - py * py) / 2 - 0.0045 * math.hypot(nx, ny)  # half a crack
            kept = []
            for (ax, ay), (bx, by) in zip(cell, cell[1:] + cell[:1]):
                da, db = ax * nx + ay * ny - limit, bx * nx + by * ny - limit
                if da <= 0:
                    kept.append((ax, ay))
                if da * db < 0:
                    s = da / (da - db)
                    kept.append((ax + (bx - ax) * s, ay + (by - ay) * s))
            cell = kept
        # Points too close to each other only cost triangles.
        cell = [p for p, q in zip(cell, cell[1:] + cell[:1]) if math.dist(p, q) > 0.012]
        if len(cell) > 2:
            out.append((math.dist((px, py), impact), cell))
    return out


def broken_base(b, name, c):
    """A round base with a gap in its rim, broken concrete below it and a lid in pieces. Nothing inside the rim is higher
    than LID_HEIGHT, so that a turbine still fits on it."""
    at, edge, breaks, seed = BREAKS[name]
    first, last = edge[0][0], edge[-1][0]
    tops = {at + d: z * WALL_TOP for d, z in edge}
    angles = sorted(set(tops) | {at + last + (360 + first - last) * i / 24 for i in range(1, 24)})
    floor = LID_HEIGHT - 0.26
    n = len(angles)

    def ring(radius, height):
        return [b.bm.verts.new(polar(c, radius(a), a, height(a))) for a in angles]

    top = lambda a: tops.get(a, WALL_TOP)  # noqa: E731
    rows = [ring(lambda a: 0.86, lambda a: 0.0), ring(lambda a: base_radius(0.5 * top(a)), lambda a: 0.5 * top(a)),
            ring(lambda a: base_radius(top(a)), top), ring(lambda a: 0.575, lambda a: top(a) - 0.012),
            ring(lambda a: 0.575, lambda a: floor)]
    for (lo, hi), part in zip(zip(rows, rows[1:]), ("concrete", "concrete", "torn", "pit")):
        for i in range(n):
            j = (i + 1) % n
            b.face((lo[i], lo[j], hi[j], hi[i]), part)
        for line in (lo, hi):
            for i in range(n if part in ("torn", "pit") else 0):
                b._seam(line[i], line[(i + 1) % n])
    for lo, hi in zip(rows, rows[1:]):
        b._seam(lo[0], hi[0])
        b._seam(lo[n // 2], hi[n // 2])
    b.face(ring(lambda a: 0.575, lambda a: floor), "pit")
    # The rim in pieces. Its ends are cut at a slant, the pieces beside the gap have slipped outwards and down a little.
    profile = [(r, LID_HEIGHT + z) for r, z in ((0.60, -0.07), (0.645, -0.05), (0.66, -0.03), (0.66, 0.02), (0.635, 0.045),
                                                (0.585, 0.045), (0.572, 0.0), (0.572, -0.07))]
    cuts = [last - 1, *breaks, 360 + first + 1]
    for k, (a0, a1) in enumerate(zip(cuts, cuts[1:])):
        gap0, gap1 = (0 if k == 0 else 0.9), (0 if k == len(cuts) - 2 else 0.9)
        steps = max(2, round((a1 - a0) / 14))
        slip = 0.018 if k in (0, len(cuts) - 2) else 0.004
        middle = math.radians(at + (a0 + a1) / 2)
        rings = []
        for i in range(steps + 1):
            s = i / steps
            line = []
            for m, (r, z) in enumerate(profile):
                slant = (2.2 if m in (2, 3, 4) else -1.6) * ((s == 0) * (1 if k % 2 else -1) + (s == 1) * (1 if k % 2 else -1))
                p = polar(c, r, at + a0 + gap0 + (a1 - a0 - gap0 - gap1) * s + slant, z)
                line.append((p[0] + slip * math.cos(middle), p[1] + slip * math.sin(middle), z - (slip * 1.2 * (s if k else 1 - s) if slip > 0.01 else 0)))
            rings.append([b.bm.verts.new(p) for p in line])
        m = len(profile)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(m - 1):
                b.face((lo[i], hi[i], hi[i + 1], lo[i + 1]), "rim")
            b._seam(lo[5], hi[5])
        b.face(rings[0], "torn")
        b.face(rings[-1][::-1], "torn")
        for end in (rings[0], rings[-1]):
            for i in range(m):
                b._seam(end[i], end[(i + 1) % m])
    # The lid: flat pieces of steel. One is gone, those around it hang into the hollow.
    rng = random.Random(seed)
    impact = polar((0, 0), 0.40, at, 0)[:2]
    for i, (far, cell) in enumerate(shards(seed, impact)):
        if i == 0:
            continue
        mx, my = (sum(p[k] for p in cell) / len(cell) for k in (0, 1))
        dx, dy = impact[0] - mx, impact[1] - my
        d = math.hypot(dx, dy) or 1
        tilt = 0.30 * max(0.0, 1 - far / 0.42) + rng.uniform(0.0, 0.022)
        turn = rng.uniform(-0.5, 0.5)
        dx, dy = (dx * math.cos(turn) - dy * math.sin(turn)) / d, (dx * math.sin(turn) + dy * math.cos(turn)) / d
        lean = [((x - mx) * dx + (y - my) * dy) * tilt for x, y in cell]
        high = LID_HEIGHT - rng.uniform(0.0, 0.006) + min(lean)  # its highest point stays below the turbine
        upper = [b.bm.verts.new((c[0] + x, c[1] + y, high - z)) for (x, y), z in zip(cell, lean)]
        lower = [b.bm.verts.new((v.co.x, v.co.y, v.co.z - 0.035)) for v in upper]
        b.face(upper, "lid")
        for k in range(len(cell)):
            j = (k + 1) % len(cell)
            b.face((lower[k], lower[j], upper[j], upper[k]), "shard")
            b._seam(upper[k], upper[j])
        b._seam(upper[0], lower[0])
    # Beams of the frame that carried the lid.
    for off in (-0.13, 0.12):
        a = math.radians(at)
        ends = [(c[0] + off * -math.sin(a) + s * math.cos(a), c[1] + off * math.cos(a) + s * math.sin(a), LID_HEIGHT - 0.10) for s in (-0.10, 0.565)]
        b.beam(*ends, 0.05, 0.06, "shard")


def body(damaged=False):
    b = lib.Builder(BODY_PARTS)
    for name, c in (("right", RIGHT), ("left", LEFT), ("front", FRONT)):
        if damaged and name in BREAKS:
            broken_base(b, name, c)
            continue
        b.lathe(c, [
            (0.86, 0.0, "concrete"), (0.75, 0.4835 * WALL_TOP, "concrete"), (0.645, WALL_TOP, "rim"),
            (0.66, LID_HEIGHT - 0.03, "rim"), (0.66, LID_HEIGHT + 0.02, "rim"), (0.635, LID_HEIGHT + 0.045, "rim"),
            (0.585, LID_HEIGHT + 0.045, "rim"),
            (0.57, LID_HEIGHT, "lid"), (0.0, LID_HEIGHT, "lid"),
        ], 28)
    # Tower: concrete foot, collar and a plain cone.
    b.lathe(TOWER, [
        (0.86, 0.0, "concrete"), (0.62, 0.45, "ledge"), (0.545, 0.45, "collar"), (0.545, 1.06, "collar"),
        (0.60, 1.06, "cone"), (*CONE_BOTTOM, "cone"), (*CONE_TOP, "cone"), (0.325, 2.82, "cone_inside"),
        (0.40, 1.9, "cone_inside"), (0.0, 1.9, "cone_inside"),
    ], 32)
    for i in range(8):
        a = -45 + 22.5 + i * 45
        b.beam(polar(TOWER, 0.52, a, 1.0), polar(TOWER, 0.83, a, 1.06), 0.075, 0.06, "bracket")
        b.beam(polar(TOWER, 0.52, a, 0.6), polar(TOWER, 0.80, a, 0.57), 0.075, 0.06, "bracket")
        # Plain hexagonal rods; their ribs are painted.
        x, y, _ = polar(TOWER, 0.735, a, 0)
        b.lathe((x, y, 0.59), [(0.055, 0.0, "insulator"), (0.055, 0.43, "insulator")], 6)
    # Door and louvres on the collar, on the two sides the player sees.
    for a, w in ((-92, 0.22), (0, 0.26)):
        c = polar(TOWER, 0.55, a, 0.76)
        b.box(c, (0.07, w, 0.42), "bracket", yaw=a, floor=True)
    # Plaza between the round bases.
    h = 1.06
    b.prism([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)],
            [(-h + 0.03, -h + 0.03, 0.06), (h - 0.03, -h + 0.03, 0.06), (h - 0.03, h - 0.03, 0.06),
             (-h + 0.03, h - 0.03, 0.06)], "plaza")
    # Covered passage from the tower to the first turbine: falls from the ledge below the collar to just under the lid.
    def block(half, z0, z1, taper=0.0):
        """Four corners of a level that lies at z0 at the tower and at z1 at the turbine."""
        x, y = 0.65 - taper, half - taper
        return [(-x, D - y, z0), (x, D - y, z1), (x, D + y, z1), (-x, D + y, z0)]

    b.prism(block(0.31, 0, 0), block(0.31, 0.40, LID_HEIGHT - 0.10), "concrete")
    b.prism(block(0.37, 0.40, LID_HEIGHT - 0.10), block(0.37, 0.47, LID_HEIGHT - 0.03, 0.015), "roof", floor=True)
    # Switch cabinet between the tower and the left base, with its feed lines.
    b.box((-1.22, 0.06, 0.23), (0.46, 0.5, 0.46), "cabinet", taper=0.02)
    b.box((-1.22, 0.06, 0.475), (0.36, 0.4, 0.03), "roof", taper=0.01)
    for (x, y), z in (((-1.86, 0.78), 0.98), ((-1.80, 0.42), 0.66)):
        b.tube([(x, y, 0), (x, y, z - 0.04)], 0.027, 6, "pipe")
        b.lathe((x, y, z), [(0.0, -0.06, "pipe"), (0.055, -0.03, "pipe"), (0.055, 0.03, "pipe"),
                            (0.0, 0.06, "pipe")], 6)
    b.tube([(-1.86, 0.78, 0.98), (-1.5, 0.92, 0.98)], 0.024, 6, "pipe")
    b.tube([(-1.80, 0.42, 0.66), (-1.42, 0.62, 0.66)], 0.024, 6, "pipe")
    # Hub with four pipes and pairs of cables.
    b.box((0, 0, 0.13), (0.66, 0.66, 0.14), "hub", taper=0.03)
    b.box((0, 0, 0.27), (0.56, 0.56, 0.14), "hub", taper=0.09)
    b.lathe((0, 0, 0.33), [(0.15, 0.0, "dome"), (0.14, 0.05, "dome"), (0.09, 0.09, "dome"),
                           (0.0, 0.105, "dome")], 14)
    q = math.sqrt(0.5)
    for sx, sy, r, reach in ((1, 1, 0.052, 0.92), (-1, -1, 0.052, 0.92), (-1, 1, 0.10, 1.0)):
        pts = [(sx * q * d, sy * q * d, z) for d, z in ((0.26, 0.22), (reach, 0.22))]
        b.tube(pts, r, 8, "pipe")
        for d in ((0.5, 0.62) if r < 0.1 else (0.45, 0.55, 0.65)):
            b.tube([(sx * q * d, sy * q * d, 0.22), (sx * q * (d + 0.05), sy * q * (d + 0.05), 0.22)],
                   r * 1.35, 8, "pipe", cap=True)
    for s in (1, -1):
        for off in (-0.045, 0.045):
            # From the hub's front sides down to the plaza.
            pts = []
            for d, z in ((0.25, 0.26), (0.36, 0.31), (0.44, 0.24), (0.46, 0.06)):
                x, y = (d, -0.12 + off) if s == 1 else (0.12 + off, -d)
                pts.append((x, y, z))
            b.tube(pts, 0.019, 5, "cable")
    if damaged:
        wreck(b)
    return b.finish("gdi_power_plant_damaged" if damaged else "gdi_power_plant")


def damaged_body():
    return body(damaged=True)


def turbine():
    """Stands on a lid; origin in the middle of the lid."""
    b = lib.Builder(TURBINE_PARTS)
    b.lathe((0, 0, 0), [
        (0.565, 0.0, "shell"), (0.55, 0.10, "shell"), (0.48, 0.23, "shell"), (0.345, 0.33, "shell_top"),
        (0.27, 0.33, "glow"), (0.262, 0.43, "glow"), (0.195, 0.462, "glow"),
    ], 24)
    b.lathe((0, 0, 0), [(0.20, 0.44, "cap"), (0.205, 0.65, "cap"), (0.165, 0.71, "cap"), (0.0, 0.725, "cap")], 16)
    for i in range(TURBINE_RIBS):
        b.ridge((0, 0, 0), 360 / TURBINE_RIBS * i, 0.055, [(0.35, 0.32), (0.325, 0.485), (0.19, 0.52)],
                [(0.262, 0.32), (0.255, 0.425), (0.19, 0.455)], "rib")
    return b.finish("gdi_power_plant_turbine")


def spin(obj):
    """The whole turbine turns clockwise seen from above, as in GAPOWR_B."""
    obj.rotation_mode = "XYZ"
    scene = bpy.context.scene
    scene.render.fps, scene.frame_start, scene.frame_end = 30, 0, round(30 * TURBINE_TURN_SECONDS)
    for frame, turn in ((0, 0), (scene.frame_end, -1)):
        obj.rotation_euler.z = turn * math.tau
        obj.keyframe_insert("rotation_euler", index=2, frame=frame)
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"


def lights(damaged=False):
    """Glow strips just in front of the tower lamps, for shaders/entities/ChaseLights.gdshader.
    U runs across a lamp and its flare. V is the row number (0 = bottom) plus the height in the strip."""
    b = lib.Builder(["light"])
    uv = b.bm.loops.layers.uv.new("UVMap")
    half, segs = 3 * LAMP_HALF_ANGLE, 4
    for row, (z, azimuths) in enumerate(LAMP_ROWS):
        for index, azimuth in enumerate(azimuths):
            if damaged and (row, index) not in WORKING_LAMPS:
                continue
            columns = []
            for i in range(segs + 1):
                a = azimuth - half + 2 * half * i / segs
                columns.append([b.bm.verts.new(polar(TOWER, cone_radius(z + dz) + 0.012, a, z + dz)) for dz in (-0.04, 0.04)])
            for i in range(segs):
                f = b.face((columns[i][0], columns[i + 1][0], columns[i + 1][1], columns[i][1]), "light")
                for loop, (u, v) in zip(f.loops, ((i, 0.02), (i + 1, 0.02), (i + 1, 0.98), (i, 0.98))):
                    loop[uv].uv = (u / segs, row + v)
    return b.finish("lights")


def main():
    mode, work, only = sys.argv[sys.argv.index("--") + 1:][:3]
    size = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 2048
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if mode == "export" and only in ("all", "lights"):
        for damaged, suffix in ((False, ""), (True, "_damaged")):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            obj = lights(damaged)
            lib.report(obj)
            obj.data.attributes.remove(obj.data.attributes["part"])
            lib.export([obj], os.path.join(work, f"gdi_power_plant_lights{suffix}.glb"))
    targets = [
        (body, "body", size, True), (damaged_body, "damaged", size, True), (turbine, "turbine", size // 4, False),
    ]
    lib.pipeline(mode, work, [t for t in targets if only in ("all", t[1])], size,
                 lambda obj, name: spin(obj) if name == "turbine" else None, animated=("turbine",))


main()
