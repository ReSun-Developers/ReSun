"""GDI Helipad (GAHPAD), 2x2 cells: a low, six-sided platform with a raised landing circle; along its back edge stand
the flight control with its wide radar dish, coolers, two fuel tanks, a covered duct and the flight control tower.

Every place was measured in the original sprites (GAHPAD with its ground picture GAHPADBB). Shapes and surfaces follow
Westwood's render of an earlier design: the pale, worn tower with its window band and the emblem on a bunker with lamps, the
brown coolers in pale frames, the dark metal rim with buttresses, the olive deck with a painted number. The circle lies one pixel of
the sprite (7 cm) above the deck and the owner's ring slopes up to it: aircraft stand PAD = 0.37 m above the ground."""
import math
import random

from buildup_poses import Bone, disc, late, ramp
from gdi_component_tower import dirt, grooves, plaster, prune, solid, torn, wounds
from gdi_silo import hole, shrink

NAME = "gdi_helipad"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_helipad_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["deck", "skirt", "rib", "team", "floor", "steel", "dark", "sand", "light", "glass", "cooler", "frame", "hose", "band", "white", "dish", "hatch", "lamp", "lip", "inside", "torn"]
BEVEL = 0.012
# The lamps run from the tips of the cross to its middle: 8 frames of two ticks.
CHASE = {"seconds": 16 / 15, "steps": 8, "row_delay": 1, "warm": (0.7, 0.7, 0.7), "pale": (0.8, 0.8, 0.85), "flare": (0.7, 0.7, 0.8), "deep": (0.5, 0.5, 0.55)}

OUTLINE = [(0.66, -1.76), (1.58, -0.72), (1.58, 0.79), (0.55, 1.82), (-0.98, 1.82), (-0.98, -1.76)]
CIRCLE, RADIUS = (0.28, 0.06), 1.01
TOP, PAD = 0.30, 0.37  # deck, landing circle
FLARE = 0.17  # how far the rim leans out at the ground
STEPS = (0.90, 0.735, 0.57, 0.405, 0.24)  # lamps along the arms of the cross
TANKS = ((-1.22, -0.17), (-1.30, 0.47))
TOWER, HALF = (-1.28, 1.64), 0.300
FACE = (0.475, 0.815)  # the lower wall of the tower, with the emblem


def ringed(b, outline, center, radius, z, part, each=28):
    """Flat face between an outline and a round opening."""
    cx, cy = center
    angles = sorted({math.tau * i / each for i in range(each)} | {math.atan2(y - cy, x - cx) % math.tau for x, y in outline})
    angles = [a for a, c in zip(angles, angles[1:] + [angles[0] + math.tau]) if c - a > 0.03]
    inner, outer = [], []
    for a in angles:
        dx, dy = math.cos(a), math.sin(a)
        best = 9.0
        for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
            ex, ey = x1 - x0, y1 - y0
            d = dx * ey - dy * ex
            if abs(d) > 1e-9:
                k = ((x0 - cx) * ey - (y0 - cy) * ex) / d
                u = ((x0 - cx) * dy - (y0 - cy) * dx) / d
                if k > 0 and -1e-6 <= u <= 1 + 1e-6:
                    best = min(best, k)
        inner.append(b.bm.verts.new((cx + radius * dx, cy + radius * dy, z)))
        outer.append(b.bm.verts.new((cx + best * dx, cy + best * dy, z)))
    n = len(angles)
    for i in range(n):
        j = (i + 1) % n
        b.face((inner[i], outer[i], outer[j], inner[j]), part)
        b._seam(inner[i], inner[j])
        b._seam(outer[i], outer[j])
    b._seam(inner[0], outer[0])


