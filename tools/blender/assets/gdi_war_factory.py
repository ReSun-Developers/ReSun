"""GDI War Factory (GAWEAP), 4x3 cells. Vehicles leave towards +X.

Rebuilt after Westwood's render, part by part, at the size of the sprite: a low, wide building. A polished steel drum is the
door, between two thick notched cheeks of sand-coloured plates; on the left a slope of slats in a dark frame; on the deck
two plate-covered crates and a row of lamps; behind it one long shell, a single cross-section pulled from the rear edge to
the frame of the deck: a raised armoured part in the owner's colour that falls to the roof with the two fans, with a dark
pipe sunk into a groove across all of it, on a lower block with vents and pipes; a long annex with an open end on the far side. The door is a model of its own: three curved leaves slide into each other
under the deck and take the slats below them along, so the way out is as wide as the drum and 1.35 m high."""
import math

from buildup_poses import Bone, late, mix, ramp
from gdi_construction_yard import bevelled, groove, holed, prune, ragged, solid, strip, unroll

NAME = "gdi_war_factory"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_war_factory_art.tres"
SIZE = {"": 2048, "damaged": 2048, "door": 512}
VARIANTS = ("", "damaged", "door")
PARTS = ["team", "sand", "gold", "brown", "steel", "frame", "deck", "floor", "inner", "dark", "door", "slat", "rim", "lamp", "red", "locker", "blade", "stone", "strip", "torn"]
BEVEL = 0.012
SHARP = 28.0

Y0, Y1 = -1.08, 1.08  # the door
CHEEK = 0.42  # thickness of the side pieces
AX, AZ, R = -0.95, 0.60, 0.90  # axis and radius of the drum
FRONT = AX + R
BACK, SOUTH, NORTH = -2.52, -1.40, 1.48  # the hall
DECK = 1.56
FRAME_X = (-2.30, -1.02)
FOOT, KNEE = (-2.86, 0.08), (-1.52, DECK + 0.055)
LO, HI = (-2.76, 0.12), (-1.60, DECK - 0.09)  # the slats between the struts
SLOPE = math.hypot(HI[0] - LO[0], HI[1] - LO[1])
BAND = (0.56, 0.84)  # the lighter band across the slats
LAMPS = [-0.98 + 0.655 * i for i in range(5)]
LAMP_Z = DECK + 0.30
FANS = [(-3.49, -0.01), (-3.49, 1.05)]
# The shell of the rear. SECTION: its outline in (y, z) without the plates, from the lower edge in the south over the slanted
# face, the flat top and the small slope to the roof with the fans, up to the north edge. The same along the whole length.
REAR, SHELL_FRONT = -3.90, -2.41
ROOF = 1.65
SECTION = [(-1.72, 1.17), (-1.365, 1.745), (-0.69, 1.765), (-0.38, ROOF), (1.46, ROOF)]
GROOVE = (-3.15, -2.99)  # in x; the pipe lies in it
PIPE_X, PIPE_R, SINK = -3.07, 0.06, 0.07
STEP = 1.34  # height of the low piece at the north end, where the pipe goes in
CRATES = (-0.20, 0.60)
LEAVES, SLATS = 3, 4
SLAT = (AZ - 0.05) / SLATS
# The slats begin right below the rim of the lowest leaf and lean forward, so the drum runs on into them and their foot
# stands near the front of the cheeks. LAP: how far each one lies behind the one above; HANG: its height along the slope.
LEAN, SILL, LAP = 17.0, (AX + R - 0.018, AZ - 0.008), 0.016
HANG = (SILL[1] - 0.052 - SLATS * LAP * math.sin(math.radians(LEAN))) / math.cos(math.radians(LEAN)) / SLATS

CHASE = {"seconds": 3.6, "steps": 8, "row_delay": 1, "energy": 2.6, "warm": (0.9, 0.9, 0.85), "flash": (1.0, 1.0, 1.0), "pale": (0.9, 0.92, 1.0),
         "flare": (0.7, 0.75, 0.9), "deep": (0.4, 0.45, 0.6)}

PAD = [(-4.0, -2.35), (-2.68, -2.35), (-2.68, -3.0), (2.42, -3.0), (4.0, -1.2), (4.0, 1.55), (2.05, 3.0), (-4.0, 3.0)]


