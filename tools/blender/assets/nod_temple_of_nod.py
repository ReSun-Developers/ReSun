"""Temple of Nod, 4x3 cells: black, charred plates that overlap like the shell of a scorpion. The mouth between its two
jaws opens to +X, the vaults behind it end in long claws; at -X the tail sweeps out of the shell and up to its sting.

After Westwood's renders (slats like burnt leather, toothed linings, bent front edges, fin with its bronze neck and cap)
and the sprite NATMPL (size, places of claws and tail, red bands and panels, sign, order of the buildup). Every vault is a
surface between two arches; slats, bands, plates and the sign are laid on it with place()."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp
from nod_hand_of_nod import rubble, soot, strip, torn, unit, wound

NAME = "nod_temple_of_nod"
FOLDER, ART = "structures/nod", "structures/nod/nod_temple_of_nod_art.tres"
SIZE = {"": 2048, "damaged": 2048, "beacon": 256}
VARIANTS = ("", "damaged", "beacon")
PARTS = ["vault", "nave", "jaw", "lining", "lip", "core", "team", "cell", "strut", "tail", "rib", "neck", "dome", "eye", "seal", "claw", "red", "torn"]
BEVEL = 0.018

SEAL = (0.50, -0.56)  # on the rear vault
DOME = (-3.35, 3.60)
MOUTH = 2.50


# ---- surfaces ------------------------------------------------------------------------------------------------

def arch(s, high, wide, xs, p=2.6, q=0.60):
    """Point of an arch: s from -1 (foot at -Y) over 0 (crown) to 1. xs: x at the shares of `wide` given with it."""
    k = math.sin(abs(s) * math.pi / 2)
    x = float(np.interp(k, [a for a, _ in xs], [b for _, b in xs]))
    return np.array((x, math.copysign(wide * k, s), high * max(0.0, 1 - k ** p) ** q))


# The front edges jump back beside the middle and sweep forward again to the claws.
REAR = ((-2.95, (0.0, 0.18, 0.68, 1.0), (-2.95, -2.92, -2.62, -2.28)), (0.0, (0.0, 0.17, 0.26, 0.48, 0.75, 1.0), (0.24, 0.22, -0.16, -0.12, 0.06, 0.32)))
NAVE = ((-0.6, (0.0, 0.5, 1.0), (-0.60, -0.45, 0.45)), (0.0, (0.0, 0.18, 0.27, 0.50, 0.75, 1.0), (1.36, 1.34, 0.96, 1.00, 1.20, 1.62)))


def rear(v, s):
    """Rear vault from the edge under the tail (0) to its front edge (1)."""
    a = arch(s, 0.90, 2.78, tuple(zip(*REAR[0][1:])), 3.0, 0.5)
    b = arch(s, 1.55, 3.22, tuple(zip(*REAR[1][1:])))
    p = a + (b - a) * v
    p[2] += 0.06 * math.sin(math.pi * v) * (p[2] / 1.3)
    p[1] *= 1 + 0.03 * math.sin(math.pi * v)
    return p


def nave(v, s):
    """Middle vault; its back is under the rear one."""
    a = arch(s, 1.36, 2.72, tuple(zip(*NAVE[0][1:])))
    b = arch(s, 1.31, 3.06, tuple(zip(*NAVE[1][1:])))
    return a + (b - a) * v


CENTRE, LONG, WIDE, HIGH = 1.0, 3.36, 2.26, 1.15


def dome_z(x, y):
    r = math.hypot((x - CENTRE) / LONG, y / WIDE)
    return HIGH * max(0.0, 1 - r ** 1.8) ** 0.72


def jaw(a, c, side=-1):
    """Front vault, one half: a from the edge of the mouth (0) to the back (1), c from the ridge (0) to the ground (1)."""
    rx = mix(MOUTH, 0.62, a)
    t = 0.12 + a * 0.98
    low = math.radians(mix(21.6, 98, a ** 0.85))
    g = np.array((CENTRE + LONG * math.cos(low), WIDE * math.sin(low)))
    u = math.sin(c * math.pi / 2) ** 0.92
    p = np.array((rx, 0.0)) * (1 - u) + g * u
    p[1] += 0.18 * math.sin(math.pi * u) * (1 - a) ** 2  # the mouth is rounder than a wedge
    return np.array((p[0], side * p[1], dome_z(*p)))


def place(surface, a, b, out=0.0, **more):
    """Point on a surface, moved out along its normal, and the normal."""
    e = 0.02
    p = surface(a, b, **more)
    da = surface(min(1, a + e), b, **more) - surface(max(0, a - e), b, **more)
    lo, hi = (max(0, b - e), min(1, b + e)) if surface is jaw else (max(-1, b - e), min(1, b + e))
    n = unit(np.cross(da, surface(a, hi, **more) - surface(a, lo, **more)))
    if np.dot(n, p - np.array((mix(p[0], 0.3, 0.25), 0.0, -0.4))) < 0:
        n = -n
    return p + n * out, n


def quad(b, pts, part, towards):
    """Face through fresh or given vertices that looks along `towards`."""
    vs = [p if hasattr(p, "co") else b.bm.verts.new(p) for p in pts]
    c = [np.array(v.co) for v in vs]
    n = sum(np.cross(c[i] - c[0], c[i + 1] - c[0]) for i in range(1, len(c) - 1))
    return b.face(vs if np.dot(n, towards) > 0 else vs[::-1], part)


def slats(b, surface, cuts, columns, reach, part, step, **more):
    """Skin of long plates beside each other, each one with its front edge lifted over the next. cuts: where the plates
    begin along the first parameter; reach(i, side) gives the parameter at the plate's end, behind and in front."""
    normal = {}
    for i, (v0, v1) in enumerate(zip(cuts, cuts[1:])):
        ends = reach(i)
        rows = []
        for k, c in enumerate(columns):
            low, high = (ends[0], ends[1]) if c <= 0 or surface is jaw else (ends[2], ends[3])
            s0, s1 = c * low, c * high
            p0, n0 = place(surface, v0, s0, 0.0, **more)
            p1, n1 = place(surface, v1, s1, step, **more)
            foot, _ = place(surface, v1, s1, -0.03, **more)
            rows.append(([b.bm.verts.new(q) for q in (p0, p1, foot)], (n0 + n1) / 2, p1 - p0))
        for (p, n, d), (q, m, _) in zip(rows, rows[1:]):
            quad(b, (p[0], q[0], q[1], p[1]), part, n + m)
            quad(b, (p[1], q[1], q[2], p[2]), part, d)
            b._seam(p[0], q[0])
            b._seam(p[2], q[2])
        for (p, n, _), (q, *_r) in ((rows[0], rows[1]), (rows[-1], rows[-2])):
            # Thickness of the plate at its end.
            out = np.array(p[0].co) - np.array(q[0].co)
            deep = [b.bm.verts.new(np.array(v.co) - n * 0.09) for v in p[:2]]
            quad(b, (p[0], p[1], deep[1], deep[0]), "lip", out)
            b._seam(p[0], p[1])


