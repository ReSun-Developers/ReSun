"""GDI Radar (GARADR), 2x2 cells: a control tower with a large dish that swings from side to side.

Tower, cabin, dish, vaulted hall and masts after Westwood's renders; the foot after the original sprite, which has a bunker, a
low box and a dome where the renders show modules. The dish is a loop of its own; its first frame looks to the player's left."""
import math
import random

from buildup_poses import Bone, disc, late, rise
from gdi_barracks import points
from gdi_component_tower import concrete, dirt, grooves, plaster, prune, solid, torn, wounds
from gdi_refinery import sandy

NAME = "gdi_radar"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_radar_art.tres"
SIZE = {"": 1024, "damaged": 1024, "dish": 512, "dish_damaged": 512}
VARIANTS = ("", "damaged", "dish", "dish_damaged")
PARTS = ["gold", "sand", "team", "pad", "steel", "dark", "glass", "bowl", "back", "strut", "mast", "dome", "arch", "torn"]
BEVEL = 0.012

PIVOT = (0.14, 0.66)  # the dish turns around this
DOME = (0.89, -1.11, 0.80, 0.45)
SMALL = (-0.22, -0.26, 1.31)  # small dish in the recess of the tower
LEDGE, CABIN, ROOF = 1.98, 2.15, 2.33


def block(b, x, y, z, part, bevel=0.05, cut=0.03, taper=0.0, top=None):
    """Block from three pairs of limits, its upper edges bevelled."""
    from asset_lib import rect

    cx, cy, hx, hy = sum(x) / 2, sum(y) / 2, (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    e = bevel
    b.loft([rect(cx, cy, z[0], hx, hy, cut), rect(cx, cy, z[1] - e, hx - taper, hy - taper, cut), rect(cx, cy, z[1], hx - taper - e, hy - taper - e, cut)],
           part, top, floor=z[0] > 0.2)


def broken(b, base, top, z0, z1, wound, part, floor, seed=1):
    """A hollow block whose walls are broken off where wound(x, y) is above 0 (1 = down to the foot)."""
    import bmesh

    rng = random.Random(seed)
    base, top = points(base, 5), points(top, 5)
    n = len(top)
    share = [wound(x, y) * rng.uniform(0.35, 1.0) for x, y in top]
    edge = [(tx + (bx - tx) * s, ty + (by - ty) * s, z1 + (z0 - z1) * s) for (bx, by), (tx, ty), s in zip(base, top, share)]
    cx, cy = sum(x for x, _ in top) / n, sum(y for _, y in top) / n
    b.loft([[(x, y, z0) for x, y in base], edge], part, floor=False, cap=False)
    inner = [(cx + (x - cx) * 0.90, cy + (y - cy) * 0.90, z - 0.01) for x, y, z in edge]
    b.loft([edge, inner], "torn", floor=False, cap=False)
    with solid(b):
        lo = [b.bm.verts.new((cx + (x - cx) * 0.90, cy + (y - cy) * 0.90, floor)) for x, y in base]
        hi = [b.bm.verts.new(p) for p in inner]
        for i in range(n):
            b.face((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]), "torn")
        b.face(lo, "torn")
    b.bm.faces.ensure_lookup_table()
    bmesh.ops.reverse_faces(b.bm, faces=b.bm.faces[-(n + 1):])


def revolve(b, outer, inner, segs, part_out, part_in, rim, skip=(), seed=2, start=0.0):
    """Hollow round body with two skins; skip: cells (row, segment) that are broken out."""
    rng = random.Random(seed)
    skins = []
    for line in (outer, inner):
        skins.append([[b.bm.verts.new((0, 0, z))] if r < 1e-6 else
                      [b.bm.verts.new((r * math.cos(start + math.tau * i / segs), r * math.sin(start + math.tau * i / segs), z)) for i in range(segs)] for r, z in line])
    rows = len(outer) - 1
    here = lambda k, i: 0 <= k < rows and (k, i % segs) not in skip  # noqa: E731

    def corners(skin, k, i):
        lo, hi = skin[k], skin[k + 1]
        j = (i + 1) % segs
        return ([lo[0]] if len(lo) == 1 else [lo[i], lo[j]]) + ([hi[0]] if len(hi) == 1 else [hi[j], hi[i]])

    if skip:
        # Uneven breaks.
        for k in range(1, rows + 1):
            for i in range(segs):
                around = [here(k - 1, i - 1), here(k - 1, i)] + ([here(k, i - 1), here(k, i)] if k < rows else [])
                if any(around) and not all(around) and len(outer) > k:
                    a, h = rng.uniform(-0.5, 0.5) / segs * math.tau, rng.uniform(-0.03, 0.03)
                    for skin in skins:
                        v = skin[k][i % len(skin[k])]
                        v.co.x, v.co.y = v.co.x * math.cos(a) - v.co.y * math.sin(a), v.co.x * math.sin(a) + v.co.y * math.cos(a)
                        v.co.z += h
    with solid(b):
        for k in range(rows):
            for i in range(segs):
                if not here(k, i):
                    continue
                for skin, part in zip(skins, (part_out, part_in)):
                    b.face(corners(skin, k, i), part)
                j = (i + 1) % segs
                for gone, (p, q) in ((not here(k, i - 1), ((k, i), (k + 1, i))), (not here(k, i + 1), ((k, j), (k + 1, j))),
                                     (not here(k + 1, i), ((k + 1, i), (k + 1, j))), (k > 0 and not here(k - 1, i), ((k, i), (k, j)))):
                    if gone:
                        at = lambda skin, c: skin[c[0]][c[1] % len(skin[c[0]])]  # noqa: E731
                        quad = [at(skins[0], p), at(skins[0], q), at(skins[1], q), at(skins[1], p)]
                        if quad[0] is not quad[1]:
                            edge = k == rows - 1 and p[0] == rows and q[0] == rows
                            b.face(quad, rim if edge else "torn")
                            b._seam(quad[0], quad[1])
                            b._seam(quad[2], quad[3])


