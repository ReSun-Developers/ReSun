"""Power Plant of GDI (GAPOWR), 2x2 cells, after the original sprite; J. Palm's painting and Westwood's renders tell how its parts are built.

A chimney on a round foot, three round slots with a turbine on the right one, a hub with bridges in the middle, a passage from the
chimney past the rear of the right slot. Measured on the sprite: px = 48 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z.
The player's word goes before the sprite: low foot and low slots, three equal bridges and a thicker one to the chimney, no wires, a big "01",
eight angled ribs on the turbine, calm seams on the chimney; the drum with its slim coils, the ribbed tube in front of it and the thin
pipes beside it look as before the remake, but the outline of the whole tower is the sprite's.

Models: "turbine" is built around its own origin, the middle of a slot. PLACE puts it on the right one; the add-on Power Turbine
(gdi_power_turbine_art.tres) uses the same model for the two free slots, by the name of its animation, "Scene". "inside" holds what only
the buildup shows: the inner sides of the round walls, the floors in them, and clean sheets on the plaza until the parts stand there."""
import math
import random

import numpy as np
from buildup_poses import GONE, grow, mix, move, ramp, turn

NAME = "gdi_power_plant"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_power_plant_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turbine": 256, "inside": 512}
VARIANTS = ("", "damaged", "turbine", "inside")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 28.0
PARTS = ["base", "rim", "lid", "collar", "cone", "mouth", "flue", "bracket", "rod", "hub", "dome", "door", "pipe", "main", "feed", "plaza", "passage",
         "roof", "cabinet", "shell", "neck", "glow", "cap", "rib", "torn", "pit", "shard", "inner", "floor"]

TOWER, LEFT, FRONT, RIGHT = (-1.03, 1.07), (-1.05, -1.05), (1.05, -1.05), (1.06, 0.92)
SEAT = 0.40  # power_up1_loc and power_up2_loc of the art file: middle of a free slot at this height
PLACE, NO_CLIP = {"turbine": (*RIGHT, SEAT)}, ("inside",)
LID, RIM = 0.37, 0.405  # top of the lid and of its rim; the turbine reaches down to the lid
FOOT = [(0.81, 0.0), (0.715, 0.17), (0.585, 0.335)]  # wall of the four round bases
COLLAR, COLLAR_TOP = 0.545, 0.935  # radius; the cone hangs over it
DOORS, DOOR = ((-92, 0.22), (0, 0.26)), (0.640, 0.42)  # door and louvres on the collar: azimuth, width; middle and height
COILS = 0.845  # distance of the coils from the axis; their brackets make the outline of this part
CONE = [(0.665, 0.965), (0.355, 2.56)]
LAMP_ROWS = [(1.16, (-98, -20, 19, 100, 170)), (1.45, (-95, -24, 16, 100, 170)), (1.95, (-103, -27, 10, 100, 170)), (2.44, (-90, -32, 0, 100, 170))]
LAMPS_LEFT = {(0, 0), (0, 1), (0, 2), (1, 1), (3, 2)}  # of the damaged plant, as in the original
SEAMS = [z for z, _ in LAMP_ROWS]
CHASE = {"seconds": 3.2, "steps": 12, "row_delay": 3}  # GAPOWR_A: 12 frames of 4 ticks, the pulse climbs one row in 3 frames
TURN = 12.8  # seconds; two of the eight ribs pass in the 12 frames of GAPOWR_B, clockwise from above


def cone_radius(z):
    (r0, z0), (r1, z1) = CONE
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def wall_radius(z):
    return float(np.interp(z, [h for _, h in FOOT], [r for r, _ in FOOT]))


def polar(at, r, azimuth, z=0.0):
    a = math.radians(azimuth)
    return (at[0] + r * math.cos(a), at[1] + r * math.sin(a), z)


# --- Shape -----------------------------------------------------------------------------------------------------------------

RIM_LINE = [(0.585, 0.315), (0.632, 0.330), (0.632, 0.383), (0.612, RIM), (0.552, RIM), (0.532, LID)]


def slot(b, at, wall, lid):
    b.bone = wall
    b.lathe((*at, 0), [(r, z, "base") for r, z in FOOT], 24)
    b.bone = lid
    b.lathe((*at, 0), [(r, z, "rim") for r, z in RIM_LINE[:-1]] + [(*RIM_LINE[-1], "lid"), (0.0, LID, "lid")], 24)


def tower(b, damaged):
    at = (*TOWER, 0)
    b.bone = "foot"
    b.lathe(at, [(r, z, "base") for r, z in FOOT] + [(0.538, 0.350, "base")], 24)  # ends in the wall of the collar
    b.bone = "collar"
    b.lathe(at, [(COLLAR, 0.33, "collar"), (COLLAR, COLLAR_TOP, "collar")], 24)
    for azimuth, wide in DOORS:
        b.box(polar(TOWER, 0.55, azimuth, DOOR[0]), (0.07, wide, DOOR[1]), "door", yaw=azimuth, floor=True)
    b.bone = "cone"
    b.lathe(at, [(0.52, COLLAR_TOP - 0.005, "cone"), (0.640, COLLAR_TOP, "cone"), (*CONE[0], "cone")], 24)
    if damaged:
        broken_cone(b)
    else:
        b.lathe(at, [(*CONE[0], "cone"), (*CONE[1], "mouth"), (0.335, 2.585, "mouth"), (0.292, 2.585, "flue"), (0.300, 2.00, "flue"), (0.0, 2.00, "flue")], 24)
    # Eight slim coils that stand free before the collar, each between two short brackets. The windings are paint.
    b.bone = "bracket"
    for i in range(8):
        a = -22.5 + 45 * i
        b.beam(polar(TOWER, 0.535, a, 0.840), polar(TOWER, COILS + 0.095, a, 0.870), 0.080, 0.064, "bracket")
        b.beam(polar(TOWER, 0.535, a, 0.455), polar(TOWER, COILS + 0.075, a, 0.425), 0.080, 0.064, "bracket")
        b.lathe(polar(TOWER, COILS, a), [(0.066, 0.44, "rod"), (0.066, 0.85, "rod")], 14)


def round_part(b, at):
    """Dome with a glowing neck, eight angled ribs over it and a cap. at: middle of the slot, SEAT high."""
    b.lathe(at, [(0.553, -0.037, "shell"), (0.548, 0.075, "shell"), (0.470, 0.205, "shell"), (0.345, 0.300, "neck"), (0.268, 0.300, "glow"), (0.258, 0.395, "glow"), (0.19, 0.42, "glow")], 20)
    b.lathe(at, [(0.200, 0.405, "cap"), (0.205, 0.575, "cap"), (0.165, 0.638, "cap"), (0.0, 0.652, "cap")], 12)
    for i in range(8):
        b.ridge(at, 45 * i, 0.075, [(0.345, 0.27), (0.322, 0.450), (0.19, 0.485)], [(0.25, 0.27), (0.25, 0.40), (0.19, 0.42)], "rib")


BRIDGES = {"bridge left": LEFT, "bridge front": FRONT, "bridge right": RIGHT}
TUBE_RINGS = (0.44, 0.56, 0.68)  # on the tube to the chimney, distance from the middle of the hub