def platform(b, damaged):
    b.bone = "skirt"
    foot = [(max(x, -0.98), y) for x, y in shrink(OUTLINE, -FLARE)]
    with solid(b):
        b.loft([[(x, y, 0.0) for x, y in foot], [(x, y, 0.045) for x, y in shrink(foot, 0.012)], [(x, y, TOP - 0.055) for x, y in shrink(OUTLINE, 0.025)]], "skirt", floor=False, cap=False)
    # Black lip with a dark joint below it, then the edge of the deck.
    b.bone = "deck"
    with solid(b):
        b.loft([[(x, y, TOP - 0.062) for x, y in shrink(OUTLINE, 0.04)], [(x, y, TOP - 0.055) for x, y in shrink(OUTLINE, -0.025)], [(x, y, TOP - 0.018) for x, y in shrink(OUTLINE, -0.025)],
                [(x, y, TOP) for x, y in OUTLINE]], ["dark", "lip", "rib"], floor=False, cap=False)
    ringed(b, OUTLINE, CIRCLE, RADIUS + 0.17, TOP, "deck")
    cx, cy = CIRCLE
    r = RADIUS
    b.lathe((cx, cy, 0), [(r + 0.175, TOP - 0.01, "team"), (r + 0.168, TOP + 0.014, "team"), (r + 0.030, PAD + 0.004, "steel"), (r - 0.010, PAD + 0.004, "steel"), (r - 0.016, PAD, "steel")], 36)
    b.bone = "floor"
    b.lathe((cx, cy, 0), [(r - 0.016, PAD, "floor"), (0.0, PAD, "floor")], 36)
    b.bone = "skirt"
    # Tapered buttresses all around the rim.
    for i, shares in ((5, (0.10, 0.34, 0.58, 0.82)), (0, (0.10, 0.37, 0.63, 0.90)), (1, (0.12, 0.37, 0.63, 0.88)), (2, (0.12, 0.38, 0.64, 0.90)), (3, (0.15, 0.5, 0.85))):
        (x0, y0), (x1, y1) = OUTLINE[i], OUTLINE[(i + 1) % 6]
        turn = math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90
        for k in shares:
            with b.at(loc=(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, 0), rot=(0, 0, turn)), solid(b):
                b.prism([(0.0, -0.066, 0.0), (FLARE + 0.035, -0.052, 0.0), (FLARE + 0.035, 0.052, 0.0), (0.0, 0.066, 0.0)],
                        [(0.0, -0.036, TOP - 0.05), (0.035, -0.026, TOP - 0.065), (0.035, 0.026, TOP - 0.065), (0.0, 0.036, TOP - 0.05)], "rib")
    # What stands on the deck: clusters of exhausts, hatches, a grating box, bollards.
    b.bone = "deck"
    for x, y, yaw, n in ((-0.56, -1.40, 0, 4), (0.42, 1.52, 45, 3))[damaged:]:  # the first ones fell into the hole
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        b.box((x, y, TOP + 0.018), (0.115 * n + 0.03, 0.18, 0.045), "dark", yaw=yaw, taper=0.012)
        for i in range(n):
            d = (i - (n - 1) / 2) * 0.112
            b.lathe((x + d * c, y + d * s, TOP + 0.03), [(0.052, 0.0, "hose"), (0.046, 0.10 + 0.02 * (i % 2), "hose"), (0.028, 0.10 + 0.02 * (i % 2), "inside"), (0.0, 0.075, "inside")], 7)
    for x, y, yaw, sx, sy in ((-0.70, 1.38, 0, 0.34, 0.26), (1.22, -0.82, 48, 0.30, 0.20), (0.22, -1.52, 0, 0.30, 0.20)):
        b.box((x, y, TOP + 0.014), (sx, sy, 0.036), "hatch", yaw=yaw, taper=0.018)
    with solid(b):
        b.prism([(-0.90, -1.10, TOP - 0.01), (-0.66, -1.10, TOP - 0.01), (-0.66, -0.78, TOP - 0.01), (-0.90, -0.78, TOP - 0.01)], [(-0.90, -1.08, TOP + 0.15), (-0.80, -1.08, TOP + 0.15), (-0.80, -0.80, TOP + 0.15), (-0.90, -0.80, TOP + 0.15)], "hatch")
    for x, y in ((0.62, -1.62), (1.46, -0.68), (1.46, 0.73), (0.50, 1.69)):
        b.lathe((x, y, TOP - 0.005), [(0.050, 0.0, "steel"), (0.050, 0.03, "steel"), (0.034, 0.05, "lamp"), (0.0, 0.056, "lamp")], 8)


def plinth(b):
    """Dark machine deck behind the platform, with pipes and hoses."""
    b.bone = "plinth"
    foot = [(-1.90, -1.50), (-1.42, -1.74), (-0.97, -1.74), (-0.97, 1.93), (-1.72, 1.93), (-1.90, 1.75)]
    with solid(b):
        b.loft([[(x, y, 0.0) for x, y in foot], [(x, y, 0.11) for x, y in foot], [(x, y, 0.14) for x, y in shrink(foot, 0.03)]], "dark", floor=False)
    for i, z in enumerate((0.19, 0.25)):
        b.tube([(-1.03 - 0.05 * i, -0.62, z), (-1.03 - 0.05 * i, 1.16, z)], 0.030, 6, "hose")
    b.tube([(-1.44, 0.72, 0.40), (-1.52, 0.86, 0.46), (-1.52, 1.02, 0.42), (-1.46, 1.16, 0.30)], 0.040, 6, "hose")
    b.tube([(-1.00, -0.52, 0.17), (-0.96, -0.50, 0.37), (-0.86, -0.46, 0.39), (-0.80, -0.44, 0.28)], 0.040, 6, "hose")
    b.tube([(-0.92, 0.14, 0.50), (-0.82, 0.15, 0.50), (-0.76, 0.16, 0.28)], 0.036, 6, "hose")
    b.box((-1.60, 0.15, 0.24), (0.30, 1.10, 0.22), "dark", taper=0.03)
    # Pipes along the front edge, held by the buttresses.
    for z in (0.08, 0.165):
        b.tube([(-0.99, -1.905 + z * 0.55, z), (0.60, -1.905 + z * 0.55, z)], 0.028, 5, "hose", cap=True)


CABIN = [(-1.77, -1.50), (-1.21, -1.50), (-0.97, -1.26), (-0.97, -0.80), (-1.00, -0.77), (-1.77, -0.77), (-1.80, -0.80), (-1.80, -1.47)]
# Reflector: middle, half width, half height, the way it looks (azimuth, up), how far its ends reach forward.
DISH, WIDE, HIGH, LOOK, CURVE = (-1.47, -1.02, 0.94), 0.57, 0.225, (-58, 27), 0.16
SMALL = 0.63  # the dish is modelled in the size above, then made smaller than the roof it stands on