def quad(b, pts, part, toward):
    """Face that looks along `toward`, whatever the order of its corners."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


def raised(b, pts, toward, lift, part, cut=0.014, sink=0.012):
    """Armour plate on a surface: a flat convex outline, `lift` thick, with a chamfered rim and no back."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, toward) < 0:
        p, n = p[::-1], -n
    n /= np.linalg.norm(n)
    c = sum(p) / len(p)
    top = []
    for i, q in enumerate(p):
        a, d = p[i - 1] - q, p[(i + 1) % len(p)] - q
        a, d = a / np.linalg.norm(a), d / np.linalg.norm(d)
        inward = a + d
        inward = inward / max(0.2, np.linalg.norm(np.cross(a, d)))
        if np.dot(inward, c - q) < 0:
            inward = (c - q) / np.linalg.norm(c - q)
        top.append(q + inward * cut + n * lift)
    lo, hi = [b.bm.verts.new(q - n * sink) for q in p], [b.bm.verts.new(q) for q in top]
    m = len(p)
    for i in range(m):
        b.face((lo[i], lo[(i + 1) % m], hi[(i + 1) % m], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def mosaic(b, at, toward, u0, u1, v0, v1, size, seed, parts, fill=0.75, lift=(0.008, 0.024), gap=0.006):
    """Covers a rectangle of the plane at(u, v) with single plates of uneven size and thickness; `fill` is the share that
    carries one, the rest shows the wall between them."""
    import random

    rng = random.Random(seed)

    def cut(a0, a1, c0, c1):
        w, h = a1 - a0, c1 - c0
        if max(w / 1.4, h) < size * rng.uniform(0.75, 1.5):
            part, up, there = rng.choice(parts), rng.uniform(*lift), rng.random() < fill
            if there and min(w, h) > 5 * gap:
                raised(b, [at(a0 + gap, c0 + gap), at(a1 - gap, c0 + gap), at(a1 - gap, c1 - gap), at(a0 + gap, c1 - gap)], toward, up, part, min(0.010, up * 0.7), 0.004)
            return
        k = rng.uniform(0.32, 0.68)
        if w / 1.4 > h:
            cut(a0, a0 + w * k, c0, c1)
            cut(a0 + w * k, a1, c0, c1)
        else:
            cut(a0, a1, c0, c0 + h * k)
            cut(a0, a1, c0 + h * k, c1)

    cut(u0, u1, v0, v1)


def bar(b, line, x, half, out, inn, part):
    """Bar of the frame in a plane x = const, along a line of (y, z)."""
    with b.at(rot=(0, 0, 90)):
        strip(b, line, -x - half, -x + half, out, inn, part)


def polar(r, a):
    return AX + r * math.cos(math.radians(a)), AZ + r * math.sin(math.radians(a))


def curved(b, a0, a1, r0, r1, ya, yb, part, segs=3, cut=0.02):
    """Thick plate bent around the axis of the door."""
    rings = []
    for i in range(segs + 1):
        a = mix(a0, a1, i / segs)
        rings.append([(polar(r, a)[0], y, polar(r, a)[1]) for r, y in ((r0, ya), (r0, yb), (r1 - cut, yb), (r1, yb - cut), (r1, ya + cut), (r1 - cut, ya))])
    with solid(b):
        b.loft(rings, part)


def hall(b):
    b.bone = "hall"
    z0, z1 = 0.05, DECK - 0.02
    # Outside; the front is closed by the cheeks and the door.
    quad(b, [(BACK, SOUTH, 0), (-0.98, SOUTH, 0), (-0.98, SOUTH, z1), (BACK, SOUTH, z1)], "brown", (0, -1, 0))
    quad(b, [(BACK, NORTH, 0), (-0.98, NORTH, 0), (-0.98, NORTH, z1), (BACK, NORTH, z1)], "brown", (0, 1, 0))
    # Inside. Nothing reaches into the way of the vehicles: |y| < 1.07.
    back, front, w0, w1, top = BACK + 0.08, -0.95, Y0 - 0.14, Y1 + 0.14, DECK - 0.04
    quad(b, [(back, w0, z0), (back, w1, z0), (back, w1, top), (back, w0, top)], "inner", (1, 0, 0))
    quad(b, [(back, w0, z0), (front, w0, z0), (front, w0, top), (back, w0, top)], "inner", (0, 1, 0))
    quad(b, [(back, w1, z0), (front, w1, z0), (front, w1, top), (back, w1, top)], "inner", (0, -1, 0))
    quad(b, [(back, w0, top), (-1.0, w0, top), (-1.0, w1, top), (back, w1, top)], "inner", (0, 0, -1))
    quad(b, [(back, w0, z0 + 0.004), (front, w0, z0 + 0.004), (front, w1, z0 + 0.004), (back, w1, z0 + 0.004)], "deck", (0, 0, 1))
    for y, k in ((w0, 1), (w1, -1)):
        for x in (-2.30, -1.75, -1.20):
            b.box((x, y + 0.065 * k, (z0 + top) / 2), (0.12, 0.13, top - z0), "steel")
        b.box((-1.72, y + 0.03 * k, 1.02), (1.30, 0.03, 0.05), "strip", floor=True)
        b.box((-1.47, y + 0.05 * k, 0.45), (0.34, 0.10, 0.60), "gold", taper=0.02)
    b.box((back + 0.02, 0, 0.62), (0.04, 1.50, 1.10), "steel", taper=0.01)
    b.box((back + 0.02, 0, 1.28), (0.04, 0.90, 0.06), "strip", floor=True)


def cheek(b, name, ya, yb, outer):
    """Side piece that carries the drum: a notched arch of separate thick plates over a dark core, on a wide sloping foot."""
    b.bone = name
    s = -1 if outer < 0 else 1
    core = [(-1.0, 0.03), (0.0, 0.03), (0.0, 0.62)] + [polar(0.95, a) for a in (14, 28, 42, 56, 70)] + [(-0.72, 1.50), (-1.0, 1.52)]
    lo, hi = (ya + 0.03, yb) if s < 0 else (ya, yb - 0.03)
    bevelled(b, core, "y", lo, hi, "brown", 0.02, 0.02)
    # Shoulder beside the deck, in two steps.
    bevelled(b, [(-1.0, 1.20), (-0.60, 1.20), (-0.60, 1.50), (-0.70, 1.64), (-1.0, 1.64)], "y", ya, yb, "sand", 0.035, 0.03)
    raised(b, [(-0.96, ya + 0.05, 1.64), (-0.73, ya + 0.05, 1.64), (-0.73, yb - 0.12, 1.64), (-0.96, yb - 0.12, 1.64)], (0, 0, 1), 0.035, "gold")
    # The arch: three plates of different thickness with gaps between them.
    curved(b, 50, 66, 0.90, 1.05, ya + 0.02, yb - 0.02, "brown", 2)
    curved(b, 28, 48, 0.90, 1.09, ya, yb, "sand", 3)
    curved(b, 3, 26, 0.90, 1.04, ya + 0.015, yb - 0.015, "sand", 3)
    mid = (ya + yb) / 2
    for a in (32, 38, 44):
        x, z = polar(1.088, a)
        with b.at(loc=(x, mid, z), rot=(0, 90 - a, 0)):
            b.box((0, 0.0, 0.006), (0.055, 0.25, 0.024), "dark", taper=0.006)
    # Foot.
    bevelled(b, [(-0.08, 0.05), (0.40, 0.05), (0.43, 0.16), (0.17, 0.70), (-0.08, 0.74)], "y", ya + 0.02, yb - 0.02, "sand", 0.04, 0.035)
    slant = lambda t, w=0.0: (mix(0.43, 0.17, t) + 0.0 * w, mix(0.16, 0.70, t))  # noqa: E731
    (x0, z0), (x1, z1) = slant(0.42), slant(0.93)
    raised(b, [(x0, ya + 0.08, z0), (x0, yb - 0.17, z0), (x1, yb - 0.17, z1), (x1, ya + 0.08, z1)], (1, 0, 0.5), 0.028, "gold")
    (x0, z0), (x1, z1) = slant(0.08), slant(0.36)
    raised(b, [(x0, ya + 0.06, z0), (x0, yb - 0.06, z0), (x1, yb - 0.06, z1), (x1, ya + 0.06, z1)], (1, 0, 0.5), 0.02, "brown")
    b.box((0.20, mid, 0.075), (0.52, CHEEK + 0.03, 0.06), "steel", taper=0.01)
    for i in range(6):
        b.box((0.455, ya + 0.05 + (CHEEK - 0.10) * i / 5, 0.075), (0.05, 0.034, 0.055), "dark", taper=0.006)
    # Plates on the outer face.
    side = (0, s, 0)
    y = ya + 0.03 if s < 0 else yb - 0.03
    raised(b, [(-0.94, y, 0.86), (-0.50, y, 0.86), (-0.50, y, 1.15), (-0.94, y, 1.15)], side, 0.035, "sand")
    raised(b, [(-0.46, y, 0.80), (-0.12, y, 0.80), (-0.22, y, 1.12), (-0.40, y, 1.28), (-0.46, y, 1.28)], side, 0.028, "gold")
    raised(b, [(-0.94, y, 0.10), (-0.60, y, 0.10), (-0.60, y, 0.80), (-0.94, y, 0.80)], side, 0.02, "brown")
    raised(b, [(-0.55, y, 0.10), (-0.10, y, 0.10), (-0.10, y, 0.74), (-0.55, y, 0.74)], side, 0.032, "sand")
    if s < 0:
        mosaic(b, lambda u, v: (u, y - 0.032, v), side, -0.55, -0.10, 0.10, 0.74, 0.20, 4, ("sand", "gold", "brown", "sand"), 0.5, (0.006, 0.014))
        mosaic(b, lambda u, v: (u, y - 0.035, v), side, -0.92, -0.52, 0.87, 1.14, 0.18, 9, ("sand", "brown", "gold"), 0.6, (0.006, 0.014))
        mosaic(b, lambda u, v: (u, ya, v), side, -0.95, -0.64, 1.23, 1.55, 0.17, 2, ("sand", "gold", "brown"), 0.8, (0.006, 0.016))
        for z in (0.24, 0.32, 0.40):
            b.box((-0.77, y - 0.02, z), (0.24, 0.03, 0.035), "dark", taper=0.004, floor=True)
    # Plates across the arch.
    for i, (a0, a1, r) in enumerate(((51.5, 57.5, 1.05), (58.5, 65, 1.05), (4.5, 12, 1.04), (13, 24.5, 1.04))):
        rng = (0.36, 0.62, 0.45, 0.58)[i]
        for u0, u1, part, up in ((0.03, rng - 0.012, ("gold", "sand", "brown", "sand")[i], 0.016), (rng + 0.012, 0.97, ("sand", "brown", "sand", "brown")[i], 0.010)):
            (xa, za), (xb, zb) = polar(r - 0.001, a0), polar(r - 0.001, a1)
            va, vb = mix(ya + 0.03, yb - 0.03, u0), mix(ya + 0.03, yb - 0.03, u1)
            m = math.radians((a0 + a1) / 2)
            raised(b, [(xa, va, za), (xa, vb, za), (xb, vb, zb), (xb, va, zb)], (math.cos(m), 0, math.sin(m)), up, part, 0.008)
    # Dark lip around the drum.
    inner = yb if s < 0 else ya
    curved(b, 0, 92, 0.86, 0.935, *sorted((inner - 0.01 * s, inner + 0.045 * s)), "frame", 8, 0.008)
    b.box((FRONT - 0.02, inner + 0.018 * s, 0.32), (0.08, 0.055, 0.60), "frame")


def slope(b, damaged):
    """Slats between the two struts, with a lighter band and the board under the deck."""
    b.bone = "slope"
    xa, xb = FRAME_X[0] + 0.07, FRAME_X[1] - 0.07
    lo, hi, d = LO, HI, SLOPE
    if not damaged:
        with solid(b):
            b.loft([[(x, -2.58, 0.03), (x, SOUTH + 0.02, 0.03), (x, SOUTH + 0.02, HI[1] - 0.07), (x, -1.62, HI[1] - 0.13)] for x in (xa, xb)], "deck")
    # Inside the struts: closes the slit between them and the slope.
    for x in (xa, xb):
        with solid(b):
            b.loft([[(x + dx, -2.80, 0.03), (x + dx, -2.50, 0.03), (x + dx, -1.46, HI[1] - 0.10), (x + dx, -1.60, HI[1] + 0.02)] for dx in (-0.012, 0.012)], "brown")
    uy, uz = (hi[0] - lo[0]) / d, (hi[1] - lo[1]) / d

    def on(u, v, w):
        return u, lo[0] + uy * v - uz * w, lo[1] + uz * v + uy * w

    def slats(v0, v1, count):
        """Boards that overlap like roof tiles."""
        h = (v1 - v0) / count
        line = [(v0, -0.06)]
        for i in range(count):
            line += [(v0 + h * i, 0.022), (v0 + h * (i + 1), 0.0)]
        line.append((v1, -0.06))
        with solid(b):
            b.loft([[on(x, v, w) for v, w in line] for x in (xa, xb)], "team")

    def plate(v0, v1, up, part, cut=0.02, side=0.0):
        raised(b, [on(xa + side, v0, 0), on(xb - side, v0, 0), on(xb - side, v1, 0), on(xa + side, v1, 0)], (0, -1, 1), up, part, cut)

    end = d - 0.24
    slats(0.0, BAND[0] + 0.02, 8)
    if damaged:
        holed(b, on, [(xa, BAND[1] - 0.02), (xb, BAND[1] - 0.02), (xb, end + 0.02), (xa, end + 0.02)], ragged(xa + 0.14, xb - 0.16, 0.90, 1.44, 11, 5, 0.34), "team", 0.05, 0.34)
        for x, v in ((-1.95, 0.86), (-1.55, 0.94)):
            b.beam(on(x, v, -0.18), on(x + 0.10, v + 0.66, -0.05), 0.045, 0.045, "steel")
        plate(BAND[0], BAND[1], 0.03, "team", 0.012, 0.0)
        raised(b, [on(xa + 0.30, BAND[0] + 0.05, 0.03), on(xa + 0.72, BAND[0] + 0.02, 0.03), on(xa + 0.68, BAND[1] + 0.02, 0.03), on(xa + 0.34, BAND[1] - 0.01, 0.03)],
               (0, -1, 1), 0.02, "steel")
    else:
        slats(BAND[1] - 0.02, end + 0.02, 10)
        plate(BAND[0], BAND[1], 0.045, "team", 0.02, 0.0)
        for u0, u1 in ((0.05, 0.34), (0.40, 0.80), (0.86, 1.10)):
            raised(b, [on(xa + u0, BAND[0] + 0.03, 0.045), on(xa + u1, BAND[0] + 0.03, 0.045), on(xa + u1, BAND[1] - 0.03, 0.045), on(xa + u0, BAND[1] - 0.03, 0.045)],
                   (0, -1, 1), 0.014, "team", 0.01)
    plate(end, d - 0.07, 0.075, "sand", 0.02, 0.02)
    plate(d - 0.08, d + 0.04, 0.02, "dark", 0.01)
    plate(-0.05, 0.02, 0.045, "dark", 0.015)


def frame(b):
    """Two struts with the rims of the deck."""
    k, h = KNEE
    for i, x in enumerate(FRAME_X):
        b.bone = f"strut {i}"
        bar(b, [FOOT, (mix(FOOT[0], k, 0.94), mix(FOOT[1], h, 0.94))], x, 0.090, 0.075, 0.095, "frame")
        b.box((x, FOOT[0] + 0.015, 0.09), (0.32, 0.25, 0.12), "stone", taper=0.03)
        with solid(b):
            b.loft([[(x + dx, u, v) for u, v in ((k - 0.11, h - 0.13), (k + 0.16, h - 0.13), (k + 0.16, h + 0.085), (k + 0.0, h + 0.085), (k - 0.07, h + 0.03))] for dx in (-0.10, 0.10)], "frame")
        b.bone = f"rim {i}"
        bar(b, [(k, h), (NORTH + 0.03, h)], x, 0.085, 0.075, 0.10, "frame")
    b.bone = "deck"
    xm, width = (FRAME_X[0] + FRAME_X[1]) / 2, FRAME_X[1] - FRAME_X[0]
    b.box((xm, k + 0.03, h - 0.01), (width, 0.13, 0.15), "frame", taper=0.012)
    b.box((xm, NORTH - 0.03, h - 0.01), (width, 0.12, 0.15), "frame", taper=0.012)
    b.box((FRAME_X[1] + 0.04, (Y0 + Y1) / 2 + 0.03, DECK - 0.075), (0.12, NORTH - SOUTH - 0.10, 0.10), "dark", floor=True)


def crate(b, y, broken):
    """Long housing across the deck, all of single plates; its front end slopes down to the door."""
    from asset_lib import rect

    x0, x1, z0, z1, w0, w1 = -2.47, -1.12, DECK - 0.02, DECK + 0.43, 0.215, 0.125
    lean = 0.34  # of the front end
    rings = [rect((x0 + x1) / 2, y, z0, (x1 - x0) / 2, w0), rect((x0 + x1) / 2, y, z0 + 0.09, (x1 - x0) / 2, w0),
             [(x0 + 0.05, y - w1, z1), (x1 - lean, y - w1, z1), (x1 - lean, y + w1, z1), (x0 + 0.05, y + w1, z1)]]
    if broken:
        b.loft(rings, "brown", cap=False, floor=False)
        holed(b, lambda u, v, w: (u, v, z1 + w), [(p[0], p[1]) for p in rings[-1]], ragged(-2.18, -1.62, y - 0.10, y + 0.10, 4, 4, 0.30), "sand", 0.05, 0.30)
        b.beam((-1.98, y, DECK + 0.16), (-1.78, y + 0.03, DECK + 0.56), 0.04, 0.04, "steel")
    else:
        b.loft(rings, "brown", floor=False)

    def side(u, v):
        """Point on the face towards the player: u along the housing, v from its foot (0) to the top (1)."""
        xa, xb = mix(x0, x0 + 0.05, v), mix(x1, x1 - lean, v)
        return mix(xa, xb, u), y - mix(w0, w1, v), mix(z0 + 0.09, z1, v)

    for u0, u1, v0, v1, part, lift in ((0.02, 0.24, 0.05, 0.97, "sand", 0.022), (0.27, 0.52, 0.36, 0.97, "brown", 0.030), (0.27, 0.52, 0.04, 0.32, "sand", 0.016),
                                       (0.55, 0.76, 0.05, 0.97, "sand", 0.024), (0.79, 0.98, 0.05, 0.94, "gold", 0.020)):
        if broken and u0 == 0.27:
            continue
        raised(b, [side(u0, v0), side(u1, v0), side(u1, v1), side(u0, v1)], (0, -1, 0.3), lift, part, 0.012)
    if not broken:
        for xa, xb, part, lift in ((x0 + 0.07, -2.20, "sand", 0.02), (-2.17, -1.82, "brown", 0.012), (-1.79, x1 - lean - 0.02, "gold", 0.03)):
            raised(b, [(xa, y - w1 + 0.015, z1), (xb, y - w1 + 0.015, z1), (xb, y + w1 - 0.015, z1), (xa, y + w1 - 0.015, z1)], (0, 0, 1), lift, part, 0.012)

    def nose(u, v):
        return mix(x1, x1 - lean, v), y + (2 * u - 1) * mix(w0, w1, v), mix(z0 + 0.09, z1, v)

    raised(b, [nose(0.06, 0.05), nose(0.94, 0.05), nose(0.90, 0.60), nose(0.10, 0.60)], (1, 0, 0.6), 0.03, "gold", 0.015)
    raised(b, [nose(0.12, 0.66), nose(0.88, 0.66), nose(0.86, 0.97), nose(0.14, 0.97)], (1, 0, 0.6), 0.02, "sand", 0.012)


def deck(b, damaged):
    b.bone = "deck"
    xm = (FRAME_X[0] + FRAME_X[1]) / 2
    b.box((xm, (SOUTH + NORTH) / 2, DECK - 0.03), (1.30, NORTH - SOUTH, 0.06), "deck")
    # Beams from the front to the back, sheets between them.
    for y in (-0.56, 0.20, 1.02):
        b.box((xm, y, DECK + 0.03), (1.26, 0.09, 0.09), "frame", taper=0.015)
    for x0, x1, y0, y1, part in ((-2.18, -1.62, -1.36, -0.66, "deck"), (-1.58, -1.12, -1.36, -0.66, "steel"), (-2.18, -1.12, 1.10, 1.34, "deck")):
        raised(b, [(x0, y0, DECK), (x1, y0, DECK), (x1, y1, DECK), (x0, y1, DECK)], (0, 0, 1), 0.018, part)
    b.box((-2.08, -0.98, DECK + 0.05), (0.22, 0.30, 0.09), "gold", taper=0.02)
    b.box((-1.36, -1.18, DECK + 0.04), (0.26, 0.16, 0.07), "dark", taper=0.015)
    for y in (0.075, 0.115, 0.845, 0.885):  # grating between the beams
        b.box((xm - 0.05, y + 0.02, DECK + 0.012), (1.15, 0.018, 0.024), "steel", taper=0.003)
    for x in (-2.14, -1.94, -1.74):
        b.box((x, 1.315, DECK + 0.03), (0.10, 0.08, 0.06), "dark", taper=0.01)
    b.tube([(-2.18, -1.26, DECK + 0.04), (-1.60, -1.26, DECK + 0.04), (-1.52, -1.34, DECK + 0.04), (-1.14, -1.34, DECK + 0.04)], 0.022, 5, "dark")
    b.tube([(-1.12, 1.20, DECK + 0.06), (-1.75, 1.20, DECK + 0.06), (-2.24, 1.14, DECK + 0.06)], 0.045, 6, "steel", cap=True)
    for i, y in enumerate(CRATES):
        b.bone = f"house {i}"
        crate(b, y, damaged and i == 1)
    b.bone = "deck"
    # Red lamps on sticks beside the first housing.
    for x in (-2.18, -1.72, -1.26):
        b.lathe((x, -0.50, DECK + 0.05), [(0.022, 0, "dark"), (0.022, 0.18, "red"), (0.040, 0.20, "red"), (0.034, 0.26, "red"), (0, 0.28, "red")], 7)
    # Floodlights over the door, on yellow brackets.
    b.bone = "lamps"
    for y in LAMPS:
        b.box((FRAME_X[1] + 0.105, y - 0.02, DECK - 0.02), (0.035, 0.11, 0.24), "gold", floor=True, taper=0.006)
        b.box((FRAME_X[1] + 0.02, y, DECK + 0.165), (0.07, 0.07, 0.10), "steel", taper=0.008)
        with b.at(loc=(FRAME_X[1] + 0.03, y, LAMP_Z), rot=(0, 78, 0)):
            b.lathe((0, 0, 0), [(0, -0.12, "dark"), (0.060, -0.12, "dark"), (0.085, -0.03, "steel"), (0.100, 0.02, "dark"), (0.100, 0.08, "dark"), (0.078, 0.08, "lamp"), (0, 0.10, "lamp")], 10)


def offset(line, by):
    """An open line of (y, z) moved to its left side (outwards for SECTION) by the same distance everywhere."""
    dirs = []
    for (ya, za), (yb, zb) in zip(line, line[1:]):
        d = math.hypot(yb - ya, zb - za)
        dirs.append(((yb - ya) / d, (zb - za) / d))
    out = []
    for (y, z), (ux, uy), (vx, vy) in zip(line, dirs[:1] + dirs, dirs + dirs[-1:]):
        k = by / (1 + ux * vx + uy * vy)
        out.append((y - (uy + vy) * k, z + (ux + vx) * k))
    return out


def extruded(b, line, x0, x1, parts, cap, cut=0.02, skip=()):
    """The closed outline `line` of (y, z), pulled from x0 to x1, with chamfered rims. parts: one per side of the outline;
    skip: sides that are left open between the rims."""
    n = len(line)
    ring = lambda pts, x: [b.bm.verts.new((x, y, z)) for y, z in pts]  # noqa: E731
    small = [(y, z) for y, z in inset(line[::-1], cut)][::-1]
    rows = [ring(small, x0), ring(line, x0 + cut), ring(line, x1 - cut), ring(small, x1)]
    with solid(b):
        for k in range(3):
            for i in range(n):
                j = (i + 1) % n
                b.face((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]), parts[i])
                if parts[i] != parts[i - 1] or k == 1:
                    b._seam(rows[k][i], rows[k + 1][i])
        for row in (rows[0], rows[-1]):
            b.face(row, cap)
            for i in range(n):
                b._seam(row[i], row[(i + 1) % n])
    if skip:
        gone = [b.bm.faces.get((rows[1][i], rows[1][(i + 1) % n], rows[2][(i + 1) % n], rows[2][i])) for i in skip]
        for f in gone:
            b.bm.faces.remove(f)


def sheet(b, at, outline, toward, part, torn=()):
    """Flat piece with a free outline of (u, v), concave if need be; at the edges between the points numbered in `torn` it shows its
    thickness."""
    import numpy as np

    pts = [np.array(at(u, v), float) for u, v in outline]
    n = sum(np.cross(p - pts[0], q - pts[0]) for p, q in zip(pts[1:], pts[2:]))
    n /= np.linalg.norm(n)
    if np.dot(n, toward) < 0:
        n = -n
        flip = True
    else:
        flip = False
    verts = [b.bm.verts.new(p) for p in pts]
    b.face(verts[::-1] if flip else verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])
    mid = sum(pts[i] for i in torn) / len(torn)
    for i, j in zip(torn, torn[1:]):
        quad(b, [pts[i], pts[j], pts[j] - n * 0.06, pts[i] - n * 0.06], "torn", mid - (pts[i] + pts[j]) / 2)


