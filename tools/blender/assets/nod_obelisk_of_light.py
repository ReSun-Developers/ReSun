"""Obelisk of Light (NAOBEL), 2x2 cells: a leaning spire on a crouching, beetle-like base. It looks towards -Y.

After the original sprite: dark front shell between two claws, swept wings, the running light in the red half ring round the foot
of the spire, and the crystal in its ring with the black thorn behind it. The spire leans to +Y, the crystal back to -Y. The spire
is one smooth, round and straight shell of worn metal between two dark collars, with an open head of struts, as on
the Rewire model by gangster (2014)."""
import math

from buildup_poses import Bone, late, mix, ramp
from gdi_construction_yard import solid
from gdi_component_tower import prune, torn

NAME = "nod_obelisk_of_light"
FOLDER, ART = "structures/nod", "structures/nod/nod_obelisk_of_light_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["shell", "hull", "wing", "claw", "tower", "collar", "strut", "team", "crystal", "ring", "black", "steel", "torn"]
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
# Sparks in the hole of the damaged spire, which flash while the crystal drops out: (to the right, up the slope).
SPARKS = [[(-0.15, 0.13), (-0.08, 0.05), (-0.09, 0.00), (0.01, -0.04), (0.02, -0.10), (0.11, -0.15)],
          [(0.07, 0.17), (0.02, 0.08), (0.06, 0.03), (-0.04, -0.03), (-0.05, -0.12)]]

# Spire: y of the axis, half width, half depth, height at the foot and under the upper collar. Straight in between; lean and
# taper are measured on the original sprite.
SPIRE = [(-0.12, 0.61, 0.37, 0.22), (0.922, 0.317, 0.211, 1.846)]
# Hull: y, half width, height of its arched sections. The shell in front sits a little deeper.
HULL = [(-1.13, 0.80, 0.50), (-1.02, 0.90, 0.60), (-0.60, 0.94, 0.62), (-0.22, 0.88, 0.50), (0.35, 0.80, 0.34), (0.85, 0.58, 0.22), (1.12, 0.30, 0.10)]
SHELL = [(-1.05, 0.76, 0.47), (-1.30, 0.75, 0.46), (-1.55, 0.66, 0.38), (-1.76, 0.50, 0.26), (-1.90, 0.30, 0.13), (-1.97, 0.10, 0.03)]
# Wing towards +X: inner edge, ridge, outer edge.
WING = [((0.78, -0.70, 0.44), (0.93, -0.84, 0.42), (1.09, -0.88, 0.07)), ((0.72, -0.30, 0.42), (1.02, -0.62, 0.48), (1.30, -0.82, 0.10)), ((0.74, 0.02, 0.30), (1.20, -0.28, 0.38), (1.62, -0.42, 0.06)),
        ((0.80, 0.35, 0.20), (1.32, 0.16, 0.29), (1.81, 0.06, 0.05)), ((0.88, 0.75, 0.13), (1.36, 0.62, 0.21), (1.86, 0.55, 0.05)),
        ((0.98, 1.15, 0.09), (1.38, 1.08, 0.15), (1.78, 1.04, 0.04)), ((1.08, 1.50, 0.06), (1.33, 1.46, 0.10), (1.59, 1.45, 0.03)),
        ((1.20, 1.78, 0.02), (1.27, 1.80, 0.04), (1.36, 1.78, 0.02))]
CLAW = [((0.80, -0.68, 0.34), 0.18), ((0.98, -0.92, 0.40), 0.25), ((1.04, -1.20, 0.42), 0.265), ((1.01, -1.46, 0.39), 0.225), ((0.92, -1.72, 0.34), 0.14),
        ((0.78, -1.96, 0.30), 0.012)]
# Half ring round the foot of the spire: middle, half axes, height in front and at its ends, half width of the bar.
HALF = dict(y=0.0, a=0.735, b=0.415, front=0.535, end=0.385, bar=0.098)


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


def section(k, n=22, grow=0.0):
    """Rounded section of the spire, from the middle of the back."""
    y, hx, hy, z = spine(k)
    out = []
    for i in range(n):
        a = math.tau * i / n + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        out.append(((hx + grow) * math.copysign(abs(c) ** 0.86, c), y + (hy + grow) * math.copysign(abs(s) ** 0.86, s), z))
    return out


