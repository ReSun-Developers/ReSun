"""Montauk (NAMNTK), 1x3 cells: Nod's command vehicle, parked. The head is one huge open mouth and looks along -Y, one armoured car on road
wheels follows.

Outline, places and the owner's colour are traced from the sprite: a smooth black hull whose shoulder catches the light, a hood like an
eagle's beak that reaches over the front edge of the footprint, seven spines, a band of feathers along the side. The parts come from Westwood's
two renders: long dark slit in the forehead, lining, jaws with red blades and lamps, hoops at the neck, square porthole and vents, feathers half
steel and half red, big wheels with bright hubs. The original has no buildup."""
import math

import numpy as np

from buildup_poses import mix
from kit import solid

NAME = "nod_montauk"
FOLDER, ART = "structures/nod", "structures/nod/nod_montauk_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["head", "car", "plate", "throat", "team", "blade", "keel", "steel", "dark", "track", "wheel", "hub", "glass", "lamp", "headlight", "red", "torn", "burnt", "core"]
AO_IN_COLOUR = 0.0
BEVEL = 0.012

BACK = -1.36  # where the hood ends
# -y, half width, crest, middle, lower edge
HOOD = [(1.36, 0.84, 1.84, 0.98, 0.24), (1.75, 0.87, 1.80, 1.00, 0.42), (2.15, 0.86, 1.71, 1.02, 0.55), (2.55, 0.79, 1.62, 1.04, 0.66), (2.90, 0.67, 1.53, 1.05, 0.74), (3.20, 0.51, 1.43, 1.05, 0.80), (3.50, 0.28, 1.26, 1.02, 0.84),
        (3.73, 0.07, 0.97, 0.87, 0.77)]
MOUTH = ((0, 3.72), (12, 3.63), (28, 3.43), (46, 3.17), (64, 2.91), (80, 2.66), (96, 2.44), (110, 2.32), (122, 2.28))  # edge of the mouth: degrees from the top, -y
# Half of the car at its front, x and z; towards the rear it gets a little lower and narrower.
SECTION = [(0.64, 0.46), (0.75, 0.66), (0.80, 0.95), (0.81, 1.28), (0.795, 1.47), (0.755, 1.64), (0.68, 1.785), (0.55, 1.875), (0.36, 1.915), (0.10, 1.925)]
FINS = [-1.05 + 0.460 * i for i in range(7)]
FEATHERS = [-1.12 + 0.358 * i for i in range(8)]
WHEELS = [-0.63 + 0.424 * i for i in range(7)]
R = 0.185
LAMPS = (-0.84, 1.91)
# -y, inner and outer x, lowest z at the inner and at the outer side, upper edge
JAW = [(1.42, 0.50, 0.78, 0.16, 0.42, 0.92), (1.85, 0.52, 0.80, 0.12, 0.46, 0.86), (2.20, 0.48, 0.77, 0.09, 0.42, 0.74), (2.50, 0.38, 0.67, 0.07, 0.33, 0.58), (2.78, 0.25, 0.51, 0.09, 0.25, 0.41), (3.00, 0.15, 0.33, 0.12, 0.19, 0.28),
       (3.12, 0.11, 0.21, 0.15, 0.17, 0.22)]
# Holes of the damaged version: skin, middle, radius along x, y, z, a point under the skin, how deep one looks in.
HOLES = {"head": (("head", (-0.22, -1.66, 1.79), (0.36, 0.26, 0.40), (-0.15, -1.75, 0.9), 0.16),), "car": (("car", (0.68, 0.02, 1.70), (0.34, 0.31, 0.30), (0.1, 0.05, 1.0), 0.24), ("car", (0.62, 1.72, 1.44), (0.36, 0.30, 0.36), (0.0, 1.5, 0.9), 0.24))}


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def strip(b, points, normals, widths, height, part, sink=0.03, inset=0.3):
    """Raised bar with sloped sides that follows a surface through the points; widths one per point."""
    points = [np.array(p, float) for p in points]
    rows = []
    for i, p in enumerate(points):
        along = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        n = unit(normals[i])
        side = unit(np.cross(n, along))
        w = (widths[i] if hasattr(widths, "__len__") else widths) / 2
        rows.append([b.bm.verts.new(q) for q in (p - side * w - n * sink, p - side * w * (1 - inset * 0.35) + n * height * 0.6, p - side * w * (1 - inset) + n * height, p + side * w * (1 - inset) + n * height,
                                                 p + side * w * (1 - inset * 0.35) + n * height * 0.6, p + side * w - n * sink)])
    for lo, hi in zip(rows, rows[1:]):
        for k in range(5):
            b.face((lo[k + 1], lo[k], hi[k], hi[k + 1]), part)
    b.face(rows[0], part)
    b.face(rows[-1][::-1], part)
    for end in (rows[0], rows[-1]):
        for k in range(5):
            b._seam(end[k], end[k + 1])


# ---- head ----------------------------------------------------------------------------------------------------

