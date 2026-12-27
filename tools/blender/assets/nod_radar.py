"""Nod Radar, 2x2 cells: a stepped cone between two broad winged skirts, open towards -Y, with a big dish that turns.

After Westwood's render (terraces, winged skirt, ramp with the emblem between two doorways, gilded mesh of the dish) and
the sprite NARADR (size, team colour: ring round the neck and the emblem's shield)."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp, rise
from nod_hand_of_nod import limb, rubble, soot, torn, unit, wound

NAME = "nod_radar"
FOLDER, ART = "structures/nod", "structures/nod/nod_radar_art.tres"
SIZE = {"": 1024, "damaged": 1024, "dish": 1024, "dish_damaged": 1024}
VARIANTS = ("", "damaged", "dish", "dish_damaged")
PARTS = ["cone", "step", "skirt", "edge", "ramp", "frame", "team", "shield", "dark", "neck", "steel", "mesh", "back", "rim", "mast", "lamp", "gold", "torn"]
BEVEL = 0.012

C = (0.0, 0.06)
WALL = [(1.40, 0.0), (1.24, 0.42), (1.09, 0.80)]
DOORS = ((-124, -108), (-72, -56))
WINGS = (-41, 221)  # the skirt goes round the back from here to there
AXIS = np.array((0.0, -0.624, 0.7814))  # where the dish looks
VERTEX = np.array((0.0, 0.10, 2.33))
DISH_R, DISH_D = 0.97, 0.25
SKIRT_HOLE = (1.38, -0.46, 0.42)
# Outline of paint_lib.nod_shield(), which can't be imported in Blender, and the width of the emblem.
NOD_FRAME = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))
SIGN = 0.60


def bar(b, a, z, width, height, part):
    """Builder.beam, but unfolded in one piece."""
    a, z = np.array(a, float), np.array(z, float)
    d = unit(z - a)
    side = unit(np.cross((0, 0, 1.0), d)) * width / 2
    up = unit(np.cross(d, side)) * height / 2
    ring = [side - up, side + up, -side + up, -side - up]
    b.loft([[tuple(a + r) for r in ring], [tuple(z + r) for r in ring]], part)


def panel(b, corners, height, part, inset=0.02):
    """Raised plate on four corners, counter-clockwise from outside."""
    c = [np.array(p, float) for p in corners]
    n = unit(np.cross(c[2] - c[0], c[3] - c[1]))
    mid = sum(c) / 4
    lo, hi = [b.bm.verts.new(p - n * 0.02) for p in c], [b.bm.verts.new(p + n * height + unit(mid - p) * inset) for p in c]
    for i in range(4):
        b.face((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def on(az, r, z):
    a = math.radians(az)
    return (C[0] + r * math.cos(a), C[1] + r * math.sin(a), z)


def wall_r(z):
    return float(np.interp(z, [q[1] for q in WALL], [q[0] for q in WALL]))


def cone(b, damaged):
    b.bone = "cone"
    cuts = sorted({a for d in DOORS for a in d} | {-90, -139, -41} | set(range(-30, 211, 15)))
    cuts.append(cuts[0] + 360)
    grid = [[b.bm.verts.new(on(a, r, z)) for a in cuts[:-1]] for r, z in WALL]
    n = len(cuts) - 1
    for k in range(2):
        for i in range(n):
            j = (i + 1) % n
            door = next((d for d in DOORS if k == 0 and (cuts[i], cuts[i + 1]) == d), None)
            corners = (grid[k][i], grid[k][j], grid[k + 1][j], grid[k + 1][i])
            if door:
                # A doorway: walls, floor and lintel run into the dark.
                deep = [b.bm.verts.new(np.array(on((door[0] + door[1]) / 2 + s * 4.5, 0.86, z))) for s, z in ((-1, 0.012), (1, 0.012), (1, 0.40), (-1, 0.40))]
                for q in range(4):
                    b.face((corners[q], corners[(q + 1) % 4], deep[(q + 1) % 4], deep[q]), "dark")
                    b._seam(corners[q], deep[q])
                b.face(deep, "dark")
                for q in range(4):
                    b._seam(corners[q], corners[(q + 1) % 4])
            else:
                b.face(corners, "cone")
            if i % 6 == 0:
                b._seam(grid[k][i], grid[k + 1][i])
    top = WALL[-1]
    b.lathe((*C, 0), [(top[0], top[1], "step"), (1.11, 0.82, "step"), (1.10, 0.86, "step"), (1.02, 0.875, "dark"), (1.01, 0.90, "step"), (1.00, 0.985, "step"), (0.915, 1.00, "dark"),
                      (0.905, 1.025, "step"), (0.89, 1.11, "step"), (0.81, 1.125, "dark"), (0.80, 1.15, "step"), (0.77, 1.24, "step"), (0.70, 1.25, "dark"), (0.60, 1.25, "dark"), (0.58, 1.02, "dark"),
                      (0, 1.00, "dark")], 28)
    # Ring in the owner's colour round the neck.
    b.bone = "ring"
    sectors = [(-35, 285)] if damaged else [(0, 360)]
    for a0, a1 in sectors:
        count = 28 if not damaged else 25
        prof = [(0.60, 1.235), (0.745, 1.235), (0.775, 1.27), (0.765, 1.345), (0.72, 1.375), (0.60, 1.355)]
        rows = [[b.bm.verts.new(on(a0 + (a1 - a0) * i / count, r, z)) for r, z in prof] for i in range(count + (1 if damaged else 0))]
        for i in range(count):
            lo, hi = rows[i], rows[(i + 1) % len(rows)]
            for k in range(1, 5):
                b.face((lo[k], hi[k], hi[k + 1], lo[k + 1]), "team")
            b.face((lo[5], hi[5], hi[0], lo[0]), "team")
            if i % 7 == 0:
                for k in range(5):
                    b._seam(lo[k], lo[k + 1])
        if damaged:
            b.face(rows[0], "torn")
            b.face(rows[-1][::-1], "torn")
    # Door frames with a pair of lamps each.
    b.bone = "ramp"
    for d0, d1 in DOORS:
        for a in (d0 - 1.5, d1 + 1.5):
            bar(b, on(a, WALL[0][0] + 0.015, 0), on(a, WALL[1][0] + 0.02, 0.47), 0.085, 0.09, "frame")
        bar(b, on(d0 - 2, WALL[1][0] + 0.02, 0.45), on(d1 + 2, WALL[1][0] + 0.02, 0.45), 0.10, 0.09, "frame")
        inner = d1 if d0 < -90 else d0
        for k in (0, 1):
            a = inner + (1 if d0 < -90 else -1) * (-1.0 - 5.5 * k)
            with b.at(loc=on(a, wall_r(0.60) + 0.0, 0.60), rot=(0, 90 - 26, a)):
                b.lathe((0, 0, 0), [(0.048, -0.03, "frame"), (0.045, 0.035, "frame"), (0.032, 0.037, "lamp"), (0, 0.045, "lamp")], 8)
    ramp_block(b)


def ramp_block(b):
    """The buttress in the middle of the front, with the emblem on its shield."""
    y0 = C[1]
    lo = [(-0.36, y0 - 1.74, 0), (0.36, y0 - 1.74, 0), (0.30, y0 - 1.20, 0), (-0.30, y0 - 1.20, 0)]
    mid = [(-0.29, y0 - 1.47, 0.30), (0.29, y0 - 1.47, 0.30), (0.27, y0 - 1.0, 0.30), (-0.27, y0 - 1.0, 0.30)]
    top = [(-0.27, y0 - 1.17, 0.84), (0.27, y0 - 1.17, 0.84), (0.25, y0 - 0.95, 0.88), (-0.25, y0 - 0.95, 0.88)]
    b.loft([lo, mid, top], "ramp", floor=False)
    # Shield: the hexagon of the emblem in a dark frame, tilted with the ramp.
    b.bone = "shield"
    base, up = np.array((0, y0 - 1.475, 0.33)), unit((0, 0.30, 0.54))
    n = unit(np.cross((1, 0, 0), up))

    def ring(k, d):
        return [tuple(base + np.array(((x - 50) / 100 * SIGN * k, 0, 0)) + up * SIGN * (0.419 + (50 - y) / 100 * k) + n * d) for x, y in NOD_FRAME[::-1]]

    b.loft([ring(1.09, -0.05), ring(1.09, 0.040), ring(1.0, 0.055)], "frame", top="shield", floor=False)


def skirt_r(az, z):
    """Outer face of the skirt; its two ends are drawn out to points."""
    near = max(0.0, 1 - min(az - WINGS[0], WINGS[1] - az) / 45.0)
    return mix(1.88 + 0.24 * near ** 1.5, 1.14, min(1.0, z / 0.93) ** 0.90)


def skirt(b, damaged):
    b.bone = "skirt"
    levels = (0.0, 0.055, 0.30, 0.62, 0.93)
    angles = np.linspace(*WINGS, 27)
    rows = []
    for a in angles:
        outer = [b.bm.verts.new(on(a, skirt_r(a, z), z)) for z in levels]
        lip = [b.bm.verts.new(on(a, 1.065, 0.955)), b.bm.verts.new(on(a, 1.03, 0.93))]
        rows.append(outer + lip)
    parts = ["edge", "skirt", "skirt", "skirt", "edge", "edge"]
    for i, (p, q) in enumerate(zip(rows, rows[1:])):
        for k, part in enumerate(parts):
            b.face((p[k], q[k], q[k + 1], p[k + 1]), part)
        b._seam(p[1], q[1])
        b._seam(p[4], q[4])
        if i % 4 == 0:
            for k in range(6):
                b._seam(p[k], p[k + 1])
    # The ends: thick, with a sunken dark panel between two frames.
    for k, end in ((0, rows[0]), (1, rows[-1])):
        a = angles[0] if k == 0 else angles[-1]
        foot = b.bm.verts.new(on(a, 1.38, 0.0))
        ring = [foot] + end
        b.face(ring if k == 0 else ring[::-1], "edge")
        for u, v in zip(ring, ring[1:] + ring[:1]):
            b._seam(u, v)
        s = -1 if k == 0 else 1
        c = [on(a + s * 0.3, 1.46, 0.07), on(a + s * 0.3, skirt_r(a, 0.07) - 0.13, 0.07), on(a + s * 0.3, skirt_r(a, 0.70) - 0.05, 0.70), on(a + s * 0.3, 1.16, 0.70)]
        panel(b, c if k == 0 else c[::-1], 0.025, "skirt", 0.03)


def antenna(b, name, az, r, z, high, bent):
    b.bone = name
    x, y, _ = on(az, r, 0)
    b.lathe((x, y, 0), [(0.085, z - 0.12, "mast"), (0.085, z + 0.14, "mast"), (0.055, z + 0.19, "mast"), (0.034, z + 0.20, "mast"), (0.030, z + 0.42, "mast"), (0, z + 0.42, "mast")], 10)
    if bent:
        b.tube([(x, y, z + 0.40), (x + 0.01, y, z + 0.52), (x + 0.015, y - 0.005, z + 0.56)], 0.022, 6, "torn", cap=True)
        return
    b.tube([(x, y, z + 0.40), (x, y, z + high - 0.18), (x, y, z + high)], [0.022, 0.016, 0.009], 6, "mast", cap=True)
    b.lathe((x, y, 0), [(0.016, z + high * 0.62, "steel"), (0.046, z + high * 0.63, "steel"), (0.046, z + high * 0.75, "steel"), (0.014, z + high * 0.76, "steel")], 8)
    b.beam((x, y, z + high * 0.70), (x + 0.12, y + 0.06, z + high * 0.74), 0.02, 0.02, "mast")


def shape(b, variant):
    damaged = variant.endswith("damaged")
    if variant.startswith("dish"):
        turntable(b, damaged)
        return
    cone(b, damaged)
    skirt(b, damaged)
    antenna(b, "mast_left", -131, 1.36, 0.42, 1.25, damaged)
    antenna(b, "mast_right", 50, 1.26, 0.74, 1.10, False)
    if damaged:
        b.bone = "skirt"
        wound(b, SKIRT_HOLE, 0.36, 0.20, ("skirt", "edge"), seed=9, away=(-0.75, 0.25, -0.55), squash=(1.0, 1.25, 0.95), cuts=3)
        b.beam((1.60, -0.49, 0.02), (1.18, -0.33, 0.62), 0.05, 0.06, "steel")
        b.beam((1.60, -0.20, 0.12), (1.26, -0.68, 0.42), 0.04, 0.05, "steel")
        b.bone = "cone"
        wound(b, on(-78, 0.95, 1.05), 0.24, 0.14, ("step", "dark"), seed=12, away=(-0.1, 0.8, -0.5), squash=(1.3, 1.0, 1.0), cuts=2)
        rubble(b, ((1.72, -0.98, 0.15, "skirt"), (1.86, -0.60, 0.09, "skirt"), (0.62, -1.80, 0.13, "team"), (0.50, -1.62, 0.09, "step"), (-0.62, -1.76, 0.14, "team"),
                   (-1.05, -1.72, 0.09, "mast"), (1.50, -1.45, 0.10, "gold")))


# ---- what turns ----------------------------------------------------------------------------------------------

def frame():
    """Axes of the dish: right, up and forward."""
    right = np.array((1.0, 0, 0))
    return right, np.cross(AXIS, right), AXIS


def bite(az, r):
    """Whether this piece of the damaged dish is gone. az from the dish's right, seen from the front."""
    a = az % 360
    if 158 < a < 232:
        return r > 0.30 + 0.10 * math.sin(a * 0.31)
    if 318 < a < 344:
        return r > 0.62
    return 84 < a < 96 and r > 0.80


