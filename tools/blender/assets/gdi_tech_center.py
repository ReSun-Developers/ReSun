"""GDI Tech Center (GATECH), 3x2 cells: a low hall with a three-sided plan in a steel frame, a geodesic dome and two tall fins.

Every place was measured in the original sprite: the long side of the triangle runs behind the dome, which stands half on the roof
and half on a round drum behind it. Frame, siding, slats, ribs, fins and the owner's colour are the sprite's; the hatch that
overhangs the edge, the clamps and the two pillars (flat steel plates with two windows, held by a rod) follow Rewire, the door between
the fins and the round vents other fan models. In the original only the dome glows; the wall on the right moves only during the
buildup, where its five slots open one after the other."""
import math
import random

from buildup_poses import Bone, disc, late, mix, ramp
from gdi_component_tower import concrete, dirt, grooves, plaster, prune, solid, torn, wounds
from gdi_construction_yard import bevelled, coat, holed, ragged

NAME = "gdi_tech_center"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_tech_center_art.tres"
SIZE = {"": 2048, "damaged": 2048, "arc": 256, "arc_damaged": 256}
VARIANTS = ("", "damaged", "arc", "arc_damaged")
PARTS = ["wall", "roof", "sand", "frame", "panel", "slat", "steel", "dark", "pad", "team", "strut", "window", "torn", "inner", "spark", "lamp", "drum", "post"]
BEVEL = 0.013
SHARP = 28.0
# The dome glows up and down once in 2.13 s (8 pictures of 4 ticks): a shell dims its panels, a soft light brightens them.
CYCLE = 32 / 15
CHASE = {"seconds": CYCLE, "steps": 8, "row_delay": 0, "energy": 0.55, "dim": 0.42, "warm": (0.9, 0.75, 0.4), "flash": (1.0, 0.9, 0.62), "pale": (1.0, 0.86, 0.55),
         "flare": (0.55, 0.45, 0.22), "deep": (0.5, 0.38, 0.15)}

# Outlines from above: the foot, and the roof with its long slopes at both ends.
FOOT = [(2.50, -1.62), (2.50, 1.97), (2.22, 1.90), (1.10, 1.15), (0.0, 0.40), (-1.10, -0.38), (-2.35, -1.36), (-2.35, -1.62)]
TOP = [(2.44, -1.56), (2.44, 1.17), (2.20, 1.06), (1.10, 0.42), (0.0, -0.235), (-1.10, -0.915), (-1.72, -1.34), (-1.72, -1.56)]
MID, EAVE, ROOF = 0.46, 1.03, 1.06
BAY = -0.02  # y where the windows end and the grey plate begins
DOME, R = (0.845, 0.29, ROOF + 0.10), 1.05
FINS = (0.49, -0.26)  # the first one is nearer to the corner
FIN_Y = -1.98
DOOR = 0.115  # x of the door between the fins
SLOTS = [0.25 + 0.225 * i for i in range(5)]
HOLE = (0.76, -0.50, 0.42)  # direction of the wound in the dome


def grown(outline, by):
    """The outline moved outwards by a distance."""
    n, lines, out = len(outline), [], []
    for i in range(n):
        (ax, ay), (bx, by_) = outline[i], outline[(i + 1) % n]
        d = math.hypot(bx - ax, by_ - ay)
        nx, ny = (by_ - ay) / d, -(bx - ax) / d
        lines.append((nx, ny, nx * ax + ny * ay + by))
    for i in range(n):
        (a, c, e), (f, g, h) = lines[i - 1], lines[i]
        det = a * g - c * f
        out.append(((e * g - c * h) / det, (a * h - e * f) / det))
    return out


def sweep(b, outline, profile, part, gap=None):
    """Bar along a closed outline; profile is its section as (distance outwards, z). gap: (index, from, to) leaves a hole in
    the side that starts at that point, between two shares of its length."""
    rows = list(zip(*[[(x, y, z) for x, y in grown(outline, out)] for out, z in profile]))
    if gap:
        i, s0, s1 = gap
        a, c = rows[i], rows[(i + 1) % len(rows)]
        cut = [[tuple(mix(p[k], q[k], s) for k in range(3)) for p, q in zip(a, c)] for s in (s0, s1)]
        rows = [cut[1]] + [rows[(i + 1 + k) % len(rows)] for k in range(len(rows))] + [cut[0]]
    else:
        rows.append(rows[0])
    with solid(b):
        b.loft([list(r) for r in rows], part, floor=bool(gap), cap=bool(gap))


def boards(b, p0, p1, q0, q1, count, out, part, proud=0.035):
    """Lapped siding between a lower line p0-p1 and an upper line q0-q1; out points away from the wall."""
    at = lambda s, t, d: tuple(mix(mix(p0[k], p1[k], s), mix(q0[k], q1[k], s), t) + out[k] * d for k in range(3))  # noqa: E731
    for i in range(count):
        t0, t1 = i / count, (i + 1) / count
        with solid(b):
            b.loft([[at(s, t0, -0.03), at(s, t0, proud), at(s, t1, 0.004), at(s, t1, -0.03)] for s in (0, 1)], part)


def rod(b, p, q, w, part, up=None):
    """Bar with a square section, w wide, along p-q."""
    b.beam(p, q, w, up or w, part)


# --- Dome


def geodesic():
    """Directions of the corners of a dome made of 40 triangles, and the triangles."""
    s5 = 1 / math.sqrt(5)
    tops = [(0, 0, 1.0)] + [(2 * s5 * math.cos(math.radians(72 * i)), 2 * s5 * math.sin(math.radians(72 * i)), s5) for i in range(5)]
    tops += [(2 * s5 * math.cos(math.radians(72 * i + 36)), 2 * s5 * math.sin(math.radians(72 * i + 36)), -s5) for i in range(5)]
    big = [(0, 1 + i, 1 + (i + 1) % 5) for i in range(5)]
    for i in range(5):
        big += [(1 + i, 6 + i, 1 + (i + 1) % 5), (6 + i, 6 + (i + 1) % 5, 1 + (i + 1) % 5)]
    yaw = math.radians(9)
    points, index, faces = [], {}, []

    def corner(p):
        d = math.sqrt(sum(v * v for v in p))
        x, y, z = (v / d for v in p)
        x, y = x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)
        key = (round(x, 4), round(y, 4), round(z, 4))
        if key not in index:
            index[key] = len(points)
            points.append((x, y, max(z, 0.0)))
        return index[key]

    for t in big:
        a, c, e = (tops[i] for i in t)
        ac, ce, ea = (tuple((p[k] + q[k]) / 2 for k in range(3)) for p, q in ((a, c), (c, e), (e, a)))
        for tri in ((a, ac, ea), (ac, c, ce), (ea, ce, e), (ac, ce, ea)):
            if min(p[2] for p in tri) > -0.01:
                faces.append(tuple(corner(p) for p in tri))
    return points, faces


