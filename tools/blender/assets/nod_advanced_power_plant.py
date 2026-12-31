"""Nod Advanced Power Plant (NAAPWR), 2x3 cells, after the original sprite; there is no render of it by Westwood.

The Power Plant (nod_power_plant.py) one metre further forward, and two small cones on a flat dish behind it. The brown pipe that ends in an
open mouth there runs on into the right small cone here. Forms and paint of the big cone, its dish, blades, pipe, hose and housings are those
the player approved for the Power Plant.
Measured on the sprite: px = 60 + 12 (x + y), py = 90 - 6 (y - x) - 14.7 z. An azimuth of -45 degrees looks at the player."""
import math

from buildup_poses import Bone, late, mix, ramp
from kit import holed, prune, solid
from materials_nod import (
    crack_lines, nod_bare, nod_black, nod_casing, nod_flue, nod_grille, nod_hose, nod_slab, nod_slot, nod_steel, nod_team, unround,
)

NAME = "nod_advanced_power_plant"
FOLDER, ART = "structures/nod", "structures/nod/nod_advanced_power_plant_art.tres"
SIZE = {"": 2048, "damaged": 2048}
VARIANTS = ("", "damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 30.0
PARTS = ["tower", "band", "collar", "inside", "foot", "dish", "under", "fin", "housing", "box", "pipe", "sleeve", "hose", "conduit", "torn"]
TONE = -1.0  # L of the chimneys' paint
CHASE = {"seconds": 2.4, "steps": 9, "warm": (0.6, 0.6, 0.65), "pale": (0.8, 0.8, 0.86), "flare": (0.65, 0.65, 0.75), "deep": (0.45, 0.45, 0.52)}

# The three cones: middle on the ground and number of sides. Shells from the ground up, over the rim and down inside: (radius, height, part of
# the band that starts here); RIM is the number of the highest point.
CONES = {"tower": ((0.0, -0.42), 24), "right": ((1.11, 1.60), 20), "rear": ((-0.39, 1.60), 20)}
CONE_BOTTOM, CONE_TOP = (1.005, 0.60), (0.655, 2.32)
LITTLE_BOTTOM, LITTLE_TOP = (0.572, 0.46), (0.360, 1.375)
BIG = [(1.02, 0.0, "foot"), (1.16, 0.13, "foot"), (1.16, 0.40, "foot"), (1.06, 0.53, "foot"), (*CONE_BOTTOM, "tower"), (*CONE_TOP, "band"), (0.660, 2.470, "collar"),
       (0.715, 2.500, "collar"), (0.725, 2.565, "collar"), (0.676, 2.607, "collar"), (0.676, 2.633, "collar"), (0.720, 2.663, "collar"), (0.712, 2.700, "collar"),
       (0.635, 2.762, "collar"), (0.565, 2.762, "inside"), (0.555, 2.68, "inside"), (0.590, 1.90, "inside")]
LITTLE = [(0.62, 0.0, "foot"), (0.64, 0.08, "foot"), (0.635, 0.31, "foot"), (0.59, 0.42, "foot"), (*LITTLE_BOTTOM, "tower"), (*LITTLE_TOP, "band"), (0.362, 1.452, "collar"),
          (0.390, 1.468, "collar"), (0.395, 1.500, "collar"), (0.372, 1.522, "collar"), (0.372, 1.536, "collar"), (0.394, 1.552, "collar"), (0.389, 1.574, "collar"),
          (0.348, 1.604, "collar"), (0.304, 1.604, "inside"), (0.300, 1.560, "inside"), (0.320, 1.10, "inside")]
SHELLS = {"tower": BIG, "right": LITTLE, "rear": LITTLE}
RIM = 13
GROOVES = {"tower": 2.620, "right": 1.529, "rear": 1.529}  # height of the black line between the two rings of the collar

# The dish of the tower: an ellipse. (share of its radius, height, part)
DISH, HALF = (-0.06, -1.12), (1.60, 1.22)
PLATE = [(0.76, 0.0, "under"), (0.76, 0.44, "under"), (0.955, 0.425, "dish"), (1.0, 0.445, "dish"), (1.0, 0.515, "dish"), (0.965, 0.545, "dish"), (0.72, 0.60, "dish"), (0.45, 0.65, "dish"), (0.20, 0.66, "dish")]
# The flat one under the small cones, measured in the second and third frame of the buildup, where it lies open.
YARD, YARD_HALF = (0.42, 1.60), (1.47, 1.06)
# Blades: azimuth, height at the axis side, there, distance of the tip from the axis of the tower.
FINS = {"left": (-90, 0.97, 0.83, 2.63), "front": (-45, 0.81, 0.87, 2.27), "right": (41, 0.70, 0.93, 2.02), "far left": (-140, 0.86, 0.94, 2.31), "back": (135, 0.90, 0.94, 1.98)}
FIN, TOE = 0.13, 0.06  # thickness, height of the blunt tip
# In the buildup a blade comes out of the upper end of its slot, tip up, and swings out while it slides down: the frame in which its tip
# shows, and how much higher than its place that is. Three frames later it is down.
FIN_START = {"far left": (5, 0.70), "left": (7, 1.0), "front": (9, 0.95), "back": (10, 0.0), "right": (11, 0.95)}
PIPE = [(1.02, -0.98, 0.58), (1.05, -0.90, 0.82), (1.10, -0.72, 0.96), (1.14, -0.45, 1.0), (1.225, 0.22, 1.017), (1.235, 0.52, 1.02), (1.195, 0.92, 0.99), (1.13, 1.25, 0.95)]  # ends in the right cone
HOSE = [(1.28, -0.20, 0.98), (1.52, -0.20, 0.98), (1.69, -0.26, 0.84), (1.77, -0.38, 0.60), (1.79, -0.60, 0.36), (1.76, -0.83, 0.20), (1.67, -1.06, 0.16), (1.45, -1.24, 0.17)]
HOSE_R = 0.125
BOX = (1.40, -1.30, 0.205)  # stands clear of the front blade, seen by the player
HOUSINGS = [((0.66, -1.88), -56, (0.42, 0.74, 0.43)), ((-0.70, -1.89), -112, (0.40, 0.56, 0.43))]
# Two thin pipes down the right small cone, each on its own and not equally high: azimuth, height at which it comes out of the wall.
THIN = ((-66, 0.93), (-8, 1.09))
STRUT = ((-0.12, 1.95, 0.876), (0.815, 1.812, 1.295))  # from the rear cone to under the collar of the right one
BRACKET = (0.35, 1.31)  # where the black pipe goes into the ground
# Lamps that climb the tower: heights of the rows, azimuths of the columns; the last two columns are at the back.
ROWS, COLUMNS = (1.19, 1.71, 2.13), (-90, -13, 38, 108, 165)
SLOTS = {"tower": (-140, -90, -45, -13, 38, 75, 108, 135, 165), "right": (-100, -40, 20), "rear": (-85, -30, 30)}  # azimuths of the slots at the top of the cones
SLOT_ENDS = {"tower": (1.99, 2.27), "right": (1.17, 1.33), "rear": (1.17, 1.33)}
DEAD = {(1, 0)}  # (row, column)

# --- Damaged: the rims are broken along (azimuth, height of what still stands) ---
WHOLE = 9.0
BREAKS = {
    "tower": [[(-73, WHOLE), (-72.4, 2.62), (-70, 2.50), (-67.5, 2.56), (-65.5, 2.66), (-65, WHOLE)],
              [(39, WHOLE), (39.6, 2.60), (46, 2.44), (52, 2.50), (60, 2.26), (69, 2.33), (79, 2.17), (90, 2.27), (100, 2.15), (111, 2.24), (121, 2.18), (130, 2.36), (138, 2.30), (146, 2.52), (152, 2.60), (152.6, WHOLE)]],
    "right": [[(-84, WHOLE), (-83, 1.52), (-77, 1.40), (-71, 1.43), (-66, 1.22), (-61, 1.17), (-57, 1.36), (-52, 1.44), (-51, WHOLE)]],
    "rear": [[(-57, WHOLE), (-56, 1.50), (-50, 1.40), (-44, 1.29), (-38, 1.43), (-34, 1.53), (-33, WHOLE)]],
}
# The hole in the wall of the tower: (azimuth, height).
HOLE = [(-104, 1.45), (-97, 1.36), (-89, 1.40), (-85, 1.49), (-77, 1.55), (-78, 1.68), (-72, 1.81), (-75, 1.93), (-82, 1.95), (-86, 2.03), (-94, 1.96), (-95, 1.85), (-103, 1.74), (-101, 1.60)]
CRACKS = {
    "tower": [[(-84, 1.95), (-76, 2.06), (-78, 2.18), (-71, 2.30)], [(-79, 1.70), (-66, 1.62), (-60, 1.46), (-52, 1.40), (-49, 1.22)], [(-60, 1.46), (-62, 1.28), (-56, 1.14)], [(-69, 2.50), (-66, 2.36), (-58, 2.28), (-55, 2.10)],
              [(-96, 1.42), (-91, 1.26), (-95, 1.12)], [(44, 2.46), (36, 2.22), (40, 2.02), (30, 1.80), (22, 1.74)], [(36, 2.22), (22, 2.12), (12, 2.16)], [(30, 1.80), (33, 1.58), (26, 1.42)]],
    "right": [[(-61, 1.18), (-69, 1.04), (-60, 0.93), (-68, 0.80), (-62, 0.70)], [(-60, 0.93), (-46, 0.86), (-40, 0.76)]],
    "rear": [[(-44, 1.30), (-50, 1.15), (-42, 1.02), (-48, 0.88)]],
}
# The bites out of the dish: (azimuth around its middle, share of the radius that is left).
BITES = [[(157, 1), (158, 0.92), (163, 0.78), (170, 0.84), (177, 0.66), (184, 0.71), (191, 0.57), (199, 0.74), (205, 0.80), (210, 0.93), (211, 1)],
         [(283, 1), (284, 0.91), (288, 0.79), (293, 0.84), (299, 0.73), (305, 0.80), (309, 0.92), (310, 1)]]
SPLITS = [[(0.22, -2.02), (0.30, -1.82), (0.18, -1.66), (0.34, -1.50), (0.30, -1.38)], [(0.18, -1.66), (0.00, -1.62), (-0.14, -1.74), (-0.30, -1.68)], [(0.34, -1.50), (0.56, -1.54), (0.74, -1.42), (0.94, -1.48)],
          [(-1.02, -1.30), (-0.86, -1.44), (-0.70, -1.40), (-0.54, -1.62), (-0.44, -1.96)], [(-0.86, -1.44), (-0.92, -1.68), (-0.80, -1.86)]]  # in the dish: x, y
CRUMBS = [(-0.62, -2.42, 0.11, 20, "collar"), (-0.42, -2.50, 0.07, 70, "torn"), (1.46, 0.92, 0.12, 130, "collar"), (1.70, 1.10, 0.08, 40, "torn"), (-1.62, -1.62, 0.09, 80, "torn"), (0.60, -2.42, 0.08, 10, "dish")]
RING, RAYS = 0.79, 11.25  # joints of the dish: share of its radius, first azimuth of eight
GRILLE = -152  # azimuth around the middle of the dish, on the ring


def polar(radius, azimuth, z, cone="tower"):
    a, (x, y) = math.radians(azimuth), CONES[cone][0]
    return (x + radius * math.cos(a), y + radius * math.sin(a), z)


def wall(z, cone="tower"):
    """Radius of the wall of a cone."""
    (r0, z0), (r1, z1) = (CONE_BOTTOM, CONE_TOP) if cone == "tower" else (LITTLE_BOTTOM, LITTLE_TOP)
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def smooth(line, steps):
    """Points along a rounded line through the given ones (Catmull-Rom)."""
    import numpy as np

    p = [np.array(q, float) for q in line]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [p[-2]]


def profile_at(line, height):
    """Radius of a rising or falling line of (radius, height, ...) at a height."""
    for (r0, z0, *_), (r1, z1, *_) in zip(line, line[1:]):
        if min(z0, z1) <= height <= max(z0, z1) and z0 != z1:
            return r0 + (r1 - r0) * (height - z0) / (z1 - z0)
    return line[-1][0]


def skin(b, columns, parts, edge):
    """Closed ring of columns of points, all equally many, like Builder.lathe but every column may be broken off: its points beyond the
    break then lie on the break. columns: (azimuth, points, is it broken). edge: index of the point after which the broken face lies."""
    rows = []
    for _, points, _ in columns:
        row = []
        for p in points:
            same = next((v for v in row[-1:] if (v.co - type(v.co)(p)).length < 1e-5), None)
            row.append(same or b.bm.verts.new(p))
        rows.append(row)
    for j, (azimuth, _, broken) in enumerate(columns):
        i = (j + 1) % len(columns)
        narrow = broken != columns[i][2] and (columns[i][0] - azimuth) % 360 < 2.2
        for k, part in enumerate(parts):
            corners = list(dict.fromkeys((rows[j][k], rows[i][k], rows[i][k + 1], rows[j][k + 1])))
            if len(corners) > 2:
                gone = narrow and any(rows[c][q] is rows[c][edge] for c in (i, j) if columns[c][2] for q in (k, k + 1))
                b.face(corners, "torn" if gone or (k == edge and (broken or columns[i][2])) else part)
        if j == 0:
            for u, v in zip(rows[0], rows[0][1:]):
                if u is not v:
                    b._seam(u, v)
    # Seams along the broken edges and where one part meets the next; the curved collar is cut into flat bands, else its torn faces overlap
    # in the texture.
    for k in range(1, len(parts)):
        if parts[k] != parts[k - 1] or k in (edge, edge + 1) or parts[k] in ("collar", "inside"):
            for j in range(len(rows)):
                b._seam(rows[j][k], rows[(j + 1) % len(rows)][k])


def cone(b, name, damaged):
    (x, y), segs = CONES[name]
    shell = SHELLS[name]
    low = shell[-1][1]
    if not damaged:
        b.lathe((x, y, 0), [*shell, (0, low, "inside")], segs)
        return
    limits = [(min(a for a, _ in line), max(a for a, _ in line)) for line in BREAKS[name]]
    free = [a for a in (360 / segs * i - 180 for i in range(segs)) if not any(lo - 3 < a < hi + 3 for lo, hi in limits)]
    outer, inner = shell[:RIM + 1], shell[RIM + 1:]
    columns = []
    for a, top in sorted([*(pair for line in BREAKS[name] for pair in line), *((a, WHOLE) for a in free)]):
        line = [(r, z) if z <= top else (profile_at(outer, top), top) for r, z, _ in outer]
        line += [(r, z) if z <= top else (profile_at(inner, top), top) for r, z, _ in inner]
        columns.append((a, [polar(r, a, z, name) for r, z in line], top < WHOLE))
    skin(b, columns, [part for _, _, part in shell[:-1]], RIM)
    b.lathe((x, y, 0), [(shell[-1][0] + 0.05, low + 0.02, "inside"), (0, low + 0.02, "inside")], segs)  # reaches into the wall, whose corners differ


def pierce(b):
    """Cuts HOLE into the wall of the tower: the faces between -120 and -60 degrees are laid again around it, with a pit behind."""
    import bmesh

    def around(v):
        return math.degrees(math.atan2(v.co.y - CONES["tower"][0][1], v.co.x - CONES["tower"][0][0]))

    old = [f for f in b.bm.faces if f[b.part] == b.ids["tower"] and all(-120.1 < around(v) < -59.9 for v in f.verts) and min(v.co.z for v in f.verts) > 0.5]
    corners = {v for f in old for v in f.verts}
    low = sorted((v for v in corners if v.co.z < 1), key=around)
    high = sorted((v for v in corners if v.co.z > 1), key=around)
    at = [around(v) for v in low]
    mid, high_mid = -90, 1.70  # holed() asks for the outside at (0, 0)

    def frame(u, v, w):
        u, v = u + mid, v + high_mid
        i = max([k for k, a in enumerate(at[:-1]) if a <= u + 1e-3], default=0)
        (x0, y0, _), (x1, y1, _) = (polar(wall(v) + w, a, v) for a in at[i:i + 2])
        s = (u - at[i]) / (at[i + 1] - at[i])
        return (mix(x0, x1, s), mix(y0, y1, s), v)

    bmesh.ops.delete(b.bm, geom=old, context="FACES_ONLY")
    holed(b, frame, [(around(v) - mid, v.co.z - high_mid) for v in (*low, *high[::-1])], [(u - mid, v - high_mid) for u, v in HOLE], "tower", 0.1, deep=0.24)
    skin_ = {b.ids[n] for n in ("tower", "band", "foot")}
    near = {v for f in b.bm.faces if f[b.part] in skin_ for v in f.verts if math.hypot(v.co.x - CONES["tower"][0][0], v.co.y - CONES["tower"][0][1]) < 1.1 and -121 < around(v) < -59}
    bmesh.ops.remove_doubles(b.bm, verts=list(near), dist=0.002)


def sectors(b, azimuths=(-135, -45, 45)):
    """Cuts the texture of the round parts of the cones into quarters: long arches waste half of the picture."""
    round_ = {b.ids[n] for n in ("tower", "band", "collar", "inside", "foot")}
    for e in b.bm.edges:
        if not e.link_faces or e.link_faces[0][b.part] not in round_:
            continue
        p, q = (v.co for v in e.verts)
        x, y = min((at for at, _ in CONES.values()), key=lambda at: math.hypot(p.x - at[0], p.y - at[1]))
        if min(math.hypot(v.x - x, v.y - y) for v in (p, q)) > 0.1:
            a, c = (math.degrees(math.atan2(v.y - y, v.x - x)) for v in (p, q))
            e.seam |= any(abs(a - at) < 0.05 and abs(c - at) < 0.05 for at in azimuths)


def on_dish(share, azimuth, z):
    a = math.radians(azimuth)
    return (DISH[0] + HALF[0] * share * math.cos(a), DISH[1] + HALF[1] * share * math.sin(a), z)


def dish_z(share):
    """Height of the top of the dish."""
    line = [(s, z) for s, z, _ in PLATE[4:]]
    for (s0, z0), (s1, z1) in zip(line, line[1:]):
        if s1 <= share <= s0:
            return z0 + (z1 - z0) * (s0 - share) / (s0 - s1)
    return line[-1][1]


def dish(b, damaged):
    plate, drum = PLATE[2:], PLATE[:2]
    with b.at(loc=(*DISH, 0), scale=(*HALF, 1)):
        b.lathe((0, 0, 0), [*drum, (0.30, drum[1][1], "under")] if damaged else drum, 24)
        if not damaged:
            b.lathe((0, 0, 0), plate, 32)
    if not damaged:
        return
    given = {a: s for line in BITES for a, s in line}
    columns = []
    for a in sorted([*given, *(x for x in (11.25 * i for i in range(32)) if not any(line[0][0] - 3 < x < line[-1][0] + 3 for line in BITES))]):
        left = given.get(a, 1)
        line = []
        for i, (s, z, _) in enumerate(plate):
            if left == 1 or s <= left:
                line.append((s, z))
            else:
                line.append((left, dish_z(left) - (0.11 if i < 2 else 0)))
        columns.append((a, [on_dish(s, a, z) for s, z in line], left < 1))
    skin(b, columns, [part for _, _, part in plate[:-1]], 1)
    # Two girders of the dish stick out of the break at the left; the slabs that fell off lie below both breaks.
    for a, long, turned in ((168, 0.92, -4), (195, 0.88, 6)):
        b.beam(on_dish(0.45, a, 0.50), on_dish(long, a + turned, 0.44), 0.11, 0.09, "torn")
    slab(b, [(-0.30, -0.20), (0.02, -0.27), (0.27, -0.12), (0.21, 0.16), (-0.03, 0.10), (-0.17, 0.24)], 0.10, (-1.50, -0.98, 0.20), (14, -24, 25), "dish")
    slab(b, [(-0.18, -0.12), (0.12, -0.16), (0.19, 0.06), (0.01, 0.17), (-0.15, 0.08)], 0.09, (0.13, -2.40, 0.12), (24, 10, 15), "dish")


def slab(b, outline, thick, at, rot, part, sides="torn"):
    """A piece that has broken off: pale faces, torn sides."""
    with b.at(loc=at, rot=rot):
        with solid(b):
            b.loft([[(x, y, z) for x, y in outline] for z in (-thick / 2, thick / 2)], sides, top=part)


def blade(b, outline, azimuth):
    """Upright plate in a plane through the axis of the tower; outline: (radius, height)."""
    a, (x, y) = math.radians(azimuth), CONES["tower"][0]
    side = (-math.sin(a) * FIN / 2, math.cos(a) * FIN / 2)
    rings = [[b.bm.verts.new((x + r * math.cos(a) + side[0] * s, y + r * math.sin(a) + side[1] * s, z)) for r, z in outline] for s in (-1, 1)]
    n = len(outline)
    with solid(b):
        for ring in rings:
            b.face(ring, "fin")
        for i in range(n):
            j = (i + 1) % n
            b.face((rings[0][i], rings[0][j], rings[1][j], rings[1][i]), "fin")
            b._seam(rings[0][i], rings[1][i])
            for ring in rings:
                b._seam(ring[i], ring[j])


def pipes(b, damaged):
    import numpy as np

    b.bone = "pipe"
    b.tube(smooth(PIPE, 3), 0.115, 14, "pipe")  # 14 sides: with 12 the edges count as sharp
    b.lathe((*PIPE[0][:2], 0.60), [(0.19, 0.0, "sleeve"), (0.17, 0.05, "sleeve"), (0.11, 0.06, "sleeve")], 14)
    along = lambda y: np.array((1.14 + (y + 0.45) * 0.127, y, 1.0 + (y + 0.45) * 0.025))  # noqa: E731
    b.tube([along(-0.44), along(-0.02)], 0.155, 14, "sleeve", cap=True)
    b.tube([along(0.18), along(0.405)], 0.150, 14, "sleeve", cap=True)
    b.tube([PIPE[-2], mix(np.array(PIPE[-2]), np.array(PIPE[-1]), 0.8)], 0.165, 14, "pipe", cap=True)  # socket in the wall of the right cone
    b.bone = "hose"
    b.tube(smooth(HOSE, 4), HOSE_R, 14, "hose")
    b.bone = "box"
    b.box(BOX, (0.34, 0.36, 0.41), "box", yaw=-45, taper=0.02)
    b.bone = "feed"
    b.tube(smooth([polar(0.86, -72, 0.95), polar(1.04, -72, 0.95), polar(1.14, -72, 0.84), polar(1.16, -72, 0.58)], 2), 0.065, 8, "box")
    b.bone = "conduits"
    # Two pipes that run down the wall of the tower into the dish, and one that stands off it.
    for azimuth, z in ((-116, 1.95), (-55, 1.62)):
        b.tube([polar(wall(z + 0.06) - 0.06, azimuth, z + 0.06), polar(wall(z) + 0.035, azimuth, z), polar(wall(0.60) + 0.035, azimuth, 0.56)], 0.042, 6, "conduit")
    b.bone = "stay"
    foot = [polar(1.10, 55, 0.92), polar(1.12, 55, 0.50)]
    if damaged:
        b.tube([polar(0.985, 55, 1.36), *foot], 0.042, 6, "conduit", cap=True)
    else:
        b.tube([polar(0.60, 55, 2.28), polar(0.745, 55, 2.28), *foot], 0.042, 6, "conduit")
    # Between the small cones: a short strut that lies level in the picture, and below it a black pipe that turns into the ground.
    b.bone = "link"
    b.tube(STRUT, 0.075, 10, "conduit")
    b.bone = "bracket"
    x, y = BRACKET
    b.tube([(0.78, 1.47, 0.95), (x + 0.10, y + 0.04, 0.92), (x + 0.02, y + 0.01, 0.89), (x, y, 0.80), (x, y, 0.02)], 0.070, 8, "box")
    b.bone = "thin"
    for azimuth, z in THIN:
        line = [(z + 0.035, -0.05), (z + 0.03, 0.035), (z - 0.03, 0.055), (0.47, 0.050), (0.36, 0.010)]
        if damaged and azimuth == THIN[0][0]:
            line = [(0.72, 0.075), *line[-2:]]  # torn off below the break
        b.tube([polar(wall(h, "right") + off, azimuth, h, "right") for h, off in line], 0.029, 6, "conduit", cap=damaged)


def shape(b, variant):
    damaged = variant == "damaged"
    for name in CONES:
        b.bone = name
        cone(b, name, damaged)
    sectors(b)
    b.bone = "yard"
    with b.at(loc=(*YARD, 0), scale=(*YARD_HALF, 1)):
        b.lathe((0, 0, 0), [(1.0, 0.0, "dish"), (1.0, 0.06, "dish"), (0.965, 0.09, "dish"), (0.0, 0.10, "dish")], 32)
    b.bone = "dish"
    dish(b, damaged)
    b.bone = "housings"
    for (x, y), yaw, size in HOUSINGS:
        b.box((x, y, size[2] / 2), size, "housing", yaw=yaw, taper=0.05)
    for name, (azimuth, height, at, tip) in FINS.items():
        b.bone = "fin " + name
        line = lambda r: (r, TOE + (tip - r) * (height - TOE) / (tip - at))  # noqa: E731, B023
        top = [line(1.45), (0.80, line(0.80)[1] + 0.10)] if name == "front" else [line(0.80)]  # what stands on the dish is higher there
        blade(b, [(0.80, 0.0), (tip, 0.0), (tip, TOE), *top], azimuth)
    pipes(b, damaged)
    if damaged:
        b.bone = "dish"
        for x, y, size, turned, part in CRUMBS:
            outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
            slab(b, [(size * u, size * v) for u, v in outline], 0.05, (x, y, 0.035 + 0.08 * (y > 0)), (7, -9, turned), part)
        b.bone = "tower"
        pierce(b)  # last: it deletes faces, and Builder.at() counts on their order
        prune(b, ("pipe", "hose"))  # with holes their sides overlap in the texture


# --- Paint ---

def stack_steel(t, sel, across, down, tone=0.0, ochre=1.0, seed=0):
    """Tall Nod chimney, whole and without seams: matt dark steel with ochre streaks and burnt lanes that have clear ragged borders, as in the
    sprite. across: metres round the form, the same from top to bottom, so that the marks run to one point; down: metres downwards. Before finish();
    matt() after it. In the game, with the shade of the side away from the sun: L 14 / 32 / 38 (10th, 50th, 90th percentile), an ochre fifth of C 13."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    def field(fx, fy, octaves, k):
        return noise(np.stack([across * fx, down * fy, across * 0 + 1.3 * k], 1).astype(np.float32), 1.0, octaves, 400 + seed + k)

    m.coat(t, sel, "nod_main", tone, seed)
    m.retint(t, sel, to=(272, 1.2))  # the sun adds the yellow
    rag = 0.10 * (field(34, 11, 3, 1) - 0.5)  # tears every border up in the same way
    # Wide burnt lanes, then narrow runs of soot and of bare, rubbed steel between them.
    m.darken(t, sel, 6.5 * step(0.560, 0.585, field(4.2, 0.55, 3, 2) + rag) - 4.5 * step(0.425, 0.400, field(4.2, 0.55, 3, 2) + rag))
    m.darken(t, sel, 7 * step(0.600, 0.625, field(13, 1.5, 3, 3) + rag) - 6 * step(0.665, 0.690, field(17, 2.2, 3, 4) + rag))
    # Ochre: short streaks in crowds, thin in between.
    crowd = step(0.40, 0.62, field(1.9, 1.3, 2, 5))
    streak = step(0.600, 0.628, field(20, 3.4, 4, 6) + rag + 0.075 * crowd - 0.053)
    spot = step(0.660, 0.690, field(34, 24, 3, 7) + 0.05 * crowd)
    m.smudge(t, sel, "stain", ochre * np.maximum(0.46 * streak, 0.40 * spot) * (0.75 + 0.5 * (field(40, 20, 2, 8) - 0.5)))


def matt(t, sel, rough=0.84, metal=0.5):
    """Takes the mirrored sky off dark paint. Paint of L 25 gives back 4 % of the light, and as much again comes from the sky on its gloss, three
    times as much where the form turns away: a grey veil. Half metal mirrors in the colour of the paint instead, and roughness keeps the edges
    dark. After finish()."""
    import numpy as np
    from paint_lib import noise

    t.rough[sel] = np.clip(rough + 0.12 * (noise(t.p[sel], 4.0, 3, 421) - 0.5), 0.6, 0.95)
    t.metal[sel] = metal


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import around, fractures, noise, step, turn
    from scipy.spatial import cKDTree

    damaged = variant == "damaged"
    x, y, z = t.p.T
    # Azimuth, distance and height as seen from the cone that a place belongs to.
    polars = {n: around(t.p, *at)[:2] for n, (at, _) in CONES.items()}
    nearest = {n: polars[n][1] / SHELLS[n][1][0] for n in CONES}
    own = {n: nearest[n] == np.min(list(nearest.values()), axis=0) for n in CONES}
    azimuth, radius = (np.select(list(own.values()), [polars[n][k] for n in CONES]) for k in (0, 1))
    big, axis = own["tower"], polars["tower"][1]
    yard = t["dish"] & (np.hypot((x - YARD[0]) / YARD_HALF[0], (y - YARD[1]) / YARD_HALF[1]) < 1.01) & (z < 0.105)
    share = np.hypot((x - DISH[0]) / HALF[0], (y - DISH[1]) / HALF[1])
    unround(t)
    groove = np.select(list(own.values()), [np.abs(z - GROOVES[n]) for n in CONES])
    t.edge[t["collar"] & (groove < 0.05)] = 0  # no bites in the groove of the collars
    # The buildup shows these before the parts stand there whose shade is baked into them; thin tubes would get one black half.
    for names, least in (("tower foot conduit", 0.85), ("dish", 0.6), ("housing", 0.8), ("sleeve", 0.62)):
        t.ao[t[names]] = np.maximum(t.ao[t[names]], least)
    t.ao[yard] = np.maximum(t.ao[yard], 0.75)

    for i, n in enumerate(CONES):
        s = t["tower"] & own[n]
        u, v = np.radians(azimuth[s]) * (0.80 if n == "tower" else 0.46) + 7 * i, z[s]  # the same width from top to bottom: streaks run to one point
        stack_steel(t, s, u, -v, TONE)  # one skin: the player wants no joints here
        off = np.min([np.abs(turn(azimuth[s], a)) for a in SLOTS[n]], axis=0) * np.radians(1) * radius[s]
        low, high = SLOT_ENDS[n]
        ragged = off + 0.09 * (noise(np.stack([u, 0.3 * v, u * 0], 1).astype(np.float32), 11, 3, 216) - 0.4)
        m.darken(t, s, 4 * step(0.12, 0.0, ragged) * step(low - 0.7, low, v) * (v < low))  # soot below the slots, soft
    s = t["tower"]
    m.darken(t, t["tower"] & own["rear"], -5)
    m.darken(t, s, 5.5 * step(-22, 10, azimuth[s]) * step(150, 110, azimuth[s]))  # the side that the sprite has in the shade
    # The sprite is evenly light from the left edge to there; the sun of the game alone makes the left side too light and the middle too dark.
    m.darken(t, s, 5 * step(-58, -92, azimuth[s]) * step(-175, -150, azimuth[s]) - 5.5 * step(-66, -42, azimuth[s]) * step(2, -20, azimuth[s]))

    s = t["foot"]
    nod_steel(t, s, "nod_panel", -4)
    m.darken(t, s & own["right"], -6)  # the ring of the right small one is paler
    # The part of the big one that looks out between dish and hose is darker, with a soft border: in the buildup the ring is seen whole.
    s = s & big
    rag = 16 * (noise(t.p[s], 3.0, 4, 215) - 0.5)
    m.darken(t, s, 22 * step(-52, -18, azimuth[s] + rag) * step(72, 38, azimuth[s] + rag))
    for n in CONES:
        s = t["inside"] & own[n]
        nod_flue(t, s, SHELLS[n][RIM][1] - z[s])
        m.darken(t, s, -7 if n == "rear" else -3)

    s = t["dish"] & ~yard
    turned = np.degrees(np.arctan2((y - DISH[1]) / HALF[1], (x - DISH[0]) / HALF[0]))
    reach = np.hypot(x - DISH[0], y - DISH[1]) / np.maximum(share, 0.05)  # metres to the rim, this way
    ray = np.abs((turned[s] + RAYS + 22.5) % 45 - 22.5) * np.radians(1) * share[s] * reach[s]
    lines = np.minimum(np.where(share[s] < 0.96, ray, 9), np.abs(share[s] - RING) * reach[s])
    nod_slab(t, s, (1 - share[s]) * reach[s], axis[s] - 1.0, lines)
    top = s & (t.n[:, 2] > 0.7) & (share < 1.01)
    bolts = step(0.016, 0.008, np.hypot((share[top] - 0.92) * reach[top], ((turned[top] / 7.5) % 1 - 0.5) * 7.5 * np.radians(1) * 0.92 * reach[top]))
    m.darken(t, top, 9 * bolts)
    gx, gy, _ = on_dish(RING, GRILLE, 0)
    a = math.atan2(gy - DISH[1], gx - DISH[0])
    nod_grille(t, top, (x[top] - gx) * math.cos(a) + (y[top] - gy) * math.sin(a), (y[top] - gy) * math.cos(a) - (x[top] - gx) * math.sin(a))
    out = np.hypot((x[yard] - YARD[0]) / YARD_HALF[0], (y[yard] - YARD[1]) / YARD_HALF[1])
    nod_slab(t, yard, (1 - out) * np.hypot(x[yard] - YARD[0], y[yard] - YARD[1]) / np.maximum(out, 0.05), np.full(len(out), 9.0))  # lies open for a while: no prints of the cones

    nod_casing(t, t["housing"], z[t["housing"]], 0.09, 0.25)
    (cx, cy), yaw, _ = HOUSINGS[0]
    a = math.radians(yaw + 90)
    side = t["housing"] & (np.hypot(x - cx, y - cy) < 0.6) & (t.n[:, 0] * math.cos(a) + t.n[:, 1] * math.sin(a) > 0.7)
    m.darken(t, side, 12)  # its narrow right side stays in the shade: that gives it depth
    t.ao[side] *= 0.6
    box = t["box"] & (np.hypot(x - BOX[0], y - BOX[1]) < 0.4)
    nod_steel(t, t["box"] & ~box)
    nod_steel(t, box, "nod_dark", -12, 0.8)
    nod_bare(t, t["pipe"], rust=0.5, name="pipe")
    nod_bare(t, t["sleeve"], 0.95, rust=0.5)
    nod_steel(t, t["conduit"], "nod_panel", 4, 0.8)
    s = t["conduit"] & (z > 0.80) & (x > -0.2) & (x < 0.95) & (y > 1.68)  # the strut: light in the middle, dark along both edges
    m.darken(t, s, 32 * step(0.30, 0.75, np.abs(t.n[s] @ np.array((-0.354, 0.354, 0.866)))) + 12)
    s = t["hose"]
    path = np.array(smooth(HOSE, 60))
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    nod_hose(t, s, way[cKDTree(path).query(t.p[s], workers=8)[1]])
    s = t["torn"]
    m.coat(t, s, "gap", 2)
    m.smudge(t, s, "rust", 0.35 * step(0.54, 0.66, noise(t.p[s], 6, 4, 9)))

    m.chips(t, t["tower foot"], size=0.8)
    m.finish(t, ~t["dish torn fin collar housing pipe sleeve hose"])
    matt(t, t["tower"])
    matt(t, t["foot inside"], metal=0.35)
    s = t["fin"]
    top = np.interp(share[s], [k for k, _, _ in PLATE[:3:-1]], [h for _, h, _ in PLATE[:3:-1]])
    nod_team(t, s, bites=0.45, low=np.where((share[s] < 1) & (z[s] > 0.48), z[s] - top, z[s]))
    cx, cy = CONES["tower"][0]
    small = np.abs(x - cx) < 0.35, (np.abs(x - cx + y - cy) < 0.2) & (x > cx)  # what stands on the dish of the left and of the front blade
    s = s & (share < 1) & (z > 0.48) & (y < DISH[1]) & (small[0] | small[1])  # so small that a few chips would leave nothing
    nod_team(t, s, bites=-1.0, seed=6)
    nod_team(t, t["collar"], 50, 0.3, seed=3)  # upright and dimmed by its own light
    # What is black stays black: after finish(), which lifts everything a little.
    for n in CONES:
        s = t["tower"] & own[n]
        off = np.min([np.abs(turn(azimuth[s], a)) for a in SLOTS[n]], axis=0) * np.radians(1) * radius[s]
        low, high = SLOT_ENDS[n]
        nod_slot(t, s, off, np.minimum(z[s] - low, high - z[s]), 0.048 if n == "tower" else 0.030)
    nod_black(t, t["band"])
    # The box has form: a soft worn light on its upper and its left edge, in places.
    across, below = (x[box] - BOX[0] + y[box] - BOX[1]) * math.sqrt(0.5) + 0.18, 0.41 - z[box]
    worn = np.maximum(step(0.07, 0.0, below), 0.8 * step(0.05, 0.0, across)) * step(0.36, 0.58, noise(t.p[box], 9, 3, 218))
    m.darken(t, box, 8 * (t.n[box, 2] > 0.7) - 7 * worn)
    t.ao[box & (t.n[:, 2] > 0.7)] *= 0.6  # else the sky makes the top twice as light as the front
    bent = t["box"] & ~box
    nod_black(t, bent, 0.6)
    m.smudge(t, bent, "rust", 0.25 * step(0.52, 0.64, noise(t.p[bent], 8, 4, 219)))
    m.retint(t, box, to=(275, 2.5))  # the ground in front lends it a brown cast
    nod_black(t, t["under"], 0.45)  # not quite black, so that the box stands out from it
    nod_black(t, t["torn"] & (z > 0.6), 0.8)
    for n, wide in (("tower", 1.0), ("right", 0.6), ("rear", 0.6)):
        s = t["collar"] & own[n] & (radius > SHELLS[n][13][0] - 0.03) & (z > 0.3)
        nod_black(t, s, step(0.030 * wide, 0.012 * wide, groove[s]))
    paint_lamps(t, azimuth, z, big)
    if not damaged:
        return
    for n in CONES:
        s = t["inside"] & own[n]
        rim, low = SHELLS[n][RIM][1], SHELLS[n][-1][1]
        nod_black(t, s, step(mix(rim, low, 0.40), mix(rim, low, 0.86), z[s]))  # what is seen through the tear
    whole = t["tower band collar inside foot dish fin conduit"]
    loose = (z < 0.16) & ~yard  # pieces that lie about scorch nothing
    d, _ = cKDTree(t.p[t["torn"] & ~loose][::5]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * np.where(big[whole], 1.4, 2.0) + 0.045)  # + 0.045: without the line of bare steel round the break
    near = np.zeros(len(z), np.float32)
    near[whole] = step(0.60, 0.15, np.minimum(d, 9))
    mask = (fractures(t.p * 0.8) * step(0.42, 0.60, near + 0.42 * (noise(t.p, 1.6, 2, 32) - 0.25)) * t["dish collar foot"]).astype(np.float32)
    for n in CONES:
        s = t["tower band collar"] & own[n]
        k = 0.8 if n == "tower" else 0.46
        rough = 0.035 * (noise(t.p[s], 11, 3, 35) - 0.5)
        q = np.stack([np.radians(azimuth[s]) * k + rough, z[s] + rough], 1)
        mask[s] = np.maximum(mask[s], crack_lines(q, [[(math.radians(a) * k, h) for a, h in line] for line in CRACKS[n]], 0.030 if n == "tower" else 0.024))
    s = t["dish"] & ~yard & (t.n[:, 2] > 0.5)
    rough = 0.05 * np.stack([noise(t.p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask[s] = np.maximum(mask[s], crack_lines(t.p[s][:, :2] + rough, SPLITS, 0.030))
    s = t["housing"] & (np.hypot(x - cx, y - cy) < 0.6)  # thin cracks in the front one
    u = (x[s] - cx + y[s] - cy) * math.sqrt(0.5) + 0.04 * (noise(t.p[s], 16, 3, 38) - 0.5)
    lines = [[(-0.22, 0.44), (-0.15, 0.29), (-0.17, 0.17), (-0.08, 0.03)], [(-0.15, 0.29), (-0.05, 0.22)], [(0.14, 0.44), (0.08, 0.33), (0.13, 0.20)]]
    mask[s] = crack_lines(np.stack([u, z[s]], 1), lines, 0.020)
    m.cracks(t, slice(None), mask)


def paint_lamps(t, azimuth, z, big):
    """Dark glass at rest; lights() shows the row that runs."""
    import materials as m
    import numpy as np
    from paint_lib import turn

    for row in ROWS:
        for at in COLUMNS:
            off, up = np.abs(turn(azimuth, at)) * np.radians(1) * wall(row), np.abs(z - row)
            s = t["tower"] & big & (off < 0.033) & (up < 0.023)
            t.col[s], t.rough[s], t.metal[s], t.ao[s] = m.P["machinery"], 0.35, 0, 0.8


def lights(b, damaged):
    """Strips in front of the lamps, and shells that darken the three collars once per cycle; they fade out beside the breaks."""
    slope = math.atan2(CONE_BOTTOM[0] - CONE_TOP[0], CONE_TOP[1] - CONE_BOTTOM[1])
    for i, row in enumerate(ROWS):
        for c, at in enumerate(COLUMNS):
            if damaged and (i, c) in DEAD:
                continue
            a = math.radians(at)
            b.glow(polar(wall(row), at, row), (math.cos(a) * math.cos(slope), math.sin(a) * math.cos(slope), math.sin(slope)), 0.17, 0.095, i)
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    for name, ((x, y), segs) in CONES.items():
        first = len(b.bm.faces)
        b.lathe((x, y, 0), [(r + 0.010, h + (0.008 if k > 11 else 0), "light") for k, (r, h, _) in enumerate(SHELLS[name]) if 6 <= k <= 14], 2 * segs if damaged else segs)
        b.bm.faces.ensure_lookup_table()

        def dims(vert):
            at = math.degrees(math.atan2(vert.co.y - y, vert.co.x - x))  # noqa: B023
            return 0.0 if damaged and any(line[0][0] - 4 < at < line[-1][0] + 4 for line in BREAKS[name]) else 1.0  # noqa: B023

        gone = []
        for f in b.bm.faces[first:]:
            some = [dims(loop.vert) for loop in f.loops]
            for loop, k in zip(f.loops, some):
                loop[uv].uv = (2 + 0.35 * k, 0.5)  # at full strength the red would sink into the black
            if not any(some):
                gone.append(f)
        for f in gone:
            b.bm.faces.remove(f)


def buildup():
    """19 frames of the original: the tower rises, while its pipes turn round it; the flat dish spreads behind it, the right cone rises
    there and the rear one slides out of it; the blades come out of their slots, slide down and fold out; the high dish grows out from
    under the tower and lifts; then thin pipes, housings, pipe and hose."""
    import numpy as np
    from mathutils import Vector

    axis = (*CONES["tower"][0], 0)

    def up(f):  # the same step in every frame, the collar is there in the first
        return (0, 0, -2.44 * max(0.0, 1 - (f - 1) / 4)), 0, (1, 1, 1)

    def turning(f):
        loc, _, scale = up(f)
        return loc, math.radians(100 * (1 - ramp(f, 1.0, 10.0, "smooth"))), scale

    def dish_pose(f):
        s = mix(0.45, 1, ramp(f, 6.6, 9.0))
        return (0, 0, -0.46 * (1 - ramp(f, 8.6, 10.4, "smooth")) - 30.0 * (f < 6.6)), 0, (s, s, 1)

    def yard(f):
        s = mix(0.30, 1, ramp(f, 1.0, 2.2))
        return (0, 0, -0.12 * (1 - ramp(f, 1.0, 1.4))), 0, (s, s, 1)

    def slides(f):  # stands inside the right cone until it comes out of it
        way = CONES["right"][0][0] - CONES["rear"][0][0]
        return (way * (1 - ramp(f, 6.9, 10.0)), 0, -30.0 * (f < 6.95)), 0, (1, 1, 1)

    def thin(f):  # come round the cone from behind
        return (0, 0, -30.0 * (f < 10.6)), math.radians(105 * (1 - ramp(f, 10.6, 14.5, "smooth"))), (1, 1, 1)

    def fin(name):
        a, height, at, tip = math.radians(FINS[name][0]), *FINS[name][1:]
        slope, (start, lift) = math.atan2(height - TOE, tip - at), FIN_START[name]

        def pose(f):
            """Read off the frames of the original, in frames since the tip shows."""
            keys = (-0.7, 0, 1, 2, 3)
            angle, inside, high = (float(np.interp(f - start, keys, row)) for row in ((95, 87, 51, 19, 0), (1.75, 1.25, 0.45, 0, 0), (1.05, 1.0, 0.62, 0.30, 0)))
            along = math.radians(angle) - slope
            back, low = inside * math.cos(along), inside * math.sin(along)
            return (-back * math.cos(a), -back * math.sin(a), high * lift - low - 30.0 * (f < start - 0.7)), -math.radians(angle), (1, 1, 1)

        return Bone(polar(at, FINS[name][0], height), pose, Vector((-math.sin(a), math.cos(a), 0)))

    ground = (0, 0, 0)
    out = {
        "tower": Bone(axis, up), "conduits": Bone(axis, turning, "Z"), "stay": Bone(axis, turning, "Z"), "dish": Bone(axis, dish_pose), "yard": Bone((*YARD, 0), yard),
        "right": Bone(ground, late(1.62, 3.2, 7.6)), "rear": Bone(ground, slides), "thin": Bone((*CONES["right"][0], 0), thin, "Z"), "bracket": Bone(ground, late(0.85, 11.0, 13.6)),
        "link": Bone(ground, late(1.50, 12.0, 14.0)), "housings": Bone(ground, late(0.50, 12.3, 14.2)), "box": Bone(ground, late(0.45, 12.6, 14.2)),
        "feed": Bone(ground, late(0.45, 15.4, 17.0)), "pipe": Bone(ground, late(1.20, 12.6, 16.2)), "hose": Bone(ground, late(1.15, 14.6, 18.0)),
    }
    for name in FINS:
        out["fin " + name] = fin(name)
    return 19, out