def middle(b):
    b.bone = "plaza"
    # A cross: its corners would lie unseen under the four bases.
    h, k = 1.20, 0.60
    line = [(-k, -h), (k, -h), (k, -k), (h, -k), (h, k), (k, k), (k, h), (-k, h), (-k, k), (-h, k), (-h, -k), (-k, -k)]
    b.prism([(x, y, 0) for x, y in line], [(x * 0.985, y * 0.985, 0.05) for x, y in line], "plaza")
    b.bone = "hub"
    b.box((0, 0, 0.095), (0.66, 0.66, 0.11), "hub", taper=0.03)
    b.box((0, 0, 0.180), (0.50, 0.50, 0.08), "hub", taper=0.06)
    # Bridges from the hub: three equal ones to the slots, a thicker one that rises to the chimney. They end inside the walls.
    # Their ends are closed: during the buildup they show before the walls come.
    for name, at in BRIDGES.items():
        b.bone = name
        d = math.hypot(*at)
        x, y = at[0] / d, at[1] / d
        reach = d - 0.68
        b.tube([(x * 0.22, y * 0.22, 0.155), (x * reach, y * reach, 0.155)], 0.088, 8, "pipe", cap=True)
        for a in (0.52, 0.64):
            b.tube([(x * a, y * a, 0.155), (x * (a + 0.065), y * (a + 0.065), 0.155)], 0.117, 8, "pipe", cap=True)
    b.bone = "tube"
    q = math.sqrt(0.5)
    way = [(0.18, 0.115), (0.42, 0.190), (1.0, 0.205)]
    b.tube([(-q * d, q * d, z) for d, z in way], 0.100, 10, "main", cap=True)
    for d in TUBE_RINGS:
        b.tube([(-q * d, q * d, 0.194), (-q * (d + 0.05), q * (d + 0.05), 0.194)], 0.135, 10, "main", cap=True)
    b.bone = "dome"
    b.lathe((0.01, -0.01, 0.205), [(0.165, 0.0, "dome"), (0.158, 0.05, "dome"), (0.100, 0.095, "dome"), (0.0, 0.11, "dome")], 12)


def annexes(b):
    """Passage past the rear of the right slot, switch room left of the chimney, two feed pipes."""
    b.bone = "arm"
    # Its end follows the wall of the slot, between outer and inner side: nothing of it shows in the open slot during the buildup.
    def outline(front, back, corner, radius, z):
        return [(-0.62, front, z), *(polar(RIGHT, radius, a, z) for a in (180 - math.degrees(math.asin((front - RIGHT[1]) / radius)), 150, corner)), (0.42, back, z), (-0.62, back, z)]

    b.prism(outline(1.06, 1.55, 134, 0.800, 0.0), outline(1.06, 1.55, 134, 0.607, 0.29), "passage", floor=True)
    b.prism(outline(1.02, 1.60, 131, 0.617, 0.275), outline(1.04, 1.58, 131, 0.588, 0.345), "roof", floor=True)
    b.bone = "cabinet"
    b.box((-1.15, 0.24, 0.17), (0.50, 0.50, 0.34), "cabinet", taper=0.015)
    b.box((-1.15, 0.24, 0.345), (0.55, 0.55, 0.07), "roof", taper=0.02, floor=True)
    b.bone = "feed"
    for (x, y), z, end in (((-1.78, 0.42), 0.870, (-1.44, 0.74)), ((-1.60, 0.30), 0.585, (-1.36, 0.66))):
        b.tube([(x, y, 0.0), (x, y, z - 0.04)], 0.030, 6, "feed")
        b.lathe((x, y, z), [(0.0, -0.06, "feed"), (0.057, -0.03, "feed"), (0.057, 0.03, "feed"), (0.0, 0.06, "feed")], 8)
        b.tube([(x, y, z), (*end, z)], 0.027, 6, "feed")


DOWN = 0.40  # the free floors and the sheets are built this much too low, or the bake draws the edges of their neighbours on them
DISC = 0.765  # floor inside a round wall: hidden in the wall, which is 0.779 wide at that height


def clip(shape, normal, most):
    """Part of a convex polygon (x, y) where normal . point <= most."""
    out = []
    for (ax, ay), (cx, cy) in zip(shape, shape[1:] + shape[:1]):
        da, dc = ax * normal[0] + ay * normal[1] - most, cx * normal[0] + cy * normal[1] - most
        if da <= 0:
            out.append((ax, ay))
        if da * dc < 0:
            k = da / (da - dc)
            out.append((ax + k * (cx - ax), ay + k * (cy - ay)))
    return out


def sheets():
    """Clean concrete 5 mm above the dirty plaza. The pieces round a free slot go one by one with the sections of its wall, the rest
    with the hub: every stain appears together with the part it belongs to. Gives (bone, polygon)."""
    k, h = 0.588, 1.178
    rects = [(-k, -h, k, -k), (-h, -k, h, k), (-k, k, k, h)]
    for at, name in ((LEFT, "left"), (FRONT, "front"), (RIGHT, None), (TOWER, None)):
        sx, sy = np.sign(at)
        for i in range(8 if name else 1):
            for x0, y0, x1, y1 in rects:
                piece = clip(clip([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (-sx, 0), 0), (0, -sy), 0)
                if name:  # the wedge of 45 degrees of _piece
                    a, c = math.radians(135 - 45 * i), math.radians(90 - 45 * i)
                    piece = clip(piece, (-math.sin(a), math.cos(a)), -math.sin(a) * at[0] + math.cos(a) * at[1])
                    piece = clip(piece, (math.sin(c), -math.cos(c)), math.sin(c) * at[0] - math.cos(c) * at[1])
                area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(piece, piece[1:] + piece[:1])) / 2
                if area > 1e-4:
                    yield f"sheet {name} {i}" if name else "sheet", piece


def inside(b):
    """Only for the buildup: the inner sides of the walls that stand open, and the floors in them."""
    names = {"left": (LEFT, "wall left"), "front": (FRONT, "wall front"), "right": (RIGHT, "arm"), "tower": (TOWER, "foot")}
    for name, (at, bone) in names.items():
        b.bone = bone
        b.lathe((*at, 0), [(0.575, 0.325, "inner"), (0.795, 0.0, "inner")], 24)
        b.bone = "arm" if name == "right" else "foot" if name == "tower" else f"pad {name}"
        b.lathe((*at, -DOWN if b.bone.startswith("pad") else 0), [(DISC, 0.060, "floor"), (0.0, 0.060, "floor")], 24)
        if name == "right":  # it stands upright for a while
            b.lathe((*at, 0), [(0.0, 0.050, "floor"), (DISC, 0.050, "floor")], 24)
    b.bone = "collar"
    b.lathe((*TOWER, 0), [(0.553, COLLAR_TOP - 0.006, "inner"), (0.540, COLLAR_TOP + 0.003, "inner"), (0.530, COLLAR_TOP - 0.004, "inner"), (0.530, 0.30, "inner")], 24)
    for b.bone, piece in sheets():
        b.face([b.bm.verts.new((x, y, 0.055 - DOWN)) for x, y in piece], "floor")


def shape(b, variant):
    if variant == "turbine":
        b.bone = "spin"
        return round_part(b, (0, 0, 0))
    if variant == "inside":
        return inside(b)
    damaged = variant == "damaged"
    tower(b, damaged)
    middle(b)
    annexes(b)
    slot(b, RIGHT, "arm", "cap")
    if damaged:
        for name, at in (("left", LEFT), ("front", FRONT)):
            broken_slot(b, name, at)
        rubble(b)
    else:
        slot(b, LEFT, "wall left", "lid left")
        slot(b, FRONT, "wall front", "lid front")


# --- Damaged version: everything breaks in sharp pieces and stays where it was ------------------------------------------------

# Upper edge of the broken chimney: azimuth (-45 faces the player), height.
BREAK = [(-180, 2.26), (-158, 2.28), (-140, 2.38), (-122, 2.46), (-104, 2.52), (-94, 2.42), (-86, 2.20), (-72, 1.94), (-62, 2.14), (-52, 2.04), (-38, 2.14), (-30, 2.42), (-14, 2.52),
         (0, 2.60), (98, 2.60), (120, 2.50), (140, 2.38), (160, 2.29), (180, 2.26)]
WOUND = (-79, 1.41, 0.20)  # hole in its side: azimuth, height, radius