def dish(b, damaged):
    right, up, ahead = frame()
    radii = (0.13, 0.33, 0.55, 0.76, DISH_R)
    segs = 36

    def point(i, r, back):
        a = math.tau * i / segs
        depth = DISH_D * (r / DISH_R) ** 2 - (0.028 if back else 0.0)
        return VERTEX + (right * math.cos(a) + up * math.sin(a)) * (r - (0.006 if back else 0)) + ahead * depth

    gone = lambda i, k: damaged and bite(360 * (i + 0.5) / segs, (radii[k] + radii[k + 1]) / 2)
    rough = np.random.default_rng(5).normal(0, 0.035, (segs, len(radii), 3)) if damaged else None
    hull = [[[None] * len(radii) for _ in range(segs)] for _ in range(2)]
    for s in (0, 1):
        for i in range(segs):
            for k, r in enumerate(radii):
                q = point(i, r, s)
                if damaged:
                    around_ = {gone(i - 1, m) for m in (k - 1, k) if 0 <= m < 4} | {gone(i, m) for m in (k - 1, k) if 0 <= m < 4}
                    if len(around_) > 1:
                        q = q + rough[i][k]
                hull[s][i][k] = b.bm.verts.new(q)
    face, back = hull
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(4):
            if gone(i, k):
                continue
            b.face((face[i][k], face[i][k + 1], face[j][k + 1], face[j][k]), "mesh")
            b.face((back[i][k], back[j][k], back[j][k + 1], back[i][k + 1]), "back")
            if k == 3 or gone(i, k + 1):
                b.face((face[j][k + 1], face[i][k + 1], back[i][k + 1], back[j][k + 1]), "rim" if k == 3 else "torn")
                b._seam(face[i][k + 1], face[j][k + 1])
                b._seam(back[i][k + 1], back[j][k + 1])
            if k and gone(i, k - 1):
                b.face((face[i][k], face[j][k], back[j][k], back[i][k]), "torn")
                b._seam(face[i][k], face[j][k])
                b._seam(back[i][k], back[j][k])
            if gone(j, k):
                b.face((face[j][k], face[j][k + 1], back[j][k + 1], back[j][k]), "torn")
                b._seam(face[j][k], face[j][k + 1])
                b._seam(back[j][k], back[j][k + 1])
            if gone(i - 1, k):
                b.face((face[i][k + 1], face[i][k], back[i][k], back[i][k + 1]), "torn")
                b._seam(face[i][k], face[i][k + 1])
                b._seam(back[i][k], back[i][k + 1])
    for k in range(4):
        b._seam(face[0][k], face[0][k + 1])
        b._seam(back[0][k], back[0][k + 1])
    # Bright tube round the edge.
    a = [i for i in range(segs + 1)]
    runs, run = [], []
    for i in a:
        if not gone(i % segs, 3) and i < segs:
            run += [i] if run else [i]
        elif run:
            runs.append(run + [i])
            run = []
    for run in runs:
        closed = len(run) > segs
        b.tube([point(i, DISH_R, 0) - ahead * 0.012 for i in run], 0.024, 6, "rim", cap=not closed)
    # Ribs behind, hub and feed.
    for i in range(0, segs, 4):
        k = 4 if not gone(i, 3) and not gone(i - 1, 3) else 2 if not gone(i, 1) else 0
        if k:
            bar(b, point(i, radii[0], 1) - ahead * 0.015, point(i, radii[k] * 0.97, 1) - ahead * 0.012, 0.035, 0.045, "back")
    q = VERTEX
    side = (1, 0, 0)
    limb(b, q - ahead * 0.24, q + ahead * 0.05, [(0, 0.10, 0.10, "neck"), (0.35, 0.10, 0.10, "neck"), (0.40, 0.21, 0.21, "steel"), (0.75, 0.24, 0.24, "steel"), (0.80, 0.17, 0.17, "neck"), (1, 0.16, 0.16, "neck")], side, 14, 2.0)
    limb(b, q + ahead * 0.03, q + ahead * 1.02, [(0, 0.125, 0.125, "neck"), (0.16, 0.105, 0.105, "neck"), (0.40, 0.070, 0.070, "steel"), (0.42, 0.040, 0.040, "neck"), (0.70, 0.032, 0.032, "neck"),
                                                 (0.70, 0.062, 0.062, "neck"), (0.82, 0.062, 0.062, "neck"), (0.82, 0.026, 0.026, "steel"), (1, 0.018, 0.018, "steel")], side, 10, 2.0)