def hull(b, damaged):
    from asset_lib import rect

    b.bone = "pad"
    pad = [(-1.92, -1.66), (-0.74, -1.66), (-0.56, -1.44), (-0.02, -1.44), (0.16, -1.76), (1.50, -1.76), (1.84, -1.42), (1.84, 1.42), (1.62, 1.62), (-1.10, 1.62),
           (-1.10, 1.05), (-1.92, 1.05)]
    b.loft([[(x * k, y * k, z) for x, y in pad] for k, z in ((1.0, 0.0), (1.0, 0.030), (0.988, 0.045))], "pad", floor=False)

    # Bunker with its padded roof.
    b.bone = "bunker"
    x, y = (-1.80, -0.74), (-1.56, -0.46)
    cx, cy = sum(x) / 2, sum(y) / 2
    if damaged:
        plan = [(q[0], q[1]) for q in rect(cx, cy, 0, 0.53, 0.55, 0.05)]
        lid = [(q[0], q[1]) for q in rect(cx, cy, 0, 0.45, 0.47, 0.05)]
        broken(b, plan, lid, 0.04, 0.46, lambda px, py: 0.62 * max(0.0, 1 - math.hypot(px - x[1], py - y[0]) / 0.75) ** 0.5, "gold", 0.08, 5)
        with solid(b):
            top = [(-1.735, -1.49), (-1.30, -1.49), (-1.36, -1.32), (-1.20, -1.22), (-1.12, -1.02), (-0.96, -1.06), (-0.805, -0.92), (-0.805, -0.53), (-1.735, -0.53)]
            b.loft([[(px, py, 0.42) for px, py in top], [(px, py, 0.475) for px, py in top]], ["torn"], "gold")
        with solid(b):
            top = [(-1.64, -1.38), (-1.42, -1.38), (-1.46, -1.22), (-1.30, -1.10), (-1.22, -0.92), (-1.06, -0.96), (-0.90, -0.84), (-0.90, -0.64), (-1.64, -0.64)]
            b.loft([[(px, py, 0.47) for px, py in top], [(px, py, 0.60) for px, py in top], [(-1.27 + (px + 1.27) * 0.92, -1.01 + (py + 1.01) * 0.92, 0.635) for px, py in top]],
                   ["torn", "team"], "team")
        b.beam((-1.15, -1.50, 0.10), (-1.05, -0.95, 0.46), 0.05, 0.04, "steel")
        b.beam((-1.32, -1.25, 0.44), (-0.82, -1.40, 0.16), 0.04, 0.05, "steel")
        with b.at(loc=(-0.98, -1.28, 0.17), rot=(24, 18, 30)):
            b.box((0, 0, 0), (0.30, 0.26, 0.07), "team", floor=True, taper=0.02)
    else:
        block(b, x, y, (0.04, 0.475), "gold", 0.09, 0.05)
        block(b, (cx - 0.38, cx + 0.38), (cy - 0.38, cy + 0.38), (0.46, 0.635), "team", 0.045, 0.05)
        # Door frame on the side to the player's left, a vent on the other.
        for dx in (-0.27, 0.27):
            b.box((cx + dx, y[0] - 0.015, 0.19), (0.09, 0.05, 0.30), "sand", taper=0.008)
        b.box((cx, y[0] - 0.015, 0.36), (0.63, 0.06, 0.06), "sand", floor=True, taper=0.008)
    for px, py in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])):
        if not (damaged and (px, py) == (x[1], y[0])):
            b.loft([rect(px * 0.985 + cx * 0.015, py * 0.985 + cy * 0.015, 0.03, 0.075, 0.075, 0.02), rect(px * 0.985 + cx * 0.015, py * 0.985 + cy * 0.015, 0.30, 0.060, 0.060, 0.02),
                    rect(px * 0.96 + cx * 0.04, py * 0.96 + cy * 0.04, 0.37, 0.040, 0.040, 0.01)], "sand", floor=False)

    # Low box between bunker and dome.
    b.bone = "box"
    if damaged:
        broken(b, [(-0.62, -1.24), (-0.10, -1.24), (-0.10, -0.62), (-0.62, -0.62)], [(-0.58, -1.18), (-0.14, -1.18), (-0.14, -0.62), (-0.58, -0.62)], 0.04, 0.32,
               lambda px, py: 0.75 * (px > -0.45) * (py < -0.80), "team", 0.07, 8)
        with solid(b):
            top = [(-0.58, -1.18), (-0.44, -1.18), (-0.40, -1.02), (-0.46, -0.92), (-0.28, -0.82), (-0.14, -0.84), (-0.14, -0.62), (-0.58, -0.62)]
            b.loft([[(px, py, 0.29) for px, py in top], [(px, py, 0.33) for px, py in top]], ["torn"], "team")
        b.beam((-0.44, -1.12, 0.27), (-0.12, -0.82, 0.12), 0.04, 0.035, "steel")
    else:
        block(b, (-0.62, -0.10), (-1.24, -0.62), (0.04, 0.33), "team", 0.05, 0.03, 0.015)

    # Dome in its cage, on two steps.
    b.bone = "dome base"
    dx, dy, dz, r = DOME
    block(b, (dx - 0.57, dx + 0.57), (dy - 0.57, dy + 0.57), (0.04, 0.17), "gold", 0.035, 0.05)
    block(b, (dx - 0.44, dx + 0.44), (dy - 0.44, dy + 0.44), (0.16, 0.30), "gold", 0.035, 0.05)
    b.bone = "dome"
    b.lathe((dx, dy, 0), [(0.30, 0.29, "dark"), (0.27, 0.58, "dark")], 14)
    b.lathe((dx, dy, 0), [(0.40, 0.575, "steel"), (0.475, 0.575, "steel"), (0.49, 0.595, "steel"), (0.49, 0.635, "steel"), (0.46, 0.66, "steel"), (0.38, 0.66, "steel")], 24)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        px, py = dx + 0.42 * math.cos(a), dy + 0.42 * math.sin(a)
        b.tube([(px, py, 0.27), (px, py, 0.60)], 0.026, 6, "steel")
    turns = [math.radians(v) for v in (-28, -10, 10, 30, 50, 70, 90)]
    line = [(r * math.cos(a), r * math.sin(a)) for a in turns]
    line[-1] = (0.0, r)
    if damaged:
        line = [(c, s) for c, s in line]
        with b.at(loc=(dx, dy, dz)):
            revolve(b, line, [(c * 0.93, s * 0.93) for c, s in line], 20, "dome", "torn", "torn",
                    {(5, 15), (5, 16), (5, 17), (4, 14), (4, 15), (4, 16), (4, 17), (3, 15), (3, 16), (5, 14), (5, 18), (3, 17), (2, 16)}, 3)
    else:
        b.lathe((dx, dy, dz), [(c, s, "dome") for c, s in line], 24)

    hall(b, damaged)
    tower(b, damaged)


