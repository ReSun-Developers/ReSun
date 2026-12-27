"""Builds the Nod Power Plant.

blender -b --factory-startup --python nod_power_plant.py -- shape|bake|export <work folder> all|body|damaged|lights [size]
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402
from nod_power_plant_spec import (  # noqa: E402
    BITE, CONE_BOTTOM, CONE_TOP, DEAD_LAMPS, FIN_THICKNESS, FINS, LAMP_AZIMUTHS, LAMP_HALF_ANGLE, LAMP_ROWS, PARTS, PLATE,
    PLATE_EDGE, PLATE_RADIUS, PLATE_TOP, RING_BOTTOM, SPLIT, TOWER, cone_radius, plate_edge,
)

SEGS = 32
RINGS = [(0.655, RING_BOTTOM), (0.715, 2.53), (0.725, 2.60), (0.685, 2.665), (0.715, 2.70), (0.71, 2.775), (0.65, 2.835)]
HOSE = [(1.28, 0.80, 0.98), (1.52, 0.80, 0.98), (1.69, 0.74, 0.84), (1.77, 0.62, 0.60), (1.79, 0.40, 0.36),
        (1.75, 0.14, 0.20), (1.65, -0.12, 0.15), (1.46, -0.30, 0.16)]


def polar(radius, azimuth, z, center=TOWER):
    a = math.radians(azimuth)
    return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)


def smooth(points, steps):
    """Points along a rounded line through the given ones (Catmull-Rom)."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [p[-2]]


def slab(b, outline, azimuth, thickness, part):
    """Upright plate in a plane through the tower's axis; outline: (radius, z), counter-clockwise."""
    a = math.radians(azimuth)
    side = np.array((-math.sin(a), math.cos(a), 0)) * thickness / 2
    rings = []
    for s in (-1, 1):
        rings.append([b.bm.verts.new(np.array(polar(r, azimuth, z)) + s * side) for r, z in outline])
    right, left = rings
    n = len(outline)
    b.face(right, part)
    b.face(left[::-1], part)
    for i in range(n):
        j = (i + 1) % n
        b.face((right[j], right[i], left[i], left[j]), part)
        for ring in rings:
            b._seam(ring[i], ring[j])
        b._seam(right[i], left[i])


def fins(b, damaged):
    for name, (azimuth, height, tip) in FINS.items():
        inner = 0.62
        slope = height / (tip - 0.93)
        if damaged and name in ("left", "front", "far_left"):
            # Broken off beyond the plate; the last piece lies on the ground.
            cut = {"left": 2.16, "front": 1.86, "far_left": 1.42}[name]
            z = (tip - cut) * slope
            slab(b, [(inner, 0.02), (cut - 0.10, 0.02), (cut + 0.07, 0.45 * z), (cut - 0.03, z), (inner, (tip - inner) * slope)],
                 azimuth, FIN_THICKNESS, "fin")
            if name != "far_left":
                slab(b, [(cut + 0.10, 0.0), (tip - 0.02, 0.0), (cut + 0.16, 0.7 * z)], azimuth + 6, FIN_THICKNESS, "fin")
        else:
            slab(b, [(inner, 0.0), (tip, 0.0), (inner, (tip - inner) * slope)], azimuth, FIN_THICKNESS, "fin")