def hood(u, phi):
    """Skin of the head: u from the collar (0) to the edge of the mouth (1), phi in degrees from the top."""
    a = abs(phi)
    y = mix(-BACK, float(np.interp(a, *zip(*MOUTH))), u)
    w, top, middle, low = (float(np.interp(y, [h[0] for h in HOOD], [h[k] for h in HOOD])) for k in (1, 2, 3, 4))
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    k = (abs(c) ** 2.5 + abs(s) ** 2.5) ** (-1 / 2.5)
    lift = 0.045 * math.exp(-((a / 10) ** 2)) * min(1.0, u * 3)  # a soft keel over the forehead, down to the beak
    return np.array((w * k * s, -y, middle + k * c * (top - middle if c > 0 else middle - low) + lift))


def normal(u, phi):
    p = hood(u, phi)
    n = unit(np.cross(hood(u, phi + 1.5) - hood(u, phi - 1.5), hood(min(1, u + 0.02), phi) - hood(max(0, u - 0.02), phi)))
    return n if np.dot(n, p - np.array((0, -1.9, 1.0))) > 0 else -n


def lay(b, spots, width, part, height, sink=0.03):
    strip(b, [hood(*q) for q in spots], [normal(*q) for q in spots], width, height, part, sink=sink)


def inward(phi, d, end=0):
    """u of the place d metres in front of the collar (end=0) or behind the edge of the mouth (end=1)."""
    share = d / float(np.linalg.norm(hood(1, phi) - hood(0, phi)))
    return 1 - share if end else share


def cover(b, damaged):
    """The hood: outer skin, dark lining and the thickness of the plate at the edge of the mouth."""
    phis = [-122, -110, -96, -80, -64, -48, -34, -21, -9, 0, 9, 21, 34, 48, 64, 80, 96, 110, 122]
    us = (0.0, 0.12, 0.26, 0.41, 0.56, 0.70, 0.82, 0.92, 1.0)
    probe = np.cross(hood(0.5, 40) - hood(0.4, 40), hood(0.5, 45) - hood(0.5, 40))
    first = np.dot(probe, normal(0.5, 40)) > 0

    def quad(p, q, r, s, part, keep):
        b.face((p, q, r, s) if keep else (s, r, q, p), part)

    def sheet(grid, part, keep):
        for i in range(len(us) - 1):
            for j in range(len(phis) - 1):
                quad(grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1], part, keep)

    skin = [[b.bm.verts.new(hood(u, a)) for a in phis] for u in us]
    count = len(b.bm.faces)
    sheet(skin, "head", first)
    line = [[tuple(v.co) for v in row] for row in skin]
    if damaged:
        holes(b, "head", count)
    lining = [[b.bm.verts.new(hood(u, a) - normal(u, a) * 0.075) for a in phis] for u in us]
    sheet(lining, "throat", not first)
    if damaged:  # the back of the lining must not show in the hole
        import bmesh

        _, at, radius, *_ = HOLES["head"][0]
        bmesh.ops.delete(b.bm, geom=[f for f in b.bm.faces if f[b.part] == b.ids["throat"] and np.linalg.norm((np.array(f.calc_center_median()) - at) / radius) < 1.55], context="FACES_ONLY")
    m, k = len(us) - 1, len(phis) - 1
    for way in ([(m, j) for j in range(k + 1)], [(i, 0) for i in range(m + 1)], [(i, k) for i in range(m, -1, -1)], [(0, j) for j in range(k, -1, -1)]):
        edge = [b.bm.verts.new(line[i][j]) for i, j in way]
        for q, ((i, j), (i2, j2)) in enumerate(zip(way, way[1:])):
            quad(edge[q], lining[i][j], lining[i2][j2], edge[q + 1], "dark", first)
            b._seam(lining[i][j], lining[i2][j2])


def head(b, damaged):
    b.bone = "head"
    cover(b, damaged)
    # Two hoops at the neck. The red edge of the mouth is painted on the skin, see paint().
    for back, wide, high in ((0.09, 0.17, 0.075), (0.34, 0.10, 0.045)):
        for line in ((np.linspace(-120, -46, 7), np.linspace(22, 120, 8)) if damaged else (np.linspace(-120, 120, 19),)):
            lay(b, [(inward(a, back), a) for a in line], wide, "plate", high, 0.05)
    for s in (-1, 1):
        # The long dark slit in the forehead under its brow, and a short one further back.
        lay(b, [(u, s * a) for u, a in ((0.46, 40), (0.58, 40), (0.70, 41), (0.82, 43))], [0.05, 0.10, 0.11, 0.05], "glass", 0.012, 0.02)
        lay(b, [(u, s * a) for u, a in ((0.42, 34), (0.56, 34), (0.70, 35), (0.85, 37))], [0.03, 0.05, 0.055, 0.03], "plate", 0.035)
        lay(b, [(u, s * a) for u, a in ((0.22, 48), (0.30, 49), (0.37, 50))], [0.04, 0.07, 0.04], "glass", 0.012, 0.02)
        # Cheek plate over the hinge of the jaw.
        lay(b, [(u, s * 92) for u in (0.30, 0.52, 0.80)], [0.22, 0.34, 0.20], "plate", 0.050, 0.05)
        with b.at(loc=hood(0.50, s * 92) + normal(0.50, s * 92) * 0.045, rot=(0, 90 * s, 0)):
            b.lathe((0, 0, 0), [(0.115, 0.0, "steel"), (0.105, 0.035, "steel"), (0.060, 0.045, "dark"), (0, 0.045, "dark")], 12)
    # The keel is bare metal and ends in a lamp at the beak.
    lay(b, [(u, 0) for u in np.linspace(0.50 if damaged else 0.24, 0.997, 9)], [0.07, 0.09, 0.10, 0.10, 0.10, 0.10, 0.09, 0.08, 0.05], "keel", 0.040)
    b.lathe(tuple(hood(1.0, 0) + (0, -0.030, 0.0)), [(0, -0.060, "headlight"), (0.045, -0.038, "headlight"), (0.060, 0.0, "headlight"), (0.042, 0.040, "headlight"), (0, 0.056, "headlight")], 10)
    # Throat: a dark wall with a glowing hatch.
    b.box((0, -1.62, 0.98), (1.60, 0.10, 1.20), "throat", floor=True)
    b.box((0, -1.69, 0.86), (0.56, 0.05, 0.62), "dark", floor=True)
    b.box((0, -1.725, 0.86), (0.07, 0.03, 0.48), "red", floor=True)
    with solid(b):  # floor of the head, on which the jaws hang
        b.loft([[(-w, y, z0), (w, y, z0), (w + 0.05, y, z1), (-w - 0.05, y, z1)] for y, w, z0, z1 in ((-1.80, 0.40, 0.17, 0.25), (-1.72, 0.52, 0.12, 0.30), (-1.45, 0.55, 0.12, 0.36), (-1.32, 0.50, 0.16, 0.32))], "dark")
    for s in (-1, 1):
        b.bone = f"jaw{s}"
        jaw(b, s)


