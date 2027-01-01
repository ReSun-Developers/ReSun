"""GDI Tech Center (GATECH), 3x2 cells: a low hall with a three-sided plan in a light steel frame, a geodesic dome and two tall fins.

No Westwood render shows it, so the original sprite leads: every place was measured there. The long side of the triangle runs behind the
dome, which stands half on the roof and half on a round drum behind it. Fins and dome carry the owner's colour as in the original; the two
openings in every fin follow Rewire. In the original only the dome glows; the wall on the right moves only during the buildup, where its
five slots open one after the other."""
import math
import random

from buildup_poses import Bone, late, mix, ramp
from kit import bevelled, bitten, prune, solid

NAME = "gdi_tech_center"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_tech_center_art.tres"
SIZE = {"": 2048, "damaged": 2048, "arc": 256, "arc_damaged": 256}
VARIANTS = ("", "damaged", "arc", "arc_damaged")
PARTS = ["wall", "roof", "frame", "panel", "slat", "steel", "dark", "pad", "team", "strut", "window", "torn", "inner", "spark", "drum", "post", "back", "halo"]
AO_IN_COLOUR, DOUBLE = 0.0, True
BEVEL = 0.013
SHARP = 28.0
# The dome glows up and down once in 2.13 s (8 pictures of 4 ticks): a shell dims its panels, a soft light brightens them.
CYCLE = 32 / 15
CHASE = {"seconds": CYCLE, "steps": 8, "row_delay": 0, "energy": 0.55, "dim": 0.42, "warm": (0.9, 0.75, 0.4), "flash": (1.0, 0.9, 0.62), "pale": (1.0, 0.86, 0.55),
         "flare": (0.55, 0.45, 0.22), "deep": (0.5, 0.38, 0.15)}

# Outlines from above: the foot, and the roof with its long slopes at both ends.
FOOT = [(2.50, -1.62), (2.50, 1.90), (2.22, 1.80), (1.10, 1.05), (0.0, 0.26), (-1.10, -0.55), (-2.29, -1.45), (-2.32, -1.62)]
TOP = [(2.44, -1.56), (2.44, 1.08), (2.20, 0.95), (1.10, 0.28), (0.0, -0.42), (-1.10, -1.13), (-1.64, -1.48), (-1.66, -1.56)]
MID, EAVE, ROOF = 0.46, 1.03, 1.06
SLOPED = (6, 7)  # the corners at the left end: one straight slope from the ground to the roof, as in the original; the others stand upright up to MID
BAY = -0.02  # y where the windows end and the grey plate begins
DOME, R = (0.82, 0.29, ROOF + 0.13), 1.06
FINS = (0.49, -0.26)  # the first one is nearer to the corner
FIN_Y = -1.98
SLOTS = [0.25 + 0.225 * i for i in range(5)]
HOLE = (0.15, -0.50, 0.85)  # direction of the wound in the dome: at the upper left of the player's view, where the lightning of the original is
HOLE_EDGE = 0.88
SKIRT = 0.085  # so far the lowest panels reach down over the ring below the dome
WOUND = (-0.82, 0.62)  # y of the big hole in the wall towards +X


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
    # A side that is shorter than the distance vanishes: its two ends meet where its neighbours cross.
    for i in range(n):
        j = (i + 1) % n
        if (out[j][0] - out[i][0]) * (outline[j][0] - outline[i][0]) + (out[j][1] - out[i][1]) * (outline[j][1] - outline[i][1]) < 0:
            (a, c, e), (f, g, h) = lines[i - 1], lines[j]
            det = a * g - c * f
            out[i] = out[j] = ((e * g - c * h) / det, (a * h - e * f) / det)
    return out


def sweep(b, outline, profile, part, start=None, end=None):
    """Bar along a closed outline; profile is its section as (distance outwards, z). start, end: (side, share of its length)
    leave the piece from end round to start open."""
    rows = list(zip(*[[(x, y, z) for x, y in grown(outline, out)] for out, z in profile]))
    n = len(rows)
    if start:
        at = lambda i, s: [tuple(mix(p[k], q[k], s) for k in range(3)) for p, q in zip(rows[i % n], rows[(i + 1) % n])]  # noqa: E731
        (i, s0), (j, s1) = start, end
        j += n if (j, s1) < (i, s0) else 0
        rows = [at(i, s0)] + [rows[k % n] for k in range(i + 1, j + 1)] + [at(j, s1)]
    else:
        rows.append(rows[0])
    with solid(b):
        b.loft([list(r) for r in rows], part, floor=bool(start), cap=bool(start))