def rounded(line, r):
    """Line with its corners cut, so that a tube along it bends in two steps."""
    out = [line[0]]
    for p, q, s in zip(line, line[1:], line[2:]):
        for o in (p, s):
            d = math.hypot(o[0] - q[0], o[1] - q[1])
            k = min(r / d, 0.45)
            out.append((mix(q[0], o[0], k), mix(q[1], o[1], k)))
    return out + [line[-1]]


def shell(b, damaged):
    """One cross-section from the rear edge to the frame of the deck, cut only by the groove of the pipe."""
    team = ["team"] * 3
    # In the hall and over its roof there is no room: the piece before the groove is a thick hood, the others reach the ground.
    foot = [(1.46, 0.0), (-1.45, 0.0), (-1.45, 1.08), (-1.64, 1.08)]
    rest = ["brown"] * 4 + ["dark", "dark"]
    hole = damaged and (0, 1)
    extruded(b, SECTION + foot, REAR, GROOVE[0], team + rest, "dark", 0.025, hole or ())
    low = offset(SECTION, -SINK)
    low[0] = (low[0][0] + 0.02, 1.10)
    low[-1] = (1.25, low[-1][1])
    extruded(b, low + [(1.25, 0.0), (-1.45, 0.0), (-1.45, 1.08)], GROOVE[0] - 0.01, GROOVE[1] + 0.01, ["dark"] * 8, "dark", 0.004)
    front = SECTION[:-1] + [(1.22, ROOF)]
    extruded(b, front + [(1.22, 1.54), (-1.43, 1.54), (-1.43, 1.08), (-1.64, 1.08)], GROOVE[1], SHELL_FRONT, team + rest, "dark", 0.025)
    b.box(((GROOVE[0] + SHELL_FRONT) / 2, 1.39, STEP - 0.12), (SHELL_FRONT - GROOVE[0], 0.32, 0.24), "brown", taper=0.02)
    raised(b, [(-2.94, 1.25, STEP), (-2.45, 1.25, STEP), (-2.45, 1.52, STEP), (-2.94, 1.52, STEP)], (0, 0, 1), 0.02, "sand")

    def face(i, x, t):
        (ya, za), (yb, zb) = SECTION[i], SECTION[i + 1]
        return x, mix(ya, yb, t), mix(za, zb, t)

    out = ((0, -1, 0.6), (0, 0, 1), (0, 0.3, 1))
    r0, r1, f0, f1 = REAR + 0.045, GROOVE[0] - 0.035, GROOVE[1] + 0.035, SHELL_FRONT - 0.035
    # Armour plates with gaps between them: (side of the outline, x from, to, along the side from, to, thickness).
    plates = [(0, r0, -3.55, 0.05, 0.36, 0.035), (0, -3.51, r1, 0.05, 0.36, 0.028), (0, r0, r1, 0.68, 0.965, 0.035),
              (1, r0, -3.50, 0.035, 0.94, 0.035), (1, -3.46, r1, 0.035, 0.52, 0.028), (1, -3.46, r1, 0.57, 0.94, 0.036),
              (2, r0, r1, 0.08, 0.86, 0.022),
              (0, f0, f1, 0.05, 0.50, 0.030), (0, f0, f1, 0.56, 0.965, 0.035), (1, f0, f1, 0.035, 0.62, 0.035), (1, f0, f1, 0.67, 0.94, 0.028),
              (2, f0, f1, 0.08, 0.86, 0.022)]
    if damaged:
        plates[:6] = [(0, r0, -3.62, 0.05, 0.27, 0.035), (0, -3.58, r1, 0.05, 0.22, 0.028), (1, r0, r1, 0.74, 0.95, 0.035)]
    for i, xa, xb, ta, tb, lift in plates:
        raised(b, [face(i, xa, ta), face(i, xb, ta), face(i, xb, tb), face(i, xa, tb)], out[i], lift, "team", 0.014)
    if damaged:
        breach(b, face)
    else:
        for xa in (-3.80, -3.47):  # slots between the plates
            raised(b, [face(0, xa, 0.43), face(0, xa + 0.23, 0.43), face(0, xa + 0.23, 0.62), face(0, xa, 0.62)], out[0], 0.010, "dark", 0.006)
    # The roof: a broad plate under each fan, others between them and before the pipe.
    top = lambda u, v: (u, v, ROOF)  # noqa: E731
    for y0, y1, part in ((-0.35, 0.33, "sand"), (0.71, 1.42, "brown")):
        raised(b, [(r0, y0, ROOF), (r1, y0, ROOF), (r1, y1, ROOF), (r0, y1, ROOF)], (0, 0, 1), 0.02, part)
    mosaic(b, top, (0, 0, 1), r0, r1, 0.35, 0.69, 0.40, 5, ("gold", "sand", "brown"), 1.0, (0.012, 0.030))
    mosaic(b, top, (0, 0, 1), f0, f1, -0.35, 1.19, 0.62, 8, ("brown", "sand", "brown"), 1.0, (0.012, 0.030))
    for x, y in FANS:
        with b.at(loc=(x, y, ROOF + 0.02)):
            r = 0.29
            b.lathe((0, 0, 0), [(r + 0.02, -0.01, "steel"), (r, 0.06, "steel"), (r - 0.045, 0.08, "steel"), (r - 0.070, 0.07, "dark"), (r - 0.080, 0.006, "dark"), (0, 0.006, "dark")], 18)
            b.lathe((0, 0, 0), [(0.070, 0.0, "steel"), (0.070, 0.06, "steel"), (0, 0.075, "steel")], 8)
            for k in range(6):
                with b.at(rot=(0, 0, 60 * k + 17)):
                    with solid(b):
                        b.loft([[(0.05, -0.03, 0.02), (0.05, 0.03, 0.045), (0.05, 0.025, 0.055), (0.05, -0.035, 0.03)],
                                [(0.213, -0.07, 0.015), (0.213, 0.06, 0.05), (0.213, 0.055, 0.06), (0.213, -0.075, 0.025)]], "blade")