def hall(b, damaged):
    """Vaulted hall towards +X: three slabs over a dark core, and the arch in front of its gates."""
    b.bone = "hall"
    y0, y1 = -0.26, 1.36
    b.box((0.94, (y0 + y1) / 2, 0.25), (1.06, y1 - y0 - 0.08, 0.44), "dark")
    block(b, (0.38, 0.80), (y0, y1), (0.04, 0.86), "gold", 0.07, 0.04)
    if damaged:
        with solid(b):
            side = [(0.83, y0), (1.13, y0), (1.13, 0.28), (1.04, 0.36), (1.10, 0.48), (0.98, 0.58), (0.92, 0.46), (0.83, 0.52)]
            b.loft([[(x, y, 0.04) for x, y in side], [(x, y, 0.57) for x, y in side], [(0.98 + (x - 0.98) * 0.85, 0.1 + (y - 0.1) * 0.92, 0.60) for x, y in side]], ["team", "team"], "team")
        block(b, (0.83, 1.13), (0.98, y1), (0.04, 0.60), "team", 0.05, 0.03)
        b.beam((0.98, 0.42, 0.52), (1.02, 1.02, 0.42), 0.05, 0.05, "steel")
        with b.at(loc=(1.00, 0.76, 0.47), rot=(10, -14, 12)):
            b.box((0, 0, 0), (0.26, 0.30, 0.06), "team", floor=True, taper=0.02)
    else:
        block(b, (0.83, 1.13), (y0, y1), (0.04, 0.60), "team", 0.05, 0.03)
    block(b, (1.16, 1.48), (y0, y1), (0.04, 0.55), "gold", 0.07, 0.03)
    block(b, (1.19, 1.41), (0.72, 1.28), (0.53, 0.60), "team", 0.025, 0.02)
    b.box((0.52, 0.56, 0.875), (0.10, 1.30, 0.05), "sand", taper=0.012)
    for y in (0.20, 0.90):
        b.box((1.482, y, 0.19), (0.012, 0.44, 0.27), "dark", taper=0.0)
    # Arch: a flat vault that springs from the pad on both sides.
    ring = []
    n = 14
    cy, wide, high = (y0 + y1) / 2, 0.90, 0.53
    for i in range(n + 1):
        a = math.pi * i / n
        c, s = math.cos(a), math.sin(a) ** 0.8
        ring.append([(1.51, cy + wide * c, 0.03 + high * s), (1.67, cy + (wide + 0.03) * c, 0.03 + high * s - 0.03 * s),
                     (1.67, cy + (wide - 0.09) * c, 0.03 + (high - 0.12) * s), (1.51, cy + (wide - 0.09) * c, 0.03 + (high - 0.09) * s)])
    with solid(b):
        b.loft(ring, "arch")
    for i in (3, 7, 11):
        a = math.pi * i / n
        y, z = cy + (wide - 0.05) * math.cos(a), high * math.sin(a) ** 0.8 - 0.06
        b.box((1.60, y, z / 2 + 0.03), (0.055, 0.055, z), "steel")


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "plinth"
    b.loft([rect(-0.31, 0.38, 0.04, 0.73, 0.98, 0.26), rect(-0.31, 0.41, 0.50, 0.69, 0.92, 0.24), rect(-0.31, 0.45, 0.80, 0.66, 0.86, 0.20)], "gold", floor=False)
    block(b, (-0.98, 0.36), (-0.36, 1.26), (0.78, 0.86), "sand", 0.03, 0.12)
    b.bone = "annex"
    block(b, (-1.70, -1.00), (-0.24, 0.90), (0.04, 0.80), "gold", 0.05, 0.05, 0.03)
    block(b, (-1.76, -1.00), (-0.30, 0.94), (0.80, 0.90), "steel", 0.03, 0.05)
    for x, y, h in ((-1.55, -0.12, 0.62), (-1.40, 0.02, 0.44), (-1.62, 0.12, 0.36), (-1.28, -0.16, 0.34), (-1.45, 0.30, 0.58)):
        b.tube([(x, y, 0.89), (x, y, 0.89 + h * 0.5), (x, y, 0.89 + h)], [0.020, 0.016, 0.008], 5, "mast", cap=True)
    b.box((-1.25, 0.12, 0.96), (0.20, 0.24, 0.16), "gold", taper=0.02)
    with b.at(loc=(-1.50, -0.16, 1.16), rot=(66, 0, 30)):
        b.lathe((0, 0, 0), [(0.0, -0.035, "steel"), (0.09, -0.012, "steel"), (0.125, 0.035, "steel"), (0.105, 0.035, "steel"), (0.0, 0.0, "dark")], 12)

    b.bone = "tower"
    # Core with the recess for the small dish, and the two pylons beside it.
    block(b, (-0.98, 0.34), (0.06, 1.16), (0.84, 1.88), "gold", 0.02, 0.03)
    b.box((-0.32, 0.05, 1.34), (0.62, 0.03, 0.98), "dark", floor=True)
    for x, lean in ((-0.84, 0.04), (0.20, -0.04)):
        broke = damaged and x > 0
        b.loft([rect(x, -0.16, 0.84, 0.20, 0.25, 0.03), rect(x, -0.16, 1.14, 0.20, 0.25, 0.03)], "gold", floor=False)
        b.loft([rect(x, -0.16, 1.14, 0.185, 0.235, 0.03), rect(x, -0.16, 1.18, 0.185, 0.235, 0.03)], "dark", floor=False, cap=False)
        if broke:
            broken(b, [(x - 0.20, -0.41), (x + 0.20, -0.41), (x + 0.20, 0.09), (x - 0.20, 0.09)], [(x - 0.17, -0.36), (x + 0.12, -0.36), (x + 0.12, 0.08), (x - 0.17, 0.08)], 1.18, 1.88,
                   lambda px, py: 0.75 * (px > 0.12) * (py < 0.0), "gold", 1.20, 11)
            b.tube([(x + 0.02, -0.20, 1.2), (x + 0.05, -0.24, 1.55), (x + 0.02, -0.18, 1.88)], 0.028, 6, "steel")
            b.tube([(x + 0.10, -0.28, 1.2), (x + 0.12, -0.30, 1.42), (x + 0.20, -0.40, 1.52)], 0.020, 5, "steel", cap=True)
        else:
            b.loft([rect(x, -0.16, 1.18, 0.20, 0.25, 0.03), rect(x + lean * 0.5, -0.14, 1.60, 0.165, 0.21, 0.03), rect(x + lean, -0.12, 1.88, 0.13, 0.19, 0.03)], "gold", floor=False)
    # Grey service shafts on the side towards +X.
    for y in (0.24, 0.52, 0.80, 1.04):
        b.box((0.355, y, 1.36), (0.07, 0.15, 0.98), "steel", taper=0.004)
    x, y, z = SMALL
    b.lathe((x - 0.03, y + 0.06, 0), [(0.17, 0.85, "steel"), (0.15, 0.90, "steel"), (0.11, 0.92, "steel"), (0.10, 1.15, "steel")], 14)
    with b.at(loc=SMALL, rot=(68, 0, 14)):
        b.lathe((0, 0, 0), [(0.0, -0.26, "steel"), (0.13, -0.22, "steel"), (0.22, -0.13, "steel"), (0.265, 0.0, "steel"), (0.265, 0.05, "steel"), (0.225, 0.05, "steel"),
                            (0.17, -0.05, "dark"), (0.0, -0.10, "dark")], 18)
        b.tube([(0, 0, -0.10), (0, 0, 0.20)], [0.030, 0.012], 6, "steel", cap=True)

    b.bone = "cabin"
    # Ledge, windows and roof.
    b.loft([rect(-0.29, 0.22, 1.84, 0.70, 0.86, 0.08), rect(-0.29, 0.22, 1.92, 0.86, 0.97, 0.10), rect(-0.29, 0.22, LEDGE, 0.86, 0.97, 0.10)], "sand")
    whole = [(-1.03, -0.56), (0.45, -0.56), (0.45, 0.30), (-1.03, 0.30)]
    if damaged:
        whole = [(-1.03, -0.56), (-0.12, -0.56), (-0.05, -0.40), (0.10, -0.34), (0.14, -0.14), (0.28, -0.10), (0.30, 0.04), (0.45, 0.10), (0.45, 0.30), (-1.03, 0.30)]
    grow = lambda k: [(-0.29 + (px + 0.29) * k, -0.13 + (py + 0.13) * k) for px, py in whole]  # noqa: E731
    b.loft([[(px, py, LEDGE - 0.01) for px, py in grow(0.97)], [(px, py, CABIN) for px, py in grow(1.03)]], "glass", floor=False, cap=False)
    with solid(b):
        b.loft([[(px, py, CABIN) for px, py in grow(1.10)], [(px, py, CABIN + 0.05) for px, py in grow(1.13)], [(px, py, ROOF - 0.05) for px, py in grow(1.10)],
                [(px, py, ROOF) for px, py in grow(1.02)]], ["torn", "gold", "gold"], "gold")
    block(b, (-0.80, -0.38), (-0.34, 0.10), (ROOF - 0.01, ROOF + 0.045), "sand", 0.02, 0.03)
    if damaged:
        b.beam((-0.30, -0.45, 2.16), (0.36, -0.30, 2.00), 0.05, 0.04, "steel")
        b.beam((0.05, -0.05, 2.20), (0.42, -0.48, 2.02), 0.04, 0.05, "steel")
        with b.at(loc=(0.22, -0.36, 2.04), rot=(-16, 14, 20)):
            b.box((0, 0, 0), (0.36, 0.28, 0.07), "gold", floor=True, taper=0.02)
    else:
        block(b, (0.02, 0.26), (-0.36, -0.06), (ROOF - 0.01, ROOF + 0.03), "sand", 0.012, 0.02)
    # Deck behind the cabin with the turntable, and the balcony for the masts.
    block(b, (-1.02, 0.60), (0.36, 1.58), (LEDGE, 2.12), "gold", 0.03, 0.10)
    b.lathe((*PIVOT, 0), [(0.36, 2.11, "steel"), (0.36, 2.17, "steel"), (0.31, 2.19, "dark"), (0.31, 2.235, "dark"), (0.0, 2.235, "dark")], 24)
    block(b, (-1.68, -0.95), (-0.30, 0.86), (2.06, 2.20), "gold", 0.03, 0.08)
    for y in (0.0, 0.56):
        with solid(b):
            b.slab([(2.06, -1.55), (2.06, -0.95), (1.62, -0.95)], "y", y - 0.05, y + 0.05, "sand")
    block(b, (-1.12, -0.90), (0.20, 0.62), (2.19, 2.42), "sand", 0.03, 0.02)
    for a, c in (((-1.64, -0.27), (-1.02, -0.27)), ((-1.64, -0.27), (-1.64, 0.82)), ((0.56, 1.10), (0.56, 1.54)), ((0.56, 1.54), (-0.98, 1.54))):
        z = 2.18 if a[0] < -1 else 2.10
        b.tube([(*a, z + 0.15), (*c, z + 0.15)], 0.011, 4, "mast")
        d = math.dist(a, c)
        for i in range(int(d / 0.3) + 1):
            k = i / max(1, int(d / 0.3))
            q = (a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k)
            b.tube([(*q, z), (*q, z + 0.15)], 0.011, 4, "mast")

    b.bone = "masts"
    mast(b, (-1.42, -0.06, 2.19), 5.05, (0.0, 0.0) if not damaged else (-34, 0), True)
    mast(b, (-1.30, 0.28, 2.19), 3.9, (0, 0) if not damaged else (-28, 0))
    mast(b, (-1.52, 0.44, 2.19), 3.5)
    mast(b, (-0.86, 1.24, 2.11), 5.75, (0, 0) if not damaged else (-15, 6), True)
    mast(b, (-0.70, 1.36, 2.11), 4.5)
    mast(b, (-0.46, 1.46, 2.11), 5.25)
    mast(b, (-0.32, 1.50, 2.11), 4.1)