def ribbed(b, p0, p1, q0, q1, count, out, part, proud=0.034):
    """Folded sheet metal between a lower line p0-p1 and an upper line q0-q1: broad ribs and narrower grooves that lie along the wall;
    out points away from it. count 0: a plain sheet."""
    at = lambda s, t, d: tuple(mix(mix(p0[k], p1[k], s), mix(q0[k], q1[k], s), t) + out[k] * d for k in range(3))  # noqa: E731
    line = [(0, 0.0)]
    for i in range(count):
        line += [((i + a) / count, d) for a, d in ((RIB[0], 0.0), (RIB[0] + 0.08, proud), (RIB[1] - 0.08, proud), (RIB[1], 0.0))]
    line += [(1, 0.0)]
    with solid(b):
        b.loft([[at(s, t, d) for t, d in [(0, -0.03), *line, (1, -0.03)]] for s in (0, 1)], part)


RED = (0.300, 0.036, 0.022)  # the dark red of the original: L 20, C 30
RIB = (0.30, 0.98)  # where a rib lies in its row: the groove below it is about 5 cm high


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
            points.append((x, y, z if z > 0.01 else -SKIRT / R))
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
    return {i for i, f in enumerate(faces) if sum(sum(points[c][k] for c in f) / 3 * HOLE[k] / d for k in range(3)) > HOLE_EDGE}


def on_dome(p, r=R):
    return tuple(DOME[k] + p[k] * r for k in range(3))


def dome(b, damaged):
    import numpy as np

    points, faces = geodesic()
    gone = missing(points, faces) if damaged else set()
    b.bone = "collar"
    x, y, z = DOME
    b.lathe((x, y, 0), [(R + 0.075, 0.02, "drum"), (R + 0.075, MID, "frame"), (R + 0.10, MID, "frame"), (R + 0.10, MID + 0.07, "frame"), (R + 0.075, MID + 0.07, "drum"), (R + 0.075, ROOF + 0.025, "drum"), (R + 0.055, ROOF + 0.045, "drum"), (R - 0.04, ROOF + 0.045, "drum")], 24)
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
        b.lathe((x, y, 0), [(R - 0.02, ROOF + 0.02, "dark"), (0, ROOF + 0.02, "dark")], 12)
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


def corner(i, z):
    """Place of a corner of the hall at a height."""
    i %= len(FOOT)
    low = 0.0 if i in SLOPED else MID
    k = min(1.0, max(0.0, z - low) / (EAVE - low))
    return tuple(mix(FOOT[i][n], TOP[i][n], k) for n in (0, 1))


def hall(b, damaged):
    b.bone = "walls"
    # Plain sides at the back; the two sides the player sees are built up below.
    for i in range(1, 7):
        (ax, ay), (cx, cy), (dx, dy), (ex, ey) = FOOT[i], FOOT[i + 1], TOP[i], TOP[i + 1]
        (gx, gy), (hx, hy) = corner(i, MID), corner(i + 1, MID)
        quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (hx, hy, MID), (gx, gy, MID)], [(gx, gy, MID), (hx, hy, MID), (ex, ey, EAVE), (dx, dy, EAVE)]]
        if i == 1:  # the long slope of the grey plate starts at the ground
            quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (cx, cy, 0.10), (ax, ay, 0.10)], [(ax, ay, 0.10), (cx, cy, 0.10), (ex, ey, EAVE), (dx, dy, EAVE)]]
        elif i == 2:
            quads = [[(ax, ay, 0.02), (cx, cy, 0.02), (cx, cy, MID), (ex, ey, EAVE), (dx, dy, EAVE), (ax, ay, 0.10)]]
        for quad in quads:
            vs = [b.bm.verts.new(p) for p in quad]
            b.face(vs, "wall")
            for j in range(len(vs)):
                b._seam(vs[j], vs[(j + 1) % len(vs)])
    # Towards -Y a plain dark sheet below the ledge, folded sheet metal above it.
    (lx, ly), (fx, fy) = FOOT[7], FOOT[0]
    (tx, ty), (ux, uy) = TOP[7], TOP[0]
    n = (0, -1, 0)
    left = lambda z: corner(7, z)[0]  # noqa: E731
    ribbed(b, (left(0.12), ly + 0.03, 0.12), (fx, fy + 0.03, 0.12), (left(MID - 0.03), ly + 0.03, MID - 0.03), (fx, fy + 0.03, MID - 0.03), 0, n, "wall")
    ribbed(b, (left(MID + 0.04) + 0.02, ly + 0.045, MID + 0.04), (fx, fy + 0.045, MID + 0.04), (tx, ty + 0.035, EAVE), (ux, uy + 0.035, EAVE), 3, n, "wall")
    # Windows towards +X: two dark openings, thin slats in the upper one.
    y0, y1 = FOOT[0][1] + 0.03, WOUND[0] if damaged else BAY
    b.box((2.36, (y0 + y1) / 2, 0.55), (0.04, y1 - y0, 1.0), "window")
    b.bone = "slats"
    for z, gone in ((0.590, 0.10), (0.700, 0.22), (0.810, 0.05), (0.920, 0.16)):
        x = face_x(0, z) - 0.050
        with solid(b):
            b.loft([[(x - 0.05, y, z + 0.020), (x + 0.02, y, z - 0.020), (x + 0.03, y, z - 0.006), (x - 0.04, y, z + 0.034)] for y in (y0, y1 - gone * damaged)], "slat")
    if damaged:
        wound(b)