def small_dish(b, az, z):
    a = math.radians(az)
    out = np.array((math.cos(a), math.sin(a), 0.28))
    out = unit(out)
    p = np.array(on(az, 0.50, z))
    side = (-math.sin(a), math.cos(a), 0)
    limb(b, p - out * 0.16, p + out * 0.10, [(0, 0.035, 0.035, "steel"), (0.55, 0.035, 0.035, "steel"), (0.6, 0.06, 0.06, "back"), (1, 0.165, 0.165, "rim"), (1.02, 0.150, 0.150, "gold"), (0.86, 0.04, 0.04, "steel"),
                                             (1.25, 0.018, 0.018, "steel")], side, 14, 2.0)


def turntable(b, damaged):
    """Slanted neck like a cut-off cylinder, with two small dishes; it turns with the big one."""
    b.bone = "turn"
    rows = [(0.53, 0.0, 1.06, 0.0), (0.53, 0.0, 1.25, 0.0), (0.50, 0.03, 1.33, 0.06), (0.405, 0.12, 1.64, 0.26), (0.33, 0.17, 1.86, 0.20), (0.24, 0.185, 1.97, 0.08)]
    rings = []
    for r, dy, z, slant in rows:
        rings.append([(C[0] + r * math.cos(q), C[1] + dy + r * math.sin(q), z + slant * math.sin(q)) for q in (math.tau * i / 20 + math.radians(135) for i in range(20))])
    b.loft(rings, ["neck"] * 5, floor=False)
    # Yoke that carries the dish.
    for s in (-1, 1):
        b.slab([(0.10, 1.78), (0.42, 1.78), (0.40, 2.02), (0.27, 2.24), (0.15, 2.24), (0.09, 2.05)], "x", s * 0.17 - 0.035, s * 0.17 + 0.035, "steel")
    with b.at(loc=(0, 0.21, 2.13), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0, -0.24, "neck"), (0.085, -0.24, "neck"), (0.085, 0.24, "neck"), (0, 0.24, "neck")], 12)
    small_dish(b, -42, 1.42)
    small_dish(b, 62, 1.46)
    b.box((0.0, C[1] + 0.64, 1.42), (0.30, 0.20, 0.28), "steel", taper=0.03)
    dish(b, damaged)