def band(b, surface, columns, v, width, thick, inner, part, tip, turn=0.0, **more):
    """The strong front edge of a vault: a raised band in the owner's colour, its face, and the toothed lining inside.
    columns: second parameter; tip: how the band narrows (one factor per column). turn: how far the lining swings to the
    middle of the building at the claws, where it stands on the ground like a wall."""
    sign = -1 if v > 0.5 else 1  # the way back into the vault
    rows = []
    for c, k in zip(columns, tip):
        p, n = place(surface, v, c, 0.0, **more)
        q, _ = place(surface, max(0, min(1, v + sign * 0.10)), c, 0.0, **more)
        back = unit(q - p)
        w = width * k
        low = 0.0 if surface is rear and v < 0.5 else abs(c) ** 1.5
        wall = unit(back + np.array((0, -math.copysign(turn * low, p[1]), 0)))
        far = p - n * (thick * k + 0.03) * (1 - low) + wall * inner * mix(min(1, 0.35 + 1.6 * k), 1.45, low)
        far[2] = max(far[2], 0.0)
        rows.append(([b.bm.verts.new(x) for x in (p + back * w - n * 0.02, p + back * w * 0.88 + n * 0.050 * (0.4 + 0.6 * k), p + n * 0.062 * (0.4 + 0.6 * k) - back * 0.03,
                                                  p - n * thick * k - back * 0.01, far)], n, back))
    for (p, n, back), (q, *_r) in zip(rows, rows[1:]):
        quad(b, (p[0], q[0], q[1], p[1]), part, back + n)
        quad(b, (p[1], q[1], q[2], p[2]), part, n)
        quad(b, (p[2], q[2], q[3], p[3]), "lining", -back)
        quad(b, (p[3], q[3], q[4], p[4]), "lining", -n)
        for k in (0, 2, 3, 4):
            b._seam(p[k], q[k])
    return rows


def trace(b, surface, points, width, part, height=0.05, steps=5, sink=0.04, **more):
    """Raised strip along a line on a surface."""
    line = []
    for p, q in zip(points, points[1:]):
        line += [mix(np.array(p, float), np.array(q, float), i / steps) for i in range(steps)]
    line.append(np.array(points[-1], float))
    spots = [place(surface, *p, **more) for p in line]
    w = np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(width)), width) if hasattr(width, "__len__") else width
    strip(b, [p for p, _ in spots], [n for _, n in spots], w, height, part, sink=sink, inset=0.3)