def wound(b):
    """The big hole in the wall towards +X, from the roof to the ground: a burnt room behind it with broken grey ribs."""
    b.bone = "walls"
    y0, y1, x0, z0, z1 = WOUND[0] - 0.10, WOUND[1] + 0.25, 1.96, 0.014, ROOF - 0.004
    for quad in ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], [(x0, y0, z0), (x0, y0, z1), (2.40, y0, z1), (2.40, y0, z0)], [(2.47, y1, z0), (2.47, y1, z1), (x0, y1, z1), (x0, y1, z0)]):
        vs = [b.bm.verts.new(p) for p in quad]
        b.face(vs, "torn")
        for j in range(4):
            b._seam(vs[j], vs[(j + 1) % 4])
    for p, q, w in (((2.36, -0.66, 0.02), (2.33, -0.60, 0.74), 0.065), ((2.34, -0.36, 0.02), (2.44, -0.28, 0.40), 0.065), ((2.30, -0.08, 0.02), (2.32, -0.16, 0.90), 0.070), ((2.36, 0.20, 0.02), (2.42, 0.30, 0.55), 0.065),
                    ((2.34, 0.44, 0.02), (2.37, 0.42, 0.98), 0.065), ((2.20, -0.72, 0.98), (2.50, -0.14, 0.44), 0.055), ((2.18, 0.10, 1.00), (2.56, 0.34, 0.30), 0.055)):
        rod(b, p, q, w, "steel")


def plate(b, damaged):
    """Grey end of the side towards +X: five pairs of narrow dark slots. Each pair is a bone, they open one by one."""
    b.bone = "plate"
    low, high = 0.05, EAVE + 0.01
    ye = lambda z: mix(FOOT[1][1], TOP[1][1], max(0.0, z - 0.10) / (EAVE - 0.10))  # noqa: E731
    x = lambda z: mix(2.555, 2.475, (z - low) / (high - low))  # noqa: E731
    outer = [(FOOT[1][1], low), (FOOT[1][1], 0.10), (ye(high), high)]
    if damaged:
        edge = [(0.36, high), (0.42, 0.93), (0.29, 0.84), (0.47, 0.72), (0.39, 0.60), (0.58, 0.47), (0.50, 0.34), (0.63, 0.24), (0.55, 0.13), (0.60, low)]
        outer += edge
        bitten(b, lambda q, w: (x(q[1]) - w, q[0], q[1]), edge, 0.07)
    else:
        outer += [(BAY, high), (BAY, low)]
    vs = [b.bm.verts.new((x(z), y, z)) for y, z in outer]
    b.face(vs, "panel")
    for j in range(len(vs)):
        b._seam(vs[j], vs[(j + 1) % len(vs)])
    if not damaged:
        b.face([b.bm.verts.new(q) for q in ((2.38, BAY, low), (x(low), BAY, low), (x(high), BAY, high), (2.38, BAY, high))], "panel")
    for i, y in enumerate(SLOTS):
        if damaged and i in (0, 1):
            continue
        b.bone = f"slot {i}"
        for z0, z1 in ((0.125, 0.425), (0.525, 0.945 if i < 4 else 0.89)):
            at = lambda u, z, d: (x(z) + d, y + u, z)  # noqa: E731, B023
            with solid(b):
                b.loft([[at(-w, z0 + c, d), at(w, z0 + c, d), at(w, z1 - c, d), at(-w, z1 - c, d)] for w, c, d in ((0.050, 0, -0.01), (0.050, 0, 0.007), (0.046, 0.004, 0.011), (0.036, 0.014, 0.011), (0.033, 0.017, 0.003))],
                       "panel", "window")


