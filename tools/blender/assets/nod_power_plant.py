"""Nod Power Plant (NAPOWR), 2x2 cells, after the original sprite; there is no render of it by Westwood.

A dark cone, open at the top, under a double collar in the owner's colour. Five blades in the same colour slide down its slots and grip
the ground through a concrete dish that is pushed out from under the cone. On the right a pipe with an open mouth and a ribbed hose.
Measured on the sprite: px = 72 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z. An azimuth of -45 degrees looks at the player.

The first Nod building painted by TEXTURING.md; its materials are in materials_nod.py for all of Nod. The older scripts nod_power_plant*.py
one folder up are still used by nod_advanced_power_plant.py."""
import math

from buildup_poses import Bone, late, mix, ramp
from kit import prune, solid
from materials_nod import (
    crack_lines, nod_bare, nod_black, nod_casing, nod_flue, nod_grille, nod_hose, nod_slab, nod_slot, nod_steel, nod_team, unround,
)

NAME = "nod_power_plant"
FOLDER, ART = "structures/nod", "structures/nod/nod_power_plant_art.tres"
SIZE = {"": 1536, "damaged": 1536}  # 140 texels per metre
VARIANTS = ("", "damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 30.0
PARTS = ["tower", "band", "collar", "inside", "foot", "dish", "under", "fin", "housing", "box", "pipe", "sleeve", "mouth", "hose", "conduit", "torn"]
TONE = -1.0  # L of the chimney's paint
CHASE = {"seconds": 2.4, "steps": 9, "warm": (0.6, 0.6, 0.65), "pale": (0.8, 0.8, 0.86), "flare": (0.65, 0.65, 0.75), "deep": (0.45, 0.45, 0.52)}

TOWER = (0.0, 0.58)
CONE_BOTTOM, CONE_TOP = (1.005, 0.60), (0.655, 2.32)  # radius, height
# From the ground up, over the rim and down inside: (radius, height, part of the band that starts here).
SHELL = [(1.02, 0.0, "foot"), (1.16, 0.13, "foot"), (1.16, 0.40, "foot"), (1.06, 0.53, "foot"), (*CONE_BOTTOM, "tower"), (*CONE_TOP, "band"), (0.660, 2.470, "collar"),
         (0.715, 2.500, "collar"), (0.725, 2.565, "collar"), (0.676, 2.607, "collar"), (0.676, 2.633, "collar"), (0.720, 2.663, "collar"), (0.712, 2.700, "collar"),
         (0.635, 2.762, "collar"), (0.565, 2.762, "inside"), (0.555, 2.68, "inside"), (0.590, 1.90, "inside")]
RIM = 13  # the highest point of it
GROOVE = 2.620  # height of the black line between the two rings of the collar
SEGS = 24
# The dish: an ellipse. (share of its radius, height, part)
DISH, HALF = (-0.06, -0.12), (1.60, 1.22)
PLATE = [(0.76, 0.0, "under"), (0.76, 0.44, "under"), (0.955, 0.425, "dish"), (1.0, 0.445, "dish"), (1.0, 0.515, "dish"), (0.965, 0.545, "dish"), (0.72, 0.60, "dish"), (0.45, 0.65, "dish"), (0.20, 0.66, "dish")]
# Blades: azimuth, height at the axis side, there, distance of the tip from the axis of the tower.
FINS = {"left": (-90, 0.97, 0.83, 2.63), "front": (-45, 0.81, 0.87, 2.27), "right": (41, 0.70, 0.93, 2.02), "far left": (-140, 0.86, 0.94, 2.31), "back": (135, 0.90, 0.94, 1.98)}
FIN, TOE = 0.13, 0.06  # thickness, height of the blunt tip
# In the buildup a blade comes out of the upper end of its slot, tip up, and swings out while it slides down: the frame in which its tip
# shows, and how much higher than its place that is. Three frames later it is down.
FIN_START = {"far left": (5, 0.70), "left": (7, 1.0), "front": (9, 0.95), "back": (10, 0.0), "right": (11, 0.95)}
# The player prefers the pipe, the hose, the housings and the concrete of the first model: form and colours are taken from there.
PIPE = [(1.02, 0.02, 0.58), (1.05, 0.10, 0.82), (1.10, 0.28, 0.96), (1.14, 0.55, 1.0)]
PIPE_END = (1.225, 1.22, 1.017)  # inside the open mouth
HOSE = [(1.28, 0.80, 0.98), (1.52, 0.80, 0.98), (1.69, 0.74, 0.84), (1.77, 0.62, 0.60), (1.79, 0.40, 0.36), (1.76, 0.17, 0.20), (1.67, -0.06, 0.16), (1.45, -0.24, 0.17)]
HOSE_R = 0.125
BOX = (1.40, -0.30, 0.205)  # stands clear of the front blade, seen by the player
HOUSINGS = [((0.66, -0.88), -56, (0.42, 0.74, 0.43)), ((-0.70, -0.89), -112, (0.40, 0.56, 0.43))]
# Lamps that climb the cone: heights of the rows, azimuths of the columns; the last two columns are at the back.
ROWS, COLUMNS = (1.19, 1.71, 2.13), (-90, -13, 38, 108, 165)
SLOTS = (-140, -90, -45, -13, 38, 75, 108, 135, 165)  # azimuths of the slots at the top of the cone, where the blades came out
DEAD = {(1, 0), (0, 2), (1, 2), (2, 2), (0, 4), (1, 4), (2, 4)}  # (row, column), as in the original

# --- Damaged: the rim of the cone is broken along (azimuth, height of what still stands) ---
WHOLE = 9.0
BREAK = [(-51, WHOLE), (-50.5, 2.60), (-48, 2.50), (-46, 2.55), (-45, 2.68), (-44.5, WHOLE),
         (-29, WHOLE), (-28.5, 2.44), (-25, 2.36), (-23.5, 2.12), (-20.5, 2.08), (-18, 1.96), (-16, 2.10), (-14.5, 2.24), (-10.5, 2.33), (-8, 2.56), (-7.5, WHOLE),
         (68, WHOLE), (68.6, 2.64), (76, 2.46), (81, 2.58), (88, 2.36), (94, 2.44), (103, 2.38), (109, 2.60), (114, 2.52), (114.6, WHOLE)]
CRACKS = [[(-18, 1.98), (-24, 1.72), (-17, 1.50), (-26, 1.32), (-21, 1.16)], [(-17, 1.50), (-8, 1.42), (-6, 1.28)], [(-48, 2.52), (-45, 2.30), (-51, 2.12), (-47, 1.96)], [(-51, 2.12), (-60, 2.03), (-63, 1.90)],
          [(-23.5, 2.12), (-33, 2.05), (-36, 1.92)], [(-14.5, 2.24), (-4, 2.16), (2, 2.02), (0, 1.90)]]
# The bite out of the dish: (azimuth around its middle, share of the radius that is left).
BITE = [(162, 1), (163, 0.90), (169, 0.76), (177, 0.82), (184, 0.64), (191, 0.69), (199, 0.56), (207, 0.72), (215, 0.62), (223, 0.80), (230, 0.73), (238, 0.92), (239, 1)]
SPLITS = [[(1.18, -0.62), (0.95, -0.78), (0.79, -0.60), (0.62, -0.72), (0.44, -0.56), (0.30, -0.62)], [(0.62, -0.72), (0.54, -0.95), (0.66, -1.16)], [(0.95, -0.78), (0.98, -0.98)],
          [(-1.02, -0.38), (-0.80, -0.54), (-0.62, -0.48), (-0.44, -0.72), (-0.22, -0.70)], [(-0.80, -0.54), (-0.84, -0.80), (-0.66, -0.98)], [(-0.44, -0.72), (-0.34, -0.98)]]  # in the dish: x, y
HOUSING_CRACKS = [[(0.24, 0.42), (0.35, 0.31), (0.31, 0.22), (0.42, 0.12), (0.39, 0.02)], [(0.35, 0.31), (0.48, 0.27), (0.54, 0.16), (0.63, 0.12)], [(0.10, 0.42), (0.04, 0.29), (0.13, 0.18), (0.07, 0.06)]]  # in the left one
CUT = {"left": 2.16, "front": 1.88, "far left": 1.42}  # where the blades have snapped
CRUMBS = [(-1.70, -0.84, 0.17, 20), (-1.77, -0.52, 0.11, 70), (-1.48, -1.02, 0.10, 130)]  # what is left of the far left one: x, y, size, turned
RING, RAYS = 0.79, 11.25  # joints of the dish: share of its radius, first azimuth of eight
GRILLE = -152  # azimuth around the middle of the dish, on the ring


def polar(radius, azimuth, z, center=TOWER):
    a = math.radians(azimuth)
    return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)