def split_chimney(b, profile):
    """The tower as one straight shell with a jagged gap through its wall. profile as for Builder.lathe."""
    heights = [z for z, _, _ in SPLIT]
    foot, left = SPLIT[0][0], 18  # the gap is between the columns 18 and 19
    rows = [[polar(r, lib.BACK + 360 / SEGS * i, z) for i in range(SEGS)] for r, z, _ in profile]
    rows = [[b.bm.verts.new(p) for p in (ring if profile[k][0] else ring[:1])] for k, ring in enumerate(rows)]
    # The sides of the gap have points at all its corners. sides[k]: from profile point k to the next.
    sides, broken = {left: [], left + 1: []}, {left: [], left + 1: []}
    for k, ((r0, z0, _), (r1, z1, _)) in enumerate(zip(profile, profile[1:])):
        cuts = [z for z in heights if min(z0, z1) + 0.02 < z < max(z0, z1) - 0.02]
        for column, at in ((left, 1), (left + 1, 2)):
            line = [(z0, rows[k][column % len(rows[k])])]
            for z in cuts if z1 > z0 else cuts[::-1]:
                r = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
                if z == foot and column == left + 1:
                    line.append((z, next(v for h, v in sides[left][k] if h == z)))
                else:
                    line.append((z, b.bm.verts.new(polar(r, 0, z))))
            line.append((z1, rows[k + 1][column % len(rows[k + 1])]))
            for (z, v), r in ((e, r0 + (r1 - r0) * ((e[0] - z0) / (z1 - z0) if z1 != z0 else 0)) for e in line[:-1]):
                if z >= foot:
                    v.co = polar(r, float(np.interp(z, heights, [row[at] for row in SPLIT])), z)
                    broken[column].append(v)
            sides[column].append(line)
    for k, (_, _, part) in enumerate(profile[:-1]):
        lo, hi = rows[k], rows[k + 1]
        for i in range(SEGS):
            j = (i + 1) % SEGS
            right = [v for _, v in sides[j][k]] if j in sides else [lo[j % len(lo)], hi[j % len(hi)]]
            back = [v for _, v in sides[i][k]] if i in sides else [lo[i % len(lo)], hi[i % len(hi)]]
            if i == left:
                # Only the part below the foot of the gap is closed.
                right = [v for z, v in sides[j][k] if z <= foot]
                back = [v for z, v in sides[i][k] if z <= foot]
            corners = list(dict.fromkeys(right + back[::-1]))
            if len(corners) > 2:
                b.face(corners, part)
        turn = 0.0
        if k:
            a, c, d = profile[k - 1], profile[k], profile[k + 1]
            turn = math.atan2(d[1] - c[1], d[0] - c[0]) - math.atan2(c[1] - a[1], c[0] - a[0])
            turn = abs((turn + math.pi) % math.tau - math.pi)
        if len(lo) > 1 and (turn > math.radians(40) or (k and part != profile[k - 1][2])):
            for i in range(SEGS):
                b._seam(lo[i], lo[(i + 1) % SEGS])
        b._seam(lo[0], hi[0])
    # The broken faces of the wall, from the foot of the gap over the rings and down inside.
    for column, order in ((left, 1), (left + 1, -1)):
        outline = broken[column][::order]
        b.face(outline, "wall")
        for u, v in zip(outline, outline[1:] + outline[:1]):
            b._seam(u, v)


def wreck(b):
    """Tears the plate and leaves rubble."""
    rng = random.Random(3)
    part = b.part
    names = {i: n for n, i in b.ids.items()}
    plate = {v for f in b.bm.faces if names[f[part]] == "plate" for v in f.verts}
    for v in plate:
        x, y = v.co.x - PLATE[0], v.co.y - PLATE[1]
        r, azimuth = math.hypot(x, y), math.degrees(math.atan2(y, x))
        off = abs((azimuth - BITE[0] + 180) % 360 - 180)
        if r > 1.0 and off < BITE[1]:
            k = plate_edge(azimuth) / PLATE_RADIUS
            v.co.x, v.co.y = PLATE[0] + x * k, PLATE[1] + y * k
            v.co.z += (0.14 * math.sin(azimuth * 0.45) - 0.05) * (1 - off / BITE[1])
    for x, y, size, kind in ((-1.62, -1.30, 0.12, "plate"), (-1.28, -1.62, 0.09, "plate"), (-1.80, -0.72, 0.08, "fin"),
                             (1.62, -1.10, 0.10, "ring"), (1.78, -0.72, 0.07, "ring"), (0.70, -0.62, 0.08, "tower"), (0.45, -1.78, 0.09, "leg"), (1.02, -1.60, 0.07, "fin"), (-0.40, -1.86, 0.07, "plate")):
        on_plate = math.hypot(x - PLATE[0], y - PLATE[1]) < 1.2
        b.box((x, y, size * 0.25 + (0.68 if on_plate else 0)), (size, size * 0.75, size * 0.5), kind, yaw=rng.uniform(0, 90), taper=size * 0.16)