def dish_axes():
    """Along the reflector, up its face, and out of it."""
    a, e = (math.radians(v) for v in LOOK)
    return (-math.sin(a), math.cos(a), 0.0), (-math.cos(a) * math.sin(e), -math.sin(a) * math.sin(e), math.cos(e)), (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


# The broken dish: along the reflector, the height where its upper edge is now (None: whole); then the ragged right end.
RIM_GAP = [(-1.0, None), (-0.8, None), (-0.62, None), (-0.55, 0.150), (-0.49, 0.060), (-0.43, 0.095), (-0.37, -0.020), (-0.28, -0.070), (-0.21, 0.015), (-0.14, -0.015), (-0.08, 0.100), (-0.03, 0.130), (0.02, None), (0.2, None),
           (0.4, None), (0.58, None)]
END_GAP = [(0.66, -0.186, 0.140), (0.71, -0.110, 0.165), (0.76, -0.125, 0.040), (0.82, -0.060, 0.055), (0.87, -0.045, -0.005)]
# (place, turn, size, outline) of the panels that lie on the roof of the cabin and on the deck.
FALLEN = [((-1.60, -1.33, 0.715), (7, -5, 24), 0.75, [(-0.13, -0.07), (0.02, -0.10), (0.12, -0.04), (0.08, 0.03), (0.13, 0.08), (-0.02, 0.10), (-0.07, 0.05), (-0.14, 0.06)]),
          ((-0.52, -1.03, 0.303), (0, 0, -35), 0.75, [(-0.09, -0.05), (0.05, -0.07), (0.10, 0.02), (0.02, 0.08), (-0.03, 0.03), (-0.10, 0.04)])]


def cabin(b, damaged):
    """Flight control at the left end: a low room with windows around the corner that faces the player, and above its roof, in
    front of everything else, a curved radar dish on a turntable."""
    b.bone = "cabin"
    ring = lambda d, z: [(x, y, z) for x, y in shrink(CABIN, d)]  # noqa: E731
    b.loft([ring(-0.025, 0.10), ring(-0.02, 0.20), ring(0.0, 0.215)], "team", floor=False, cap=False)
    b.loft([ring(0.0, 0.21), ring(0.02, 0.44), ring(0.07, 0.445)], ["light", "sand"], floor=False, cap=False)
    b.loft([ring(0.065, 0.44), ring(0.055, 0.59)], "glass", floor=False, cap=False)
    b.loft([ring(0.06, 0.58), ring(-0.035, 0.60), ring(-0.035, 0.665), ring(0.015, 0.70)], ["dark", "light", "sand"], floor=False)
    posts = shrink(CABIN, 0.045)
    for (x, y), yaw in ((posts[0], 0), (posts[1], 22), (posts[2], 68), (posts[3], 90), ((-1.49, posts[0][1]), 0), ((posts[2][0], -1.03), 90)):
        b.box((x, y, 0.515), (0.045, 0.045, 0.16), "light", yaw=yaw)
    b.box((-1.60, -1.505, 0.325), (0.22, 0.05, 0.17), "hatch", floor=True, taper=0.008)
    for y in (-1.22, -0.86):
        b.box((-0.965, y, 0.385), (0.05, 0.09, 0.045), "lamp", taper=0.012)
    b.box((-1.17, -1.20, 0.712), (0.17, 0.22, 0.03), "hatch", yaw=45, taper=0.012)
    b.tube([(-1.75, -1.44, 0.68), (-1.75, -1.44, 0.98)], [0.014, 0.008], 4, "dark", cap=True)
    b.bone = "dish"
    cx, cy, cz = DISH
    b.lathe((cx - 0.03, cy, 0.69), [(0.125, 0.0, "steel"), (0.125, 0.03, "steel"), (0.085, 0.042, "dark"), (0.062, 0.12, "dark"), (0.0, 0.12, "dark")], 12)
    a, up, out = dish_axes()
    at = lambda u, v, d: tuple(DISH[k] + SMALL * (a[k] * u * WIDE + up[k] * v + out[k] * d) for k in range(3))  # noqa: E731
    b.beam((cx - 0.03, cy, 0.78), at(0, -0.02, -0.07), 0.085, 0.07, "steel")
    # The reflector: a trough whose ends come forward, with a rim around its face.
    tall = lambda u: HIGH * (1 - 0.62 * abs(u) ** 3.2)  # noqa: E731
    bow = lambda u, v: CURVE * u * u + 0.055 * (v / HIGH) ** 2 - 0.03  # noqa: E731
    if damaged:
        cols = [(u, -tall(u), tall(u) if hi is None else hi, hi is not None) for u, hi in RIM_GAP] + [(u, lo, hi, True) for u, lo, hi in END_GAP]
    else:
        cols = [(2 * i / 10 - 1, -tall(2 * i / 10 - 1), tall(2 * i / 10 - 1), False) for i in range(11)]
    n = len(cols) - 1
    rows, rear = [], []
    for u, lo, hi, gone in cols:
        heights = [lo + (hi - lo) * k for k in (0, 0.3, 0.7, 1)]
        rows.append([b.bm.verts.new(at(u, v, bow(u, v))) for v in heights])
        rear.append([b.bm.verts.new(at(u if gone else u * 1.02, v if gone else v * (1 + 0.012 / tall(u)), bow(u, v) - 0.080)) for v in (lo, hi)])
    for i in range(n):
        for k in range(3):
            b.face((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]), "dish")
        top = "torn" if cols[i][3] or cols[i + 1][3] else "steel"
        low = "torn" if cols[i][3] and cols[i][0] > 0.5 else "steel"
        b.face((rear[i][1], rear[i + 1][1], rear[i + 1][0], rear[i][0]), "steel")
        b.face((rear[i][0], rear[i + 1][0], rows[i + 1][0], rows[i][0]), low)
        b.face((rows[i][3], rows[i + 1][3], rear[i + 1][1], rear[i][1]), top)
        for q, w in ((rows[i][0], rows[i + 1][0]), (rows[i][3], rows[i + 1][3]), (rear[i][0], rear[i + 1][0]), (rear[i][1], rear[i + 1][1])):
            b._seam(q, w)
    for i, turned in ((0, False), (n, True)):
        end = [rear[i][0], *rows[i], rear[i][1]]
        b.face(end[::-1] if turned else end, "torn" if cols[i][3] else "steel")
        for q, w in zip(end, end[1:] + end[:1]):
            b._seam(q, w)
    if damaged:
        # Bars of the frame that still stand in the gaps, and the panels that fell out of them.
        for p, q in ((at(-0.36, -0.06, -0.03), at(-0.36, 0.115, -0.01)), (at(-0.17, -0.04, -0.05), at(-0.17, 0.085, -0.04)), (at(0.74, 0.0, 0.03), at(0.955, 0.0, 0.08))):
            b.beam(p, q, 0.016, 0.016, "steel")
        for loc, rot, size, points in FALLEN:
            with b.at(loc=loc, rot=rot), solid(b):
                up_, down = ([b.bm.verts.new((x * size, y * size, z)) for x, y in points] for z in (0.024, 0.0))
                b.face(up_, "dish")
                b.face(down[::-1], "steel")
                for i in range(len(points)):
                    j = (i + 1) % len(points)
                    b.face((down[i], down[j], up_[j], up_[i]), "torn")
                    b._seam(up_[i], up_[j])
                    b._seam(down[i], down[j])
    # Feed horn on two arms below the face.
    for u in (-0.20, 0.20):
        b.beam(at(u, -HIGH + 0.02, -0.01), at(0, -0.07, 0.25), 0.018, 0.018, "dark")
    b.box(at(0, -0.06, 0.26), (0.04, 0.09, 0.045), "dark", yaw=LOOK[0], floor=True, taper=0.008)


