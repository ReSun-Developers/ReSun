"""Tiberium Waste Facility (NAWAST), 3x3 cells, after the original sprite; there is no render of it by Westwood.

Three pointed shells and a ribbed tunnel lie like a star round a pool of glowing waste, with the filter tower in the middle. The tunnel opens
towards +X, where the weed eater unloads on the low, free pad: a rectangle whose far end is an oval, as the player asked.
Measured on the sprite: px = 72 + 12 (x + y), py = 108 - 6 (y - x) - 14.7 z; pad and lamps on the last frame of its buildup. An azimuth of
-45 degrees looks at the player."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp
from kit import holed, solid

NAME = "nod_tiberium_waste_facility"
FOLDER, ART = "structures/nod", "structures/nod/nod_tiberium_waste_facility_art.tres"
SIZE = {"": 2048, "damaged": 2048, "waste": 512}
VARIANTS = ("", "damaged", "waste")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["beak", "belt", "rim", "inside", "arch", "lip", "deck", "steel", "vat", "pool", "tower", "spire", "team", "post", "dark", "pad", "button", "lamp", "goo", "bubble", "crust", "torn"]
BEVEL = 0.014
SHARP = 34.0
# Eight frames at 900 / 350 ticks: the two lamps on the pad take turns.
CHASE = {"seconds": 1.37, "steps": 8, "row_delay": 4, "warm": (0.55, 0.62, 1.0)}

CENTRE = (-0.42, -0.10)
SHELLS = {"north": (89.5, 2.92), "west": (181.8, 2.60), "south": (266.5, 2.88)}  # direction and reach from CENTRE
# Section of a shell: distance, half width, height, roundness (2 is round, 1 a roof), part of the layer that starts here. From the pool up over
# the belt, which lies on the beak like a scale, and down to the blunt tip.
BODY = [(0.60, 0.34, 0.30, 2.3, "rim"), (0.70, 0.42, 0.385, 2.3, "rim"), (0.84, 0.49, 0.445, 2.3, "rim"), (0.98, 0.525, 0.475, 2.3, "belt"), (1.12, 0.53, 0.482, 2.25, "belt"), (1.27, 0.52, 0.470, 2.15, "belt"),
        (1.41, 0.500, 0.445, 2.05, "belt"), (1.42, 0.468, 0.415, 2.0, "beak"), (1.64, 0.410, 0.362, 1.9, "beak"), (1.86, 0.340, 0.300, 1.8, "beak"), (2.08, 0.262, 0.232, 1.7, "beak"),
        (2.28, 0.188, 0.168, 1.65, "beak"), (2.42, 0.140, 0.122, 1.7, "team"), (2.51, 0.100, 0.085, 1.8, "team"), (2.55, 0.050, 0.040, 1.8, "team")]
SIDES = 14
TUNNEL = (0.90, 1.54)
BUTTONS = ((0.50, -1.90), (0.47, 1.88))  # the two lamps on the pad
POOL = 0.24
DECK, PAD = 0.125, 0.05
FLOOR = (-1.46, 1.15, -1.04, 0.98)  # of the deck: x, y
# The pad: half its width, its straight rear edge, and where the oval end begins.
HALF, BACK, END = 2.64, -0.85, 0.70
TOWER = (-0.46, -0.18)
WEDGES = {315: (0.95, 1.20, 1.47), 225: (0.99, 1.30, 1.53), 45: (1.01, 1.29, 1.55), 135: (0.96, 1.23, 1.51)}  # their heights on each corner, uneven
CREST = {"south": 1.7}  # sides of the section by which the keel lies off the top, towards the player
# --- Damaged. Holes in the beaks: in stations of BODY and in sides, counted from the right foot over the ridge.
PATCH = {"south": (7, 12, 3, 13), "north": (7, 12, 1, 9)}  # first and last station, first and last side
HOLES = {"south": [(7.3, 5.0), (7.9, 5.6), (8.4, 4.5), (8.9, 4.9), (9.5, 3.9), (10.1, 4.5), (10.6, 3.9), (11.0, 5.1), (11.45, 6.0), (11.2, 7.2), (11.45, 8.3), (11.0, 9.3), (10.9, 10.4), (10.4, 11.0), (10.0, 12.0), (9.3, 11.5),
                   (8.7, 12.2), (8.1, 11.6), (7.7, 12.1), (7.3, 11.2), (7.6, 10.2), (7.2, 9.4), (7.5, 8.4), (7.15, 7.6), (7.5, 6.6)],
         "north": [(7.3, 3.0), (7.8, 2.3), (8.4, 2.6), (9.0, 1.8), (9.6, 2.4), (10.3, 2.1), (10.8, 3.0), (11.3, 4.2), (11.0, 5.4), (11.2, 6.4), (10.4, 7.2), (9.7, 6.7), (9.0, 7.8), (8.4, 7.1), (7.7, 7.6), (7.3, 6.7), (7.6, 5.6), (7.2, 4.6)]}
# Burnt ribs across the holes: station and side at both ends, thickness.
RIBS = {"south": [((8.0, 4.6), (7.8, 12.2), 0.045), ((9.2, 3.8), (8.9, 9.0), 0.034), ((10.3, 3.8), (9.7, 12.0), 0.040)], "north": [((8.3, 2.2), (8.6, 7.8), 0.038), ((9.9, 1.9), (9.7, 5.0), 0.032)]}
# The skin is split beyond the holes, into the belt: metres outwards, degrees from the ridge.
GASHES = {"south": [[(1.62, 4), (1.42, -4), (1.30, 3), (1.16, -1)], [(1.62, 48), (1.44, 40), (1.28, 45)]], "north": [[(1.62, -30), (1.44, -38), (1.32, -32), (1.12, -40)], [(1.62, -58), (1.42, -52), (1.24, -60)], [(1.64, -8), (1.46, -14), (1.36, -8)]]}
SPLITS = [[(0.10, -2.25), (0.55, -1.55), (0.95, -1.35), (1.25, -0.80)], [(0.55, -1.55), (0.62, -1.20)], [(0.30, 1.75), (0.85, 1.45), (1.30, 1.55), (1.75, 1.20)], [(2.50, 0.60), (2.05, 0.35), (1.95, -0.10)]]  # cracks in the pad


def polar(radius, azimuth, z, center=CENTRE):
    a = math.radians(azimuth)
    return np.array((center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z))


def reach(x, length):
    """The outer part of a shell is stretched to its length."""
    return x if x < 1.2 else 1.2 + (x - 1.2) * (length - 1.2) / 1.35


def section(w, h, n, sides=SIDES):
    """Half an oval over the ground, from -y over the top to +y."""
    out = []
    for i in range(sides + 1):
        a = math.pi * (1 - i / sides)
        c, s = math.cos(a), max(0.0, math.sin(a))
        out.append((w * math.copysign(abs(c) ** (2 / n), c) if abs(c) > 1e-9 else 0.0, h * s ** (2 / n) if s > 1e-9 else 0.0))
    return out


def vault(b, stations, inward=False, sides=SIDES, patch=None):
    """Skin over half ovals (x, half width, height, roundness, part). patch: (station, station, side, side) that stays open."""
    rows = [[b.bm.verts.new((x, y, z)) for y, z in section(w, h, n, sides)] for x, w, h, n, _ in stations]
    for k, (lo, hi, (*_, part)) in enumerate(zip(rows, rows[1:], stations)):
        for i in range(sides):
            if patch and patch[0] <= k < patch[1] and patch[2] <= i < patch[3]:
                continue
            quad = (lo[i + 1], lo[i], hi[i], hi[i + 1])
            b.face(quad[::-1] if inward else quad, part)
    for k, row in enumerate(rows):
        if k in (0, len(rows) - 1) or stations[k][4] != stations[k - 1][4]:
            for i in range(sides):
                b._seam(row[i], row[i + 1])
    return rows


def framed(b, turn, center=CENTRE):
    """Builds with x pointing outwards at the angle `turn` from the middle of the building."""
    return b.at(loc=(*center, 0), rot=(0, 0, turn))


def shell(b, name, damaged):
    b.bone = name
    turn, length = SHELLS[name]
    body = [(reach(x, length), w, h, n, part) for x, w, h, n, part in BODY]
    patch = PATCH.get(name) if damaged else None
    with framed(b, turn):
        rows = vault(b, body, patch=patch)
        b.face([b.bm.verts.new(v.co) for v in rows[0]], "inside")  # closed towards the pool, below its sloping rim
        if patch:
            tear(b, rows, patch, HOLES[name], RIBS[name])
        crest(b, body[12 if patch else 8:14], CREST.get(name, 0.0))


def crest(b, stations, off):
    """A keel in the owner's colour from the belt to the tip; `off`: sides of the section from its top."""
    n = len(stations)
    rings = []
    for k, (x, w, h, round_, _part) in enumerate(stations):
        line = np.array(section(w, h, round_, 8 * SIDES))
        i = round((SIDES / 2 + off * (1 - 0.35 * k / n)) * 8)
        c, along = line[i], line[i + 4] - line[i - 4]
        along /= np.linalg.norm(along)
        out = np.array((-along[1], along[0]))
        half, up = mix(0.085, 0.060, k / n), 0.035 if 0 < k < n - 1 else -0.01
        rings.append([(x, *(c + along * u + out * v)) for u, v in ((-half, -0.05), (-half * 0.6, up), (half * 0.6, up), (half, -0.05))])
    b.loft([ring[::-1] for ring in rings], "team", floor=False)