def mast(b, foot, top, lean=(0, 0), arms=False):
    """Thin mast in three pieces. lean: degrees towards the left of the screen and backwards."""
    h = top - foot[2]
    with b.at(loc=foot, rot=(0, 0, 45)), b.at(rot=(lean[1], lean[0], 0)):
        b.box((0, 0, 0.03), (0.12, 0.12, 0.08), "steel", taper=0.015)
        b.tube([(0, 0, 0.04), (0, 0, h * 0.48), (0, 0, h * 0.485), (0, 0, h * 0.78), (0, 0, h * 0.785), (0, 0, h)], [0.034, 0.030, 0.020, 0.018, 0.012, 0.006], 6, "mast", cap=True)
        if arms:
            for z, s in ((0.50, 1), (0.66, -1)):
                b.beam((-0.09 * s, 0, h * z), (0.12 * s, 0, h * z), 0.026, 0.030, "mast")
                with b.at(loc=(0.13 * s, -0.04, h * z), rot=(80, 0, 20 * s)):
                    b.lathe((0, 0, 0), [(0.0, -0.030, "steel"), (0.060, -0.012, "steel"), (0.080, 0.025, "steel"), (0.066, 0.025, "steel"), (0.0, 0.0, "dark")], 8)
            b.box((0, 0, h * 0.58), (0.075, 0.075, 0.13), "steel", floor=True, taper=0.008)


