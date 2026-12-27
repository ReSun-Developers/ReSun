"""GDI Barracks (GAPILE), 2x2 cells: two rows of low bunkers with sloping walls, joined by corrugated tubes.

Rebuilt after Westwood's renders: every row is a short and a long bunker with a gap between them; the long one ends in a
point of three framed triangles. Walls with recessed bays between rods, roofs of many single plates in different tones,
raised roof blocks with a hatch of two panes, two long slots, the portal with its canopy, stairs and hooded lamps, and the
ramp beside it. The back row has the same portal and ramp on its far side. Places, height, masts, flag and the owner's
colour after the original sprite. The rows run along X with the points at +X; the player sees the stairs at -Y."""
import math
import random

from buildup_poses import Bone, disc, late, mix, ramp
from gdi_component_tower import prune, solid, torn, wounds
from gdi_construction_yard import bevelled, holed, ragged
from gdi_war_factory import mosaic, quad, raised

NAME = "gdi_barracks"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_barracks_art.tres"
SIZE = {"": 1024, "damaged": 1024, "flag": 256, "flag_damaged": 256}
VARIANTS = ("", "damaged", "flag", "flag_damaged")
PARTS = ["sand", "gold", "khaki", "brown", "light", "olive", "nose", "team", "pad", "tube", "steel", "dark", "door", "glass", "lamp", "torn", "cloth", "pole"]
BEVEL = 0.008
SHARP = 30.0
# The two lamps of the portal take turns, the one on the mast goes with the first.
CHASE = {"seconds": 1.6, "steps": 8, "row_delay": 4, "warm": (0.8, 0.8, 0.75), "pale": (0.85, 0.85, 0.95), "flare": (0.65, 0.65, 0.8), "deep": (0.4, 0.4, 0.55)}

FRONT, REAR = -0.85, 0.92  # middle of the two rows
WIDE, TOP = 0.78, 0.36  # half width at the ground and at the roof
LOW, LIP, HIGH = 0.045, 0.105, 0.51
ROOF, BLOCK = HIGH + 0.035, HIGH + 0.070  # top of the roof and of its raised parts
# The halls are designed with these heights and then stretched upwards as a whole; pad, masts and flag are not.
GROW = 1.20
SHORT = ((-1.66, -1.52), (-0.375, -0.395))  # foot and top of its two ends
LONG = ((-0.265, -0.250), (1.30, 1.22))
TIP = 1.74
VENTS, PORTAL, RAMP = (-0.265, 0.265), (0.265, 0.935), (0.985, 1.275)
CHEEK = 0.135
MAST, MAST2, POLE = (-0.09, FRONT), (-0.10, REAR), (1.44, 0.03)
LAMPS = ((PORTAL[0] + CHEEK / 2, -1.425, 0.475), (PORTAL[1] - CHEEK / 2, -1.425, 0.475))
MAST_LAMP = (MAST[0], MAST[1], 2.58)
TONES = ("khaki", "sand", "khaki", "gold", "khaki", "light", "brown", "sand", "khaki")
PAD = [(-1.74, -1.70), (1.36, -1.70), (1.74, -1.10), (2.0, -0.38), (1.98, 0.55), (1.84, 1.00), (1.62, 1.58), (1.30, 2.0), (-1.74, 2.0)]


def lifted(z):
    """Height in the finished building of something designed at height z."""
    return LOW + (z - LOW) * GROW if z > LOW else z


def points(outline, each):
    """The outline with every side cut into `each` pieces."""
    out = []
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        out += [(x0 + (x1 - x0) * i / each, y0 + (y1 - y0) * i / each) for i in range(each)]
    return out


def between(a, c, t):
    """Point on the way from a to c, for numpy points."""
    return a + (c - a) * t


def bar(b, p, q, normal, width, part, lift=0.030):
    """Raised bar on a surface, from p to q."""
    import numpy as np

    p, q, n = (np.array(v, float) for v in (p, q, normal))
    d = (q - p) / np.linalg.norm(q - p)
    n = n - d * np.dot(n, d)
    n /= np.linalg.norm(n)
    side = np.cross(d, n) * width / 2
    rings = [[c - side - n * 0.008, c + side - n * 0.008, c + side * 0.62 + n * lift, c - side * 0.62 + n * lift] for c in (p, q)]
    with solid(b):
        b.loft(rings, part)


def side_of(row, s, x0, x1):
    """The sloping wall of a row that faces -Y (s = -1) or +Y: gives a point for u along the wall and v from the lip
    to the roof, both 0 to 1. x0 and x1 are the ends as (foot, top)."""
    return lambda u, v: (mix(mix(x0[0], x0[1], v), mix(x1[0], x1[1], v), u), row + s * mix(WIDE - 0.02, TOP, v), mix(LIP, HIGH, v))