def plate(b, surface, corners, part, height=0.05, inset=0.05, cuts=2, **more):
    """Raised plate with any outline on a surface; the outline runs counter-clockwise from outside or not, both work."""
    line = []
    for p, q in zip(corners, corners[1:] + corners[:1]):
        line += [mix(np.array(p, float), np.array(q, float), i / cuts) for i in range(cuts)]
    mid = sum(line) / len(line)
    low = [place(surface, *p, -0.02, **more)[0] for p in line]
    c, n = place(surface, *mid, height, **more)
    turns = sum(np.dot(np.cross(np.array(p) - c, np.array(q) - c), n) for p, q in zip(low, low[1:] + low[:1]))
    if turns < 0:
        line, low = line[::-1], low[::-1]
    top = []
    for p in line:
        q, _k = place(surface, *p, height, **more)
        top.append(q + unit(c - q) * inset)
    rows = [[b.bm.verts.new(p) for p in ring] for ring in (low, top)]
    hub = b.bm.verts.new(c)
    m = len(line)
    for i in range(m):
        j = (i + 1) % m
        b.face((rows[0][i], rows[0][j], rows[1][j], rows[1][i]), part)
        b.face((rows[1][i], rows[1][j], hub), part)


# ---- parts ---------------------------------------------------------------------------------------------------

def core(b):
    """Dark body under the vaults; it is what one sees between the claws."""
    b.bone = "core"
    xs = (-2.80, -2.60, -2.0, -1.0, 0.0, 0.9, 1.7)
    high, wide = (0.40, 0.72, 0.98, 1.14, 1.12, 0.96, 0.66), (0.9, 1.45, 2.00, 2.22, 2.20, 1.92, 1.30)
    rings = []
    for x, h, w in zip(xs, high, wide):
        rings.append([(x, w * math.sin(a), h * math.cos(a) ** 0.8 if math.cos(a) > 1e-6 else 0.0) for a in np.linspace(math.pi / 2, -math.pi / 2, 11)])
    b.loft(rings, "core", floor=True)


def mouth(b, damaged):
    """Inside of the mouth: a dark wall with a slit of light, and two pairs of thin pincers."""
    b.bone = "core"
    b.loft([[(x, -1.35, 0.0), (x, 1.35, 0.0), (x, 1.05, 0.74), (x, -1.05, 0.74)] for x in (1.72, 1.95)], "core")
    b.box((1.97, 0, 0.40), (0.05, 0.42, 0.60), "claw", floor=True)
    b.box((1.995, 0, 0.40), (0.03, 0.07, 0.48), "red", floor=True)
    b.bone = "mouth"
    for s in (-1, 1):
        for k, (x, r, w) in enumerate(((2.55, 0.66, 0.100), (2.92, 0.50, 0.085))):
            pts, last = [], 6
            for i in range(last + 1):
                a = math.radians(mix(28, 98, i / last))
                pts.append((x + 0.24 * i / last, s * (0.10 + r * math.sin(a)), (0.74 - 0.12 * k) * math.sin(math.radians(mix(88, 3, i / last)))))
            b.tube(pts, [w * q for q in (0.9, 1.05, 1.05, 0.95, 0.8, 0.55, 0.12)], 6, "claw", cap=True)
        b.beam((1.8, s * 0.30, 0.68), (3.02, s * 0.20, 0.62), 0.09, 0.08, "claw")


def jaws(b, damaged):
    b.bone = "jaws"
    rng = np.random.default_rng(4)
    cuts = [0.0, 0.075, 0.16, 0.25, 0.34, 0.43, 0.52, 0.61, 0.71, 0.82, 0.92, 1.0]
    for side in (-1, 1):
        stop = [1.0] * 11
        if damaged and side > 0:  # the broken tip
            stop = [0.66, 0.74, 0.78, 0.90, 0.94] + stop[5:]

        def reach(i):
            e = stop[i] - (0.0 if stop[i] == 1.0 else 0.06 * rng.random())
            return e, e if stop[i] == 1.0 else e + 0.05

        slats(b, jaw, cuts, np.linspace(0.02, 1, 10), reach, "jaw", 0.030, side=side)
        far = 0.66 if stop[0] < 1 else 1.0
        line = np.linspace(0.0, far, 10)
        band(b, jaw, line, 0.0, 0.085, 0.11, 0.95, "team" if side > 0 else "lip", np.interp(line, (0, 0.2, 0.75, 1), (0.9, 1, 0.85, 0.12)), 0.85, side=side)
        trace(b, jaw, [(0.50, 0.12), (0.47, 0.34), (0.46, 0.62)], (0.05, 0.075, 0.05), "team", 0.055, 4, side=side)
        trace(b, jaw, [(0.46, 0.63), (0.45, 0.97)], (0.06, 0.05), "strut", 0.055, 3, side=side)
    # The keel over the mouth.
    keel = [(1.02, dome_z(1.02, 0) + 0.06), (1.60, dome_z(1.60, 0) + 0.075), (2.12, dome_z(2.12, 0) + 0.075), (MOUTH + 0.10, dome_z(MOUTH, 0) + 0.03)]
    rings = [[(x, w, z - 0.14), (x, w, z), (x, w * 0.80, z + 0.045), (x, -w * 0.80, z + 0.045), (x, -w, z), (x, -w, z - 0.14)] for (x, z), w in zip(keel, (0.25, 0.24, 0.215, 0.19))]
    b.loft(rings, "cell")


