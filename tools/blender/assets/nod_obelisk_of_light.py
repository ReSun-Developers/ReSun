"""Obelisk of Light (NAOBEL), 2x2 cells: a leaning spire on a crouching, beetle-like base. It looks towards -Y.

After the original sprite, there is no render of it by Westwood: a broad black front shell between two claws, two long wings that lie on the
ground, the running light in the red half ring round the foot of the spire, and the crystal in its ring with the black thorn
behind it. The spire is one smooth, straight shell; its open head of struts comes from the Rewire model by gangster (2014), kept low
because the sprite has the crystal close to the shell. The player ruled: no boxes and no teeth along the neck, a straight tower,
the red as a half ring, dark paint.
The wings are slim, pointed blades that sweep back (the player: the round ones of the sprite's last frame look like elephant ears); the
sprite has them pointed during its buildup, the Rewire model always.
The crystal is glossy with an ember inside, and bright red while it is built: FLARE, a bright copy, sits inside it and grows out of it during the clip."""
import math

from buildup_poses import Bone, late, mix, ramp
from kit import prune, solid

NAME = "nod_obelisk_of_light"
FOLDER, ART = "structures/nod", "structures/nod/nod_obelisk_of_light_art.tres"
SIZE = 1024
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
SHARP = 34.0
VARIANTS = ("", "damaged")
PARTS = ["shell", "hull", "wing", "claw", "tower", "collar", "strut", "team", "crystal", "ring", "black", "inside", "torn", "bulb", "wound", "flare"]
BEVEL = 0.012
# The ring that holds the crystal; the axis of crystal and thorn is tilted by TILT around X.
RING, TILT = (0.0, 1.20, 2.26), 25.5
TIP = (0.0, RING[1] - 0.92 * math.sin(math.radians(TILT)), RING[2] + 0.92 * math.cos(math.radians(TILT)))
# The laser starts at the tip. Nothing turns, so there is no model on the socket.
SOCKETS = [("main", None, TIP, 0.0, False)]
# One spot of light runs along the band and back: 12 frames of 2 ticks.
CHASE = {"seconds": 1.6, "steps": 12, "row_delay": 1, "energy": 2.6, "warm": (1.0, 0.16, 0.06), "flash": (1.0, 0.55, 0.38), "pale": (1.0, 0.22, 0.10),
         "flare": (0.9, 0.10, 0.04), "deep": (0.6, 0.04, 0.02)}
# Before every shot the crystal goes from dark to bright: 12 frames of 3 ticks (NAOBEL_B, TurretChargeAnimRate).
CHARGE = {"seconds": 1.2, "energy": 1.8, "dark": (0.30, 0.02, 0.02), "warm": (1.0, 0.13, 0.09), "hot": (1.0, 0.50, 0.49)}
CHARGE_DAMAGED = {"peak": 0.8, "flicker": 0.6}
# Sparks in the hole of the damaged spire, which flash while the crystal drops out: (to the right, share of the way up the spire).
SPARKS = [[(-0.10, 0.47), (-0.02, 0.43), (-0.06, 0.39), (0.05, 0.35), (0.03, 0.31), (0.12, 0.27)],
          [(0.16, 0.45), (0.10, 0.40), (0.15, 0.35), (0.06, 0.31), (0.05, 0.27)]]

# Spire: y of the axis, half width, half depth, height at the foot and under the upper collar. Straight in between; lean and
# taper are measured on the original sprite.
SPIRE = [(-0.06, 0.61, 0.39, 0.22), (1.07, 0.330, 0.245, 1.96)]
# Holes of the damaged spire: (angle around it, from, to) in shares of its height; -90 is the front, -45 looks at the player. MIDDLE is
# where a hole closes.
MIDDLE = (0.36, 0.71)
HOLES = [[(-118, 0.36, 0.36), (-108, 0.31, 0.42), (-98, 0.27, 0.40), (-90, 0.29, 0.49), (-80, 0.22, 0.45), (-70, 0.25, 0.53), (-59, 0.20, 0.44), (-50, 0.30, 0.42), (-41, 0.36, 0.36)],
         [(-146, 0.71, 0.71), (-138, 0.67, 0.76), (-128, 0.63, 0.74), (-118, 0.66, 0.80), (-108, 0.645, 0.75), (-98, 0.71, 0.71)]]  # angles that two holes share stand in both lists
# Hull: y, half width, height of its arched sections. The shell in front sits a little deeper.
HULL = [(-1.13, 0.84, 0.50), (-1.02, 0.93, 0.60), (-0.60, 0.94, 0.62), (-0.22, 0.88, 0.50), (0.35, 0.80, 0.34), (0.85, 0.58, 0.22), (1.12, 0.30, 0.10)]
SHELL = [(-1.05, 0.82, 0.47, 0.0), (-1.30, 0.88, 0.46, -0.03), (-1.55, 0.90, 0.39, -0.08), (-1.74, 0.79, 0.28, -0.12), (-1.88, 0.56, 0.15, -0.15), (-1.96, 0.24, 0.03, -0.16)]  # and how far it bulges to the left
# Wing towards +X: inner edge, ridge, outer edge. A blade: thick at the root, a sharp ridge along it, widest at a third of its length.
WING = [((0.70, -0.72, 0.42), (0.88, -0.80, 0.42), (1.02, -0.86, 0.07)), ((0.66, -0.32, 0.42), (0.98, -0.56, 0.48), (1.25, -0.74, 0.10)), ((0.71, 0.02, 0.33), (1.15, -0.22, 0.42), (1.53, -0.38, 0.07)),
        ((0.86, 0.36, 0.24), (1.33, 0.18, 0.34), (1.74, 0.06, 0.06)), ((1.01, 0.74, 0.17), (1.43, 0.60, 0.27), (1.82, 0.50, 0.05)),
        ((1.13, 1.12, 0.12), (1.45, 1.02, 0.20), (1.77, 0.95, 0.04)), ((1.22, 1.46, 0.08), (1.42, 1.40, 0.14), (1.64, 1.36, 0.035)),
        ((1.29, 1.74, 0.05), (1.37, 1.72, 0.08), (1.47, 1.70, 0.03)), ((1.325, 1.95, 0.02), (1.335, 1.955, 0.03), (1.345, 1.95, 0.02))]