def cone(z):
    (r0, z0), (r1, z1) = CONE_BOTTOM, CONE_TOP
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


def broken_tower(b):
    given = dict(BREAK)
    limits = sorted(BREAK)
    free = [360 / SEGS * i - 180 for i in range(SEGS)]
    free = [a for a in free if not any(lo[0] - 3 < a < hi[0] + 3 for lo, hi in ((limits[0], limits[5]), (limits[6], limits[16]), (limits[17], limits[26])))]
    outer, inner = SHELL[:RIM + 1], SHELL[RIM + 1:]
    columns = []
    for a in sorted([*given, *free]):
        top = given.get(a, WHOLE)
        line = [(r, z) if z <= top else (profile_at(outer, top), top) for r, z, _ in outer]
        line += [(r, z) if z <= top else (profile_at(inner, top), top) for r, z, _ in inner]
        columns.append((a, [polar(r, a, z) for r, z in line], top < WHOLE))
    skin(b, columns, [part for _, _, part in SHELL[:-1]], RIM)
    b.lathe((*TOWER, 0), [(0.66, 1.93, "inside"), (0, 1.93, "inside")], SEGS)  # reaches into the wall, whose corners differ


def sectors(b, azimuths=(-135, -45, 45)):
    """Cuts the texture of the round parts of the cone into quarters, along its slots: long arches waste half of the picture."""
    round_ = {b.ids[n] for n in ("tower", "band", "collar", "inside", "foot")}
    for e in b.bm.edges:
        p, q = (v.co for v in e.verts)
        if e.link_faces and e.link_faces[0][b.part] in round_ and min(math.hypot(v.x - TOWER[0], v.y - TOWER[1]) for v in (p, q)) > 0.1:
            a, c = (math.degrees(math.atan2(v.y - TOWER[1], v.x - TOWER[0])) for v in (p, q))
            if any(abs(a - at) < 0.05 and abs(c - at) < 0.05 for at in azimuths):
                e.seam = True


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
    given = {a: s for a, s in BITE}
    columns = []
    for a in sorted([*given, *(x for x in (11.25 * i for i in range(32)) if not 159 < x < 242)]):
        left = given.get(a, 1)
        line = []
        for i, (s, z, _) in enumerate(plate):
            if left == 1 or s <= left:
                line.append((s, z))
            else:
                line.append((left, dish_z(left) - (0.11 if i < 2 else 0)))
        columns.append((a, [on_dish(s, a, z) for s, z in line], left < 1))
    skin(b, columns, [part for _, _, part in plate[:-1]], 1)
    # Two girders of the dish stick out of the break; the slabs that fell off lie below it.
    for a, long, turned in ((174, 0.90, -5), (222, 0.90, 6)):
        b.beam(on_dish(0.45, a, 0.50), on_dish(long, a + turned, 0.44), 0.11, 0.09, "torn")
    slab(b, [(-0.30, -0.20), (0.02, -0.27), (0.27, -0.12), (0.21, 0.16), (-0.03, 0.10), (-0.17, 0.24)], 0.10, (-1.42, -0.28, 0.20), (14, -24, 25), "dish")
    slab(b, [(-0.18, -0.12), (0.12, -0.16), (0.19, 0.06), (0.01, 0.17), (-0.15, 0.08)], 0.10, (-1.30, -0.86, 0.10), (-10, 12, 75), "dish")
    for x, y, size, turned in CRUMBS:
        outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
        slab(b, [(size * u, size * v) for u, v in outline], 0.05, (x, y, 0.035), (7, -9, turned), "fin")