def spire(b, damaged):
    b.bone = "spire"
    # The hole of the damaged spire needs finer faces for a ragged edge.
    skin(b, [section(k) for k in ((0, 0.13, 0.28, 0.45, 0.62, 0.81, 1) if damaged else (0, 0.3, 0.6, 1))], "tower")
    # Upper collar: a rounded ring that lies square to the leaning shell, dark and hollow inside.
    n = 18
    rows = [[(x, y, z + lift + 0.10 * (y - spine(1)[0])) for x, y, z in section(1, n, grow)]
            for grow, lift in ((0.0, -0.045), (0.040, -0.020), (0.056, 0.030), (0.044, 0.078), (0.008, 0.095), (-0.045, 0.085), (-0.065, -0.010))]
    b.loft(rows, ["collar"] * 5 + ["black"], floor=False, top="black")
    # One slim strut on each side from the collar to the ring of the crystal; the space between them is open.
    for side in (-1, 1):
        with b.at(mirror=side < 0):
            b.prism([(0.195, 0.735, 1.815), (0.265, 0.745, 1.815), (0.265, 0.985, 1.830), (0.195, 0.995, 1.830)],
                    [(0.215, 1.000, 2.190), (0.285, 1.005, 2.190), (0.285, 1.150, 2.250), (0.215, 1.155, 2.250)], "strut")
            # Red fins behind the foot, curved like thorns.
            skin(b, [[(0.38 - w, y, 0.10), (0.38 + w, y, 0.10), (0.375 + w * 0.8, y, h * 0.72), (0.37, y, h), (0.365 - w * 0.8, y, h * 0.72)]
                     for y, w, h in ((0.20, 0.070, 0.84), (0.36, 0.085, 0.86), (0.56, 0.080, 0.77), (0.74, 0.066, 0.60), (0.90, 0.048, 0.425), (1.04, 0.028, 0.29), (1.17, 0.008, 0.20))], "team")


CRYSTAL = [(0.0, -0.10), (0.15, -0.06), (0.222, 0.05), (0.205, 0.17), (0.150, 0.40), (0.078, 0.67), (0.0, 0.92)]


def emitter(b):
    b.bone = "emitter"
    with b.at(loc=RING, rot=(TILT, 0, 0)):
        b.lathe((0, 0, 0), [(r, z, "crystal") for r, z in CRYSTAL], 12)
        ring = [(0.215, -0.07), (0.285, -0.08), (0.315, -0.02), (0.300, 0.05), (0.235, 0.075)]
        b.lathe((0, 0, 0), [(r, z, "ring") for r, z in ring + ring[:1]], 16)
        # Thorn on the other side.
        b.lathe((0, 0, 0), [(0.0, -0.92, "black"), (0.055, -0.68, "black"), (0.135, -0.40, "black"), (0.205, -0.17, "black"), (0.225, -0.05, "black")], 10)


def claw(b, side, broken):
    b.bone = "claw right" if side > 0 else "claw left"
    with b.at(mirror=side < 0):
        line = CLAW[:3] + [((1.035, -1.32, 0.41), 0.25)] if broken else CLAW
        b.tube([p for p, _ in line], [r for _, r in line], 10, "claw", cap=True)
        b.bone = "hull"
        b.lathe((0.90, -0.80, 0.0), [(0.25, 0.0, "black"), (0.25, 0.42, "black"), (0.20, 0.54, "black"), (0.09, 0.60, "black"), (0.0, 0.61, "black")], 12)
    if broken:
        import random

        rng = random.Random(2)
        # Face of the break, and the tip on the ground.
        with b.at(loc=(1.036, -1.325, 0.41), rot=(94, 0, 5)):
            b.lathe((0, 0, 0), [(0.235, 0.0, "torn"), (0.15, 0.035, "torn"), (0.09, -0.02, "torn"), (0.0, 0.01, "torn")][::1], 9)
        with b.at(loc=(0.96, -1.72, 0.12), rot=(0, 0, 38)):
            b.tube([(0, 0.24, 0.02), (0.0, 0.03, 0.01), (0, -0.15, -0.03), (0, -0.34, -0.09)], [0.16, 0.135, 0.075, 0.01], 9, "claw", cap=True)
        for x, y, s, part in ((1.34, -1.42, 0.10, "claw"), (1.22, -1.62, 0.06, "black"), (0.62, -1.93, 0.07, "claw"), (1.48, -1.12, 0.07, "wing")):
            b.box((x, y, s * 0.28), (s, s * 0.8, s * 0.56), part, yaw=rng.uniform(0, 90), taper=s * 0.16)


