"""Nod Radar (NARADR), 2x2 cells: a dark cone with three overlapping rims, wings that sweep round its back, and a big dish of slats that turns and nods.

Shape and places from the sprite, surface from Westwood's render. Measured on the sprite: px = 48 + 12 (x + y), py = 96 - 6 (y - x) - 14.7 z.
An azimuth of -45 degrees looks at the player. The front of the building is -Y: a ramp with the emblem between two doorways."""
import math

import numpy as np

from buildup_poses import GONE, grow, mix, move, ramp, turn
from kit import burst, solid
from materials_nod import calm_red, crack_lines, nod_black, nod_grime, nod_plates, nod_steel, unround

NAME = "nod_radar"
FOLDER, ART = "structures/nod", "structures/nod/nod_radar_art.tres"
SIZE = {"": 1536, "damaged": 1536, "dish": 1024, "dish_damaged": 1024}
VARIANTS = ("", "damaged", "dish", "dish_damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True
BEVEL = 0.012
SHARP = 32.0
PARTS = ["cone", "lip", "wing", "end", "leg", "well", "team", "frame", "shield", "neck", "steel", "slats", "back", "rim", "mast", "pod", "lamp", "torn", "core"]

C = (0.09, 0.06)  # axis of the cone and of the dish
# Line of the cone (height, radius); its two rims overhang it, the third one is the ring in the owner's colour.
LINE = [(0.0, 1.30), (0.28, 1.195), (0.50, 1.125), (0.65, 1.085), (0.82, 1.015), (1.0, 0.935), (1.2, 0.83), (1.385, 0.725)]
LIPS, SLOT, DEEP = (1.0, 1.2), 0.090, 0.110  # upper edges of the two slots cut into the collar, how high and how deep they are
STEPS = (-140.0, -32.0)  # azimuths between which they run; the rest of the collar is plain, as in the render
# The front below DOOR: x and y on the ground and at the lintel; legs, doorways and the ramp between them.
DOOR = 0.50
FRONT = [((-0.97, -1.07), -133.0), ((-0.75, -1.13), -0.66), ((-0.40, -1.255), -0.34), ((-0.02, -1.275), -0.01), ((0.36, -1.255), 0.32), ((0.73, -1.15), 0.66), ((1.10, -1.03), -47.0)]
WELLS = (1, 4)  # columns of FRONT after which a doorway lies
WINGS = ((-47.0, -20.0), (220.0, 200.0))  # azimuths of both ends, on the ground and at the top
RING = [(0.50, 1.37), (0.738, 1.370), (0.730, 1.405), (0.703, 1.450), (0.662, 1.474), (0.535, 1.474), (0.50, 1.450)]  # its foot overhangs the deck
SHIELD, SIGN = (0.0, -1.065, 0.675), 0.58
# Outline of paint_lib.nod_shield(), which can't be imported in Blender.
NOD_FRAME = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))
MASTS = {"mast_left": (-133, 1.355, 0.43, 1.20), "mast_right": (29, 1.085, 0.99, 1.08)}  # azimuth, radius, height of the foot, length
# The dish: hinge, height of its middle above that, radius, depth; how steep it looks up at rest.
HINGE, REACH, DISH_R, DISH_D = (C[0], C[1] + 0.11, 2.46), 0.16, 0.97, 0.27
WING_HOLES = [(np.array((C[0] + 1.33 * math.cos(math.radians(-5)), C[1] + 1.33 * math.sin(math.radians(-5)), 0.55)), 0.33, (0.85, 1.3, 1.0), 4, 0.27),
              (np.array((C[0] + 1.45 * math.cos(math.radians(-172)), C[1] + 1.45 * math.sin(math.radians(-172)), 0.56)), 0.20, (1.0, 1.3, 0.8), 9, 0.14)]
CONE_HOLES = [(np.array((C[0] + 1.02 * math.cos(math.radians(-136)), C[1] + 1.02 * math.sin(math.radians(-136)), 0.74)), 0.19, (1.3, 1.4, 0.9), 2, 0.14),
              (np.array((C[0] + 0.87 * math.cos(math.radians(-78)), C[1] + 0.87 * math.sin(math.radians(-78)), 1.10)), 0.23, (1.45, 1.4, 0.75), 6, 0.14)]
STEEP = {False: 55.7, True: 39.0}
SMALL = ((-52, 0.600, 1.715, -52), (34, 0.665, 1.87, 4))  # the two small dishes on the neck: azimuth, radius, height, azimuth of their look: at rest the camera sees both faces


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def on(az, r, z):
    a = math.radians(az)
    return (C[0] + r * math.cos(a), C[1] + r * math.sin(a), z)


def line_r(z):
    return float(np.interp(z, [q[0] for q in LINE], [q[1] for q in LINE]))


def away(az, middle, full, end):
    """1 near an azimuth, 0 beyond `end` degrees from it."""
    d = abs((az - middle + 180) % 360 - 180)
    k = min(1.0, max(0.0, (end - d) / (end - full)))
    return k * k * (3 - 2 * k)


def towards(b, points, part, way):
    """A face that looks in the direction `way`."""
    q = [np.array(p, float) for p in points]
    n = sum((np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1)), np.zeros(3))
    if np.dot(n, way) < 0:
        points = points[::-1]
    verts = [b.bm.verts.new(p) for p in points]
    f = b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])
    return f


# --- The cone ---

def rows(fine=False):
    """(height, how far it stands out from the smooth cone, whether that is inside a slot) from the ground up."""
    out = [(z, 0.0, False) for z in ((0.0, 0.28, 0.50, 0.57, 0.65, 0.73, 0.82, 0.88) if fine else (0.0, 0.28, 0.50, 0.65, 0.82))]
    for z in LIPS:
        out += [(z - SLOT, 0.012, False), (z - SLOT + 0.012, -DEEP, True), (z - 0.004, -DEEP, True), (z, 0.018, False)]
    return [*out, (1.30, 0.0, False), (1.385, 0.0, False)]


def columns(fine):
    """Azimuths of the columns, and for those of the front their number in FRONT."""
    front = []
    for i, (_, top) in enumerate(FRONT):
        if top < -1:
            front.append((top, i))
        else:
            front.append((math.degrees(math.atan2(-math.sqrt(line_r(DOOR) ** 2 - (top - C[0]) ** 2), top - C[0])), i))
    a, z = STEPS
    rest = [-40.0, z, z + 0.4, *np.arange(-20, 205, 5.0 if fine else 10.0), 204.0, a + 359.6, a + 360]
    return front + [(float(q), None) for q in rest]


# Radius of the plain part of the collar: one smooth curve over the edges of the steps, without a line of its own.
PLAIN = np.polyfit((0.65, 0.82, 1.0, 1.2, 1.385), (1.085, 1.028, 0.968, 0.872, 0.725), 4)


def plain(z):
    return float(np.polyval(PLAIN, z)) if z > 0.65 else line_r(z)


LEFT = (-53.0, STEPS[1])  # what the holes leave of the slots


def stepped(az, damaged=False):
    az = (az + 180) % 360 - 180
    return (LEFT if damaged else STEPS)[0] - 0.01 < az < STEPS[1] + 0.01


def front_point(i, z):
    (x, y), top = FRONT[i]
    a = columns(False)[i][0]
    k = z / DOOR
    k = 0.72 * k + 0.28 * (1 - (1 - k) ** 2)  # the feet flare out
    p = np.array(on(a, line_r(DOOR), z))
    return tuple(mix(np.array((x, y, z)), p, k))