def spin(t):
    return {"turn": ((0, 0, 0), (0, 0, 360 * t))}


# 24 frames at 900 / 220 and 900 / 180 ticks.
LOOPS = {"dish": ({"turn": (None, (*C, 1.2))}, {"spin": (6.55, spin)}),
         "dish_damaged": ({"turn": (None, (*C, 1.2))}, {"spin": (8.0, spin)})}


def buildup():
    """Ring and cone rise first, the skirt slides out from under the cone, then shield and antennas."""
    up = rise(1.36, 1, 9)
    table = {"cone": Bone((*C, 0), up), "ring": Bone((*C, 0), up), "ramp": Bone((0, -1.2, 0), up)}

    def spread(f):
        s = mix(0.60, 1, ramp(f, 8.5, 13))
        return (0, 0, -30.0 if f < 8 else -0.62 * (1 - ramp(f, 8, 12))), 0, (s, s, 1)

    table["skirt"] = Bone((*C, 0), spread)
    table["shield"] = Bone((0, -1.2, 0.5), lambda f: ((0, 0.16 * (1 - ramp(f, 11, 13)), -30.0 if f < 11 else 0), 0, (1, 1, 1)))
    table["mast_left"] = Bone((*on(-131, 1.36, 0)[:2], 0), late(1.75, 13, 18))
    table["mast_right"] = Bone((*on(50, 1.26, 0)[:2], 0), late(1.90, 14, 19))
    return 20, table