def broken_cone(b):
    """The cone as a wall of 7 cm out of triangles; those above the break and in the hole are missing."""
    rng = random.Random(11)
    n, thick = 24, 0.07
    levels = [0.965, 1.14, 1.27, 1.40, 1.53, 1.66, 1.80, 1.93, 2.05, 2.17, 2.29, 2.42, 2.56]
    az = [135 + 360 * i / n for i in range(n)]
    out, inn = {}, {}
    for i in range(n):
        for j, z in enumerate(levels):
            loose = 0 < j < len(levels) - 1
            a, h = az[i] + rng.uniform(-4.5, 4.5) * loose, z + rng.uniform(-0.035, 0.035) * loose
            r = cone_radius(h)
            out[i, j], inn[i, j] = polar(TOWER, r, a, h), polar(TOWER, r - thick, a, h)
    edge_a, edge_z = zip(*BREAK)

    def stays(points):
        x, y, z = (sum(p[k] for p in points) / 3 for k in range(3))
        a, r = math.degrees(math.atan2(y - TOWER[1], x - TOWER[0])), cone_radius(z)
        if z > np.interp(a, edge_a, edge_z):
            return False
        side = math.radians((a - WOUND[0] + 180) % 360 - 180) * r
        return math.hypot(side, z - WOUND[1]) > WOUND[2]

    kept = []
    for i in range(n):
        k = (i + 1) % n
        for j in range(len(levels) - 1):
            q = [(i, j), (k, j), (k, j + 1), (i, j + 1)]
            for tri in (((0, 1, 2), (0, 2, 3)) if rng.random() < 0.5 else ((0, 1, 3), (1, 2, 3))):
                tri = [q[c] for c in tri]
                if stays([out[c] for c in tri]):
                    kept.append(tri)
    # Only what hangs together with the lowest row.
    sides = {}
    for t, tri in enumerate(kept):
        for a, c in zip(tri, tri[1:] + tri[:1]):
            sides[a, c] = t
    held, todo = set(), [t for t, tri in enumerate(kept) if sum(j == 0 for _, j in tri) == 2]
    while todo:
        t = todo.pop()
        if t not in held:
            held.add(t)
            todo += [sides[c, a] for a, c in zip(kept[t], kept[t][1:] + kept[t][:1]) if (c, a) in sides]
    used = sorted({c for t in held for c in kept[t]})
    vo, vi = ({c: b.bm.verts.new(ring[c]) for c in used} for ring in (out, inn))
    for t in sorted(held):
        tri = kept[t]
        b.face([vo[c] for c in tri], "cone")
        b.face([vi[c] for c in tri[::-1]], "flue")
        for a, c in zip(tri, tri[1:] + tri[:1]):
            if sides.get((c, a)) not in held and not (a[1] == 0 and c[1] == 0):
                b.face([b.bm.verts.new(p) for p in (out[c], out[a], inn[a], inn[c])], "torn")
                b._seam(vo[a], vo[c])
                b._seam(vi[a], vi[c])
    for ring in (vo, vi):
        for j in range(len(levels) - 1):
            if (0, j) in ring and (0, j + 1) in ring:
                b._seam(ring[0, j], ring[0, j + 1])
    b.lathe((*TOWER, 0), [(0.56, 1.05, "flue"), (0.0, 1.05, "flue")], 12)
    # Two girders of the lining stick out of the gap.
    for a, z in ((-92, 2.34), (-48, 2.20)):
        r = cone_radius(z) - 0.12
        b.tube([polar(TOWER, r, a, z - 0.40), polar(TOWER, r - 0.01, a + 3, z)], 0.045, 5, "shard", cap=True)


# The two free slots: azimuth of the gap in the rim; the broken upper edge of the wall there as (degrees from it, height as a share);
# breaks through the rest of the rim; seed of the pattern of cracks in the lid.
BREAKS = {"front": (-50, ((-27, 1.0), (-24, 0.87), (-16, 0.89), (-12, 0.70), (-6, 0.74), (0, 0.44), (4, 0.62), (10, 0.60), (15, 0.82), (22, 0.85), (25, 1.0)), (92, 205), 4),
          "left": (-108, ((-24, 1.0), (-21, 0.86), (-13, 0.78), (-8, 0.60), (-2, 0.64), (2, 0.50), (7, 0.74), (14, 0.72), (19, 0.89), (26, 0.90), (30, 1.0)), (75, 160, 232), 11)}


def shards(seed, impact, radius, count=10):
    """Cuts a disc into the cells of points that lie close together around the impact: straight cracks that spread from it."""
    rng = random.Random(seed)
    points = [(impact[0] + 0.02, impact[1])]
    for i in range(count):
        a, d = math.tau * (i * 0.382 + rng.uniform(-0.05, 0.05)), 0.14 + 0.80 * (i / count) ** 1.3
        x, y = impact[0] + d * math.cos(a), impact[1] + d * math.sin(a)
        if math.hypot(x, y) < radius * 0.93:
            points.append((x, y))
    out = []
    for i, (px, py) in enumerate(points):
        cell = [(radius * math.cos(math.tau * k / 24), radius * math.sin(math.tau * k / 24)) for k in range(24)]
        for j, (qx, qy) in enumerate(points):
            if i == j:
                continue
            nx, ny = qx - px, qy - py
            limit = (qx * qx + qy * qy - px * px - py * py) / 2 - 0.008 * math.hypot(nx, ny)  # half a crack
            kept = []
            for (ax, ay), (bx, by) in zip(cell, cell[1:] + cell[:1]):
                da, db = ax * nx + ay * ny - limit, bx * nx + by * ny - limit
                if da <= 0:
                    kept.append((ax, ay))
                if da * db < 0:
                    s = da / (da - db)
                    kept.append((ax + (bx - ax) * s, ay + (by - ay) * s))
            cell = kept
        cell = [p for p, q in zip(cell, cell[1:] + cell[:1]) if math.dist(p, q) > 0.012]
        if len(cell) > 2:
            out.append((math.dist((px, py), impact), cell))
    return out