def tear(b, rows, patch, hole, ribs):
    """Lays the open patch of a shell again around a ragged hole with a pit; burnt ribs cross it."""
    k0, k1, i0, i1 = patch
    middle = ((k0 + k1) / 2, (i0 + i1) / 2)

    def place(k, i, w=0.0):
        k, i = min(max(k, 0), len(rows) - 1.001), min(max(i, 0), SIDES - 0.001)
        a, c = int(k + 1e-6), int(i + 1e-6)
        s, u = k - a, i - c
        at = lambda q, r: np.array(rows[q][r].co)  # noqa: E731
        p = mix(mix(at(a, c), at(a, c + 1), u), mix(at(a + 1, c), at(a + 1, c + 1), u), s)
        out = p - (p[0], 0, 0.12)
        far = max(np.linalg.norm(out[1:]), 1e-6)
        return p + max(w, -0.55 * far) * np.array((0, *out[1:])) / far  # shallower towards the tip

    edge = [(k0, i) for i in range(i1, i0, -1)] + [(k, i0) for k in range(k0, k1)] + [(k1, i) for i in range(i0, i1)] + [(k, i1) for k in range(k1, k0, -1)]
    shifted = lambda line: [(k - middle[0], i - middle[1]) for k, i in line]  # noqa: E731
    old = set(b.bm.verts)
    holed(b, lambda u, v, w: (u, v, w), shifted(edge), shifted(hole), "beak", 0.1, deep=0.20)  # flat, and then laid round the shell
    for v in set(b.bm.verts) - old:
        k, i, w = v.co
        near = 0.78 if w < 0 else 1.0  # the pit gets narrower, else it comes out of the thin tip
        v.co = place(k * near + middle[0], i * near + middle[1], w)
    for (k, i), (q, j), thick in ribs:
        line = [place(mix(k, q, u) + 0.10 * math.sin(6 * u + k), mix(i, j, u), -0.055 - 0.02 * math.sin(5 * u + i)) for u in (0, 0.2, 0.4, 0.6, 0.8, 1)]
        b.tube(line, [thick * (0.8 + 0.3 * math.sin(4 * u + k)) for u in range(6)], 6, "steel", cap=True)


