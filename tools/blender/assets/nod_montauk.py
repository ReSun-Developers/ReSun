"""Montauk, 1x3 cells: Nod's command vehicle, parked. The head is one huge open mouth and points to -Y, one armoured car
on road wheels follows.

After Westwood's two renders (high arched hood with its beak, two long lower jaws with red edges and a lamp on the tip,
heavy hoops, feathers of steel and red along the sides, spines on the back, big wheels with bright hubs) and the sprite
NAMNTK (size, places, team colour). The original has no buildup."""
import math

import numpy as np

from buildup_poses import mix
from gdi_construction_yard import solid
from nod_hand_of_nod import rubble, soot, strip, torn, unit, wound
from nod_pyramid import grimy

NAME = "nod_montauk"
FOLDER, ART = "structures/nod", "structures/nod/nod_montauk_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["head", "car", "plate", "throat", "team", "blade", "keel", "steel", "dark", "track", "wheel", "glass", "lamp", "headlight", "red", "torn", "beam"]
BEVEL = 0.014

SHIFT = -0.30  # the jaws reach over the front edge of the footprint, as on the sprite
AXIS = 0.74  # height of the middle of the head
BACK = -0.72  # where the hood ends
# -y, half width, height above AXIS, depth below it
HOOD = [(0.72, 0.90, 0.88, 0.56), (0.95, 0.97, 0.96, 0.62), (1.40, 0.97, 0.88, 0.64), (1.90, 0.93, 0.69, 0.62), (2.35, 0.79, 0.47, 0.54), (2.70, 0.52, 0.25, 0.44), (2.98, 0.13, -0.05, 0.30)]
SECTION = [(0.64, 0.40), (0.80, 0.60), (0.86, 0.92), (0.82, 1.25), (0.65, 1.52), (0.28, 1.63)]  # half of the car, x and z
FINS = [-0.20 + 0.37 * i for i in range(7)]
FEATHERS = [-0.26 + 0.328 * i for i in range(7)]
WHEELS = [-0.34 + 0.372 * i for i in range(8)]
RIBS = (-0.36, 0.16, 0.68, 1.20, 1.70, 2.20)
# -y, inner and outer x, lower and upper edge of a lower jaw
JAW = [(0.86, 0.64, 0.92, 0.15, 0.64), (1.22, 0.67, 0.95, 0.14, 0.67), (1.58, 0.65, 0.94, 0.12, 0.61), (1.94, 0.58, 0.88, 0.10, 0.50), (2.26, 0.49, 0.78, 0.11, 0.39), (2.54, 0.42, 0.64, 0.14, 0.30), (2.74, 0.38, 0.49, 0.18, 0.25)]


def hood(u, phi):
    """Skin of the head: u from the collar (0) to the edge of the mouth (1), phi in degrees from the top."""
    a = abs(phi)
    y = mix(BACK, np.interp(a, (0, 12, 30, 55, 80, 100, 122), (-2.98, -2.86, -2.52, -1.92, -1.42, -1.19, -1.12)), u)
    w, up, low = (float(np.interp(-y, [h[0] for h in HOOD], [h[k] for h in HOOD])) for k in (1, 2, 3))
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    k = (abs(c) ** 2.5 + abs(s) ** 2.5) ** (-1 / 2.5)
    lift = 0.05 * math.exp(-((a / 9) ** 2)) * min(1.0, u * 3)  # a soft keel over the forehead, down to the beak
    return np.array((w * k * s, y, AXIS + k * c * (up if c > 0 else low) + lift))


def normal(u, phi):
    p = hood(u, phi)
    n = unit(np.cross(hood(u, phi + 1.5) - hood(u, phi - 1.5), hood(min(1, u + 0.02), phi) - hood(max(0, u - 0.02), phi)))
    return n if np.dot(n, p - np.array((0, -1.0, AXIS))) > 0 else -n


def lay(b, spots, width, part, height, sink=0.03):
    strip(b, [hood(*q) for q in spots], [normal(*q) for q in spots], width, height, part, sink=sink, inset=0.3)