# --- The dish. At rest it looks along -Y; the pose turns it.

BOWL, DEEP, TILT = 1.20, 0.38, 30.0
HANGER = (PIVOT[0], PIVOT[1] - 0.16, 3.58)
BROKEN = {(4, i) for i in (0, 1, 2, 3, 4, 13, 14, 19, 20)} | {(3, i) for i in (0, 1, 2, 3, 13, 20)} | {(2, i) for i in (1, 2, 3)} | {(1, 2)}


def dish(b, damaged):
    from asset_lib import rect

    b.bone = "mount"
    x, y = PIVOT
    # Housing on the turntable, with two cheeks that hold the axle.
    b.lathe((x, y, 0), [(0.29, 2.24, "steel"), (0.29, 2.31, "steel"), (0.24, 2.33, "steel")], 20)
    b.loft([rect(x, y + 0.03, 2.32, 0.30, 0.29, 0.05), rect(x, y + 0.03, 2.66, 0.30, 0.29, 0.05), rect(x, y + 0.05, 2.78, 0.25, 0.22, 0.05)], "gold")
    b.loft([rect(x, y + 0.36, 2.36, 0.20, 0.10, 0.03), rect(x, y + 0.36, 2.70, 0.20, 0.10, 0.03), rect(x, y + 0.34, 2.76, 0.16, 0.07, 0.03)], "sand")
    for s in (-1, 1):
        with b.at(loc=(x, y, 0), mirror=False):
            with solid(b):
                b.slab([(-0.24, 2.42), (0.24, 2.42), (0.24, 2.74), (0.15, 3.34), (0.05, 3.46), (-0.08, 3.44), (-0.15, 3.30), (-0.24, 2.80)], "x", s * 0.36 - 0.055, s * 0.36 + 0.055, "gold")
            with b.at(loc=(s * 0.30, 0.0, 3.27), rot=(0, 90 * s, 0)):
                b.lathe((0, 0, 0), [(0.16, 0.02, "steel"), (0.16, 0.16, "steel"), (0.12, 0.185, "steel"), (0.05, 0.185, "dark"), (0.05, 0.21, "dark"), (0.0, 0.21, "dark")], 14)
    b.tube([(x - 0.34, y, 3.27), (x + 0.34, y, 3.27)], 0.085, 10, "dark")
    b.tube([(x, y + 0.20, 2.74), (x, y + 0.10, 3.20)], 0.055, 8, "steel")
    b.bone = "bowl"
    with b.at(loc=HANGER, rot=(TILT, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.34, "steel"), (0.16, -0.34, "steel"), (0.20, -0.28, "steel"), (0.20, -0.14, "steel"), (0.34, -0.06, "steel"), (0.38, 0.0, "steel")], 14)
        steps = [i / 5 for i in range(6)]
        inner = [(BOWL * s, DEEP * s * s) for s in steps]
        outer = [(r + 0.012 * (r > 0), z - 0.035) for r, z in inner]
        revolve(b, outer, inner, 24, "back", "bowl", "strut", BROKEN if damaged else (), 6, start=math.radians(7.5))
        # Feed: six struts, hub and spike.
        for i in range(6):
            a = math.radians(30 + 60 * i)
            if damaged and i in (0, 5):
                continue
            c, s = math.cos(a), math.sin(a)
            if damaged and i == 3:
                b.tube([(1.15 * c, 1.15 * s, 0.37), (0.72 * c, 0.72 * s, 0.60)], 0.021, 5, "strut", cap=True)
                continue
            b.tube([(1.16 * c, 1.16 * s, 0.36), (0.11 * c, 0.11 * s, 0.90)], 0.021, 5, "strut")
        b.lathe((0, 0, 0), [(0.0, 0.84, "dark"), (0.17, 0.86, "strut"), (0.19, 0.90, "strut"), (0.12, 0.95, "strut"), (0.105, 1.08, "strut"), (0.07, 1.10, "strut"), (0.055, 1.18, "strut"),
                            (0.0, 1.18, "strut")], 14)
        if damaged:
            b.tube([(0, 0, 1.16), (-0.05, 0, 1.26), (-0.42, -0.10, 1.40)], [0.024, 0.020, 0.008], 6, "strut", cap=True)
        else:
            b.tube([(0, 0, 1.16), (0, 0, 2.20)], [0.030, 0.008], 6, "strut", cap=True)
        b.lathe((0, 0, 0), [(0.13, 0.0, "steel"), (0.13, 0.05, "steel"), (0.09, 0.07, "steel"), (0.075, 0.20, "dark"), (0.0, 0.20, "dark")], 14)
    prune(b)