# Where the damaged wing has come apart: from, to across the blade, its end in y, the place of its point, how slanting it broke off.
SHREDS = [(0.02, 0.24, 1.46, 0.10, 0.12), (0.28, 0.45, 0.98, 0.40, -0.10), (0.48, 0.72, 1.24, 0.66, -0.15), (0.78, 0.98, 0.80, 0.84, 0.10)]
CLAW = {1: [((0.80, -0.68, 0.34), 0.18), ((0.98, -0.92, 0.40), 0.25), ((1.03, -1.20, 0.42), 0.27), ((0.98, -1.46, 0.39), 0.225), ((0.86, -1.70, 0.33), 0.14), ((0.68, -1.93, 0.27), 0.012)],
        -1: [((0.80, -0.68, 0.36), 0.18), ((1.03, -0.92, 0.44), 0.25), ((1.12, -1.20, 0.44), 0.28), ((1.15, -1.46, 0.36), 0.25), ((1.17, -1.72, 0.22), 0.17), ((1.20, -1.95, 0.05), 0.012)]}
# Half ring round the foot of the spire: middle, half axes, height in front and at its ends, half width of the bar.
HALF = dict(y=0.0, a=0.735, b=0.415, front=0.545, end=0.40, bar=0.108)
EMBER = 0.8  # strength of the glow in the crystal at rest
FLARE = 0.6  # size of the hidden bright crystal
CRYSTAL = [(0.0, -0.10), (0.15, -0.06), (0.222, 0.05), (0.205, 0.17), (0.150, 0.40), (0.078, 0.67), (0.0, 0.92)]


def half_ring(a, out=0.0):
    """Point on the crest line of the ring; a in degrees, -90 is the front, 0 the right side."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ((HALF["a"] + out) * c, HALF["y"] + (HALF["b"] + out) * s, mix(HALF["end"], HALF["front"], max(0.0, -s) ** 1.3))


def skin(b, rows, part):
    """Closed skin over sections of equally many points."""
    with solid(b):
        b.loft(rows, part)


def arch(y, wide, high, n=12, square=2.4):
    """Half of a rounded section over the ground."""
    out = []
    for i in range(n + 1):
        a = math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((math.copysign(abs(c) ** (2 / square), c) * wide, y, s ** (2 / square) * high))
    return out


def spine(k):
    """y of the axis, half width, half depth and height at k from 0 (foot) to 1 (under the upper collar)."""
    return tuple(mix(a, c, k) for a, c in zip(*SPIRE))


def on_spire(k, angle, grow=0.0):
    y, hx, hy, z = spine(k)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return ((hx + grow) * math.copysign(abs(c) ** 0.86, c), y + (hy + grow) * math.copysign(abs(s) ** 0.86, s), z)


def spire(b, damaged):
    b.bone = "spire"
    n = 20
    if not damaged:
        b.loft([[on_spire(k, 90 + 360 * i / n) for i in range(n)] for k in (0, 1)], "tower", floor=False, cap=False)
    else:
        torn_spire(b, n)
    # Upper collar: a rounded ring that lies square to the leaning shell, dark and hollow inside.
    n = 16
    rows = [[(x, y, z + lift + 0.10 * (y - spine(1)[0])) for x, y, z in (on_spire(1, 90 + 360 * i / n, grow) for i in range(n))]
            for grow, lift in ((0.0, -0.045), (0.036, -0.015), (0.044, 0.045), (0.012, 0.080), (-0.050, 0.070), (-0.070, -0.010))]
    b.loft(rows, ["collar"] * 4 + ["black"], floor=False, top="black")
    # One strut on each side from the collar to the ring of the crystal; the space between them is open.
    for side in (-1, 1):
        with b.at(mirror=side < 0):
            b.prism([(0.195, 0.870, 1.95), (0.285, 0.880, 1.95), (0.285, 1.115, 1.97), (0.195, 1.125, 1.97)],
                    [(0.205, 1.030, 2.200), (0.290, 1.035, 2.200), (0.290, 1.200, 2.270), (0.205, 1.205, 2.270)], "strut")
            fin(b)


def fin(b):
    """Red fin behind the foot, curved like a thorn. It ends in the wall of the spire: through a hole nothing of it must show."""
    line = [(0.20, 0.070, 0.90), (0.46, 0.085, 0.90), (0.74, 0.068, 0.62), (1.00, 0.040, 0.32), (1.17, 0.008, 0.20)]
    rows = []
    for (y0, w0, h0), (y1, w1, h1) in zip(line, line[1:]):
        for i in range(3):
            y, w, h = mix(y0, y1, i / 3), mix(w0, w1, i / 3), mix(h0, h1, i / 3)
            left = [(0.38 - w, 0.10), (0.379 - w * 0.95, mix(0.10, h * 0.72, 0.5)), (0.375 - w * 0.8, h * 0.72), (0.372 - w * 0.4, h * 0.86)]
            right = [(0.372 + w * 0.4, h * 0.86), (0.375 + w * 0.8, h * 0.72), (0.379 + w * 0.95, mix(0.10, h * 0.72, 0.5)), (0.38 + w, 0.10)]
            rows.append([(max(x, wall(y, z)), y, z) for x, z in [*right[::-1], (0.37, h), *left[::-1]]])
    y, w, h = line[-1]
    rows.append([(0.38 + w * c, y, z) for c, z in ((1, 0.1), (1, 0.12), (0.8, h * 0.72), (0.4, h * 0.86), (0, h), (-0.4, h * 0.86), (-0.8, h * 0.72), (-1, 0.12), (-1, 0.1))])
    skin(b, rows, "team")


def wall(y, z):
    """x of the middle of the spire's wall at this place, 0 beside it."""
    k = (z - SPIRE[0][3]) / (SPIRE[1][3] - SPIRE[0][3])
    axis, hx, hy, _ = spine(k)
    off = abs(y - axis) / (hy - 0.03)
    return (hx - 0.03) * (1 - off ** (2 / 0.86)) ** 0.43 if off < 1 else 0.0