def cover(b):
    """The hood: outer skin, dark lining and the thickness of the plate at the edge of the mouth."""
    phis = [-122, -108, -92, -76, -60, -45, -31, -18, -8, 0, 8, 18, 31, 45, 60, 76, 92, 108, 122]
    us = (0.0, 0.10, 0.25, 0.42, 0.58, 0.74, 0.88, 1.0)
    skin = [[b.bm.verts.new(hood(u, a)) for a in phis] for u in us]
    lining = [[b.bm.verts.new(hood(u, a) - normal(u, a) * 0.075) for a in phis] for u in us]
    out = normal(0.5, 40)
    probe = np.cross(hood(0.5, 40) - hood(0.4, 40), hood(0.5, 45) - hood(0.5, 40))
    first = np.dot(probe, out) > 0

    def quad(p, q, r, s, part, keep):
        b.face((p, q, r, s) if keep else (s, r, q, p), part)

    for i in range(len(us) - 1):
        for j in range(len(phis) - 1):
            for g, part, keep in ((skin, "head", first), (lining, "throat", not first)):
                quad(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1], part, keep)
    m, k = len(us) - 1, len(phis) - 1
    border = [(m, j) for j in range(k + 1)]
    sides = [(i, 0) for i in range(m + 1)], [(i, k) for i in range(m, -1, -1)]
    for line in (border, *sides, [(0, j) for j in range(k, -1, -1)]):
        for (i, j), (i2, j2) in zip(line, line[1:]):
            quad(skin[i][j], lining[i][j], lining[i2][j2], skin[i2][j2], "dark", first)
            b._seam(skin[i][j], skin[i2][j2])
            b._seam(lining[i][j], lining[i2][j2])


def inward(phi, d, end=0):
    """u of the place d metres in front of the collar (end=0) or behind the edge of the mouth (end=1)."""
    share = d / float(np.linalg.norm(hood(1, phi) - hood(0, phi)))
    return 1 - share if end else share


def head(b, damaged):
    cover(b)
    # Collar plate that overlaps the hood, and the edge of the mouth in the owner's colour towards the beak.
    for line in (np.linspace(-120, -4, 9), np.linspace(50, 120, 6)) if damaged else (np.linspace(-120, 120, 19),):
        lay(b, [(inward(a, 0.105), a) for a in line], 0.22, "plate", 0.075, 0.05)
    for s in (-1, 1):
        lay(b, [(inward(a, 0.5 * w + 0.012, 1), s * a) for a, w in ((3, 0.05), (12, 0.10), (22, 0.12), (34, 0.11), (48, 0.09), (62, 0.05))], [0.06, 0.12, 0.14, 0.13, 0.10, 0.05], "team", 0.05)
        # One long dark slit on either side of the forehead, under a thin brow, and a short one further back.
        lay(b, [(u, s * a) for u, a in ((0.50, 37), (0.62, 38), (0.76, 40), (0.90, 44))], [0.05, 0.10, 0.10, 0.05], "glass", 0.012, 0.02)
        lay(b, [(u, s * a) for u, a in ((0.48, 32), (0.62, 33), (0.76, 35), (0.92, 39))], 0.035, "plate", 0.030)
        lay(b, [(u, s * a) for u, a in ((0.24, 47), (0.34, 48), (0.44, 50))], [0.05, 0.08, 0.05], "glass", 0.012, 0.02)
        # Cheek plate over the hinge of the jaw.
        lay(b, [(u, s * 88) for u in (0.18, 0.40, 0.66)], [0.24, 0.36, 0.20], "plate", 0.050, 0.05)
        with b.at(loc=hood(0.36, s * 88) + normal(0.36, s * 88) * 0.045, rot=(0, 90 * s, 0)):
            b.lathe((0, 0, 0), [(0.11, 0.0, "steel"), (0.10, 0.035, "steel"), (0.055, 0.045, "dark"), (0, 0.045, "dark")], 10)
    # The keel is bare metal and ends in a lamp at the beak.
    lay(b, [(u, 0) for u in np.linspace(0.20, 0.985, 9)], [0.10, 0.12, 0.13, 0.13, 0.12, 0.11, 0.10, 0.08, 0.05], "keel", 0.05)
    b.lathe(tuple(hood(1.0, 0) + (0, -0.01, -0.02)), [(0, -0.070, "headlight"), (0.055, -0.045, "headlight"), (0.070, 0.0, "headlight"), (0.050, 0.045, "headlight"), (0, 0.065, "headlight")], 8)
    # Throat: a dark wall with a glowing hatch.
    b.box((0, -0.86, AXIS), (1.66, 0.10, 1.30), "throat", floor=True)
    b.box((0, -0.93, AXIS - 0.10), (0.56, 0.05, 0.62), "dark", floor=True)
    b.box((0, -0.965, AXIS - 0.10), (0.07, 0.03, 0.48), "red", floor=True)
    # Floor of the head, on which the jaws hang.
    with solid(b):
        b.loft([[(-w, y, z0), (w, y, z0), (w + 0.05, y, z1), (-w - 0.05, y, z1)] for y, w, z0, z1 in ((-1.50, 0.52, 0.17, 0.25), (-1.40, 0.62, 0.12, 0.30), (-0.80, 0.62, 0.12, 0.34), (-0.70, 0.55, 0.16, 0.30))], "dark")
    for s in (-1, 1):
        jaw(b, s)