def frame(b, damaged):
    b.bone = "sill"
    hurt = lambda outline, lo, hi: ((0, (hi - outline[0][1]) / (outline[1][1] - outline[0][1])), (0, (lo - outline[0][1]) / (outline[1][1] - outline[0][1]))) if damaged else (None, None)  # noqa: E731
    sweep(b, FOOT, [(-0.04, 0.0), (0.045, 0.0), (0.045, 0.10), (0.025, 0.135), (-0.04, 0.135)], "frame", *hurt(FOOT, -0.74, 0.54))
    b.bone = "ledge"
    low = [(x, y) for x, y in FOOT]
    low[1], low[2] = (2.48, 1.66), (2.20, 1.56)  # the grey plate slopes there already
    low[6], low[7] = corner(6, MID), corner(7, MID)
    sweep(b, low, [(-0.10, MID - 0.045), (0.045, MID - 0.045), (0.045, MID + 0.02), (0.015, MID + 0.045), (-0.10, MID + 0.045)], "frame", (0, 0.99), (0, 0.01))
    with solid(b):  # its piece below the windows
        end = WOUND[0] - 0.06 if damaged else BAY
        b.loft([[(2.38, y, MID - 0.045), (2.555, y, MID - 0.045), (2.555, y, MID + 0.02), (2.525, y, MID + 0.045), (2.38, y, MID + 0.045)] for y in (-1.58, end)], "frame")
    # The light rim is seen in front and at the right corner; behind, only a low dark edge.
    b.bone = "rim"
    profile = [(-0.13, EAVE - 0.02), (0.045, EAVE - 0.02), (0.045, EAVE + 0.075), (0.015, EAVE + 0.105), (-0.10, EAVE + 0.105), (-0.13, EAVE + 0.075)]
    if damaged:
        after, before = hurt(TOP, -0.88, 0.38)
        sweep(b, TOP, profile, "frame", (6, 0.0), before)
        sweep(b, TOP, profile, "frame", after, (1, 1.0))
        rod(b, (2.42, -0.92, 1.05), (2.53, -0.62, 0.90), 0.10, "frame")
        rod(b, (2.50, -0.90, MID), (2.60, -0.66, MID - 0.13), 0.07, "frame")
    else:
        sweep(b, TOP, profile, "frame", (6, 0.0), (1, 1.0))
    sweep(b, TOP, [(-0.10, EAVE - 0.02), (0.035, EAVE - 0.02), (0.035, EAVE + 0.025), (0.010, EAVE + 0.047), (-0.10, EAVE + 0.047)], "back", (2, 0.0), (5, 1.0))
    b.bone = "posts"
    for i, w in ((0, 0.13), (7, 0.11)):
        with solid(b):
            b.loft([[(x - 0.02 + sx * w * 0.6, y + 0.02 + sy * w * 0.6, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y, z in
                    ((*corner(i, z), z) for z in (0.10, MID, EAVE))], "frame")
    rod(b, (2.545, 1.90, 0.10), (2.475, 1.15, EAVE), 0.09, "frame")


def roof(b, damaged):
    b.bone = "roof"
    outline = list(dict.fromkeys(grown(TOP, -0.115)))
    if damaged:
        x = outline[0][0]
        edge = [(x, -0.90), (2.19, -0.85), (2.23, -0.70), (2.05, -0.62), (2.12, -0.45), (1.97, -0.31), (2.07, -0.15), (1.99, 0.01), (2.17, 0.11), (2.13, 0.26), (x, 0.38)]
        outline[1:1] = edge
        bitten(b, lambda q, w: (*q, ROOF - w), edge, 0.05)
    b.face([b.bm.verts.new((x, y, ROOF)) for x, y in outline], "roof")


def fin(b, index, broken):
    b.bone = f"fin {index}"
    x, y = FINS[index], FIN_Y
    bevelled(b, [(y, 0.03), (y + 0.40, 0.03), (y + 0.40, 0.17), (y + 0.34, 0.27), (y + 0.02, 0.27), (y, 0.24)], "x", x - 0.165, x + 0.165, "team", 0.04, 0.03)
    front = lambda z: 0.05 + 0.02 * z  # noqa: E731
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

    def row(z, back, window=False, heights=None):
        """The back edge steps in twice towards the top, as in the original."""
        f = front(z)
        inner = (0.22, 0.44 if back > 0.54 else back - 0.08) if back > 0.3 else (mix(f, back, 0.35), mix(f, back, 0.7))
        return (f, *inner, back), heights or (z,) * 4, window

    foot = [row(0.25, 0.30), row(1.06, 0.30), row(1.20, 0.585)]
    head = [row(2.06, 0.565), row(2.11, 0.50, True), row(2.38, 0.49), row(2.43, 0.41, heights=(2.40, 2.42, 2.43, 2.43)), row(2.60, 0.38, heights=(2.46, 2.65, 2.77, 2.86))]
    if broken:
        z_broken = lambda k, n: k == n - 1  # noqa: E731
        with b.at(loc=(x, y, 0)):
            plate_([*foot, row(1.33, 0.58, True), row(1.65, 0.575), row(2.02, 0.567, heights=(1.80, 1.93, 2.24, 2.40))])
        # Its point has broken off and lies on the roof.
        z_broken = lambda k, n: k == 0  # noqa: E731
        with b.at(loc=(x + 0.34, -1.33, ROOF + 0.10), rot=(-93, 0, 14)), b.at(rot=(0, 0, 90)), b.at(loc=(0, 0, -2.30)):
            plate_([row(2.36, 0.49, heights=(2.32, 2.27, 2.36, 2.41)), *head[-2:]])
        return
    z_broken = lambda k, n: False  # noqa: E731
    with b.at(loc=(x, y, 0)):
        plate_([*foot, row(1.33, 0.58, True), row(1.65, 0.575), *head])


def rubble(b):
    b.bone = "pad"
    for x, y, s, yaw, part in ((2.50, -0.30, 0.17, 20, "torn"), (2.66, -0.08, 0.12, 55, "steel"), (2.48, 0.28, 0.15, 35, "torn"), (2.76, 0.30, 0.08, 10, "panel"), (2.74, -0.62, 0.07, 70, "torn"),
                               (1.10, -1.86, 0.09, 35, "wall"), (1.32, -1.82, 0.06, 5, "torn"), (-0.62, -1.90, 0.08, 60, "team")):
        b.box((x, y, 0.0 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)
    b.bone = "roof"
    b.box((1.72, -1.02, ROOF + 0.03), (0.13, 0.10, 0.07), "roof", yaw=30, taper=0.02)
    b.box((0.30, -1.10, ROOF + 0.02), (0.12, 0.09, 0.05), "team", yaw=70, taper=0.02)


def shape(b, variant):
    if variant.startswith("arc"):
        b.bone = "cap"
        apex(b)
        if variant == "arc_damaged":
            sparks(b)
        return
    damaged = variant == "damaged"
    b.bone = "pad"
    pad = grown(FOOT, 0.040)
    if damaged:  # the ground plate is broken away in front of the hole
        pad[1:1] = [(2.52, -0.72), (2.38, -0.62), (2.42, -0.42), (2.24, -0.24), (2.33, -0.02), (2.22, 0.14), (2.40, 0.30), (2.36, 0.46), (2.52, 0.54)]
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
    prune(b, ("pad", "inner", "sill", "rim"), lambda bone, part, normal: bone.startswith("fin") and normal.z < -0.9)  # a fin that still lies shows its foot from below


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
VIEW = (0.612, -0.612, 0.5)  # towards the player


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
        b.tube(fork, [0.018, 0.014, 0.008], 3, "spark", cap=True)
        # A blue band behind the white core, turned towards the player.
        for path, wide in ((line, 0.052), (fork, 0.036)):
            for k in range(len(path) - 1):
                p, q = path[k], path[k + 1]
                d = [q[n] - p[n] for n in range(3)]
                s = (d[1] * VIEW[2] - d[2] * VIEW[1], d[2] * VIEW[0] - d[0] * VIEW[2], d[0] * VIEW[1] - d[1] * VIEW[0])
                size = math.sqrt(sum(v * v for v in s)) or 1
                quad = [[c[n] - VIEW[n] * 0.02 + f * s[n] / size * wide for n in range(3)] for c, f in ((p, 1), (p, -1), (q, -1), (q, 1))]
                b.face([b.bm.verts.new(c) for c in quad], "halo")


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
        at, _, (_, _, s) = flat(2.5, 5.1)(f)
        return (0, 0, at[2] - (EAVE - 0.02) * (1 - s)), 0, (1, 1, 1)

    ground = (0, 0, 0.02)
    table = {"pad": Bone((0, 0, 0), late(0.03, 1.5, 2.2)), "sill": Bone((0, 0, 0), late(0.12, 1.5, 2.5)), "rim": Bone((0, 0, 0), lift(2.5, 5.1, EAVE)),
             "ledge": Bone((0, 0, 0), late(MID, 4, 6)), "posts": Bone(ground, flat(2, 5)), "walls": Bone(ground, flat(2.5, 5.1)), "plate": Bone(ground, flat(3, 5)),
             "roof": Bone(ground, lid), "collar": Bone((0, 0, 0), collar),
             "cage": Bone((DOME[0], DOME[1], DOME[2] - SKIRT), cage, "X"), "panels": Bone((DOME[0], DOME[1], DOME[2] - SKIRT), fill)}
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


def paint_walls(t):
    """Folded sheet metal: ochre ribs, dark grooves, nearly black below the ledge; dark red primer between the fins."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["wall"]
    m.coat(t, s, "gdi_brown", 3)
    m.coat(t, s & (z < MID), "gdi_shade", 4)
    front = s & (y < -1.4)
    low = MID + 0.04
    row = (z[front] - low) / (EAVE - low) * 3 % 1
    above = z[front] > low
    m.coat(t, front & (z > low), "gdi_main", 6)
    rib = step(RIB[0], RIB[0] + 0.07, row) * step(RIB[1], RIB[1] - 0.05, row)
    m.darken(t, front, (10 + 13 * (1 - rib)) * above)
    joints = np.array((-0.85, 1.32))
    m.seam(t, front, np.min(np.abs(x[front][:, None] - joints), axis=1), "flap")
    # Worn and dirty without a direction: a grain along the ribs would be timber.
    p = t.p[front]
    m.smudge(t, front, "gdi_shade", 0.40 * step(0.56, 0.68, noise(p, 3.4, 4, 301)))
    m.smudge(t, front, "gdi_sand", 0.35 * step(0.60, 0.68, noise(p, 5.2, 4, 303)) * above * rib)
    # Between the fins and just beside them the old red primer shows on nearly black sheet, as in the original.
    end = FINS[0] + 0.075 + 0.08
    red = front & (x > FINS[1] - 0.10) & (x < end + 0.02)
    p = t.p[red]
    rag = noise(p, (7, 7, 9), 4, 302)
    m.smudge(t, red, "gdi_shade", 0.95 * step(end + 0.02, end - 0.02, x[red] + 0.08 * (rag - 0.5)))
    m.darken(t, red, 7)
    w = step(0.37, 0.41, rag) * step(end, end - 0.02, x[red] + 0.10 * (noise(p, 12, 3, 306) - 0.5))
    t.col[red] = m.mix(t.col[red], RED, 0.92 * w)

    s = t["slat"]
    m.coat(t, s, "gdi_shade", -17)
    s = t["window"]
    m.coat(t, s, "gap", -5)
    m.coat(t, s & (y > BAY), "gdi_shade", -12)  # the slots, with olive in them
    t.rough[s] = 0.9
    s = t["drum"]
    m.coat(t, s, "gdi_shade", 5)
    m.coat(t, t["back"], "gdi_shade", 6)


def paint_roof(t):
    """Calm ochre deck: four large plates, pale and rubbed in the middle, dirt along the rim."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["roof"] & (t.n[:, 2] > 0.8)
    m.coat(t, t["roof"], "gdi_main", 7)
    u, v = x[s], y[s]
    m.plates(t, s, u, v, [(-9, -0.05, -9, 9, "gdi_brown", 9), (-0.05, 1.05, -9, 9, "gdi_main", 7), (1.05, 9, -9, -0.42, "gdi_light", 3), (1.05, 9, -0.42, 9, "gdi_main", 8)], "roof")
    away = np.hypot(u - DOME[0], v - DOME[1]) - R
    worn = step(0.75, 0.25, np.hypot((u - 1.55) * 0.75, v + 0.95)) * step(0.46, 0.62, noise(t.p[s], 3.6, 4, 311))
    m.smudge(t, s, "gdi_pale", 0.62 * worn)
    m.darken(t, s, -5 * worn)
    m.smudge(t, s, "stain", 0.30 * step(0.54, 0.70, noise(t.p[s], 2.2, 4, 312)))
    # Dirt beside the dome only here and there: a closed ring would lie there as a drawn circle before the dome comes.
    m.smudge(t, s, "mud", 0.45 * step(0.34, 0.02, away + 0.34 * (noise(t.p[s], 4, 4, 313) - 0.5)) * step(0.46, 0.60, noise(t.p[s], 1.7, 3, 315)))
    edge = np.minimum(np.abs(v - TOP[0][1]), np.abs(u - TOP[0][0])) - 0.13
    m.smudge(t, s, "mud", 0.50 * step(0.10, 0.0, edge + 0.12 * (noise(t.p[s], 6, 4, 314) - 0.5)))


def paint_steel(t):
    """The light frame, darker grey plate with the slots, thin parts."""
    import materials as m
    import materials_gdi as g
    from paint_lib import step

    z = t.p[:, 2]
    s = t["frame"]
    m.coat(t, s, "steel", -8)
    g.bare_steel(t, s, 321, streak=0.16, dark=0.22)
    m.darken(t, s, 5 * step(0.30, 0.0, z[s]))
    s = t["panel"]
    m.coat(t, s, "steel_dark", -8, 2)
    g.bare_steel(t, s, 322, streak=0.10, dark=0.18)
    m.coat(t, t["steel"], "steel_dark", -6)
    m.coat(t, t["dark"], "machinery")
    m.coat(t, t["pad"], "machinery", 5)


def edges(faces):
    return sorted({tuple(sorted((f[j], f[(j + 1) % 3]))) for f in faces for j in range(3)})


def beside(q, points, pairs):
    """The nearest strut of every texel on the dome and how far it is, in metres. q: places on the dome of radius 1."""
    import numpy as np

    which, near = np.zeros(len(q), int), np.full(len(q), 9.0, np.float32)
    for i, (u, v) in enumerate(pairs):
        a, c = (np.array(points[k], np.float32) for k in (u, v))
        s = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
        d = np.linalg.norm(q - a - s[:, None] * (c - a), axis=1)
        closer = d < near
        which[closer], near[closer] = i, d[closer]
    return which, near * R


def seen(q):
    """Places on the dome in the player's view: to the right, and up."""
    import numpy as np

    return q @ np.array((0.707, 0.707, 0), np.float32), q @ np.array((-0.354, 0.354, 0.866), np.float32)


def paint_dome(t):
    """After all dirt: every panel its own tone, the brightest at the upper left; brown struts, dark red ones at the lower right, some
    nearly black."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    z = t.p[:, 2]
    dome = (z > DOME[2] - SKIRT - 0.03) & (np.linalg.norm(t.p - np.array(DOME, np.float32), axis=1) < R + 0.12)
    points, faces = geodesic()
    pairs, corners = edges(faces), np.array(points, np.float32)
    s = t["team"] & dome
    q = (t.p[s] - np.array(DOME, np.float32)) / R
    mids = np.array([corners[list(f)].mean(0) for f in faces])
    way = mids / np.linalg.norm(mids, axis=1)[:, None]
    which = ((q / np.linalg.norm(q, axis=1)[:, None]) @ way.T).argmax(1)
    right, up = seen(way)
    front = way @ np.array(VIEW, np.float32)
    tone = np.random.default_rng(3).uniform(-4, 4, len(faces)) - 14 * step(0.05, 0.75, right) + 5
    light = np.where(front > 0.55, 0.55 * up - 0.9 * np.abs(right + 0.32), -9)
    tone[np.argsort(-light)[:3]] = (33, 25, 19)
    _, near = beside(q, points, pairs)
    p = t.p[s]
    m.darken(t, s, -tone[which] + 7 * step(0.13, 0.04, near + 0.05 * (noise(p, 9, 3, 331) - 0.5)))
    m.smudge(t, s, "soot", 0.22 * step(0.28, 0.02, z[s] - ROOF + 0.20 * (noise(p, 5, 3, 332) - 0.5)))
    t.rough[s] = np.maximum(t.rough[s], 0.40)

    s = t["strut"] & dome
    q = (t.p[s] - np.array(DOME, np.float32)) / R
    which, _ = beside(q, points, pairs)
    middle = np.array([corners[list(e)].mean(0) for e in pairs])
    right, up = seen(middle)
    front = middle @ np.array(VIEW, np.float32) > 0.05
    luck = np.random.default_rng(8).uniform(-0.45, 0.45, len(pairs))
    kind = np.zeros(len(pairs), int)
    kind[np.argsort(-(0.55 * right - 0.75 * up + 1.1 * luck + np.where(front, 0, -9)))[: int(0.30 * front.sum())]] = 1  # most of them low and on the right
    kind[(kind == 0) & (0.5 * right + 0.3 * up - luck > 0.38)] = 2
    p = t.p[s]
    grain = (0.80 + 0.40 * noise(p, 13, 3, 333))[:, None]
    for i, colour in enumerate((m.P["gdi_brown"] * 0.86, RED, np.array((0.165, 0.125, 0.050)))):
        one = kind[which] == i
        k = np.flatnonzero(s)[one]
        t.col[k] = colour * grain[one]
        if i == 1:  # old paint: here and there the brown comes through
            w = step(0.55, 0.61, noise(p[one], 5.5, 4, 334))
            t.col[k] = m.mix(t.col[k], m.P["gdi_brown"] * 0.7, 0.85 * w)
    t.rough[s] = 0.62


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, rgb, step

    x, y, z = t.p.T
    if variant.startswith("arc"):
        m.coat(t, t["strut"], "gdi_brown", -6)
        m.coat(t, t["steel"], "steel_dark")
        s = t["spark"]
        t.col[s], t.glow[s], t.rough[s] = rgb(235, 240, 255), rgb(225, 235, 255), 0.5
        s = t["halo"]
        t.col[s], t.glow[s], t.rough[s] = rgb(30, 45, 230), rgb(40, 60, 255), 0.5
        return
    g.quiet(t, t["pad"])
    g.quiet(t, t["roof back drum"] & (z > ROOF - 0.10) & (np.hypot(x - DOME[0], y - DOME[1]) < R + 0.40))
    g.quiet(t, t["wall roof"] & (np.min([np.abs(x - f) for f in FINS], axis=0) < 0.45) & (y < -1.1))
    g.quiet(t, t["frame"] & (y < -1.1) | t["back"])
    t.bend[t["post team"] & (y < -1.3)] = 0
    g.quiet(t, t["panel window"] & (y > BAY - 0.02) & (x > 2.3), 0.9)
    g.quiet(t, t["team strut"] & (z > DOME[2] - SKIRT - 0.02) & (y > -1.05), 0.85)
    t.bend[t["wall frame roof"] & (noise(t.p, 1.5, 2, 340) > 0.47)] = 0  # ink beside the frame only in places

    for part in (paint_walls, paint_roof, paint_steel):
        part(t)
    m.coat(t, t["team post"], "team", 0)
    m.coat(t, t["strut"], "gdi_brown")
    s = t["post"]
    m.seam(t, s, np.minimum(np.abs(z[s] - 1.13), np.abs(z[s] - 1.86)), "vehicle")
    m.smudge(t, s, "stain", 0.22 * step(0.50, 0.68, noise(t.p[s] * np.array((1, 1, 0.22), np.float32), 11, 4, 333)))

    ochre, team, steel = t["wall roof drum back"], t["team post"], t["frame panel steel"]
    g.hull_light(t, t["roof"], 0.9)
    g.hull_light(t, team, 0.7, 341)
    boards = t["wall"] & (y < -1.4)
    g.hull_wear(t, ochre & ~boards, 342, np.full((ochre & ~boards).sum(), 0.4, np.float32), 0.8)
    g.hull_wear(t, boards, 345, np.full(boards.sum(), 0.4, np.float32), 0.35)
    g.hull_wear(t, team, 343, (z[team] < 0.9).astype(np.float32), 0.6)
    m.weathered(t, team)
    g.nicks(t, ochre | team, 344)
    m.foot(t, t["post team"] & (y < -1.3), 0.02, 0.30, k=0.5)
    m.grime(t, t["wall roof frame panel post"])
    m.contact(t, ~t["pad window"])
    m.finish(t, ~t["pad window torn inner"])
    g.black_openings(t, t["window"] & (y < BAY))
    paint_dome(t)
    m.darken(t, t["panel"], -17)
    m.retint(t, t["panel"], strong=0.35)
    m.darken(t, t["panel"] & (x > mix(2.555, 2.475, (z - 0.05) / (EAVE - 0.04)) + 0.004) & (z < EAVE), 9)  # the borders of the slots
    m.darken(t, t["drum"] & (z > ROOF - 0.1), 19)
    m.retint(t, t["drum"], to=(88, 20))
    t.metal[steel] = 0.3
    t.metal[ochre | team | t["strut slat"]] = np.minimum(t.metal[ochre | team | t["strut slat"]], 0.3)
    s = t["inner"]
    m.coat(t, s, "machinery", -8)
    t.rough[s] = 0.95
    if variant == "damaged":
        paint_damage(t)


def paint_damage(t):
    """A nearly black olive inside, soot round the breaks, cracks close to them."""
    from scipy.spatial import cKDTree

    import materials as m
    import numpy as np
    from paint_lib import fractures, noise, step

    y = t.p[:, 1]
    s = t["torn"]
    m.coat(t, s, "gdi_shade", 1)
    m.retint(t, s, to=(100, 14))
    m.darken(t, s, -5 + 14 * step(0.42, 0.62, noise(t.p[s], 5, 4, 9)))
    t.rough[s], t.metal[s], t.ao[s] = 0.95, 0, np.maximum(t.ao[s], 0.5)
    at = s & (t.p[:, 0] > 1.9) & (t.p[:, 2] > 0.1)
    whole = t["wall roof frame panel slat pad"]
    d, _ = cKDTree(t.p[at][::7]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.045)
    # Dull brown patches on the roof, as in the original.
    s = t["roof"] & (y < 0.4)
    m.smudge(t, s, "gdi_shade", 0.45 * step(0.52, 0.62, noise(t.p[s], 3.1, 4, 351)))
    near = np.zeros(len(t.p), np.float32)
    near[whole] = step(0.34, 0.10, d)
    mask = fractures(t.p * 0.66) * step(0.30, 0.55, near)
    m.cracks(t, slice(None), mask * t["wall roof panel"])
    # Soot round the hole of the dome.
    s = t["team strut"] & (t.p[:, 2] > DOME[2]) & (y > -1.05)
    way = (t.p[s] - np.array(DOME, np.float32)) / R
    hole = np.array(HOLE) / np.linalg.norm(HOLE)
    off = np.arccos(np.clip(way @ hole / np.linalg.norm(way, axis=1), -1, 1))
    m.smudge(t, s, "soot", 0.75 * step(0.78, 0.42, off + 0.30 * (noise(t.p[s], 6, 4, 352) - 0.5)))