def cone(b, damaged):
    b.bone = "cone"
    line, low = rows(damaged), columns(damaged)
    # The ground plan of the front is coarse; from the lintel upwards the round of it gets another column halfway.
    high, start = [], []
    for c, (a, i) in enumerate(low):
        start.append(len(high))
        high.append((a, i))
        if c < len(FRONT):
            after = low[c + 1][0]
            ends = [q for q in (LEFT[0] - 0.4, LEFT[0]) if damaged and a < q < after]
            high += [(q, None) for q in sorted([*ends, *([] if any(abs(q - (a + after) / 2) < 4 for q in ends) else [(a + after) / 2])])]
    first, turn = len(b.bm.faces), next(k for k, q in enumerate(line) if q[0] > 0.7)
    grid = []
    for k, (z, out, slot) in enumerate(line):
        row = []
        for a, i in high if k >= turn else low:
            if slot and not stepped(a, damaged):
                row.append(None)
            elif i is not None and z < DOOR:
                row.append(b.bm.verts.new(front_point(i, z)))
            else:
                row.append(b.bm.verts.new(on(a, plain(z) + (out if stepped(a, damaged) else 0.0), z)))
        grid.append(row)
    n, m = len(low), len(high)
    behind = lambda k, c, cols: damaged and line[k][0] < 0.90 and cols[c][1] is None and -20 <= cols[c][0] < 20  # noqa: E731  the pocket of the big hole needs the room
    for k in range(turn):
        for c in range(n):
            j = (c + 1) % n
            if line[k][0] < DOOR and c in WELLS or behind(k + 1, c, low):
                continue
            part = "leg" if line[k][0] < DOOR and c < len(FRONT) - 1 else "cone"
            top = [grid[k + 1][c], grid[k + 1][j]] if k + 1 < turn else [grid[k + 1][q % m] for q in range(start[c], (start[j] or m) + 1)]
            b.face((grid[k][c], grid[k][j], *top[::-1]), part)
    for c in range(m):
        j, k = (c + 1) % m, turn
        while k < len(line) - 1:
            if grid[k + 1][c] and grid[k + 1][j] or not (grid[k + 1][c] or grid[k + 1][j]):
                e = k + 1 if grid[k + 1][c] else k + 3
                if not behind(e, c, high):
                    b.face((grid[k][c], grid[k][j], grid[e][j], grid[e][c]), "lip" if line[k][2] else "cone")
                k = e
                continue
            # The end of a slot: one upright wall from the ledge to the lip.
            deep, flush = (c, j) if grid[k + 1][c] else (j, c)
            wall = [grid[q][deep] for q in range(k, k + 4)] + [grid[k + 3][flush], grid[k][flush]]
            b.face(wall if deep == j else wall[::-1], "lip")
            for p, q in zip(wall, wall[1:] + wall[:1]):  # cut free all round, else its dark paint lies on the skin
                b._seam(p, q)
            k += 3
    for k, (z, _, _) in enumerate(line):
        if z in LIPS or abs(z + SLOT - LIPS[0]) < 1e-6 or abs(z + SLOT - LIPS[1]) < 1e-6:
            for c in range(m):
                if stepped(high[c][0], damaged) and stepped(high[(c + 1) % m][0], damaged):
                    b._seam(grid[k][c], grid[k][(c + 1) % m])
    ends = (0, len(FRONT) - 1, len(FRONT) + (n - len(FRONT)) // 2)  # where the skin is cut for the texture
    for k in range(turn - 1):
        for c in ends:
            b._seam(grid[k][c], grid[k + 1][c])
    for c in ends:
        b._seam(grid[turn - 1][c], grid[turn][start[c]])
        up = [row[start[c]] for row in grid[turn:] if row[start[c]]]
        for p, q in zip(up, up[1:]):
            b._seam(p, q)
    if damaged:
        tear_cone(b, first)
    # Under the ring: a deck, and the well in which the neck turns.
    b.lathe((*C, 0), [(0.725, 1.385, "cone"), (0.515, 1.39, "well"), (0.515, 1.20, "well"), (0, 1.20, "well")], 32)
    for c in WELLS:
        doorway(b, c)


def doorway(b, c):
    """Walls, lintel and a door far inside; its floor is the ground."""
    zs, deep = (0.0, 0.28, DOOR), 0.52
    left, right = ([np.array(front_point(i, z)) if z < DOOR else np.array(on(columns(False)[i][0], line_r(DOOR), z)) for z in zs] for i in (c, c + 1))
    mid = (left[2] + right[2]) / 2
    inn = unit((C[0] - mid[0], C[1] - mid[1], 0))
    side = np.array((-inn[1], inn[0], 0))
    back = lambda p: p + inn * (np.dot(mid - p, inn) + deep)  # noqa: E731
    for rim, way in ((left, -side), (right, side)):
        way = way if np.dot(way, mid - rim[2]) > 0 else -way
        towards(b, [tuple(p) for p in rim] + [tuple(back(rim[2])), tuple(back(rim[0]))], "well", way)
    towards(b, [tuple(left[2]), tuple(right[2]), tuple(back(right[2])), tuple(back(left[2]))], "well", (0, 0, -1))
    towards(b, [tuple(back(left[0])), tuple(back(right[0])), tuple(back(right[2])), tuple(back(left[2]))], "well", -inn)


def ring(b, damaged):
    b.bone = "ring"
    if not damaged:
        b.lathe((*C, 0), [(r, z, "team") for r, z in RING[1:]] + [(*RING[0], "team")], 32)
        return
    # The left part has gone; the front of it has slid down over the rims.
    ring_piece(b, -22, 178, lambda p, k: p, 18)
    b.bone = "cone"

    def slid(p, k):
        q = np.array(p) - (*C, 1.42)
        a = math.radians(-46)
        out, side = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        u, v, w = q @ out - 0.60, q @ side, q[2]
        tip = math.radians(34)
        u, w = u * math.cos(tip) + w * math.sin(tip), w * math.cos(tip) - u * math.sin(tip)
        return tuple(np.array((*C, 1.42)) + out * (u + 0.745) + side * (v + 0.05) + (0, 0, w - 0.115))

    ring_piece(b, -72, -27, slid, 7, taper=True)


def ring_piece(b, a0, a1, place, count, taper=False):
    rng = np.random.default_rng(4)
    m, rows_ = len(RING), []
    for i in range(count + 1):
        k = i / count
        rough = [(rng.random() - 0.5) * 7 if i in (0, count) else 0.0 for _ in RING]
        rows_.append([b.bm.verts.new(place(on(mix(a0, a1, k) + e, r, z), k)) for (r, z), e in zip(RING, rough)])
    for lo, hi in zip(rows_, rows_[1:]):
        for k in range(m):
            j = (k + 1) % m
            b.face((lo[k], hi[k], hi[j], lo[j]), "team")
        b._seam(lo[0], hi[0])
    b.face(rows_[0], "torn")
    b.face(rows_[-1][::-1], "torn")
    for end in (rows_[0], rows_[-1]):
        for k in range(m):
            b._seam(end[k], end[(k + 1) % m])


def fittings(b):
    """The shield on the ramp, lamps over the doorways."""
    b.bone = "shield"
    slope = math.atan2(line_r(0.50) - line_r(0.85), 0.35)
    up, n = np.array((0, math.sin(slope), math.cos(slope))), np.array((0, -math.cos(slope), math.sin(slope)))
    base = np.array(SHIELD)

    def outline(k, d):
        return [tuple(base + np.array(((x - 50) / 100 * SIGN * k, 0, 0)) + up * SIGN * ((50 - y) / 100 * k) + n * d) for x, y in NOD_FRAME[::-1]]

    b.loft([outline(1.12, -0.07), outline(1.12, 0.018), outline(1.05, 0.034), outline(0.96, 0.034), outline(0.95, 0.018)], "frame", top="shield", floor=False)
    b.bone = "cone"
    for x in (-0.555, 0.535):
        z = 0.605
        r = line_r(z)
        a = math.atan2(-math.sqrt(r * r - (x - C[0]) ** 2), x - C[0])
        with b.at(loc=on(math.degrees(a), r, z), rot=(0, 90 - math.degrees(slope), math.degrees(a))):
            with solid(b):
                b.loft([[(u * k, v * k, w) for u, v in ((-0.045, -0.105), (0.045, -0.105), (0.045, 0.105), (-0.045, 0.105))] for k, w in ((1.0, -0.03), (1.0, 0.026), (0.86, 0.036))], "frame")
            for v in (-0.054, 0.054):
                b.lathe((0, v, 0), [(0.032, 0.034, "lamp"), (0.024, 0.047, "lamp"), (0, 0.050, "lamp")], 8)


# --- The wings ---

def wing_top(az):
    """Height at which the wing meets the cone."""
    return 0.94 + 0.27 * away(az, 95, 45, 112)


def wing_point(u, s):
    """u: 0 at the right end, 1 at the left; s: 0 on the ground, 1 at the top."""
    (a0, a1), (z0, z1) = WINGS
    k = s ** 1.7
    az = mix(mix(a0, a1, k), mix(z0, z1, k), u)
    ground = 1.87 + 0.33 * max(0.0, (u - 0.80) / 0.20) ** 1.6
    top = wing_top(az)
    end = line_r(top) - 0.025
    t = max(0.0, (s - 0.075) / 0.925)
    r = ground if s <= 0.075 else mix(ground, end, t) + (0.055 + 0.07 * max(0.0, (u - 0.78) / 0.22)) * math.sin(math.pi * t)
    return on(az, r, top * s)


def wings(b, damaged):
    b.bone = "wing"
    first = len(b.bm.faces)
    levels = (0.0, 0.075, 0.16, 0.25, 0.34, 0.43, 0.51, 0.59, 0.67, 0.75, 0.83, 0.91, 1.0) if damaged else (0.0, 0.075, 0.30, 0.54, 0.78, 1.0)
    count = 66 if damaged else 27
    grid = [[b.bm.verts.new(wing_point(i / count, s)) for s in levels] for i in range(count + 1)]
    for i, (p, q) in enumerate(zip(grid, grid[1:])):
        for k in range(len(levels) - 1):
            b.face((p[k], q[k], q[k + 1], p[k + 1]), "wing")
            if i % (count // 3) == 0 and i:
                b._seam(p[k], p[k + 1])
    for u, row in ((0, grid[0]), (1, grid[-1])):
        # The end: a sloping face from the edge of the wing to the leg of the cone, behind a thick rim.
        a0, a1 = columns(False)[len(FRONT) - 1 if u == 0 else 0][0], WINGS[u][1]
        a0 = a0 + (360 if u else 0)
        inner = []
        for s in levels:
            z = wing_top(a1) * s
            q = np.array(on(mix(a0, a1, s ** 1.7), line_r(z), z))
            if z < DOOR:  # along the leg
                q = mix(np.array(front_point(len(FRONT) - 1 if u == 0 else 0, z)), q, z / DOOR * 0.999)
            inner.append(tuple(q + (np.array((*C, z)) - q) * 0.035))  # a little inside it
        edge = [np.array(v.co) for v in row]
        rim = [e + unit(np.array(i) - e + 1e-9) * min(0.085, 0.4 * np.linalg.norm(np.array(i) - e)) for e, i in zip(edge, inner)]
        # The step behind the rim ends at half height, all at once: thinner than a texel it would make a dotted line.
        half = next(k for k, s in enumerate(levels) if s >= 0.5)
        low = [r + (0, 0.035, 0) for r in rim[:half + 1]]
        verts = [[b.bm.verts.new(tuple(p)) for p in one] for one in (edge, rim, low, inner)]
        side = 1 if u == 0 else -1

        def band(g, h, k, part):
            b.face((g[k], g[k + 1], h[k + 1], h[k])[::side], part)
            b._seam(h[k], h[k + 1])

        edge, rim, low, inner = verts
        for k in range(len(levels) - 1):
            band(edge, rim, k, "wing")
            b._seam(edge[k], edge[k + 1])
            if k < half:
                band(rim, low, k, "end")
                band(low, inner, k, "end")
            else:
                band(rim, inner, k, "end")
        towards(b, [tuple(v.co) for v in (rim[half], inner[half], low[half])], "end", (0, 0, -1))
    if damaged:
        tear_wings(b, first)


def blown(centre, r, squash, seed):
    """Test for places inside a ragged hole; squash: its half axes round the building, outwards and up, as shares of r."""
    a = math.atan2(centre[1] - C[1], centre[0] - C[0])
    side, out = np.array((-math.sin(a), math.cos(a), 0)), np.array((math.cos(a), math.sin(a), 0))

    def inside(co):
        q = np.array(co) - centre
        u, v, w = q @ side / squash[0], q @ out / squash[1], q[2] / squash[2]
        t = math.atan2(w, u)
        return math.sqrt(u * u + v * v + w * w) < r * (1 + 0.16 * math.sin(2 * t + seed) + 0.10 * math.sin(5 * t + 2 * seed))

    return inside


def tear(b, first, holes):
    """The holes, each with a black pocket behind it, so that no back of a sheet shows in there."""
    for centre, r, squash, seed, deep in holes:
        middle = np.array((*C, centre[2] - 0.15))
        burst(b, first, blown(centre, r, squash, seed), tuple(middle), 0.070, 0.022, seed=seed)
        rims = [e for f in b.bm.faces if f[b.part] == b.ids["torn"] for e in f.edges if len(e.link_faces) == 1]
        verts = {v for e in rims for v in e.verts}
        hollow = sum((np.array(v.co) for v in verts), np.zeros(3)) / len(verts)
        way = unit(middle - hollow)
        # The floor is flat: a tip with a fan of faces round it catches the light as a star.
        floor = {v: b.bm.verts.new(tuple(q + way * (deep + (hollow - q) @ way))) for v in verts for q in (mix(np.array(v.co), hollow, 0.10),)}
        tip = b.bm.verts.new(tuple(hollow + way * deep))
        for e in rims:
            loop = next(x for x in e.link_faces[0].loops if x.edge == e)
            p, q = loop.vert, loop.link_loop_next.vert
            b.face((q, p, floor[p], floor[q]), "core")
            b.face((floor[q], floor[p], tip), "core")
            b._seam(p, q)
            b._seam(floor[p], floor[q])


def wing_r(az, z):
    """Radius of the wing at a height."""
    s = z / wing_top(az)
    (a0, a1), (z0, z1) = WINGS
    k = s ** 1.7
    x, y, _ = wing_point((az - mix(a0, a1, k)) / (mix(z0, z1, k) - mix(a0, a1, k)), s)
    return math.hypot(x - C[0], y - C[1])


def tear_wings(b, first):
    tear(b, first, WING_HOLES)
    # What still stands across the big one, well behind the skin: ribs of the wing, bent, one of them broken off.
    for az, hi, w, lean in ((-9, 0.90, 0.060, 3), (2, 0.88, 0.065, -2), (11, 0.52, 0.055, 2)):
        zs = (0.20, 0.45 if hi > 0.6 else 0.36, hi)
        pts = [on(az + lean * i, wing_r(az, z) - 0.215 - 0.02 * (i == 1), z) for i, z in enumerate(zs)]
        for p, q in zip(pts, pts[1:]):
            b.beam(p, q, w, w * 0.8, "torn")


def tear_cone(b, first):
    tear(b, first, CONE_HOLES)
    for p, q, w in ((on(-143, 0.99, 0.60), on(-140, 0.94, 0.80), 0.045), (on(-130, 1.00, 0.60), on(-133, 0.985, 0.69), 0.045)):
        b.beam(p, q, w, w, "torn")


def rubble(b, spots, seed=3):
    """Broken plates on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    b.bone = "cone"
    for x, y, s, part in spots:
        turned, sides = rng.random() * math.tau, 5
        base = [(x + s * 0.62 * math.cos(turned + math.tau * i / sides) * k, y + s * 0.42 * math.sin(turned + math.tau * i / sides) * k) for i, k in enumerate(0.75 + 0.5 * rng.random(sides))]
        lift = s * (0.12 + 0.35 * rng.random(sides))
        b.prism([(u, v, 0.0) for u, v in base], [(x + (u - x) * 0.85, y + (v - y) * 0.85, h) for (u, v), h in zip(base, lift)], part)


def antenna(b, name, broken):
    """An old mast of olive tubes in a dark foot, with a box and a short arm near its tip."""
    b.bone = name
    az, r, z, high = MASTS[name]
    x, y, _ = on(az, r, 0)
    if name == "mast_left":
        b.lathe((x, y, z), [(0.115, -0.22, "pod"), (0.100, 0.02, "pod"), (0.070, 0.075, "pod"), (0.036, 0.085, "pod")], 10)
    else:
        b.lathe((x, y, z), [(0.095, -0.10, "pod"), (0.095, 0.06, "pod"), (0.060, 0.10, "pod"), (0.030, 0.105, "pod")], 10)
    if broken:
        b.lathe((x, y, z), [(0.040, 0.080, "pod"), (0, 0.090, "pod")], 8)
        b.tube([(x, y, z + 0.05), (x, y, z + 0.17), (x - 0.02, y - 0.015, z + 0.23)], 0.030, 8, "mast", cap=True)
        return
    b.lathe((x, y, z), [(0.036, 0.05, "mast"), (0.036, 0.25, "mast"), (0.046, 0.262, "mast"), (0.044, 0.30, "mast"), (0.030, 0.315, "mast"), (0.030, 0.50, "mast"), (0.042, 0.515, "mast"),
                        (0.040, 0.56, "mast"), (0.026, 0.575, "mast"), (0.025, high, "mast"), (0, high, "mast")], 6)
    b.box((x, y, z + high * 0.80), (0.095, 0.075, 0.10), "pod", yaw=20, floor=True, taper=0.008)
    b.beam((x, y, z + high * 0.84), (x - 0.11, y - 0.05, z + high * 0.86), 0.034, 0.034, "pod")


# --- What turns ---

def frame(damaged):
    """Axes of the dish: right, up and forward, and the middle of the bowl."""
    e = math.radians(STEEP[damaged])
    ahead = np.array((0, -math.cos(e), math.sin(e)))
    return np.array((1.0, 0, 0)), np.array((0, math.sin(e), math.cos(e))), ahead, np.array(HINGE) + ahead * REACH


def spindle(b, base, ahead, line, segs):
    """A lathe along any axis: (radius, metres along it, part)."""
    tilt, yaw = math.degrees(math.acos(np.clip(ahead[2], -1, 1))), math.degrees(math.atan2(ahead[1], ahead[0]))
    with b.at(loc=tuple(base), rot=(0, tilt, yaw)):
        b.lathe((0, 0, 0), line, segs)


def bite(az, r):
    """Whether this piece of the damaged dish has gone. az from its right, seen from the front."""
    a = az % 360
    if 152 < a < 230:
        return r > 0.30 + 0.12 * math.sin(a * 0.31) + 0.25 * max(0.0, (a - 215) / 15)
    if 6 < a < 47:
        return r > 0.66 + 0.30 * ((a - 27) / 20) ** 2
    return 96 < a < 104 and r > 0.86


def bowl(b, damaged):
    right, up, ahead, vertex = frame(damaged)
    radii = (0.17, 0.40, 0.62, 0.81, DISH_R)
    segs, last = 40, len(radii) - 1

    def point(i, r, back):
        a = math.tau * i / segs
        return vertex + (right * math.cos(a) + up * math.sin(a)) * r + ahead * (DISH_D * (r / DISH_R) ** 2 - (0.030 if back else 0.0))

    gone = lambda i, k: damaged and bite(360 * (i + 0.5) / segs, (radii[k] + radii[k + 1]) / 2)  # noqa: E731
    rough = np.random.default_rng(5).normal(0, 0.042, (segs, len(radii), 2))
    sides = [[[None] * len(radii) for _ in range(segs)] for _ in range(2)]
    for s in (0, 1):
        for i in range(segs):
            for k, r in enumerate(radii):
                q = point(i, r, s)
                if damaged and len({gone(j, m) for j in (i - 1, i) for m in (k - 1, k) if 0 <= m < last}) > 1:
                    q = q + right * rough[i][k][0] + up * rough[i][k][1]
                sides[s][i][k] = b.bm.verts.new(q)
    face, back = sides
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(last):
            if gone(i, k):
                continue
            b.face((face[i][k], face[i][k + 1], face[j][k + 1], face[j][k]), "slats")
            b.face((back[i][k], back[j][k], back[j][k + 1], back[i][k + 1]), "back")
            for there, p, q in ((k < last - 1 and gone(i, k + 1), (j, k + 1), (i, k + 1)), (k and gone(i, k - 1), (i, k), (j, k)), (gone(j, k), (j, k), (j, k + 1)), (gone(i - 1, k), (i, k + 1), (i, k))):
                if there:
                    b.face((face[p[0]][p[1]], face[q[0]][q[1]], back[q[0]][q[1]], back[p[0]][p[1]]), "torn")
                    for one in sides:
                        b._seam(one[p[0]][p[1]], one[q[0]][q[1]])
    for i in (0, segs // 2):
        for k in range(last):
            b._seam(face[i][k], face[i][k + 1])
            b._seam(back[i][k], back[i][k + 1])
    # The pale hoop round the edge, a flat band outside and inside.
    hoop = [(0.022, -0.036), (0.022, 0.012), (-0.020, 0.020)]  # outwards, forwards
    runs, now = [], []
    for i in range(segs + 1):
        if i < segs and not gone(i, last - 1):
            now = now or [i]
            now.append(i + 1)
        elif now:
            runs.append(now)
            now = []
    if now:
        runs.append(now)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == segs:
        runs[0] = runs.pop()[:-1] + [i + segs for i in runs[0]]
    for run in runs:
        whole = len(run) > segs
        rows_ = [[b.bm.verts.new(point(i, DISH_R + o, 0) + ahead * f) for o, f in hoop] for i in (run[:-1] if whole else run)]
        pairs = list(zip(rows_, rows_[1:] + rows_[:1])) if whole else list(zip(rows_, rows_[1:]))
        for n, (lo, hi) in enumerate(pairs):
            for k in range(3):
                b.face((lo[k], hi[k], hi[(k + 1) % 3], lo[(k + 1) % 3]), "rim")
                b._seam(lo[k], hi[k])
            if n % 10 == 0:
                for k in range(3):
                    b._seam(lo[k], lo[(k + 1) % 3])
        if not whole:
            b.face(rows_[0], "torn")
            b.face(rows_[-1][::-1], "torn")
    # Ribs that follow the back of the bowl.
    for i in range(2, segs, 5):
        ends = [r for k, r in enumerate(radii) if k == 0 or not (gone(i, k - 1) or gone(i - 1, k - 1))]
        ends = ends[:next((k for k, r in enumerate(ends) if r != radii[k]), len(ends))]
        if len(ends) < 3:
            continue
        a = math.tau * i / segs
        side = up * math.cos(a) - right * math.sin(a)
        rows_ = []
        for r in ends:
            r = min(r, 0.93)
            p, h, w = point(i, r, 1), mix(0.075, 0.030, r / DISH_R), 0.022
            rows_.append([b.bm.verts.new(p + side * u + ahead * v) for u, v in ((-w, 0.004), (-w * 0.8, -h), (w * 0.8, -h), (w, 0.004))])
        with solid(b):
            b.face(rows_[0], "back")
            b.face(rows_[-1], "back")
            for lo, hi in zip(rows_, rows_[1:]):
                for k in range(3):  # the fourth side lies in the bowl
                    b.face((lo[k], hi[k], hi[(k + 1) % 4], lo[(k + 1) % 4]), "back")
                b._seam(lo[0], hi[0])
                b._seam(lo[3], hi[3])


def head(b, damaged):
    """Bowl, collar behind it and the long feed in front."""
    _, _, ahead, vertex = frame(damaged)
    b.bone = "nod"
    bowl(b, damaged)
    b.bone = "feed" if not damaged else "nod"
    spindle(b, vertex, ahead, [(0.0, -REACH - 0.10, "neck"), (0.13, -REACH - 0.10, "neck"), (0.17, -REACH - 0.06, "neck"), (0.17, -REACH + 0.04, "neck"), (0.34, -0.045, "neck"), (0.345, 0.005, "neck"), *([(0.33, 0.020, "torn"), (0.19, 0.024, "torn")] if damaged else [])], 18)
    spindle(b, vertex, ahead, [(0.20, -0.02, "neck"), (0.195, 0.052, "neck"), (0.115, 0.066, "neck"), (0.108, 0.40, "neck"), (0.121, 0.412, "neck"), (0.118, 0.462, "neck"), (0.092, 0.478, "neck"),
                               (0.078, 0.71, "neck"), (0.036, 0.73, "steel"), (0.034, 1.02, "steel"), (0.068, 1.035, "steel"), (0.068, 1.23, "steel"), (0.028, 1.26, "neck"), (0.022, 1.40, "neck"), (0, 1.405, "neck")], 10)


def small_dish(b, az, r, z, look):
    out = unit((math.cos(math.radians(look)), math.sin(math.radians(look)), 0.50))
    p = np.array(on(az, r, z))
    root = np.array(on(az, 0.36, z - 0.10))
    b.beam(root, p - out * 0.05, 0.08, 0.08, "neck")
    spindle(b, p, out, [(0.052, -0.06, "back"), (0.140, -0.012, "back"), (0.212, 0.044, "rim"), (0.192, 0.060, "slats"), (0.030, 0.0, "neck"), (0.024, 0.09, "neck"), (0, 0.095, "neck")], 12)


def turntable(b, damaged):
    """The neck, a drum cut off aslant, turns with the dish and its two small ones."""
    b.bone = "turn"
    segs = 24
    rings = []
    for r, dy, z, slant in ((0.475, 0.0, 1.21, 0.0), (0.475, 0.0, 1.50, 0.0), (0.455, 0.0, 1.53, 0.02), (0.425, 0.01, 2.00, 0.20), (0.395, 0.015, 2.035, 0.205)):
        rings.append([(C[0] + r * math.cos(q), C[1] + dy + r * math.sin(q), z + slant * math.sin(q)) for q in (math.tau * i / segs + math.radians(90) for i in range(segs))])
    b.loft(rings, "neck", floor=False)
    x, y, z = HINGE
    for s in (-1, 1):
        b.slab([(y - 0.20, 1.94), (y + 0.24, 2.04), (y + 0.13, z + 0.10), (y + 0.05, z + 0.15), (y - 0.05, z + 0.15), (y - 0.13, z + 0.06)], "x", x + s * 0.215 - 0.035, x + s * 0.215 + 0.035, "neck")
    with b.at(loc=(x, y, z), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0, -0.29, "steel"), (0.075, -0.29, "steel"), (0.075, 0.29, "steel"), (0, 0.29, "steel")], 10)
    b.bone = "ears"
    for one in SMALL:
        small_dish(b, *one)
    head(b, damaged)


def shape(b, variant):
    damaged = variant.endswith("damaged")
    if variant.startswith("dish"):
        turntable(b, damaged)
        return
    cone(b, damaged)
    ring(b, damaged)
    fittings(b)
    wings(b, damaged)
    for name in MASTS:
        antenna(b, name, damaged and name == "mast_left")
    if damaged:
        rubble(b, ((1.66, -1.02, 0.25, "wing"), (1.84, -0.90, 0.12, "wing"), (1.60, -1.20, 0.09, "torn"), (-0.50, -1.62, 0.21, "team"), (-0.33, -1.70, 0.09, "team"), (-0.66, -1.72, 0.10, "cone"), (-1.42, -1.36, 0.15, "wing")))


SWING = 13.0  # degrees up and down


def spin(t):
    """Once round, and down and up again on the way, as in the 24 pictures."""
    return {"turn": ((0, 0, 0), (0, 0, 360 * t)), "nod": ((0, 0, 0), (SWING * (1 - math.cos(math.tau * t)), 0, 0))}


def spin_damaged(t):
    return {"turn": ((0, 0, 0), (0, 0, 360 * t))}


# 24 pictures at 900 / 220 and 900 / 180 ticks.
LOOPS = {"dish": ({"turn": (None, (*C, 1.2)), "ears": ("turn", (*C, 1.2)), "nod": ("turn", HINGE), "feed": ("nod", HINGE)}, {"spin": (6.55, spin)}),
         "dish_damaged": ({"turn": (None, (*C, 1.2)), "ears": ("turn", (*C, 1.2)), "nod": ("turn", HINGE)}, {"spin": (8.0, spin_damaged)})}
SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, c: bone), (NAME, "dish", np.eye(4), [], lambda bone, part, c: bone)]


def unfold(f):
    """The ring lifts the cone out of the ground, the neck comes up through it, the wings slide out from under the cone, the closed dish leans
    over and opens, the masts go up."""
    up = move(0, 0, -1.52 * (1 - ramp(f, 1, 8, "smooth")))
    out = {"cone": up, "ring": up}
    w = ramp(f, 8.5, 12.5)
    s = mix(0.62, 1, w)
    out["wing"] = move(0, 0, -0.55 * (1 - w)) @ grow(s, s, 1, (*C, 0)) if f >= 8.5 else GONE
    out["shield"] = move(0, 0.20 * (1 - ramp(f, 11.5, 13.5)), 0) if f >= 11.5 else GONE
    neck = move(0, 0, -1.90 * (1 - ramp(f, 5.5, 10.5, "smooth"))) if f >= 5.5 else GONE
    out["turn"] = neck
    out["feed"] = neck @ turn("X", -(90 - STEEP[False]) * (1 - ramp(f, 11, 16, "smooth")), HINGE)
    vertex = frame(False)[3]
    wide = mix(0.30, 1, ramp(f, 15.5, 19, "smooth"))
    # The same factor in all directions: a bone cannot hold another one along the slanted axis of the dish, the bowl would float beside it.
    out["nod"] = out["feed"] @ move(*vertex) @ grow(wide, wide, wide) @ move(*-vertex)
    e = ramp(f, 12, 14.5)
    out["ears"] = grow(mix(0.45, 1, e), mix(0.45, 1, e), 1, (*C, 0)) if f >= 12 else GONE
    for name, start in (("mast_left", 13), ("mast_right", 14)):
        out[name] = move(0, 0, -1.45 * (1 - ramp(f, start, start + 4, "smooth"))) if f >= start else GONE
    return out


def buildup():
    return {"buildup": (2.0, 20, 4, unfold)}


# --- Paint. Tones are steps of L; set by measuring part by part in the game picture against sprite and render.

TONE = dict(cone=21, wing=-6, end=-11, neck=-12, ring=-7, shield=-2)


def paint(t, variant):
    import materials as m
    from paint_lib import around, mix, nod_emblem, noise, rgb, stamp, step

    damaged = variant.endswith("damaged")
    p, n = t.p, t.n
    x, y, z = p.T
    az, rad, _ = around(p, *C)
    unround(t)
    if variant.startswith("dish"):
        paint_dish(t, damaged)
        return
    # The buildup shows cone and masts before the wings stand there whose shade is baked into them.
    for names, least in (("cone leg", 0.75), ("lip", 0.35), ("mast pod", 0.8)):
        t.ao[t[names]] = np.maximum(t.ao[t[names]], least)
    s = t["cone"] & (n[:, 2] > 0.8) & (z > 0.88) & (z < 1.2)
    t.edge[s] *= 0.3
    s = t["cone lip leg"]
    u = np.radians((az[s] + 270) % 360) * 1.0
    nod_plates(t, s, u, z[s], (), base=TONE["cone"], seed=2)
    nod_grime(t, s, u, -z[s], 0.25, seed=3, broad=1.5)
    m.darken(t, s, 15 * step(0.93, 1.02, z[s]))
    # Fine upright hairlines all round, and the joints of the ramp, as in the render.
    hair = noise(np.stack([u * 46, z[s] * 1.3, u * 0], 1).astype(np.float32), 1.0, 2, 401)
    m.darken(t, s, 3 * step(0.56, 0.72, hair) - 2 * step(0.44, 0.28, hair))
    ramp_ = s & (np.abs(x) < 0.40) & (y < -0.8) & (z < 0.98)
    k = np.abs((x[ramp_] + 0.0575) / 0.115 % 1 - 0.5) * 0.115
    m.darken(t, ramp_, 13 * step(0.0085, 0.004, np.abs(k - 0.0575)) * step(0.99, 0.93, z[ramp_] + 0.10 * noise(np.stack([np.round(x[ramp_] / 0.115), z[ramp_] * 0, z[ramp_] * 0], 1).astype(np.float32), 7.3, 1, 402)))
    # The right side lies in the shade in the sprite; the light comes from the left.
    m.darken(t, s, 9 * step(-50, -12, az[s]) * step(130, 80, az[s]))
    s = t["cone"]
    over = np.where(z[s] < 1.385, 1.385 - z[s], 9)  # the shade under the ring; the slots are mesh and make their own
    m.darken(t, s, 27 * step(0.062, 0.018, over) + 6 * step(0.13, 0.03, over))
    s = t["wing"]
    u = np.radians((az[s] + 90) % 360) * 1.6
    nod_plates(t, s, u, z[s], (), base=TONE["wing"], seed=5)
    nod_grime(t, s, u, -z[s], 0.4, seed=7, broad=3.0)
    m.darken(t, s, 6 * step(-120, -150, (az[s] + 270) % 360 - 270))
    # The flank without seams: hairlines, a few faint runs of dust down the slope, two scuffed fields.
    hair = noise(np.stack([u * 34, z[s] * 1.3, u * 0], 1).astype(np.float32), 1.0, 2, 403)
    m.darken(t, s, 1.6 * step(0.56, 0.72, hair) - 1.2 * step(0.44, 0.28, hair))
    sway = az[s] + 2.4 * (noise(np.stack([az[s] * 0.02, z[s] * 3.0, z[s] * 0], 1).astype(np.float32), 1.0, 2, 404) - 0.5)
    for mid, wide, top, low, k in ((-34, 1.5, 0.78, 0.22, 4.5), (-21, 2.3, 0.92, 0.30, 5), (-10, 1.2, 0.70, 0.12, 4), (4, 2.0, 0.88, 0.40, 5), (17, 1.4, 0.80, 0.18, 4), (-146, 1.6, 0.85, 0.25, 4), (-158, 2.2, 0.70, 0.20, 4)):
        run = step(wide, wide * 0.25, np.abs(sway - mid)) * step(top, top - 0.18, z[s]) * step(low - 0.10, low + 0.18, z[s])
        m.darken(t, s, -k * run * (0.55 + 0.9 * noise(p[s], (9, 9, 3), 3, 405)))
    for mid, h, r_ in ((-27, 0.50, 0.26), (12, 0.62, 0.22), (-152, 0.45, 0.2)):
        far = np.hypot(np.radians(az[s] - mid) * 1.5, z[s] - h) / r_ + 0.9 * (noise(p[s], 5, 3, 406) - 0.5)
        m.darken(t, s, 5 * step(1.0, 0.45, far) * step(0.40, 0.62, noise(p[s], (14, 14, 6), 3, 407)))
    m.darken(t, s, 23 * step(-35, 10, az[s]) * step(170, 120, az[s]))  # the far side is nearly black in the sprite
    s = t["end"]
    nod_plates(t, s, x[s], z[s], (), base=TONE["end"], seed=8)
    nod_grime(t, s, x[s], -z[s], 0.8, seed=9)
    s = t["well"]
    nod_steel(t, s, "machinery", 0)
    door = s & (n[:, 1] < -0.6) & (z < DOOR) & (np.abs(n[:, 2]) < 0.4)
    nod_steel(t, door, "nod_dark", -6)
    for name, tone in (("frame", -16), ("pod", -16)):
        nod_steel(t, t[name], "nod_main", tone)
    s = t["mast"]
    m.coat(t, s, "gdi_olive", 14)
    m.retint(t, s, to=(98, 15))
    s = t["core"]
    nod_steel(t, s, "machinery", -8)
    for part in ("cone lip leg", "wing end"):
        s = t[part]
        m.foot(t, s, high=0.24, name="stain", k=0.50)
        m.foot(t, s, high=0.13, name="mud", k=0.55)
        # The ochre sand of the sprite, blown up against it: high here, low there, two places without any, loose spots above it towards the right.
        q = np.stack([np.radians(az[s]) * 1.8, z[s] * 0.3, z[s] * 0], 1).astype(np.float32)
        far = step(-32, 8, az[s]) * step(110, 70, az[s])
        high = 0.03 + (0.30 + 0.14 * far) * step(0.34, 0.66, noise(q, 1.9, 2, 31))
        for gap in (-30, 9):
            high = high * step(0.5, 9.0, np.abs(az[s] - gap + 14 * (noise(p[s], 4, 3, 33) - 0.5)))
        climb = z[s] + 0.16 * (noise(p[s], 7, 4, 34) - 0.5) + 0.06 * (noise(p[s], 20, 2, 32) - 0.5)
        sand = 0.62 * step(1.0, 0.45, climb / np.maximum(high, 0.02)) * step(0.0, 0.05, high)
        spots = 0.42 * step(0.60, 0.68, noise(p[s], 7, 3, 35)) * step(0.62, 0.30, z[s]) * (0.25 + 0.75 * far) * step(0.40, 0.55, noise(q, 1.5, 2, 36))
        t.col[s] = mix(t.col[s], rgb(122, 96, 50), np.maximum(sand, spots))
    t.edge[t["wing end"]] *= 0.15
    m.chips(t, t["leg"], size=0.7)
    t.ao[t["wing end"]] = np.maximum(t.ao[t["wing end"]], 0.56)  # else finish() draws a broken black line along the rim
    m.finish(t, t["cone lip leg wing end well frame pod mast"])
    s = t["cone lip leg wing end"]
    m.retint(t, s, to=(272, 1.8), w=0.8 * step(0.10, 0.30, z[s]))
    t.rough[s] = np.clip(t.rough[s] + 0.14, 0.62, 0.92)
    m.darken(t, t["lip"], 26)
    t.edge[t["lip"]] = 0
    # The ledges of the slots lie in the shade of the lip above them, the deeper the darker.
    s = t["cone"] & (n[:, 2] > 0.8) & (z > 0.88) & (z < 1.2)
    m.darken(t, s, 22 * np.clip((np.polyval(PLAIN, z[s]) - rad[s]) / DEEP, 0, 1))
    s = t["well"]
    nod_black(t, s, np.where(z[s] > 1.1, 0.8, np.where(door[s], 0.0, 0.45)))
    if door.any():
        mid = np.where(x[door] < 0, -0.55, 0.55)
        off = np.abs(x[door] - mid)
        nod_black(t, door, 0.8 * step(0.008, 0.004, np.abs(off - 0.03)) + 0.7 * step(0.40, 0.44, z[door]))
    s = t["lamp"]
    t.col[s], t.rough[s], t.metal[s], t.glow[s] = rgb(196, 190, 168), 0.25, 0, rgb(60, 54, 40)
    # The owner's colour: dark and calm.
    calm_red(t, t["team"], TONE["ring"], [(*on(-20, 0.69, 1.42), 0.16), (*on(-108, 0.69, 1.42), 0.12)], seed=2)
    s = t["shield"]
    calm_red(t, s, TONE["shield"], [(0.12, -1.12, 0.62, 0.12)], seed=4)
    slope = math.atan2(line_r(0.50) - line_r(0.85), 0.35)
    v = (z[s] - SHIELD[2]) / math.cos(slope)
    sign = stamp(nod_emblem(), x[s] / (SIGN * 0.98) + 0.5, v / (SIGN * 0.98) + 0.5)
    nod_black(t, s, 0.9 * sign)
    if damaged:
        paint_damage(t)


# Cracks, in degrees round the cone and height; and scorched places.
CRACKS = [[(-70, 1.02), (-62, 0.90), (-66, 0.76), (-55, 0.62), (-58, 0.50)], [(-66, 0.76), (-74, 0.68), (-73, 0.55)], [(-55, 0.62), (-46, 0.58), (-42, 0.48)], [(-46, 1.20), (-40, 1.06), (-30, 1.00), (-26, 0.90)],
          [(-105, 1.02), (-112, 0.90), (-108, 0.78), (-117, 0.66)]]
END_CRACKS = [[(-1.62, 0.10), (-1.40, 0.20), (-1.34, 0.36), (-1.12, 0.44)], [(-1.40, 0.20), (-1.22, 0.14)], [(-1.10, 0.86), (-1.00, 0.68), (-1.05, 0.56)]]  # x and height
WING_CRACKS = [[(-8, 0.62), (4, 0.52), (2, 0.38), (13, 0.26), (10, 0.12)], [(4, 0.52), (16, 0.55), (24, 0.46)], [(-42, 0.44), (-34, 0.36), (-35, 0.25), (-29, 0.14)], [(-8, 0.80), (-3, 0.90), (1, 0.95)], [(-166, 0.52), (-172, 0.38), (-168, 0.24)]]


def paint_damage(t):
    import materials as m
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    p = t.p
    x, y, z = p.T
    s = t["torn"]
    m.coat(t, s, "gap", 9)
    m.smudge(t, s, "rust", 0.55 * step(0.50, 0.62, noise(p[s], 6, 4, 9)))
    t.metal[s], t.rough[s] = 0, 0.8
    nod_black(t, t["core"], 0.9)
    t.ao[t["core"]] = 0.5
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    loose = z < 0.10
    whole = t["cone lip leg wing end team pod"] & ~loose
    d, _ = cKDTree(p[t["torn"] & ~loose][::4]).query(p[whole], distance_upper_bound=0.7, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 1.4 + 0.045)
    # What is seen through the holes.
    hidden = t["cone leg"] & (z < 0.88) & (np.abs((np.degrees(np.arctan2(y - C[1], x - C[0])) - 90 + 180) % 360 - 180) < 100)
    nod_black(t, hidden, 0.75)
    az = np.degrees(np.arctan2(y - C[1], x - C[0]))
    # Burnt and battered all over, most of all the left wing.
    s = t["cone lip leg wing end"] & ~loose
    burn = 0.62 * noise(p[s], 2.6, 4, 44) + 0.38 * noise(p[s], 9, 3, 45) + 0.07 * (x[s] < -0.75)
    m.smudge(t, s, "soot", 0.46 * step(0.47, 0.72, burn))
    mask = np.zeros(len(z), np.float32)
    s = t["end"]
    mask[s] = crack_lines(np.stack([x[s], z[s]], 1) + 0.05 * np.stack([noise(p[s], 10, 3, 38 + i) - 0.5 for i in range(2)], 1), END_CRACKS, 0.023)
    for part, lines, r in (("cone lip leg", CRACKS, 1.0), ("wing", WING_CRACKS, 1.4)):
        s = t[part]
        rough = 0.05 * np.stack([noise(p[s], 10, 3, 36 + i) - 0.5 for i in range(2)], 1)
        mask[s] = crack_lines(np.stack([np.radians(az[s]) * r, z[s]], 1) + rough, [[(math.radians(a) * r, h) for a, h in one] for one in lines], 0.023)
    m.cracks(t, slice(None), mask)


def paint_dish(t, damaged):
    """The slats after the render: pale wires over a dark ground, white and gilded sheets between them, some fields open; two thin hoops."""
    import materials as m
    from paint_lib import noise, step

    p, n = t.p, t.n
    x, y, z = p.T
    nod_steel(t, t["neck"], "nod_dark", TONE["neck"])
    s = t["neck"] & (z < 2.05) & (np.abs(n[:, 2]) < 0.6)
    if s.any():
        a = np.degrees(np.arctan2(y[s] - C[1], x[s] - C[0]))
        m.darken(t, s, 5 * step(0.5, 0.7, noise(np.stack([a * 0.55, z[s] * 0.8, a * 0], 1).astype(np.float32), 1.0, 2, 411)))
    nod_steel(t, t["steel"], "nod_panel", -4)
    m.finish(t, t["neck steel"])
    right, up, ahead, vertex = (np.float32(v) for v in frame(damaged))
    d = p - vertex
    a, r = np.degrees(np.arctan2(d @ up, d @ right)) % 360, np.hypot(d @ right, d @ up)
    big = (r < DISH_R + 0.05) & (np.abs(d @ ahead - DISH_D * (r / DISH_R) ** 2) < 0.10)
    rng = np.random.default_rng(23)
    s = t["slats"] & big
    slats(t, s, a[s], r[s] / DISH_R, rng)
    s = t["slats"] & ~big
    for az, rr, h, look in SMALL:
        c = np.float32(on(az, rr, h))
        one = s & (np.linalg.norm(p - c, axis=1) < 0.26)
        out = np.float32(unit((math.cos(math.radians(look)), math.sin(math.radians(look)), 0.50)))
        side = np.float32(unit(np.cross((0, 0, 1), out)))
        q = p[one] - c
        slats(t, one, np.degrees(np.arctan2(q @ np.cross(out, side), q @ side)) % 360, np.minimum(np.hypot(q @ np.cross(out, side), q @ side) / 0.20, 1), rng, 10.0)
    s = t["back"]
    m.coat(t, s, "nod_panel", 30)
    m.retint(t, s, to=(90, 3))
    t.metal[s] = 0
    pleat = 0.5 + 0.5 * np.cos(np.radians(a[s]) * 72)
    m.darken(t, s, 16 * (1 - pleat) * big[s] + 14 * step(0.5, 0.2, r[s] / DISH_R) * big[s])
    t.h[s] += 0.006 * pleat * big[s]
    nod_grime(t, s, np.radians(a[s]) * 0.7, r[s], 0.8, seed=6)
    s = t["rim"]
    m.coat(t, s, "steel_light", 14)
    m.retint(t, s, to=(95, 5))
    t.metal[s], t.rough[s] = 0, 0.45
    s = t["torn"]
    m.coat(t, s, "gap", 6)
    m.smudge(t, s, "rust", 0.5 * step(0.5, 0.64, noise(p[s], 7, 4, 9)))
    t.metal[s] = 0
    if damaged:
        from scipy.spatial import cKDTree

        whole = t["slats back rim"] & big
        near, _ = cKDTree(p[t["torn"]][::3]).query(p[whole], distance_upper_bound=0.6, workers=8)
        near = np.minimum(near, 9) + 0.12 * (noise(p[whole], 8, 3, 25) - 0.5)
        m.smudge(t, whole, "soot", 0.72 * step(0.20, 0.03, near))


def slats(t, sel, a, r, rng, cell=5.0):
    """a: degrees round the bowl, r: 0 in its middle, 1 at the rim."""
    from paint_lib import mix, noise, rgb, step

    count = round(360 / cell)
    k = np.floor(a / cell).astype(int) % count
    outer = r > 0.66
    white, gold, dark = rgb(255, 254, 248), rgb(214, 180, 118), rgb(30, 28, 27)
    # Broad glares that wander round, and single slats apart in tone.
    g = np.arange(count)
    wave = np.stack([np.cos(g / count * math.tau) * 2.2, np.sin(g / count * math.tau) * 2.2, g * 0.0], 1).astype(np.float32)
    glare = [np.clip(step(0.30, 0.54, noise(wave, 1.0, 2, 420 + i) + 0.07 * (1 - i)) + rng.uniform(-0.22, 0.22, count), 0, 1) for i in (0, 1)]
    shine = np.where(outer, glare[0][k], 0.20 + 0.80 * glare[1][k])
    sheet = mix(rgb(206, 186, 146) + 0.0 * a[:, None], white, shine)
    # Wires: one pale one per slat, half as many inside the hoop. Finer ones than 7 cm flicker at the normal zoom of the game (54 px per metre).
    wire = np.abs(a / np.where(outer, cell, 2 * cell) % 1 - 0.5) * 2
    c = mix(sheet * np.where(outer, 0.46, 0.60)[:, None], mix(sheet, white, 0.70), step(0.90, 0.50, wire))
    c = mix(c, sheet, 0.50 * shine)
    # Sheets of white and gold round the hub, each of its own length.
    long = np.repeat(rng.uniform(0.30, 0.52, count // 3 + 1), 3)[:count]
    plate = np.repeat(rng.random(count // 3 + 1) < 0.60, 3)[:count]
    w = plate[k] * step(long[k], long[k] - 0.02, r)
    c = mix(c, mix(white, gold, np.repeat(rng.random(count // 3 + 1), 3)[:count][k] ** 2), 0.9 * w)
    # Fields of old khaki, two or three slats wide, and a few warm ones, as in the sprite.
    ring = np.digitize(r, (0.40, 0.66, 0.84))
    group = (np.floor((k + 2 * ring) / 2.5).astype(int) % 29, ring)
    old, warm = rng.random((29, 4)), rng.random((29, 4))
    c = mix(c, c * rgb(196, 190, 156), 0.95 * step(0.58, 0.66, old[group]))
    c = mix(c, c * rgb(246, 200, 158), 0.80 * (warm[group] > 0.86))
    # Open fields: a whole slat black between the hoops.
    # Few, never at even distances, some of them two slats wide or short: else the dish looks like the face of a clock.
    start, stop = np.ones((2, count)), np.zeros((2, count))
    for i, lo, hi in ((3, 0.68, 0.95), (4, 0.80, 0.95), (21, 0.68, 0.83), (25, 0.68, 0.95), (43, 0.68, 0.95), (44, 0.68, 0.95), (62, 0.78, 0.95)) if count == 72 else ((5, 0.68, 0.95), (19, 0.68, 0.95), (20, 0.68, 0.95)):
        start[0, i], stop[0, i] = lo, hi
    for i, lo, hi in ((12, 0.42, 0.64), (51, 0.47, 0.64)) if count == 72 else ():
        start[1, i], stop[1, i] = lo, hi
    edge = np.minimum(a / cell % 1, 1 - a / cell % 1)
    lo, hi = np.where(outer, start[0][k], start[1][k]), np.where(outer, stop[0][k], stop[1][k])
    open_ = (r > lo) * (r < hi) * step(0.03, 0.10, edge)
    c = mix(c, dark, 0.95 * open_)
    hoop = np.maximum(step(0.013, 0.008, np.abs(r - 0.66)), 0.6 * step(0.009, 0.005, np.abs(r - 0.47)))
    c = mix(c, rgb(214, 206, 184), 0.85 * hoop)
    p = t.p[sel]
    c = np.minimum(c * (0.96 + 0.08 * noise(p, 7, 4, 430))[:, None], 1)
    c = mix(c, rgb(120, 104, 78), 0.22 * step(0.58, 0.74, noise(p, 5, 4, 431)))
    t.col[sel] = c
    t.glow[sel] = 0.10 * c  # the sprite's dish is nearly white, more than paint alone gives
    t.ao[sel] = np.maximum(t.ao[sel], 0.92)
    t.rough[sel], t.metal[sel] = 0.45, 0
    t.h[sel] += 0.003 * step(0.92, 0.58, wire) - 0.006 * open_