def breach(b, face):
    """The rear corner of the raised part is blown open across its upper edge; behind it a dark room with bent beams."""
    xa, xb = REAR + 0.025, GROOVE[0] - 0.025
    side = [(xa, 0), (xb, 0), (xb, 1), (-3.21, 1), (-3.28, 0.76), (-3.23, 0.60), (-3.36, 0.44), (-3.45, 0.52), (-3.54, 0.31), (-3.61, 0.47),
            (-3.72, 0.50), (-3.68, 0.70), (-3.80, 0.82), (-3.77, 1), (xa, 1)]
    over = [(xb, 1), (xa, 1), (xa, 0), (-3.77, 0), (-3.71, 0.15), (-3.79, 0.30), (-3.64, 0.42), (-3.57, 0.66), (-3.46, 0.48), (-3.37, 0.56), (-3.30, 0.33),
            (-3.19, 0.22), (-3.21, 0), (xb, 0)]
    sheet(b, lambda u, v: face(0, u, v), side, (0, -1, 0.6), "team", range(3, 14))
    sheet(b, lambda u, v: face(1, u, v), over, (0, 0, 1), "team", range(3, 13))
    y0, y1, z0, z1 = -1.62, -0.80, 1.11, 1.70
    quad(b, [(xa, y0, z0), (xb, y0, z0), (xb, y1, z0 + 0.12), (xa, y1, z0 + 0.12)], "torn", (0, 0, 1))
    quad(b, [(xa, y1, z0), (xb, y1, z0), (xb, y1, z1), (xa, y1, z1)], "torn", (0, -1, 0))
    (ya, za), (yb, zb) = SECTION[0], SECTION[1]
    quad(b, [(xa, y0, z0), (xa, y1, z0), (xa, y1, zb - 0.01), (xa, yb + 0.01, zb - 0.01), (xa, ya + 0.02, za)], "torn", (1, 0, 0))
    b.beam((-3.82, -1.44, 1.30), (-3.28, -1.18, 1.66), 0.05, 0.05, "steel")
    b.beam((-3.62, -1.52, 1.16), (-3.44, -0.95, 1.68), 0.045, 0.045, "steel")
    b.beam((-3.24, -1.46, 1.22), (-3.30, -1.02, 1.60), 0.04, 0.04, "steel")
    b.beam((-3.74, -1.05, 1.60), (-3.52, -1.24, 1.36), 0.17, 0.025, "team")