def bays(b, row, s, x0, x1, count, seed, plates=True, skip=()):
    """Recessed bays with cut corners between a sill, a head beam and rods, as on every wall of the render."""
    at = side_of(row, s, x0, x1)
    out = (0, s, 1)
    rng = random.Random(seed)
    long_, high = x1[0] - x0[0], 0.585
    edge = 0.055 / long_
    for v0, v1, lift in ((0.0, 0.10, 0.030), (0.90, 0.995, 0.026)):
        cuts = [0.0] + sorted(rng.uniform(0.15, 0.85) for _ in range(2 if plates else 0)) + [1.0]
        for a, c in zip(cuts, cuts[1:]):
            if c - a > 0.03:
                raised(b, [at(a, v0), at(c, v0), at(c, v1), at(a, v1)], out, lift, rng.choice(("sand", "khaki", "light", "khaki")) if plates else "khaki", 0.008)
    walls = [i / count for i in range(count + 1)]
    for i, u in enumerate(walls):
        ua, ub = max(0.0, u - edge / 2), min(1.0, u + edge / 2)
        if i == 0:
            ub = edge * 0.9
        if i == count:
            ua = 1 - edge * 0.9
        raised(b, [at(ua, 0.08), at(ub, 0.08), at(ub, 0.92), at(ua, 0.92)], out, 0.022, "khaki", 0.006)
        if i not in skip:
            m = (ua + ub) / 2
            bar(b, at(m, 0.10), at(m, 0.96), out, 0.036, ("gold", "sand", "khaki")[(i + seed) % 3], 0.044)
    for i, (a, c) in enumerate(zip(walls, walls[1:])):
        a, c = a + edge * 0.5, c - edge * 0.5
        for u, k in ((a, 1), (c, -1)):
            raised(b, [at(u, 0.91), at(u, 0.78), at(u + k * edge * 0.9, 0.91)], out, 0.018, "khaki", 0.005)
        if plates and i not in skip:
            wide = c - a
            raised(b, [at(a + 0.10 * wide, 0.14), at(c - 0.10 * wide, 0.14), at(c - 0.10 * wide, 0.80), at(c - 0.22 * wide, 0.87), at(a + 0.22 * wide, 0.87), at(a + 0.10 * wide, 0.80)], out, 0.010, ("khaki", "sand", "khaki", "light")[(i * 3 + seed) % 4], 0.006)
            for k in range(rng.choice((1, 1, 2))):
                w, h = rng.uniform(0.28, 0.52) * wide, rng.uniform(0.16, 0.30)
                u, v = rng.uniform(a + 0.14 * wide, c - 0.14 * wide - w), (rng.uniform(0.17, 0.30), rng.uniform(0.52, 0.55))[(k + i) % 2]
                raised(b, [at(u, v), at(u + w, v), at(u + w, v + h), at(u, v + h)], out, 0.017, rng.choice(("gold", "light", "brown", "sand")), 0.005)


def shell(b, row, kind, open_front=False):
    """Lip, walls and the triangles of the point, without the parts that lie on them."""
    ends, long_ = (LONG, True) if kind == "long" else (SHORT, False)
    (f0, t0), (f1, t1) = ends
    foot = [(f0, -WIDE), (f1, -WIDE)] + ([(TIP, 0)] if long_ else []) + [(f1, WIDE), (f0, WIDE)]
    cx = (f0 + f1) / 2
    ring = lambda z, by: [(cx + (x - cx) * (1 - by), y * (1 - by) + row, z) for x, y in foot]  # noqa: E731
    b.loft([ring(LOW, 0), ring(LIP - 0.012, 0), ring(LIP, 0.02)], "brown", floor=False, cap=False)
    front = side_of(row, -1, *ends)
    back = side_of(row, 1, *ends)
    if open_front:
        for part, xa, xb in (("brown", *VENTS), ("khaki", RAMP[0] - 0.05, f1)):
            top = min(xb, t1)
            quad(b, [(xa, front(0, 0)[1], LIP), (xb, front(0, 0)[1], LIP), (top, front(0, 1)[1], HIGH), (xa, front(0, 1)[1], HIGH)], part, (0, -1, 1))
    else:
        quad(b, [front(0, 0), front(1, 0), front(1, 1), front(0, 1)], "brown", (0, -1, 1))
    quad(b, [back(0, 0), back(1, 0), back(1, 1), back(0, 1)], "brown", (0, 1, 1))
    quad(b, [front(0, 0), front(0, 1), back(0, 1), back(0, 0)], "brown", (-1, 0, 0.1))
    if not long_:
        quad(b, [front(1, 0), front(1, 1), back(1, 1), back(1, 0)], "brown", (1, 0, 0.1))


def nose(b, row, hurt=False):
    """The point: three triangles in heavy frames, divided by thin ribs; the panels carry the owner's colour."""
    import numpy as np

    f1, t1 = LONG[1]
    p1, tip, p3 = np.array((f1 - 0.012, row - WIDE + 0.02, LIP)), np.array((TIP - 0.02, row, LIP)), np.array((f1 - 0.012, row + WIDE - 0.02, LIP))
    t_1, t_3 = np.array((t1, row - TOP, HIGH)), np.array((t1, row + TOP, HIGH))
    for i, (tri, toward) in enumerate((((p1, tip, t_1), (1, -0.6, 0.6)), ((t_1, tip, t_3), (1, 0, 0.6)), ((tip, p3, t_3), (1, 0.6, 0.6)))):
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        n = n / np.linalg.norm(n)
        n = n if np.dot(n, toward) > 0 else -n
        mid = sum(tri) / 3
        torn_open = hurt and i == 0
        if torn_open:
            side = (tri[1] - tri[0]) / np.linalg.norm(tri[1] - tri[0])
            up = np.cross(n, side)
            frame = lambda u, v, w, o=tri[0], side=side, up=up, n=n: tuple(o + side * u + up * v + n * w)  # noqa: E731
            flat = [(float(np.dot(q - tri[0], side)), float(np.dot(q - tri[0], up))) for q in tri]
            ux, uy = sum(q[0] for q in flat) / 3, sum(q[1] for q in flat) / 3
            holed(b, frame, flat, ragged(ux - 0.20, ux + 0.20, uy - 0.13, uy + 0.14, 3, 4, 0.30), "nose", 0.04, 0.20)
            for a, c in (((ux - 0.17, uy - 0.10, -0.12), (ux + 0.10, uy + 0.16, 0.06)), ((ux + 0.16, uy - 0.10, -0.15), (ux - 0.02, uy + 0.06, 0.03))):
                b.beam(frame(*a), frame(*c), 0.032, 0.028, "steel")
        else:
            quad(b, tri, "nose", toward)
            raised(b, [mid + (q - mid) * 0.80 for q in tri], toward, 0.008, "team", 0.004)
        # Thin ribs.
        if i == 1:
            bar(b, between(t_1, tip, 0.40), between(t_3, tip, 0.40), n, 0.030, "nose", 0.022)
            bar(b, between(t_1, t_3, 0.30), between(t_1, tip, 0.22), n, 0.022, "nose", 0.018)
            bar(b, between(t_1, t_3, 0.70), between(t_3, tip, 0.22), n, 0.022, "nose", 0.018)
        elif not torn_open:
            foot, top = between(tri[0], tri[1], 0.5), tri[2]
            bar(b, foot, between(foot, top, 0.93), n, 0.032, "nose", 0.022)
            bar(b, between(foot, top, 0.06), between(tip, top, 0.42), n, 0.026, "nose", 0.020)
    # Frame: sill, ridges and the head beam below the roof.
    outward = lambda a, c: (a + c) / 2 - np.array((0.6, row, 0.0))  # noqa: E731
    for k, (a, c, wide, lift, part) in enumerate(((p1, tip, 0.070, 0.030, "khaki"), (tip, p3, 0.070, 0.030, "khaki"), (t_1, t_3, 0.070, 0.030, "khaki"), (t_1, tip, 0.062, 0.040, "sand"),
                                                  (t_3, tip, 0.062, 0.040, "sand"), (p1, t_1, 0.066, 0.038, "khaki"), (p3, t_3, 0.066, 0.038, "khaki"))):
        if hurt and k == 3:
            a = between(a, c, 0.62)
        bar(b, a, c, outward(a, c), wide, part, lift)