def cooler(b, x, y, z, wide, long, high):
    """Brown ribs between two pale end frames, on a dark rack; long goes along Y."""
    b.box((x, y, z + 0.035), (wide + 0.03, long + 0.10, 0.07), "dark")
    for s in (-1, 1):
        b.box((x, y + s * (long / 2 + 0.030), z + high / 2 + 0.03), (wide + 0.05, 0.055, high + 0.03), "frame", taper=0.014)
    b.box((x, y, z + high / 2 + 0.03), (wide - 0.05, long, high - 0.03), "inside")
    n = max(3, round(long / 0.058))
    for i in range(n):
        b.box((x, y - long / 2 + long * (i + 0.5) / n, z + high / 2 + 0.035), (wide, long / n * 0.55, high - 0.01), "cooler", taper=0.008)


def tanks(b, damaged):
    for i, (x, y) in enumerate(TANKS):
        b.bone = f"tank {i}"
        z, r = 0.475, 0.245
        with b.at(loc=(x, y, z), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.46, "team"), (r * 0.55, -0.43, "team"), (r * 0.9, -0.35, "team"), (r, -0.25, "team"), (r, -0.17, "band"), (r + 0.018, -0.17, "band"), (r + 0.018, -0.07, "band"), (r, -0.07, "team"),
                                (r, 0.25, "team"), (r * 0.9, 0.35, "team"), (r * 0.55, 0.43, "steel"), (r * 0.42, 0.47, "steel"), (0.0, 0.47, "steel")], 18, back=0)
        for dx in (-0.26, 0.20):
            with solid(b):
                b.prism([(x + dx - 0.05, y - 0.26, 0.12), (x + dx + 0.05, y - 0.26, 0.12), (x + dx + 0.05, y + 0.26, 0.12), (x + dx - 0.05, y + 0.26, 0.12)],
                        [(x + dx - 0.04, y - 0.20, 0.36), (x + dx + 0.04, y - 0.20, 0.36), (x + dx + 0.04, y + 0.20, 0.36), (x + dx - 0.04, y + 0.20, 0.36)], "steel")
        b.lathe((x + 0.10, y, z + r - 0.015), [(0.055, 0.0, "steel"), (0.055, 0.045, "steel"), (0.03, 0.06, "steel"), (0.0, 0.06, "steel")], 8)
        b.tube([(x + 0.10, y + 0.02, z + r + 0.02), (x - 0.02, y + 0.03, z + r + 0.05), (x - 0.14, y + 0.05, z + r + 0.03), (x - 0.30, y + 0.10, z + r - 0.10)], 0.018, 5, "hose")
    if damaged:
        x, y = TANKS[1]
        with b.at(loc=(x, y, z), rot=(0, 90, 0)), solid(b):
            b.lathe((0, 0, 0), [(0.0, -0.30, "inside"), (0.16, -0.26, "inside"), (0.16, 0.26, "inside"), (0.0, 0.30, "inside")], 10)
        hole(b, "team band", (x + 0.17, y - 0.14, z + 0.19), 0.16, (0, 0.03, -0.045), 3, 0.075)
    b.bone = "tank 0"
    cooler(b, -1.24, -0.585, 0.13, 0.42, 0.24, 0.34)