def missing(points, faces):
    d = math.sqrt(sum(v * v for v in HOLE))
    return {i for i, f in enumerate(faces) if sum(sum(points[c][k] for c in f) / 3 * HOLE[k] / d for k in range(3)) > 0.865}


def on_dome(p, r=R):
    return tuple(DOME[k] + p[k] * r for k in range(3))


def dome(b, damaged):
    import numpy as np

    points, faces = geodesic()
    gone = missing(points, faces) if damaged else set()
    b.bone = "collar"
    x, y, z = DOME
    b.lathe((x, y, 0), [(R + 0.075, 0.02, "drum"), (R + 0.075, MID, "frame"), (R + 0.10, MID, "frame"), (R + 0.10, MID + 0.07, "frame"), (R + 0.075, MID + 0.07, "drum"), (R + 0.075, ROOF - 0.03, "steel"), (R + 0.085, ROOF - 0.03, "steel"), (R + 0.085, ROOF + 0.035, "steel"), (R + 0.055, z - 0.005, "steel"), (R - 0.03, z + 0.0, "steel")], 20)
    b.bone = "panels"
    sides = {}
    for i, f in enumerate(faces):
        for j in range(3):
            sides.setdefault(tuple(sorted((f[j], f[(j + 1) % 3]))), []).append(i)
        tri = [np.array(on_dome(points[c])) for c in f]
        if i not in gone:
            for part, order, r in (("team", tri, 1.0), ("inner", tri[::-1], 0.965)):
                if part == "team" or damaged:
                    vs = [b.bm.verts.new(np.array(DOME) + (p - np.array(DOME)) * r) for p in order]
                    b.face(vs, part)
                    for j in range(3):
                        b._seam(vs[j], vs[(j + 1) % 3])
    rng = random.Random(12)
    if damaged:
        # Teeth of broken plate along the rim of the hole.
        for (u, v), near in sides.items():
            inside = [i for i in near if i in gone]
            if len(inside) != 1 or len(near) < 2:
                continue
            middle = sum(np.array(on_dome(points[c])) for c in faces[inside[0]]) / 3
            p, q = np.array(on_dome(points[u])), np.array(on_dome(points[v]))
            for s0, s1, h in ((0.0, 0.45, rng.uniform(0.25, 0.6)), (0.4, 1.0, rng.uniform(0.2, 0.5))):
                a, c = p + (q - p) * s0, p + (q - p) * s1
                tip = (a + c) / 2 + (middle - (a + c) / 2) * h
                n = np.cross(c - a, tip - a)
                tri = [a, c, tip] if np.dot(n, middle - np.array(DOME)) > 0 else [c, a, tip]
                b.face([b.bm.verts.new(t) for t in tri], "team")
        b.bone = "collar"
        b.lathe((x, y, 0), [(R - 0.02, ROOF + 0.02, "torn"), (0, ROOF + 0.02, "torn")], 12)
        b.lathe((x, y, 0), [(0.34, ROOF + 0.02, "dark"), (0.30, ROOF + 0.35, "steel"), (0.17, ROOF + 0.40, "dark"), (0.17, ROOF + 0.62, "steel"), (0.24, ROOF + 0.66, "steel"),
                            (0.20, ROOF + 0.76, "dark"), (0, ROOF + 0.80, "dark")], 10)
    b.bone = "cage"
    lost = set()
    for (u, v), near in sides.items():
        p, q = np.array(on_dome(points[u], R + 0.002)), np.array(on_dome(points[v], R + 0.002))
        n = (p + q) / 2 - np.array(DOME)
        n /= np.linalg.norm(n)
        pieces = [(p, q)]
        if all(i in gone for i in near):
            lost.add((u, v))
            pieces = [(p, p + (q - p) * rng.uniform(0.12, 0.42) - n * 0.03), (q, q + (p - q) * rng.uniform(0.12, 0.42) - n * 0.05)]
        for p, q in pieces:
            d = (q - p) / np.linalg.norm(q - p)
            side = np.cross(d, n)
            rings = [[c - side * 0.040 - n * 0.02, c + side * 0.040 - n * 0.02, c + side * 0.026 + n * 0.032, c - side * 0.026 + n * 0.032] for c in (p, q)]
            with solid(b):
                b.loft(rings, "strut", floor=len(pieces) > 1, cap=len(pieces) > 1)
    for i, p in enumerate(points):
        if p[2] < 0.01 or i == 0:
            continue
        if sum(i in e for e in lost) > 3:
            continue
        turn = math.degrees(math.atan2(p[1], p[0]))
        with b.at(loc=on_dome(p), rot=(0, math.degrees(math.acos(p[2])), turn)):
            b.lathe((0, 0, 0), [(0.070, 0.0, "strut"), (0.052, 0.050, "strut"), (0, 0.055, "strut")], 6)


def apex(b):
    with b.at(loc=on_dome((0, 0, 1.0))):
        b.lathe((0, 0, 0), [(0.105, -0.01, "strut"), (0.095, 0.045, "strut"), (0.05, 0.055, "steel"), (0.045, 0.13, "steel"), (0, 0.15, "steel")], 8)


# --- Hall


def face_x(y, z):
    """x of the side towards +X."""
    return mix(FOOT[0][0], TOP[0][0], max(0.0, z - MID) / (EAVE - MID))