CELLS = (((0.20, 0.33), (0.52, 0.29), (0.70, 0.42), (0.55, 0.56), (0.24, 0.52)), ((0.60, 0.26), (0.80, 0.29), (0.82, 0.46), (0.74, 0.40)), ((0.28, 0.60), (0.46, 0.63), (0.48, 0.72), (0.34, 0.72)),
         ((0.58, 0.62), (0.74, 0.50), (0.84, 0.62), (0.86, 0.80), (0.64, 0.75)), ((0.30, 0.07), (0.50, 0.08), (0.60, 0.21), (0.26, 0.22)))
GIRDERS = (((0.16, 0.262), (0.55, 0.25), (0.86, 0.225)), ((0.555, 0.25), (0.72, 0.46), (0.53, 0.60), (0.18, 0.56)), ((0.71, 0.46), (0.84, 0.54)), ((0.53, 0.60), (0.56, 0.76)), ((0.46, 0.04), (0.56, 0.25)))


def ends(shape_, seed):
    """Lengths of the slats: long at the claw, short over the openings between the claws, never two alike."""
    rng = np.random.default_rng(seed)
    cache = {}

    def reach(i):
        if i not in cache:
            a, c = shape_[i], shape_[i + 1]
            j = rng.uniform(-0.045, 0.045, 4)
            free = lambda v, k: v if v >= 0.985 else min(0.97, v + k)  # noqa: E731
            cache[i] = (free(a, j[0]), free(c, j[1]), free(a, j[2]), free(c, j[3]))
        return cache[i]
    return reach


def edge(b, surface, wide):
    """Front edge of a vault from claw to claw, with its red band and the lining."""
    line = np.array([-1.0, -0.94, -0.86, -0.76, -0.64, -0.52, -0.40, -0.28, -0.175, -0.115, 0.0, 0.115, 0.175, 0.28, 0.40, 0.52, 0.64, 0.76, 0.86, 0.94, 1.0])
    band(b, surface, line, 1.0, wide, 0.13, 0.62, "team", np.interp(np.abs(line), (0, 0.115, 0.175, 0.3, 0.7, 1), (0.95, 0.95, 0.8, 1.0, 0.75, 0.18)), 0.9)


COLUMNS = np.array([-1.0, -0.92, -0.82, -0.70, -0.56, -0.42, -0.30, -0.19, -0.11, 0.0, 0.11, 0.19, 0.30, 0.42, 0.56, 0.70, 0.82, 0.92, 1.0])


def middle(b, damaged):
    b.bone = "nave"
    slats(b, nave, [0.0, 0.18, 0.34, 0.50, 0.64, 0.77, 0.89, 0.985], COLUMNS, ends([0.76, 0.73, 0.70, 0.71, 0.90, 0.985, 0.99, 0.995], 3), "nave", 0.030)
    for m in (-1, 1):
        for poly in CELLS:
            plate(b, nave, [(v, m * s) for v, s in poly], "cell", 0.062)
        for line in GIRDERS:
            trace(b, nave, [(v, m * s) for v, s in line], 0.080, "strut", 0.105, 3)
        # The claw carries a second band behind the edge.
        trace(b, nave, [(0.80, m * 0.66), (0.86, m * 0.82), (0.93, m * 0.975)], (0.05, 0.11, 0.05), "team", 0.065, 4)
    edge(b, nave, 0.17)
    plate(b, nave, [(0.20, -0.045), (0.90, -0.065), (0.90, 0.065), (0.20, 0.045)], "strut", 0.10, 0.03)


# Outline of the sign's plate, as paint_lib.NOD_FRAME (paint_lib cannot be imported in Blender).
SHIELD = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))
SPOKES = (((0.10, 0.80), 0.07), ((0.18, 0.60), 0.06), ((0.68, 0.78), 0.075), ((0.90, 0.34), 0.07), ((0.70, 0.13), 0.075), ((0.24, 0.19), 0.07), ((0.06, 0.42), 0.06))


# Towards the game camera, and what is to the right on its screen.
CAMERA, SCREEN = np.array((0.612372, -0.612372, 0.5)), np.array((0.707107, 0.707107, 0.0))
LEAN, SPIN = 3.5, 13.0