def torn_spire(b, n):
    """The same shell with its holes: every column of points has two stretches that may be missing, and a wall behind them."""
    given = [{a % 360: (lo, hi) for a, lo, hi in hole} for hole in HOLES]
    spans = [(min(a for a, _, _ in hole), max(a for a, _, _ in hole)) for hole in HOLES]
    free = [360 * i / n - 180 for i in range(n)]
    angles = sorted({a % 360 for hole in HOLES for a, _, _ in hole} | {a % 360 for a in free if not any(lo - 6 < a < hi + 6 for lo, hi in spans)})
    for grow, part in ((0.0, "tower"), (-0.055, "inside")):
        rows = []
        for a in angles:
            ks = [0.0]
            for i, hole in enumerate(given):
                ks += hole.get(a, (MIDDLE[i], MIDDLE[i]))
            row = []
            for k in [*ks, 1.0]:
                row.append(row[-1] if row and k == ks[row.index(row[-1])] else b.bm.verts.new(on_spire(k, a, grow)))
            rows.append(row)
        if grow == 0.0:
            outer = rows
        for j, row in enumerate(rows):
            i = (j + 1) % len(rows)
            for k in range(5):
                corners = list(dict.fromkeys((row[k], rows[i][k], rows[i][k + 1], row[k + 1])))
                if len(corners) < 3:
                    continue
                if k in (1, 3):  # the hole: only its broken edge, 5 cm thick
                    if grow:
                        for e, turned in ((k, False), (k + 1, True)):
                            q = (outer[j][e], outer[i][e], rows[i][e], row[e])
                            b.face(q[::-1] if turned else q, "torn")
                            for v, w in (q[:2], q[2:]):
                                b._seam(v, w)
                    continue
                b.face(corners if not grow else corners[::-1], part)
        for u, v in zip(rows[0], rows[0][1:]):
            if u is not v:
                b._seam(u, v)
    # Two girders cross the big hole behind its edge.
    b.beam(on_spire(0.24, -150, -0.09), on_spire(0.47, -20, -0.09), 0.085, 0.10, "torn")
    b.beam(on_spire(0.18, -75, -0.10), on_spire(0.56, -88, -0.10), 0.085, 0.10, "torn")


def emitter(b, damaged):
    b.bone = "emitter"
    with b.at(loc=RING, rot=(TILT, 0, 0)):
        b.lathe((0, 0, 0), [(r, z, "crystal") for r, z in CRYSTAL], 12)
        ring = [(0.215, -0.07), (0.285, -0.08), (0.315, -0.02), (0.300, 0.05), (0.235, 0.075)]
        b.lathe((0, 0, 0), [(r, z, "ring") for r, z in ring + ring[:1]], 16)
    if not damaged:
        b.bone = "flare"
        with b.at(loc=RING, rot=(TILT, 0, 0), scale=FLARE):
            b.lathe((0, 0, 0), [(r, z, "flare") for r, z in CRYSTAL[1:]], 12)
        b.bone = "emitter"
    # The thorn on the other side hangs a little steeper outwards than the crystal.
    with b.at(loc=RING, rot=(TILT + 8, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, -1.04, "black"), (0.070, -0.72, "black"), (0.150, -0.42, "black"), (0.215, -0.17, "black"), (0.235, -0.04, "black")], 10)


def claw(b, side, broken):
    b.bone = "claw right" if side > 0 else "claw left"
    with b.at(mirror=side < 0):
        end = ((1.02, -1.32, 0.41), 0.25) if side > 0 else ((1.15, -1.40, 0.40), 0.265)
        line = CLAW[side][:3] + [end] if broken else CLAW[side]
        b.tube([p for p, _ in line], [r for _, r in line], 14, "claw", cap=True)
        if broken:
            stump(b, *end)
        b.bone = "hull"
        # Dark shell that curves round behind the claw.
        b.lathe((0.90, -0.78, 0.0), [(0.285, 0.0, "bulb"), (0.300, 0.18, "bulb"), (0.285, 0.33, "bulb"), (0.235, 0.46, "bulb"), (0.150, 0.56, "bulb"), (0.070, 0.60, "bulb"), (0.0, 0.61, "bulb")], 16)
    if not broken:
        return
    if side < 0:
        for x, y, size, turned in ((-1.30, -1.66, 0.13, 30), (-1.06, -1.80, 0.09, 110)):
            shard(b, x, y, size, turned, "claw")
        return
    with b.at(loc=(0.90, -1.66, 0.12), rot=(0, 0, 38)):  # the tip on the ground
        b.tube([(0, 0.24, 0.02), (0.0, 0.03, 0.01), (0, -0.15, -0.03), (0, -0.34, -0.09)], [0.16, 0.135, 0.075, 0.01], 9, "claw", cap=True)
    for x, y, size, turned, part in ((1.28, -1.44, 0.13, 30, "claw"), (1.24, -1.64, 0.10, 75, "claw"), (0.58, -1.95, 0.09, 10, "claw")):
        shard(b, x, y, size, turned, part)