def wing(b, side, broken):
    b.bone = "wing right" if side > 0 else "wing left"

    def rows(stations):
        return [[(i[0], i[1], 0.0), i, r, o, (o[0] + 0.01, o[1], 0.0)] for i, r, o in stations]

    with b.at(mirror=side < 0):
        if not broken:
            skin(b, rows(WING), "wing")
            return
        # Torn off across the blade; what is behind it lies in shards.
        cut = [((0.93, 0.95, 0.11), (1.28, 0.70, 0.21), (1.84, 0.42, 0.05))]
        skin(b, rows(WING[:3] + cut), "wing")
        skin(b, [[(x, y + 0.004, z * 0.98) for x, y, z in rows(cut)[0]], [(x * 0.99 + 0.012, y + 0.10 - 0.09 * (j % 2), z * 0.55) for j, (x, y, z) in enumerate(rows(cut)[0])]], "torn")
        for at, turn, lean, size in (((1.10, 1.32, 0.05), 20, 9, (0.20, 0.34)), ((1.44, 1.00, 0.05), -35, 12, (0.17, 0.26)), ((1.30, 1.66, 0.035), 65, 6, (0.10, 0.20)),
                                     ((1.60, 1.34, 0.03), 10, 10, (0.08, 0.13))):
            u, v = size
            with b.at(loc=at, rot=(lean, -lean, turn)):
                b.prism([(-u, -v * 0.7, -0.03), (u * 0.5, -v, -0.03), (u, v * 0.2, -0.03), (u * 0.1, v, -0.03), (-u * 0.8, v * 0.3, -0.03)],
                        [(-u * 0.9, -v * 0.6, 0.03), (u * 0.45, -v * 0.9, 0.03), (u * 0.9, v * 0.2, 0.03), (u * 0.1, v * 0.85, 0.03), (-u * 0.7, v * 0.25, 0.03)], "wing", floor=True)


def shape(b, variant):
    from nod_hand_of_nod import strip, wound

    damaged = variant == "damaged"
    b.bone = "hull"
    skin(b, [arch(*s) for s in HULL], "hull")
    skin(b, [arch(*s, square=2.1) for s in SHELL], "shell")
    # Rounded lip around the shell.
    lip = [p for p in arch(-1.10, 0.82, 0.52)]
    strip(b, lip, [(p[0], -0.35, p[2]) for p in lip], 0.13, 0.055, "hull")
    # Dark collar round the foot of the spire; its front half carries the red ring.
    rows = []
    for out, down in ((0.200, None), (0.185, 0.080), (0.120, 0.022), (0.0, 0.010), (-0.110, 0.022), (-0.170, 0.10)):
        points = [half_ring(90 + 15 * i, out) for i in range(24)]
        rows.append([(x, y, 0.05 if down is None else z - down) for x, y, z in points])
    b.loft(rows, "black", floor=False, cap=False)
    b.bone = "band"
    half = HALF["bar"]
    rows = []
    for i, a in enumerate(range(-202, 23, 14)):
        c, s, k = math.cos(math.radians(a)), math.sin(math.radians(a)), (0.35, 0.8)[i] if i < 2 else (0.8, 0.35)[i - 15] if i > 14 else 1.0
        n = (c / HALF["a"], s / HALF["b"])
        d = math.hypot(*n)
        x, y, z = half_ring(a)
        rows.append([(x + n[0] / d * half * k * math.cos(t), y + n[1] / d * half * k * math.cos(t), z - 0.030 + half * k * math.sin(t)) for t in (math.radians(v) for v in (-35, 5, 45, 90, 135, 175, 215))])
    skin(b, rows, "team")
    spire(b, damaged)
    emitter(b)
    for side in (-1, 1):
        claw(b, side, damaged and side > 0)
        wing(b, side, damaged and side > 0)
    if damaged:
        b.bone = "spire"
        wound(b, (-0.05, -0.05, 0.92), 0.27, 0.16, ("tower",), seed=7, away=(0, 0.85, -0.35), squash=(1, 1, 1.15), cuts=2)
    prune(b, ("hull", "shell") if not damaged else ())


SPOTS = 7


def lights(b, damaged):
    for i in range(SPOTS):
        if damaged and i in (1, 5):
            continue
        a = -172 + 164 * i / (SPOTS - 1)
        x, y, z = half_ring(a)
        n = (x * 0.55, (y - HALF["y"]) * 0.9, 0.8)
        d = math.hypot(*n)
        c = tuple(q + v / d * 0.105 for q, v in zip((x, y, z - 0.01), n))
        # Outwards in the first half of the cycle, back in the second.
        for row in {i, (12 - i) % 12}:
            b.glow(c, n, 0.42, 0.26, row)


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
                rows.append([b.bm.verts.new((right + e * half - 0.05, 0.01 + 0.47 * up, 0.92 + 0.88 * up)) for e in (-1, 1)])
            for k, (low_, high_) in enumerate(zip(rows[1:], rows)):
                f = b.face((*low_, *reversed(high_)), "light")
                for loop, across in zip(f.loops, (2, 3, 3, 2)):
                    loop[uv].uv = (across, i + 0.5)