def body(damaged=False):
    b = lib.Builder(PARTS)
    tower = (*TOWER, 0)
    r1 = CONE_TOP[0]
    shell = [
        (1.17, 0.0, "foot"), (1.13, 0.40, "foot"), (1.02, 0.56, "foot"), (*CONE_BOTTOM, "tower"),
        (cone_radius(1.45), 1.45, "tower"), (*CONE_TOP, "band"), (r1 + 0.005, RING_BOTTOM, "ring"),
        *[(r, z, "ring") for r, z in RINGS[1:]], (0.585, 2.845, "ring"), (0.55, 2.80, "inside"), (0.60, 1.75, "inside"),
        (0.0, 1.75, "inside"),
    ]
    if damaged:
        split_chimney(b, shell)
    else:
        b.lathe(tower, shell, SEGS)
    # The plate, a very flat cone, on a drum set back in its shadow.
    c = (*PLATE, 0)
    b.lathe(c, [
        (1.38, 0.0, "under"), (1.38, 0.50, "under"), (1.60, 0.545, "plate"), (PLATE_RADIUS, 0.565, "plate"),
        (PLATE_RADIUS, PLATE_EDGE, "plate"), (1.60, 0.635, "plate"), (1.25, 0.665, "plate"), (0.52, PLATE_TOP, "plate"),
    ], 40)
    fins(b, damaged)
    # Machine housings under the edge.
    for azimuth, r, size in ((-57, 1.42, (0.42, 0.74, 0.50)), (-112, 1.40, (0.40, 0.56, 0.44))):
        x, y, _ = polar(r, azimuth, 0, PLATE)
        b.box((x, y, size[2] / 2), size, "leg", yaw=azimuth, taper=0.05)
    # Ventilation box on the plate and the dark box where the hose ends.
    x, y, _ = polar(1.22, -100, 0, PLATE)
    b.box((x, y, 0.69), (0.24, 0.34, 0.07), "leg", yaw=-100, taper=0.03)
    b.box((1.33, -0.37, 0.21), (0.34, 0.40, 0.42), "box", yaw=-45, taper=0.02)
    # Thick pipe: out of the plate, then level towards the back, with two sleeves.
    pipe = smooth([(1.02, 0.02, 0.62), (1.05, 0.10, 0.84), (1.10, 0.28, 0.97), (1.14, 0.55, 1.0)], 2) + [np.array((1.24, 1.34, 1.02))]
    b.tube(pipe, 0.115, 10, "pipe")
    for y0, y1, r in ((0.56, 0.98, 0.155), (1.18, 1.40, 0.15)):
        ends = [(1.14 + (y - 0.55) * 0.127, y, 1.0 + (y - 0.55) * 0.025) for y in (y0, y1)]
        b.tube(ends, r, 10, "sleeve", cap=True)
    b.lathe((1.02, 0.02, 0.66), [(0.19, 0.0, "sleeve"), (0.17, 0.05, "sleeve"), (0.11, 0.06, "sleeve")], 10)
    # Ribbed hose from the sleeve over the edge down to the box; its ribs are painted.
    b.tube(smooth(HOSE, 2), 0.125, 10, "hose")
    # Thin pale lines beside it and on the tower.
    b.tube(smooth([(1.46, 0.98, 0.70), (1.62, 0.98, 0.98), (1.90, 0.78, 0.86), (1.94, 0.60, 0.52)], 2), 0.026, 5, "conduit")
    b.tube([(1.36, -0.16, 0.62), (1.62, -0.24, 0.60), (1.72, -0.30, 0.36), (1.60, -0.42, 0.32), (1.46, -0.46, 0.32)], 0.028, 5, "conduit")
    b.tube([polar(cone_radius(z) + 0.055, a, z) for a, z in ((-122, 1.98), (-104, 0.62))], 0.024, 5, "conduit")
    b.tube([polar(cone_radius(z) + 0.055, -55, z) for z in (1.58, 0.62)], 0.022, 5, "conduit")
    # Conduit that stands off the tower on the right.
    top = [polar(0.62, 62, 2.42), polar(0.83, 62, 2.42), polar(1.17, 62, 0.86)]
    if damaged:
        top = [polar(1.02, 60, 1.62), polar(1.17, 62, 0.86)]
    b.tube([*top, polar(1.17, 62, 0.64)], 0.032, 4, "conduit")
    # Curved black feed pipe at the foot of the tower.
    b.tube(smooth([polar(0.90, -72, 0.92), polar(1.08, -72, 0.95), polar(1.17, -72, 0.84), polar(1.18, -72, 0.64)], 2), 0.055, 7, "box")
    if damaged:
        wreck(b)
    return b.finish("nod_power_plant_damaged" if damaged else "nod_power_plant")