def jaw(b, s):
    """Lower jaw: a horn; its upper edge is a blade in the owner's colour, on its tip sits a lamp."""
    with solid(b):
        b.loft([[(s * inner, -y, mix(lo, hi, 0.55)), (s * mix(inner, outer, 0.25), -y, lo), (s * mix(inner, outer, 0.80), -y, lo + (hi - lo) * 0.10), (s * outer, -y, mix(lo, hi, 0.50)),
                 (s * mix(inner, outer, 0.88), -y, hi), (s * mix(inner, outer, 0.45), -y, hi)] for y, inner, outer, lo, hi in JAW], "head")
    # The red edge rises suddenly in the middle of the jaw and runs out to the tip.
    line = [(-y, mix(inner, outer, 0.52), hi, outer - inner) for y, inner, outer, lo, hi in JAW[3:]]
    with solid(b):
        b.loft([[(s * (x - w * 0.40), y, z - 0.10), (s * (x + w * 0.44), y, z - 0.10), (s * (x + w * 0.40), y, z + 0.02), (s * (x + w * 0.02), y, z + h), (s * (x - w * 0.36), y, z + h * 0.45)]
                for (y, x, z, w), h in zip(line, (0.17, 0.135, 0.075, 0.02))], "team")
        y, x, z, w = line[0]
        b.loft([[(s * (x - w * 0.46), y + d, z - 0.12), (s * (x + w * 0.52), y + d, z - 0.12), (s * (x + w * 0.46), y + d, z + 0.04), (s * (x + w * 0.02), y + d, z + 0.20), (s * (x - w * 0.42), y + d, z + 0.10)] for d in (0.0, 0.07)], "steel")
    y, inner, outer, _, _ = JAW[-1]
    b.lathe((s * (inner + outer) / 2, -y - 0.02, 0.235), [(0, -0.075, "headlight"), (0.052, -0.052, "headlight"), (0.075, 0.0, "headlight"), (0.052, 0.052, "headlight"), (0, 0.075, "headlight")], 8)
    # Two hoops where the jaw goes into the head.
    for y0 in (1.05, 1.36, 1.68):
        inner, outer, lo, hi = (float(np.interp(y0, [j[0] for j in JAW], [j[k] for j in JAW])) for k in (1, 2, 3, 4))
        with solid(b):
            b.loft([[(s * (inner + 0.02), -y, lo - 0.02), (s * (outer - 0.05), -y, lo - 0.02), (s * (outer + 0.03), -y, mix(lo, hi, 0.5)), (s * (outer - 0.05), -y, hi - 0.02), (s * (inner + 0.02), -y, hi - 0.02)] for y in (y0 - 0.05, y0 + 0.05)], "steel")


def ring(y, k=1.0, grow=0.0):
    """Section of the car; k draws it together, grow makes it bigger."""
    half = [(x * k + grow * min(1, x * 2), 0.80 + (z - 0.80) * k + grow * (1 if z > 0.8 else 0)) for x, z in SECTION]
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[::-1]]


def flank(y, t):
    """Point on the visible side of the car: t from 0 (skirt) to 1 (roof), and the normal."""
    k = t * (len(SECTION) - 1)
    i = min(int(k), len(SECTION) - 2)
    p, q = SECTION[i], SECTION[i + 1]
    return np.array((mix(p[0], q[0], k - i), y, mix(p[1], q[1], k - i))), unit((q[1] - p[1], 0, p[0] - q[0]))