def pipe(b, damaged):
    """The dark pipe across the shell: out of a socket on the lower block, up the slanted face, over the top, down to the roof, across it in
    front of the fans, and with a bend down into the low piece at the north end. Half of it lies in the groove."""
    x = PIPE_X
    line = offset(SECTION, 0.004)
    south = [(-1.925, 0.80), (-1.925, 0.93), (-1.765, 1.13)]
    north = [(1.465, line[-1][1]), (1.465, STEP - 0.02)]
    whole = south + line[1:-1] + north
    at = lambda pts: [(x, y, z) for y, z in pts]  # noqa: E731
    if damaged:
        # Broken on the slanted face: the lower piece stands out of the block, the upper one hangs over the edge.
        (ya, za), (yb, zb) = line[0], line[1]
        b.tube(at(rounded(south, 0.05) + [(mix(ya, yb, 0.10) - 0.03, mix(za, zb, 0.10))]), PIPE_R, 8, "frame", cap=True)
        end = [(mix(ya, yb, 0.60) - 0.11, mix(za, zb, 0.60) - 0.01), (mix(ya, yb, 0.76) - 0.045, mix(za, zb, 0.76) + 0.01)]
        b.tube(at(end + rounded([(mix(ya, yb, 0.86), mix(za, zb, 0.86))] + line[1:-1] + north, 0.06)), PIPE_R, 8, "frame", cap=True)
    else:
        b.tube(at(rounded(whole, 0.06)), PIPE_R, 8, "frame")
    b.box((x, -1.92, 0.74), (0.22, 0.17, 0.14), "steel", taper=0.015, floor=True)
    for y, z in ((-1.925, 0.80), (1.465, STEP - 0.01)):
        b.lathe((x, y, z), [(PIPE_R + 0.045, 0, "steel"), (PIPE_R + 0.035, 0.05, "steel"), (PIPE_R, 0.05, "steel")], 8)


def rear(b, damaged):
    """The shell with its pipe on the lower block with vents, and the pipes at its foot."""
    b.bone = "rear"
    x0, x1 = REAR, -2.44
    shell(b, damaged)
    # Lower block: stands out before the shell, with a sloping shoulder.
    extruded(b, [(-1.86, 0.0), (-1.86, 0.92), (-1.73, 1.10), (-1.44, 1.10), (-1.44, 0.0)], x0, x1, ["brown"] * 5, "brown", 0.04)
    y = -1.86
    for xa, xb, za, zb, part, lift in ((-3.84, -3.42, 0.66, 0.90, "sand", 0.035), (-3.38, -3.18, 0.72, 0.90, "gold", 0.025), (-2.94, -2.50, 0.52, 0.90, "sand", 0.04), (-3.84, -3.52, 0.12, 0.60, "brown", 0.02)):
        raised(b, [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)], (0, -1, 0), lift, part)
    mosaic(b, lambda u, v: (u, y - 0.002, v), (0, -1, 0), -3.50, -3.16, 0.10, 0.56, 0.17, 21, ("brown", "sand", "brown"), 0.7, (0.008, 0.02))
    for zz in (0.525, 0.575, 0.625):
        b.box((-3.20, y - 0.02, zz), (0.30, 0.05, 0.028), "dark", taper=0.004, floor=True)
    ledge = lambda xx, t: (xx, mix(-1.86, -1.73, t), mix(0.92, 1.10, t))  # noqa: E731
    for xa, xb, part in ((-3.84, -3.56, "brown"), (-3.52, -3.18, "sand"), (-2.94, -2.70, "gold"), (-2.66, -2.50, "brown")):
        raised(b, [ledge(xa, 0.10), ledge(xb, 0.10), ledge(xb, 0.88), ledge(xa, 0.88)], (0, -1, 0.7), 0.022, part)
    # A smaller, stepped piece before it.
    bevelled(b, [(-2.12, 0.05), (-1.84, 0.05), (-1.84, 0.56), (-2.00, 0.56), (-2.12, 0.38)], "x", -3.14, -2.64, "sand", 0.04, 0.03)
    raised(b, [(-3.08, -2.12, 0.10), (-2.70, -2.12, 0.10), (-2.70, -2.12, 0.34), (-3.08, -2.12, 0.34)], (0, -1, 0), 0.02, "gold")
    pipe(b, damaged)
    # Pipes.
    b.bone = "pipes"
    for i, (x, zz, out, r) in enumerate(((-3.70, 0.82, 0.36, 0.075), (-3.30, 0.42, 0.34, 0.075))):
        y = -1.86
        path = [(x, y, zz), (x, y - out * 0.45, zz), (x, y - out * 0.82, zz - out * 0.18), (x, y - out, zz - out * 0.55), (x, y - out, 0.04)]
        if damaged and i == 0:
            b.tube(path[:3], r, 8, "steel", cap=True)
            b.tube([(x, y - out, 0.04), (x + 0.02, y - out, 0.26)], r, 8, "steel", cap=True)
        else:
            b.tube(path, r, 8, "steel")
        b.lathe((x, y - out, 0.03), [(r + 0.045, 0, "stone"), (r + 0.04, 0.06, "stone"), (r, 0.06, "stone")], 8)
        b.tube([(x, y, zz), (x, y - 0.05, zz)], r + 0.035, 8, "dark", cap=True)


def annex(b):
    b.bone = "annex"
    line = [(1.50, 0.0), (2.44, 0.0), (2.44, 0.90), (2.24, 1.22), (1.66, 1.28), (1.50, 1.18)]
    bevelled(b, line, "x", -3.95, -0.62, "team", 0.08, 0.05)
    # Plates along the roof.
    for i, (xa, xb) in enumerate(((-3.80, -3.10), (-3.04, -2.52), (-2.46, -1.66), (-1.60, -1.22), (-1.16, -0.72))):
        raised(b, [(xa, 1.72, 1.274), (xb, 1.72, 1.274), (xb, 2.20, 1.224), (xa, 2.20, 1.224)], (0, 0, 1), 0.02 + 0.014 * (i % 3), "team")
    mosaic(b, lambda u, v: (-0.62, u, v), (1, 0, 0), 1.62, 2.30, 1.03, 1.17, 0.18, 31, ("team",), 0.9, (0.008, 0.02))
    # Open end with yellow lockers in a grey room.
    xe, xi = -0.20, -0.56
    ring = [(1.56, 0.05), (2.40, 0.05), (2.40, 0.66), (2.20, 0.98), (1.74, 1.02), (1.56, 0.84)]
    cy, cz = 1.98, 0.50
    hole = [(cy + (yy - cy) * 0.72, cz + (zz - cz) * 0.70) for yy, zz in ring]
    with solid(b):
        b.loft([[(x, yy, zz) for yy, zz in line_] for x, line_ in ((xi - 0.10, ring), (xe - 0.03, ring), (xe, [(cy + (q[0] - cy) * 0.95, cz + (q[1] - cz) * 0.95) for q in ring]))], "sand", cap=False, floor=False)
        outer = [b.bm.verts.new((xe, cy + (q[0] - cy) * 0.95, cz + (q[1] - cz) * 0.95)) for q in ring]
        inn = [b.bm.verts.new((xe, *q)) for q in hole]
        for i in range(6):
            j = (i + 1) % 6
            b.face((outer[i], outer[j], inn[j], inn[i]), "gold")
    for i in range(6):
        j = (i + 1) % 6
        (ya, za), (yb, zb) = hole[i], hole[j]
        quad(b, [(xe, ya, za), (xe, yb, zb), (xi, yb, zb), (xi, ya, za)], "deck", (0, cy - (ya + yb) / 2, cz - (za + zb) / 2))
    quad(b, [(xi, *q) for q in hole], "locker", (1, 0, 0))
    mosaic(b, lambda u, v: (u, v, 1.018 - 0.13 * (v - 1.74) / 0.7), (0, 0, 1), xi - 0.04, xe - 0.05, 1.76, 2.18, 0.18, 33, ("sand", "gold", "brown"), 0.9, (0.012, 0.03))
    # Small bunker beside the door.
    b.box((-0.36, 1.53, 0.20), (0.44, 0.14, 0.36), "steel", taper=0.03)


def hopper(b):
    """Two yellow boxes between the slope and the cheek, set at an angle, with a lid that rises towards the wall."""
    b.bone = "hopper"
    wall = Y0 - CHEEK + 0.02
    for (xa, ya), (xb, yb), z0, z1, z2, apex in (((-0.94, -2.16), (-0.30, -1.70), 0.17, 0.50, 0.74, -0.70), ((-0.94, -1.80), (-0.48, -1.62), 0.90, 1.06, 1.14, -0.80)):
        outline = [(xa, ya), (xb, yb), (xb + 0.02, wall), (xa, wall)]
        b.prism([(x * 1.0, y, z0) for x, y in outline], [(x, y, z1) for x, y in outline], "team", floor=True)
        eave = [b.bm.verts.new((x + dx, y + dy, z1 - 0.01)) for (x, y), (dx, dy) in zip(outline, ((-0.01, -0.03), (0.025, -0.03), (0.025, 0), (-0.01, 0)))]
        top = b.bm.verts.new((apex, wall, z2))
        under = [b.bm.verts.new((v.co.x, v.co.y, z1 - 0.045)) for v in eave]
        with solid(b):
            for i in range(4):
                j = (i + 1) % 4
                b.face((under[i], under[j], eave[j], eave[i]), "team")
                b._seam(eave[i], eave[j])
                if i != 2:
                    b.face((eave[i], eave[j], top), "team")
                b._seam(eave[i], top)
            b.face((eave[2], eave[3], top), "team")
            b.face(under[::-1], "team")
    bevelled(b, [(-1.80, 0.52), (-1.48, 0.52), (-1.48, 0.86), (-1.70, 0.86)], "x", -0.96, -0.66, "sand", 0.03, 0.025)
    bevelled(b, [(-2.02, 0.05), (-1.48, 0.05), (-1.48, 0.40), (-1.86, 0.40)], "x", -0.98, -0.84, "sand", 0.02, 0.02)
    b.box((-0.64, -1.56, 1.02), (0.10, 0.08, 0.30), "sand", taper=0.012)
    for x, y in ((-0.76, -1.92), (-0.44, -1.70)):
        b.box((x, y, 0.11), (0.12, 0.12, 0.14), "dark")
        b.box((x, y, 0.07), (0.18, 0.18, 0.05), "steel", taper=0.01)