def hall(b, damaged):
    b.bone = "walls"
    # Plain sides at the back; the two sides the player sees are built up below.
    for i in range(1, 7):
        (ax, ay), (cx, cy), (dx, dy), (ex, ey) = FOOT[i], FOOT[i + 1], TOP[i], TOP[i + 1]
        quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (cx, cy, MID), (ax, ay, MID)], [(ax, ay, MID), (cx, cy, MID), (ex, ey, EAVE), (dx, dy, EAVE)]]
        if i == 1:  # the long slope of the grey plate starts at the ground
            quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (cx, cy, 0.10), (ax, ay, 0.10)], [(ax, ay, 0.10), (cx, cy, 0.10), (ex, ey, EAVE), (dx, dy, EAVE)]]
        elif i == 2:
            quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (cx, cy, MID), (ex, ey, EAVE), (dx, dy, EAVE), (ax, ay, 0.10)]]
        for quad in quads:
            vs = [b.bm.verts.new(p) for p in quad]
            b.face(vs, "wall")
            for j in range(len(vs)):
                b._seam(vs[j], vs[(j + 1) % len(vs)])
    # Grilles in the siding.
    for cx, w in ((1.98, 0.27), (1.18, 0.27), (-0.98, 0.27)):
        z, h = 0.75, 0.135
        at = lambda u, v, d: (cx + u, mix(FOOT[0][1], TOP[0][1], (z + v - MID) / (EAVE - MID)) - d, z + v)  # noqa: E731, B023
        with solid(b):
            b.loft([[at(-w + c, -h + c, d), at(w - c, -h + c, d), at(w - c, h - c, d), at(-w + c, h - c, d)] for c, d in ((0, -0.02), (0, 0.055), (0.02, 0.07), (0.045, 0.07), (0.05, 0.02))],
                   "frame", "window")
    # Siding towards -Y: one board below the ledge, three above it.
    (lx, ly), (fx, fy) = FOOT[7], FOOT[0]
    (tx, ty), (ux, uy) = TOP[7], TOP[0]
    n = (0, -1, 0)
    boards(b, (lx, ly + 0.05, 0.12), (fx, fy + 0.05, 0.12), (lx, ly + 0.05, MID - 0.03), (fx, fy + 0.05, MID - 0.03), 1, n, "wall")
    boards(b, (lx + 0.03, ly + 0.04, MID + 0.02), (fx, fy + 0.04, MID + 0.02), (tx, ty + 0.03, EAVE), (ux, uy + 0.03, EAVE), 3, n, "wall")
    # Door between the fins, under a hood with a lamp; a cable box beside the grille.
    dx, dy = DOOR, FOOT[0][1]
    with solid(b):
        b.prism([(dx - 0.21, dy - 0.10, 0.02), (dx + 0.21, dy - 0.10, 0.02), (dx + 0.21, dy + 0.08, 0.02), (dx - 0.21, dy + 0.08, 0.02)], [(dx - 0.19, dy - 0.085, 0.80), (dx + 0.19, dy - 0.085, 0.80), (dx + 0.19, dy + 0.10, 0.80), (dx - 0.19, dy + 0.10, 0.80)], "frame")
        b.prism([(dx - 0.13, dy - 0.115, 0.04), (dx + 0.13, dy - 0.115, 0.04), (dx + 0.13, dy, 0.04), (dx - 0.13, dy, 0.04)], [(dx - 0.13, dy - 0.10, 0.62), (dx + 0.13, dy - 0.10, 0.62), (dx + 0.13, dy, 0.62), (dx - 0.13, dy, 0.62)], "steel")
        b.prism([(dx - 0.23, dy - 0.19, 0.735), (dx + 0.23, dy - 0.19, 0.735), (dx + 0.23, dy + 0.08, 0.755), (dx - 0.23, dy + 0.08, 0.755)], [(dx - 0.22, dy - 0.18, 0.765), (dx + 0.22, dy - 0.18, 0.765), (dx + 0.22, dy + 0.08, 0.82), (dx - 0.22, dy + 0.08, 0.82)], "steel")
    b.box((dx, dy - 0.115, 0.695), (0.15, 0.05, 0.045), "lamp", floor=True)
    b.box((1.60, dy - 0.005, 0.27), (0.18, 0.11, 0.20), "steel", floor=True, taper=0.012)
    b.tube([(1.60, dy - 0.03, 0.35), (1.60, dy - 0.035, 0.62), (1.60, dy + 0.02, EAVE - 0.01)], 0.022, 5, "dark")
    # Windows towards +X: a dark recess behind thick slats.
    y0, y1 = FOOT[0][1] + 0.03, BAY
    b.box((2.36, (y0 + y1) / 2, 0.55), (0.04, y1 - y0, 1.0), "window")  # two dark openings, the upper one with thin slats
    b.bone = "slats"
    end = y1 - (0.62 if damaged else 0)
    for z in (0.665, 0.835):
        x = face_x(0, z) - 0.045
        with solid(b):
            b.loft([[(x - 0.06, y, z + 0.030), (x + 0.02, y, z - 0.030), (x + 0.03, y, z - 0.012), (x - 0.05, y, z + 0.045)] for y in (y0, end)], "slat")