def hatch(b, x, y, z, along):
    """Raised frame with two dark panes, side by side along x or y."""
    hx, hy = (0.155, 0.095) if along == "x" else (0.095, 0.155)
    raised(b, [(x - hx, y - hy, z), (x + hx, y - hy, z), (x + hx, y + hy, z), (x - hx, y + hy, z)], (0, 0, 1), 0.026, "sand", 0.012)
    for k in (-0.066, 0.066):
        px, py = (x + k, y) if along == "x" else (x, y + k)
        raised(b, [(px - 0.052, py - 0.054, z + 0.026), (px + 0.052, py - 0.054, z + 0.026), (px + 0.052, py + 0.054, z + 0.026), (px - 0.052, py + 0.054, z + 0.026)], (0, 0, 1), 0.006, "glass", 0.004)


def roof(b, row, kind, seed, broken=False):
    ends = LONG if kind == "long" else SHORT
    x0, x1 = ends[0][1] - 0.02, ends[1][1] + 0.03
    y0, y1 = row - TOP - 0.03, row + TOP + 0.03
    box = lambda by, z: [(x0 + by, y0 + by, z), (x1 - by, y0 + by, z), (x1 - by, y1 - by, z), (x0 + by, y1 - by, z)]  # noqa: E731
    b.loft([box(0.03, HIGH - 0.012), box(0.03, HIGH + 0.006)], "dark", floor=False, cap=False)
    rings = [box(0, HIGH + 0.004), box(0, ROOF - 0.010), box(0.012, ROOF)]
    b.loft(rings, "khaki", cap=not broken)
    flat = lambda z: (lambda u, v: (u, v, z))  # noqa: E731
    up = (0, 0, 1)
    if broken:
        holed(b, lambda u, v, w: (u, v, ROOF + w), [(p[0], p[1]) for p in rings[-1]], ragged(x0 + 0.26, x1 - 0.12, y0 + 0.12, y1 - 0.12, 7, 5, 0.30), "khaki", 0.04, 0.40)
        for a, c in (((-1.08, row - 0.22, 0.20), (-0.70, row + 0.10, 0.60)), ((-0.62, row + 0.20, 0.16), (-0.92, row - 0.14, 0.64)), ((-1.02, row + 0.22, 0.34), (-0.56, row + 0.16, 0.50))):
            b.beam(a, c, 0.045, 0.038, "steel")
        with b.at(loc=(-0.80, row - 0.05, 0.32), rot=(-24, 20, 15)):
            b.box((0, 0, 0), (0.30, 0.22, 0.035), "sand", floor=True)
        mosaic(b, flat(ROOF), up, x0 + 0.02, x0 + 0.20, y0 + 0.02, y1 - 0.02, 0.16, seed, TONES, 0.8, (0.006, 0.016))
        return
    # Light strips along the eaves.
    rng = random.Random(seed)
    x = x0 + 0.02
    while x < x1 - 0.15:
        wide = rng.uniform(0.16, 0.42)
        end = min(x + wide, x1 - 0.02)
        raised(b, [(x, y0 + 0.012, ROOF), (end, y0 + 0.012, ROOF), (end, y0 + 0.052, ROOF), (x, y0 + 0.052, ROOF)], up, 0.012, rng.choice(("light", "sand", "khaki", "gold")), 0.006)
        x = end + rng.uniform(0.01, 0.09)
    ya, yb = y0 + 0.065, y1 - 0.02
    if kind == "short":
        hx = x0 + 0.24
        hatch(b, hx, row - 0.03, ROOF, "x")
        mosaic(b, flat(ROOF), up, x0 + 0.02, hx - 0.17, ya, yb, 0.28, seed, TONES, 0.7, (0.004, 0.010))
        mosaic(b, flat(ROOF), up, hx - 0.165, hx + 0.165, ya, row - 0.135, 0.22, seed + 1, TONES, 0.8, (0.004, 0.010))
        mosaic(b, flat(ROOF), up, hx - 0.165, hx + 0.165, row + 0.075, yb, 0.26, seed + 2, TONES, 0.8, (0.004, 0.010))
        mosaic(b, flat(ROOF), up, hx + 0.17, x1 - 0.02, ya, yb, 0.33, seed + 3, TONES, 0.8, (0.004, 0.012))
        return
    # Two raised parts, the lower middle between them.
    for xa, xb in ((x0 + 0.025, 0.135), (0.865, x1 - 0.012)):
        mid, half = (xa + xb) / 2, (xb - xa) / 2
        ring = lambda by, z, mid=mid, half=half: [(mid + sx * (half - by), row + sy * (TOP - 0.02 - by), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
        b.loft([ring(0, ROOF - 0.005), ring(0.004, BLOCK - 0.012), ring(0.018, BLOCK)], "khaki", floor=False)
    raised(b, [(x1 - 0.012, row - 0.30, ROOF + 0.004), (x1 - 0.012, row + 0.30, ROOF + 0.004), (x1 - 0.014, row + 0.29, BLOCK - 0.008), (x1 - 0.014, row - 0.29, BLOCK - 0.008)], (1, 0, 0), 0.010, "olive", 0.004)
    mosaic(b, flat(ROOF), up, 0.145, 0.855, ya, yb, 0.34, seed, TONES, 0.85, (0.004, 0.012))
    block = flat(BLOCK)
    mosaic(b, block, up, x0 + 0.05, 0.11, row - 0.31, row + 0.31, 0.27, seed + 1, TONES, 0.7, (0.004, 0.010))
    hatch(b, 1.09, row + 0.04, BLOCK, "y")
    mosaic(b, block, up, 0.89, 0.985, row - 0.31, row + 0.31, 0.24, seed + 2, TONES, 0.8, (0.004, 0.010))
    mosaic(b, block, up, 0.995, x1 - 0.04, row - 0.31, row - 0.125, 0.24, seed + 3, TONES, 0.8, (0.004, 0.010))
    mosaic(b, block, up, 0.995, x1 - 0.04, row + 0.205, row + 0.31, 0.24, seed + 4, TONES, 0.8, (0.004, 0.010))


def slots(b):
    """The wall left of the portal with its two long slots."""
    x0, x1 = VENTS
    at = lambda u, v: (u, FRONT - mix(WIDE - 0.02, TOP, v / 0.585), mix(LIP, HIGH, v / 0.585))  # noqa: E731
    out = (0, -1, 1)
    for v0, v1 in ((0.175, 0.235), (0.390, 0.450)):
        raised(b, [at(x0 + 0.05, v0 - 0.028), at(x1 - 0.04, v0 - 0.028), at(x1 - 0.04, v1 + 0.024), at(x0 + 0.05, v1 + 0.024)], out, 0.020, "olive", 0.006)
        raised(b, [at(x0 + 0.075, v0), at(x1 - 0.065, v0), at(x1 - 0.065, v1), at(x0 + 0.075, v1)], out, 0.0215, "dark", 0.002)
        bar(b, at(x0 + 0.05, v1 + 0.024), at(x1 - 0.04, v1 + 0.024), out, 0.022, "olive", 0.036)
    for v0, v1, seed in ((0.01, 0.140, 41), (0.265, 0.355, 42), (0.480, 0.575, 43)):
        mosaic(b, at, out, x0 + 0.02, x1 - 0.02, v0, v1, 0.18, seed, TONES, 0.85, (0.005, 0.012), 0.004)
    for xa in (x0 + 0.008, x1 - 0.012):
        bar(b, at(xa, 0.0), at(xa, 0.58), out, 0.030, "sand", 0.034)


def entrance(b, row, plain=False):
    """Portal with canopy, octagonal door, stairs and hooded lamps, and the ramp beside it."""
    x0, x1 = PORTAL
    top_y = row - TOP
    c0, c1 = x0 + CHEEK, x1 - CHEEK
    for i, xa in enumerate((x0, c1)):
        xb = xa + CHEEK
        mid = (xa + xb) / 2
        profile = [(row - 0.92, LOW), (row - 0.90, 0.20), (top_y - 0.07, HIGH + 0.03), (top_y + 0.02, HIGH + 0.03), (top_y + 0.02, LOW)]
        bevelled(b, profile[::-1], "x", xa, xb, "brown", 0.012, 0.010)
        slant = lambda t, x: (x, mix(row - 0.90, top_y - 0.07, t), mix(0.20, HIGH + 0.03, t))  # noqa: E731
        out = (0, -0.6, 1)
        for k in range(0 if plain else 5):
            raised(b, [slant(0.04 + 0.125 * k, xa + 0.030), slant(0.04 + 0.125 * k, xb - 0.030), slant(0.145 + 0.125 * k, xb - 0.030), slant(0.145 + 0.125 * k, xa + 0.030)], out, 0.007 + 0.005 * (k % 2), ("brown", "khaki")[k % 2], 0.005)
        outer, inner = (xa + 0.011, xb - 0.011) if i == 0 else (xb - 0.011, xa + 0.011)
        bar(b, slant(0.0, outer), slant(1.0, outer), out, 0.026, "sand", 0.034)
        bar(b, slant(0.0, inner), slant(1.0, inner), out, 0.026, "olive", 0.034)
        b.box((mid, row - 0.925, 0.125), (CHEEK + 0.02, 0.05, 0.16), ("sand", "gold")[i], taper=0.010)
        # Hood of the lamp.
        with solid(b):
            b.loft([[(x, y, z) for y, z in ((-1.415 - FRONT + row, 0.425), (-1.425 - FRONT + row, 0.535), (top_y - 0.02, 0.575), (top_y - 0.02, 0.425))] for x in (xa + 0.012, xb - 0.012)], "brown")
        if not plain:
            b.box((mid, LAMPS[i][1] - 0.002, LAMPS[i][2] - 0.012), (0.078, 0.016, 0.048), "lamp", floor=True, taper=0.004)
            b.box((mid, LAMPS[i][1] + 0.004, LAMPS[i][2] - 0.012), (0.098, 0.016, 0.066), "dark", floor=True)
    # Canopy.
    b.box(((c0 + c1) / 2, top_y - 0.075, HIGH + 0.045), (c1 - c0 + 0.05, 0.25, 0.050), "khaki", floor=True, taper=0.010)
    raised(b, [(c0, top_y - 0.19, HIGH + 0.070), (c0 + 0.22, top_y - 0.19, HIGH + 0.070), (c0 + 0.22, top_y - 0.06, HIGH + 0.070), (c0, top_y - 0.06, HIGH + 0.070)], (0, 0, 1), 0.012, "sand", 0.006)
    raised(b, [(c0 + 0.24, top_y - 0.19, HIGH + 0.070), (c1, top_y - 0.19, HIGH + 0.070), (c1, top_y - 0.10, HIGH + 0.070), (c0 + 0.24, top_y - 0.10, HIGH + 0.070)], (0, 0, 1), 0.016, "light", 0.006)
    b.box(((c0 + c1) / 2, top_y - 0.10, HIGH + 0.008), (c1 - c0, 0.05, 0.04), "sand", floor=True)
    # Door: an octagon in a dark green frame at the end of the way in.
    y, cx, cz = top_y - 0.030, (c0 + c1) / 2, 0.352
    quad(b, [(c0 - 0.01, y + 0.01, 0.15), (c1 + 0.01, y + 0.01, 0.15), (c1 + 0.01, y + 0.01, HIGH + 0.02), (c0 - 0.01, y + 0.01, HIGH + 0.02)], "dark", (0, -1, 0))
    octagon = lambda hx, hz, c: [(cx + u, y, cz + v) for u, v in ((-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c))]  # noqa: E731
    raised(b, octagon(0.195, 0.165, 0.075), (0, -1, 0), 0.020, "olive", 0.006, 0.0)
    raised(b, octagon(0.160, 0.130, 0.060), (0, -1, 0), 0.026, "door", 0.003, 0.0)
    # Landing and stairs.
    front = row - 0.66
    b.box((cx, (front + y) / 2, 0.09), (c1 - c0, y - front, 0.18), "khaki", taper=0.0)
    mosaic(b, lambda u, v: (u, v, 0.18), (0, 0, 1), c0 + 0.02, c1 - 0.02, front + 0.01, y - 0.09, 0.14, 51, TONES, 0.8, (0.004, 0.010))
    b.box((cx, y - 0.045, 0.195), (0.30, 0.07, 0.035), "gold", taper=0.006)
    steps, end = 7, row - 1.10
    for k in range(steps):
        ya, yb = mix(front, end, k / steps), mix(front, end, (k + 1) / steps)
        z = mix(0.18, 0.02, (k + 0.6) / steps)
        b.box((cx, (ya + yb) / 2, z / 2), (c1 - c0 - 0.05, abs(yb - ya), z), "sand" if k % 2 else "khaki")
    for x in (c0 + 0.012, c1 - 0.012):
        with solid(b):
            b.loft([[(x + dx, yy, zz) for yy, zz in ((front + 0.02, 0.02), (front + 0.02, 0.265), (front - 0.03, 0.265), (end - 0.02, 0.085), (end - 0.02, 0.0))] for dx in (-0.016, 0.016)], "sand")
        b.box((x, end - 0.005, 0.055), (0.050, 0.05, 0.11), "light", taper=0.008)
    # Ramp between dark green rails, on a stand.
    r0, r1 = RAMP
    mid = (r0 + r1) / 2
    ya, za, yb, zb = top_y - 0.07, 0.475, row - 1.10, 0.040
    on = lambda u, t: (u, mix(ya, yb, t), mix(za, zb, t))  # noqa: E731
    out = (0, -0.55, 1)
    b.beam((mid, ya, za - 0.025), (mid, yb, zb - 0.025), r1 - r0, 0.05, "brown")
    with solid(b):
        b.loft([[(x, yy, zz) for yy, zz in ((ya, LOW), (ya, za - 0.03), (row - 0.95, 0.075), (row - 0.95, LOW))] for x in (r0 + 0.02, r1 - 0.02)], "brown")
    for x in (r0 - 0.005, r1 + 0.005):
        b.beam((x, ya + 0.02, za + 0.012), (x, yb - 0.02, zb + 0.012), 0.026, 0.110, "olive")
    for k in range(4):
        t = 0.05 + 0.035 * k
        bar(b, on(r0 + 0.02, t), on(r1 - 0.02, t), out, 0.012, "steel", 0.012)
    for s in (-1, 1):
        u0, u1 = sorted((mid + s * 0.008, mid + s * 0.122))
        c = 0.03
        raised(b, [on(u0, 0.20), on(u1, 0.20), on(u1, 0.68), on(u1 - c, 0.72), on(u0 + c, 0.72), on(u0, 0.68)], out, 0.016, "team", 0.008)
    mosaic(b, on, out, r0 + 0.02, r1 - 0.02, 0.745, 0.985, 0.17, 61, ("light", "gold", "sand", "khaki"), 0.95, (0.006, 0.014), 0.004)
    b.box((mid, top_y - 0.05, HIGH + 0.005), (r1 - r0 + 0.05, 0.16, 0.090), "khaki", floor=True, taper=0.010)
    raised(b, [(r0 + 0.01, top_y - 0.12, HIGH + 0.05), (mid + 0.02, top_y - 0.12, HIGH + 0.05), (mid + 0.02, top_y - 0.02, HIGH + 0.05), (r0 + 0.01, top_y - 0.02, HIGH + 0.05)], (0, 0, 1), 0.012, "light", 0.006)


def tube(b, x, bone):
    """Corrugated passage between the rows, slightly arched, over a sill with green tanks."""
    b.bone = bone
    ya, yb = FRONT + 0.46, REAR - 0.46
    outline = [(-0.165, -0.10), (-0.110, -0.15), (0.110, -0.15), (0.165, -0.10), (0.165, 0.055), (0.095, 0.125), (-0.095, 0.125), (-0.165, 0.055)]
    count = 9
    rings = []
    for i in range(count):
        for f, k in ((0.04, 0.84), (0.14, 1.0), (0.66, 1.0), (0.76, 0.84)):
            t = (i + f) / count
            z = 0.335 + 0.045 * math.sin(math.pi * t)
            rings.append([(x + u * k, mix(ya, yb, t), z + v * k) for u, v in outline])
    with solid(b):
        b.loft(rings, "tube", floor=False, cap=False)
    mid = (ya + yb) / 2
    for s in (-1, 1):
        # Collar on the wall of the row.
        y = yb if s > 0 else ya
        with solid(b):
            b.loft([[(x + u * 1.30, y + dy, 0.330 + v * 1.18) for u, v in outline] for dy in (-0.05, 0.05)], "sand")
        b.beam((x + 0.19 * s, ya - 0.10, 0.10), (x + 0.19 * s, yb + 0.10, 0.10), 0.07, 0.09, "khaki")
        for dy in (-0.10, 0.02):
            b.box((x + 0.19 * s, mid + dy + 0.04, 0.180), (0.105, 0.108, 0.085), "olive", taper=0.020)


def masts(b, damaged):
    top = lifted(BLOCK)
    b.bone = "mast"
    x, y = MAST
    raised(b, [(x - 0.08, y - 0.08, top), (x + 0.08, y - 0.08, top), (x + 0.08, y + 0.08, top), (x - 0.08, y + 0.08, top)], (0, 0, 1), 0.035, "steel")
    if damaged:
        # Snapped: the upper half hangs over.
        b.tube([(x, y, top), (x, y, 1.50)], 0.024, 6, "pole", cap=True)
        b.tube([(x, y, 1.49), (x - 0.16, y - 0.06, 1.72), (x - 0.50, y - 0.19, 1.96)], [0.022, 0.018, 0.014], 6, "pole", cap=True)
        head = {"loc": (x - 0.36, y - 0.13, 1.86), "rot": (0, -52, 20)}
    else:
        b.tube([(x, y, top), (x, y, 1.45), (x, y, 1.46), (x, y, 2.62)], [0.028, 0.026, 0.019, 0.016], 6, "pole", cap=True)
        head = {"loc": (x, y, 2.24)}
        b.box(MAST_LAMP, (0.085, 0.085, 0.085), "steel", floor=True, taper=0.012)
        with b.at(loc=(x + 0.030, y - 0.030, MAST_LAMP[2] - 0.003), rot=(0, 0, 45)):
            b.box((0, -0.010, 0), (0.052, 0.020, 0.052), "lamp", floor=True)
    with b.at(**head):
        b.box((0, 0, 0), (0.10, 0.10, 0.16), "steel", floor=True, taper=0.01)
        b.beam((-0.14, -0.03, 0.12), (0.12, 0.02, 0.12), 0.028, 0.028, "pole")
        with b.at(loc=(-0.07, -0.09, -0.02), rot=(78, 0, -35)):
            b.lathe((0, 0, 0), [(0.0, -0.030, "steel"), (0.085, -0.012, "steel"), (0.115, 0.03, "steel"), (0.096, 0.03, "steel"), (0.0, 0.0, "dark")], 10)
    b.bone = "mast2"
    x, y = MAST2
    raised(b, [(x - 0.07, y - 0.07, top), (x + 0.07, y - 0.07, top), (x + 0.07, y + 0.07, top), (x - 0.07, y + 0.07, top)], (0, 0, 1), 0.03, "steel")
    b.tube([(x, y, top), (x, y, 1.46)], [0.022, 0.015], 6, "pole", cap=True)
    b.beam((x - 0.10, y, 1.34), (x + 0.10, y, 1.34), 0.03, 0.03, "pole")
    b.box((x, y, 1.45), (0.15, 0.06, 0.055), "steel", floor=True, taper=0.006)
    with b.at(loc=(x + 0.02, y - 0.05, 1.18), rot=(74, 0, 38)):
        b.lathe((0, 0, 0), [(0.0, -0.028, "steel"), (0.072, -0.012, "steel"), (0.100, 0.028, "steel"), (0.082, 0.028, "steel"), (0.0, 0.0, "dark")], 10)
    b.bone = "pole"
    x, y = POLE
    b.lathe((x, y, 0), [(0.10, 0.04, "steel"), (0.085, 0.10, "steel"), (0.040, 0.14, "pole"), (0.033, 1.4, "pole"), (0.026, 2.93, "pole"), (0.040, 2.95, "steel"),
                        (0.040, 2.98, "steel"), (0.0, 3.02, "steel")], 8)


def body(b, damaged):
    b.bone = "pad"
    b.loft([[(x * k, y * k, z) for x, y in PAD] for k, z in ((1.0, 0.0), (1.0, 0.030), (0.990, LOW))], "pad", floor=False)
    out = (0, -1, 1)
    for bone, row in (("front long", FRONT), ("back long", REAR)):
        b.bone = bone
        near = row == FRONT
        shell(b, row, "long", near)
        nose(b, row, damaged and near)
        roof(b, row, "long", 11 if near else 24)
        if near:
            slots(b)
            bays(b, row, 1, *LONG, 5, 5, plates=False)
        else:
            bays(b, row, -1, *LONG, 6, 6)
            at = side_of(row, -1, *LONG)
            raised(b, [at(0.195, 0.13), at(0.305, 0.13), at(0.305, 0.86), at(0.195, 0.86)], out, 0.016, "team", 0.006)
            for u in (0.70, 0.86):
                raised(b, [at(u, 0.60), at(u + 0.10, 0.60), at(u + 0.10, 0.86), at(u, 0.86)], out, 0.016, "team", 0.006)
            with b.at(rot=(0, 0, 180), mirror=True):
                entrance(b, -REAR, plain=True)
    b.bone = "ramps"
    entrance(b, FRONT)
    for bone, row in (("front short", FRONT), ("back short", REAR)):
        b.bone = bone
        near = row == FRONT
        shell(b, row, "short")
        roof(b, row, "short", 31 if near else 47, damaged and near)
        bays(b, row, -1, *SHORT, 3, 1 if near else 2, skip=(2,) if damaged and near else ())
        bays(b, row, 1, *SHORT, 3, 8, plates=False)
        at = side_of(row, -1, *SHORT)
        # Patches in the owner's colour.
        for u0, u1, v0, v1 in ((0.40, 0.60, 0.12, 0.44), (0.05, 0.20, 0.62, 0.84)) if near else ((0.08, 0.22, 0.62, 0.86), (0.76, 0.92, 0.62, 0.86), (0.42, 0.56, 0.66, 0.86)):
            raised(b, [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], out, 0.018, "team", 0.006)
        # Rods on the slope at the outer end.
        (f, t), n = SHORT[0], (-1, 0, 0.7)
        for w in (-0.9, -0.3, 0.3, 0.9):
            bar(b, (f + 0.013, row + w * (WIDE - 0.02), LIP), (t, row + w * TOP, HIGH), n, 0.06, "khaki", 0.03)
    tube(b, -0.88, "tube 1")
    tube(b, 0.86, "tube 2")
    for v in b.bm.verts:
        v.co.z = lifted(v.co.z)
    masts(b, damaged)
    if damaged:
        b.bone = "pad"
        rng = random.Random(3)
        for x, y, s, part in ((-0.62, -1.76, 0.12, "sand"), (-1.05, -1.80, 0.08, "khaki"), (-0.28, -1.82, 0.09, "gold"), (1.46, -1.62, 0.13, "khaki"), (1.60, -1.48, 0.08, "team"),
                              (1.80, -1.06, 0.09, "sand"), (1.84, -0.35, 0.10, "khaki"), (0.08, -1.80, 0.07, "steel"), (1.60, -0.22, 0.06, "torn")):
            z = LOW if y > -1.66 else 0.0
            b.box((x, y, z + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.17)
    prune(b, ("pad",))


# --- The flag hangs on a chain of bones, one for each strip.

STRIPS, FLAG_LONG, FLAG_HIGH, FLAG_TOP, FLAG_YAW = 7, 1.26, 0.92, 2.93, 14.0
MISSING = {(6, 0), (5, 1), (6, 1), (4, 2), (5, 2), (6, 2), (6, 4), (3, 5), (5, 5), (6, 5)}


def flag(b, damaged):
    c, s = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
    rows = 6
    step = FLAG_LONG / STRIPS
    for side in (-1, 1):
        grid = {}

        def vert(i, j):
            if (i, j) not in grid:
                u, d = 0.028 + i * step, side * 0.006
                z = FLAG_TOP - 0.10 * i / STRIPS - FLAG_HIGH * j / rows
                grid[i, j] = b.bm.verts.new((POLE[0] + u * c - d * s, POLE[1] + u * s + d * c, z))
            return grid[i, j]

        for i in range(STRIPS):
            b.bone = f"strip {i}"
            for j in range(rows):
                if damaged and (i, j) in MISSING:
                    continue
                piece = [vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j)]
                # Torn edges run across the squares.
                if damaged and (i + 1, j) in MISSING and (i, j + 1) in MISSING:
                    piece.pop(2)
                elif damaged and (i + 1, j) in MISSING and (i, j - 1) in MISSING:
                    piece.pop(3)
                b.face(piece if side < 0 else piece[::-1], "cloth")


def flag_joints():
    c, s = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
    step = FLAG_LONG / STRIPS
    return {f"strip {i}": (f"strip {i - 1}" if i else None, (POLE[0] + (0.028 + i * step) * c, POLE[1] + (0.028 + i * step) * s, FLAG_TOP - 0.4)) for i in range(STRIPS)}


def wave(t):
    """A bend that runs outwards along the cloth."""
    pose = {}
    for i in range(STRIPS):
        phase = math.tau * (t - i * 0.13)
        pose[f"strip {i}"] = ((0, 0, 0), (2.0 * math.sin(phase + 0.8) * (i > 0), 0, (4 + 2.4 * i) * math.sin(phase)))
    return pose


LOOPS = {"flag": (flag_joints(), {"wave": (28 / 15, wave)}, "ACTIVE", False), "flag_damaged": (flag_joints(), {"wave": (28 / 15, wave)}, "ACTIVE", False)}


def shape(b, variant):
    if variant.startswith("flag"):
        flag(b, variant == "flag_damaged")
    else:
        body(b, variant == "damaged")


def lights(b, damaged):
    for row, (x, y, z) in enumerate(LAMPS):
        b.glow((x, y - 0.022, lifted(z - 0.012)), (0.25, -1, 0.2), 0.30, 0.22, row)
    if not damaged:
        x, y, z = MAST_LAMP
        b.glow((x + 0.055, y - 0.055, z), (0.7, -0.7, 0.3), 0.26, 0.22, 0)


def grow(start, end):
    """Unfolds from flat on the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    zero = (0, 0, 0.02)
    return 20, {
        "pad": Bone((0, 0, 0), disc(1, 3.2)), "front long": Bone(zero, grow(3, 8)), "back long": Bone(zero, grow(5, 9)), "front short": Bone(zero, grow(8.6, 11.5)),
        "back short": Bone(zero, grow(10.5, 13.5)), "ramps": Bone((0, -1.4, 0.02), grow(8, 12)), "tube 1": Bone((-0.88, 0, 0.02), grow(12.8, 14.6)),
        "tube 2": Bone((0.86, 0, 0.02), grow(13.8, 15.6)), "mast": Bone((0, 0, 0), late(2.1, 6.5, 9.5)), "mast2": Bone((0, 0, 0), late(0.95, 9, 11)),
        "pole": Bone((0, 0, 0), late(3.02, 9.5, 13))}


def eagle(size=512):
    """The dark parts of GDI's sign: the disc without its light fields."""
    from paint_lib import gdi_disc, gdi_emblem

    return gdi_disc(size) * (1 - gdi_emblem(size))


SAND = ((142, 122, 78), (156, 131, 80), (126, 113, 77), (146, 118, 68))
GOLD = ((162, 122, 58), (146, 111, 56), (172, 132, 70))
KHAKI = ((110, 102, 72), (97, 91, 65), (124, 112, 78), (104, 93, 64), (116, 108, 80))
BROWN = ((80, 70, 47), (71, 63, 45), (92, 79, 51), (86, 71, 44))
LIGHT = ((182, 161, 112), (170, 148, 98), (190, 168, 122))
OLIVE = ((74, 78, 38), (86, 88, 44), (64, 67, 38))
NOSE = ((92, 81, 52), (102, 89, 56), (82, 73, 49))
TEAM = (0.88, 0.76, 0.94, 0.70, 0.82)


def paint(t, variant):
    import numpy as np
    from gdi_war_factory import worn, yard
    from paint_lib import line, metal, mix, noise, rgb, stamp, step

    p, n = t.p, t.n
    x, y, z = p.T
    if variant.startswith("flag"):
        s = t["cloth"]
        c, k = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
        u = ((x - POLE[0]) * c + (y - POLE[1]) * k - 0.028) / FLAG_LONG
        v = 1 - (FLAG_TOP - 0.10 * u - z) / FLAG_HIGH
        shade = 0.74 * (0.78 + 0.34 * noise(p, 3, 4, 3)) * (1 - 0.05 * line(v, 0.045, 0.02))
        shade *= (1 - 0.30 * step(0.55, 0.75, noise(p, 6, 4, 6))) * (1 - 0.18 * step(0.25, 0.0, v))
        t.col[s] = shade[s][:, None]
        t.team[s], t.rough[s] = 1, 0.95
        # Hem, and the emblem in dark; on the far side it is turned round so that it reads right there too.
        hem = np.minimum(np.minimum(u * FLAG_LONG, (1 - u) * FLAG_LONG), np.minimum(v, 1 - v) * FLAG_HIGH)
        t.col[s] *= 1 - 0.35 * line(hem[s] - 0.035, 9, 0.010)[:, None]
        way = np.where(n[:, 0] * k - n[:, 1] * c > 0, 1.0, -1.0)
        size = 0.74
        mark = stamp(eagle(), 0.5 + way * (u - 0.45) * FLAG_LONG / size, 0.5 + (v - 0.5) * FLAG_HIGH / size)
        faded = 0.93 - 0.25 * step(0.62, 0.78, noise(p, 9, 4, 9))
        t.col[:] = mix(t.col, rgb(24, 25, 25), faded * mark)
        t.team *= 1 - faded * mark
        if variant == "flag_damaged":
            burnt = step(0.60, 0.95, u + 0.35 * (noise(p, 7, 4, 5) - 0.5)) * 0.75
            t.col[:] = mix(t.col, rgb(40, 34, 28), burnt)
        return

    # The paint is laid out for the heights of the design.
    high = lifted(BLOCK) + 0.05
    p[:, 2] = np.where(z < LOW, z, np.where(z < high, LOW + (z - LOW) / GROW, z - high + LOW + (high - LOW) / GROW))
    z = p[:, 2]
    # The pad lies bare during the buildup.
    s = t["pad"] & (z > 0.03)
    row = np.where(np.abs(y - FRONT) < np.abs(y - REAR), FRONT, REAR)
    inside = (np.abs(y - row) < WIDE) & (x > -1.66) & (x < TIP - 0.5 * np.abs(y - row))
    inside |= (x > 0.15) & (x < 1.45) & (y > REAR + 0.4)  # and the ramp at the back
    below = (np.abs(y) < 0.5) & ((np.abs(x + 0.88) < 0.40) | (np.abs(x - 0.86) < 0.40))  # under the tubes
    t.ao[s] = np.where(inside[s], 1, np.where(below[s], np.maximum(t.ao[s], 0.48), t.ao[s]))
    worn(t, t["sand"], SAND, 0.30, 3, 1.1)
    worn(t, t["gold"], GOLD, 0.30, 5, 1.0)
    worn(t, t["khaki"], KHAKI, 0.24, 7, 1.1)
    worn(t, t["brown"], BROWN, 0.26, 9, 1.1)
    worn(t, t["light"], LIGHT, 0.40, 11, 0.7)
    worn(t, t["olive"], OLIVE, 0.40, 13, 0.7)
    worn(t, t["nose"], NOSE, 0.50, 15, 1.0)
    worn(t, t["team"], TEAM, 0.45, 17, 0.7, True)
    metal(t, t["tube"], rgb(128, 134, 142), 1.0, 0.5, 0.35)
    metal(t, t["steel"], rgb(104, 107, 114), 1.0, 0.5, 0.6)
    metal(t, t["dark"], rgb(20, 19, 18), 0.6, 0.75, 0.2)
    metal(t, t["pole"], rgb(56, 56, 60), 0.6, 0.5, 0.6)
    metal(t, t["door"], rgb(112, 118, 124), 0.5, 0.40, 0.45)
    torn(t, t["torn"])
    # Dirt in the folds of the tubes and running down their sides.
    s = t["tube"]
    t.col[s] = mix(t.col[s], rgb(74, 70, 62), 0.55 * step(0.45, 0.70, noise(p[s], (9, 9, 3), 4, 31)) * step(0.45, 0.25, z[s]))
    # The points: the middle panel lies in shade. The ramp: scuffed along the way of the wheels.
    s = t["team"] & (x > 1.2) & (np.abs(y - row) < 0.68 * (TIP - x))
    t.col[s] *= 0.82
    s = t["team"] & (y < FRONT - 0.42) & (x > RAMP[0]) & (x < RAMP[1])
    t.col[s] *= (0.62 + 0.55 * noise(p[s], (26, 3, 3), 4, 33))[:, None]
    # Panes and the door.
    s = t["glass"]
    t.col[s], t.rough[s] = rgb(13, 16, 20), 0.16
    s = t["door"]
    t.col[s] *= (0.75 + 0.5 * noise(p[s], (3, 3, 12), 3, 34))[:, None]
    t.col[s] *= (1 - 0.6 * step(0.006, 0.002, np.abs(x[s] - sum(PORTAL) / 2)))[:, None]
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(214, 216, 220), rgb(110, 112, 118), 0.25
    if variant == "damaged":
        t.glow[s & (z > 1.5)] = 0
    # Pad: light concrete, ochre dust towards its outer edge as in the sprite.
    s = t["pad"]
    yard(t, s, 1.0)
    far = np.hypot(x[s] - 0.2, y[s])
    dust = step(1.45, 2.0, far + 0.7 * (noise(p[s], 2.2, 4, 35) - 0.5)) * step(0.4, 1.1, x[s] + 0.4)
    t.col[s] = mix(t.col[s], rgb(150, 122, 72) * (0.8 + 0.4 * noise(p[s], 11, 3, 36))[:, None], 0.62 * dust)
    # Mud low on the walls.
    low = t["sand gold khaki brown light nose team olive"]
    mud = step(0.24, 0.05, z[low] + 0.20 * (noise(p[low], 7, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(66, 55, 39), 0.55 * mud * (1 - 0.35 * t.team[low]))
    if variant == "damaged":
        wounds(t, t["sand gold khaki brown light nose pad team"], ((-0.80, FRONT - 0.05, 0.50, 0.42), (1.42, FRONT - 0.42, 0.28, 0.40), (0.55, REAR, 0.55, 0.32, 0.75), (-0.75, REAR - 0.1, 0.55, 0.26, 0.6)), 0.8)