def car(b, damaged):
    # Dark bellows between head and car.
    with solid(b):
        b.loft([ring(-0.78 + 0.095 * i, 0.88 if i % 2 else 0.76) for i in range(7)], "dark")
    # Plates between heavy hoops, with a dark joint behind every hoop.
    with solid(b):
        rows, parts = [ring(-0.40, 0.80)], []
        for y, y1 in zip(RIBS, RIBS[1:]):
            rows += [ring(y, 0.98, 0.045), ring(y + 0.03, 1.0, 0.065), ring(y + 0.13, 1.0, 0.065), ring(y + 0.15, 1.0, 0.0), ring(y1 - 0.045, 1.0, 0.012), ring(y1 - 0.040, 0.93)]
            parts += ["dark", "plate", "plate", "plate", "car", "dark"]
        rows += [ring(2.20, 0.98, 0.04), ring(2.32, 0.98, 0.05), ring(2.36, 0.96), ring(2.50, 0.84), ring(2.58, 0.60)]
        b.loft(rows, parts + ["dark", "plate", "plate", "car", "car"])
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            fittings(b, damaged and s > 0, s > 0)
    for i, y in enumerate(FINS):
        if not damaged or i not in (1, 5):
            fin(b, y, 0.45 if damaged and i == 3 else 1.0)


def fin(b, y, high=1.0):
    """Shark's fin that leans back, a broad blade in the owner's colour."""
    z, h, g = 1.63, (0.40 - 0.065 * (y + 0.2)) * high, 0.15 * high

    def base(at, k):
        return [(-0.10 * k, y + 0.03, at), (0, y - 0.13 * k, at), (0.10 * k, y + 0.03, at), (0.07, y + 0.225, at), (-0.07, y + 0.225, at)]

    with solid(b):
        b.loft([base(z - 0.05, 1.12), base(z + 0.02, 1.0), [(-0.026, y + 0.06 + g, z + h), (0, y - 0.05 + g, z + h - 0.02), (0.026, y + 0.06 + g, z + h), (0.018, y + 0.17 + g, z + h + 0.03), (-0.018, y + 0.17 + g, z + h + 0.03)]],
               ["steel", "team"])


def feather(b, y, share=1.0):
    """Blade that sweeps back from the side: the upper face in the owner's colour, the lower one bare steel."""
    root, foot = np.array((0.80, y, 1.02)), np.array((0.80, y + 0.02, 0.56))
    far = {"r": (1.00, y - 0.12, 0.70), "t": (1.03, y + 0.58, 1.00), "e": (0.95, y + 0.30, 0.63), "u": (0.93, y + 0.28, 1.09), "m": (1.09, y + 0.28, 0.84)}
    v = {"a": b.bm.verts.new(root), "c": b.bm.verts.new(foot)}
    for k, q in far.items():
        q = np.array(q)
        v[k] = b.bm.verts.new(q if share == 1.0 or k == "r" else mix((root + foot) / 2, q, share))
    with solid(b):
        for keys, part in (("aru", "team"), ("urm", "team"), ("umt", "team"), ("rce", "blade"), ("rem", "blade"), ("met", "blade"), ("acr", "team"), ("aut", "dark"), ("ate", "dark"), ("aec", "dark")):
            b.face([v[k] for k in keys], part)
    for p, q in ("rm", "mt", "au", "ut", "ce", "et", "ac", "ar", "rc"):
        b._seam(v[p], v[q])


def panel(b, y0, y1, t0, t1, part, high, inset=0.02):
    """Raised plate on the side of the car."""
    c = [flank(y, t) for y, t in ((y0, t0), (y1, t0), (y1, t1), (y0, t1))]
    n = unit(c[0][1] + c[2][1])
    lo, hi = [p - n * 0.03 for p, _ in c], [p + n * high for p, _ in c]
    mid = sum(hi) / 4
    with solid(b):
        b.loft([[tuple(p) for p in lo], [tuple(p) for p in hi], [tuple(p + unit(mid - p) * inset + n * inset * 0.7) for p in hi]], part, floor=False)
    return mid, n