JOINTS_DISH = {"mount": (None, (*PIVOT, 2.24)), "bowl": ("mount", (PIVOT[0], PIVOT[1], 3.27))}
# Degrees from -Y: the sprite goes from the left of the player to straight at them, 15 frames of 4 ticks, and back.
SWING = (6.0, 54.0)


def spin(t):
    share = 0.5 - 0.5 * math.cos(math.tau * t)
    return {"mount": ((0, 0, 0), (0, 0, SWING[0] + (SWING[1] - SWING[0]) * share)), "bowl": ((0, 0, 0), (1.5 * math.sin(math.tau * t), 0, 0))}


def limp(t):
    """The broken one sticks and jerks, and hangs forward."""
    share = 0.5 - 0.5 * math.cos(math.tau * t)
    stuck = share + 0.045 * math.sin(math.tau * share * 3)
    shake = 0.8 * math.sin(math.tau * 9 * t) * math.sin(math.tau * t) ** 2
    return {"mount": ((0, 0, 0), (0, 0, SWING[0] + (SWING[1] - SWING[0]) * stuck + shake * 0.6)), "bowl": ((0, 0, 0), (13 + shake, 0, 0))}


LOOPS = {"dish": (JOINTS_DISH, {"spin": (8.0, spin)}), "dish_damaged": (JOINTS_DISH, {"spin": (10.0, limp)})}