def inset(outline, by):
    """The outline moved inwards, every side by the same distance, so that it stays parallel to itself."""
    out = []
    n = len(outline)
    for i, (x, y) in enumerate(outline):
        (x0, y0), (x1, y1) = outline[i - 1], outline[(i + 1) % n]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        ux, uy, vx, vy = (x - x0) / a, (y - y0) / a, (x1 - x) / c, (y1 - y) / c
        k = by / (1 + ux * vx + uy * vy)
        out.append((x - (uy + vy) * k, y + (ux + vx) * k))
    return out


def pad(b):
    b.bone = "floor"
    b.loft([[(x, y, 0.0) for x, y in PAD], [(x, y, 0.035) for x, y in PAD], [(x, y, 0.05) for x, y in inset(PAD, 0.022)]], "floor", floor=False)
    # Kerb at the foot of the slope.
    b.box((-1.66, -2.92, 0.075), (1.58, 0.09, 0.08), "stone", taper=0.012)


def rubble(b):
    b.bone = "floor"
    for x, y, h, s, yaw, part in ((-1.62, -2.84, 0.06, 0.15, 25, "team"), (-0.62, -2.40, 0.07, 0.17, 62, "sand"), (-0.22, -2.36, 0.05, 0.11, 10, "team"),
                                  (-3.52, -2.24, 0.06, 0.12, 75, "torn"), (-0.80, -2.72, 0.04, 0.09, 50, "torn"), (0.10, -1.86, 0.05, 0.12, 40, "sand")):
        b.box((x, y, 0.04 + h * 0.8), (s, s * 0.7, h * 1.6), part, yaw=yaw, taper=0.02)
    with b.at(loc=(-3.42, -2.22, 0.12), rot=(90, 0, 60)):
        b.tube([(0, 0, -0.14), (0, 0, 0.16)], 0.065, 8, "steel", cap=True)


def door(b):
    n = 5
    for k in range(LEAVES):
        # Leaf 0 is the upper one; the lower ones slide in under it.
        b.bone = f"leaf {k}"
        a0, a1 = (2, 1, 0)[k] * 30 + (0 if k == 2 else -1.5), (2, 1, 0)[k] * 30 + (33 if k == 0 else 30)
        r = R - 0.005 - 0.014 * k
        rings = []
        for i in range(n + 1):
            x, z = polar(r, mix(a0, a1, i / n))
            xi, zi = polar(r - 0.012, mix(a0, a1, i / n))
            rings.append([(xi, Y0 + 0.012, zi), (xi, Y1 - 0.012, zi), (x, Y1 - 0.012, z), (x, Y0 + 0.012, z)])
        with solid(b):
            b.loft(rings, "door")
    b.box((AX + R - 0.045, 0, AZ + 0.012), (0.08, Y1 - Y0 - 0.03, 0.055), "rim", floor=True, taper=0.012)
    for k in range(SLATS):
        b.bone = f"slat {k}"
        lap = 0.015 if k else 0.0
        with b.at(loc=(SILL[0], 0, SILL[1]), rot=(0, -LEAN, 0)):
            b.box((-LAP * k - 0.008, 0, -HANG * k + (lap - HANG) / 2), (0.016, Y1 - Y0 - 0.02, HANG + lap), "slat", floor=True)


def shape(b, variant):
    if variant == "door":
        door(b)
        return
    damaged = variant == "damaged"
    pad(b)
    hall(b)
    cheek(b, "flank 0", Y0 - CHEEK, Y0, Y0 - CHEEK)
    cheek(b, "flank 1", Y1, Y1 + CHEEK, Y1 + CHEEK)
    slope(b, damaged)
    frame(b)
    deck(b, damaged)
    rear(b, damaged)
    annex(b)
    hopper(b)
    if damaged:
        rubble(b)
    prune(b, ("floor", "inner", "strip"))


def lights(b, damaged):
    toward = (0.62, -0.60, 0.50)
    for i, y in enumerate(LAMPS):
        if damaged and i in (1, 4):
            continue
        for row in {i, 8 - i} - {8}:  # up the row and back again
            b.glow((FRAME_X[1] + 0.19, y - 0.06, LAMP_Z + 0.03), toward, 0.38, 0.38, row)


def hinge(k):
    """Upper front edge of a slat of the closed door: x and z."""
    a, along = math.radians(LEAN), -HANG * k + (0.015 if k else 0.0)
    return SILL[0] - LAP * k * math.cos(a) - along * math.sin(a), SILL[1] - LAP * k * math.sin(a) + along * math.cos(a)


def opening(t):
    """First the slats swing back upright and go up behind the lowest leaf, then all leaves turn back under the deck."""
    back, up, turn = ramp(t, 0.0, 0.16, "smooth"), ramp(t, 0.10, 0.42, "smooth"), ramp(t, 0.34, 1.0, "smooth")
    out = {f"leaf {k}": ((0, 0, 0), (0, -(30 * k + 27) * turn, 0)) for k in range(LEAVES)}
    for k in range(SLATS):
        x, z = hinge(k)
        lift = 0.012 * back
        out[f"slat {k}"] = (((AX + R - 0.095 - 0.020 * k - x) * back, 0, mix(lift, AZ + SLAT + 0.015 - z, up)), (0, LEAN * back, 0))
    return out


_DOOR = {f"leaf {k}": (None, (AX, 0, AZ)) for k in range(LEAVES)}
_DOOR.update({f"slat {k}": (f"leaf {LEAVES - 1}", (hinge(k)[0], 0, hinge(k)[1])) for k in range(SLATS)})
LOOPS = {"door": (_DOOR, {"open": (1.4, opening)}, "DOOR", False)}


def buildup():
    def spread(f):
        s = max(0.02, ramp(f, 0.4, 5))
        return (0, 0, -0.03 * (1 - ramp(f, 1, 2))), 0, (s, s, 1)

    def pole(start, end):
        """Stands upright on the knee, then folds down onto the deck."""

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(0.05, 1, ramp(f, start, (start + end) / 2, "smooth"))
            return (0, 0, 0), math.radians(100 * (1 - ramp(f, (start + end) / 2, end, "smooth"))), (1, s, 1)

        return pose

    def strut(f):
        if f < 7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), math.radians(118 * (1 - ramp(f, 7, 9.5, "smooth"))), (1, 1, 1)

    table = {
        "floor": Bone((0.4, 0, 0), spread),
        "flank 1": Bone((0, 0, 0), late(1.8, 3, 5)),
        "hall": Bone((0, NORTH, 0), lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 3 else ((0, 0, -1.7 * (1 - ramp(f, 3, 5))), 0, (1, mix(0.12, 1, ramp(f, 4.5, 7.5, "smooth")), 1))),
        "flank 0": Bone((0, 0, 0), lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 4.5 else ((0, 2.0 * (1 - ramp(f, 4.5, 7.5, "smooth")), 0), 0, (1, 1, 1))),
        "deck": Bone((0, NORTH, 0), unroll(5, 7.8, 1, 0.12)),
        "slope": Bone((0, SOUTH, 0), late(1.7, 7, 9)),
        "house 0": Bone((0, 0, 0), late(0.5, 10.5, 12.5)),
        "house 1": Bone((0, 0, 0), late(0.5, 11, 13)),
        "lamps": Bone((0, 0, 0), late(0.5, 12.5, 15)),
        "hopper": Bone((0, 0, 0), late(1.2, 11, 13)),
        "rear": Bone((0, 0, 0), late(1.9, 14.5, 18)),  # in one piece with its pipe, as in the sprite
        "pipes": Bone((0, 0, 0), late(1.0, 16, 18.5)),
        "annex": Bone((0, 0, 0), late(1.4, 14, 17)),
    }
    for i, x in enumerate(FRAME_X):
        table[f"strut {i}"] = Bone((x, FOOT[0], FOOT[1]), strut, "X")
        table[f"rim {i}"] = Bone((x, KNEE[0], KNEE[1]), pole(9 + 0.4 * i, 12.6 + 0.4 * i), "X")
    return 20, table


# --- Paint -----------------------------------------------------------------------------------------------------------------


def flat(t, sel):
    """Two coordinates in the plane of every texel's face, for patterns: along the ground and up (or back)."""
    import numpy as np

    p, n = t.p[sel], np.abs(t.n[sel])
    up, side = n[:, 2] > 0.80, n[:, 0] > n[:, 1]
    u = np.where(up, p[:, 0], np.where(side, p[:, 1] + 31.0, p[:, 0]))
    v = np.where(up, p[:, 1] + 57.0, p[:, 2] + np.where(side, 0.0, 19.0))
    return u, v