def jaw(b, s):
    """Lower jaw: a horn that bends inwards; its upper edge is a blade in the owner's colour, on its tip sits a lamp. The far one is a little shorter,
    so that the open mouth stays as clear as on the sprite."""
    reach, bend = (1.0, 1.0) if s > 0 else (0.72, 0.60)
    rows = [(-(1.42 + (y - 1.42) * reach), mix(0.50, inner, bend), mix(0.78, outer, bend), *rest) for y, inner, outer, *rest in JAW]
    with solid(b):
        b.loft([[(s * inner, y, mix(lo, hi, 0.55)), (s * mix(inner, outer, 0.22), y, lo), (s * mix(inner, outer, 0.62), y, mix(lo, lo2, 0.45)), (s * mix(inner, outer, 0.92), y, lo2), (s * outer, y, mix(lo2, hi, 0.55)), (s * mix(inner, outer, 0.84), y, hi),
                 (s * mix(inner, outer, 0.40), y, hi)] for y, inner, outer, lo, lo2, hi in rows], "head")
    line = [(y, mix(inner, outer, 0.52), hi, outer - inner) for y, inner, outer, _, _, hi in rows[2:]]
    with solid(b):  # the red blade rises suddenly in the middle of the jaw and runs out to the tip
        b.loft([[(s * (x - w * 0.40), y, z - 0.09), (s * (x + w * 0.44), y, z - 0.09), (s * (x + w * 0.38), y, z + 0.015), (s * (x + w * 0.05), y, z + h), (s * (x - w * 0.36), y, z + h * 0.40)]
                for (y, x, z, w), h in zip(line, (0.115, 0.110, 0.080, 0.045, 0.012))], "team")
        y, x, z, w = line[0]
        b.loft([[(s * (x - w * 0.46), y + d, z - 0.10), (s * (x + w * 0.50), y + d, z - 0.10), (s * (x + w * 0.44), y + d, z + 0.04), (s * (x + w * 0.05), y + d, z + 0.145), (s * (x - w * 0.42), y + d, z + 0.08)] for d in (0.0, 0.06)], "steel")
    y, inner, outer, lo, _, hi = rows[-1]
    b.lathe((s * (inner + outer) / 2, y - 0.02, (lo + hi) / 2), [(0, -0.055, "headlight"), (0.040, -0.038, "headlight"), (0.056, 0.0, "headlight"), (0.040, 0.038, "headlight"), (0, 0.055, "headlight")], 10)
    for y0 in (1.72, 2.02):  # hoops where the jaw goes into the head
        inner, outer, lo, lo2, hi = (float(np.interp(y0, [j[0] for j in JAW], [j[k] for j in JAW])) for k in (1, 2, 3, 4, 5))
        inner, outer = mix(0.50, inner, bend), mix(0.78, outer, bend)
        at = 1.42 + (y0 - 1.42) * reach
        with solid(b):
            b.loft([[(s * mix(inner, outer, 0.18), y, lo - 0.018), (s * mix(inner, outer, 0.62), y, mix(lo, lo2, 0.45) - 0.020), (s * (outer - 0.005), y, lo2 - 0.015), (s * (outer + 0.028), y, mix(lo2, hi, 0.55)), (s * (outer - 0.03), y, hi + 0.018),
                     (s * (inner + 0.03), y, hi - 0.05)] for y in (-at - 0.045, -at + 0.045)], "plate")


# ---- car -----------------------------------------------------------------------------------------------------

def size(y):
    """Width and height of the car at y, as shares of SECTION."""
    return float(np.interp(y, (-1.2, 0.4, 2.0), (1.0, 0.985, 0.94))), float(np.interp(y, (-1.2, 0.2, 2.0), (1.0, 0.97, 0.885)))