def slab(b, outline, thick, at, rot, part, sides="torn"):
    """A piece that has broken off: pale faces, torn sides."""
    with b.at(loc=at, rot=rot):
        with solid(b):
            b.loft([[(x, y, z) for x, y in outline] for z in (-thick / 2, thick / 2)], sides, top=part)


def blade(b, outline, azimuth, thickness, center=TOWER, shift=0.0, torn=()):
    """Upright plate in a plane through an axis; outline: (radius, height). torn: numbers of the broken sides."""
    a = math.radians(azimuth)
    side = (-math.sin(a), math.cos(a))
    rings = [[b.bm.verts.new((center[0] + r * math.cos(a) + side[0] * (s * thickness / 2 + shift), center[1] + r * math.sin(a) + side[1] * (s * thickness / 2 + shift), z))
              for r, z in outline] for s in (-1, 1)]
    n = len(outline)
    with solid(b):
        for ring in rings:
            b.face(ring, "fin")
            for i in range(n):
                b._seam(ring[i], ring[(i + 1) % n])
        for i in range(n):
            j = (i + 1) % n
            b.face((rings[0][i], rings[0][j], rings[1][j], rings[1][i]), "torn" if i in torn else "fin")
            b._seam(rings[0][i], rings[1][i])


def fins(b, damaged):
    for name, (azimuth, height, at, tip) in FINS.items():
        b.bone = "fin " + name
        slope = (height - TOE) / (tip - at)
        top = lambda r: TOE + (tip - r) * slope  # noqa: E731, B023
        cut = damaged and CUT.get(name)
        if cut:
            blade(b, [(0.80, 0.0), (cut - 0.09, 0.0), (cut + 0.03, 0.30 * top(cut)), (cut - 0.05, 0.55 * top(cut)), (cut + 0.05, top(cut + 0.05)), (0.80, top(0.80))], azimuth, FIN, torn=(1, 2, 3))
            if name == "far left":
                continue
            # What has snapped off lies in front of it.
            blade(b, [(cut + 0.10, 0.0), (tip, 0.0), (tip, TOE), (cut + 0.20, 0.8 * top(cut + 0.20)), (cut + 0.15, 0.45 * top(cut))], azimuth + 1.5, FIN, shift=0.02, torn=(3, 4))
        else:
            blade(b, [(0.80, 0.0), (tip, 0.0), (tip, TOE), (0.80, top(0.80))], azimuth, FIN)