def tower(b, damaged):
    """Flight control: a pale block with a set-back window band under a thick head, on a bunker with sloping walls."""
    from asset_lib import rect

    x, y = TOWER
    h = HALF
    b.bone = "tower"
    # Bunker, with a sill around its top, and the covered duct that runs from it to the tanks.
    with solid(b):
        b.prism([(-1.72, 1.24, 0.10), (-0.88, 1.24, 0.10), (-0.88, 1.97, 0.10), (-1.72, 1.97, 0.10)], [(-1.66, 1.30, 0.415), (-0.93, 1.30, 0.415), (-0.93, 1.95, 0.415), (-1.66, 1.95, 0.415)], "light")
        b.prism([(-1.68, 1.28, 0.415), (-0.91, 1.28, 0.415), (-0.91, 1.965, 0.415), (-1.68, 1.965, 0.415)], [(-1.66, 1.30, 0.455), (-0.93, 1.30, 0.455), (-0.93, 1.95, 0.455), (-1.66, 1.95, 0.455)], "sand")
    with solid(b):
        b.prism([(-1.38, 0.74, 0.12), (-1.10, 0.74, 0.12), (-1.10, 1.30, 0.12), (-1.38, 1.30, 0.12)], [(-1.36, 0.76, 0.34), (-1.14, 0.76, 0.34), (-1.14, 1.30, 0.40), (-1.36, 1.30, 0.40)], "sand")
    for yy, zz in ((0.80, 0.365), (1.02, 0.385), (1.22, 0.405)):
        b.box((-1.245, yy, zz / 2 + 0.06), (0.32, 0.045, zz - 0.10), "frame", taper=0.022)
    for lx, ly, sx, sy in ((-1.52, 1.245, 0.11, 0.06), (-1.02, 1.245, 0.11, 0.06), (-0.885, 1.42, 0.06, 0.11), (-0.885, 1.78, 0.06, 0.11)):
        b.box((lx, ly, 0.335), (sx, sy, 0.050), "lamp", taper=0.014)
        b.box((lx, ly, 0.372), (sx + 0.03, sy + 0.03, 0.025), "dark", floor=True)
    # Lower wall, windows, head.
    b.loft([rect(x, y, 0.45, h, h, 0.02), rect(x, y, FACE[1], h, h, 0.02)], "light", floor=False)
    b.loft([rect(x, y, FACE[1] - 0.01, h - 0.050, h - 0.050, 0.02), rect(x, y, 0.845, h - 0.050, h - 0.050, 0.02), rect(x, y, 0.965, h - 0.030, h - 0.030, 0.02)], ["steel", "glass"], floor=False, cap=False)
    b.loft([rect(x, y, 0.955, h - 0.02, h - 0.02, 0.02), rect(x, y, 0.965, h + 0.020, h + 0.020, 0.025), rect(x, y, 1.115, h + 0.020, h + 0.020, 0.025), rect(x, y, 1.14, h - 0.01, h - 0.01, 0.025)], ["dark", "light", "light"], floor=False)
    for d in (-0.255, -0.085, 0.085, 0.255):
        b.box((x + d, y - h + 0.045, 0.892), (0.030, 0.030, 0.15), "light")
        b.box((x + h - 0.045, y + d, 0.892), (0.030, 0.030, 0.15), "light")
    b.box((x + h - 0.052, y - h + 0.052, 0.892), (0.050, 0.050, 0.15), "light")
    if damaged:
        with solid(b):
            b.loft([rect(x, y, 0.985, h - 0.015, h - 0.015, 0.02), rect(x, y, 1.06, h - 0.015, h - 0.015, 0.02)], "inside")
        b.beam((x - 0.10, y - 0.10, 1.08), (x + 0.30, y - 0.26, 1.22), 0.035, 0.03, "steel")
    else:
        # Lift house with a door, a round vent, a ball sensor.
        b.box((x - 0.02, y + 0.10, 1.185), (0.26, 0.20, 0.10), "white", taper=0.008)
        b.lathe((x + 0.19, y + 0.10, 1.135), [(0.062, 0.0, "steel"), (0.062, 0.085, "steel"), (0.045, 0.10, "steel"), (0.0, 0.10, "steel")], 10)
        b.lathe((x - 0.02, y + 0.10, 1.23), [(0.02, 0.0, "dark"), (0.02, 0.02, "dark"), (0.036, 0.045, "dark"), (0.02, 0.075, "dark"), (0.0, 0.08, "dark")], 8)
        b.box((x - 0.15, y - 0.17, 1.150), (0.14, 0.12, 0.03), "hatch", taper=0.012)
    for dx, dy, top in ((-0.20, 0.22, 1.36), (0.24, 0.24, 1.32)):
        b.tube([(x + dx, y + dy, 1.12), (x + dx, y + dy, top)], [0.016, 0.010], 5, "dark", cap=True)
    b.box((x - h - 0.02, y - 0.10, 1.04), (0.05, 0.10, 0.08), "steel", floor=True)
    if damaged:
        hole(b, "light", (x + 0.19, y - 0.12, 1.14), 0.23, (0, 0, -0.05), 5, 0.09)