def ring(y, k=1.0, grow=0.0):
    """Section of the car; k draws it together, grow makes it bigger."""
    wide, high = size(y)
    half = [(x * wide * k + grow * min(1, x * 2.5), 0.46 + ((z - 0.46) * high - 0.55) * k + 0.55 + grow * (z > 1.0) * min(1, (z - 1.0) / 0.6)) for x, z in SECTION]
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[::-1]]


def flank(y, t):
    """Point on the visible side of the car: t from 0 (skirt) to 1 (roof), and the normal."""
    half = ring(y)[: len(SECTION)]
    k = t * (len(half) - 1)
    i = min(int(k), len(half) - 2)
    p, q = half[i], half[i + 1]
    return np.array((mix(p[0], q[0], k - i), y, mix(p[2], q[2], k - i))), unit((q[2] - p[2], 0, p[0] - q[0]))


def car(b, damaged):
    b.bone = "car"
    with solid(b):  # dark bellows between head and car
        b.loft([ring(-1.44 + 0.055 * i, 0.93 if i % 2 else 0.84) for i in range(5)], "dark")
    ys = (-0.90, -0.62, -0.30, 0.02, 0.34, 0.66, 0.98, 1.30, 1.62)
    count = len(b.bm.faces)
    with solid(b):
        rows = [ring(-1.22, 0.86), ring(-1.20, 0.96), ring(-1.16, 1.0), *(ring(y) for y in ys), ring(1.86, 0.995), ring(1.97, 0.95), ring(2.03, 0.84), ring(2.05, 0.60)]
        b.loft(rows, ["dark", "car", "car"] + ["car"] * len(ys) + ["car", "car", "dark"])
    if damaged:
        holes(b, "car", count)
        with solid(b):  # the frame of the hull shows in the holes: broken off, bent, one end hangs
            for k, spots in enumerate((((0.50, -0.27, 1.78), (0.60, -0.14, 1.73), (0.67, -0.04, 1.62)), ((0.70, 0.32, 1.55), (0.71, 0.21, 1.56)), ((0.56, 0.14, 1.86), (0.63, 0.12, 1.76)),
                                       ((0.52, 1.92, 1.64), (0.62, 1.86, 1.52), (0.66, 1.82, 1.36)), ((0.74, 1.60, 1.18), (0.71, 1.66, 1.27)))):
                stump(b, spots, 0.050, 0.060, seed=k)
    for y, wide in ((-1.09, 0.13), (1.80, 0.09)):  # hoops at both ends
        if damaged and y > 0:
            continue
        with solid(b):
            b.loft([ring(y - wide / 2, 1.0, -0.01), ring(y - wide / 2 + 0.012, 1.0, 0.050), ring(y + wide / 2 - 0.012, 1.0, 0.050), ring(y + wide / 2, 1.0, -0.01)], "plate", cap=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            fittings(b, damaged and s > 0, s > 0)
    for i, y in enumerate(FINS):
        if not damaged or i != 4:
            fin(b, y, {0: 0.50, 2: 0.40, 6: 0.62}.get(i, 1.0) if damaged else 1.0)


def fin(b, y, high=1.0):
    """Shark's fin that leans back, a broad blade in the owner's colour."""
    b.bone = "fins"
    z = ring(y)[len(SECTION) - 1][2]
    h, g = float(np.interp(y, (-1.0, 1.9), (0.38, 0.22))) * high, 0.14 * high

    def base(at, k):
        return [(-0.105 * k, y + 0.03, at), (0, y - 0.13 * k, at), (0.105 * k, y + 0.03, at), (0.075, y + 0.25, at), (-0.075, y + 0.25, at)]

    with solid(b):
        b.loft([base(z - 0.05, 1.15), base(z + 0.025, 1.0), [(-0.028, y + 0.03 + g, z + h - 0.02), (0, y - 0.10 + g, z + h - 0.05), (0.028, y + 0.03 + g, z + h - 0.02), (0.018, y + 0.21 + g, z + h + 0.03), (-0.018, y + 0.21 + g, z + h + 0.03)]],
               ["steel", "team"], top="torn" if high < 1 else None)


def feather(b, y, share=1.0):
    """Blade that sweeps back from the side: the upper face in the owner's colour, the lower one bare steel."""
    root, foot = np.array((0.775, y, 1.24)), np.array((0.755, y + 0.02, 0.80))
    far = {"r": (0.905, y - 0.10, 0.93), "t": (0.930, y + 0.60, 0.90), "e": (0.875, y + 0.36, 0.72), "u": (0.845, y + 0.31, 1.27), "m": (0.995, y + 0.29, 0.98)}
    v = {"a": b.bm.verts.new(root), "c": b.bm.verts.new(foot)}
    for k, q in far.items():
        v[k] = b.bm.verts.new(np.array(q) if share == 1.0 or k == "r" else mix((root + foot) / 2, np.array(q), share))
    with solid(b):
        for keys, part in (("aru", "team"), ("urm", "team"), ("umt", "team"), ("rce", "blade"), ("rem", "blade"), ("met", "blade"), ("acr", "team"), ("aut", "dark"), ("ate", "dark"), ("aec", "dark")):
            b.face([v[k] for k in keys], part)
    for p, q in ("rm", "mt", "au", "ut", "ce", "et", "ac", "ar", "rc"):
        b._seam(v[p], v[q])


def panel(b, y0, y1, t0, t1, part, high, inset=0.02):
    """Raised plate on the side of the car."""
    c = [flank(y, t) for y, t in ((y0, t0), (y1, t0), (y1, t1), (y0, t1))]
    n = unit(c[0][1] + c[2][1])
    lo, hi = [p - n * 0.05 for p, _ in c], [p + n * high for p, _ in c]
    mid = sum(hi) / 4
    with solid(b):
        b.loft([[tuple(p) for p in lo], [tuple(p) for p in hi], [tuple(p + unit(mid - p) * inset + n * inset * 0.7) for p in hi]], part, floor=False)
    return mid, n


def fittings(b, damaged, near):
    """Everything on one side of the car (built at +X). The far side is never seen and gets plain wheels."""
    b.bone = "side"
    with solid(b):
        b.loft([[(0.40, y, 0.39), (0.77, y, 0.41), (0.79, y, 0.47), (0.60, y, 0.56)] for y in (-0.80, 2.02)], "plate")
    for i, y in enumerate(FEATHERS):
        if not damaged or i != 3:
            feather(b, y, 0.45 if damaged and i == 6 else 1.0)
    # Porthole in a square frame and vents above the feathers, as on the render.
    if near:
        mid, n = panel(b, -0.86, -0.50, 0.36, 0.475, "plate", 0.030)
        with b.at(loc=mid + n * 0.012, rot=(0, math.degrees(math.acos(n[2])), 0)):
            b.lathe((0, 0, 0), [(0.105, 0.0, "steel"), (0.105, 0.045, "steel"), (0.078, 0.050, "dark"), (0.070, 0.028, "glass"), (0, 0.040, "glass")], 14)
        for y in (0.50, 0.92):
            panel(b, y, y + 0.33, 0.37, 0.45, "plate", 0.022)
            panel(b, y + 0.03, y + 0.30, 0.395, 0.425, "dark", 0.034, 0.004)
    # Chassis and seven broad wheels with bright hubs.
    b.bone = "wheels"
    with solid(b):
        b.loft([[(x, y, z) for y, z in ((-0.74, 0.20), (-0.60, 0.09), (1.86, 0.09), (1.98, 0.20), (1.98, 0.42), (-0.74, 0.42))] for x in (0.10, 0.50)], "track")
    for k, y in enumerate(WHEELS):
        flat = damaged and k in (2, 5)
        with b.at(loc=(0.47, y, R), rot=(0, 90, 0)):
            if near:
                b.lathe((0, 0, 0), [(R, 0.0, "track"), (R, 0.315, "wheel"), (0.158, 0.338, "wheel"), (0.128, 0.335, "dark"), (0.118, 0.285, "dark"), (0.062, 0.300, "dark" if flat else "hub"), (0.050, 0.345, "dark" if flat else "hub"), (0, 0.352, "hub")], 14)
            else:
                b.lathe((0, 0, 0), [(R, 0.0, "track"), (R, 0.32, "wheel"), (0, 0.32, "wheel")], 9)
    for y in LAMPS:
        b.box((0.70, y, 0.46), (0.15, 0.11, 0.12), "dark", taper=0.012, floor=True)
        b.box((0.778, y, 0.462), (0.02, 0.075, 0.075), "lamp", floor=True)


# ---- damage --------------------------------------------------------------------------------------------------

def holes(b, where, first):
    for k, (part, at, radius, middle, deep) in enumerate(HOLES[where]):
        tear(b, first, part, at, radius, 4 + k, middle)
        pocket(b, np.array(middle), deep)


def tear(b, first, part, centre, radius, seed, middle, thick=0.06, cuts=2):
    """Breaks a hole through the thin skin made since face number `first`: straight, sharp corners, and the thickness of the plate all round.
    centre, radius (along x, y, z): metres; middle: a point under the skin."""
    import bmesh
    from mathutils import Vector

    bm, rng = b.bm, np.random.default_rng(seed)
    c, r = np.array(centre, float), np.array(radius, float)
    spikes = rng.uniform(0.70, 1.25, 11)
    down_way = unit(np.array(middle) - c)
    e1 = unit(np.cross(down_way, (0.0, 1.0, 0.2)))
    e2 = np.cross(down_way, e1)

    def dist(co):
        d = (np.array(co) - c) / r
        way = math.atan2(d @ e2, d @ e1) / math.tau * 11
        return float(np.linalg.norm(d)) / mix(spikes[int(way // 1) % 11], spikes[int(way // 1 + 1) % 11], way % 1)

    def mine():
        bm.faces.ensure_lookup_table()
        return [f for f in bm.faces[first:] if f[b.part] == b.ids[part] and min(dist(f.calc_center_median()), *(dist(v.co) for v in f.verts)) < 1.35]

    for _ in range(cuts):
        edges = {e for f in mine() for e in f.edges if e.calc_length() > 0.16}
        bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in mine() if len(f.verts) > 3])
    inside = {f for f in mine() if dist(f.calc_center_median()) < 1}
    for _ in range(2):  # no single teeth
        inside |= {f for g in inside for e in g.edges for f in e.link_faces if f not in inside and f[b.part] == b.ids[part] and sum(any(h in inside for h in x.link_faces) for x in f.edges) > 1}
    border = [e for e in dict.fromkeys(e for f in inside for e in f.edges) if sum(f in inside for f in e.link_faces) == 1 and len(e.link_faces) == 2]
    down = {}
    for v in dict.fromkeys(v for e in border for v in e.verts):
        v.normal_update()
        way = (Vector(middle) - v.co).normalized()
        d = -v.normal if v.normal.dot(way) < 0 else v.normal
        out = v.co - Vector(c)
        out = (out - d * out.dot(d)).normalized()
        v.co += out * float(rng.uniform(-0.04, 0.03)) - d * float(rng.uniform(0.0, 0.035))
        down[v] = bm.verts.new(v.co + d * thick * float(rng.uniform(0.35, 2.0)) + out * -0.02)
    for e in border:
        f = next(f for f in e.link_faces if f not in inside)
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, down[p], down[q]), "torn")
        b._seam(p, q)
    bmesh.ops.delete(bm, geom=list(inside), context="FACES")