def patches(u, v, size, seed):
    """Cuts the plane into rectangles of uneven sizes, each at a place of its own (no crossing lines). Returns a random
    number per rectangle and the distance to its border."""
    import numpy as np

    rng = np.random.default_rng(seed)
    tone, near = np.zeros(len(u), np.float32), np.full(len(u), 9.0, np.float32)

    def cut(idx, u0, u1, v0, v1):
        if not len(idx):
            return
        w, h = u1 - u0, v1 - v0
        if max(w / 1.5, h) < size * rng.uniform(0.7, 1.6):
            tone[idx] = rng.random()
            near[idx] = np.minimum(np.minimum(u[idx] - u0, u1 - u[idx]), np.minimum(v[idx] - v0, v1 - v[idx]))
            return
        k = rng.uniform(0.30, 0.70)
        if w / 1.5 > h:
            m = u0 + w * k
            low = u[idx] < m
            cut(idx[low], u0, m, v0, v1)
            cut(idx[~low], m, u1, v0, v1)
        else:
            m = v0 + h * k
            low = v[idx] < m
            cut(idx[low], u0, u1, v0, m)
            cut(idx[~low], u0, u1, m, v1)

    # Every kind of face has a region of its own, far from the others.
    for a in np.unique(np.round(v / 19.0)):
        for c in np.unique(np.round(u / 31.0)):
            idx = np.flatnonzero((np.round(v / 19.0) == a) & (np.round(u / 31.0) == c))
            if len(idx):
                cut(idx, u[idx].min(), u[idx].max(), v[idx].min(), v[idx].max())
    return tone, near


SAND = ((184, 157, 106), (202, 164, 96), (152, 137, 104), (170, 142, 90), (216, 183, 122), (126, 112, 84))
GOLD = ((196, 146, 62), (182, 138, 66), (208, 164, 86), (164, 126, 66))
BROWN = ((130, 109, 74), (150, 122, 78), (104, 92, 72), (166, 135, 82), (116, 91, 60), (140, 125, 96))
TEAM = (0.92, 0.80, 0.86, 0.70, 0.96, 0.62)