def plate(b, damaged):
    """Grey end of the side towards +X: five pairs of dark slots in raised frames. Each pair is a bone, they open one by one."""
    b.bone = "plate"
    low, high = 0.05, EAVE + 0.01
    ye = lambda z: mix(FOOT[1][1], TOP[1][1], max(0.0, z - 0.10) / (EAVE - 0.10))  # noqa: E731
    x = lambda z: mix(2.555, 2.475, (z - low) / (high - low))  # noqa: E731
    outer = [(BAY, low), (FOOT[1][1], low), (FOOT[1][1], 0.10), (ye(high), high), (BAY, high)]
    if damaged:
        holed(b, lambda u, v, w: (x(v) + w, u, v), outer, ragged(0.02, 0.60, 0.26, 0.99, 6, 5, 0.36), "panel", 0.09, 0.45)
    else:
        vs = [b.bm.verts.new((x(z), y, z)) for y, z in outer]
        b.face(vs, "panel")
        for j in range(len(vs)):
            b._seam(vs[j], vs[(j + 1) % len(vs)])
    with solid(b):
        b.loft([[(2.38, y, z), (x(z), y, z), (x(z), y + 0.001, z), (2.38, y + 0.001, z)] for y, z in ((BAY, low), (BAY, high))], "frame")
    for i, y in enumerate(SLOTS):
        if damaged and i in (0, 1):
            continue
        b.bone = f"slot {i}"
        for z0, z1 in ((0.125, 0.425), (0.525, 0.945 if i < 4 else 0.89)):
            at = lambda u, z, d: (x(z) + d, y + u, z)  # noqa: E731, B023
            with solid(b):
                b.loft([[at(-w, z0 + c, d), at(w, z0 + c, d), at(w, z1 - c, d), at(-w, z1 - c, d)] for w, c, d in ((0.086, 0, -0.01), (0.086, 0, 0.034), (0.081, 0.005, 0.039), (0.070, 0.016, 0.039), (0.066, 0.020, 0.004))],
                       "steel", "window")
    b.bone = "plate"
    if damaged:
        for y, lean in ((SLOTS[0] - 0.02, 0.30), (SLOTS[1], -0.16)):
            rod(b, (x(0.16) + 0.02, y, 0.16), (x(0.45) + 0.06, y + lean * 0.4, 0.44), 0.075, "steel")
        rod(b, (2.30, -0.05, 0.92), (2.52, 0.24, 0.52), 0.05, "steel")
        rod(b, (2.28, 0.42, 0.98), (2.50, 0.30, 0.62), 0.04, "steel")