def fittings(b, damaged, near):
    """Everything on one side of the car (built at +X). The far side is never seen and gets plain wheels."""
    with solid(b):
        b.loft([[(0.55, y, 0.41), (1.05, y, 0.43), (1.05, y, 0.49), (0.70, y, 0.56)] for y in (-0.51, 2.31)], "plate")
    for i, y in enumerate(FEATHERS):
        feather(b, y, 0.42 if damaged and i in (2, 4) else 1.0)
    # Porthole in a square frame, hatches and a vent above the feathers, as on the render.
    mid, n = panel(b, -0.20, 0.22, 0.615, 0.79, "plate", 0.035)
    with b.at(loc=mid + n * 0.012, rot=(0, math.degrees(math.acos(n[2])), 0)):
        b.lathe((0, 0, 0), [(0.115, 0.0, "steel"), (0.115, 0.05, "steel"), (0.085, 0.055, "dark"), (0.075, 0.03, "glass"), (0, 0.045, "glass")], 12)
    if not damaged:
        panel(b, 0.56, 0.98, 0.48, 0.60, "plate", 0.03)
    panel(b, 1.24, 1.66, 0.615, 0.79, "plate", 0.035)
    for k in range(4):
        panel(b, 1.28 + 0.09 * k, 1.33 + 0.09 * k, 0.64, 0.765, "dark", 0.052, 0.004)
    panel(b, 1.92, 2.28, 0.47, 0.60, "plate", 0.03)
    # Chassis and eight broad wheels with bright hubs.
    with solid(b):
        b.loft([[(x, y, z) for y, z in ((-0.46, 0.20), (-0.30, 0.09), (2.20, 0.09), (2.28, 0.20), (2.28, 0.44), (-0.46, 0.44))] for x in (0.30, 0.74)], "track")
    for k, y in enumerate(WHEELS):
        flat = damaged and k in (2, 5)
        with b.at(loc=(0.70, y, 0.186), rot=(0, 90, 0)):
            if near:
                b.lathe((0, 0, 0), [(0.186, 0.0, "track"), (0.186, 0.36, "wheel"), (0.140, 0.385, "dark"), (0.122, 0.33, "dark" if flat else "wheel"), (0.050, 0.36, "wheel"), (0, 0.385, "wheel")], 11)
            else:
                b.lathe((0, 0, 0), [(0.186, 0.0, "track"), (0.186, 0.37, "wheel"), (0, 0.35, "wheel")], 9)
    for y in (-0.47, 2.27):
        b.box((0.97, y, 0.46), (0.17, 0.12, 0.13), "dark", taper=0.012, floor=True)
        b.box((1.06, y, 0.465), (0.02, 0.08, 0.08), "lamp", floor=True)
        b.box((0.97, y + (-0.065 if y < 0 else 0.065), 0.465), (0.09, 0.02, 0.08), "lamp", floor=True)


# Middles of the wounds: over the forehead, in the side, on the back.
HOLE, PORT, REAR = tuple(hood(0.16, 17)), tuple(flank(0.76, 0.70)[0]), tuple(flank(2.22, 0.80)[0])


def shape(b, variant):
    damaged = variant == "damaged"
    with b.at(loc=(0, SHIFT, 0)):
        head(b, damaged)
        car(b, damaged)
        if damaged:
            # The lining of the hood would show its back through the hole.
            import bmesh

            gone = [f for f in b.bm.faces if min(np.linalg.norm(np.array(v.co) - HOLE) for v in f.verts) < (0.70 if all(abs(v.co.y - BACK) < 0.01 for v in f.verts) else 0.42 if f[b.part] == b.ids["throat"] else 0)]
            bmesh.ops.delete(b.bm, geom=gone, context="FACES_ONLY")
            wound(b, HOLE, 0.44, 0.20, ("head",), seed=3, away=(-0.35, 0, -1), squash=(1.1, 1.0, 1.1), cuts=3, facing=True)
            wound(b, PORT, 0.31, 0.18, ("car", "dark", "plate"), seed=6, away=(-0.8, 0, -0.6), cuts=3, facing=True)
            wound(b, REAR, 0.32, 0.18, ("car", "plate", "dark"), seed=8, away=(-0.5, -0.5, -0.6), cuts=3)
            for p, q in (((0.02, -1.24, 1.58), (0.66, -0.80, 1.44)), ((0.74, 0.56, 1.06), (0.56, 1.00, 1.36))):
                b.beam(p, q, 0.045, 0.06, "beam")
            rubble(b, ((1.16, 0.95, 0.15, "team"), (1.14, 0.35, 0.11, "car"), (1.15, 1.60, 0.10, "team"), (1.12, -0.95, 0.14, "head"), (1.08, -1.75, 0.11, "plate"), (1.12, 2.40, 0.12, "car")), seed=6)


# Eight frames at 900 / 350 ticks: the lamps at both ends of the tracks.
CHASE = {"seconds": 1.37, "steps": 8, "row_delay": 0, "energy": 2.4, "warm": (0.8, 0.8, 0.82), "flash": (1.0, 1.0, 1.0), "pale": (0.78, 0.78, 0.80), "flare": (0.6, 0.6, 0.64),
         "deep": (0.3, 0.3, 0.42)}