def damaged_body():
    return body(damaged=True)


def lights(damaged=False):
    """Glow strips in front of the tower lamps and a shell around the rings, for ChaseLights.gdshader.
    Strips: U runs across a lamp and its flare, V is the row (0 = bottom) plus the height in the strip.
    Shell: U is 3 where it dims the rings, falling to 2 (nothing) next to the damaged gap."""
    b = lib.Builder(["light"])
    uv = b.bm.loops.layers.uv.new("UVMap")
    for row, z in enumerate(LAMP_ROWS):
        for column, azimuth in enumerate(LAMP_AZIMUTHS):
            if damaged and (row, column) in DEAD_LAMPS:
                continue
            half, r = 3 * LAMP_HALF_ANGLE, 0.012
            v = [b.bm.verts.new(polar(cone_radius(z + dz) + r, azimuth + da * half, z + dz))
                 for dz, da in ((-0.05, -1), (-0.05, 1), (0.05, 1), (0.05, -1))]
            f = b.face(v, "light")
            for loop, (u, w) in zip(f.loops, ((0, 0.02), (1, 0.02), (1, 0.98), (0, 0.98))):
                loop[uv].uv = (u, row + w)
    first = len(b.bm.faces)
    b.lathe((*TOWER, 0), [(r + 0.010, z, "light") for r, z in RINGS] + [(0.585, 2.856, "light"), (0.54, 2.805, "light")], SEGS)
    b.bm.faces.ensure_lookup_table()
    gap = (SPLIT[-1][1] + SPLIT[-1][2]) / 2

    def dims(vert):
        off = math.degrees(math.atan2(vert.co.y - TOWER[1], vert.co.x - TOWER[0])) - gap
        return min(1.0, max(0.0, (abs((off + 180) % 360 - 180) - 25) / 12)) if damaged else 1.0

    for f in b.bm.faces[first:]:
        for loop in f.loops:
            loop[uv].uv = (2 + dims(loop.vert), 0.5)
    empty = [f for f in b.bm.faces[first:] if all(loop[uv].uv.x < 2.001 for loop in f.loops)]
    for f in empty:
        b.bm.faces.remove(f)
    return b.finish("lights")


def save_hose(work):
    """The painter needs the line of the hose for its ribs."""
    os.makedirs(work, exist_ok=True)
    np.save(os.path.join(work, "hose.npy"), np.array(smooth(HOSE, 60)))


def main():
    mode, work, only = sys.argv[sys.argv.index("--") + 1:][:3]
    size = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 2048
    if mode == "export" and only in ("all", "lights"):
        for damaged, suffix in ((False, ""), (True, "_damaged")):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            obj = lights(damaged)
            lib.report(obj)
            obj.data.attributes.remove(obj.data.attributes["part"])
            lib.export([obj], os.path.join(work, f"nod_power_plant_lights{suffix}.glb"))
    save_hose(work)
    targets = [(body, "body", size, True), (damaged_body, "damaged", size, True)]
    lib.pipeline(mode, work, [t for t in targets if only in ("all", t[1])], size)


main()