def shape(b, variant):
    if variant.startswith("dish"):
        dish(b, variant == "dish_damaged")
        return
    damaged = variant == "damaged"
    hull(b, damaged)
    if damaged:
        b.bone = "pad"
        rng = random.Random(9)
        for x, y, s, part in ((-0.55, -1.72, 0.12, "gold"), (-0.86, -1.80, 0.10, "team"), (-1.20, -1.76, 0.07, "gold"), (-0.10, -1.36, 0.08, "team"), (0.20, -0.46, 0.13, "gold"),
                              (1.62, -0.55, 0.09, "gold"), (1.74, -0.70, 0.06, "team"), (0.60, -1.84, 0.08, "dome"), (0.12, -0.72, 0.08, "sand")):
            z = 0.045 if -1.4 < y else 0.0
            b.box((x, y, z + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.17)
    prune(b, ("pad",))


def buildup():
    zero = (0, 0, 0)
    return 20, {
        "pad": Bone(zero, disc(1, 2.6)), "bunker": Bone(zero, rise(0.70, 3, 7, spread=0.9)), "box": Bone(zero, rise(0.40, 8, 11)),
        "dome base": Bone(zero, rise(0.34, 4, 8)), "dome": Bone(zero, late(1.30, 7, 13)), "hall": Bone(zero, rise(0.96, 9, 15)),
        "plinth": Bone(zero, late(0.90, 3, 8)), "annex": Bone(zero, late(1.60, 6, 11)), "tower": Bone(zero, late(1.95, 4, 9.5)),
        "cabin": Bone(zero, late(2.45, 4, 10)), "masts": Bone(zero, late(3.65, 7.5, 12))}


def paint(t, variant):
    import numpy as np
    from paint_lib import around, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    p, n = t.p, t.n
    x, y, z = p.T
    # What stands on the pad comes later in the buildup.
    s = t["pad"] & (z > 0.03)
    t.ao[s] = np.where(((x[s] < -0.74) & (y[s] < 1.0)) | ((np.abs(x[s] + 0.3) < 0.75) & (y[s] > -0.6)) | ((x[s] > 0.36) & (x[s] < 1.5) & (y[s] > -0.26) & (y[s] < 1.36))
                       | (np.maximum(np.abs(x[s] - DOME[0]), np.abs(y[s] - DOME[1])) < 0.57) | ((np.abs(x[s] + 0.36) < 0.27) & (y[s] > -1.24)), 1, t.ao[s])
    # Every block has a tone of its own: brown foot, ochre tower, yellow roofs, dark decks, pale dome.
    gold, foot = t["gold"], z < 0.87
    hall_, cabin = foot & (x > 0.36) & (y > -0.30), (z > CABIN - 0.02) & (z < ROOF + 0.02) & (y < 0.33) & (np.abs(x + 0.29) < 0.88)
    sandy(t, gold, (176, 144, 72), 0.65, 1, 0.65)
    sandy(t, gold & foot & ~hall_, (134, 107, 60), 0.70, 1, 0.65)
    sandy(t, gold & hall_, (162, 132, 65), 0.65, 1, 0.65)
    sandy(t, gold & cabin, (196, 163, 80), 0.60, 1, 0.65)
    sandy(t, t["sand"], (190, 158, 86), 0.60, 2, 0.65)
    plaster(t, t["dome"], ((172, 160, 124), (212, 201, 164)), 0.8, 0.7)
    deck = gold & (n[:, 2] > 0.9) & (((np.abs(z - 2.12) < 0.012) & (y > 0.3)) | ((np.abs(z - 2.20) < 0.012) & (x < -0.94)))
    metal(t, deck, rgb(74, 74, 78), 1.0, 0.7, 0.35)
    plaster(t, t["bowl"], ((158, 148, 112), (212, 202, 162)), 0.9, 0.5, 0.8)
    plaster(t, t["back"], ((74, 68, 52), (108, 99, 74)), 1.0, 0.5)
    plaster(t, t["arch"], ((128, 126, 114), (186, 184, 168)), 1.1, 0.9)
    concrete(t, t["pad"], 0.8)
    metal(t, t["steel"], rgb(88, 91, 102), 1.4, 0.5, 0.55)
    metal(t, t["dark"], rgb(34, 34, 39), 1.2, 0.6, 0.5)
    metal(t, t["strut"], rgb(42, 40, 38), 1.0, 0.55, 0.5)
    metal(t, t["mast"], rgb(84, 86, 100), 0.7, 0.5, 0.5)
    team_paint(t, t["team"], 0.85, 0.66)
    # Wear on the owner's plates: runs down the walls, grime in the corners; the tops stay clear.
    s = t["team"]
    grime = 0.6 * step(0.57, 0.66, noise(p[s], (4, 4, 3), 4, 63)) * step(0.80, 0.45, t.ao[s]) + step(0.57, 0.64, noise(p[s], (11, 11, 1.4), 4, 24)) * (np.abs(n[s, 2]) < 0.5)
    t.col[s] *= (1 - 0.50 * np.minimum(grime, 1))[:, None]
    torn(t, t["torn"])
    if variant.startswith("dish"):
        # Radius and angle in the bowl at rest.
        tilt = math.radians(TILT)
        qx, qy, qz = x - HANGER[0], y - HANGER[1], z - HANGER[2]
        u, v = qx, qy * math.cos(tilt) + qz * math.sin(tilt)
        r, a = np.hypot(u, v), np.degrees(np.arctan2(v, u))
        s = t["bowl"]
        # Twelve segments, one ring between them, a darker middle and a little rust under the struts.
        grooves(t, s, np.maximum(line(a[s] * np.radians(1) * r[s], np.maximum(r[s], 0.05) * math.radians(30), 0.014) * (r[s] > 0.44), step(0.012, 0.005, np.abs(r[s] - 0.44))), 0.55, 0.003)
        t.col[s] *= (0.62 + 0.38 * step(0.40, 0.47, r[s]))[:, None] * (1 - 0.30 * step(0.95, 1.14, r[s] + 0.12 * (noise(p[s], 6, 3, 52) - 0.5)))[:, None]
        rust = noise(np.stack([a[s] / 9, r[s] * 2.2, 0 * r[s]], 1).astype(np.float32), 1.0, 4, 53)  # runs outwards from the middle
        t.col[s] = mix(t.col[s], rgb(128, 92, 50), 0.42 * step(0.56, 0.68, rust))
        t.col[s] = mix(t.col[s], rgb(84, 76, 62), 0.40 * step(0.60, 0.67, noise(p[s], 3.2, 4, 51)))
        grooves(t, s, step(1.13, 1.155, r[s]), 0.35, 0.0)
        s = t["back"]
        grooves(t, s, line(a[s] * np.radians(1) * r[s], np.maximum(r[s], 0.05) * math.radians(30), 0.022), 0.5)
        s = t["gold"] & (np.abs(n[:, 0]) > 0.8) & (z > 2.45)
        near = np.abs(np.hypot(y[s] - PIVOT[1], z[s] - 3.27) - 0.19)
        grooves(t, s, step(0.012, 0.005, near), 0.5)
        s = t["gold"] & (z < 2.72) & (np.abs(n[:, 1]) > 0.8)
        grooves(t, s, line(z[s], 0.05, 0.02) * (np.abs(x[s] - PIVOT[0]) < 0.18) * (z[s] > 2.42) * (z[s] < 2.62), 0.7)
        if variant == "dish_damaged":
            wounds(t, t["bowl back gold"], ((1.10, 0.35, 4.2, 0.55, 0.75), (-0.75, 0.3, 4.1, 0.30, 0.7)), 0.8)
        return

    # Windows of the cabin: slanted panes between posts.
    s = t["glass"]
    side = np.abs(n[s, 0]) > 0.7
    along = np.where(side, y[s] + 0.13, x[s] + 0.29)
    post = line(along, 0.21, 0.045)
    high = (z[s] - LEDGE) / (CABIN - LEDGE)
    frame = np.maximum(post, np.maximum(step(0.16, 0.10, high), step(0.93, 0.97, high)))
    t.col[s] = mix(rgb(34, 46, 66), rgb(76, 98, 128), step(0.2, 1.0, high + 0.2 * (noise(p[s], 5, 2, 4) - 0.5)))
    t.col[s] = mix(t.col[s], rgb(84, 74, 52), frame)
    t.rough[s], t.metal[s] = mix(np.full(s.sum(), 0.15, np.float32), 0.7, frame), 0.2
    t.glow[s] = (rgb(26, 40, 62) * 0.8 * (1 - frame)[:, None]) if variant != "damaged" else 0
    t.h[s] += 0.006 * frame
    if variant == "damaged":
        inside = s & (x > -0.14) & (y < 0.12) & (np.abs(n[:, 2]) < 0.6)
        torn(t, inside)
    # Roof of the cabin: one outline around the hatch side, a skylight and a vent.
    s = t["gold"] & (n[:, 2] > 0.9) & (np.abs(z - ROOF) < 0.012) & (y < 0.32)
    near = np.maximum(np.abs(x[s] + 0.29) - 0.68, np.abs(y[s] + 0.13) - 0.36)
    grooves(t, s, step(0.011, 0.004, np.abs(near)), 0.5)
    s = t["sand"] & (z > ROOF + 0.03) & (np.abs(x + 0.59) < 0.2) & (y < 0.12)
    near = np.maximum(np.abs(np.abs(x[s] + 0.59) - 0.085) - 0.055, np.abs(y[s] + 0.12) - 0.13)
    pane = step(0.004, -0.004, near)
    t.col[s] = mix(t.col[s], rgb(22, 27, 36), pane)
    t.rough[s] = mix(t.rough[s], 0.18, pane)
    s = t["sand"] & (z > ROOF + 0.01) & (np.abs(x - 0.14) < 0.09) & (np.abs(y + 0.21) < 0.12)
    grooves(t, s, line(y[s], 0.045, 0.018), 0.7)
    # Warning stripes along the edge of the ledge towards the player.
    s = t["sand"] & (z > 1.915) & (z < LEDGE + 0.002) & (n[:, 2] < 0.3) & ((n[:, 1] < -0.7) | (n[:, 0] > 0.7)) & (y < 0.4)
    along = np.where(np.abs(n[s, 0]) > 0.7, y[s], x[s])
    warn = np.where((((along + z[s]) / 0.10) % 1 < 0.5)[:, None], rgb(214, 172, 40), rgb(28, 26, 24))
    t.col[s] = warn * (0.80 + 0.35 * noise(p[s], 16, 3, 8))[:, None]
    # Shafts and core.
    s = t["steel"] & (np.abs(x - 0.36) < 0.05) & (y > 0.1) & (z > 0.86)
    grooves(t, s, line(z[s], 0.12, 0.020), 0.5)
    s = t["dark"] & (z > 0.9) & (z < 1.85) & (n[:, 1] < -0.8) & (np.abs(x + 0.32) < 0.32) & (y > 0)
    grooves(t, s, line(x[s] + 0.32, 0.10, 0.02), -0.5, -0.004)
    # Plinth: a closed panel on each side, and the ladder of the render on the front.
    s = t["gold"] & (n[:, 1] < -0.8) & (np.abs(x + 0.31) < 0.5) & (z > 0.1) & (z < 0.76) & (y > -0.62) & (y < -0.3)
    rung = line(z[s], 0.058, 0.018) * (np.abs(x[s] - 0.02) < 0.055)
    rail = step(0.010, 0.005, np.abs(np.abs(x[s] - 0.02) - 0.060))
    grooves(t, s, np.maximum(rung, rail), 0.65, -0.004)
    # Bunker: gate between the posts, slats at the other side, number.
    cx, cy = -1.27, -1.01
    s = t["gold"] & (np.abs(x - cx) < 0.235) & (y < -1.4) & (n[:, 1] < -0.8) & (z < 0.335)
    t.col[s] = rgb(70, 66, 60) * (0.85 + 0.3 * noise(p[s], 6, 3, 4))[:, None]
    grooves(t, s, line(z[s], 0.062, 0.016), 0.6)
    s = t["gold"] & (np.abs(x + 0.74) < 0.03) & (n[:, 0] > 0.8) & (z < 0.42) & (y < -0.46)
    mark = stamp(text_mask("01"), (y[s] - cy + 0.03) / 0.26, (z[s] - 0.12) / 0.22)
    t.col[s] = mix(t.col[s], rgb(44, 38, 28), 0.85 * mark * (0.6 + 0.4 * step(0.25, 0.45, noise(p[s], 16, 3, 16))))
    grooves(t, s, line(z[s], 0.050, 0.020) * (np.abs(y[s] - cy + 0.21) < 0.13) * (z[s] > 0.12) * (z[s] < 0.34), 0.75, 0.006)
    # Outlines on the owner's plates.
    for ax, ay, hx, hy, z0 in ((cx, cy, 0.27, 0.27, 0.62), (-0.36, -0.93, 0.17, 0.22, 0.31)):
        s = t["team"] & (np.abs(x - ax) < hx + 0.05) & (np.abs(y - ay) < hy + 0.05) & (z > z0) & (n[:, 2] > 0.9)
        near = np.maximum(np.abs(x[s] - ax) - hx, np.abs(y[s] - ay) - hy)
        grooves(t, s, step(0.012, 0.005, np.abs(near)), 0.45)
    # Plates of the dome: eight sides and two rings.
    dx, dy, dz, r = DOME
    s = t["dome"] & (z > 0.4)
    ang, rad, _ = around(p[s], dx, dy)
    ring = np.minimum(np.abs(z[s] - dz - 0.05), np.abs(z[s] - dz - 0.33))
    grooves(t, s, np.maximum(line(ang + 22.5, 45, 1.6) * (z[s] < dz + 0.33), step(0.009, 0.004, ring)), 0.45, 0.003)
    # Hall: gates with slats, seams of the slabs, vents on the high part.
    s = t["dark"] & (x > 1.47) & (n[:, 0] > 0.8)
    grooves(t, s, line(z[s], 0.055, 0.018), -0.7, -0.004)
    s = t["gold"] & (x > 0.4) & (x < 0.8) & (y < -0.2) & (z < 0.8) & (n[:, 1] < -0.8)
    grooves(t, s, line(z[s], 0.060, 0.026) * (np.abs(x[s] - 0.59) < 0.11) * (z[s] > 0.46) * (z[s] < 0.70), 0.75, 0.006)
    s = t["arch"]
    a = np.degrees(np.arctan2(z[s] * 1.75, y[s] - 0.55))
    grooves(t, s, line(a, 22.5, 1.6), 0.45)
    s = t["steel"] & (z > 0.86) & (z < 0.92) & (x < -1.0) & (n[:, 2] > 0.9)
    near = np.maximum(np.abs(x[s] + 1.38) - 0.28, np.abs(y[s] - 0.32) - 0.52)
    grooves(t, s, step(0.012, 0.005, np.abs(near)), 0.5)
    dirt(t, t["gold sand team arch dark"], 0.18, 0.5)
    if variant == "damaged":
        wounds(t, t["gold sand team pad dome arch"], ((-0.92, -1.42, 0.35, 0.40), (0.25, -0.38, 1.70, 0.42), (0.86, -1.30, 1.15, 0.26, 0.8), (0.98, 0.75, 0.55, 0.36, 0.85), (-0.3, -1.05, 0.25, 0.25, 0.8)), 0.8)