def pipes(b, damaged):
    import numpy as np

    b.bone = "pipe"
    line = [*smooth(PIPE, 3), np.array(PIPE_END)]
    b.tube(line, 0.115, 14, "pipe")  # 14 sides: with 12 the edges count as sharp
    b.lathe((PIPE[0][0], PIPE[0][1], 0.60), [(0.19, 0.0, "sleeve"), (0.17, 0.05, "sleeve"), (0.11, 0.06, "sleeve")], 14)
    along = lambda y: np.array((1.14 + (y - 0.55) * 0.127, y, 1.0 + (y - 0.55) * 0.025))  # noqa: E731
    b.tube([along(0.56), along(0.98)], 0.155, 14, "sleeve", cap=True)
    # The open mouth: a pale sleeve with a rust-brown throat.
    way = along(1.0) - along(0.0)
    way /= np.linalg.norm(way)
    with b.at(loc=tuple(along(1.18)), rot=(0, math.degrees(math.acos(way[2])), math.degrees(math.atan2(way[1], way[0])))):
        b.lathe((0, 0, 0), [(0.10, 0.0, "sleeve"), (0.15, 0.0, "sleeve"), (0.15, 0.225, "sleeve"), (0.115, 0.225, "mouth"), (0.105, 0.08, "mouth"), (0, 0.08, "mouth")], 14)
    b.bone = "hose"
    b.tube(smooth(HOSE, 4), HOSE_R, 14, "hose")
    b.bone = "box"
    b.box(BOX, (0.34, 0.36, 0.41), "box", yaw=-45, taper=0.02)
    b.bone = "feed"
    b.tube(smooth([polar(0.86, -72, 0.95), polar(1.04, -72, 0.95), polar(1.14, -72, 0.84), polar(1.16, -72, 0.58)], 2), 0.065, 8, "box")
    b.bone = "conduits"
    # Two pipes that run down the wall of the cone into the dish, and one that stands off it.
    for azimuth, z in ((-116, 1.95), (-55, 1.62)):
        b.tube([polar(cone(z + 0.06) - 0.06, azimuth, z + 0.06), polar(cone(z) + 0.035, azimuth, z), polar(cone(0.60) + 0.035, azimuth, 0.56)], 0.042, 6, "conduit")
    b.bone = "stay"
    foot = [polar(1.10, 55, 0.92), polar(1.12, 55, 0.50)]
    if damaged:
        b.tube([polar(0.985, 55, 1.36), *foot], 0.042, 6, "conduit", cap=True)
        b.tube([polar(0.60, 55, 2.28), polar(0.745, 55, 2.28), polar(0.79, 55, 2.10)], 0.042, 6, "conduit", cap=True)
    else:
        b.tube([polar(0.60, 55, 2.28), polar(0.745, 55, 2.28), *foot], 0.042, 6, "conduit")