def stump(b, at, r):
    """Ragged end of a broken claw: teeth of uneven length round a burnt hollow."""
    teeth = [0.03, 0.09, 0.05, 0.13, 0.07, 0.02, 0.06, 0.11, 0.04, 0.08, 0.015, 0.10, 0.05, 0.07]
    n = len(teeth)

    def ring(k, out):
        return [(k * r * math.cos(math.tau * i / n), k * r * math.sin(math.tau * i / n), out(t)) for i, t in enumerate(teeth)]

    with b.at(loc=at, rot=(94, 0, 5)):
        b.loft([ring(1.004, lambda t: -0.02), ring(0.985, lambda t: t), ring(0.80, lambda t: 0.75 * t - 0.01), ring(0.55, lambda t: 0.012), ring(0.20, lambda t: 0.018)], ["claw", "torn", "wound", "wound"], floor=False, top="wound")


def shard(b, x, y, size, turned, part):
    """A flat ragged piece that lies on the ground."""
    outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
    with b.at(loc=(x, y, 0.2 * size), rot=(8, -9, turned)), solid(b):
        b.loft([[(size * u, size * v, z) for u, v in outline] for z in (-0.18 * size, 0.18 * size)], "torn", top=part)


def across(station, share):
    """Point on the blade between its inner edge (0), the ridge (0.5) and the outer edge (1)."""
    i, r, o = station
    p, q, k = (i, r, share * 2) if share < 0.5 else (r, o, share * 2 - 1)
    return tuple(mix(u, v, k) for u, v in zip(p, q))


def at_y(y):
    """Station of the wing whose ridge lies at y."""
    y = min(max(y, WING[0][1][1]), WING[-1][1][1])
    for lo, hi in zip(WING, WING[1:]):
        if lo[1][1] <= y <= hi[1][1]:
            k = (y - lo[1][1]) / (hi[1][1] - lo[1][1])
            return tuple(tuple(mix(u, v, k) for u, v in zip(p, q)) for p, q in zip(lo, hi))
    return WING[-1]


def wing(b, side, broken):
    b.bone = "wing right" if side > 0 else "wing left"

    def rows(stations):
        return [[(i[0], i[1], 0.0), i, r, o, (o[0] + 0.01, o[1], 0.0)] for i, r, o in stations]

    with b.at(mirror=side < 0):
        if not broken:
            more = 0.0 if side > 0 else 0.05  # the sprite shows more of the left one
            skin(b, rows([(i, (r[0] + more / 2, *r[1:]), (o[0] + more, *o[1:])) for i, r, o in WING]), "wing")
            return
        # The blade has split along its length; every strip ends in a ragged point, and what fell off lies behind.
        skin(b, rows([*WING[:3], at_y(0.10)]), "wing")
        for first, last, end, keep, slant in SHREDS:
            sections = []
            for y, narrow, k in ((0.02, 0.0, 0), (mix(0.02, end, 0.55), 0.10, 0.3), (end - 0.13, 0.12, 0.6), (end, 0.45, 1)):
                s0, s1 = mix(first, keep, narrow), mix(last, keep, narrow)
                p, m, q = (across(at_y(y + slant * k * e), s) for e, s in ((1, s0), (-0.4, (s0 + s1) / 2), (-1, s1)))
                sections.append([(p[0], p[1], 0.0), p, m, q, (q[0], q[1], 0.0)])
            skin(b, sections, "wing")
        for x, y, size, turned in ((1.52, 1.12, 0.22, -50), (1.28, 1.52, 0.18, 20), (1.68, 0.82, 0.12, 80), (1.46, 1.40, 0.11, 5)):
            shard(b, x, y, size, turned, "wing")


def shape(b, variant):
    damaged = variant == "damaged"
    b.bone = "hull"
    skin(b, [arch(*s) for s in HULL], "hull")
    skin(b, [[(x + s, y, z) for x, y, z in arch(*row, square=2.1)] for *row, s in SHELL], "shell")
    # Rounded lip around the shell.
    lip = arch(-1.10, 0.86, 0.53)
    with solid(b):
        b.loft([[(x * k, at, z * k) for x, _, z in lip] for at, k in ((-0.97, 0.98), (-1.05, 1.045), (-1.13, 1.055), (-1.19, 1.02), (-1.19, 0.95))], "hull", floor=False, cap=False)
    # Dark collar round the foot of the spire; its front half carries the red ring.
    rows = []
    for out, down in ((0.200, None), (0.185, 0.080), (0.120, 0.022), (-0.110, 0.022), (-0.170, 0.10)):
        points = [half_ring(90 + 18 * i, out) for i in range(20)]
        rows.append([(x, y, 0.05 if down is None else z - down) for x, y, z in points])
    b.loft(rows, "hull", floor=False, cap=False)
    b.bone = "band"
    half = HALF["bar"]
    rows = []
    turns = [-202 + 14 * i for i in range(17)]
    for i, a in enumerate(turns):
        c, s, k = math.cos(math.radians(a)), math.sin(math.radians(a)), (0.55, 1.0)[i] if i < 2 else (1.0, 0.55)[i - 15] if i > 14 else 1.0
        n = (c / HALF["a"], s / HALF["b"])
        d = math.hypot(*n)
        x, y, z = half_ring(a)
        rows.append([(x + n[0] / d * half * k * math.cos(t), y + n[1] / d * half * k * math.cos(t), z - 0.030 + half * k * math.sin(t)) for t in (math.radians(v) for v in (-35, 10, 60, 120, 170, 215))])
    skin(b, rows, "team")
    spire(b, damaged)
    emitter(b, damaged)
    for side in (-1, 1):
        claw(b, side, damaged)
        wing(b, side, damaged and side > 0)
    prune(b, ("hull", "shell", "flare") if not damaged else ())