def tunnel(b):
    b.bone = "tunnel"
    x0, x1 = TUNNEL
    with framed(b, 0):
        rows = [(0.60, 0.36, 0.30, 2.3, "rim"), (0.70, 0.46, 0.44, 2.3, "rim"), (0.82, 0.55, 0.575, 2.3, "rim"), (x0, 0.585, 0.63, 2.3, "arch")]
        for k in range(3):
            x = x0 + 0.05 + 0.125 * k
            rows += [(x, 0.585, 0.63, 2.3, "arch"), (x + 0.020, 0.625, 0.675, 2.3, "arch"), (x + 0.075, 0.625, 0.675, 2.3, "arch"), (x + 0.095, 0.585, 0.63, 2.3, "arch")]
        rows += [(x1 - 0.17, 0.59, 0.64, 2.3, "lip"), (x1 - 0.15, 0.655, 0.715, 2.3, "lip"), (x1 - 0.02, 0.655, 0.715, 2.3, "lip"), (x1, 0.63, 0.69, 2.3, "lip"), (x1 + 0.001, 0.54, 0.59, 2.3, "inside"),
                 (x1 - 0.05, 0.51, 0.56, 2.3, "inside"), (0.90, 0.45, 0.50, 2.3, "inside")]
        rows = vault(b, rows)
        b.face([b.bm.verts.new(v.co) for v in rows[-1]][::-1], "inside")  # the far end of it
        b.face([b.bm.verts.new(v.co) for v in rows[0]], "inside")
        for s in (-1, 1):  # rails on which the tank of the weed eater is drawn in
            b.box((x1 - 0.30, s * 0.38, DECK + 0.045), (0.62, 0.09, 0.09), "steel", taper=0.012)


ROUND = [360 * i / 40 for i in range(40)]


def vat_point(a, share):
    """The pool reaches a little into the four gaps between the shells, where the player can look into it."""
    r = share * (0.66 + 0.19 * abs(math.sin(math.radians(2 * a))) ** 1.6)
    return CENTRE[0] + r * math.cos(math.radians(a)), CENTRE[1] + r * math.sin(math.radians(a))


# Cream crust that stands up out of the waste, mostly at the left of the tower: x, y, height, width.
CREAM = [(-0.38, -0.535, 0.15, 0.062), (-0.47, -0.560, 0.17, 0.055), (-0.59, -0.53, 0.07, 0.070), (-0.96, -0.14, 0.14, 0.065), (-0.90, -0.24, 0.09, 0.070), (-0.82, -0.37, 0.06, 0.075), (-0.60, 0.38, 0.12, 0.060), (-0.05, 0.10, 0.05, 0.060)]


def crust(b):
    rng = np.random.default_rng(5)
    for x, y, h, w in CREAM:
        rings = []
        for up, wide in ((-0.02, 1.30), (0.35, 1.0), (0.72, 0.85), (1.0, 0.45)):
            lean = 0.25 * w * up * rng.uniform(-1, 1, 2)
            rings.append([(x + lean[0] + wide * w * rng.uniform(0.75, 1.25) * math.cos(a), y + lean[1] + wide * w * rng.uniform(0.75, 1.25) * math.sin(a), POOL + h * up * (1 + 0.22 * rng.uniform(-1, 1))) for a in np.linspace(0, math.tau, 6, endpoint=False)])
        b.loft(rings, "crust", top="crust", floor=False)