def broken_slot(b, name, at):
    """A slot with a gap in its rim, broken wall below it and a lid in flat pieces, one of them gone. Nothing is higher than before, so a
    turbine still fits on it."""
    where, edge, breaks, seed = BREAKS[name]
    first, last, top = edge[0][0], edge[-1][0], FOOT[-1][1]
    tops = {where + d: z * top for d, z in edge}
    angles = sorted(set(tops) | {where + last + (360 + first - last) * i / 21 for i in range(1, 21)})
    n = len(angles)

    def ring(radius, height):
        return [b.bm.verts.new(polar(at, radius(a), a, height(a))) for a in angles]

    high = lambda a: tops.get(a, top)  # noqa: E731
    low = lambda a: min(FOOT[1][1], 0.9 * high(a))  # noqa: E731
    rows = [ring(lambda a: FOOT[0][0], lambda a: 0.0), ring(lambda a: wall_radius(low(a)), low), ring(lambda a: wall_radius(high(a)), high),
            ring(lambda a: 0.50, lambda a: high(a) - 0.012), ring(lambda a: 0.50, lambda a: 0.12)]
    for (lo, hi), part in zip(zip(rows, rows[1:]), ("base", "base", "torn", "pit")):
        for i in range(n):
            j = (i + 1) % n
            b.face((lo[i], lo[j], hi[j], hi[i]), part)
        for line in (lo, hi):
            for i in range(n if part in ("torn", "pit") else 0):
                b._seam(line[i], line[(i + 1) % n])
    for lo, hi in zip(rows, rows[1:]):
        b._seam(lo[0], hi[0])
        b._seam(lo[n // 2], hi[n // 2])
    b.face(ring(lambda a: 0.50, lambda a: 0.12), "pit")
    # The rim in pieces, cut at a slant; the two beside the gap have slipped a little.
    profile = [*RIM_LINE, (0.532, 0.315)]
    cuts = [last - 1, *breaks, 360 + first + 1]
    for k, (a0, a1) in enumerate(zip(cuts, cuts[1:])):
        end = k in (0, len(cuts) - 2)
        gap0, gap1 = (0 if k == 0 else 0.9), (0 if k == len(cuts) - 2 else 0.9)
        steps, slip, way = max(2, round((a1 - a0) / 15)), 0.018 if end else 0.004, math.radians(where + (a0 + a1) / 2)
        rings = []
        for i in range(steps + 1):
            s, line = i / steps, []
            for m, (r, z) in enumerate(profile):
                slant = (1.6 if m in (1, 2, 3) else -1.2) * (s in (0, 1))
                p = polar(at, r, where + a0 + gap0 + (a1 - a0 - gap0 - gap1) * s + slant, z)
                line.append((p[0] + slip * math.cos(way), p[1] + slip * math.sin(way), z - (slip * 1.2 * (s if k else 1 - s) if end else 0)))
            rings.append([b.bm.verts.new(p) for p in line])
        m = len(profile)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(m - 1):
                b.face((lo[i], hi[i], hi[i + 1], lo[i + 1]), "rim")
            b._seam(lo[4], hi[4])
        b.face(rings[0], "shard")
        b.face(rings[-1][::-1], "shard")
        for one in (rings[0], rings[-1]):
            for i in range(m):
                b._seam(one[i], one[(i + 1) % m])
    rng = random.Random(seed)
    impact = polar((0, 0), 0.37, where)[:2]
    for i, (far, cell) in enumerate(shards(seed, impact, 0.53)):
        if i == 0:
            continue
        mx, my = (sum(p[k] for p in cell) / len(cell) for k in (0, 1))
        dx, dy = impact[0] - mx, impact[1] - my
        d = math.hypot(dx, dy) or 1
        tilt, spin = 0.26 * max(0.0, 1 - far / 0.42) + rng.uniform(0.0, 0.015), rng.uniform(-0.5, 0.5)
        dx, dy = (dx * math.cos(spin) - dy * math.sin(spin)) / d, (dx * math.sin(spin) + dy * math.cos(spin)) / d
        lean = [((x - mx) * dx + (y - my) * dy) * tilt for x, y in cell]
        high_ = LID - rng.uniform(0.0, 0.006) + min(lean)
        upper = [b.bm.verts.new((at[0] + x, at[1] + y, high_ - z)) for (x, y), z in zip(cell, lean)]
        lower = [b.bm.verts.new((v.co.x, v.co.y, v.co.z - 0.05)) for v in upper]
        b.face(upper, "lid")
        for k in range(len(cell)):
            j = (k + 1) % len(cell)
            b.face((lower[k], lower[j], upper[j], upper[k]), "shard")
            b._seam(upper[k], upper[j])
        b._seam(upper[0], lower[0])
    a = math.radians(where)
    ends = [(at[0] + s * math.cos(a), at[1] + s * math.sin(a), 0.255) for s in (-0.10, 0.50)]
    b.beam(*ends, 0.10, 0.08, "shard")


def rubble(b):
    rng = random.Random(5)
    for x, y, size, part in ((-0.62, -1.76, 0.15, "base"), (-0.40, -1.58, 0.10, "torn"), (-0.14, -1.42, 0.12, "rim"), (0.30, -1.66, 0.13, "base"), (0.22, -1.86, 0.09, "torn"),
                             (1.62, -0.30, 0.14, "base"), (1.80, -0.02, 0.10, "torn"), (1.42, -0.12, 0.09, "base"), (-0.60, -0.52, 0.17, "cone"), (-0.50, 0.20, 0.12, "cone"), (-1.72, -0.06, 0.14, "cone")):
        z = 0.045 if abs(x) < 1.1 and abs(y) < 1.1 else 0.0
        b.box((x, y, z + size * 0.3), (size, size * 0.8, size * 0.6), part, yaw=rng.uniform(0, 90), taper=size * 0.16)


# --- Moving parts --------------------------------------------------------------------------------------------------------------

def lights(b, damaged):
    """A strip in front of every lamp, four faces wide so that it follows the cone; rows count from the bottom to the top."""
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    for row, (z, azimuths) in enumerate(LAMP_ROWS):
        for i, azimuth in enumerate(azimuths):
            if damaged and (row, i) not in LAMPS_LEFT:
                continue
            half, line = math.degrees(0.12 / cone_radius(z)), []
            for k in range(5):
                a = azimuth + half * (k / 2 - 1)
                line.append([b.bm.verts.new(polar(TOWER, cone_radius(z + h) + 0.014, a, z + h)) for h in (-0.045, 0.045)])
            for k in range(4):
                f = b.face((line[k][0], line[k + 1][0], line[k + 1][1], line[k][1]), "light")
                for loop, (u, v) in zip(f.loops, ((k, 0.02), (k + 1, 0.02), (k + 1, 0.98), (k, 0.98))):
                    loop[uv].uv = (u / 4, row + v)


def spin(t):
    return {"spin": ((0, 0, 0), (0, 0, -360 * t))}


LOOPS = {"turbine": ({"spin": (None, (0, 0, 0))}, {"Scene": (TURN, spin)})}

HINGE = (-0.55, 1.05, 0.10)


def _piece(bone, part, c):
    """Bone of a face during the buildup: the cone in five sections, the walls of the free slots in eight."""
    if bone == "cone":  # the inner side of the mouth stays in one piece: sections of different width would leave a gap in it
        if part == "flue":
            return f"cone {len(SEAMS)}"
        return f"cone {sum(c.z > s for s in SEAMS)}"
    if bone in ("wall left", "wall front"):
        at = LEFT if bone == "wall left" else FRONT
        return f"{bone} {int(((135 - math.degrees(math.atan2(c.y - at[1], c.x - at[0]))) % 360) // 45)}"
    return bone


SHEETS = {bone for bone, _ in sheets()}
_CUTS = [(lambda bone, part, c: bone == "cone" and part != "flue", (0, 0, z), (0, 0, 1)) for z in SEAMS]
SOURCES = [(NAME, "", np.eye(4), _CUTS, _piece), (NAME, "turbine", move(*RIGHT, SEAT), [], lambda bone, part, c: "cap"), (NAME, "inside", np.eye(4), [], _piece)]


def unfold(f):
    """The order of the 20 frames of GAPOWRMK: plaza and foot, the passage with the ring of its slot swings down, collar with clamps, chimney
    out of the collar, turbine, then the walls of the free slots run round and their lids come up. pose: matrices from the finished building."""
    out = {}
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    up = lambda name, depth, a, c: out.__setitem__(name, GONE if f < a else move(0, 0, -depth * (1 - s(a, c))))  # noqa: E731
    k = max(0.02, ramp(f, 1.0, 2.2))
    out["plaza"] = grow(k, k, 1, (0, 0, 0))
    sheet = move(0, 0, DOWN) @ out["plaza"]
    out["sheet"] = sheet if f < 10.8 else GONE
    out["foot"] = grow(*(2 * (mix(0.35, 1, ramp(f, 1, 2.6)),)), mix(0.03, 1, s(1.2, 6.5)), (*TOWER, 0))
    out["arm"] = move(0, 0, -2.75 * (1 - s(1.0, 5.4))) @ turn("Y", -96 * (1 - s(5.2, 10)), HINGE)
    up("collar", 1.00, 4.5, 8.4)
    up("bracket", 0.95, 7.6, 9.2)  # out of the slope of the foot, a little closer to the collar, then outwards
    k = mix(0.85, 1, s(8.4, 9.4))
    out["bracket"] = out["bracket"] @ grow(k, k, 1, (*TOWER, 0))
    up("cabinet", 0.45, 5.5, 8.4)
    up("feed", 0.95, 8.4, 11.2)
    up("hub", 0.40, 8.0, 9.8)
    # The tube slides out of the foot along its own axis, the bridges grow out of the hub: nothing breaks through the plaza.
    k = 0.66 * math.sqrt(0.5) * (1 - s(8.4, 10.4))
    out["tube"] = GONE if f < 8.4 else move(-k, k, 0)
    for name, at in BRIDGES.items():
        k = ramp(f, 9.3, 10.8, "smooth")
        out[name] = grow(k, k, k, (*(0.25 * c / math.hypot(*at) for c in at), 0.155)) if k > 0 else GONE
    up("dome", 0.30, 17.4, 19.4)
    up("cap", 1.10, 11.0, 16.0)
    # Every section of the chimney waits hidden in the collar and comes up behind the one above it.
    tops = [*SEAMS, 2.60]
    left = (tops[-1] - COLLAR_TOP - 0.02) * (1 - s(11.4, 17.6))
    for i, top in enumerate(tops):
        height = top - COLLAR_TOP - 0.02
        down = min(left, height)
        size = 1 - 0.2 * down / height
        out[f"cone {i}"] = GONE if f < 11.0 or left > height + 0.11 else move(0, 0, -down) @ grow(size, size, 1, (*TOWER, 0))
    for name, at, later in (("left", LEFT, 0.0), ("front", FRONT, 0.7)):
        k = ramp(f, 3.0 + later, 4.4 + later)
        out[f"pad {name}"] = move(0, 0, DOWN) @ grow(k, k, 1, (*at, 0)) if k > 0 else GONE
        up(f"lid {name}", 0.42, 16.0 + later, 19.0 + later)
        for i in range(8):
            start = 11.6 + later + 0.52 * i
            up(f"wall {name} {i}", 0.36, start, start + 1.7)
            if f"sheet {name} {i}" in SHEETS:
                out[f"sheet {name} {i}"] = sheet if f < start + 1.7 else GONE
    return out


def buildup():
    return {"buildup": (2.0, 20, 3, unfold)}


# --- Paint ---------------------------------------------------------------------------------------------------------------------

def paint_cone(t, ang, rad):
    """Few large plates in tones clearly apart, with calm seams; the owner's paint ends below it. A burnt mouth in dark red, a big "01"."""
    import materials as m
    from paint_lib import mix, noise, stamp, step, text_mask
    from paint_lib import turn as angle

    z, s = t.p[:, 2], t["cone"]
    u, v = np.radians(angle(ang[s], -45)) * 0.5, z[s]  # u: metres round the cone from the corner that faces the player
    m.plates(t, s, u, v, [
        (-9, -1.02, -9, 1.45, "gdi_dark", 6), (-1.02, -0.30, -9, 1.16, "gdi_main", 8), (-1.02, -0.52, 1.16, 1.45, "gdi_dark", 8), (-0.52, 0.10, 1.16, 1.68, "gdi_light", 7),
        (-0.30, 0.42, -9, 1.16, "gdi_dark", 10), (0.10, 0.66, 1.16, 1.45, "gdi_brown", 10), (0.42, 9, -9, 1.16, "gdi_main", 2), (0.66, 9, 1.16, 1.45, "gdi_dark", 9),
        (-9, -1.10, 1.45, 1.95, "gdi_main", 3), (-1.10, -0.52, 1.45, 1.68, "gdi_main", 10), (-1.10, -0.52, 1.68, 2.44, "gdi_dark", 8), (-0.52, 0.10, 1.68, 2.27, "gdi_main", 9),
        (0.10, 0.80, 1.45, 1.95, "gdi_main", 4), (0.80, 9, 1.45, 2.27, "gdi_brown", 6), (0.10, 0.80, 1.95, 2.27, "gdi_dark", 8),
        (-9, -1.10, 1.95, 2.44, "gdi_dark", 6), (-0.52, 0.32, 2.27, 2.44, "gdi_light", 8), (0.32, 9, 2.27, 2.44, "gdi_main", 2), (-9, 9, 2.44, 9, "gdi_brown", 3)], "slab")
    m.raised(t, s, u, v, (-0.17, 0.02, 1.50, 1.64), 0, 0.010, 0.0, "steel_dark")
    m.hatch(t, s, u, v, (0.22, 0.42, 1.60, 1.84), -4, 0.03, "vehicle")
    for a, c in ((0.50, 1.36), (0.60, 1.31), (0.33, 1.08)):  # dabs of old red primer, as in the original
        m.smudge(t, s, "gdi_red", 0.75 * step(0.0, 0.02, m.box(u, v, a - 0.055, a + 0.055, c - 0.025, c + 0.025) + 0.03 * (noise(t.p[s], 25, 3, 200) - 0.4)))
    # "01", as wide as the arm of a tank is long, worn like the plate below it.
    worn = stamp(text_mask("01"), (u + 0.155) / 0.50 + 0.5, (v - 1.985) / 0.44 + 0.5) * (0.62 + 0.30 * step(0.34, 0.46, noise(t.p[s], 12, 4, 201)))
    t.col[s] = mix(t.col[s], m.P["gap"], worn)
    # Heat has burnt the paint off round the mouth: red primer and rust with a ragged border, soot at the very edge.
    q = np.stack([np.cos(np.radians(ang)), np.sin(np.radians(ang)), z * 0.25], 1).astype(np.float32)
    s = t["cone mouth"]
    m.coat(t, t["mouth"], "gdi_red")
    down = 2.585 - z[s] + 0.40 * (noise(q[s], (5, 5, 5), 4, 202) - 0.5)
    burnt = step(0.27, 0.20, down)
    m.smudge(t, s, "gdi_red", 0.90 * burnt)
    m.smudge(t, s, "rust", 0.45 * burnt * step(0.50, 0.62, noise(t.p[s], 6, 4, 203)))
    m.smudge(t, s, "soot", 0.50 * step(0.09, 0.0, down) + 0.34 * step(0.62, 0.15, down) * step(0.50, 0.66, noise(q[s], (9, 9, 5), 4, 204)))
    s = t["flue"]
    m.coat(t, s, "soot", -6)
    m.smudge(t, s, "gdi_red", 0.85 * step(2.30, 2.50, z[s]) * step(0.44, 0.52, noise(q[s], (4, 4, 1), 2, 205)))


def paint_lamps(t, ang, damaged):
    """Lamps at rest: dim amber glasses without a frame, dark ones where they are dead; the pulse is a model of its own."""
    import materials as m
    from paint_lib import turn as angle

    z = t.p[:, 2]
    s = t["cone"]
    for row, (height, azimuths) in enumerate(LAMP_ROWS):
        for i, azimuth in enumerate(azimuths):
            u, v = np.radians(angle(ang[s], azimuth)) * cone_radius(height), z[s] - height
            lit = m.step(-0.002, 0.003, m.box(u, v, -0.052, 0.052, -0.013, 0.013))
            if not damaged or (row, i) in LAMPS_LEFT:
                t.col[s] = m.mix(t.col[s], np.array((0.68, 0.57, 0.29), np.float32), lit)
                t.glow[s] = np.maximum(t.glow[s], np.array((0.28, 0.22, 0.09), np.float32) * lit[:, None])
            else:
                t.col[s] = m.mix(t.col[s], m.P["machinery"], lit)
            t.team[s] *= 1 - lit


def paint_round(t, ang, rad, near):
    """Bases, rims and lids of the round parts, and the collar. near: centre of the nearest base."""
    import materials as m
    from paint_lib import noise, step
    from paint_lib import turn as angle

    x, y, z = t.p.T
    q = np.stack([np.cos(np.radians(ang)), np.sin(np.radians(ang)), z * 0.35], 1).astype(np.float32) + np.c_[near * 3, z * 0].astype(np.float32)
    # Cast concrete: pale where the rain washes it, ochre and brown dirt from the ground, dark streaks from under the rim, some moss.
    s = t["base"]
    m.concrete(t, s, z[s] * 1.6, 1.0)
    m.darken(t, s, 9)
    m.smudge(t, s, "stain", 0.62 * step(0.47, 0.64, noise(q[s], (2.6, 2.6, 2.0), 4, 210)))
    front = (near[s, 0] > 0) & (near[s, 1] < 0)
    m.smudge(t, s, "stain", 0.42 * front * step(0.36, 0.56, noise(q[s], (4.1, 4.1, 2.0), 4, 221)))
    m.smudge(t, s, "gdi_olive", np.where(front, 0.25, 0.42) * step(0.52, 0.66, noise(q[s], (3.4, 3.4, 1.4), 4, 211)))
    m.smudge(t, s, "mud", 0.62 * step(0.50, 0.66, noise(q[s], (7, 7, 1.6), 4, 212)) * step(0.0, 0.30, z[s] + 0.10 * noise(q[s], 3, 2, 213)))
    m.smudge(t, s, "soot", 0.60 * step(0.20, 0.33, z[s] + 0.12 * (noise(q[s], (5, 5, 2), 3, 214) - 0.5)))
    joint = np.array((-128, -62, -5, 48, 100, 160))
    m.seam(t, s, np.min([np.abs(angle(ang[s], a)) for a in joint], axis=0) * math.radians(1) * rad[s], "slab")

    s = t["rim"]
    m.coat(t, s, "team", 10)  # bright and clean, as in the original: the owner's colour has to show round every slot
    m.seam(t, s, np.min([np.abs(angle(ang[s], a)) for a in (-150, -20, 95)], axis=0) * math.radians(1) * 0.6, "flap")
    m.smudge(t, s, "mud", 0.30 * step(0.350, 0.325, z[s]) * step(0.42, 0.62, noise(t.p[s], 6, 4, 215)))  # only below its edge

    # Clean where the turbine will stand is only its foot; dust has gathered along the rim and round the four bolt holes.
    s = t["lid"]
    m.coat(t, s, "steel_dark", -16)
    dx, dy = x[s] - near[s, 0], y[s] - near[s, 1]
    # Worn steel: long rolled streaks, rubbed bright in fields, a few dark runs of water.
    along, across = 0.94 * dx + 0.34 * dy, 0.94 * dy - 0.34 * dx
    side = near[s, 0] * 3.1
    q = np.stack([along * 1.5 + side, across * 15, side], 1).astype(np.float32)
    field = noise(t.p[s], 3.4, 4, 221)
    m.darken(t, s, 9 * step(0.52, 0.68, noise(q, 1.0, 4, 222)) - 13 * step(0.55, 0.70, noise(q, 1.0, 4, 223)) * step(0.42, 0.58, field))
    m.darken(t, s, 6 * step(0.50, 0.40, field))
    hole = np.min([np.hypot(dx - a, dy - c) for a, c in ((0.31, 0), (-0.31, 0), (0, 0.31), (0, -0.31))], axis=0)
    r = rad[s]
    dust = np.maximum(0.72 * step(0.43, 0.53, r + 0.20 * (noise(t.p[s], 7, 4, 217) - 0.5)), 0.50 * step(0.50, 0.66, noise(t.p[s], 3.2, 4, 218)))
    m.smudge(t, s, "stain", 0.20 * dust)
    m.smudge(t, s, "mud", 0.45 * step(0.485, 0.53, r + 0.06 * (noise(t.p[s], 8, 3, 219) - 0.5)) + 0.45 * step(0.17, 0.10, hole) * step(0.44, 0.60, noise(t.p[s], 5, 3, 220)))
    m.retint(t, s, strong=0.35)
    pit = step(0.062, 0.057, hole)
    t.col[s], t.metal[s] = m.mix(t.col[s], 0.1 * m.P["gap"], pit), t.metal[s] * (1 - pit)
    t.rough[s] = np.maximum(t.rough[s], pit)
    t.ao[s] *= 1 - 0.95 * pit  # no light of the sky in them
    t.h[s] -= 0.02 * pit

    # Collar: a plain drum in the owner's paint, on it a door on the left and louvres on the right between the coils.
    s = t["collar"]
    u, v = np.radians(angle(ang[s], -45)) * COLLAR, z[s]
    m.coat(t, s, "team", -20)
    m.plates(t, s, u, v, [(-9, -0.30, -9, 9, "team", -21), (-0.30, 0.42, -9, 9, "team", -17), (0.42, 9, -9, 9, "team", -23)], "slab")
    s = t["door"]
    m.coat(t, s, "team", -10)
    for (azimuth, wide), leaf in zip(DOORS, (True, False)):
        one = s & (np.abs(angle(ang, azimuth)) < 20)
        u, v = np.radians(angle(ang[one], azimuth)) * 0.585, z[one] - DOOR[0]
        w, h = wide / 2 - 0.028, DOOR[1] / 2 - 0.035
        if leaf:
            m.hatch(t, one, u, v, (-w, w, -h, h), 3, 0.012, "vehicle")
            m.hole(t, one, u, v, (0.010, 0.028, -0.030, 0.010), frame=0, deep=0.008)
        else:
            m.vent(t, one, u, v, (-w, w, -h, h), 0.026, 0.026)


def paint_edge(t, s):
    """Dirt along the outer edge of the plaza."""
    import materials as m
    from paint_lib import noise, step

    q = t.p[s]
    out, rag = np.abs(q[:, :2]).max(1), 0.42 * (noise(q, 4.5, 4, 230) - 0.5)
    m.smudge(t, s, "stain", 0.45 * step(0.45, 0.55, out) * step(0.22, 0.02, 1.2 - out + rag))


def paint_ground(t, s):
    """The one floor of the plant: the plaza, and in the buildup the ground inside the round walls."""
    import materials as m
    from paint_lib import noise, step

    m.concrete(t, s, None)
    m.darken(t, s, -17)
    m.smudge(t, s, "stain", 0.40 * step(0.52, 0.68, noise(t.p[s], 2.6, 4, 231)))


def untouched(t, sel, w):
    """Takes away what the bake drew where another part goes in: shade, creases, worn edges and the rounding of the normal map."""
    from paint_lib import mix

    t.ao[sel] = mix(t.ao[sel], np.float32(1), w)
    t.bend[sel] *= 1 - w
    t.edge[sel] *= 1 - w
    texels = t.tan[t.on]
    texels[sel] = mix(texels[sel], np.array((0, 0, 1), np.float32), w)
    t.tan[t.on] = texels


def tube_radius(p):
    """Distance from the axis of the tube to the chimney."""
    return np.hypot((p[:, 0] + p[:, 1]) * math.sqrt(0.5), p[:, 2] - 0.194)


def slits(t, sel, u, v, rect):
    """Row of upright slits: a vent on its side."""
    import materials as m

    m.vent(t, sel, v, u, (rect[2], rect[3], rect[0], rect[1]), 0.036, 0.044)


def paint_low(t):
    """Plaza, hub with its bridges, passage, switch room and the feed pipes."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    paint_ground(t, t["plaza"])
    # Dirt lies along the walls, below the bridges, round the hub and at the outer edge; the middle of the open places stays pale.
    s = t["plaza"]
    q = t.p[s]
    rag = 0.42 * (noise(q, 4.5, 4, 230) - 0.5)
    wall = np.min([np.hypot(x[s] - a, y[s] - c) for a, c in (TOWER, LEFT, FRONT, RIGHT)], axis=0) - wall_radius(0.05)
    bridge = np.minimum(np.abs(x[s] - y[s]), np.abs(x[s] + y[s])) * 0.707
    m.smudge(t, s, "stain", 0.42 * step(0.24, 0.02, np.abs(wall) + rag) * (wall > -0.03))
    m.smudge(t, s, "mud", 0.46 * step(0.11, -0.05, np.abs(wall) + rag) * (wall > -0.03))
    m.smudge(t, s, "mud", 0.46 * step(0.20, 0.0, np.minimum(bridge, np.abs(q[:, :2]).max(1) - 0.33) + rag) * step(0.30, 0.34, np.abs(q[:, :2]).max(1)))
    paint_edge(t, s)

    s = t["hub"]
    m.coat(t, s, "gdi_brown", 8)
    top = s & (z > 0.215)
    m.hatch(t, top, x[top], y[top], (-0.20, 0.20, -0.20, 0.20), 5, 0.04, "vehicle")
    m.coat(t, t["dome"], "team", 20)
    m.coat(t, t["pipe"], "gdi_brown", 6)
    ring = t["pipe"] & (np.min([np.abs(np.hypot(x, y) - a - 0.0325) for a in (0.52, 0.64)], axis=0) < 0.034)
    m.coat(t, ring, "gdi_main", 4, 1)
    m.smudge(t, t["pipe"], "rust", 0.50 * step(0.54, 0.68, noise(t.p[t["pipe"]], 6, 4, 232)))
    m.coat(t, t["main feed"], "gdi_brown", 8)
    m.coat(t, t["main"] & (tube_radius(t.p) > 0.112), "gdi_main", -2, 1)
    m.smudge(t, t["main feed"], "rust", 0.30 * step(0.54, 0.68, noise(t.p[t["main feed"]], 6, 4, 233)))

    s = t["passage"]
    m.concrete(t, s, z[s] * 1.6)
    m.darken(t, s, 27)
    m.retint(t, s, strong=0.75)
    m.smudge(t, s, "gdi_olive", 0.35 * step(0.48, 0.64, noise(t.p[s] * np.array((1, 1, 0.3), np.float32), 4, 4, 234)))
    # Plain dark steel: ribs with narrow grooves across the whole roofs, upright slits in both sides of the switch room.
    s = t["roof cabinet"]
    m.coat(t, s, "machinery", 5)
    top = t["roof"] & (t.n[:, 2] > 0.8)
    inner = np.where(y[top] > 0.9, np.minimum(y[top] - 1.06, 1.56 - y[top]), m.box(x[top], y[top], -1.395, -0.905, -0.005, 0.485))
    groove = step(0.018, 0.012, np.abs((x[top] / 0.078) % 1 - 0.5) * 0.078) * step(0.0, 0.006, inner)
    m.darken(t, top, 17 * groove)
    t.h[top] -= 0.012 * groove
    s = t["cabinet"]
    m.darken(t, s & (t.n[:, 0] > 0.7), -32)
    front = s & (t.n[:, 1] < -0.7)
    slits(t, front, x[front], z[front], (-1.35, -0.95, 0.09, 0.25))
    side = s & (t.n[:, 0] > 0.7)
    slits(t, side, y[side], z[side], (0.04, 0.40, 0.09, 0.25))

    m.coat(t, t["bracket"], "team", -8)
    s = t["rod"]  # windings of a coil: bright steel wire between dark gaps
    m.coat(t, s, "steel_dark", -9)
    m.retint(t, s, to=(285, 4.5))  # takes the yellow of the light away: neutral in the game
    wire = step(0.46, 0.68, 0.5 + 0.5 * np.cos((z[s] - 0.71) / 0.072 * math.tau))
    t.col[s] = m.mix(t.col[s], 0.7 * m.P["gap"], 1 - wire)
    t.metal[s], t.rough[s] = 0, m.mix(t.rough[s], np.float32(0.9), 1 - wire)
    t.h[s] += 0.012 * wire


def paint_turbine(t, p):
    """Plain steel shell with worn plates, eight red ribs before a glowing throat; one orange mark shows that it turns."""
    import materials as m
    from paint_lib import around, noise, step
    from paint_lib import turn as angle

    ang, rad, q = around(p, 0, 0)
    z = p[:, 2]
    s = t["shell"]
    m.coat(t, s, "steel_dark", 4)
    m.plates(t, s, np.radians(angle(ang[s], -30)) * 0.5, z[s], [(-9, -0.88, -9, 9, "steel_dark", 6), (-0.88, -0.24, -9, 9, "steel_dark", 15), (-0.24, 0.22, -9, 0.13, "steel_dark", 9), (-0.24, 0.22, 0.13, 9, "steel_dark", 16),
                                                                                    (0.22, 0.98, -9, 9, "steel_dark", 11), (0.98, 9, -9, 9, "steel_dark", 17)], "vehicle")
    m.smudge(t, s, "mud", 0.60 * step(0.06, -0.01, z[s] + 0.07 * (noise(p[s], 7, 3, 242) - 0.5)))  # only at its lower edge
    m.coat(t, t["cap"], "steel_dark", 6)
    m.seam(t, t["cap"], z[t["cap"]] - 0.50, "vehicle")
    clean = t["shell cap"]
    scuffs = noise(q[clean], (5, 5, 11), 4, 244)  # worn: scuffed and dull in fields, streaks of rain and soot below the throat
    m.darken(t, clean, 12 * step(0.50, 0.64, scuffs) - 5 * step(0.46, 0.36, scuffs))
    m.darken(t, s, 13 * step(0.52, 0.66, noise(q[s], (11, 11, 1.2), 4, 245)) * step(0.02, 0.16, z[s]))
    m.retint(t, clean & (z > 0.07), to=(255, 3.5))  # as much colour as takes the brown of the mirrored ground away: grey in the game
    mark = m.box(np.radians(angle(ang[s], -45)) * 0.5, z[s], -0.055, 0.055, 0.10, 0.19, 0.03)
    t.col[s] = m.mix(t.col[s], np.array((0.66, 0.30, 0.08), np.float32), 0.92 * step(-0.004, 0.004, mark))
    t.metal[s] *= step(0.004, -0.004, mark)
    m.coat(t, t["neck"], "machinery", -4)
    m.coat(t, t["rib"], "gdi_red", 6)
    m.retint(t, t["rib"], -2, 1.6)
    m.rubbed(t, t["rib cap"])
    m.contact(t, ~t["glow"], 0.3)
    m.finish(t, ~t["glow"], 0.4)
    s = t["shell cap"]
    t.rough[s] = np.clip(t.rough[s] + 0.28 + 0.12 * step(0.50, 0.64, noise(q[s], (5, 5, 11), 4, 244)), 0.61, 0.80)
    s = t["glow"]
    heat = 0.80 + 0.35 * (noise(p[s], 9, 3, 243) - 0.5)
    t.col[s], t.rough[s] = np.array((0.98, 0.76, 0.34), np.float32), 0.5
    t.glow[s] = np.array((0.95, 0.66, 0.22), np.float32) * heat[:, None]
    s = t["neck"]
    t.glow[s] = np.array((0.30, 0.11, 0.02), np.float32) * step(0.33, 0.27, rad[s])[:, None]


def paint(t, variant):
    import materials as m
    from paint_lib import around, step

    if variant == "turbine":
        return paint_turbine(t, t.p)
    if variant == "inside":
        t.p[t.p[:, 2] < -0.2, 2] += DOWN  # where they lie in the clip: their patches continue those of the plaza
        m.concrete(t, t["inner"])
        m.darken(t, t["inner"], 16)
        paint_ground(t, t["floor"])
        paint_edge(t, t["floor"] & (np.abs(t.p[:, 2] - 0.055) < 0.0025))
        s = t["inner"] & (np.hypot(t.p[:, 0] - TOWER[0], t.p[:, 1] - TOWER[1]) < 0.55)  # the collar: dark brown with ribs
        m.coat(t, s, "gdi_brown", -10)
        turned = np.degrees(np.arctan2(t.p[s, 1] - TOWER[1], t.p[s, 0] - TOWER[0]))
        m.darken(t, s, 9 * step(0.18, 0.26, np.abs((turned / 15) % 1 - 0.5)))
        t.ao[:] = np.maximum(t.ao, 0.8)
        t.ao[t["floor"]] = 1
        return
    x, y = t.p[:, 0], t.p[:, 1]
    near = np.array([[LEFT, TOWER], [FRONT, RIGHT]], np.float32)[(x > 0).astype(int), (y > 0).astype(int)]
    ang, rad, _ = around(t.p, near[:, 0], near[:, 1])
    t.ao[t["plaza"] & ((rad < 0.75) | (np.abs(t.p[:, :2]).max(1) < 0.30))] = 1  # open ground until the parts on it have come
    s = t["base"] & (x < -0.4) & (y > 0.4)  # nor does the foot show where tube, passage and switch room will stand before they have come
    hall, hut = m.box(x[s], y[s], -0.62, 0.42, 1.06, 1.55), m.box(x[s], y[s], -1.40, -0.90, -0.01, 0.49)
    untouched(t, s, np.maximum(step(0.28, 0.19, tube_radius(t.p[s])) * (y[s] < 1.05), step(-0.08, -0.02, np.maximum(hall, hut))))
    s = t["collar door bracket rod main feed"]  # the original has a bright ring here: half the baked shadow
    t.ao[s] = 0.5 + 0.5 * t.ao[s]
    s = t["collar"]  # and no dark squares on the drum where the brackets will sit
    along = np.radians((ang[s] + 22.5 + 22.5) % 45 - 22.5) * COLLAR
    root = np.minimum(*(np.hypot(along, t.p[s, 2] - z) for z in (0.840, 0.455)))
    untouched(t, s, step(0.15, 0.09, root))
    untouched(t, t["bracket"], step(0.68, 0.62, rad[t["bracket"]]))
    clean = np.ones(len(x), bool)  # the edges of the brackets are near there too: no chips from them on the drum
    clean[s] = root > 0.13
    s = t["hub"]  # nor on the hub where dome and bridges will sit, nor on the end of the tube that comes out of the foot
    untouched(t, s, np.maximum(0.7, step(0.24, 0.19, np.hypot(x[s], y[s]))))
    s = t["main"]
    untouched(t, s, 0.8 * step(0.47, 0.42, np.hypot(x[s], y[s])))
    s = t["passage"]
    t.ao[s] = 0.5 + 0.5 * t.ao[s]
    paint_round(t, ang, rad, near)
    paint_low(t)
    paint_cone(t, ang, rad)
    team, gdi = t["collar door bracket rim dome"], t["cone hub pipe feed"]
    m.flakes(t, team & clean & ~t["door bracket rim"], k=0.55)
    m.flakes(t, gdi & ~t["hub pipe"])
    m.weathered(t, team & ~t["rim"])
    m.rubbed(t, t["roof cabinet"])
    m.chips(t, (team | gdi) & clean & ~t["bracket hub pipe rim"], size=0.7)
    m.chips(t, t["bracket hub pipe rim"], size=0.35)
    m.foot(t, t["passage feed"], 0.0, 0.30)
    m.foot(t, t["cabinet"], 0.0, 0.12)
    m.grime(t, t["cone plaza"])
    m.grime(t, t["collar door bracket main feed hub pipe passage"], 0.34)
    m.contact(t, ~t["collar door bracket rod main feed hub pipe passage roof cabinet"])
    m.contact(t, t["collar door bracket main feed hub pipe passage roof cabinet"], 0.2)
    m.finish(t, ~t["plaza base floor torn pit lid rod main hub pipe passage roof cabinet"])
    m.finish(t, t["main"], 0.4)
    m.darken(t, t["hub"], 27)  # one brown block without ink in its corners
    m.darken(t, t["pipe"], 14)
    m.retint(t, t["hub pipe"], strong=1.6)
    m.retint(t, t["roof cabinet"], to=(270, 2.0))
    m.darken(t, t["bracket door"], -8)
    m.darken(t, t["collar"], -6)
    m.darken(t, t["main feed"], 5)
    m.retint(t, t["main feed"], 4, 0.8)
    m.finish(t, t["lid"], 0.4)
    t.metal[t["lid"]], t.rough[t["lid"]] = 0, np.maximum(t.rough[t["lid"]], 0.42)  # old zinc sheet, like the roof of the yard
    paint_lamps(t, ang, variant == "damaged")
    if variant == "damaged":
        paint_damage(t, ang)


def branches(u, v, seed, starts):
    """Cracks that run from a wound, bend, thin out and send off side branches. u, v: metres in the plane of the surface;
    starts: [(u, v, heading in degrees, length, width)]. Returns a weight per texel."""
    from paint_lib import noise, step

    rng, out = random.Random(seed), np.zeros(len(u), np.float32)
    q = np.stack([u, v, u * 0 + seed], 1).astype(np.float32)
    du, dv = u + 0.030 * (noise(q, 9, 3, 260) - 0.5), v + 0.030 * (noise(q, 9, 3, 261) - 0.5)
    todo = [(*start, 0) for start in starts]
    while todo:
        a, c, heading, length, width, depth = todo.pop()
        pieces = max(2, round(length / 0.085))
        for i in range(pieces):
            now, then = 1.7 * width * (1 - i / pieces), 1.7 * width * (1 - (i + 1) / pieces)
            way, long = math.radians(heading + rng.uniform(-28, 28)), length / pieces * rng.uniform(0.7, 1.3)
            b, d = a + long * math.cos(way), c + long * math.sin(way)
            k = np.clip(((du - a) * (b - a) + (dv - c) * (d - c)) / long**2, 0, 1)
            w = np.maximum(now + (then - now) * k, 0.008) / 2
            out = np.maximum(out, step(w + 0.003, w - 0.003, np.hypot(du - a - k * (b - a), dv - c - k * (d - c))))
            a, c = b, d
            if depth < 2 and i and rng.random() < 0.55:
                todo.append((a, c, heading + rng.choice((-1, 1)) * rng.uniform(35, 65), (length - long * i) * 0.55, then * 0.45, depth + 1))
    return out


def paint_damage(t, ang):
    """Soot and bare steel round the breaks, cracks that run from them; the owner's colour stays."""
    from scipy.spatial import cKDTree

    import materials as m
    from paint_lib import noise, step

    s = t["torn"]
    high = t.p[:, 2] > 0.6
    m.coat(t, s & high, "machinery")
    m.smudge(t, s & high, "rust", 0.5 * step(0.48, 0.62, noise(t.p[s & high], 6, 4, 250)))
    m.concrete(t, s & ~high)
    m.darken(t, s & ~high, 16)
    m.coat(t, t["pit"], "gap")
    m.coat(t, t["shard"], "machinery", 6)
    m.smudge(t, t["shard"], "rust", 0.5 * step(0.50, 0.64, noise(t.p[t["shard"]], 7, 4, 251)))
    whole = t["cone mouth collar door bracket base rim lid"]
    d = np.minimum(cKDTree(t.p[s][::5]).query(t.p[whole], distance_upper_bound=0.8, workers=8)[0], 9)
    keep = np.flatnonzero(whole)
    stone, rims = t["base"][whole], t["rim"][whole]
    before, team = t.col[keep].copy(), t.team[keep].copy()
    m.wounds(t, whole, 4.6 * d + 0.012)
    t.col[keep[stone]] = m.mix(before[stone], m.P["soot"], 0.45 * step(0.16, 0.02, d[stone]))  # no bright rim on stone
    t.col[keep[rims]] = m.mix(before[rims], m.P["soot"], 0.12 * step(0.05, 0.0, d[rims]))  # it still shows whose it is
    t.team[keep[rims]] = team[rims]

    z, s = t.p[:, 2], t["cone"]
    m.darken(t, s & (z < 1.45), -9)
    unrolled = lambda a, c: (math.radians((a + 45 + 180) % 360 - 180) * 0.5, c)  # noqa: E731
    u = np.radians((ang[s] + 45 + 180) % 360 - 180) * 0.5
    a, c, size = WOUND
    (hx, hy), mask = unrolled(a, c), np.zeros(len(t.p), np.float32)
    mask[s] = branches(u, z[s], 21, [(hx + 0.14, hy + 0.10, 25, 0.55, 0.026), (hx + 0.12, hy - 0.12, -50, 0.36, 0.022), (hx - 0.13, hy - 0.08, 215, 0.36, 0.020), (hx - 0.05, hy + 0.17, 112, 0.36, 0.022),
                                     (*unrolled(-52, 2.04), -48, 0.60, 0.026), (*unrolled(-30, 2.40), -70, 0.36, 0.020), (*unrolled(-110, 2.48), 262, 0.45, 0.022), (*unrolled(150, 2.30), 250, 0.60, 0.024)])
    # On the walls of the bases: height against the arc at half height. The cracks start under the rim, two of them in the gaps.
    wall = t["base"]
    for seed, at, starts in ((31, LEFT, ((-108, 0.030), (-60, 0.016), (-15, 0.014))), (32, FRONT, ((-50, 0.032), (-95, 0.017), (5, 0.015))), (33, RIGHT, ((-78, 0.026), (-22, 0.020))), (34, TOWER, ((-75, 0.016),))):
        one = wall & ((t.p[:, 0] > 0) == (at[0] > 0)) & ((t.p[:, 1] > 0) == (at[1] > 0))
        first = starts[0][0]
        arc = np.radians((ang[one] - first + 180) % 360 - 180) * 0.70
        mask[one] = branches(arc, z[one], seed, [(math.radians(a - first) * 0.70, 0.34, -90 + 14 * (-1) ** i, 0.42, w) for i, (a, w) in enumerate(starts)])
    s = t["plaza"]  # they run on into the ground from the two broken slots
    mask[s] = branches(t.p[s, 0], t.p[s, 1], 35, [(0.42, -0.60, 128, 0.62, 0.024), (-0.36, -0.68, 48, 0.55, 0.022), (0.68, 0.24, 215, 0.40, 0.016)])
    m.cracks(t, slice(None), 1.25 * mask)