SPOTS = 7


def lights(b, damaged):
    import numpy as np

    for i in range(SPOTS):
        if damaged and i in (0, 5):
            continue
        a = -150 + 132 * i / (SPOTS - 1)
        x, y, z = half_ring(a)
        # Nearly upwards and square to the run of the ring, else half of the disc floats beside its back end.
        n = np.array((x * 0.20, (y - HALF["y"]) * 0.7 - 0.10, 0.8))
        ahead = np.array(half_ring(a + 2)) - (x, y, z)
        n -= n @ ahead / (ahead @ ahead) * ahead
        n /= np.linalg.norm(n)
        c = np.array((x, y, z - 0.01)) + 0.088 * n
        # Outwards in the first half of the cycle, back in the second.
        for row in {i, (12 - i) % 12}:
            b.glow(c, n, 0.34, 0.26, row, np.cross(n, ahead))  # the long side runs along the ring


def charge(b, damaged):
    """Shell just outside the crystal, for ChargeGlow.gdshader."""
    lift = 0.006
    with b.at(loc=RING, rot=(TILT, 0, 0)):
        b.lathe((0, 0, 0), [(r + lift, z, "light") for r, z in CRYSTAL[2:-1]] + [(0.0, CRYSTAL[-1][1] + 2 * lift, "light")], 12)
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    s, c = math.sin(math.radians(TILT)), math.cos(math.radians(TILT))
    low, high = CRYSTAL[2][1], CRYSTAL[-1][1] + 2 * lift
    for f in b.bm.faces:
        middle = None
        for loop in f.loops:
            x, y, z = (q - o for q, o in zip(loop.vert.co, RING))
            across, up = y * c + z * s, (z * c - y * s - low) / (high - low)
            around = None if up > 0.999 else math.atan2(across, x) / math.tau
            if around is not None:
                middle = around if middle is None else middle
                around += round(middle - around)
            loop[uv].uv = (around if around is not None else middle or 0.0, up)
    if damaged:
        for i, line in enumerate(SPARKS):
            rows = []
            for k, (right, up) in enumerate(line):
                half = 0.020 if 0 < k < len(line) - 1 else 0.004
                y, _, deep, z = spine(up)
                rows.append([b.bm.verts.new((right + e * half, y - deep + 0.02, z)) for e in (-1, 1)])
            for k, (low_, high_) in enumerate(zip(rows[1:], rows)):
                f = b.face((*low_, *reversed(high_)), "light")
                for loop, across in zip(f.loops, (2, 3, 3, 2)):
                    loop[uv].uv = (across, i + 0.5)


def buildup():
    lean = (0.0, -1.15, -1.77)

    def slide(f):
        """Along its own slope out of the hull."""
        k = 1 - ramp(f, 3.5, 10.5, "smooth")
        return tuple(v * k for v in lean)

    def spire_pose(f):
        return (slide(f) if f > 2.5 else (0, 0, -30.0)), 0, (1, 1, 1)

    def emitter_pose(f):
        s = max(0.05, ramp(f, 1, 4))
        return follow(f, RING, slide(f)), math.radians(84) * (1 - ramp(f, 9.5, 19, "smooth")), (s, s, s)

    def flare_pose(f):
        """The bright copy lies round the dark crystal until the last frame."""
        at, turned, (s, _, _) = emitter_pose(f)
        s *= mix(1.03 / FLARE, 1, ramp(f, 18, 19, "smooth"))
        return at, turned, (s, s, s)

    def follow(f, pivot, moved=(0, 0, 0)):
        """Place of a part that keeps its contact with the hull while the hull grows."""
        s = max(0.05, ramp(f, 1, 4))
        return tuple(h + s * (p + d - h) - p for p, d, h in zip(pivot, moved, (0, -0.4, 0)))

    def wing_pose(side):
        """Swept back along the hull, then the blade swings out; the last bit together with the claws."""
        pivot = (0.66 * side, -0.4, 0)

        def pose(f):
            s = max(0.05, ramp(f, 1, 5))
            return follow(f, pivot), side * math.radians(24 * (1 - ramp(f, 3, 9, "smooth")) + 10 * (1 - ramp(f, 15, 19, "smooth"))), (s, s, s)

        return pose

    def spread(start, end):
        def pose(f):
            s = max(0.05, ramp(f, start, end))
            return (0, 0, -30.0 * (f < start)), 0, (s, s, s)

        return pose

    def claw_pose(side):
        def pose(f):
            k = 1 - ramp(f, 5.0, 18.5, "smooth")
            s = mix(0.35, 1, ramp(f, 5.0, 11.0))
            return (0, 0, -30.0 if f < 5 else -0.5 * k), side * math.radians(105) * k, (s, s, s)

        return pose

    zero = (0, 0, 0)
    return 19, {"hull": Bone((0, -0.4, 0), spread(1, 4)), "band": Bone((0, -0.4, 0), spread(1, 3.6)), "spire": Bone(zero, spire_pose), "emitter": Bone(RING, emitter_pose, axis="X"), "flare": Bone(RING, flare_pose, axis="X"),
                "claw left": Bone((-0.90, -0.78, 0.3), claw_pose(-1), axis="Z"), "claw right": Bone((0.90, -0.78, 0.3), claw_pose(1), axis="Z"),
                "wing left": Bone((-0.66, -0.4, 0), wing_pose(-1), axis="Z"), "wing right": Bone((0.66, -0.4, 0), wing_pose(1), axis="Z")}