def vat(b):
    b.bone = "deck"
    x0, x1, y0, y1 = FLOOR
    b.prism([(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)], [(x0 + 0.03, y0 + 0.03, DECK), (x1 - 0.03, y0 + 0.03, DECK), (x1 - 0.03, y1 - 0.03, DECK), (x0 + 0.03, y1 - 0.03, DECK)], "deck")
    rings = [[b.bm.verts.new((*vat_point(a, k), z)) for a in ROUND]
             for k, z in ((1.30, DECK - 0.01), (1.20, POOL + 0.07), (1.13, POOL + 0.10), (1.03, POOL + 0.10), (0.985, POOL + 0.05), (0.96, POOL - 0.02))]
    pool = [[b.bm.verts.new((*vat_point(a, k), POOL)) for a in ROUND] for k in (0.985, 0.55)]
    n = len(ROUND)
    b.face([b.bm.verts.new(v.co) for v in pool[-1]], "pool")  # shows during the buildup, before the tower stands on it
    for rows, part in ((rings, "vat"), (pool, "pool")):
        for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
            for i in range(n):
                b.face((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]), part)
            for i in range(0, n, n // 4):
                b._seam(lo[i], hi[i])
            if k in (1, 3):
                for i in range(n):
                    b._seam(lo[i], lo[(i + 1) % n])


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "tower"
    cx, cy = TOWER
    b.loft([rect(cx, cy, 0.05, 0.30, 0.30, 0.08), rect(cx, cy, 0.34, 0.27, 0.27, 0.08), rect(cx, cy, 0.50, 0.18, 0.18, 0.05), rect(cx, cy, 1.60, 0.165, 0.165, 0.05)], ["dark", "dark", "dark"], top="torn", floor=False)
    for a in (45, 135, 225, 315):
        top = {315: 1.32, 225: 1.52}.get(a, 1.74) if damaged else 1.74
        with framed(b, a, TOWER):
            # A slab on every corner, each with three wedges in the owner's colour.
            b.prism([(0.13, -0.105, 0.30), (0.30, -0.085, 0.30), (0.30, 0.085, 0.30), (0.13, 0.105, 0.30)], [(0.13, -0.105, top), (0.265, -0.080, top - 0.05), (0.265, 0.080, top - 0.05), (0.13, 0.105, top)], "tower", "torn" if damaged and top < 1.7 else None)
            for z in WEDGES[a]:
                if z + 0.10 < top:
                    b.prism([(0.20, -0.092, z), (0.29, -0.085, z), (0.29, 0.085, z), (0.20, 0.092, z)], [(0.20, -0.110, z + 0.095), (0.36, -0.100, z + 0.062), (0.36, 0.100, z + 0.062), (0.20, 0.110, z + 0.095)], "team", floor=True)
    if damaged:
        for x, y, h in ((-0.09, -0.06, 1.93), (0.07, 0.07, 1.80), (0.06, -0.08, 1.70)):  # what is left of the spire
            b.box((cx + x, cy + y, (1.5 + h) / 2), (0.075, 0.075, h - 1.5), "torn", taper=0.02, yaw=20)
    else:
        b.loft([rect(cx, cy, 1.58, 0.185, 0.185, 0.05), rect(cx, cy, 1.70, 0.185, 0.185, 0.05), rect(cx, cy, 1.74, 0.150, 0.150, 0.045), rect(cx, cy, 1.98, 0.115, 0.115, 0.035), rect(cx, cy, 2.16, 0.070, 0.070, 0.022), rect(cx, cy, 2.24, 0.035, 0.035, 0.012)],
               "spire", floor=False)
    # A mast with a thick head on the left, held by the tower; a pale pipe down the front.
    x, y = cx - 0.25, cy - 0.17
    if damaged:
        # Snapped off: the upper piece has slid down beside the stump and leans outwards; both ends are splinters.
        b.tube([(x, y, 0.15), (x, y, 1.64), (x + 0.02, y + 0.01, 1.78)], [0.046, 0.046, 0.010], 7, "dark", cap=True)
        b.tube([(x - 0.050, y - 0.050, 1.42), (x - 0.054, y - 0.054, 1.54), (x - 0.130, y - 0.110, 2.00), (x - 0.125, y - 0.120, 2.12)], [0.012, 0.042, 0.034, 0.008], 7, "dark", cap=True)
    else:
        b.tube([(x, y, 0.15), (x, y, 2.05)], [0.050, 0.038], 7, "dark")
        b.tube([(x, y, 2.03), (x, y, 2.06), (x, y, 2.36), (x, y, 2.42)], [0.034, 0.058, 0.052, 0.030], 7, "dark", cap=True)
    b.beam((x, y, 1.30), (cx - 0.05, cy - 0.05, 1.30), 0.07, 0.07, "dark")
    x, y = cx + 0.33, cy - 0.12
    b.tube([(cx + 0.10, cy - 0.04, 1.63), (x - 0.04, y, 1.63), (x, y, 1.58), (x, y, 0.12)], 0.055, 8, "post")


def pad(b):
    b.bone = "pad"
    # Straight sides, then half an ellipse.
    line = [(END + 2.28 * math.cos(t), HALF * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 33)] + [(BACK, HALF), (BACK, -HALF)]
    middle = np.array((0.4, 0.0))
    inner = [tuple(np.array(p) + (middle - p) / np.linalg.norm(middle - p) * 0.05) for p in line]
    b.loft([[(x, y, -0.02) for x, y in line], [(x, y, PAD - 0.02) for x, y in line], [(x, y, PAD) for x, y in inner]], "pad", floor=False)
    for i, (x, y) in enumerate(BUTTONS):
        b.bone = f"button {i}"
        b.lathe((x, y, 0), [(0.200, 0.02, "button"), (0.200, 0.10, "button"), (0.165, 0.135, "button"), (0.130, 0.14, "dark"), (0.110, 0.16, "lamp"), (0.075, 0.195, "lamp"), (0.0, 0.21, "lamp")], 12)


def debris(b):
    """What fell off lies next to its place; outline of a flat piece, twice as long as wide."""
    outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
    b.bone = "pad"
    for x, y, size, turned, part in ((-0.02, -2.30, 0.17, 20, "beak"), (0.12, -2.02, 0.10, 70, "team"), (-0.10, -2.60, 0.08, 130, "torn"), (0.27, 1.57, 0.14, 200, "beak"), (0.52, 1.44, 0.08, 60, "torn"), (0.42, -1.26, 0.12, 100, "tower"),
                                     (0.24, -1.42, 0.09, 10, "team")):
        with b.at(loc=(x, y, PAD + 0.02), rot=(8, -9, turned)):
            with solid(b):
                b.loft([[(size * u, size * v, z) for u, v in outline] for z in (-0.03, 0.03)], "torn", top=part)


def shape(b, variant):
    if variant == "waste":
        waste(b)
        return
    damaged = variant == "damaged"
    vat(b)
    crust(b)  # moves with the vat
    for name in SHELLS:
        shell(b, name, damaged)
    tunnel(b)
    tower(b, damaged)
    pad(b)
    if damaged:
        import bmesh

        debris(b)
        verts = {v for f in b.bm.faces if f[b.part] == b.ids["beak"] for v in f.verts}
        bmesh.ops.remove_doubles(b.bm, verts=list(verts), dist=0.0008)  # joins the patches to their shells


def paint(t, variant):
    import materials as m
    from materials_nod import crack_lines, nod_black, nod_flue, nod_grime, nod_plates, nod_slab, nod_steel, nod_team, unround
    from paint_lib import fractures, noise, rgb, step
    from paint_lib import mix as blend
    from scipy.spatial import cKDTree

    p, (x, y, z) = t.p, t.p.T
    if variant == "waste":
        s = t["goo"]
        up, fine = z[s] - POOL, noise(p[s], 38, 3, 5)
        t.col[s] = sludge(p[s])
        spots = step(0.60, 0.66, noise(p[s], 11, 4, 6) + 0.10 * (fine - 0.5)) * step(0.004, 0.022, up)
        t.col[s] = blend(t.col[s], blend(rgb(66, 118, 48), rgb(118, 176, 92), fine), spots)
        t.glow[s] = rgb(14, 40, 8) * spots[:, None]
        cream = step(0.040, 0.062, up + 0.030 * (fine - 0.5))
        t.col[s] = blend(t.col[s], blend(rgb(150, 148, 120), rgb(204, 202, 178), step(0.3, 0.7, fine)), cream)
        t.glow[s] = blend(t.glow[s], rgb(16, 16, 12), cream)
        s = t["bubble"]
        t.col[s], t.glow[s] = rgb(100, 158, 74), rgb(16, 46, 9)
        t.rough[:] = 0.7
        return
    unround(t)
    dx, dy = x - CENTRE[0], y - CENTRE[1]
    r = np.hypot(dx, dy)
    # What the buildup shows before its neighbours stand there keeps light on it.
    for names, least in (("pad", 0.72), ("deck", 0.62), ("belt beak rim arch", 0.5), ("post dark", 0.6)):
        t.ao[t[names]] = np.maximum(t.ao[t[names]], least)

    for i, (name, (turn, _)) in enumerate({**SHELLS, "tunnel": (0, 0)}.items()):
        a = math.radians(turn)
        out, side = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
        mine = (out > 0.45) & (np.abs(side) < 0.74) & (out > np.abs(side))
        s = mine & t["beak belt rim arch"]
        tilt = np.arctan2(side, np.maximum(z, 0.01))  # 0 on the ridge
        for part, tone in (("beak", -18 if name == "south" else -30), ("belt", 3), ("rim", -11), ("arch", -10)):
            k = s & t[part]
            u = tilt[k] * 0.55
            nod_plates(t, k, u, out[k], (), base=tone, seed=2 + i)  # one skin: the sprite has no seams
            nod_grime(t, k, u, np.abs(u), 0.6, seed=3 + i)
    s = t["belt"]
    m.darken(t, s, 6 * step(1.32, 1.52, r[s]) + 5 * step(1.04, 0.92, r[s]))  # pale in the middle, as if it bulged
    nod_steel(t, t["lip"], "machinery", 2)
    nod_flue(t, t["inside"], np.maximum(1.54 - dx[t["inside"]], 0))
    m.darken(t, t["inside"], 10 + 8 * step(1.45, 1.0, dx[t["inside"]]))
    nod_steel(t, t["steel"], "nod_panel", 8)
    nod_steel(t, t["tower"], "nod_dark", -8)
    nod_steel(t, t["spire"], "nod_dark", -20)
    nod_steel(t, t["dark"], "machinery", -10)
    nod_steel(t, t["vat"], "nod_panel", -2)
    nod_steel(t, t["post"], "nod_panel", -7)
    s = t["crust"]
    t.col[s] = blend(rgb(150, 148, 122), rgb(200, 198, 174), step(0.3, 0.7, 0.6 * noise(p[s], 24, 3, 24) + 0.4 * step(0.0, 0.12, z[s] - POOL)))
    t.rough[s], t.ao[s] = 0.75, np.maximum(t.ao[s], 0.7)
    s = t["pool"]
    t.col[s] = sludge(p[s])
    d = np.min([np.hypot(x[s] - cx, y[s] - cy) for cx, cy, _h, _w in CREAM], axis=0)
    t.col[s] = blend(t.col[s], rgb(168, 166, 140), 0.9 * step(0.115, 0.075, d + 0.12 * (noise(p[s], 17, 3, 23) - 0.5)))
    t.rough[s], t.ao[s] = 0.75, 1.0
    foot = np.maximum(np.abs(x[s] - TOWER[0]), np.abs(y[s] - TOWER[1])) - 0.29
    line = step(0.045, 0.02, foot + 0.05 * (noise(p[s], 16, 3, 27) - 0.5)) * step(-0.09, -0.06, foot) * step(0.42, 0.52, noise(p[s], 7, 3, 28))
    t.col[s] = blend(t.col[s], rgb(104, 164, 78), line)  # green only where it creeps up the tower
    t.glow[s] = rgb(14, 40, 8) * line[:, None]

    # Deck and pad: olive steel and warm sandy concrete with a wide ochre rim, as on the last frame of the buildup.
    x0, x1, y0, y1 = FLOOR
    s = t["deck"]
    nod_slab(t, s, np.full(int(s.sum()), 9.0), np.full(int(s.sum()), 9.0), warm=True)
    s = t["pad"]
    oval = np.hypot((x[s] - END) / 2.28, y[s] / HALF)
    rim = np.where(x[s] > END, (1 - oval) * np.hypot(x[s] - END, y[s]) / np.maximum(oval, 0.05), np.minimum(HALF - np.abs(y[s]), x[s] - BACK))
    t.edge[t["pad deck"]] = 0  # no pale worn border
    nod_slab(t, s, rim * 0 + 9, rim * 0 + 9, warm=True)
    m.retint(t, s, strong=0.45)
    m.darken(t, s, 3)
    # Ochre over about half of the outermost 0.8 m, less at the front left.
    turned = np.degrees(np.arctan2(y[s], x[s] - END))
    less = step(-125, -100, turned) * step(-35, -55, turned)
    ragged = 0.55 * noise(p[s], 3.2, 5, 61) + 0.30 * noise(p[s], 11, 4, 62) + 0.15 * noise(p[s], 34, 2, 63)
    ochre = step(0.50, 0.56, ragged + 0.20 * step(0.85, 0.05, rim) - 0.115 - 0.10 * less) * step(1.25, 0.6, rim)
    t.col[s] = blend(t.col[s], blend(rgb(136, 112, 60), rgb(160, 136, 82), noise(p[s], 20, 3, 64)), 0.85 * ochre)
    t.ao[s] = np.maximum(t.ao[s], step(0.42, 0.30, np.min([np.hypot(x[s] - bx, y[s] - by) for bx, by in BUTTONS], axis=0)))  # open for half a second in the buildup
    m.darken(t, t["deck"], 25)
    s = t["deck"] & (np.abs(y + 0.10) < 0.52)
    m.darken(t, s, 10 * step(1.50, 1.0, x[s]))
    m.retint(t, t["deck"], to=(97, 13))

    t.edge[t["belt"]] *= 0.3
    t.edge[t["arch"]] *= 0.4
    m.chips(t, t["beak lip tower"], size=0.6)
    m.finish(t, t["beak belt rim arch lip steel tower spire dark vat"])
    # Matt mottled skin: olive-brown spots of 5 to 12 cm, scuffs under 3 cm; nothing on it shines.
    s = t["beak belt rim arch"]
    spot = step(0.615, 0.655, 0.8 * noise(p[s], 8.5, 3, 72) + 0.2 * noise(p[s], 30, 2, 73))
    t.col[s] = blend(t.col[s], m.shade(np.broadcast_to(m.P["stain"], (len(spot), 3)), -8 * ~t["belt rim"][s]), 0.42 * spot)
    m.darken(t, s, 9 * (noise(p[s], 24, 3, 74) - 0.5) - 6 * step(0.64, 0.72, noise(p[s], 46, 2, 75)))
    m.retint(t, t["beak"], to=(100, 6), w=0.7)
    west = x < -1.05
    m.darken(t, t["beak"] & (west | (y > 0.8)), 7)
    m.darken(t, t["beak"] & west, 3)
    m.darken(t, t["belt"] & west, 6)
    # The waste has crept over the metal beside it, in single spots.
    s = t["rim vat"] & (z < 0.55) & (r < 1.05)
    drop = step(0.655, 0.685, 0.8 * noise(p[s], 10, 3, 71) + 0.2 * noise(p[s], 35, 2, 76))
    t.col[s] = blend(t.col[s], rgb(84, 128, 62), 0.85 * drop)
    s = t["beak belt rim arch vat spire tower"]
    t.rough[s], t.metal[s] = np.maximum(t.rough[s], 0.72), 0

    s = t["team"]
    nod_team(t, s, bites=0.5)
    under = t["team"] & (t.n[:, 2] < -0.25) & (r < 0.6)
    m.darken(t, under, 22)  # undersides of the wedges
    nod_team(t, t["button"], 36, 0.0, seed=8)
    # The lip of the shells: red round the tip and a little way back along the ground.
    lip = t["beak"] & (z < 0.125 * step(1.72, 1.95, r) + 0.012 * (noise(p, 30, 2, 41) - 0.5)) & (r > 1.72) & (x < np.where(y > 0, 0.20, np.where(y < -1.9, -0.24, 0.0)))  # not the pieces on the ground
    nod_team(t, lip, bites=0.3, seed=9)
    s = t["lip"] & (z < 0.25) & (z > 0.02)
    nod_team(t, s, bites=0.4)
    # The edge of the deck towards the pad: ochre and black, evenly wide.
    front = t["deck"] & (x > x1 - 0.16)
    m.stripes(t, front, y[front] + x[front], np.ones(int(front.sum()), np.float32), 0.34, 0.45)
    hatching(t, x, y)
    s = t["dark"] & (r < 0.45) & (z < 0.6)
    nod_black(t, s, 0.4)
    s = t["dark"] & (z < 0.2)  # rings under the glass of the lamps
    nod_black(t, s)
    t.col[t["lamp"]], t.glow[t["lamp"]], t.rough[t["lamp"]] = rgb(150, 158, 196), rgb(48, 54, 98), 0.25
    s = t["torn"]
    m.coat(t, s, "gap", 3)
    m.smudge(t, s, "rust", 0.35 * step(0.50, 0.62, noise(p[s], 6, 4, 9)))
    if variant != "damaged":
        return
    pit = s & (r > 1.0) & (z > 0.10)  # the torn shells are dark red inside
    c = blend(rgb(50, 9, 5), rgb(86, 20, 11), step(0.36, 0.62, noise(p[pit], 7, 4, 81)))
    t.col[pit] = blend(c, rgb(18, 11, 9), 0.7 * step(0.60, 0.70, noise(p[pit], 5, 4, 82)))
    t.rough[pit], t.metal[pit], t.ao[pit] = 0.85, 0, np.maximum(t.ao[pit], 0.35)
    for name, lines in GASHES.items():
        a = math.radians(SHELLS[name][0])
        k = t["belt beak"] & (dx * math.cos(a) + dy * math.sin(a) > 1.0)
        out, side = dx[k] * math.cos(a) + dy[k] * math.sin(a), dy[k] * math.cos(a) - dx[k] * math.sin(a)
        q = np.stack([out, np.arctan2(side, np.maximum(z[k], 0.01)) * 0.55], 1) + 0.05 * np.stack([noise(p[k], 12, 3, 86 + i) - 0.5 for i in range(2)], 1)
        w = np.max([crack_lines(q, [[(u, math.radians(v) * 0.55) for u, v in line]], 0.075 - 0.02 * i) for i, line in enumerate(lines)], axis=0)
        t.col[k], t.h[k] = blend(t.col[k], rgb(52, 15, 9), 0.9 * w), t.h[k] - 0.006 * w
    s = t["beak belt"] & (r > 1.0)  # dark red has run over the skin round the holes
    far, _ = cKDTree(p[pit][::5]).query(p[s], distance_upper_bound=0.5, workers=8)
    k = step(0.0, 0.05, 0.32 * noise(p[s], 6, 4, 84) + 0.08 - np.minimum(far, 9)) * step(0.06, 0.12, z[s])
    t.col[s] = blend(t.col[s], blend(rgb(52, 11, 7), rgb(84, 22, 12), noise(p[s], 14, 3, 85)), 0.85 * k)
    ribs = t["steel"] & (r > 1.0) & ((y > 1.0) | (y < -1.0))
    t.col[ribs] = blend(rgb(74, 78, 92), rgb(30, 27, 27), step(0.44, 0.58, noise(p[ribs], 9, 4, 83)))
    t.rough[ribs], t.metal[ribs] = 0.75, 0
    whole = t["beak belt rim arch lip deck pad team tower post"]
    loose = z < 0.14
    d, _ = cKDTree(p[t["torn"] & ~loose][::5]).query(p[whole], distance_upper_bound=0.7, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 1.5 + 0.045)
    near = np.zeros(len(z), np.float32)
    near[whole] = step(0.65, 0.10, np.minimum(d, 9))
    mask = (fractures(p * 0.7) * step(0.60, 0.78, near + 0.42 * (noise(p, 1.6, 2, 32) - 0.25)) * t["beak belt arch deck"]).astype(np.float32)
    s = t["pad"]
    rough = 0.05 * np.stack([noise(p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask[s] = crack_lines(p[s][:, :2] + rough, SPLITS, 0.030)
    m.cracks(t, slice(None), mask)


def sludge(p):
    """Crust on the waste, matt: dark grey to olive."""
    from paint_lib import mix as blend
    from paint_lib import noise, rgb, step

    c = blend(rgb(74, 74, 64), rgb(130, 126, 100), step(0.34, 0.64, 0.65 * noise(p, 7, 4, 25) + 0.35 * noise(p, 36, 3, 26)))
    return blend(c, rgb(112, 112, 110), 0.6 * step(0.60, 0.68, noise(p, 13, 4, 29)))


def hatching(t, x, y):
    """The mark in front of the tunnel where the weed eater stands: the owner's colour and black, evenly wide."""
    from materials_nod import nod_black, nod_team
    from paint_lib import noise

    along = np.abs(y + 0.10)
    zone = t["pad"] & (t.n[:, 2] > 0.8) & (along < 0.94) & (x > 1.24) & (x < 1.84 + 0.40 * (along / 0.95) ** 2)
    worn = noise(t.p, 5, 4, 19) * 0.6 + noise(t.p, 19, 3, 23) * 0.4 > 0.37  # else the concrete shows
    phase = ((x - y) * math.sqrt(0.5) / 0.32) % 1
    nod_team(t, zone & worn & (phase < 0.5), 36, 0.3, seed=5)
    nod_black(t, zone & worn & (phase >= 0.5), 0.85)


# ---- the waste -----------------------------------------------------------------------------------------------

def bubbles():
    """Distance, angle, size, and when in the cycle each one swells; all where the player looks into the vat."""
    rng = np.random.default_rng(21)
    out = []
    for k in range(8):
        turn = (225, 315, 45, 295, 335, 250)[k % 6] + 16 * (rng.random() - 0.5)
        r = 0.46 + 0.26 * rng.random()
        out.append((CENTRE[0] + r * math.cos(math.radians(turn)), CENTRE[1] + r * math.sin(math.radians(turn)), 0.035 + 0.035 * rng.random(), (k * 0.381) % 1.0))
    return out


def waste(b):
    """Crust that wells up through the dim surface of the body, and bubbles that swell and burst."""
    from mathutils import noise

    b.bone = "froth"
    rings, segs = 9, 60
    verts = []
    for i in range(rings + 1):
        row = []
        for k in range(segs):
            a = math.tau * (k + 0.5 * (i % 2)) / segs
            u, v = vat_point(math.degrees(a), 0.40 + 0.57 * i / rings)
            cream = max(0.4 * h * math.exp(-((u - cx) ** 2 + (v - cy) ** 2) / wide**2) for cx, cy, h, wide in CREAM)
            row.append(b.bm.verts.new((u, v, POOL + 0.045 * noise.noise((u * 7, v * 7, 3.7)) + 0.018 * noise.noise((u * 19, v * 19, 1.2)) + cream)))
        verts.append(row)
    for lo, hi in zip(verts, verts[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            b.face((lo[k], hi[k], hi[j], lo[j]), "goo")
        b._seam(lo[0], hi[0])
        b._seam(lo[segs // 2], hi[segs // 2])
    for k, (x, y, s, _) in enumerate(bubbles()):
        b.bone = f"b{k}"
        b.lathe((x, y, POOL - 0.02), [(s, 0.0, "bubble"), (s * 0.95, s * 0.45, "bubble"), (s * 0.6, s * 0.85, "bubble"), (0.0, s, "bubble")], 9)


def bubbling(t):
    """Bright at the start of the cycle and dim in the middle, as in the sprite's twenty frames."""
    pose = {"froth": ((0, 0, -0.016 + 0.020 * math.cos(math.tau * t)), (0, 0, 0), (1, 1, 0.65 + 0.35 * math.cos(math.tau * t)))}
    for k, (_x, _y, _s, start) in enumerate(bubbles()):
        now = (t * 2 + start) % 1.0
        size = 0.15 + 0.95 * min(1.0, now / 0.72) ** 0.7 if now < 0.80 else max(0.15, 1.1 * (1 - (now - 0.80) / 0.08))
        pose[f"b{k}"] = ((0, 0, -0.05 if size <= 0.16 else 0.0), (0, 0, 0), (size, size, size))
    return pose


LOOPS = {"waste": ({"froth": (None, (*CENTRE, POOL)), **{f"b{k}": (None, (x, y, POOL - 0.02)) for k, (x, y, _s, _p) in enumerate(bubbles())}}, {"bubble": (3.43, bubbling)})}


def lights(b, damaged):
    """A round disc over each dome, across the line of sight. ChaseLights.gdshader draws the lamp as a square; with the distance from the middle in
    UV.x and UV.y at rest it becomes round."""
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    look, right, up = np.array((0.612, -0.612, 0.5)), np.array((0.7071, 0.7071, 0)), np.array((-0.3536, 0.3536, 0.866))
    for i, (x, y) in enumerate(BUTTONS):
        c = np.array((x, y, 0.205)) + 0.16 * look
        middle, rim = b.bm.verts.new(c), [b.bm.verts.new(c + 0.165 * (right * math.cos(a) + up * math.sin(a))) for a in np.linspace(0, math.tau, 16, endpoint=False)]
        for k in range(16):
            f = b.face((middle, rim[k], rim[(k + 1) % 16]), "light")
            for loop, far in zip(f.loops, (0, 1, 1)):
                loop[uv].uv = (0.5 + 0.5 * far, i + 0.5)


def buildup():
    """19 frames of the original: deck and vat; one shell after the other comes up on end and lies down; tunnel, tower; the pad spreads."""
    x0, x1, y0, y1 = FLOOR
    table = {"deck": Bone(((x0 + x1) / 2, (y0 + y1) / 2, 0), lambda f: ((0, 0, -0.36 * (1 - ramp(f, 0.3, 2))), 0, (mix(0.55, 1, ramp(f, 0.3, 2)),) * 2 + (1,)))}
    for name, start in (("north", 1.6), ("west", 4.6), ("south", 7.4)):
        turn, _ = SHELLS[name]
        across = (-math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)

        def pose(f, a=start, steep=40 if name == "south" else 78):
            # The southern one leans only that far: steeper than 42 degrees it would show the player its open underside.
            up, down = ramp(f, a, a + 2.0), ramp(f, a + 2.0, a + 4.4, "smooth")
            s = mix(0.45, 1, up)
            return (0, 0, -30.0 if f < a else -2.3 * (1 - up)), -math.radians(steep) * (1 - down), (s, s, 1)

        table[name] = Bone(tuple(polar(0.95, turn, 0)), pose, axis=across)
    table["tunnel"] = Bone((*CENTRE, 0), late(0.95, 10.5, 13.0))
    table["tower"] = Bone((*CENTRE, 0), late(2.60, 13.0, 17.2))
    table["pad"] = Bone((-0.4, 0, 0), lambda f: ((0, 0, -30.0 if f < 12.3 else -0.08 * (1 - ramp(f, 12.3, 13.3))), 0, (mix(0.45, 1, ramp(f, 12.3, 18)), mix(0.72, 1, ramp(f, 12.3, 17)), 1)))
    for i, (x, y) in enumerate(BUTTONS):
        table[f"button {i}"] = Bone((x, y, 0), late(0.25, 15, 16.5))
    return 19, table