# ---- paint ---------------------------------------------------------------------------------------------------

def paint(t, variant):
    from paint_lib import around, fractures, line, metal, mix, nod_emblem, noise, rgb, stamp, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ang, rad, streak = around(p, *C)

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    def slate(sel, colour, grime=1.0):
        """Dark grey plate with soft runs and dirt at the foot."""
        q = p[sel]
        fine, runs = noise(q, 26, 3, 2), noise(streak[sel], (8, 8, 8), 4, 3)
        c = mix(colour * 0.80, colour * 1.20, noise(q, 1.9, 5, 1))
        c = mix(c, colour * 0.62, 0.55 * step(0.54, 0.74, runs))
        c = mix(c, rgb(104, 90, 56), 0.38 * grime * step(0.52, 0.74, noise(q, (3.4, 3.4, 1.6), 4, 4)))
        c = mix(c, rgb(128, 92, 50), 0.60 * grime * step(0.26, 0.0, q[:, 2] + 0.30 * (noise(q, 5, 4, 6) - 0.5)))
        c = mix(c, colour * 0.45, 0.5 * step(0.55, 0.15, t.ao[sel]))
        c = mix(c, np.minimum(colour * 1.8, 1), 0.5 * t.edge[sel] * step(0.38, 0.6, fine))
        t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
        t.rough[sel] = 0.62 + 0.25 * (runs - 0.5)
        t.metal[sel] = 0.3
        t.h[sel] += 0.0015 * fine

    slate(t["cone"], rgb(142, 142, 145))
    slate(t["step"], rgb(152, 152, 155), 0.6)
    slate(t["skirt"], rgb(118, 118, 122))
    slate(t["edge"], rgb(90, 90, 95), 0.8)
    slate(t["ramp"], rgb(156, 156, 158))
    slate(t["frame"], rgb(82, 82, 88), 0.5)
    slate(t["neck"], rgb(84, 84, 89), 0.2)
    s = t["skirt"] & (n[:, 2] > 0.2)
    groove(s, line(ang[s] - 0.0, 28, 0.55) * (z[s] < 0.9), 0.45, 0.005)
    s = t["ramp"] & (n[:, 1] < -0.3)
    groove(s, step(0.014, 0.007, np.abs(z[s] - 0.17)), 0.5, 0.005)
    metal(t, t["dark"], rgb(18, 18, 21), 0.2, 0.85, 0.1)
    metal(t, t["steel"], rgb(150, 150, 160), 0.9, 0.42, 0.6)
    metal(t, t["mast"], rgb(150, 148, 136), 0.8, 0.5, 0.45)
    s = t["neck"] & (z < 1.9) & (rad > 0.2)
    groove(s, line(ang[s], 30, 1.6) * step(1.30, 1.40, z[s]) * step(1.86, 1.80, z[s]), 0.5)
    team_paint(t, t["team"], 0.86, 0.70)
    s = t["team"]
    groove(s, line(ang[s] + 15, 30, 1.2), 0.45)
    # Shield with the emblem.
    s = t["shield"]
    team_paint(t, s, 0.84, 0.74)
    sign = stamp(nod_emblem(1024), x[s] / SIGN + 0.5, (z[s] - 0.574) / (SIGN * 0.874) + 0.5)
    t.col[s] = mix(t.col[s], rgb(20, 20, 23), 0.92 * sign)
    t.team[s] *= 1 - sign
    t.h[s] -= 0.004 * sign
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(245, 236, 205), rgb(255, 226, 170), 0.3
    s = t["gold"]
    metal(t, s, rgb(205, 188, 140), 0.6, 0.35, 0.6)
    if variant.startswith("dish"):
        right, up, ahead = frame()
        d = p - VERTEX.astype(np.float32)
        u, v = d @ right.astype(np.float32), d @ up.astype(np.float32)
        r, a = np.hypot(u, v), np.degrees(np.arctan2(v, u))
        s = t["mesh"]
        # Gilded slats: cream and white with a few warm and a few open, dark ones; two rings hold them.
        cell = np.floor(a[s] / 5).astype(np.float32)
        band = (r[s] > 0.56).astype(np.float32)
        tone = noise(np.stack([cell * 3.1, band * 7.7, 0 * cell], 1), 1.0, 1, 8)
        c = mix(rgb(196, 176, 128), rgb(250, 246, 232), step(0.18, 0.55, tone))
        c = mix(c, rgb(222, 172, 122), 0.45 * step(0.66, 0.80, noise(np.stack([cell * 1.7, band * 3.3, 0 * cell + 4], 1), 1.0, 1, 9)))
        gap = step(0.80, 0.84, noise(np.stack([cell * 5.3, band * 9.1, 0 * cell + 9], 1), 1.0, 1, 10))
        slat = line(a[s], 5.0, 0.9)
        fine = line(a[s], 1.25, 0.35) * step(0.45, 0.6, r[s])
        hoops = np.maximum(step(0.020, 0.011, np.abs(r[s] - 0.56)), step(0.016, 0.009, np.abs(r[s] - 0.76)))
        c = c * (1 - 0.55 * slat - 0.25 * fine * (1 - slat))[:, None]
        c = mix(c, rgb(38, 36, 36), 0.88 * gap * (1 - hoops) * (r[s] > 0.36))
        c = mix(c, rgb(120, 112, 96), 0.55 * hoops)
        c = mix(c, rgb(60, 58, 58), 0.75 * step(0.30, 0.20, r[s]))
        t.col[s] = c * (0.90 + 0.18 * noise(p[s], 9, 3, 11))[:, None]
        t.rough[s], t.metal[s] = 0.40, 0.25
        t.h[s] -= 0.004 * slat + 0.004 * gap
        s = t["back"]
        metal(t, s, rgb(150, 150, 156), 0.6, 0.5, 0.45)
        groove(s, line(a[s], 10, 1.2) * (r[s] < 0.93), 0.45)
        metal(t, t["rim"], rgb(232, 230, 222), 0.3, 0.4, 0.3)
    else:
        metal(t, t["rim"], rgb(232, 230, 222), 0.3, 0.4, 0.3)
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.9, 0.9, 1.1) + (0, 0, 0.2)) * t["cone step skirt ramp team frame"] * step(0.50, 0.58, noise(p, 1.3, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.007 * crack
        for centre, r in ((SKIRT_HOLE, 0.75), (on(-78, 0.95, 1.05), 0.52), (on(-131, 1.36, 0.75), 0.36), (on(-55, 0.7, 1.3), 0.35)):
            soot(t, centre, r)
    if variant == "dish_damaged":
        right, up, ahead = frame()
        for a, r0, size in ((195, 0.42, 0.42), (331, 0.72, 0.26), (90, 0.86, 0.20)):
            soot(t, VERTEX + (right * math.cos(math.radians(a)) + up * math.sin(math.radians(a))) * r0 + ahead * 0.08, size)