# Cracks run out of the wounds and taper off: on the spire (angle x 0.45, share of the height), on hull, shell and wing from above.
CRACKS = [[(-0.33, 0.44), (-0.21, 0.53), (-0.25, 0.63), (-0.12, 0.76)], [(-0.21, 0.53), (-0.08, 0.57), (0.00, 0.67)], [(-0.55, 0.23), (-0.49, 0.13), (-0.57, 0.04)], [(-0.34, 0.29), (-0.19, 0.27), (-0.11, 0.17), (0.04, 0.13)],
          [(-0.19, 0.27), (-0.08, 0.33)], [(-0.78, 0.73), (-0.63, 0.79), (-0.60, 0.90)], [(-0.63, 0.79), (-0.50, 0.77)], [(-0.98, 0.65), (-1.04, 0.55), (-0.97, 0.46)]]
SPLITS = [[(0.98, -0.42), (0.72, -0.55), (0.58, -0.44), (0.30, -0.58)], [(0.58, -0.44), (0.52, -0.70)], [(-0.10, -1.62), (0.04, -1.42), (-0.05, -1.26), (0.16, -1.08), (0.10, -0.90)], [(0.04, -1.42), (0.28, -1.36)],
          [(-0.86, -1.02), (-0.62, -0.90), (-0.54, -0.70)], [(1.02, 0.18), (0.88, 0.02), (0.98, -0.16)]]
BURNT = [(-0.66, -1.56), (-0.40, -1.78), (-0.05, -1.90), (0.30, -1.86)]  # burnt rim of the eye, from above


def tapered(q, lines, wide):
    """1 on broken lines that start `wide` and run out to nothing; q: places in the plane of the lines, metres."""
    import numpy as np
    from paint_lib import step

    out = np.zeros(len(q), np.float32)
    for line in lines:
        long = [math.dist(a, c) for a, c in zip(line, line[1:])]
        for i, (a, c) in enumerate(zip(line, line[1:])):
            a, c = np.array(a), np.array(c)
            k = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
            w = wide / 2 * (1 - (sum(long[:i]) + k * long[i]) / sum(long)) + 0.0015
            out = np.maximum(out, step(w + 0.004, w - 0.002, np.linalg.norm(q - a - k[:, None] * (c - a), axis=1)) * np.minimum(1, w / 0.005))
    return out