def sign_frame():
    """Middle of the sign, its normal, right and up, for the side at -Y. The shell is nearly flat there, so the plate leans
    a little towards the camera and is turned on the shell half way towards upright on the screen."""
    p, n = place(rear, *SEAL)
    a, r = math.radians(LEAN), math.radians(SPIN)
    n = n * math.cos(a) + np.cross(unit(np.cross(n, CAMERA)), n) * math.sin(a)
    level = unit(np.cross((0, 0, 1), n))
    side = level * math.cos(r) + np.cross(n, level) * math.sin(r)
    return p, n, side, np.cross(n, side)


def back(b, damaged):
    b.bone = "rear"
    cuts = [0.0, 0.10, 0.21, 0.32, 0.43, 0.54, 0.64, 0.74, 0.83, 0.92, 0.985]
    slats(b, rear, cuts, COLUMNS, ends([0.995, 0.96, 0.84, 0.78, 0.75, 0.74, 0.75, 0.86, 0.975, 0.99, 0.995], 9), "vault", 0.032)
    edge(b, rear, 0.13)
    for m in (-1, 1):
        for (v, s), w in SPOKES:
            a, z = np.array((SEAL[0], m * -SEAL[1])), np.array((v, m * s))
            start = 0.55 if damaged and m < 0 and v < 0.9 else 0.10
            trace(b, rear, [mix(a, z, start), mix(a, z, mix(start, 1, 0.5)), z], (w, w * 0.9, w * 0.6), "strut", 0.055, 3)
        line = np.linspace(0.12, 1.0, 9)
        band(b, rear, m * line, 0.0, 0.11, 0.08, 0.30, "team", np.interp(line, (0, 0.5, 1), (0.8, 1, 0.2)))
        if damaged and m < 0:
            continue
        # The sign of the Brotherhood on a plate of its own shape.
        p, n, side, up = sign_frame()
        rings = []
        for k, out in ((1.0, -0.17), (1.0, 0.095), (0.94, 0.12)):
            rings.append([tuple((p + side * (x / 100 - 0.5) * 1.16 * k - up * (y / 100 - 0.5) * 1.16 * k + n * out) * (1, -m, 1)) for x, y in SHIELD])
        with_order = [r if m > 0 else r[::-1] for r in rings]
        b.loft(with_order, "seal", floor=False)
    # Spine from the tail to the front edge.
    plate(b, rear, [(0.42, -0.06), (0.92, -0.075), (0.92, 0.075), (0.42, 0.06)], "strut", 0.085, 0.04)


# The tail between its front, a hollow curve from the crown of the shell to the neck, and its back, which leaves the shell
# over the rear edge and bulges out before it stands up. Both are Bezier curves in the plane y = 0, as (x, z).
FRONT = ((-1.20, 1.30), (-2.45, 1.60), (-2.92, 2.20), (-3.17, 2.98))
REAR_LINE = ((-1.70, 0.50), (-3.05, 0.52), (-3.86, 1.30), (-3.55, 2.90))
# Its segments: share of the way, size, part of the piece that starts there. Each one swells to its end like a scorpion's.
SEGMENTS = [(0.0, 0.98, "tail"), (0.17, 1.0, "tail"), (0.32, 1.02, "team"), (0.32, 1.11, "team"), (0.395, 1.09, "team"), (0.395, 0.95, "tail"), (0.49, 1.01, "tail"), (0.49, 0.94, "tail"), (0.575, 1.0, "team"),
            (0.575, 1.11, "team"), (0.64, 1.09, "team"), (0.64, 0.95, "tail"), (0.735, 1.02, "tail"), (0.735, 0.94, "tail"), (0.835, 1.02, "tail"), (0.835, 0.93, "tail"), (0.93, 1.0, "tail"), (1.0, 0.90, "tail")]


def bezier(line, t):
    k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
    return np.array([sum(w * q[i] for w, q in zip(k, line)) for i in (0, 1)])


def tail_point(t, a, size=1.0):
    """Skin of the tail: a in degrees, 90 at its front, 0 and 180 on its flanks, -90 at its back."""
    f, r = bezier(FRONT, t), bezier(REAR_LINE, t)
    wide = float(np.interp(t, (0, 0.3, 0.55, 0.8, 1), (0.40, 0.46, 0.385, 0.28, 0.225))) * size
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    k = (abs(c) ** 2.5 + abs(s) ** 2.5) ** -0.4
    x, z = (f + r) / 2 + (f - r) / 2 * size * k * s
    return np.array((x, wide * k * c, z))