def shape(b, variant):
    damaged = variant == "damaged"
    b.bone = "tower"
    if damaged:
        broken_tower(b)
    else:
        b.lathe((*TOWER, 0), [*SHELL, (0, SHELL[-1][1], "inside")], SEGS)
    sectors(b)
    b.bone = "dish"
    dish(b, damaged)
    b.bone = "housings"
    for (x, y), yaw, size in HOUSINGS:
        b.box((x, y, size[2] / 2), size, "housing", yaw=yaw, taper=0.05)
    fins(b, damaged)
    pipes(b, damaged)
    if damaged:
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
    azimuth, radius, _ = around(t.p, *TOWER)
    share = np.hypot((x - DISH[0]) / HALF[0], (y - DISH[1]) / HALF[1])
    unround(t)
    t.edge[t["collar"] & (np.abs(z - GROOVE) < 0.05)] = 0  # no bites in the groove of the collar
    # The buildup shows these before the parts stand there whose shade is baked into them; thin tubes would get one black half.
    for names, least in (("tower foot conduit", 0.85), ("dish", 0.6), ("housing", 0.8)):
        t.ao[t[names]] = np.maximum(t.ao[t[names]], least)

    s = t["tower"]
    u, v = np.radians(azimuth[s]) * 0.80, z[s]  # the same width from top to bottom, so that streaks run to one point
    stack_steel(t, s, u, -v, TONE)  # one skin: the player wants no joints here
    off = np.min([np.abs(turn(azimuth[s], a)) for a in SLOTS], axis=0) * np.radians(1) * radius[s]
    ragged = off + 0.09 * (noise(np.stack([u, 0.3 * v, u * 0], 1).astype(np.float32), 11, 3, 216) - 0.4)
    m.darken(t, s, 4 * step(0.12, 0.0, ragged) * step(1.30, 1.98, v) * (v < 1.98))  # soot below the slots, soft
    m.darken(t, s, 5.5 * step(-22, 10, azimuth[s]) * step(150, 110, azimuth[s]))  # the side that the sprite has in the shade
    # The sprite is evenly light from the left edge to there; the sun of the game alone makes the left side too light and the middle too dark.
    m.darken(t, s, 5 * step(-58, -92, azimuth[s]) * step(-175, -150, azimuth[s]) - 5.5 * step(-66, -42, azimuth[s]) * step(2, -20, azimuth[s]))

    s = t["foot"]
    nod_steel(t, s, "nod_panel", -4)
    # The part that looks out between dish and hose is darker, with a soft border: in the buildup the ring is seen whole.
    rag = 16 * (noise(t.p[s], 3.0, 4, 215) - 0.5)
    m.darken(t, s, 22 * step(-52, -18, azimuth[s] + rag) * step(72, 38, azimuth[s] + rag))
    nod_flue(t, t["inside"], SHELL[RIM][1] - z[t["inside"]])

    s = t["dish"]
    turned = np.degrees(np.arctan2((y - DISH[1]) / HALF[1], (x - DISH[0]) / HALF[0]))
    reach = np.hypot(x - DISH[0], y - DISH[1]) / np.maximum(share, 0.05)  # metres to the rim, this way
    ray = np.abs((turned[s] + RAYS + 22.5) % 45 - 22.5) * np.radians(1) * share[s] * reach[s]
    lines = np.minimum(np.where(share[s] < 0.96, ray, 9), np.abs(share[s] - RING) * reach[s])
    nod_slab(t, s, (1 - share[s]) * reach[s], radius[s] - 1.0, lines)
    top = s & (t.n[:, 2] > 0.7)
    bolts = step(0.016, 0.008, np.hypot((share[top] - 0.92) * reach[top], ((turned[top] / 7.5) % 1 - 0.5) * 7.5 * np.radians(1) * 0.92 * reach[top]))
    m.darken(t, top, 9 * bolts)
    gx, gy, _ = on_dish(RING, GRILLE, 0)
    a = math.atan2(gy - DISH[1], gx - DISH[0])
    nod_grille(t, top, (x[top] - gx) * math.cos(a) + (y[top] - gy) * math.sin(a), (y[top] - gy) * math.cos(a) - (x[top] - gx) * math.sin(a))

    nod_casing(t, t["housing"], z[t["housing"]], 0.09, 0.25)
    (cx, cy), yaw, _ = HOUSINGS[0]
    a = math.radians(yaw + 90)
    side = t["housing"] & (np.hypot(x - cx, y - cy) < 0.6) & (t.n[:, 0] * math.cos(a) + t.n[:, 1] * math.sin(a) > 0.7)
    m.darken(t, side, 12)  # its narrow right side stays in the shade: that gives it depth
    t.ao[side] *= 0.6
    feed = t["box"] & (x < 0.8)
    box = t["box"] & ~feed
    nod_steel(t, feed)
    nod_steel(t, box, "nod_dark", -12, 0.8)
    nod_bare(t, t["pipe"], rust=0.5, name="pipe")
    nod_bare(t, t["mouth"], 0.75, rust=0.8, name="pipe")
    nod_bare(t, t["sleeve"], 0.95, rust=0.5)
    nod_steel(t, t["conduit"], "nod_panel", 4, 0.8)
    s = t["hose"]
    path = np.array(smooth(HOSE, 60))
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    nod_hose(t, s, way[cKDTree(path).query(t.p[s], workers=8)[1]])
    s = t["torn"]
    m.coat(t, s, "gap", 2)
    m.smudge(t, s, "rust", 0.35 * step(0.54, 0.66, noise(t.p[s], 6, 4, 9)))

    m.chips(t, t["tower foot"], size=0.8)
    m.finish(t, ~t["dish torn fin collar housing pipe sleeve mouth hose"])
    matt(t, t["tower"])
    matt(t, t["foot inside"], metal=0.35)
    s = t["fin"]
    top = np.interp(share[s], [k for k, _, _ in PLATE[:3:-1]], [h for _, h, _ in PLATE[:3:-1]])
    nod_team(t, s, low=np.where((share[s] < 1) & (z[s] > 0.48), z[s] - top, z[s]))
    patch_blade(t, "front", 1.87, 0.17)  # a scratch and a chip at one height looked like a break
    nod_team(t, t["collar"], 50, 0.3, seed=3)  # upright and dimmed by its own light
    # What is black stays black: after finish(), which lifts everything a little.
    s = t["tower"]
    off = np.min([np.abs(turn(azimuth[s], a)) for a in SLOTS], axis=0) * np.radians(1) * radius[s]
    nod_slot(t, s, off, np.minimum(z[s] - 1.99, 2.27 - z[s]), 0.048)
    nod_black(t, t["band"])
    # The box has form: a soft worn light on its upper and its left edge, in places.
    across, below = (x[box] - BOX[0] + y[box] - BOX[1]) * math.sqrt(0.5) + 0.18, 0.41 - z[box]
    worn = np.maximum(step(0.07, 0.0, below), 0.8 * step(0.05, 0.0, across)) * step(0.36, 0.58, noise(t.p[box], 9, 3, 218))
    m.darken(t, box, 8 * (t.n[box, 2] > 0.7) - 7 * worn)
    t.ao[box & (t.n[:, 2] > 0.7)] *= 0.6  # else the sky makes the top twice as light as the front
    m.retint(t, box, to=(275, 2.5))  # the ground in front lends it a brown cast
    nod_black(t, t["under"], 0.45)  # not quite black, so that the box stands out from it
    nod_black(t, t["torn"] & (z > 1.5), 0.8)
    s = t["collar"] & (radius > 0.60) & (radius < 0.71)
    nod_black(t, s, step(0.030, 0.012, np.abs(z[s] - GROOVE)))
    paint_lamps(t, azimuth, z)
    if not damaged:
        return
    s = t["inside"]
    nod_black(t, s, step(2.42, 2.02, z[s]))  # what is seen through the tear
    whole = t["tower band collar inside foot dish fin conduit"]
    loose = (x < -1.40) & (z < 0.12)  # pieces that lie about scorch nothing
    d, _ = cKDTree(t.p[t["torn"] & ~loose][::5]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 1.4 + 0.045)  # not at the very edge: the bare rim would look drawn
    near = np.zeros(len(z), np.float32)
    near[whole] = step(0.60, 0.15, np.minimum(d, 9))
    mask = fractures(t.p * 0.8) * step(0.42, 0.60, near + 0.42 * (noise(t.p, 1.6, 2, 32) - 0.25)) * t["dish collar foot"]
    s = t["tower band collar"]
    rough = 0.035 * (noise(t.p[s], 11, 3, 35) - 0.5)
    q = np.stack([np.radians(azimuth[s]) * 0.8 + rough, z[s] + rough], 1)
    mask = mask.astype(np.float32)
    mask[s] = np.maximum(mask[s], crack_lines(q, [[(math.radians(a) * 0.8, h) for a, h in line] for line in CRACKS], 0.030))
    s = t["dish"] & (t.n[:, 2] > 0.5)
    rough = 0.05 * np.stack([noise(t.p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask[s] = np.maximum(mask[s], crack_lines(t.p[s][:, :2] + rough, SPLITS, 0.030))
    # The housing under the break: its front and its right side unfolded into one plane, metres from the middle of the front.
    (cx, cy), yaw, (deep, wide, _) = HOUSINGS[1]
    s = t["housing"] & (np.hypot(x - cx, y - cy) < 0.45)
    c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    out, right = (x[s] - cx) * c + (y[s] - cy) * k, -(x[s] - cx) * k + (y[s] - cy) * c
    rough = 0.03 * np.stack([noise(t.p[s], 12, 3, 38 + i) - 0.5 for i in range(2)], 1)
    q = np.stack([np.where(right > wide / 2 - 0.05, wide / 2 + deep / 2 - out, right), z[s]], 1) + rough
    mask[s] = np.maximum(mask[s], crack_lines(q, HOUSING_CRACKS, 0.020) * (right > -0.2))
    m.cracks(t, slice(None), mask)


def patch_blade(t, name, at, shift, half=0.07):
    """Takes one mark out of a blade: paints the strip `at` metres from the axis of the tower with what lies `shift` metres further in."""
    import numpy as np
    from paint_lib import mix, step
    from scipy.spatial import cKDTree

    a = math.radians(FINS[name][0])
    out = (t.p[:, 0] - TOWER[0]) * math.cos(a) + (t.p[:, 1] - TOWER[1]) * math.sin(a)
    side = (t.p[:, 1] - TOWER[1]) * math.cos(a) - (t.p[:, 0] - TOWER[0]) * math.sin(a)
    blade = t["fin"] & (np.abs(side) < FIN) & (out > 0.8)
    strip, rest = np.flatnonzero(blade & (np.abs(out - at) < half)), np.flatnonzero(blade & (np.abs(out - at) >= half))
    _, height, start, tip = FINS[name]
    move = np.array((-shift * math.cos(a), -shift * math.sin(a), 0), np.float32) + np.outer(t.n[strip, 2] > 0.5, (0, 0, shift * (height - TOE) / (tip - start)))
    n = 0.5 * t.n  # keeps tops and sides apart
    _, i = cKDTree(np.hstack([t.p[rest], n[rest]])).query(np.hstack([t.p[strip] + move, n[strip]]), workers=8)
    w = step(half, 0.6 * half, np.abs(out[strip] - at)).astype(np.float32)
    for field in (t.col, t.team, t.rough, t.metal, t.h):
        field[strip] = mix(field[strip], field[rest[i]], w)


def paint_lamps(t, azimuth, z):
    """Dark glass at rest; lights() shows the row that runs."""
    import materials as m
    import numpy as np
    from paint_lib import turn

    for row in ROWS:
        for at in COLUMNS:
            off, up = np.abs(turn(azimuth, at)) * np.radians(1) * cone(row), np.abs(z - row)
            s = t["tower"] & (off < 0.033) & (up < 0.023)
            t.col[s], t.rough[s], t.metal[s], t.ao[s] = m.P["machinery"], 0.35, 0, 0.8


def lights(b, damaged):
    """Strips in front of the lamps, and a shell that darkens the collar once per cycle; it fades out beside the break."""
    slope = math.atan2(CONE_BOTTOM[0] - CONE_TOP[0], CONE_TOP[1] - CONE_BOTTOM[1])
    for i, row in enumerate(ROWS):
        for c, at in enumerate(COLUMNS):
            if damaged and (i, c) in DEAD:
                continue
            a = math.radians(at)
            b.glow(polar(cone(row), at, row), (math.cos(a) * math.cos(slope), math.sin(a) * math.cos(slope), math.sin(slope)), 0.17, 0.095, i)
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    first = len(b.bm.faces)
    b.lathe((*TOWER, 0), [(r + 0.010, h + (0.008 if k > 11 else 0), "light") for k, (r, h, _) in enumerate(SHELL) if 6 <= k <= 14], 48 if damaged else SEGS)
    b.bm.faces.ensure_lookup_table()

    def dims(vert):
        at = math.degrees(math.atan2(vert.co.y - TOWER[1], vert.co.x - TOWER[0]))
        return 0.0 if damaged and (-55 < at < 0 or 62 < at < 120) else 1.0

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
    """19 frames of the original: the cone rises, while its pipes turn round it; the blades come out of their slots, slide down and
    fold out; the dish grows out from under it and lifts; then housings, pipes and hose."""
    import numpy as np
    from mathutils import Vector

    axis = (*TOWER, 0)

    def up(f):  # the same step in every frame, the collar is there in the first
        return (0, 0, -2.44 * max(0.0, 1 - (f - 1) / 4)), 0, (1, 1, 1)

    def turning(f):
        loc, _, scale = up(f)
        return loc, math.radians(100 * (1 - ramp(f, 1.0, 10.0, "smooth"))), scale

    def dish_pose(f):
        s = mix(0.45, 1, ramp(f, 6.6, 9.0))
        return (0, 0, -0.46 * (1 - ramp(f, 8.6, 10.4, "smooth")) - 30.0 * (f < 6.6)), 0, (s, s, 1)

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

    out = {
        "tower": Bone(axis, up), "conduits": Bone(axis, turning, "Z"), "stay": Bone(axis, turning, "Z"), "dish": Bone(axis, dish_pose),
        "housings": Bone((0, 0, 0), late(0.50, 12.3, 14.2)), "box": Bone((0, 0, 0), late(0.45, 12.6, 14.2)), "feed": Bone((0, 0, 0), late(0.45, 15.4, 17.0)),
        "pipe": Bone((0, 0, 0), late(0.75, 13.4, 16.2)), "hose": Bone((0, 0, 0), late(1.15, 14.6, 18.0)),
    }
    for name in FINS:
        out["fin " + name] = fin(name)
    return 19, out