def shape(b, variant):
    damaged = variant == "damaged"
    if damaged:
        b.bone = "skirt"
        with solid(b):
            b.loft([[(x, y, z) for x, y in shrink(OUTLINE, 0.04)] for z in (0.02, 0.03)], "inside")
        # Dark lining, seen through the holes from inside and outside.
        b.loft([[(x, y, z) for x, y in shrink(OUTLINE, 0.06)] for z in (0.02, TOP - 0.02)], "inside", floor=False, cap=False)
        b.loft([[(x, y, z) for x, y in shrink(OUTLINE, 0.07)][::-1] for z in (0.02, TOP - 0.02)], "inside", floor=False, cap=False)
    else:  # dark ground below the deck, seen through its opening during the buildup
        b.bone = "pit"
        b.face([b.bm.verts.new((x, y, 0.02)) for x, y in shrink(OUTLINE, 0.05)], "inside")
    platform(b, damaged)
    plinth(b)
    cabin(b, damaged)
    tanks(b, damaged)
    tower(b, damaged)
    if damaged:
        b.bone = "deck"
        # The front edge caved in between the cabin and the circle, a smaller bite at the back of the circle.
        hole(b, "deck rib dark skirt lip hatch", (-0.42, -1.55, 0.24), 0.36, (0, 0.02, -0.06), 7, 0.13, stretch=(1.2, 1.0, 1.0))
        hole(b, "deck rib dark skirt team lip", (0.90, 1.40, 0.26), 0.27, (0, -0.02, -0.06), 12, 0.12)
        for p, q in (((-0.80, -1.44, 0.21), (0.05, -1.66, 0.05)), ((-0.62, -1.24, 0.23), (-0.30, -1.80, 0.06)), ((-0.20, -1.22, 0.22), (-0.45, -1.74, 0.07))):
            b.beam(p, q, 0.045, 0.040, "steel")
        rng = random.Random(2)
        for x, y, s, part in ((-0.62, -1.86, 0.11, "deck"), (-0.10, -1.90, 0.08, "rib"), (0.20, -1.86, 0.07, "deck"), (1.36, 1.46, 0.09, "deck"), (1.52, 1.26, 0.07, "skirt"), (-0.80, 1.20, 0.07, "light")):
            b.box((x, y, (0.30 if part == "light" else 0.0) + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.17)
    prune(b, ("inside", "floor", "plinth", "pit"))


def arms(damaged):
    """(x, y, row) of every lamp of the cross that works."""
    cx, cy = CIRCLE
    out = [(cx, cy, len(STEPS))]
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        for row, d in enumerate(STEPS):
            if not (damaged and (dx, dy) in ((0, 1), (1, 0)) and row < 3):
                out.append((cx + dx * d, cy + dy * d, row))
    return out


def lights(b, damaged):
    for x, y, row in arms(damaged):
        size = 0.34 if row == len(STEPS) else 0.22
        b.glow((x, y, PAD + 0.006), (0, 0, 1), size, size * 0.9, row, up=(-0.7071, 0.7071, 0))


def grow(start, end):
    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    """Machine deck, the deck unfolds on the ground, the skirt lifts it, the machines come up and last the landing circle.
    Deck and skirt go up together: the skirt has no inner side."""

    def unfold(f):
        s = max(0.04, ramp(f, 1, 4.5, "smooth"))
        return (0, 0, 0), 0, (s, 1, 1)

    def lifted(f):
        return (0, 0, -(TOP - 0.055) * (1 - max(0.03, ramp(f, 4.5, 8.5, "smooth")))), 0, unfold(f)[2]

    circle = disc(14.5, 18)
    table = {"skirt": Bone((0.4, 0, 0), grow(4.5, 8.5)), "plinth": Bone((-1.46, 0, 0), grow(3, 5.5)), "deck": Bone((-0.98, 0, 0), lifted), "pit": Bone((-0.98, 0, 0), unfold), "cabin": Bone((0, 0, 0), late(1.5, 9, 13)), "dish": Bone((0, 0, 0), late(1.6, 13, 16)),
             "tower": Bone((0, 0, 0), late(1.6, 9.5, 14)), "tank 0": Bone((0, 0, 0), late(0.9, 7.5, 10)), "tank 1": Bone((0, 0, 0), late(0.9, 8.3, 11)), "floor": Bone((*CIRCLE, 0), lambda f: circle(f) if f > 14.5 else ((0, 0, -30.0), 0, (1, 1, 1)))}
    return 19, table


def number(text, u, v, high):
    """Stencil figure of the given height with its middle at u, v = 0; reads along +u."""
    from paint_lib import stamp, text_mask

    m = text_mask(text)
    wide = high * m.shape[1] / m.shape[0]
    return stamp(m, u / wide + 0.5, v / high + 0.5)


def emblem(t, sel, u, v, size):
    """GDI's sign: pale gold on a dark disc. u to the right and v upwards from its middle, in metres."""
    from paint_lib import gdi_disc, gdi_emblem, mix, rgb, stamp

    u, v = u / size + 0.5, v / size + 0.5
    ground = stamp(gdi_disc(), (u - 0.5) / 1.10 + 0.5, (v - 0.5) / 1.10 + 0.5)
    t.col[sel] = mix(t.col[sel], rgb(38, 31, 22), ground)
    t.col[sel] = mix(t.col[sel], rgb(236, 188, 76), stamp(gdi_emblem(), u, v))
    t.metal[sel] *= 1 - ground


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    cx, cy = CIRCLE
    r = np.hypot(x - cx, y - cy)
    plaster(t, t["deck"], ((112, 98, 62), (152, 134, 86)), 0.9, 0.0, 0.8)
    metal(t, t["skirt"], rgb(104, 98, 102), 1.0, 0.55, 0.45)
    plaster(t, t["rib"], ((158, 142, 104), (208, 192, 148)), 1.0, 0.8)
    plaster(t, t["sand"], ((128, 108, 68), (176, 152, 100)), 1.0, 1.0)
    plaster(t, t["light"], ((176, 160, 128), (222, 208, 176)), 1.0, 1.0)
    plaster(t, t["frame"], ((150, 142, 112), (196, 188, 154)), 1.0, 0.8)
    plaster(t, t["white"], ((190, 186, 176), (232, 230, 222)), 0.8, 0.6)
    plaster(t, t["band"], ((146, 76, 30), (190, 104, 42)), 0.8, 0.0)
    plaster(t, t["cooler"], ((92, 48, 24), (146, 82, 42)), 1.0, 0.5)
    team_paint(t, t["team"], 0.88, 0.68)
    metal(t, t["steel"], rgb(122, 122, 126), 1.0, 0.5, 0.55)
    metal(t, t["hatch"], rgb(82, 84, 84), 1.0, 0.6, 0.45)
    metal(t, t["dark"], rgb(46, 45, 47), 0.9, 0.6, 0.5)
    metal(t, t["lip"], rgb(36, 33, 32), 1.2, 0.55, 0.5)
    metal(t, t["hose"], rgb(58, 54, 52), 0.8, 0.6, 0.4)
    # Rim: streaks run down, darker towards the ground, a seam in every field.
    s = t["skirt"]
    run = noise(p[s], (13, 13, 1.5), 4, 24)
    t.col[s] *= (1 - 0.45 * step(0.48, 0.74, run))[:, None]
    t.col[s] = mix(t.col[s], rgb(150, 126, 82), 0.40 * step(0.56, 0.78, noise(p[s], (6, 6, 3), 4, 25)))
    grooves(t, s, step(0.012, 0.006, np.abs(z[s] - 0.055)), 0.5)
    # Deck: olive plates in several tones, stains, a line along its edge.
    s = t["deck"]
    u, v = x[s], y[s]
    t.ao[s] = np.maximum(t.ao[s], 0.55)
    edge = np.full(len(u), 9.0)
    for (x0, y0), (x1, y1) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        length = math.hypot(x1 - x0, y1 - y0)
        edge = np.minimum(edge, ((x1 - x0) * (v - y0) - (y1 - y0) * (u - x0)) / length)
    t.col[s] *= (1 + 0.10 * step(0.105, 0.095, edge))[:, None]
    grooves(t, s, step(0.012, 0.005, np.abs(edge - 0.10)) * (r[s] > RADIUS + 0.20), 0.55)
    ang = np.degrees(np.arctan2(v - cy, u - cx)) % 360
    for a0, a1, tone in ((200, 236, 0.80), (252, 300, 1.12), (318, 352, 0.86), (28, 62, 0.80), (100, 142, 1.10)):
        inside = (ang > a0) & (ang < a1) & (r[s] > RADIUS + 0.20) & (edge > 0.10)
        k = np.where(inside, tone, 1.0)
        t.col[s] *= k[:, None]
        for a in (a0, a1):
            grooves(t, s, step(0.010, 0.005, np.abs(np.radians(ang - a)) * r[s]) * (r[s] > RADIUS + 0.20) * (edge > 0.10), 0.5, 0.003)
    t.col[s] = mix(t.col[s], rgb(66, 56, 40), 0.50 * step(0.55, 0.78, noise(p[s], 2.6, 4, 41)))
    t.col[s] = mix(t.col[s], rgb(58, 50, 38), 0.55 * step(1.42, 1.16, r[s] + 0.25 * (noise(p[s], 3.0, 4, 43) - 0.5)) * noise(p[s], 6, 3, 44))
    # The pad's number at the corner next to the player, turned so that it reads from the game camera.
    q0, w0 = (u + v) / math.sqrt(2), (v - u) / math.sqrt(2)
    mark = number("01", q0 + 0.50, w0 + 1.34, 0.25) * (0.35 + 0.65 * step(0.30, 0.55, noise(p[s], 14, 3, 19)))
    t.col[s] = mix(t.col[s], rgb(196, 188, 158), 0.85 * mark)
    # Landing circle: rubber-black, the four short bars and the cross of lamps.
    s = t["floor"]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    u, v = x[s] - cx, y[s] - cy
    base = mix(rgb(18, 18, 20), rgb(36, 36, 38), noise(p[s], 2.0, 4, 6)) * (0.85 + 0.3 * noise(p[s], 24, 2, 7))[:, None]
    skid = step(0.62, 0.74, noise(p[s], (1.2, 7, 1), 3, 12)) * step(0.9, 0.4, r[s])
    base = mix(base, rgb(74, 72, 68), 0.45 * skid)
    ang = np.degrees(np.arctan2(v, u))
    bar = step(20, 19, np.abs((ang % 90) - 45)) * step(0.835, 0.845, r[s]) * step(0.930, 0.920, r[s])
    wear = 0.55 + 0.45 * step(0.30, 0.50, noise(p[s], 12, 3, 19))
    base = mix(base, rgb(196, 198, 200), 0.85 * bar * wear)
    track = np.minimum(np.abs(u), np.abs(v))
    base = mix(base, rgb(84, 86, 92), 0.8 * step(0.034, 0.028, track) * step(0.98, 0.96, r[s]))
    t.col[s], t.rough[s] = base, 0.8
    grooves(t, s, step(0.010, 0.005, np.abs(track - 0.034)) * step(0.98, 0.96, r[s]), 0.5, 0.004)
    dead = {(round(a, 3), round(c, 3)) for a, c, _ in arms(False)} - {(round(a, 3), round(c, 3)) for a, c, _ in arms(variant == "damaged")}
    for lx, ly, row in arms(False):
        size = 0.055 if row == len(STEPS) else 0.030
        spot = step(size, size - 0.008, np.hypot(x[s] - lx, y[s] - ly))
        alive = (round(lx, 3), round(ly, 3)) not in dead
        t.col[s] = mix(t.col[s], rgb(206, 208, 212) if alive else rgb(40, 40, 44), spot)
        if alive:
            t.glow[s] = mix(t.glow[s], rgb(92, 94, 100), spot)
        t.rough[s] = mix(t.rough[s], 0.3, spot)
    # Thin steel rim between the ring and the circle; grime where the ring meets the deck.
    s = t["steel"] & (r < RADIUS + 0.04) & (z > PAD - 0.01) & (z < PAD + 0.02)
    t.col[s] = mix(rgb(112, 112, 114), rgb(160, 160, 160), noise(p[s], 9, 3, 8))
    s = t["team"] & (np.abs(r - RADIUS - 0.10) < 0.09) & (z < PAD + 0.02)
    t.col[s] *= (1 - 0.35 * step(RADIUS + 0.12, RADIUS + 0.172, r[s] + 0.04 * (noise(p[s], 9, 3, 28) - 0.5)))[:, None]
    # Reflector of the radar: pale sheets between upright seams, darker in the middle of the trough.
    a, up, out = (np.array(v) for v in dish_axes())
    s = t["dish"]
    q = (p[s] - np.array(DISH)) / SMALL
    u, v = q @ a, q @ up
    plaster(t, s, ((188, 181, 160), (232, 225, 203)), 0.7, 0.4)
    t.col[s] *= (0.86 + 0.20 * step(0.0, 0.5, np.abs(u)))[:, None]
    grooves(t, s, line(u, 0.19, 0.015), 0.45, 0.003)
    grooves(t, s, step(0.012, 0.006, np.abs(np.abs(v) - 0.4 * HIGH)), 0.30, 0.002)
    # Windows and lamps.
    s = t["glass"]
    t.col[s], t.rough[s], t.metal[s] = mix(rgb(18, 23, 28), rgb(64, 78, 88), np.where(y[s] > 0, step(0.88, 0.97, z[s] + 0.05 * noise(p[s], 3, 2, 3)), step(0.47, 0.60, z[s] + 0.05 * noise(p[s], 3, 2, 3)))), 0.12, 0.2
    s = t["lamp"]
    t.col[s], t.rough[s] = rgb(250, 226, 168), 0.3
    t.glow[s] = rgb(230, 176, 92) if variant != "damaged" else np.where((y[s] < 0)[:, None], rgb(230, 176, 92), 0)
    # Light of the lamps on the wall below them.
    if variant != "damaged":
        for lx, ly in ((-1.52, 1.25), (-1.02, 1.25), (-0.90, 1.42), (-0.90, 1.78)):
            s = t["light"] & (z < 0.33) & (y > 1.0)
            d = np.hypot(x[s] - lx, y[s] - ly) / (0.05 + 0.55 * (0.36 - z[s]))
            t.glow[s] = np.maximum(t.glow[s], rgb(92, 72, 42) * (step(1.0, 0.2, d) * step(0.05, 0.33, z[s]))[:, None])
    # The tower: the emblem on both walls the player sees, a brown line through it, joints of the concrete, vents.
    tx, ty = TOWER
    mid = (FACE[0] + FACE[1]) / 2 + 0.005
    wall = t["light"] & (z > 0.45) & (z < FACE[1] + 0.001) & (y > 1.0)
    for face, u in ((wall & (n[:, 1] < -0.9), x - tx), (wall & (n[:, 0] > 0.9), y - ty)):
        uu, v = u[face], z[face] - mid
        t.col[face] = mix(t.col[face], rgb(112, 70, 50), 0.7 * step(0.012, 0.008, np.abs(v)) * (0.5 + 0.5 * noise(p[face], 20, 3, 9)))
        grooves(t, face, step(0.008, 0.004, np.abs(z[face] - 0.505)), 0.4, 0.003)
        emblem(t, face, uu, v, 0.275)
    s = t["light"] & (y > 1.0) & (z > 0.97) & (z < 1.10) & (np.abs(n[:, 2]) < 0.2)
    grooves(t, s, step(0.008, 0.004, np.abs(z[s] - 1.085)), 0.4, 0.003)
    s = t["light sand"] & (y > 1.0) & (z < 0.42) & (n[:, 0] > 0.8) & (x > -1.0)
    near = np.maximum(np.abs(y[s] - 1.60) - 0.09, np.abs(z[s] - 0.24) - 0.09)
    grooves(t, s, step(0.010, 0.004, np.abs(near)), 0.55)
    t.col[s] *= (1 - 0.35 * step(0.0, -0.008, near))[:, None]
    # Soot and rust below the openings of bunker, block and cabin.
    s = t["light sand"] & (np.abs(n[:, 2]) < 0.5)
    t.col[s] = mix(t.col[s], rgb(92, 66, 40), 0.42 * step(0.50, 0.74, noise(p[s], (14, 14, 1.6), 4, 27)))
    s = t["light"] & (y < -0.7) & (n[:, 0] > 0.9) & (z < 0.44)
    u, v = y[s] + 1.04, z[s] - 0.315
    grooves(t, s, step(0.010, 0.004, np.abs(np.maximum(np.abs(u) - 0.12, np.abs(v) - 0.075))), 0.55)
    grooves(t, s, line(v, 0.045, 0.020) * (np.abs(u) < 0.10) * (np.abs(v) < 0.06), 0.75, 0.008)
    s = t["hatch"]
    slats = np.where(np.abs(n[s, 1]) > 0.7, line(z[s], 0.055, 0.024), line(x[s] + 0.4 * y[s], 0.055, 0.020))
    grooves(t, s, slats * step(0.2, 0.5, t.ao[s]), 0.6, 0.006)
    for tx, ty in TANKS:
        s = t["team"] & (np.abs(y - ty) < 0.30) & (z > 0.24) & (x < -0.80)
        grooves(t, s, step(0.010, 0.005, np.abs(np.abs(x[s] - tx) - 0.25)), 0.45, 0.003)
        t.col[s] *= (1 - 0.30 * step(0.52, 0.76, noise(p[s], (12, 12, 1.8), 4, 28)) * step(0.72, 0.40, z[s]))[:, None]
    s = t["inside"]
    t.col[s], t.rough[s] = rgb(20, 19, 18) * (0.6 + 0.8 * noise(p[s], 5, 3, 9))[:, None], 0.95
    torn(t, t["torn"])
    dirt(t, t["skirt rib dark light sand cooler frame"], 0.22, 0.45)
    if variant == "damaged":
        w = [(-0.42, -1.55, 0.24, 0.52, 0.8), (0.90, 1.40, 0.26, 0.42, 0.75), (TOWER[0] + 0.19, TOWER[1] - 0.14, 1.12, 0.34, 0.8), (TANKS[1][0] + 0.17, TANKS[1][1] - 0.14, 0.67, 0.25, 0.75), (0.95, 0.55, PAD, 0.42, 0.5)]
        wounds(t, t["deck skirt rib sand light team floor"], w, 0.8)
        gaps = [tuple(np.array(DISH) + SMALL * (a * u * WIDE + up * v)) for u, v in ((-0.28, 0.07), (0.86, 0.02))]
        wounds(t, t["dish"], [(*gaps[0], 0.23, 0.7), (*gaps[1], 0.17, 0.7)], 0.8)