def lights(b, damaged):
    for y in (SHIFT - 0.47, SHIFT + 2.27):
        b.glow((1.073, y, 0.465), (1, 0, 0), 0.26, 0.26, 0)
    for x in (-0.97, 0.97):
        b.glow((x, SHIFT - 0.55, 0.465), (0, -1, 0), 0.26, 0.26, 0)


# ---- paint ---------------------------------------------------------------------------------------------------

def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    for part, colour in (("head", rgb(47, 45, 43)), ("car", rgb(42, 40, 38))):
        s = t[part]
        grimy(t, s, colour, 0.55, 1.3, 1.6)
        t.rough[s] = 0.34 + 0.18 * noise(p[s], 3, 3, 5)
        t.metal[s] = 0.45
        # Short plates, each with its own shade, as on the render.
        a = np.degrees(np.arctan2(x[s], z[s] - AXIS))
        row = np.floor(a / 11 + 0.5)
        cell = np.floor(y[s] / 0.30 + 0.37 * np.sin(row * 12.9))
        tone = noise(np.stack([row * 3.7, cell * 5.1, 0 * a], 1).astype(np.float32), 1.0, 1, 52)
        t.col[s] *= (0.62 + 0.86 * tone)[:, None]
    s = t["head"]
    rust = step(0.52, 0.66, noise(p[s], 7, 4, 61)) * step(0.95, 0.55, z[s])
    t.col[s] = mix(t.col[s], rgb(96, 62, 38), 0.6 * rust)
    s = t["plate"]
    grimy(t, s, rgb(70, 67, 64), 0.5, 1.6, 1.8)
    t.rough[s], t.metal[s] = 0.42, 0.45
    metal(t, t["keel"], rgb(98, 94, 88), 1.2, 0.48, 0.45)
    metal(t, t["steel"], rgb(118, 114, 108), 1.2, 0.40, 0.6)
    metal(t, t["blade"], rgb(148, 144, 138), 1.2, 0.38, 0.6)
    metal(t, t["dark"], rgb(28, 28, 31), 0.5, 0.65, 0.3)
    metal(t, t["throat"], rgb(26, 25, 28), 0.4, 0.55, 0.4)
    s = t["throat"]
    groove(s, line(y[s], 0.26, 0.03), 0.45, 0.006)
    metal(t, t["track"], rgb(44, 43, 42), 1.0, 0.75, 0.3)
    s = t["track"]
    a = np.degrees(np.arctan2(z[s] - 0.186, (y[s] - SHIFT - WHEELS[0] + 0.186) % 0.372 - 0.186))
    groove(s, line(a, 18, 6) * (x[s] ** 2 > 0.56), 0.55, 0.010)
    metal(t, t["wheel"], rgb(158, 152, 142), 1.2, 0.45, 0.35)
    metal(t, t["beam"], rgb(120, 100, 84), 1.0, 0.6, 0.45)
    s = t["glass"]
    t.col[s], t.rough[s] = rgb(16, 18, 24), 0.12
    team_paint(t, t["team"], 0.70, 0.72)
    s = t["team"]
    t.col[s] *= (0.78 + 0.32 * step(0.25, 0.65, noise(p[s], 6, 4, 56)))[:, None]
    for part, col, glow in (("lamp", rgb(200, 205, 215), rgb(120, 122, 130)), ("headlight", rgb(236, 232, 218), rgb(150, 144, 128)), ("red", rgb(205, 40, 28), rgb(255, 40, 22))):
        s = t[part]
        t.col[s], t.glow[s], t.rough[s] = col, glow, 0.3
    low = t["head car plate track wheel team steel"]
    dust = step(0.30, 0.0, z[low] + 0.2 * (noise(p[low], 5, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(112, 96, 72), 0.45 * dust * (1 - 0.6 * np.clip(t.team[low], 0, 1)))
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (1.0, 0.6, 1.0) + (0, 0, 0.4)) * t["head car plate team"] * step(0.48, 0.56, noise(p, 1.2, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack
        for c, r in ((HOLE, 0.70), (PORT, 0.58), (REAR, 0.55), ((0.0, 1.0, 1.6), 0.35)):
            soot(t, np.array(c) + (0, SHIFT, 0), r)