def tail(b, damaged):
    b.bone = "tail"
    around = [360 / 14 * i for i in range(14)]
    # Seen from the end it grows to, +Y is on the left.
    b.loft([[tuple(tail_point(t, a, k)) for a in around][::-1] for t, k, _ in SEGMENTS], [q for *_, q in SEGMENTS[:-1]], floor=False)
    # Long ribs that follow the curve along its back, each with its own end.
    for a, t0, t1 in ((-14, 0.42, 0.90), (-36, 0.36, 0.985), (-60, 0.30, 0.94), (-90, 0.30, 0.99)):
        for m in (1, -1) if a > -90 else (1,):
            pts = [tail_point(mix(t0, t1, i / 9), a, 1.01) for i in range(10)]
            mids = [np.array((*(bezier(FRONT, mix(t0, t1, i / 9)) + bezier(REAR_LINE, mix(t0, t1, i / 9))) / 2, 0))[[0, 2, 1]] for i in range(10)]
            flip = np.array((1, m, 1))
            strip(b, [p * flip for p in pts], [unit(p * flip - q) for p, q in zip(pts, mids)], [mix(0.13, 0.085, i / 9) for i in range(10)], 0.055, "rib")
    x, z = DOME
    b.lathe((x, 0, 0), [(0.190, 2.50, "neck"), (0.175, 2.86, "neck"), (0.205, 2.875, "neck"), (0.205, 2.93, "neck"), (0.150, 2.95, "neck"), (0.140, 3.38, "neck"), (0.20, 3.44, "dome"), (0.295, 3.50, "dome"), (0.325, 3.565, "dome"),
                        (0.300, 3.575, "eye"), (0.300, 3.635, "eye"), (0.325, 3.645, "dome"), (0.290, 3.72, "dome"), (0.18, 3.785, "dome"), (0, 3.80, "dome")], 16)
    for a, r in ((-155, 0.055), (-88, 0.022), (88, 0.022), (155, 0.055)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.beam((x + 0.215 * c, 0.215 * s, 2.78), (x + 0.185 * c, 0.185 * s, 3.47), r * 1.6, r * 1.6, "tail")
    # The sting: a dark blade that goes on in the curve of the back, and the thin mast that bends over the cap.
    b.loft([[(cx - w, -0.145, z), (cx + w, -0.145, z), (cx + w, -0.055, z), (cx - w, -0.055, z)] for cx, z, w in
            ((-3.56, 2.50, 0.10), (-3.635, 2.80, 0.12), (-3.675, 3.10, 0.105), (-3.68, 3.38, 0.075), (-3.655, 3.64, 0.03))], "tail", floor=False)
    b.tube([(-3.68, -0.10, 3.25), (-3.66, -0.10, 3.62), (-3.61, -0.10, 3.86), (-3.52, -0.10, 4.03), (-3.40, -0.10, 4.12), (-3.27, -0.10, 4.13)], [0.040, 0.036, 0.034, 0.036, 0.032, 0.010], 6, "neck", cap=True)


def beacon(b):
    """Band of light in the slit of the cap; only one side of it shines."""
    b.bone = "beacon"
    x, _ = DOME
    b.lathe((x, 0, 0), [(0.309, 3.576, "eye"), (0.309, 3.634, "eye"), (0.302, 3.635, "eye")], 24)


HOLES = ((0.40, -0.55, 0.62), (0.78, 0.17, 0.46))  # v, s and size


def shape(b, variant):
    if variant == "beacon":
        beacon(b)
        return
    damaged = variant == "damaged"
    core(b)
    mouth(b, damaged)
    jaws(b, damaged)
    middle(b, damaged)
    back(b, damaged)
    if damaged:
        b.bone = "rear"
        for (v, s, r), away, seed in zip(HOLES, ((0.1, 0.75, -0.6), (0, 0, -1)), (3, 7)):
            p, _ = place(rear, v, s)
            wound(b, tuple(p), r, 0.20, ("vault", "strut"), seed=seed, away=away, squash=(1.3, 1.0, 0.85), cuts=2)
    tail(b, damaged)
    if damaged:
        b.bone = "jaws"
        rubble(b, ((2.75, -2.40, 0.34, "team"), (2.35, -2.62, 0.17, "jaw"), (3.35, -2.10, 0.20, "jaw"), (-1.75, -2.80, 0.22, "vault"), (-1.25, -2.88, 0.15, "vault"), (-0.70, -2.82, 0.17, "strut"),
                   (3.95, 1.55, 0.18, "jaw"), (3.30, 1.95, 0.15, "jaw"), (0.95, -2.85, 0.13, "team")), seed=5)
        with b.at(loc=(3.55, 1.95, 0.10), rot=(4, 0, 34)):
            b.loft([[(-0.36, -0.20, -0.1), (0.05, -0.26, -0.1), (0.42, 0.05, -0.1), (0.10, 0.05, -0.1), (-0.30, 0.10, -0.1)], [(-0.34, -0.12, 0.10), (0.03, -0.17, 0.12), (0.40, 0.05, -0.04), (0.08, 0.02, 0.13), (-0.30, 0.06, 0.12)]], "jaw", floor=False)


def swing(t):
    """The light runs along the slit to one side, goes out behind the dome and comes back."""
    return {"beacon": ((0, 0, 0), (0, 0, -95 * math.cos(math.tau * t) + 25))}


# 16 frames at 900 / 350 ticks.
LOOPS = {"beacon": ({"beacon": (None, (DOME[0], 0, DOME[1]))}, {"swing": (2.74, swing)})}


def buildup():
    """The tail comes up behind while the vaults grow from the mouth to the back, each over the one before."""
    def grow(depth, start, stop, small=0.25):
        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(small, 1, ramp(f, start, stop, "smooth"))
            return (0, 0, -depth * (1 - ramp(f, start, stop, "smooth"))), 0, (s, mix(0.80, 1, ramp(f, start, stop)), 1)
        return pose

    table = {"tail": Bone((-3.2, 0, 0), lambda f: ((0, 0, -4.0 * (1 - ramp(f, 0.6, 15.5, "smooth"))), 0, (1, 1, 1)))}
    table["mouth"] = Bone((2.6, 0, 0), late(0.9, 1.0, 3.5))
    table["jaws"] = Bone((2.4, 0, 0), late(1.45, 2.6, 7.0))
    table["core"] = Bone((1.6, 0, 0), grow(1.4, 4.0, 8.5, 0.35))
    table["nave"] = Bone((1.9, 0, 0), grow(1.3, 7.5, 11.5))
    table["rear"] = Bone((0.4, 0, 0), grow(1.5, 10.5, 14.5))
    return 17, table


# ---- paint ---------------------------------------------------------------------------------------------------

def paint(t, variant):
    from nod_tick_tank import sign
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    if variant == "beacon":
        a = np.degrees(np.arctan2(y, x - DOME[0]))
        on = step(26, 8, np.abs((a + 45 + 180) % 360 - 180))
        t.col[:], t.rough[:] = rgb(26, 26, 34), 0.3
        t.col[:] = mix(t.col, rgb(190, 196, 240), on)
        t.glow[:] = rgb(150, 160, 255) * on[:, None]
        return

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    def charred(sel, across, along, shade=1.0, worn=1.0):
        """Plates like burnt leather: black, split along their length, brown where the crust is rubbed off.
        across, along: metres over and along the slats."""
        q = np.stack([across, along, np.zeros_like(across)], 1).astype(np.float32)
        rib = noise(q, (13.0, 1.3, 1), 4, 61)
        crust = noise(q, (5.0, 1.0, 1), 4, 62)
        fine = noise(p[sel], 26, 3, 63)
        big = noise(p[sel], 0.9, 3, 64)
        c = mix(rgb(24, 23, 24), rgb(66, 62, 60), step(0.30, 0.72, rib) * (0.55 + 0.45 * big)) * shade
        brown = mix(rgb(84, 62, 42), rgb(134, 104, 70), fine)
        c = mix(c, brown, worn * 0.70 * step(0.50, 0.66, 0.82 * crust + 0.18 * fine))
        c = mix(c, rgb(150, 120, 86), 0.85 * worn * t.edge[sel] * step(0.36, 0.54, fine))
        c = mix(c, rgb(12, 12, 13), 0.75 * step(0.60, 0.15, t.ao[sel]))
        split = step(0.36, 0.28, rib)
        t.col[sel] = c * (0.82 + 0.36 * fine)[:, None]
        groove(sel, split, 0.5, 0.010)
        t.h[sel] += 0.010 * crust + 0.003 * fine
        t.rough[sel] = 0.50 + 0.3 * crust
        t.metal[sel] = 0.12

    arc = np.arctan2(y, z + 0.6) * 2.1
    for name, shade in (("vault", 1.20), ("nave", 0.95)):
        s = t[name]
        charred(s, x[s] + 0.10 * np.abs(y[s]), arc[s], shade, 1.25)
    s = t["vault"]  # The crown is nearly black.
    t.col[s] *= (1 - 0.55 * step(1.2, 0.5, np.abs(y[s]) + 0.6 * (noise(p[s], 1.8, 4, 12) - 0.5)))[:, None]
    s = t["jaw"]
    fan = np.arctan2(np.abs(y[s]), MOUTH - 0.4 - x[s])
    charred(s, fan * 1.9 + 3 * np.sign(y[s]), np.hypot(y[s], x[s] - MOUTH + 0.4), 1.15)
    s = t["vault nave jaw"]
    dust = step(0.38, 0.0, z[s] + 0.35 * (noise(p[s], 4, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(128, 104, 74), 0.45 * dust)
    # Linings: pale teeth on black, as under Westwood's front edges.
    s = t["lining"]
    metal(t, s, rgb(138, 130, 118), 0.8, 0.5, 0.35)
    tooth = np.where(np.abs(n[s, 2]) > 0.45, y[s], arc[s])
    groove(s, step(0.45, 0.75, np.abs((tooth / 0.105) % 1 - 0.5) * 2), 0.72, 0.012)
    t.col[s] *= (0.45 + 0.8 * noise(p[s], 7, 3, 71))[:, None]
    metal(t, t["lip"], rgb(74, 66, 58), 1.6, 0.5, 0.35)
    s = t["core"]
    metal(t, s, rgb(17, 17, 19), 0.3, 0.55, 0.3)
    groove(s, line(x[s], 0.30, 0.03), 0.5, 0.008)
    # Bands made of short tiles; the panels between the girders are darker and dirtier.
    for name, shade, chips in (("team", 0.66, 0.72), ("cell", 0.46, 0.70)):
        s = t[name]
        team_paint(t, s, shade, chips)
        grime = noise(p[s], (3.0, 3.0, 3.0), 4, 81)
        t.col[s] *= (0.70 + 0.45 * step(0.25, 0.62, grime))[:, None]
    s = t["team"]
    run = np.where(x[s] < -1.2, z[s], np.where(np.abs(y[s]) > 2.2, z[s], y[s]))
    groove(s, line(run, 0.13, 0.016), 0.42, 0.005)
    s = t["cell"]
    groove(s, line(np.where(np.abs(y[s]) < 0.35, x[s], arc[s]), 0.16, 0.014), 0.30, 0.004)
    s = t["strut"]
    charred(s, x[s] * 1.7, y[s] * 1.7, 0.95)
    # Tail: polished black with bright runs, ribbed plates behind, the neck of pale bronze.
    s = t["tail"]
    metal(t, s, rgb(38, 37, 40), 1.6, 0.36, 0.6)
    # Fine rings across it, square to the curve.
    way = np.linspace(0, 1, 200)
    mids = np.array([(bezier(FRONT, k) + bezier(REAR_LINE, k)) / 2 for k in way])
    ahead = np.gradient(mids, axis=0)
    share = np.zeros(s.sum())
    for i in range(0, s.sum(), 40000):
        q = np.stack([x[s][i:i + 40000], z[s][i:i + 40000]], 1)
        share[i:i + 40000] = way[np.argmin(np.abs(((q[:, None] - mids[None]) * ahead[None]).sum(2)) + 0.02 * ((q[:, None] - mids[None]) ** 2).sum(2), axis=1)]
    groove(s, line(share + 0.02, 0.0817, 0.008) * (z[s] < 2.95), 0.45, 0.003)
    t.col[s] *= (0.85 + 0.9 * step(0.45, 0.75, noise(p[s], (5, 5, 1.1), 3, 92)))[:, None]
    s = t["rib"]
    metal(t, s, rgb(48, 46, 47), 1.8, 0.34, 0.5)
    s = t["neck"]
    metal(t, s, rgb(166, 142, 104), 1.0, 0.42, 0.5)
    a = np.degrees(np.arctan2(y[s], x[s] - DOME[0]))
    groove(s, line(a, 36, 9) * (np.hypot(x[s] - DOME[0], y[s]) < 0.30), 0.62, 0.008)
    t.col[s] *= (0.55 + 0.7 * noise(p[s], (8, 8, 2), 3, 91))[:, None]
    s = t["dome"]
    metal(t, s, rgb(50, 47, 46), 1.4, 0.30, 0.6)
    a = np.degrees(np.arctan2(y[s], x[s] - DOME[0]))
    groove(s, line(a, 22.5, 5), 0.5, 0.008)
    s = t["eye"]
    t.col[s], t.rough[s] = rgb(20, 20, 30), 0.2
    t.glow[s] = rgb(10, 10, 30)
    metal(t, t["claw"], rgb(56, 48, 42), 1.8, 0.4, 0.5)
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(205, 40, 28), rgb(255, 40, 22), 0.3
    s = t["seal"]
    metal(t, s, rgb(26, 25, 26), 1.2, 0.5, 0.3)
    c, k, side, up = sign_frame()
    for m in (-1, 1):
        d = p[s] * np.array((1, -m, 1), np.float32) - c.astype(np.float32)
        u, v = d @ side.astype(np.float32) * -m, d @ up.astype(np.float32)
        here = (y[s] * m > 0) & (d @ k.astype(np.float32) > 0.05)
        sign(t, s, u, v, 1.085, here * 1.0, 0.5)
    t.col[s] *= (1 - 0.30 * t.team[s])[:, None]
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.42, 0.55, 0.9) + (0.2, 0, 0.6)) * t["vault nave jaw team strut cell"] * step(0.46, 0.55, noise(p, 0.8, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        spots = [(place(rear, v, s)[0], r * 1.6) for v, s, r in HOLES] + [(jaw(0.0, 0.70, 1), 0.65)]
        for c, r in spots:
            soot(t, c, r)