def frame(b, damaged):
    b.bone = "sill"
    sweep(b, FOOT, [(-0.04, 0.0), (0.045, 0.0), (0.045, 0.10), (0.025, 0.135), (-0.04, 0.135)], "frame")
    b.bone = "ledge"
    low = [(x, y) for x, y in FOOT]
    low[1], low[2] = (2.48, 1.66), (2.20, 1.56)  # the grey plate slopes there already
    sweep(b, low, [(-0.10, MID - 0.045), (0.045, MID - 0.045), (0.045, MID + 0.02), (0.015, MID + 0.045), (-0.10, MID + 0.045)], "frame", (0, 0.01, 0.99) if not damaged else (0, 0.40, 0.99))
    with solid(b):  # its piece below the windows
        end = BAY - (0.55 if damaged else 0)
        b.loft([[(2.38, y, MID - 0.045), (2.555, y, MID - 0.045), (2.555, y, MID + 0.02), (2.525, y, MID + 0.045), (2.38, y, MID + 0.045)] for y in (-1.58, end)], "frame")
    b.bone = "rim"
    gap = (0, 0.24, 0.62) if damaged else None
    sweep(b, TOP, [(-0.13, EAVE - 0.02), (0.045, EAVE - 0.02), (0.045, EAVE + 0.075), (0.015, EAVE + 0.105), (-0.10, EAVE + 0.105), (-0.13, EAVE + 0.075)], "frame", gap)
    if damaged:  # the broken top of the wall in the gap
        rng = random.Random(9)
        ys = [mix(TOP[0][1], TOP[1][1], v) for v in (0.22, 0.30, 0.36, 0.44, 0.50, 0.57, 0.64)]
        with solid(b):
            b.loft([[(2.30, y, 0.5), (2.47, y, 0.62), (2.46, y, h), (2.31, y, h + 0.02)] for y, h in zip(ys, [1.03] + [rng.uniform(0.84, 0.99) for _ in ys[2:]] + [1.03])], "torn")
    b.bone = "posts"
    for i, w in ((0, 0.13), (7, 0.11)):
        (ax, ay), (cx, cy) = FOOT[i], TOP[i]
        with solid(b):
            b.loft([[(x + sx * w * 0.6, y + sy * w * 0.6, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y, z in
                    ((ax - 0.02, ay + 0.02, 0.10), (ax - 0.02, ay + 0.02, MID), (cx - 0.02, cy + 0.02, EAVE))], "frame")
    rod(b, (2.545, 1.90, 0.10), (2.475, 1.15, EAVE), 0.09, "frame")


def roof(b, damaged):
    b.bone = "roof"
    outline = grown(TOP, -0.115)
    if damaged:
        holed(b, lambda u, v, w: (u, v, ROOF + w), outline, [(2.12, -0.98), (2.29, -0.88), (2.31, -0.12), (2.17, -0.06), (2.12, -0.24), (2.00, -0.34), (2.09, -0.52), (1.93, -0.66), (2.06, -0.80)],
              "roof", 0.05, 0.42)
    else:
        b.face([b.bm.verts.new((x, y, ROOF)) for x, y in outline], "roof")
    b.bone = "boxes"
    from asset_lib import rect

    # Boxes along the right edge and beside the fins.
    b.loft([rect(2.27, 0.50, z, hx, hy, 0.03) for z, hx, hy in ((ROOF + 0.03, 0.18, 0.24), (ROOF + 0.10, 0.21, 0.27), (ROOF + 0.15, 0.21, 0.27), (ROOF + 0.17, 0.18, 0.24))], "sand", floor=False)
    b.loft([rect(2.30, 0.54, z, hx, hy, 0.02) for z, hx, hy in ((ROOF + 0.16, 0.13, 0.17), (ROOF + 0.205, 0.13, 0.17), (ROOF + 0.225, 0.11, 0.15))], "sand", floor=False)
    b.loft([rect(-1.13, -1.22, z, hx, hy, 0.03) for z, hx, hy in ((ROOF, 0.17, 0.15), (ROOF + 0.12, 0.17, 0.15), (ROOF + 0.16, 0.13, 0.11))], "sand", floor=False)
    b.loft([rect(1.12, -1.24, z, hx, hy) for z, hx, hy in ((ROOF, 0.24, 0.13), (ROOF + 0.05, 0.24, 0.13), (ROOF + 0.065, 0.22, 0.11))], "steel", floor=False)
    # Round vents in a row, a hatch with its handle, a cable duct from the dome to the hatch.
    for i, x in enumerate((0.78, 0.50, 0.22)):
        b.lathe((x, -1.02, ROOF - 0.005), [(0.105, 0.0, "steel"), (0.105, 0.05, "steel"), (0.075, 0.07, "steel"), (0.065, 0.045, "dark"), (0.0, 0.03, "dark")], 10)
    b.loft([rect(1.68, -0.98, z, hx, hy, 0.04) for z, hx, hy in ((ROOF, 0.15, 0.13), (ROOF + 0.03, 0.15, 0.13), (ROOF + 0.045, 0.13, 0.11))], "sand", floor=False)
    b.box((2.02, 0.12, ROOF + 0.03), (0.13, 0.36, 0.06), "steel", taper=0.014)
    b.box((1.96, -0.03, ROOF + 0.045), (0.26, 0.09, 0.09), "dark", taper=0.014)
    b.bone = "rod"
    # Rod that holds the pillars: up from the roof, through their lower windows, along the edge, down into the roof near the corner.
    z, y = ROOF + 0.085, FIN_Y + 0.33
    held = [(-0.93, -1.34, ROOF), (-0.90, -1.40, 1.36), (-0.74, y + 0.02, 1.49), (-0.60, y, 1.50), (0.66, y, 1.50), (0.80, y + 0.05, 1.46), (0.98, -1.38, z + 0.03)]
    if damaged:
        held = [(0.20, y - 0.02, 1.46), (0.34, y, 1.49), *held[4:]]
    b.tube([*held, (1.12, -1.36, z), (1.62, -1.36, z), (1.86, -1.28, z), (1.98, -1.10, z), (2.0, -1.0, z - 0.03), (2.0, -0.97, ROOF - 0.02)], 0.040, 6, "steel", cap=damaged)
    for x in (1.20, 1.50):
        b.box((x, -1.36, ROOF + 0.05), (0.07, 0.13, 0.10), "dark", taper=0.01)
    b.bone = "boxes"


def fin(b, index, broken):
    b.bone = f"fin {index}"
    x, y = FINS[index], FIN_Y
    half = 0.10
    bevelled(b, [(y, 0.03), (y + 0.40, 0.03), (y + 0.40, 0.17), (y + 0.34, 0.27), (y + 0.02, 0.27), (y, 0.24)], "x", x - 0.165, x + 0.165, "team", 0.03, 0.02)
    for z in (0.60, 0.92):  # clamps that hold it to the wall
        b.box((x, y + 0.33, z), (0.13, 0.16, 0.09), "steel", floor=True)

    front = lambda z: 0.05 + 0.02 * z  # noqa: E731
    back = lambda z: 0.30 if z < 1.1 else 0.585 - 0.035 * (z - 1.2)  # noqa: E731
    h = 0.075

    def plate_(rows):
        """Upright plate: rows of (four depths, four heights); the windows are the middle cells that start at a row marked True."""
        sides = [[[b.bm.verts.new((side * h, v, z)) for v, z in zip(vs, zs)] for vs, zs, _ in rows] for side in (-1, 1)]
        for k in range(len(rows) - 1):
            for i in range(3):
                if i == 1 and rows[k][2]:
                    continue
                for s_, cell in enumerate(sides):
                    q = (cell[k][i], cell[k][i + 1], cell[k + 1][i + 1], cell[k + 1][i])
                    b.face(q if s_ else q[::-1], "post")
            if rows[k][2]:
                ring = [(k, 1), (k, 2), (k + 1, 2), (k + 1, 1)]
                for (k0, i0), (k1, i1) in zip(ring, ring[1:] + ring[:1]):
                    (l, r_) = sides
                    b.face((l[k0][i0], r_[k0][i0], r_[k1][i1], l[k1][i1]), "steel")
                    for cell in sides:
                        b._seam(cell[k0][i0], cell[k1][i1])
        n = len(rows)
        edge = [(k, 0) for k in range(n)] + [(n - 1, 1), (n - 1, 2)] + [(k, 3) for k in range(n - 1, -1, -1)] + [(0, 2), (0, 1)]
        l, r_ = sides
        for (k0, i0), (k1, i1) in zip(edge, edge[1:] + edge[:1]):
            b.face((l[k0][i0], r_[k0][i0], r_[k1][i1], l[k1][i1]), "torn" if broken and k0 == k1 and z_broken(k0, n) else "post")
            for cell in sides:
                b._seam(cell[k0][i0], cell[k1][i1])

    def row(z, window=False, heights=None):
        f, w = front(z), back(z)
        return ((f, 0.22, 0.44, w) if z > 1.1 else (f, mix(f, w, 0.35), mix(f, w, 0.7), w)), heights or (z,) * 4, window

    top = row(2.60, heights=(2.55, 2.613, 2.729, 2.78))
    if broken:
        z_broken = lambda k, n: k == n - 1  # noqa: E731
        with b.at(loc=(x, y, 0)):
            plate_([row(0.25), row(1.0), row(1.2), row(1.40, heights=(1.52, 1.34, 1.30, 1.44))])
        # The upper part has broken off and lies on the roof.
        z_broken = lambda k, n: k == 0  # noqa: E731
        with b.at(loc=(x + 0.34, y + 0.50, ROOF + 0.13), rot=(-93, 0, 14)), b.at(rot=(0, 0, 90)), b.at(loc=(0, 0, -1.55)):
            plate_([row(1.62, heights=(1.60, 1.66, 1.62, 1.72)), row(2.10, True), row(2.42), top])
        return
    z_broken = lambda k, n: False  # noqa: E731
    with b.at(loc=(x, y, 0)):
        plate_([row(0.25), row(1.0), row(1.2), row(1.33, True), row(1.65), row(2.10, True), row(2.42), top])


def rubble(b):
    b.bone = "pad"
    for x, y, s, yaw, part in ((2.72, -0.42, 0.13, 20, "panel"), (2.78, 0.08, 0.10, 55, "wall"), (2.70, 0.34, 0.07, 10, "steel"), (2.80, -0.75, 0.07, 70, "torn"),
                               (1.10, -1.86, 0.09, 35, "wall"), (1.32, -1.82, 0.06, 5, "torn"), (-0.62, -1.90, 0.08, 60, "team")):
        b.box((x, y, 0.0 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)
    b.bone = "boxes"
    b.box((1.72, -1.02, ROOF + 0.03), (0.13, 0.10, 0.07), "roof", yaw=30, taper=0.02)
    b.box((0.55, -1.12, ROOF + 0.02), (0.16, 0.12, 0.05), "team", yaw=70, taper=0.02)


def shape(b, variant):
    if variant.startswith("arc"):
        b.bone = "cap"
        apex(b)
        if variant == "arc_damaged":
            sparks(b)
        return
    damaged = variant == "damaged"
    b.bone = "pad"
    pad = grown(FOOT, 0.055)
    b.loft([[(x * k, y * k, z) for x, y in pad] for k, z in ((1.0, 0.0), (1.0, 0.012), (0.998, 0.016))], "pad", floor=False)
    hall(b, damaged)
    plate(b, damaged)
    frame(b, damaged)
    roof(b, damaged)
    dome(b, damaged)
    for i in (0, 1):
        fin(b, i, damaged and i == 1)
    if damaged:
        rubble(b)
    prune(b, ("pad", "inner"))


# --- Glow


def lights(b, damaged):
    points, faces = geodesic()
    gone = missing(points, faces) if damaged else set()
    uv = b.bm.loops.layers.uv.new("UVMap")
    for i, f in enumerate(faces):
        centre = [sum(points[c][k] for c in f) / 3 for k in range(3)]
        if i in gone or (centre[0] - centre[1]) * 0.612 + centre[2] * 0.5 < -0.25:
            continue
        for lift, shell in ((0.006, True), (0.012, False)):
            spots = [tuple(DOME[k] + R * mix(points[c][k], centre[k], 0.10) + centre[k] * lift for k in range(3)) for c in f]
            mid = tuple(DOME[k] + R * centre[k] + centre[k] * lift for k in range(3))
            if shell:
                face = b.face([b.bm.verts.new(p) for p in spots], "light")
                for loop in face.loops:
                    loop[uv].uv = (3.0, 0.5)
                continue
            for j in range(3):
                face = b.face([b.bm.verts.new(p) for p in (spots[j], spots[(j + 1) % 3], mid)], "light")
                for loop, x in zip(face.loops, (0.70, 0.70, 0.50)):
                    loop[uv].uv = (x, 0.5)


ARCS = 5


def sparks(b):
    """Blue lightning in the wound of the dome; each bolt is a bone that is shown for a moment."""
    rng = random.Random(5)
    d = math.sqrt(sum(v * v for v in HOLE))
    out = [v / d for v in HOLE]
    for i in range(ARCS):
        b.bone = f"arc {i}"
        a = [DOME[0] + rng.uniform(-0.1, 0.1), DOME[1] + rng.uniform(-0.1, 0.1), ROOF + rng.uniform(0.55, 0.85)]
        side = [rng.uniform(-0.40, 0.40) for _ in range(3)]
        e = [DOME[k] + out[k] * R * 0.97 + side[k] for k in range(3)]
        line = [[mix(a[k], e[k], j / 5) + (rng.uniform(-0.10, 0.10) if 0 < j < 5 else 0) for k in range(3)] for j in range(6)]
        b.tube(line, [0.022, 0.030, 0.026, 0.030, 0.020, 0.012], 4, "spark", cap=True)
        fork = [[line[3][k] + (rng.uniform(-0.17, 0.17) + out[k] * 0.09) * j for k in range(3)] for j in range(3)]
        b.tube(fork, [0.022, 0.018, 0.008], 3, "spark", cap=True)


def crackle(t):
    """In the original every other picture of the eight shows lightning, the second flash is the biggest."""
    picture, part = int(t / CYCLE * 8) % 8, t / CYCLE * 8 % 1
    first, then = {0: ((0,), (1,)), 2: ((2, 3), (2, 0)), 4: ((4,), (0,)), 6: ((3,), (1,))}.get(picture, ((), ()))
    now = first if part < 0.35 or part > 0.7 else then
    return {f"arc {i}": ((0, 0, 0), (0, 0, 0), (1, 1, 1) if i in now else (0.001, 0.001, 0.001)) for i in range(ARCS)}


_CAP = {"cap": (None, on_dome((0, 0, 1.0)))}
_ARCS = dict(_CAP, **{f"arc {i}": (None, (DOME[0], DOME[1], ROOF + 0.7)) for i in range(ARCS)})
LOOPS = {"arc": (_CAP, {"rest": (1.0, lambda t: {})}), "arc_damaged": (_ARCS, {"crackle": (CYCLE, crackle)})}


# --- Buildup


def flat(start, end, low=0.04):
    """Unfolds upwards from the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(low, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    def lift(start, end, depth):
        """A frame that lies on the ground first and is then raised."""
        return lambda f: ((0, 0, -depth * (1 - ramp(f, start, end, "smooth"))), 0, (1, 1, 1))

    def stand(start, end):
        """A fin comes up over the roof, swings upright and drops into its foot."""

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            m = mix(start, end, 0.40)
            s = mix(0.15, 1, ramp(f, start, m, "smooth"))
            turn = 1 - ramp(f, mix(start, end, 0.25), mix(start, end, 0.8), "smooth")
            drop = 1 - ramp(f, mix(start, end, 0.55), end, "smooth")
            return (0, 0.25 * drop, 1.05 * drop), math.radians(-78 * turn), (1, 1, s)

        return pose

    def cage(f):
        if f < 11:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), math.radians(-26 * (1 - ramp(f, 12, 15.5, "smooth"))), (mix(0.55, 1, ramp(f, 11, 14)), mix(0.55, 1, ramp(f, 11, 14)), mix(0.10, 1, ramp(f, 11, 15, "smooth")))

    collar = late(1.15, 8.0, 11)

    def fill(f):
        """The skin of the dome lies flat in the collar as its lid, as the collar has no inner side, and later swells up in the cage."""
        return collar(f)[0], 0, (1, 1, mix(0.03, 1, ramp(f, 15.2, 19.6, "smooth")))

    def lid(f):
        """The roof lies on the walls while they unfold: their backs are missing."""
        at, _, (_, _, s) = flat(4.5, 7)(f)
        return (0, 0, at[2] - (EAVE - 0.02) * (1 - s)), 0, (1, 1, 1)

    ground = (0, 0, 0.02)
    table = {"pad": Bone((0, 0, 0), disc(1, 3.0)), "sill": Bone((0, 0, 0), late(0.12, 1.5, 2.5)), "rim": Bone((0, 0, 0), lift(2, 5, EAVE)),
             "ledge": Bone((0, 0, 0), late(MID, 4, 6)), "posts": Bone(ground, flat(2, 5)), "walls": Bone(ground, flat(4.5, 7)), "plate": Bone(ground, flat(3, 5)),
             "roof": Bone(ground, lid), "boxes": Bone((0, 0, 0), late(0.35, 8, 10)), "collar": Bone((0, 0, 0), collar),
             "cage": Bone(DOME, cage, "X"), "panels": Bone((DOME[0], DOME[1], DOME[2]), fill)}
    # The rod is pushed through the pillars when both stand, from the corner to the left.
    table["rod"] = Bone((2.0, -1.0, ROOF), lambda f: ((0, 0, 0 if f >= 13.4 else -30.0), 0, (mix(0.02, 1, ramp(f, 13.4, 15.4)), 1, 1)))
    # The slats of the window come last; the slots open one after the other, the fourth before the third.
    table["slats"] = Bone((0, 0, 0), lambda f: ((-0.12 * (1 - ramp(f, 17.5, 19.5)), 0, 0 if f >= 17.5 else -30.0), 0, (1, 1, 1)))

    def slot(start):
        return lambda f: ((0, 0, 0 if f >= start else -30.0), 0, (1, mix(0.2, 1, ramp(f, start, start + 0.9)), mix(0.05, 1, ramp(f, start, start + 0.9))))

    for i, start in enumerate((8.2, 9.2, 11.2, 10.2, 12.2)):
        table[f"slot {i}"] = Bone((2.5, SLOTS[i], 0.52), slot(start))
    for i, start in ((1, 7), (0, 10)):
        table[f"fin {i}"] = Bone((FINS[i], FIN_Y + 0.2, 0.05), stand(start, start + 3.4), "X")
    return 20, table


# --- Paint


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    if variant.startswith("arc"):
        metal(t, t["strut"], rgb(96, 62, 42), 1.0, 0.55, 0.4)
        metal(t, t["steel"], rgb(118, 120, 128), 1.0, 0.5, 0.6)
        s = t["spark"]
        t.col[s], t.glow[s], t.rough[s] = rgb(205, 215, 255), rgb(150, 170, 255), 0.5
        return
    # Bare during the buildup: the pad below the hall and the roof below the dome.
    s = t["pad"] & (z > 0.03)
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    s = t["roof"] & (np.hypot(x - DOME[0], y - DOME[1]) < R + 0.25)
    t.ao[s] = np.maximum(t.ao[s], 0.55)

    plaster(t, t["wall"], ((102, 74, 34), (154, 116, 58)), 1.1, 1.0, 0.8)
    plaster(t, t["drum"], ((96, 72, 36), (142, 110, 58)), 1.1, 1.0, 0.8)
    plaster(t, t["slat"], ((62, 48, 30), (98, 76, 46)), 0.9, 0.6)
    plaster(t, t["roof"], ((132, 102, 48), (184, 146, 76)), 1.0, 0.0, 0.7)
    plaster(t, t["sand"], ((136, 110, 62), (180, 150, 92)), 1.1, 0.7)
    concrete(t, t["pad"], 0.8)
    metal(t, t["frame"], rgb(136, 138, 148), 1.2, 0.55, 0.4)
    s = t["frame"] & (np.abs(n[:, 2]) < 0.6)
    t.col[s] *= (1 - 0.40 * step(0.50, 0.74, noise(p[s], (13, 13, 2.0), 4, 62)))[:, None]
    t.col[s] = mix(t.col[s], rgb(112, 74, 40), 0.35 * step(0.60, 0.80, noise(p[s], (7, 7, 4), 4, 63)))
    # The plate behind the slots is seen before they appear.
    t.ao[t["panel"]] = np.maximum(t.ao[t["panel"]], 0.85)
    metal(t, t["panel"], rgb(92, 94, 102), 0.9, 0.55, 0.45)
    s = t["lamp"]
    t.col[s], t.glow[s] = rgb(250, 226, 168), rgb(235, 184, 98) if variant != "damaged" else rgb(0, 0, 0)
    metal(t, t["steel"], rgb(112, 115, 124), 1.0, 0.5, 0.6)
    metal(t, t["dark"], rgb(50, 50, 54), 0.8, 0.6, 0.5)
    metal(t, t["strut"], rgb(96, 62, 42), 1.0, 0.55, 0.4)
    s = t["window"]
    t.col[s], t.rough[s] = rgb(30, 28, 24), 0.6
    coat(t, t["team"], 0.86)
    # Pillars: the owner's colour too, more chipped along their edges; a joint around every window that is still in its place.
    s = t["post"]
    team_paint(t, s, 0.82, 0.60)
    t.col[s] *= (1 - 0.34 * step(0.52, 0.74, noise(p[s], (13, 13, 1.6), 4, 65)))[:, None]
    bare = step(0.42, 0.62, t.edge[s] + 0.45 * (noise(p[s], 9, 3, 66) - 0.5))
    t.col[s] = mix(t.col[s], rgb(128, 130, 138), 0.85 * bare)
    t.team[s] *= 1 - bare
    t.metal[s] = np.maximum(t.metal[s], 0.5 * bare)
    s = t["post"] & (np.abs(n[:, 0]) > 0.9) & (y < FIN_Y + 0.60)
    joint = np.minimum.reduce([np.abs(np.maximum(np.abs(y[s] - FIN_Y - 0.33) - 0.11, np.abs(z[s] - middle) - 0.16) - 0.035) for middle in (1.49, 2.26)])
    grooves(t, s, step(0.010, 0.004, joint), 0.55, 0.003)
    torn(t, t["torn"])
    s = t["inner"]
    t.col[s] = rgb(44, 40, 38) * (0.6 + 0.8 * noise(p[s], 5, 3, 9))[:, None]
    t.rough[s] = 0.95

    # Panels of the dome: each a little different, paler towards its middle.
    points, faces = geodesic()
    dome_ = t["team"] & (np.hypot(x - DOME[0], y - DOME[1]) < R + 0.02) & (z > DOME[2] - 0.02) & (y > -1.05)
    q = (p[dome_] - np.array(DOME)) / R
    q /= np.linalg.norm(q, axis=1)[:, None]
    mids = np.array([[sum(points[c][k] for c in f) / 3 for k in range(3)] for f in faces])
    mids /= np.linalg.norm(mids, axis=1)[:, None]
    dots = q @ mids.T
    which, near = dots.argmax(1), np.arccos(np.clip(dots.max(1), -1, 1))
    shade = np.random.default_rng(3).uniform(0.86, 1.06, len(faces))
    t.col[dome_] *= (shade[which] * (1.10 - 0.34 * step(0.10, 0.34, near)))[:, None]
    t.rough[dome_] = 0.42

    # Siding: a dark joint under every board, single boards of their own shade.
    s = t["wall"] & (n[:, 1] < -0.8)
    below = z[s] < MID
    v = np.where(below, (z[s] - 0.12) / (MID - 0.15), (z[s] - MID - 0.02) / (EAVE - MID - 0.02) * 3)
    grooves(t, s, step(0.88, 0.97, v % 1), 0.55, 0.003)
    # Sheets as long as a storey is high, their joints one above the other.
    joints = np.array((-1.62, -0.60, 0.80, 1.56, 2.30))
    sheet_ = np.searchsorted(joints, x[s])
    t.col[s] *= np.array((1.0, 0.84, 1.08, 0.90, 1.12, 0.88))[(sheet_ + np.floor(v * 1.001).astype(int) * 2) % 6][:, None] * np.where(below, 0.94, 1)[:, None]
    grooves(t, s, step(0.013, 0.005, np.abs(x[s][:, None] - joints).min(1)), 0.5, 0.003)

    # Roof: plates of their own shade, each with one outline; the biggest carries the number.
    s = t["roof"] & (n[:, 2] > 0.9) & (np.abs(z - ROOF) < 0.01)
    for cx, cy, hx, hy, k in ((2.06, -0.62, 0.22, 0.34, 1.14), (1.68, -0.98, 0.21, 0.19, 0.86), (0.50, -1.02, 0.46, 0.17, 0.84), (-0.52, -1.02, 0.30, 0.20, 1.14),
                              (-1.18, -1.28, 0.22, 0.11, 0.86), (1.12, -1.24, 0.30, 0.10, 1.12)):
        near_ = np.maximum(np.abs(x[s] - cx) - hx, np.abs(y[s] - cy) - hy)
        t.col[s] *= np.where(near_ < 0, k, 1)[:, None]
        grooves(t, s, step(0.012, 0.005, np.abs(near_)), 0.5, 0.003)
    grime = step(R + 0.42, R + 0.10, np.hypot(x[s] - DOME[0], y[s] - DOME[1]) + 0.3 * (noise(p[s], 4, 3, 21) - 0.5))
    t.col[s] *= 1 - 0.30 * grime[:, None]

    s = t["window"] & (n[:, 1] < -0.8)
    t.col[s] = mix(t.col[s], rgb(104, 104, 108), 0.8 * line(z[s], 0.062, 0.030))
    # Stains and tyre-black streaks on the roof, soot under the ledge, seams of the drum behind.
    s = t["roof"] & (n[:, 2] > 0.9)
    t.col[s] = mix(t.col[s], rgb(62, 48, 28), 0.50 * step(0.55, 0.78, noise(p[s], 2.4, 4, 64)))
    s = t["steel"] & (y < -1.6) & (z < 0.62) & (np.abs(x - DOOR) < 0.14)
    grooves(t, s, np.maximum(step(0.010, 0.004, np.abs(x[s] - DOOR)), line(z[s], 0.19, 0.012)), 0.6, 0.004)
    # Bolts on the frame, a stripe of wear on the ledge.
    s = t["frame"] & (n[:, 0] > 0.8) & (z > EAVE - 0.02)
    bolt = np.hypot(((y[s] + 1.56) / 0.34 + 0.5) % 1 - 0.5, 0) * 0.34
    grooves(t, s, step(0.018, 0.012, np.hypot(bolt, z[s] - EAVE - 0.027)), 0.5, -0.004)
    s = t["frame"] & (n[:, 1] < -0.8) & (z > EAVE - 0.02)
    bolt = np.abs(((x[s] + 1.84) / 0.34 + 0.5) % 1 - 0.5) * 0.34
    grooves(t, s, step(0.018, 0.012, np.hypot(bolt, z[s] - EAVE - 0.027)), 0.5, -0.004)
    # Feet of the pillars.
    s = t["team"] & (y < -1.3) & (z > 0.03) & (z < 0.30)
    t.col[s] *= 0.86
    s = t["sand"] & (n[:, 2] > 0.9)
    grooves(t, s, line(y[s], 0.05, 0.016) * (np.abs(x[s] - 2.30) < 0.09) * (np.abs(y[s] - 0.54) < 0.12) * (z[s] > ROOF + 0.21), 0.7)
    dirt(t, t["wall frame panel slat team steel post"], 0.26, 0.45)
    if variant == "damaged":
        wounds(t, t["wall roof frame panel pad team slat post"], ((2.45, 0.10, 0.70, 0.50, 0.85), (2.15, -0.50, 1.06, 0.42, 0.9), (1.64, -0.23, 1.55, 0.48, 0.75), (-0.26, -1.75, 1.45, 0.30, 0.8), (0.49, -1.70, 2.30, 0.16, 0.45),
                                                             (1.20, -1.62, 0.4, 0.32, 0.6)), 0.8)