def paint(t, variant):
    import materials as m
    import numpy as np
    from materials_nod import nod_black, nod_grime, nod_plates, nod_steel, nod_team, unround
    from paint_lib import mix as blend, noise, rgb, step, team_paint
    from scipy.spatial import cKDTree

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    share = np.clip((z - SPIRE[0][3]) / (SPIRE[1][3] - SPIRE[0][3]), 0, 1)
    axis, wide, deep = (mix(SPIRE[0][i], SPIRE[1][i], share) for i in range(3))
    around = np.arctan2((y - axis) / deep, x / wide)
    slope = share * math.dist(SPIRE[0][::3], SPIRE[1][::3])
    # In the buildup hull and wings lie open before the spire stands in them.
    s = t["hull wing shell"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)

    # Spire: matt, mottled in grey and ochre, light at the top and dark at the foot, a dark furrow low in the middle, a pale ridge on the left.
    s = t["tower"]
    nod_plates(t, s, around[s] * 0.5, slope[s], (), base=-19.0)
    nod_grime(t, s, around[s] * 0.5, -slope[s], 0.4)
    q = np.stack([around[s] * 0.45, slope[s] * 0.7, slope[s] * 0], 1).astype(np.float32)
    patch, own = noise(q, 9, 3, 310) + 0.35 * (noise(q, 30, 3, 311) - 0.5), noise(q, 7, 3, 312)
    m.darken(t, s, 7 * step(0.52, 0.60, patch) - 6 * step(0.46, 0.38, patch))
    ochre = step(0.49, 0.58, own + 0.3 * (noise(q, 26, 3, 313) - 0.5))
    m.retint(t, s, to=(82, 10.0), w=0.9 * ochre)
    m.darken(t, s, np.interp(share[s] + 0.10 * (noise(p[s], 5, 4, 301) - 0.5), (0.0, 0.18, 0.5, 0.78, 1.0), (12, 10, 4, -6, -9)))
    off = (around[s] + math.radians(66) + 0.10 * (share[s] - 0.25)) * mix(0.50, 0.30, share[s]) + 0.04 * (noise(p[s], 6, 3, 314) - 0.5)
    low = step(0.02, 0.10, share[s]) * step(0.56, 0.34, share[s])
    furrow = step(0.095, 0.030, np.abs(off)) * low
    t.ao[s] *= 1 - 0.6 * furrow
    m.darken(t, s, 32 * furrow - 9 * step(0.075, 0.025, np.abs(off + 0.15) + 0.04 * (patch - 0.5)) * low - 7 * step(0.06, 0.02, np.abs(off - 0.17)) * low)
    t.h[s] -= 0.025 * furrow
    left = step(0.055, 0.020, np.abs(around[s] + math.radians(128)) * mix(0.50, 0.30, share[s]) + 0.05 * (noise(p[s], 9, 3, 315) - 0.5))
    m.darken(t, s, -8 * left * step(0.05, 0.25, share[s]))
    ridge = np.interp(y, [r[1][1] for r in WING], [r[1][0] for r in WING])
    outer = np.interp(y, [r[2][1] for r in WING], [r[2][0] for r in WING])
    inner = np.interp(y, [r[0][1] for r in WING], [r[0][0] for r in WING])
    for name, u, v, base, broad in (("wing", np.abs(x) - ridge, y, -29.0, 4.0), ("hull", x, y, -21.0, 5.0)):
        s = t[name]
        nod_plates(t, s, u[s], v[s], (), base=base, seed=len(name))
        nod_grime(t, s, u[s], v[s], 0.2, seed=len(name), broad=broad)
        m.retint(t, s, to=(250, 1.0 if name == "wing" else 3.0), w=0.9)  # neutral grey in the sprite, and the lamps of the half ring shine on it
    # The left wing lies square to the sun.
    m.darken(t, t["wing"] & (x < 0), 8)
    # Two long joints that follow the sweep of the blade, its outer face a little lighter than the inner one, worn ridge and edge.
    s = t["wing"] & (n[:, 2] > 0.3)
    u = np.abs(x[s]) - 0.05 * (x[s] < 0)
    over = np.where(u > ridge[s], 0.5 + 0.5 * (u - ridge[s]) / (outer[s] - ridge[s]), 0.5 * (u - inner[s]) / (ridge[s] - inner[s]))
    broad = outer[s] - inner[s]
    joint = np.zeros(len(u), np.float32)
    for at, first, last in ((0.27, -0.10, 1.05), (0.76, -0.50, 1.30)):
        joint = np.maximum(joint, step(0.019, 0.009, np.abs(over - at) * broad) * step(first, first + 0.05, y[s]) * step(last, last - 0.05, y[s]))
    m.darken(t, s, 11 * joint - 4 * step(0.50, 0.53, over) + 3 * step(0.47, 0.30, over))
    t.h[s] -= 0.007 * joint
    worn = step(0.034, 0.012, np.abs(over - 0.5) * broad) + step(0.05, 0.02, (1 - over) * broad)
    m.darken(t, s, -9 * np.minimum(worn, 1) * step(0.42, 0.58, noise(p[s], 5, 3, 304)))
    s = t["claw"]
    nod_steel(t, s, "nod_dark", -13, 0.9)
    # Both claws are worn pale along their back; the left one is cut by two furrows.
    m.darken(t, s, -6 * step(0.55, 0.95, n[s, 2] + 0.35 * (noise(p[s], 6, 4, 305) - 0.5)) + 5 * step(0.2, -0.4, n[s, 2]))
    left = s & (x < 0) & (y < -1.05)
    middle = np.interp(-y[left], [-q[1] for q, _ in CLAW[-1]], [-q[0] for q, _ in CLAW[-1]])
    thick = np.interp(-y[left], [-q[1] for q, _ in CLAW[-1]], [r for _, r in CLAW[-1]])
    furrow = np.minimum(np.abs((x[left] - middle) / thick + 0.42), np.abs((x[left] - middle) / thick - 0.38))
    m.darken(t, left, 13 * step(0.16, 0.05, furrow) * step(-1.10, -1.25, y[left]) * (n[left, 2] > 0))
    nod_steel(t, t["strut"], "machinery", 0)
    nod_steel(t, t["collar"], "nod_dark", -8)
    m.coat(t, t["ring"], "steel_dark", -8)
    m.coat(t, t["shell"], "machinery", -15)
    m.retint(t, t["shell"], to=(275, 1.5))
    m.coat(t, t["black"], "machinery", -6)
    m.coat(t, t["torn"], "machinery", -8)
    m.coat(t, t["inside"], "gap", 0)
    m.smudge(t, t["torn"], "rust", 0.45 * step(0.52, 0.66, noise(p[t["torn"]], 8, 4, 9)))
    s = t["torn"] & (z > 0.3)
    m.smudge(t, s, "soot", 0.8 * step(0.38, 0.55, noise(p[s], 6, 4, 317)))
    t.metal[s] = 0
    m.coat(t, t["bulb"], "machinery", -14)
    m.retint(t, t["bulb"], to=(240, 2.0))
    m.chips(t, t["claw"], size=0.5)
    m.finish(t, ~t["team crystal torn inside wound flare"], 0.8)
    s = t["tower"]
    t.rough[s], t.metal[s] = np.maximum(t.rough[s], 0.78), 0
    s = t["hull bulb wing"]
    t.rough[s], t.metal[s] = np.maximum(t.rough[s], 0.62), 0
    # Dark gap between hull and wings.
    s = t["wing"] & (y < 0.55)
    nod_black(t, s, 0.75 * step(0.20, 0.04, np.abs(x[s]) - inner[s] + 0.10 * (noise(p[s], 5, 3, 316) - 0.5)) * step(0.55, 0.25, y[s]))
    s = t["hull"] & (y > -0.85) & (y < 0.6) & (z < 0.42)
    nod_black(t, s, 0.7 * step(0.42, 0.26, z[s]) * step(0.62, 0.72, np.abs(x[s])))

    # Shell: black with a comb of pits that shows close by.
    s = t["shell"]
    # Measured along the surface, so that the pits are not stretched at the steep rim.
    run = np.concatenate([[0], np.cumsum([math.hypot(c[0] - a[0], c[2] - a[2]) for a, c in zip(SHELL, SHELL[1:])])])
    over = np.interp(-y[s], [-q[0] for q in SHELL], run)
    u, v = 0.90 * np.arcsin(np.clip(x[s] / 0.96, -1, 1)) / 0.112, over / 0.097
    row = np.round(v)
    near = np.hypot((u - np.round(u - 0.5 * (row % 2)) - 0.5 * (row % 2)) * 0.112, (v - row) * 0.097)
    pit = step(0.041, 0.033, near)
    nod_black(t, s, 0.62 + 0.36 * pit)
    t.h[s] -= 0.004 * pit
    nod_black(t, t["black"], 0.55)
    nod_black(t, t["inside"], 0.8)
    # Two dark windows under the collar.
    s = t["tower"] & (n[:, 1] < -0.4)
    window = np.maximum(np.abs(np.abs(x[s]) - 0.150) - 0.042, np.abs(z[s] - 1.70) - 0.052)
    nod_black(t, s, step(0.005, -0.005, window))

    s = t["team"]
    nod_team(t, s, 44, 0.4, seed=5)
    # Bed of the running light, along the crest of the half ring.
    r = np.hypot(x / HALF["a"], (y - HALF["y"]) / HALF["b"])
    band = t["team"] & (z > 0.30) & (z < 0.68) & (y < HALF["y"] + 0.12) & (r > 0.75)
    t.metal[band] = 0
    off = np.abs((r[band] - 1) * np.hypot(x[band], y[band] - HALF["y"]) / r[band])
    bed = step(0.036, 0.026, off) * (y[band] < HALF["y"] + 0.06)
    m.darken(t, band, 12 * bed)
    t.h[band] -= 0.006 * bed
    t.glow[band] = rgb(80, 5, 3) * bed[:, None]
    m.darken(t, t["hull"] & (y < -0.94), 5)  # the lip
    # Crystal in the owner's colour: glossy, brighter towards the tip, with an ember inside. The ember is red for every owner, like the charge
    # and the beam; most of the brightness comes from the paint, so that it stays the owner's colour.
    s = t["crystal"]
    way = np.array((0, -math.sin(math.radians(TILT)), math.cos(math.radians(TILT))), np.float32)
    along = (p[s] - np.array(RING, np.float32)) @ way
    team_paint(t, s, 0.98, 5.0)
    t.col[s] *= (0.72 + 0.4 * step(0.2, 0.9, along))[:, None]
    t.rough[s], t.h[s] = 0.16, 0
    t.glow[s] = rgb(178, 12, 7) * (EMBER * (0.24 + 0.22 * step(0.05, 0.75, along)) * (0.75 + 0.5 * noise(p[s], 6, 3, 50)))[:, None]
    s = t["flare"]
    m.coat(t, s, "team", 12)
    m.retint(t, s, to=(0, 0.0))
    t.rough[s], t.metal[s], t.h[s], t.ao[s] = 0.45, 0, 0, 1
    if not damaged:
        return
    whole = t["tower hull shell wing claw team collar bulb"]
    ground = z < 0.10
    broken = p[t["torn wound"] & ~ground][::4]
    d, _ = cKDTree(broken).query(p[whole], distance_upper_bound=0.6, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 1.5 + 0.045)  # not at the very edge: the bare rim would look drawn
    # Burnt out: dark red-brown, no owner's colour.
    s = t["wound inside"]
    cloud = noise(p[s], 7, 4, 62)
    t.col[s] = blend(rgb(16, 7, 6), rgb(96, 20, 12), step(0.40, 0.64, cloud) * np.where(t["wound"][s], 1.0, 0.6))
    t.rough[s], t.metal[s], t.ao[s] = 0.9, 0, np.maximum(t.ao[s], 0.55)
    t.glow[s] = rgb(72, 6, 3) * (step(0.46, 0.68, cloud) * np.where(t["wound"][s], 1.0, 0.15))[:, None]
    # Cracks branch out from the wounds and run out to nothing.
    mask = np.zeros(len(z), np.float32)
    rag = 0.035 * np.stack([noise(p, 9, 4, 35 + i) - 0.5 for i in range(2)], 1)
    s = t["tower"]
    mask[s] = tapered(np.stack([around[s] * 0.45, slope[s]], 1) + rag[s], [[(a, k * math.dist(SPIRE[0][::3], SPIRE[1][::3])) for a, k in line] for line in CRACKS], 0.034)
    s = t["hull shell wing"] & (n[:, 2] > 0.1)
    mask[s] = np.maximum(mask[s], tapered(p[s][:, :2] + rag[s], SPLITS, 0.040))
    t.col[:] = m.shade(t.col, -17 * mask)
    t.h[:] -= 0.0025 * mask
    # The eye has burnt along its lower rim: the comb is broken there, dull red deep in the pits, brown around them; brown scorch above.
    s = t["shell"]
    q, near = p[s][:, :2], np.full(int(s.sum()), 9.0, np.float32)
    for a, c in zip(BURNT, BURNT[1:]):
        a, c = np.array(a), np.array(c)
        k = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(q - a - k[:, None] * (c - a), axis=1))
    cloud, fine = noise(p[s], 6, 4, 33) - 0.5, noise(p[s], 16, 4, 61)
    zone = step(0.24, 0.08, near + 0.40 * cloud)
    scorch = 0.7 * step(0.75, 0.45, np.hypot(x[s], y[s] + 1.45) + 0.5 * cloud) * step(0.52, 0.62, noise(p[s], 9, 4, 63))
    t.col[s] = blend(t.col[s], rgb(52, 31, 24), 0.85 * np.maximum(scorch, zone * step(0.38, 0.55, fine)))
    red = zone * step(0.50, 0.66, 0.85 * fine + 0.20 * pit)
    t.col[s] = blend(t.col[s], rgb(74, 14, 9), red)
    t.ao[s] = np.maximum(t.ao[s], 0.6 * np.maximum(zone, scorch))
    t.metal[s] *= 1 - np.maximum(zone, scorch)
    t.glow[s] = rgb(70, 5, 2) * (red * (0.35 + 0.65 * step(0.22, 0.04, near + 0.2 * cloud)))[:, None]