def worn(t, sel, tones, size=0.42, seed=1, dirt=1.0, team=False):
    """GDI building plates after Westwood's renders: every plate has a tone of its own, dark smears and runs lie over them,
    grime sits in the corners, the edges are chipped. tones: colours, or shades of the owner's colour with team."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, n = t.p[sel], t.n[sel]
    wall = 1 - np.abs(n[:, 2]) ** 2
    pick, near = patches(*flat(t, sel), size, seed)
    k = (pick * len(tones)).astype(int).clip(0, len(tones) - 1)
    table = np.array([rgb(s * 255, s * 255, s * 255) if team else rgb(*s) for s in tones], np.float32)
    c = table[k]
    big, mid, fine = noise(p, 2.4, 4, 21), noise(p, 10, 3, 22), noise(p, 40, 3, 23)
    c = c * (0.80 + 0.36 * big + 0.10 * (fine - 0.5))[:, None]
    dark = rgb(70, 70, 70) if team else rgb(56, 51, 47)
    # Borders of the plates: a thin shadow that comes and goes.
    c = c * (1 - 0.45 * step(0.016, 0.004, near) * step(0.35, 0.6, mid))[:, None]
    # Runs from above, smears of soot and bare primer.
    run = noise(p, (15, 15, 1.7), 4, 24)
    c = mix(c, dark, 0.60 * dirt * wall * step(0.52, 0.74, run))
    smear = noise(p, (5, 5, 11), 4, 25) * 0.6 + 0.4 * noise(p, (3, 16, 7), 3, 26)
    c = mix(c, dark * 1.15, 0.62 * dirt * step(0.565, 0.66, smear))
    c = mix(c, c * 0.34, 0.75 * step(0.62, 0.15, t.ao[sel]))
    # Worn edges and chips.
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.55 + 0.05, 1), 0.70 * edge * step(0.34, 0.60, mid))
    chip = step(0.76, 0.82, fine * 0.55 + 0.45 * edge) * step(0.40, 0.55, mid)
    c = mix(c, rgb(84, 80, 76), 0.8 * chip)
    t.col[sel] = c
    t.rough[sel] = 0.70 + 0.22 * (big - 0.5) + 0.12 * step(0.565, 0.66, smear)
    t.metal[sel] = 0.5 * chip
    t.h[sel] += 0.0010 * mid - 0.0025 * step(0.012, 0.004, near) - 0.0012 * chip
    if team:
        t.team[sel] = 1 - 0.9 * chip


def yard(t, sel, light=1.0):
    """Pale worn concrete with yellow-brown stains."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    big, fine = noise(p, 1.1, 5, 9), noise(p, 26, 3, 10)
    c = mix(rgb(124, 124, 112), rgb(172, 171, 154), step(0.25, 0.75, big)) * light
    c = mix(c, rgb(150, 122, 74), 0.50 * step(0.56, 0.74, noise(p, 1.9, 5, 11)))
    c = mix(c, rgb(84, 82, 76), 0.35 * step(0.60, 0.72, noise(p, 4.5, 4, 12)))
    c = mix(c, rgb(58, 54, 48), 0.6 * step(0.55, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.84 + 0.32 * fine[:, None])
    t.rough[sel] = 0.93
    t.h[sel] += 0.003 * fine


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    if variant != "door":
        # Seen bare while the building unfolds.
        s = t["deck"] & (z > DECK - 0.02)
        t.ao[s] = np.maximum(t.ao[s], 0.55)
        s = t["floor"] & (n[:, 2] > 0.9)
        inside = (x[s] > -3.95) & (x[s] < 0.1) & (y[s] > -1.6) & (y[s] < 2.5)
        t.ao[s] = np.where(inside, 0.95, t.ao[s])
        s = t["inner deck"] & (z < DECK - 0.06)
        t.ao[s] = np.maximum(t.ao[s], 0.5)
    worn(t, t["sand"], SAND, 0.34, 3)
    worn(t, t["gold"], GOLD, 0.40, 5, 0.75)
    worn(t, t["brown"], BROWN, 0.36, 7)
    worn(t, t["team"], TEAM, 0.60, 11, 0.40, True)
    metal(t, t["steel"], rgb(112, 114, 120), 0.9, 0.5, 0.55)
    metal(t, t["frame"], rgb(47, 48, 52), 0.9, 0.55, 0.4)
    s = t["frame"] & (x < GROOVE[1] + 0.02)
    metal(t, s, rgb(84, 85, 90), 0.85, 0.5, 0.6)  # the pipe, lighter than the groove it lies in
    metal(t, t["deck"], rgb(74, 75, 75), 0.5, 0.75, 0.25)
    metal(t, t["dark"], rgb(27, 27, 30), 0.6, 0.7, 0.3)
    metal(t, t["blade"], rgb(126, 126, 132), 0.8, 0.42, 0.6)
    metal(t, t["rim"], rgb(40, 40, 44), 0.8, 0.5, 0.5)
    s = t["door"]
    if s.any():
        # Polished steel with clouds in it, and the pattern of dark leaves that meet at the lower rim.
        metal(t, s, rgb(214, 213, 208), 0.25, 0.30, 0.40)
        v = np.degrees(np.arctan2(z[s] - AZ, x[s] - AX)) / 90  # 0 at the lower rim, 1 at the deck
        u = (y[s] - Y0) / (Y1 - Y0)
        wrap = np.stack([v * 1.4, y[s], v * 0], 1).astype(np.float32)
        cloud = noise(wrap, (2.6, 1.5, 1), 4, 90)
        t.col[s] *= (0.60 + 0.62 * step(0.30, 0.66, cloud))[:, None]
        brush = noise(wrap, (3, 60, 1), 3, 91)
        t.col[s] *= (0.92 + 0.16 * brush)[:, None]
        left, middle, right = 0.52 - 0.30 * v**1.9, 0.52 + 0.065 * np.sin(np.pi * np.clip(v / 0.95, 0, 1)), 0.52 + 0.37 * v**1.05
        leaf1, leaf2 = (u > left) & (u < middle) & (v < 0.93), (u > middle) & (u < right) & (v < 0.86)
        t.col[s] *= np.where(leaf1, 0.40 + 0.35 * (u - left) / np.maximum(middle - left, 0.01), 1)[:, None]
        t.col[s] *= np.where(leaf2, 0.46 + 0.42 * (u - middle) / np.maximum(right - middle, 0.01), 1)[:, None]
        for at, stop in ((left, 0.93), (middle, 0.95), (right, 0.92)):
            seam = step(0.0075, 0.003, np.abs(u - at)) * (v < stop) * (v > 0.0)
            groove(t, s, seam, 0.70, 0.005)
        groove(t, s, step(0.012, 0.005, np.abs(v - 0.93)) * (u > left) * (u < middle), 0.6)
        t.col[s] *= (1 - 0.45 * step(0.10, 0.0, v) - 0.35 * step(0.90, 1.02, v))[:, None]
    if variant == "door":
        s = t["slat"]
        metal(t, s, rgb(128, 133, 146), 0.45, 0.5, 0.45)
        front = np.abs(n[s, 0]) > 0.6
        w = (y[s] - Y0) / (Y1 - Y0)
        h = (z[s] - 0.05) / (AZ - 0.05)
        # Planks on the left, a bare braced sheet on the right of one diagonal.
        diag = w - (0.47 + 0.36 * h)
        groove(t, s, line(z[s] - 0.05, SLAT / 3, 0.010) * front * (diag < 0), 0.45, 0.004)
        t.col[s] *= np.where(front & (diag > 0), 0.72, 1.0)[:, None]
        groove(t, s, step(0.010, 0.005, np.abs(diag)) * front, 0.6)
        inner = np.minimum(np.minimum(diag - 0.05, 0.95 - w), np.minimum(h - 0.12, 0.88 - h))
        groove(t, s, step(0.008, 0.003, np.abs(inner)) * front, 0.5)
        t.col[s] = mix(t.col[s], rgb(150, 154, 164), 0.6 * step(0.012, 0.006, np.abs(diag + 0.016)) * front)
        t.col[s] *= (0.7 + 0.5 * noise(p[s], (3, 3, 9), 4, 77))[:, None]
        return
    # Slats: a dark line under every board, the band lighter.
    s = t["team"] & (y < SOUTH - 0.12) & (n[:, 1] < -0.3) & (n[:, 2] > 0.3) & (z < HI[1] + 0.05) & (x < FRAME_X[1]) & (x > FRAME_X[0])
    run = ((y[s] - LO[0]) * (HI[0] - LO[0]) + (z[s] - LO[1]) * (HI[1] - LO[1])) / SLOPE
    band = (run > BAND[0] - 0.01) & (run < BAND[1] + 0.01)
    board = noise(np.stack([np.floor(run / 0.07) * 7.7, x[s] * 0.6, run * 0], 1).astype(np.float32), 1.0, 2, 81)
    t.col[s] *= np.where(band, 1.15, 0.72 + 0.34 * board)[:, None]
    high = step(1.10, 1.40, run)
    t.col[s] *= (1 - 0.35 * high * ~band)[:, None]
    # Hopper: short dark ticks along the rim, as on Westwood's boxes.
    s = t["team"] & (y < Y0 - CHEEK) & (x > -0.97) & (z < 1.12) & (n[:, 2] < 0.2)
    t.col[s] *= 0.72
    tick = line(x[s] + y[s] * 0.4, 0.052, 0.014) * step(0.38, 0.40, z[s]) * step(0.47, 0.45, z[s]) * step(0.3, 0.5, noise(p[s], 9, 3, 82))
    groove(t, s, tick, 0.75, 0.003)
    # Lower block behind: the darkest, reddest plates.
    s = t["brown"] & (x < BACK + 0.09) & (z < 1.105) & (y < -1.42)
    t.col[s] *= rgb(240, 192, 172)
    # Hall: dark walls, warm strips.
    s = t["inner"]
    t.col[s] = mix(rgb(78, 79, 86), rgb(110, 108, 106), noise(p[s], 2.0, 3, 73))
    t.rough[s] = 0.85
    inside = t["steel deck gold"] & (x > BACK) & (x < -0.95) & (y > Y0 - 0.15) & (y < Y1 + 0.15) & (z < DECK - 0.05)
    t.col[inside] *= 0.85
    s = t["strip"]
    t.col[s], t.glow[s] = rgb(230, 180, 110), rgb(190, 120, 50)
    s = t["deck"] & (z < 0.2)
    edge_ = np.minimum(y[s] - Y0, Y1 - y[s])
    bar_ = step(0.46, 0.54, np.abs(((x[s] + y[s]) / 0.30) % 1 - 0.5) * 2)
    t.col[s] = mix(t.col[s], mix(rgb(28, 27, 26), rgb(150, 112, 40), bar_), 0.8 * step(0.30, 0.28, edge_) * step(0.16, 0.18, edge_))
    s = t["deck steel"] & (z > DECK - 0.01) & (x > FRAME_X[0]) & (n[:, 2] > 0.8)
    t.col[s] = mix(t.col[s], rgb(66, 62, 40), 0.6 * step(0.50, 0.68, noise(p[s], 3.5, 4, 84)))
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(236, 238, 240), rgb(120, 122, 126), 0.25
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(220, 60, 30), rgb(230, 44, 14), 0.35
    s = s & (z < DECK + 0.225)
    t.col[s], t.glow[s] = rgb(30, 28, 28), 0
    # Lockers in the open end of the annex: three high, lit.
    s = t["locker"]
    cell_y, cell_z = ((y[s] - 1.70) / 0.19) % 1, ((z[s] - 0.10) / 0.19) % 1
    shelf = (np.minimum(np.minimum(cell_y, 1 - cell_y), np.minimum(cell_z, 1 - cell_z)) > 0.09) & (y[s] < 2.27)
    t.col[s] = np.where(shelf[:, None], rgb(224, 164, 40), rgb(52, 40, 22)) * (0.75 + 0.4 * noise(p[s], 14, 3, 85))[:, None]
    t.glow[s] = np.where(shelf[:, None], rgb(120, 78, 14), 0)
    t.rough[s] = 0.5
    yard(t, t["stone"], 1.10)
    # Pad: stained concrete, the worn apron before the door, cleats and fanned-out marks of the vehicles.
    s = t["floor"]
    yard(t, s, 1.02)
    flat_ = s & (n[:, 2] > 0.9)
    u, v = x[flat_], y[flat_]
    rim = np.min([u + 4.0, 4.0 - u, v + 3.0, 3.0 - v, (4.0 - u + (v + 1.2) * 0.88 + 0.0) * 0.75], axis=0)
    ochre = step(0.75, 0.0, rim + 1.1 * (noise(p[flat_], 1.6, 5, 86) - 0.5)) * step(0.2, 1.4, u)
    ochre = np.maximum(ochre, 0.9 * step(2.6, 3.7, u + 0.35 * v + 1.8 * (noise(p[flat_], 1.3, 4, 87) - 0.5)))
    t.col[flat_] = mix(t.col[flat_], rgb(158, 126, 66) * (0.8 + 0.4 * noise(p[flat_], 9, 3, 88))[:, None], 0.62 * ochre)
    t.col[flat_] *= np.array((1.05, 1.02, 0.92))
    # Rays from the door outwards.
    a, r = np.degrees(np.arctan2(v, u + 0.55)), np.hypot(u + 0.55, v)
    rays = np.zeros(len(u))
    for i, at in enumerate((-62, -47, -36, -24, -13, -3, 9, 20, 33, 46)):
        width = 0.030 + 0.012 * (i % 3)
        d = np.abs(a - at - 1.2 * np.sin(r * 1.7 + i)) * r * 0.01745
        rays = np.maximum(rays, step(width, width * 0.4, d) * step(1.5 + 0.2 * (i % 2), 1.9, r) * step(4.6 + 0.3 * (i % 3), 3.2, r))
    rays *= step(0.28, 0.46, noise(p[flat_], (3, 3, 1), 4, 89))
    t.col[flat_] = mix(t.col[flat_], rgb(110, 84, 44), 0.62 * rays)
    bound = np.minimum(np.minimum(u - 0.02, (1.02 + (v + 1.02) * 0.24) - u), np.minimum(v + 1.05, 1.10 - v))
    bound = np.minimum(bound, (1.95 - u - np.abs(v - 0.55) * 0.9) * 0.7)
    apron = step(-0.005, 0.010, bound)
    chipped = step(0.36, 0.44, noise(p[flat_], 5, 4, 71)) * (0.6 + 0.4 * step(0.25, 0.45, noise(p[flat_], 17, 3, 72)))
    stripe = step(0.44, 0.56, np.abs(((v - u) / 0.36) % 1 - 0.5) * 2)
    t.col[flat_] = mix(t.col[flat_], mix(rgb(34, 32, 30), rgb(204, 148, 38), stripe) * (0.8 + 0.35 * noise(p[flat_], 12, 3, 75))[:, None], apron * (0.30 + 0.65 * chipped))
    for at, far, k in ((-0.78, 2.3, 0.85), (-0.52, 1.7, 0.45), (0.30, 1.5, 0.6), (0.74, 2.1, 0.8)):
        track = step(0.085, 0.07, np.abs(v - at)) * step(0.0, 0.05, u) * step(far, far * 0.55, u)
        t.col[flat_] *= 1 - (k * 0.85 * track * line(u, 0.066, 0.030) * step(0.26, 0.45, noise(p[flat_], 4, 3, 74)))[:, None]
    # Shade and oil where the building stands on it.
    t.col[flat_] *= (1 - 0.25 * step(0.5, 0.0, np.hypot(np.maximum(u - 0.1, 0), 0) + np.maximum(np.abs(v) - 1.4, 0)) * step(0.45, 0.6, noise(p[flat_], 3, 4, 76)))[:, None]
    # Dirt low down.
    low = t["team sand gold brown steel frame dark"]
    dust = step(0.42, 0.04, z[low] + 0.28 * (noise(p[low], 5, 4, 42) - 0.5)) * ((x[low] < BACK) | (y[low] < Y0) | (y[low] > Y1) | (x[low] > -0.1))
    t.col[low] = mix(t.col[low], rgb(84, 72, 54), 0.50 * dust * (1 - 0.45 * t.team[low]))
    s = t["torn"]
    t.col[s] = rgb(52, 47, 44) * (0.45 + noise(p[s], 12, 4, 9))[:, None]
    t.rough[s] = 0.95
    if variant == "damaged":
        crack = fractures(p * 0.7) * t["team sand gold brown floor deck"] * step(0.52, 0.60, noise(p, 1.1, 2, 32)) * ~inside * (1 - 0.5 * t["floor"])
        t.col *= 1 - 0.75 * crack[:, None]
        t.h -= 0.006 * crack
        soot = np.zeros(len(p))
        for (cx, cy, cz), near, far_ in (((-1.66, -2.0, 1.05), 0.34, 0.85), ((-3.52, -1.32, 1.62), 0.24, 0.62), ((-1.9, CRATES[1], DECK + 0.42), 0.26, 0.65), ((-0.6, 1.4, 1.5), 0.10, 0.5)):
            d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
            soot = np.maximum(soot, step(far_, near, d + 0.45 * (noise(p, 4, 4, 33) - 0.5)))
        t.col[:] = mix(t.col, rgb(26, 25, 27), 0.82 * soot * (1 - 0.6 * t["steel"]))
        t.team *= 1 - 0.5 * soot
        t.glow *= (1 - soot)[:, None]
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