def pocket(b, middle, deep):
    """A black hollow behind a hole made by tear(), so that no back of a sheet shows in there."""
    rims = [e for f in b.bm.faces if f[b.part] == b.ids["torn"] for e in f.edges if len(e.link_faces) == 1]
    verts = {v for e in rims for v in e.verts}
    hollow = sum((np.array(v.co) for v in verts), np.zeros(3)) / len(verts)
    way = unit(middle - hollow)
    floor = {v: b.bm.verts.new(tuple(mix(np.array(v.co), hollow, 0.10) + way * deep)) for v in verts}
    tip = b.bm.verts.new(tuple(hollow + way * (deep + 0.02)))
    for e in rims:
        loop = next(x for x in e.link_faces[0].loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, floor[p], floor[q]), "core")
        b.face((floor[q], floor[p], tip), "core")
        b._seam(p, q)


def stump(b, points, width, height, part="burnt", seed=0):
    """What is left of a broken bar: bent along the points, thinner towards its end, which is torn off slanting."""
    rng = np.random.default_rng(seed)
    points = [np.array(q, float) for q in points]
    rows = []
    for i, q in enumerate(points):
        d = unit(points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)])
        side = unit(np.cross((0, 0, 1.0), d))
        up = np.cross(d, side)
        k, last = mix(1.0, 0.55, i / (len(points) - 1)), i == len(points) - 1
        rows.append([tuple(q + side * u * width / 2 * k * rng.uniform(0.8, 1.2) + up * v * height / 2 * k * rng.uniform(0.8, 1.2) + d * last * rng.uniform(-0.07, 0.05)) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    b.loft(rows, part)


def rubble(b, spots, seed=3):
    """Broken plates on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        turned, h = math.tau * rng.random(), s * rng.uniform(0.25, 0.45)
        line = [(math.cos(turned + math.tau * i / 5) * s * 0.55 * k, math.sin(turned + math.tau * i / 5) * s * 0.36 * k) for i, k in enumerate(rng.uniform(0.7, 1.2, 5))]
        lean = rng.uniform(-0.5, 0.5, 2)
        b.prism([(x + u, y + v, 0.0) for u, v in line], [(x + u * 0.86, y + v * 0.86, h + lean[0] * u + lean[1] * v) for u, v in line], part)


def shape(b, variant):
    damaged = variant == "damaged"
    head(b, damaged)
    car(b, damaged)
    if damaged:
        b.bone = "rubble"
        rubble(b, ((0.93, 0.95, 0.17, "team"), (0.98, 0.20, 0.11, "car"), (0.94, 1.55, 0.10, "team"), (0.93, -0.95, 0.14, "head"), (0.92, -1.62, 0.11, "plate"), (0.95, 2.20, 0.12, "car"), (0.55, 2.28, 0.09, "plate")), seed=6)


# Eight frames at 900 / 350 ticks: the lamps at both ends of the tracks.
CHASE = {"seconds": 1.37, "steps": 8, "row_delay": 0, "energy": 2.4, "warm": (0.8, 0.8, 0.82), "flash": (1.0, 1.0, 1.0), "pale": (0.78, 0.78, 0.80), "flare": (0.6, 0.6, 0.64),
         "deep": (0.3, 0.3, 0.42)}


def lights(b, damaged):
    for y in LAMPS:
        for s in (-1, 1):
            b.glow((s * 0.792, y, 0.462), (s, 0, 0), 0.24, 0.24, 0)


# ---- paint ---------------------------------------------------------------------------------------------------

def hull(t, sel, around, along, base, layout, seed=0, k=1.0):
    """Large smooth hull of mixed dark plates, as on the renders: long bands along the form, each cut into plates of unequal length, a few of them a
    shade browner or paler, joints that are seen only close up; the light run over the shoulder comes from the gloss.
    around, along: metres; layout: borders of the bands in `around`."""
    import materials as m
    from materials_nod import nod_grime, nod_plates
    from paint_lib import noise, step

    p = t.p[sel]
    nod_plates(t, sel, around, along, (), base=base, seed=seed)
    band = np.searchsorted(np.asarray(layout, np.float32), around)
    near = np.min(np.abs(around[:, None] - np.asarray(layout, np.float32)), axis=1)
    tone, hue = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32)
    rng = np.random.default_rng(seed + 11)
    for i in range(len(layout) + 1):
        cuts = np.cumsum(rng.uniform(0.75, 1.9, 9)) - 5.2
        here = band == i
        near[here] = np.minimum(near[here], np.min(np.abs(along[here][:, None] - cuts), axis=1))
        piece = np.searchsorted(cuts, along[here])
        tone[here], hue[here] = rng.uniform(-3.5, 3.5, 10)[piece], rng.random(10)[piece]
    m.darken(t, sel, k * tone)
    nod_grime(t, sel, around, along, 0.35, seed=seed, broad=3.0)
    m.retint(t, sel, to=(270, 1.5), w=0.5)  # calms its yellow dust, which reads as flecks on black
    olive = step(0.62, 0.70, hue)  # whole plates, no flecks: those read as camouflage
    m.retint(t, sel, to=(100, 7.0), w=0.28 * olive)
    m.darken(t, sel, -2.5 * olive)
    d = np.minimum(near, 9)
    m.darken(t, sel, 7 * step(0.014, 0.006, d) + 3 * step(0.05, 0.01, d))
    t.h[sel] -= 0.002 * step(0.014, 0.007, d)


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_steel, unround
    from paint_lib import fractures, line, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    s = t["head"]
    jaws = s & (z < 1.0) & (y < -1.40) & (np.abs(n[:, 2]) < 2) & ((z < 0.60) | (np.abs(x) < 0.40))
    way = np.arctan2(x[s], z[s] - 1.0)
    hull(t, s, way * 0.85, y[s], -27, (-1.42, -0.78, -0.24, 0.36, 0.90, 1.48), 3)
    cheek = np.exp(-(((np.abs(way) - 0.98) / 0.24) ** 2)) * step(-1.45, -1.9, y[s])  # the same light on the bulge of the cheek
    m.darken(t, s, 4 - 7 * step(0.35, 0.95, n[s, 2]) - 7 * step(-2.6, -3.5, y[s]) - 24 * cheek + 9 * step(1.25, 0.95, z[s]))
    s = t["car"]
    way = np.arctan2(x[s], z[s] - 1.1)
    hull(t, s, way * 0.85, y[s], -30, (-1.30, -0.84, -0.34, 0.40, 0.92, 1.36), 7)
    # The run of light along the shoulder, strongest in front, fading to the rear, as on the sprite.
    ridge = np.exp(-(((np.abs(way) - 0.68) / 0.20) ** 2)) * step(2.0, -0.6, y[s])
    m.darken(t, s, 5 - 42 * ridge * (0.65 + 0.7 * (noise(p[s], (3, 1.2, 3), 4, 81) - 0.2)))
    m.darken(t, s, 9 * step(1.55, 1.15, z[s]))
    s = t["plate"]
    nod_steel(t, s, "machinery", -8, 0.8)
    m.darken(t, s, 9 * (0.5 - noise(p[s], 7, 4, 82)))
    nod_steel(t, t["keel"], "steel", -14, 0.8, 0.36)
    nod_steel(t, t["steel"], "steel", -16, 0.8, 0.38)
    s = t["blade"]
    nod_steel(t, s, "steel", -17, 0.8, 0.36)
    m.darken(t, s, 10 * step(0.50, 0.66, noise(p[s], (7, 3, 7), 4, 83)))
    nod_steel(t, t["dark"], "machinery", -16)
    s = t["throat"]  # mottled rust and black, as on the second render
    nod_steel(t, s, "machinery", -16, 0.6)
    spot = step(0.54, 0.60, noise(p[s], 5.5, 4, 84)) * step(-1.7, -2.5, y[s])
    t.col[s] = mix(t.col[s], rgb(74, 50, 30), 0.55 * spot)
    rib = line(y[s], 0.30, 0.03)
    m.darken(t, s, 10 * rib)
    t.h[s] -= 0.006 * rib
    nod_steel(t, t["track"], "machinery", -14, 1.0)
    s = t["wheel"]
    nod_steel(t, s, "machinery", -8, 1.0)
    turned = np.degrees(np.arctan2(z[s] - R, (y[s] - WHEELS[0] + 0.212) % 0.424 - 0.212))
    tread = line(turned, 20, 8) * (np.abs(x[s]) < 0.787)
    m.darken(t, s, 12 * tread)
    t.h[s] -= 0.010 * tread
    nod_steel(t, t["hub"], "steel", -2, 0.6)
    m.chips(t, t["head car"], size=0.45)
    m.rubbed(t, t["steel keel blade hub"])
    m.finish(t, t["head car plate keel steel blade dark throat track wheel hub"], 0.45)
    t.metal[t["keel steel blade hub plate"]] = 0.3
    s = t["head car"]
    t.metal[s], t.rough[s] = 0.60, np.clip(0.45 + 0.22 * (noise(p[s], (3, 1.5, 3), 4, 85) - 0.5), 0.36, 0.62)  # satin: the big form shows by its light
    under = t["head car"] & (n[:, 2] < -0.45)
    nod_black(t, under, 0.6)
    nod_black(t, t["dark"], 0.55)
    s = t["glass"]
    t.col[s], t.rough[s], t.metal[s] = rgb(9, 10, 14), 0.14, 0
    # The edge of the mouth beside the beak in the owner's colour, on the skin itself: widest at 20 degrees, gone at 40.
    s = np.flatnonzero(t["head"] & (y < -3.1) & (z > 0.65))
    high, mid, wide = (np.interp(-y[s], [h[0] for h in HOOD], [h[k] for h in HOOD]) for k in (2, 3, 1))
    out, up = np.abs(x[s]) / wide, np.maximum(z[s] - mid, 0.001) / (high - mid)
    phi = np.degrees(np.arctan2(out, up))
    edge = np.interp(phi, *zip(*MOUTH))
    reach = np.interp(phi, *zip(*((q, np.linalg.norm(hood(1, q) - hood(0.8, q)) / 0.2) for q in range(0, 91, 3))))
    back = (edge + y[s]) / (edge + BACK) * reach
    red = np.zeros(len(z), bool)
    red[s[(phi < 40) & (back < np.interp(phi, (0, 3, 10, 20, 30, 40), (0.05, 0.07, 0.13, 0.15, 0.11, 0.0)))]] = True
    calm_red(t, red, -5, (), 4)
    t.rough[red] = 0.72  # lies flat under the sky: no pale gloss
    calm_red(t, t["team"], -1, ((0.95, -0.55, 1.0, 0.16), (0.95, 0.70, 1.0, 0.18), (0.30, -3.3, 1.35, 0.14), (0.0, 0.1, 2.05, 0.12)), 4)
    s = t["team"]
    m.darken(t, s, -3 + 7 * (0.5 - noise(p[s], (5, 5, 5), 4, 86)) + 6 * step(1.02, 0.80, z[s]) * (np.abs(x[s]) > 0.75))
    m.darken(t, t["team"] & (z > 1.88), -27)  # the fins catch the light
    # Every feather is dark where the one before it covers its root, and light at its tip.
    s = t["team blade"] & (np.abs(x) > 0.765) & (z > 0.6) & (z < 1.36) & (y > -1.3)
    way = ((y[s] - FEATHERS[0] - 0.14) % 0.358) / 0.358
    m.darken(t, s, 13 * step(0.55, 0.0, way) - 3 * step(0.5, 1.0, way))
    for part, col, glow in (("lamp", rgb(200, 205, 215), rgb(120, 122, 130)), ("headlight", rgb(226, 222, 208), rgb(110, 106, 94)), ("red", rgb(190, 34, 24), rgb(220, 30, 16))):
        s = t[part]
        t.col[s], t.glow[s], t.rough[s], t.metal[s] = col, glow, 0.3, 0
    m.foot(t, t["wheel track hub"], 0.0, high=0.22, name="stain", k=0.35)
    if variant != "damaged":
        return
    s = t["torn"]  # the broken edge: bare steel only in places, burnt between
    nod_steel(t, s, "machinery", -6)
    m.smudge(t, s, "rust", 0.35 * step(0.56, 0.68, noise(p[s], 7, 4, 9)))
    m.darken(t, s, 22 * step(0.42, 0.58, noise(p[s], 4.5, 3, 12)) - 6)
    s = t["burnt"]
    nod_steel(t, s, "machinery", -16)
    t.metal[s], t.rough[s] = 0, 0.9
    m.smudge(t, s, "rust", 0.35 * step(0.56, 0.66, noise(p[s], 9, 4, 9)))
    m.darken(t, s, 16)
    t.ao[s] = np.minimum(t.ao[s], 0.35)
    nod_black(t, t["core"], 0.92)
    # What one sees through the hole of the hood: the wall of the throat and the front of the bellows.
    s = t["throat dark"] & (z > 1.30) & (y > -2.1) & (y < -1.20) & ((n[:, 1] < -0.4) | (n[:, 2] > 0.6)) & (np.abs(x) < 0.80)
    nod_black(t, s, 1.0)
    t.ao[s], t.metal[s] = 0.02, 0.9
    s = t["head car plate keel team blade steel"]
    d, _ = cKDTree(p[t["torn"] & (z > 0.3)][::3]).query(p[s], distance_upper_bound=0.9, workers=8)
    m.wounds(t, s, np.minimum(d, 9) * 1.4 + 0.045)
    s = t["head car"]
    d, _ = cKDTree(p[t["torn"] & (z > 0.3)][::3]).query(p[s], distance_upper_bound=1.2, workers=8)
    mask = np.zeros(len(z), np.float32)
    mask[s] = fractures(p[s] * 0.60) * step(0.42, 0.22, np.minimum(d, 9) + 0.9 * (noise(p[s], 1.8, 3, 35) - 0.5))
    mask[s] *= step(0.44, 0.52, noise(p[s], 5.5, 3, 47))  # breaks end somewhere, no closed cells
    m.cracks(t, slice(None), mask)
    # Olive primer shows where the paint burst off, in branching lines and small fields, as on the damaged sprite.
    bare = step(0.60, 0.66, noise(p[s], (3.0, 3.0, 3.0), 5, 37)) * step(0.50, 0.58, noise(p[s], 9, 4, 38))
    m.retint(t, s, to=(98, 10), w=0.5 * bare)
    m.darken(t, s, -9 * bare)