def buildup():
    lean = (0.0, -1.14, -1.78)

    def slide(f):
        """Along its own slope out of the hull."""
        k = 1 - ramp(f, 3.5, 10.5, "smooth")
        return tuple(v * k for v in lean)

    def spire_pose(f):
        return (slide(f) if f > 2.5 else (0, 0, -30.0)), 0, (1, 1, 1)

    def emitter_pose(f):
        s = max(0.05, ramp(f, 1, 4))
        return slide(f), math.radians(84) * (1 - ramp(f, 9.5, 19, "smooth")), (s, s, s)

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
    return 19, {"hull": Bone((0, -0.4, 0), spread(1, 4)), "band": Bone((0, -0.4, 0), spread(1, 3.6)), "spire": Bone(zero, spire_pose), "emitter": Bone(RING, emitter_pose, axis="X"),
                "claw left": Bone((-0.90, -0.80, 0.3), claw_pose(-1), axis="Z"), "claw right": Bone((0.90, -0.80, 0.3), claw_pose(1), axis="Z"),
                "wing left": Bone((-0.75, -0.4, 0), spread(2, 5)), "wing right": Bone((0.75, -0.4, 0), spread(1.6, 4.6))}


def paint(t, variant):
    import numpy as np
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    def slate(sel, colour, grime=1.0):
        """Dark plate with soft runs, pale worn edges and dirt at the foot."""
        q = p[sel]
        fine = noise(q, 26, 3, 2)
        runs = noise(q, (7, 7, 1.6), 4, 3)
        c = mix(colour * 0.80, colour * 1.20, noise(q, 2.2, 5, 1))
        c = mix(c, colour * 0.66, 0.5 * step(0.54, 0.74, runs))
        c = mix(c, rgb(112, 98, 62), 0.36 * grime * step(0.52, 0.72, noise(q, (3.8, 3.8, 1.8), 4, 4)))
        c = mix(c, rgb(112, 92, 62), 0.5 * step(0.20, 0.0, q[:, 2] + 0.14 * (noise(q, 6, 4, 6) - 0.5)))
        c = mix(c, colour * 0.45, 0.5 * step(0.55, 0.15, t.ao[sel]))
        c = mix(c, np.minimum(colour * 1.8, 1), 0.5 * t.edge[sel] * step(0.38, 0.6, fine))
        t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
        t.rough[sel] = 0.55 + 0.25 * (runs - 0.5)
        t.metal[sel] = 0.35
        t.h[sel] += 0.0012 * fine

    slate(t["hull"], rgb(55, 55, 59), 0.3)
    slate(t["wing"], rgb(56, 56, 61), 0.2)
    slate(t["claw"], rgb(86, 86, 91), 0.15)
    slate(t["tower"], rgb(80, 78, 74), 0.8)
    slate(t["black"], rgb(36, 36, 40), 0.0)
    metal(t, t["strut"], rgb(92, 90, 86), 1.0, 0.60, 0.4)
    metal(t, t["collar"], rgb(78, 72, 66), 1.1, 0.45, 0.6)
    metal(t, t["ring"], rgb(120, 120, 128), 1.0, 0.4, 0.7)
    metal(t, t["steel"], rgb(66, 66, 72), 1.0, 0.45, 0.6)
    # Shell: near black with a fine honeycomb that only shows close by.
    s = t["shell"]
    metal(t, s, rgb(27, 27, 30), 0.4, 0.62, 0.35)
    u, v = x[s] / 0.075, y[s] / 0.065
    v2 = np.round(v)
    near = np.hypot((u - np.round(u - 0.5 * (v2 % 2)) - 0.5 * (v2 % 2)) * 0.075, (v - v2) * 0.065)
    pit = step(0.026, 0.020, near)
    t.col[s] = mix(t.col[s], rgb(12, 12, 14), 0.75 * pit)
    t.h[s] -= 0.004 * pit
    # Wings: long feathers that follow the sweep, as the sprite hints.
    s = t["wing"] & (n[:, 2] > 0.3)
    across = np.abs(x[s]) - np.interp(y[s], [r[1][1] for r in WING], [r[1][0] for r in WING])
    groove(s, step(0.012, 0.006, np.abs(across - 0.13)) * (y[s] > -0.45) * (y[s] < 1.35) + step(0.012, 0.006, np.abs(across + 0.14)) * (y[s] > -0.05) * (y[s] < 1.25), 0.45)
    team_paint(t, t["team"], 0.86, 0.68)
    # Bed of the running light, along the crest of the half ring.
    s = t["team"] & (np.hypot(x / (HALF["a"] + 0.12), (y - HALF["y"]) / (HALF["b"] + 0.12)) < 1.02) & (z > 0.30) & (np.hypot(x / (HALF["a"] - 0.12), (y - HALF["y"]) / (HALF["b"] - 0.12)) > 0.98)
    r = np.hypot(x[s] / HALF["a"], (y[s] - HALF["y"]) / HALF["b"])
    long = np.hypot(x[s], y[s] - HALF["y"]) / r
    bed = step(0.034, 0.027, np.abs((r - 1) * long)) * (y[s] < HALF["y"] + 0.06)
    groove(s, bed, 0.35, 0.006)
    t.glow[s] = rgb(90, 6, 3) * bed[:, None]
    # Crystal in the owner's colour, lit from the ring.
    s = t["crystal"]
    axis = np.array((0, -math.sin(math.radians(TILT)), math.cos(math.radians(TILT))), np.float32)
    along = (p[s] - np.array(RING, np.float32)) @ axis
    team_paint(t, s, 0.90, 5.0)
    t.col[s] *= (0.72 + 0.4 * step(0.2, 0.9, along))[:, None]
    t.rough[s], t.h[s] = 0.16, 0
    # At rest only an ember: the shade side stays dark, as in the first frame of the original's charge.
    ember = (0.24 + 0.22 * step(0.05, 0.75, along)) * (0.75 + 0.5 * noise(p[s], 6, 3, 50))
    t.glow[s] = rgb(178, 12, 7) * ember[:, None]
    # Two dark windows under the collar.
    s = t["tower"] & (n[:, 1] < -0.5)
    window = np.maximum(np.abs(np.abs(x[s]) - 0.115) - 0.030, np.abs(z[s] - 1.715) - 0.042)
    t.col[s] = mix(t.col[s], rgb(14, 14, 16), step(0.004, -0.004, window))
    # Worn metal: fine scratches down the shell, a broad sheen on its front, shade towards the foot.
    s = t["tower"]
    slope = z[s] * 0.88 + y[s] * 0.47
    fine = noise(np.stack([p[s, 0] * 34, (y[s] - 0.6 * z[s]) * 34, slope * 3.0], 1).astype(np.float32), 1.0, 3, 71)
    t.col[s] *= (0.80 + 0.42 * fine)[:, None]
    t.col[s] = mix(t.col[s], rgb(142, 139, 130), 0.45 * step(0.62, 0.74, fine * 0.6 + 0.4 * noise(p[s], 7, 3, 72)))
    t.col[s] *= (1 - 0.30 * step(0.95, 0.45, z[s]))[:, None]
    t.rough[s] = 0.50
    t.metal[s] = 0.5
    torn(t, t["torn"])
    if damaged:
        spots = [((-0.05, -0.05, 0.92), 0.40, 1.0), ((1.0, -1.35, 0.4), 0.42, 1.0), ((1.25, 0.85, 0.1), 0.55, 0.9), ((-0.30, -1.62, 0.3), 0.46, 0.8), ((-0.3, 0.6, 1.5), 0.25, 0.7)]
        cloud = noise(p, 7, 4, 33) - 0.5
        soot, close = np.zeros(len(p)), np.zeros(len(p))
        for at, r, k in spots:
            d = np.linalg.norm(p - np.array(at, np.float32), axis=1)
            soot = np.maximum(soot, k * step(r, r * 0.35, d + 0.8 * r * cloud))
            close = np.maximum(close, step(r * 2.2, r * 1.1, d + r * cloud))
        solid_ = t["hull shell wing claw tower team"]
        crack = fractures(p * 1.4 - (0, 0, 0.1)) * solid_ * np.maximum(close, step(0.56, 0.62, noise(p, 1.6, 2, 32)))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.007 * crack
        t.col[:] = mix(t.col, rgb(26, 25, 27), 0.85 * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
        t.metal *= 1 - 0.7 * soot
        # Embers behind the burst comb of the shell.
        s = t["shell"]
        ember = step(0.46, 0.15, np.hypot(x[s] + 0.25, y[s] + 1.62) + 0.25 * cloud[s]) * step(0.50, 0.66, noise(p[s], 11, 3, 61)) * (0.4 + 0.6 * pit)
        t.glow[s] = rgb(190, 26, 8) * ember[:, None]
