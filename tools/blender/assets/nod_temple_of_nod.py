"""Temple of Nod, 4x3 cells: a black shell of three vaults that push over each other like the armour of a scorpion. The mouth between its two
jaws opens to +X, the vaults behind it end in claws; at -X the tail sweeps out of the shell and up to its sting.

Layout, claws, tail and red panels from the sprite NATMPL (traced), living armour, linings, neck and cap from Westwood's fly-around. A vault is one
smooth surface between two arches, as a function of two numbers; ribs, bands and the sign are laid on it with place(), and the painter finds the
same two numbers again for every texel with where(). Plates are paint."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp

NAME = "nod_temple_of_nod"
FOLDER, ART = "structures/nod", "structures/nod/nod_temple_of_nod_art.tres"
SIZE = {"": 2048, "damaged": 2048, "beacon": 256}
VARIANTS = ("", "damaged", "beacon")
PARTS = ["vault", "nave", "jaw", "lining", "lip", "core", "team", "keel", "strut", "tail", "rib", "neck", "dome", "eye", "seal", "claw", "red", "edge", "torn", "beam", "bone", "shade"]
AO_IN_COLOUR, DOUBLE = 0.0, True
BEVEL = 0.012
SHARP = 32.0

AXIS = 0.12  # the building stands a little to +Y in its cells, as in the sprite
SEAL = (0.58, -0.515)  # the sign, on the rear vault
DOME = (-3.49, 3.68)  # x and height of the light in the cap


# ---- surfaces: every one takes numbers or arrays ---------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def curve(k, ks, xs):
    """Smooth line through the points (ks, xs)."""
    ks, xs = np.array(ks), np.array(xs)
    d = np.diff(xs) / np.diff(ks)
    m = np.concatenate([d[:1], (d[:-1] + d[1:]) / 2, d[-1:]])
    i = np.clip(np.searchsorted(ks, k, "right") - 1, 0, len(ks) - 2)
    w = ks[i + 1] - ks[i]
    t = (k - ks[i]) / w
    return xs[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * w * t * (1 - t) ** 2 + xs[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * w * t * t * (t - 1)


def arch(s, high, wide, ks, xs, p, q, far=0.0, back=0.0):
    """Point of an arch: s from -1 (foot at -Y) over 0 (crown) to 1. ks, xs: x at some shares of `wide`. The far claws of the sprite reach a little
    further than the near ones: far, back: how much more they reach out (share of `wide`) and how far their foot stands back (m)."""
    k = np.sin(np.abs(s) * math.pi / 2)
    y = np.copysign(wide * k, s) * np.where(np.asarray(s) > 0, 1 + far * k ** 2, 1)
    return np.stack([curve(k, ks, xs) - np.where(np.asarray(s) > 0, back * k ** 4, 0), y + AXIS, high * np.maximum(0.0, 1 - k ** p) ** q], -1)


def span(a, c, v):
    return a + (c - a) * np.asarray(v, float)[..., None]


INSET = (0.085, 0.125)  # half width of the inset in both front edges, inside and at the edge, as second number of the vaults


def step_back(v, s, deep):
    """The front edges of both vaults jump back beside the crown; the sides of the inset are straight and lean outwards."""
    return deep * np.interp(np.abs(s), INSET, (1.0, 0.0)) * np.clip((v - 0.62) / 0.38, 0, 1)


def rear(v, s):
    """Rear vault from the edge under the tail (0) to its front edge (1). The front edges of both vaults jump back at the crown."""
    v, s = np.broadcast_arrays(np.asarray(v, float), np.asarray(s, float))
    p = span(arch(s, 0.80, 2.77, (0.0, 0.5, 0.75, 0.9, 1.0), (-3.12, -2.68, -2.31, -2.20, -2.36), 2.775, 0.20),
             arch(s, 1.79, 3.26, (0.0, 0.2, 0.5, 0.75, 1.0), (0.41, 0.36, -0.12, -0.07, 0.33), 1.8, 0.59, 0.055), v)
    p[..., 2] += 0.05 * np.sin(math.pi * v) * p[..., 2]
    p[..., 0] -= step_back(v, s, 0.66) + 0.13 * v * np.interp(-s, (0.0, 0.125, 0.33), (0.0, 1.0, 0.0))  # its near corner stands back a little
    return p


def nave(v, s):
    """Middle vault; its back is under the rear one."""
    v, s = np.broadcast_arrays(np.asarray(v, float), np.asarray(s, float))
    p = span(arch(s, 1.42, 2.72, (0.0, 0.5, 1.0), (-0.75, -0.60, 0.30), 2.4, 0.55),
             arch(s, 1.48, 2.92, (0.0, 0.2, 0.5, 0.75, 1.0), (1.60, 1.55, 1.02, 1.09, 1.66), 1.69, 0.594, 0.065, 0.24), v)
    p[..., 0] -= step_back(v, s, 0.64)
    return p


CENTRE, LONG, WIDE, HIGH = 1.90, 2.27, 2.06, 1.07
MOUTH = 2.26


def dome_z(x, y):
    return HIGH * np.maximum(0.0, 1 - np.hypot((x - CENTRE) / LONG, y / WIDE) ** 2.26) ** 0.767


def jaw(a, c, side=-1):
    """Front vault, one half: a from the edge of the mouth (0) to the back (1, and on to 1.35 under the middle vault), c from the ridge (0) to the ground (1)."""
    a, c = np.broadcast_arrays(np.asarray(a, float), np.asarray(c, float))
    low = np.radians(mix(22.0 if side < 0 else 27.0, 98.0, a ** 0.85))
    u = np.sin(c * math.pi / 2) ** 1.4
    x = mix(MOUTH, 0.62, a) * (1 - u) + (CENTRE + LONG * np.cos(low)) * u
    y = WIDE * np.sin(low) * u + 0.27 * np.sin(math.pi * u) * (1 - a) ** 2  # the mouth is rounder than a wedge
    full = np.clip((a - 0.55) / 0.55, 0, 1) ** 2 * (3 - 2 * np.clip((a - 0.55) / 0.55, 0, 1))  # its back fills the arch of the middle vault
    return np.stack([x, side * y * (1 + 0.20 * full) + AXIS, dome_z(x, y) * (1 + 0.13 * full)], -1)


def ridge(a, c):
    """The second number of a jaw, pushed aside near the ridge: 0 is the edge of the sunk strip (0.21 m from the axis)."""
    a, c = np.broadcast_arrays(np.asarray(a, float), np.asarray(c, float))
    lo, hi = np.zeros(a.shape), np.full(a.shape, 0.30)
    for _ in range(24):
        at = (lo + hi) / 2
        far = jaw(a, at, 1)[..., 1] - AXIS > 0.21
        lo, hi = np.where(far, lo, at), np.where(far, at, hi)
    return np.where(c < 0.30, lo + c * (0.30 - lo) / 0.30, c)


def place(surface, a, c, out=0.0, **more):
    """Points on a surface, moved out along the normal, and the normals."""
    e, low, top = (0.01, 0.0, 1.4) if surface is jaw else (0.01, -1.0, 1.0)
    a, c = np.broadcast_arrays(np.asarray(a, float), np.asarray(c, float))
    p = surface(a, c, **more)
    da = surface(np.minimum(top, a + e), c, **more) - surface(np.maximum(0, a - e), c, **more)
    dc = surface(a, np.minimum(1, c + e), **more) - surface(a, np.maximum(low, c - e), **more)
    n = np.cross(da, dc)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    n = np.where((np.sum(n * (p - np.stack([p[..., 0] - 0.1, p[..., 1] * 0 + AXIS, p[..., 2] * 0 - 0.4], -1)), -1) < 0)[..., None], -n, n)
    return p + n * out, n


# How far down a vault reaches: to the ground at its claws, less between them.
REACH = {"rear": ((0.0, 0.05, 0.12, 0.22, 0.41, 0.60, 0.69, 0.76, 1.0), (1.0, 1.0, 0.92, 0.81, 0.785, 0.82, 0.91, 1.0, 1.0)),
         "nave": ((0.0, 0.35, 0.45, 0.53, 0.60, 1.0), (0.82, 0.83, 0.86, 0.93, 1.0, 1.0))}


def reach(surface, v):
    return np.interp(v, *REACH[surface.__name__]) if surface is not jaw else np.ones_like(np.asarray(v, float))


# ---- building with them --------------------------------------------------------------------------------------

def quad(b, vs, part, towards):
    """Face through vertices that looks along `towards`."""
    c = [np.array(v.co) for v in vs]
    n = sum(np.cross(c[i] - c[0], c[i + 1] - c[0]) for i in range(1, len(c) - 1))
    return b.face(vs if np.dot(n, towards) > 0 else vs[::-1], part)


def sheet(b, rows, normals, part, flip=False):
    """Skin through a grid of points."""
    vs = [[b.bm.verts.new(p) for p in row] for row in rows]
    for i in range(len(vs) - 1):
        for k in range(len(vs[0]) - 1):
            n = normals[i][k] + normals[i + 1][k + 1]
            quad(b, (vs[i][k], vs[i + 1][k], vs[i + 1][k + 1], vs[i][k + 1]), part(i, k) if callable(part) else part, -n if flip else n)
    return vs


def vault(b, surface, along, across, part, cut=None, **more):
    """The skin and the thickness of its lower ends. cut(a, c): limits c, for broken ends."""
    a, c = np.meshgrid(along, across, indexing="ij")
    c = c * reach(surface, a)
    if cut:
        c = cut(a, c)
    if surface is jaw:
        c = ridge(a, c)
    p, n = place(surface, a, c, **more)
    vs = sheet(b, p, n, part)
    for k in (0, len(across) - 1) if surface is not jaw else (len(across) - 1,):
        inner = 1 if k == 0 else k - 1
        for i in range(len(along) - 1):
            deep = [b.bm.verts.new(p[j, k] - n[j, k] * 0.10) for j in (i, i + 1)]
            quad(b, (vs[i][k], vs[i + 1][k], deep[1], deep[0]), "team" if surface is rear and along[i] < 0.2 else "lip", p[i, k] - p[i, inner])
            b._seam(vs[i][k], vs[i + 1][k])


def lining(b, surface, along, across, deep, part="lining", fall=None, **more):
    """Inner side of a vault: one looks at it through the openings on the far side. fall: how deep the front face of the edge hangs, per column; the
    lining begins there, so that nothing stays open between them."""
    a, c = np.meshgrid(along, across, indexing="ij")
    if surface is rear:  # its openings look away from the player
        c = c * reach(surface, a)
    if surface is jaw:
        c = ridge(a, c)
    p, n = place(surface, a, c, **more)
    d = np.broadcast_to(np.asarray(deep, float).reshape(-1, 1, 1), p.shape[:2] + (1,))
    if fall is not None:
        d = d.copy()
        d[0, :, 0] = fall
    p = p - n * d
    p[..., 2] = np.maximum(p[..., 2], 0.0)
    sheet(b, p, n, part, flip=True)


def edge(b, surface, across, v, part, fall, gap=None, **more):
    """The end of a vault: its skin just ends, and one sees its thickness. part: one name or one per column; fall: how high that face is, per column;
    gap: (from, to) in the second number where it is broken away."""
    back = -1 if v > 0.5 else 1
    p, n = place(surface, v, across, **more)
    d = unit(place(surface, v + back * 0.06, across, **more)[0] - p)
    low = p - n * np.broadcast_to(fall, len(across))[:, None]
    rows = [[b.bm.verts.new(np.maximum(q, (-9, -9, 0.0))) for q in row] for row in (p, low, low + d * 0.05)]
    for i, (c0, c1) in enumerate(zip(across, across[1:])):
        if gap and c0 >= gap[0] - 1e-6 and c1 <= gap[1] + 1e-6:
            continue
        for k, look in enumerate((-d[i] - d[i + 1], -n[i])):
            quad(b, (rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]), part if isinstance(part, str) else part[i], look)
    for k in (0, 1):
        for i in range(len(across) - 1):
            b._seam(rows[k][i], rows[k][i + 1])


def smooth_line(points, steps):
    out = []
    for p, q in zip(points, points[1:]):
        out += [mix(np.array(p, float), np.array(q, float), i / steps) for i in range(steps)]
    return np.array(out + [np.array(points[-1], float)])


def rib(b, surface, points, width, part, height=0.075, steps=4, sink=0.04, **more):
    """Bevelled band along a line on a surface."""
    line = smooth_line(points, steps)
    p, n = place(surface, line[:, 0], line[:, 1], **more)
    w = np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(width)), width) if hasattr(width, "__len__") else np.full(len(line), width)
    strip(b, p, n, w, height, part, sink)


def strip(b, p, n, w, height, part, sink=0.04):
    rows = []
    for i in range(len(p)):
        d = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]
        side = unit(np.cross(n[i], d)) * w[i] / 2
        rows.append([p[i] - side - n[i] * sink, p[i] - side * 0.62 + n[i] * height, p[i] + side * 0.62 + n[i] * height, p[i] + side - n[i] * sink])
    vs = [[b.bm.verts.new(np.maximum(q, (-9, -9, 0))) for q in row] for row in rows]
    for lo, hi in zip(vs, vs[1:]):
        for k in range(3):
            b.face((lo[k + 1], lo[k], hi[k], hi[k + 1]), part)
        for k in (0, 3):
            b._seam(lo[k], hi[k])
    b.face(vs[0], part)
    b.face(vs[-1][::-1], part)


def tear(b, first, part, centre, size, seed, middle, thick=0.075, cuts=2, turn=0.0):
    """Breaks a hole through the thin skin made since face number `first`: straight, sharp corners, and the thickness of the plate all round.
    centre, size: metres (size: radius along x, y, z, turned by `turn` degrees about z); middle: a point under the skin. What shows in the hole is what stands below."""
    import bmesh
    from mathutils import Vector

    bm, rng = b.bm, np.random.default_rng(seed)
    c, r = np.array(centre, float), np.array(size, float)
    spikes = rng.uniform(0.72, 1.22, 11)
    cs, sn = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def dist(co):
        d = np.array(co) - c
        d = np.array((cs * d[0] + sn * d[1], cs * d[1] - sn * d[0], d[2])) / r
        way = math.atan2(d[2] + 0.4 * d[1], d[0]) / math.tau * 11
        return float(np.linalg.norm(d)) / mix(spikes[int(way // 1) % 11], spikes[int(way // 1 + 1) % 11], way % 1)

    def mine():
        bm.faces.ensure_lookup_table()
        return [f for f in bm.faces[first:] if f[b.part] == b.ids[part] and min(dist(f.calc_center_median()), *(dist(v.co) for v in f.verts)) < 1.35]

    for _ in range(cuts):
        edges = {e for f in mine() for e in f.edges if e.calc_length() > 0.16}
        bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in mine() if len(f.verts) > 3])
    gone = [f for f in mine() if dist(f.calc_center_median()) < 1]
    inside = set(gone)
    for _ in range(2):  # no single teeth
        more = {f for g in inside for e in g.edges for f in e.link_faces if f not in inside and f[b.part] == b.ids[part] and sum(any(h in inside for h in x.link_faces) for x in f.edges) > 1}
        inside |= more
    border = [e for e in dict.fromkeys(e for f in inside for e in f.edges) if sum(f in inside for f in e.link_faces) == 1 and len(e.link_faces) == 2]
    down = {}
    for v in dict.fromkeys(v for e in border for v in e.verts):
        v.normal_update()
        way = (Vector(middle) - v.co).normalized()
        d = -v.normal if v.normal.dot(way) < 0 else v.normal
        out = (v.co - Vector(c))
        out = (out - d * out.dot(d)).normalized()
        v.co += out * float(rng.uniform(-0.05, 0.03))
        down[v] = bm.verts.new(v.co + d * thick * float(rng.uniform(0.8, 1.5)) + out * -0.02)
    for e in border:
        f = next(f for f in e.link_faces if f not in inside)
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, down[p], down[q]), "torn")
        b._seam(p, q)
    bmesh.ops.delete(bm, geom=list(inside), context="FACES")


def rubble(b, spots, seed=3):
    """Broken pieces of plate on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        turned, h = math.tau * rng.random(), s * rng.uniform(0.28, 0.5)
        line = [(math.cos(turned + math.tau * i / 5) * s * 0.55 * k, math.sin(turned + math.tau * i / 5) * s * 0.36 * k) for i, k in enumerate(rng.uniform(0.7, 1.2, 5))]
        lean = rng.uniform(-0.5, 0.5, 2)
        b.prism([(x + u, y + v, -0.02) for u, v in line], [(x + u * 0.86, y + v * 0.86, h + lean[0] * u + lean[1] * v) for u, v in line], part)


# ---- parts ---------------------------------------------------------------------------------------------------

def core(b):
    """Dark body under the vaults; it is what one sees between the claws and in the wounds."""
    b.bone = "core"
    xs = (-2.80, -2.66, -2.40, -2.0, -1.4, -0.7, 0.0, 0.6, 1.1, 1.5)
    high, wide = (0.36, 0.54, 0.68, 0.80, 0.92, 1.02, 1.05, 1.0, 0.85, 0.62), (0.9, 1.35, 1.68, 1.95, 2.08, 2.15, 2.14, 2.02, 1.76, 1.30)
    rings = []
    for x, h, w in zip(xs, high, wide):
        rings.append([(x, AXIS + w * math.sin(a), h * math.cos(a) ** 0.8 if math.cos(a) > 1e-6 else 0.0) for a in np.linspace(math.pi / 2, -math.pi / 2, 17)])
    b.loft(rings, "core", floor=True)
    # The openings between the vaults are black. That black comes with the vaults: before, the core is a bright shell.
    for bone, lo, hi in (("rear", -1.45, 0.30), ("nave", 0.30, 1.50)):
        b.bone = bone
        at = [lo, *(x for x in xs if lo < x < hi), hi]
        rows, looks = [], []
        for x in at:
            h, w = np.interp(x, xs, high) + 0.02, np.interp(x, xs, wide) + 0.02
            rows.append([(x, AXIS + w * math.sin(a), h * max(math.cos(a), 0) ** 0.8) for a in np.linspace(math.pi / 2, -math.pi / 2, 13)])
            looks.append([np.array((0.0, math.sin(a), math.cos(a))) for a in np.linspace(math.pi / 2, -math.pi / 2, 13)])
        sheet(b, rows, looks, "shade")


def mouth(b):
    """Inside of the mouth: a dark wall with a slit of light, and two pairs of pincers."""
    b.bone = "core"
    b.loft([[(x, AXIS - 1.25, 0.0), (x, AXIS + 1.25, 0.0), (x, AXIS + 0.95, 0.74), (x, AXIS - 0.95, 0.74)] for x in (1.55, 1.85)], "core")
    b.box((1.87, AXIS, 0.38), (0.05, 0.42, 0.58), "claw", floor=True)
    b.box((1.895, AXIS, 0.38), (0.03, 0.09, 0.46), "red", floor=True)
    b.bone = "mouth"
    for s in (-1, 1):
        for k, (x, r, w) in enumerate(((2.40, 0.64, 0.130), (2.80, 0.52, 0.115))):
            pts, last = [], 7
            for i in range(last + 1):
                a = math.radians(mix(28, 98, i / last))
                pts.append((x + 0.24 * i / last, AXIS + s * (0.08 + r * math.sin(a)), (0.76 - 0.10 * k) * math.sin(math.radians(mix(88, 3, i / last)))))
            b.tube(pts, [w * q for q in (0.9, 1.05, 1.05, 1.0, 0.9, 0.75, 0.52, 0.25)], 7, "claw", cap=True)
        b.beam((1.7, AXIS + s * 0.26, 0.70), (2.92, AXIS + s * 0.20, 0.64), 0.11, 0.10, "claw")


SUNK = 0.085  # depth of the red strip in the ridge
JAW_RIB = [(0.51, 0.14), (0.61, 0.31), (0.66, 0.49), (0.68, 0.62)]
JAW_ACROSS = np.array([0.0, 0.09, 0.19, 0.30, 0.41, 0.52, 0.63, 0.74, 0.84, 0.93, 1.0])
LOST = 0.70  # the far jaw ends here in the damaged one


def jaws(b, damaged):
    along = np.array([0.0, 0.05, 0.15, 0.24, 0.34, 0.45, 0.57, 0.70, 0.85, 1.02, 1.35])
    for side in (-1, 1):
        b.bone = "jaw" + "+-"[side < 0]
        across, last = JAW_ACROSS, 1.0
        cut = None
        if damaged and side > 0:
            ragged = np.array([0.0, 0.06, -0.05, 0.07, 0.02, 0.15, 0.30, 0.30, 0.30, 0.30, 0.30])
            cut = lambda a, c: np.minimum(c, np.minimum(1, LOST + np.interp(a, along, ragged)) * c / np.maximum(c.max(1, keepdims=True), 1e-6))  # noqa: E731
            last = LOST
        vault(b, jaw, along, across, (lambda i, k: "team" if side < 0 and i == 0 and k < 3 else "jaw"), cut, side=side)
        if side > 0:
            lining(b, jaw, np.concatenate([[0.02], along[1:]]), np.linspace(0, last, 9), (0.115,) * len(along), fall=np.interp(np.linspace(0, last, 9), (0, 0.75, 1), (0.11, 0.09, 0.03)), side=1)
        line = ridge(0.0, JAW_ACROSS * last)
        edge(b, jaw, line, 0.0, ["team" if side > 0 or c < 0.30 else "strut" for c in JAW_ACROSS[1:]], np.interp(JAW_ACROSS * last, (0, 0.75, 1), (0.13, 0.10, 0.03)), side=side)
    b.bone = "jaw+"  # closes the ridge with the last half: the red strip that lies deeper and runs out to the edge of the mouth
    line = np.stack([jaw(along, ridge(along, 0.0), -1), jaw(along, 0.0, 1), jaw(along, ridge(along, 0.0), 1)], 1)
    up = np.broadcast_to((0.0, 0.0, 1.0), line.shape)
    low = line - (0, 0, SUNK)
    sheet(b, low, up, "keel")
    for k, look in ((0, (0, 1, 0)), (2, (0, -1, 0))):
        sheet(b, np.stack([line[:, k], low[:, k]], 1), np.broadcast_to(look, (len(low), 2, 3)), "keel")
    sheet(b, np.stack([line[:, 0], low[:, 0]], 1), np.broadcast_to((0, -1, 0), (len(low), 2, 3)), "lining")  # seen while the jaw is up
    sheet(b, np.stack([low[0], low[0] - (0, 0, 0.15)]), np.broadcast_to((1, 0, 0), (2, 3, 3)), "team")  # its end between the jaws
    sheet(b, line - (0, 0, SUNK + 0.03), up, "lining", flip=True)  # one sees it from below while the jaw swings up


# Thin dark bars between the red panels of the middle vault, on both sides.
RIBS = (((0.02, 0.385), (0.40, 0.47), (0.985, 0.127)), ((0.40, 0.47), (0.40, 0.83)), ((0.02, 0.60), (0.40, 0.47)), ((0.02, 0.135), (0.965, 0.096)))
ACROSS = np.array([-1.0, -0.95, -0.89, -0.82, -0.74, -0.66, -0.57, -0.48, -0.40, -0.35, -0.30, -0.24, -0.18, -INSET[1], -INSET[0], 0.0])
ACROSS = np.concatenate([ACROSS, -ACROSS[-2::-1]])
INSIDE = ACROSS[ACROSS > -0.2]
# How high the front face of the edges is.
FALL = {"nave": ((0, 0.3, 0.6, 1), (0.20, 0.18, 0.12, 0.06)), "rear": ((0, 0.3, 0.6, 1), (0.25, 0.24, 0.17, 0.08))}


def middle(b, damaged):
    b.bone = "nave"
    vault(b, nave, (0.0, 0.18, 0.35, 0.45, 0.53, 0.60, 0.80, 1.0), ACROSS, "nave")
    for m in (-1, 1):
        for line in RIBS:
            rib(b, nave, [(v, m * s) for v, s in line], 0.065, "bone", 0.022, 5)
    lining(b, nave, (0.978, 0.80, 0.60, 0.40, 0.10), INSIDE, (0.115, 0.125, 0.13, 0.13, 0.13), fall=np.interp(np.abs(INSIDE), *FALL["nave"]))
    edge(b, nave, ACROSS, 1.0, "team", np.interp(np.abs(ACROSS), *FALL["nave"]))


# The sign is oriented as the player asked: half way between lying straight on the shell and standing upright on the screen.
SIGN = np.array(((-0.12975, -0.53840, 0.83264), (0.99113, -0.04619, 0.12458), (-0.02862, 0.84142, 0.53962)))  # normal, right, up
SIGN_WIDE = 1.10
# Outline of its plate, as paint_lib.NOD_FRAME (paint_lib cannot be imported in Blender).
SHIELD = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))
# Thin black cables hold it: they run from its corners to the edges of the vault, in the two numbers of the rear vault.
CABLES = (((0.62, -0.40), (0.99, -0.205)), ((0.70, -0.44), (0.99, -0.33)), ((0.46, -0.42), (0.005, -0.455)), ((0.36, -0.55), (0.045, -0.78)),
          ((0.63, -0.62), (0.82, -0.99)), ((0.47, -0.64), (0.58, -0.80)))
WOUND = (0.42, -0.535)  # a long level gash that parts the claw from the vault
HANGING = ((0.03, -0.24), (0.26, -0.29), (0.47, -0.335), (0.66, -0.36), (0.84, -0.37), (0.985, -0.405))  # torn edge over it
BITE = (-0.40, -0.24)  # where the front edge of the rear vault is broken away


def back(b, damaged):
    b.bone = "rear"
    first = len(b.bm.faces)
    vault(b, rear, (0.0, 0.05, 0.12, 0.22, 0.33, 0.46, 0.60, 0.69, 0.76, 0.88, 1.0), ACROSS, "vault")
    if damaged:
        middle_ = (-1.2, AXIS, 0.2)
        tear(b, first, "vault", rear(*WOUND), (1.04, 0.36, 0.42), 5, middle_, turn=45)
        tear(b, first, "vault", rear(0.97, sum(BITE) / 2) + (0.0, 0, 0), (0.52, 0.42, 0.40), 11, middle_)
        # Arched frames that carry the shell show in the holes; one is broken.
        for v, s0, s1, bend in ((0.36, -0.78, -0.36, 0.05), (0.62, -0.66, -0.34, -0.06), (0.80, -0.55, -0.10, 0.0)):
            s = np.linspace(s0, s1, 8)
            p, n = place(rear, v + bend * np.sin(np.linspace(0, 5, 8)), s, -0.24)
            strip(b, p, n, np.full(8, 0.065), 0.035, "beam", 0.035)
        q = np.array(smooth_line(HANGING, 3))
        p, n = place(rear, q[:, 0], q[:, 1], 0.02 + 0.03 * np.abs(np.sin(np.arange(len(q)) * 1.7))[:, None])
        strip(b, p, n, 0.13 + 0.025 * np.sin(np.arange(len(q)) * 2.3), 0.03, "team", 0.03)
    lining(b, rear, (0.985, 0.86, 0.72, 0.56, 0.36), INSIDE, (0.115, 0.125, 0.13, 0.13, 0.13), fall=np.interp(np.abs(INSIDE), *FALL["rear"]))
    edge(b, rear, ACROSS, 1.0, "team", np.interp(np.abs(ACROSS), *FALL["rear"]), gap=BITE if damaged else None)
    edge(b, rear, ACROSS[3:-3], 0.0, "lip", 0.10)
    n, side, up = SIGN
    for m in (-1, 1):
        if damaged and m < 0:
            continue
        for line in CABLES:
            q = np.array(smooth_line([(v, -m * c) for v, c in line], 5))
            p, up_ = place(rear, q[:, 0], q[:, 1])
            p[-1] += unit(p[-1] - p[-2]) * 0.03 - up_[-1] * 0.025  # over the edge and down
            strip(b, p, up_, np.full(len(p), 0.036), 0.028, "bone", 0.02)
        rings = [[tuple((side * (x / 100 - 0.5) * SIGN_WIDE * k - up * (y / 100 - 0.5) * SIGN_WIDE * k + n * out) * (1, -m, 1) + rear(SEAL[0], -m * SEAL[1])) for x, y in SHIELD]
                 for k, out in ((1.0, -0.20), (1.0, 0.095), (0.94, 0.12))]
        b.loft([r if m > 0 else r[::-1] for r in rings], "seal", floor=False)


# The tail has three sections that come out of each other and step down to the roof. Each is the space between two Bezier curves in the plane of the
# axis, as (x, z): its ridge and its foot, from its lower end (0) up; then its half width there. The two upper ones begin with a red arch, the tall one is one
# black body from its heel to the collar; the lowest one comes up out of the building, its lower end stays under the roof.
HOODS = {"tall": (((-2.80, 2.33), (-3.00, 2.50), (-3.17, 2.74), (-3.25, 2.98)), ((-2.80, 0.72), (-3.45, 0.22), (-3.93, 0.75), (-3.70, 2.95)), (0.41, 0.385, 0.30, 0.235)),
         "middle": (((-2.27, 1.87), (-2.44, 1.93), (-2.62, 2.02), (-2.95, 2.20)), ((-2.27, 0.86), (-2.44, 0.86), (-2.62, 0.86), (-2.95, 0.84)), (0.395, 0.37, 0.345, 0.325)),
         "small": (((-1.50, 1.30), (-1.80, 1.54), (-2.05, 1.70), (-2.45, 1.78)), ((-1.50, 0.80), (-1.80, 0.90), (-2.10, 0.95), (-2.45, 0.95)), (0.30, 0.31, 0.32, 0.31))}
# The arch, from its opening up: share of the way, size, part of the piece that starts there.
RIM = [(0.10, 0.80, "core"), (0.0, 0.82, "team"), (0.0, 1.05, "team"), (0.14, 1.05, "team")]


def bezier(line, t):
    t = np.asarray(t, float)
    return sum(w[..., None] * np.array(q) for w, q in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), line))


def tail_point(hood, t, a, size=1.0):
    """Skin of a hood: a in degrees, 90 at its ridge, 0 and 180 on its flanks, -90 at its foot."""
    ridge_, foot, wide = HOODS[hood]
    f, r = bezier(ridge_, t), bezier(foot, t)
    wide = float(np.interp(t, (0, 0.4, 0.75, 1), wide)) * size
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    k = (abs(c) ** 2.5 + abs(s) ** 2.5) ** -0.4
    x, z = (f + r) / 2 + (f - r) / 2 * size * k * s
    return np.array((x, wide * k * c + AXIS, z))


def tail(b):
    b.bone = "tail"
    around = [-90 + 360 / 20 * i for i in range(20)]
    for hood, rings in (("tall", RIM + [(t, 1.0, "tail") for t in (0.14, 0.27, 0.40, 0.53, 0.66, 0.79, 0.90, 1.0)]),
                        ("middle", RIM + [(t, 1.0, "tail") for t in (0.14, 0.35, 0.60, 1.0)]),
                        ("small", [(t, 1.0, "tail") for t in (0.0, 0.25, 0.5, 0.75, 1.0)])):
        # Seen from the end it grows to, +Y is on the left.
        b.loft([[tuple(tail_point(hood, t, a, k)) for a in around][::-1] for t, k, _ in rings], [q for *_, q in rings[:-1]], cap=hood != "middle")
    # The red beam that carries it goes on backwards from its heel and down to the ground.
    b.bone = "foot"
    b.beam((-3.50, AXIS, 0.72), (-4.05, AXIS, 0.17), 0.34, 0.22, "team")
    b.box((-4.10, AXIS, 0.12), (0.34, 0.48, 0.24), "team", floor=True, taper=0.05)
    b.bone = "tail"
    x, z = DOME
    at = z - 3.60
    b.lathe((x, AXIS, at), [(0.195, 2.42, "neck"), (0.180, 2.80, "neck"), (0.215, 2.82, "neck"), (0.215, 2.89, "neck"), (0.160, 2.91, "neck"), (0.150, 3.36, "neck"), (0.21, 3.42, "dome"), (0.310, 3.48, "dome"), (0.345, 3.55, "dome"),
                            (0.318, 3.565, "eye"), (0.318, 3.635, "eye"), (0.345, 3.65, "dome"), (0.310, 3.73, "dome"), (0.19, 3.80, "dome"), (0, 3.82, "dome")], 18)
    # The sting goes on in the curve of the back and bends over the cap.
    blade = ((-3.54, 2.55, 0.12, 0.10), (-3.60, 2.90, 0.125, 0.10), (-3.72, 3.20, 0.115, 0.08), (-3.85, 3.45, 0.095, 0.06), (-3.87, 3.70, 0.075, 0.05), (-3.80, 3.93, 0.060, 0.045), (-3.68, 4.08, 0.050, 0.040), (-3.54, 4.14, 0.030, 0.025))
    rings = []
    for i, (cx, cz, w, h) in enumerate(blade):
        d = np.subtract(blade[min(i + 1, 7)][:2], blade[max(i - 1, 0)][:2])
        d = d / np.linalg.norm(d)
        u, v = d[1] * w, -d[0] * w  # across the blade, in the plane of the axis
        y = AXIS - 0.05
        rings.append([(cx - u, y, cz - v), (cx, y - h, cz), (cx + u, y, cz + v), (cx, y + h, cz)])
    b.loft(rings, ["rib"] * 5 + ["neck"] * 2, floor=False)


def beacon(b):
    """Band of light in the slit of the cap; only one side of it shines."""
    b.bone = "beacon"
    x, z = DOME
    b.lathe((x, AXIS, z - 3.60), [(0.327, 3.566, "eye"), (0.327, 3.634, "eye"), (0.320, 3.635, "eye")], 24)


def fallen(b):
    """The tip of the far jaw, broken off, on the ground beside it."""
    b.bone = "jaw+"
    with b.at(loc=(3.60, 1.98, 0.39), rot=(68, 0, 24)):
        a, c = np.meshgrid((0.0, 0.10, 0.22, 0.32), np.linspace(0.0, 1.0, 5), indexing="ij")
        low = LOST + 0.04 + np.array((0.05, -0.04, 0.05, 0.02))[:, None]
        p, n = place(jaw, a, low + (1 - low) * c, side=1)
        o = p.reshape(-1, 3).mean(0) * (1, 1, 0)
        sheet(b, p - o, n, "jaw")
        sheet(b, p - n * 0.10 - o, n, "lining", flip=True)
        for i in range(3):
            for k in (0, 4):
                quad(b, [b.bm.verts.new(q - o) for q in (p[i, k], p[i + 1, k], p[i + 1, k] - n[i + 1, k] * 0.10, p[i, k] - n[i, k] * 0.10)], "torn", p[i, k] - p[i, 2])
        for k in range(4):
            quad(b, [b.bm.verts.new(q - o) for q in (p[0, k], p[0, k + 1], p[0, k + 1] - n[0, k + 1] * 0.10, p[0, k] - n[0, k] * 0.10)], "team", p[0, k] - p[2, k])
            quad(b, [b.bm.verts.new(q - o) for q in (p[3, k], p[3, k + 1], p[3, k + 1] - n[3, k + 1] * 0.10, p[3, k] - n[3, k] * 0.10)], "torn", p[3, k] - p[1, k])


def shape(b, variant):
    if variant == "beacon":
        beacon(b)
        return
    damaged = variant == "damaged"
    core(b)
    mouth(b)
    jaws(b, damaged)
    middle(b, damaged)
    back(b, damaged)
    tail(b)
    if damaged:
        fallen(b)
        b.bone = "core"
        rubble(b, ((2.55, -2.05, 0.36, "team"), (2.95, -1.75, 0.20, "jaw"), (3.10, 1.55, 0.22, "jaw"), (-1.75, -2.72, 0.26, "vault"), (-1.30, -2.88, 0.17, "vault"), (-0.75, -2.90, 0.22, "strut"),
                   (3.75, 1.25, 0.16, "jaw"), (0.90, -2.90, 0.15, "team"), (-2.05, -2.90, 0.14, "torn")), seed=5)


def swing(t):
    """The light runs along the slit to one side, goes out behind the dome and comes back."""
    return {"beacon": ((0, 0, 0), (0, 0, -95 * math.cos(math.tau * t) + 25))}


# 16 frames at 900 / 350 ticks.
LOOPS = {"beacon": ({"beacon": (None, (DOME[0], AXIS, DOME[1]))}, {"swing": (2.74, swing)})}


def buildup():
    """The tail comes up behind; the jaws swing up out of the ground and close over the pincers; then the vaults grow, each over the one before."""
    def grow(depth, start, stop, small=0.25):
        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(small, 1, ramp(f, start, stop, "smooth"))
            return (0, 0, -depth * (1 - ramp(f, start, stop, "smooth"))), 0, (s, mix(0.62, 1, ramp(f, start, stop)), 1)
        return pose

    def close(side):
        return lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 1.6 else ((0, 0, -2.3 * (1 - ramp(f, 1.6, 3.0, "smooth"))), side * math.radians(-86) * (1 - ramp(f, 2.4, 7.4, "smooth")), (1, 1, 1))

    table = {"tail": Bone((-3.3, AXIS, 0), lambda f: ((0, 0, -4.1 * (1 - ramp(f, 0.6, 15.5, "smooth"))), 0, (1, 1, 1)))}
    table["foot"] = Bone((-3.6, AXIS, 0), late(0.4, 0.5, 2.5))
    table["mouth"] = Bone((2.6, AXIS, 0), late(0.9, 1.0, 3.5))
    for name, side in (("jaw-", -1), ("jaw+", 1)):
        table[name] = Bone((2.0, AXIS + side * WIDE, 0), close(side), axis="X")
    table["core"] = Bone((2.0, AXIS, 0), lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 0.9 else ((0, 0, -1.0 * (1 - ramp(f, 0.9, 3.4, "smooth"))), 0,
                         (mix(0.40, 1, ramp(f, 2.0, 7.0, "smooth")), mix(0.72, 1, ramp(f, 1.4, 4.4)), 1)))
    table["nave"] = Bone((-0.4, AXIS, 0), grow(1.3, 7.5, 11.5))
    table["rear"] = Bone((0.4, AXIS, 0), grow(1.8, 10.5, 14.5))
    return 17, table


def where(p, surface, most=1.0, **more):
    """The two numbers of the place on a surface that lies nearest to each point."""
    from scipy.spatial import cKDTree

    low = 0.0 if surface is jaw else -1.0
    a, c = np.meshgrid(np.linspace(0, most, 160), np.linspace(low, 1, 400), indexing="ij")
    g = surface(a, c, **more)
    _, i = cKDTree(g.reshape(-1, 3)).query(p, workers=8)
    a, c = a.ravel()[i], c.ravel()[i]
    e = 0.004
    for _ in range(2):
        q = surface(a, c, **more)
        da, dc = (surface(a + e, c, **more) - q) / e, (surface(a, np.minimum(1, c + e), **more) - surface(a, np.maximum(low, c - e), **more)) / (2 * e)
        d = p - q
        a = np.clip(a + np.clip(np.sum(d * da, -1) / np.maximum(np.sum(da * da, -1), 1e-6), -0.01, 0.01), 0, most)
        c = np.clip(c + np.clip(np.sum(d * dc, -1) / np.maximum(np.sum(dc * dc, -1), 1e-6), -0.01, 0.01), low, 1)
    return a, c


def line_distance(p, surface, lines, mirror=True, **more):
    """Metres from points to lines on a surface, on both sides of the building."""
    from scipy.spatial import cKDTree

    spots = []
    for line in lines:
        q = smooth_line(line, 60)
        for m in (1, -1) if mirror else (1,):
            spots.append(surface(q[:, 0], m * q[:, 1], **more))
    return cKDTree(np.concatenate(spots)).query(p, workers=8)[0]


def in_sight(p, bin_=0.03, near=0.12):
    """Which texels the player's camera sees in the finished building."""
    ahead = np.array((math.cos(math.radians(30)) / math.sqrt(2), -math.cos(math.radians(30)) / math.sqrt(2), 0.5))
    right = np.array((1, 1, 0)) / math.sqrt(2)
    u, v, d = p @ right, p @ np.cross(ahead, right), p @ ahead
    i, k = (np.round((q - q.min()) / bin_).astype(int) for q in (u, v))
    front = np.full((i.max() + 1, k.max() + 1), -99.0)
    np.maximum.at(front, (i, k), d)
    return d > front[i, k] - near


def sign(t, s, right, up, width):
    """The Brotherhood's sign on the texels s: black shield, frame and tail in the owner's colour. right, up: metres from its middle."""
    from paint_lib import mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    n = 512
    mark, shield = (f(n * 4).reshape(n, 4, n, 4).mean((1, 3)) for f in (nod_emblem, nod_shield))
    p, u, v = t.p[s], right / width, up / width
    chips = 1 - 0.8 * step(0.66, 0.72, noise(p, 30, 3, 55)) * step(0.50, 0.62, noise(p, 3, 2, 56))
    mark = stamp(mark, u + 0.5, v + 0.5) * chips
    t.col[s] = mix(mix(t.col[s], rgb(17, 16, 18), 0.9 * stamp(shield, u + 0.5, v + 0.5)), rgb(196, 196, 196) * (0.9 + 0.2 * noise(p, 4, 3, 58))[:, None], mark)
    t.team[s], t.metal[s] = mark, 0
    t.ao[s] = np.maximum(t.ao[s], 0.9 * mark)
    t.rough[s] = 0.75 - 0.25 * mark
    t.h[s] += 0.012 * mark


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_steel, unround
    from paint_lib import fractures, line, metal, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    p, n = t.p, t.n
    x, y, z = p.T
    if variant == "beacon":
        a = np.degrees(np.arctan2(y - AXIS, x - DOME[0]))
        on = step(26, 8, np.abs((a + 45 + 180) % 360 - 180))
        t.col[:], t.rough[:] = rgb(26, 26, 34), 0.3
        t.col[:] = mix(t.col, rgb(190, 196, 240), on)
        t.glow[:] = rgb(150, 160, 255) * on[:, None]
        return
    damaged = variant == "damaged"
    unround(t)
    # What the finished building hides shows while it is built: no baked shadow of its neighbours there.
    seen = in_sight(p)
    s = ~seen & t["vault nave jaw core tail"]
    s |= t["core"]
    t.ao[s] = np.maximum(t.ao[s], 0.75)

    def joints(sel, d, wide=0.0075, deep=7.0, fade=1.0):
        """Fine joint, soft over two texels. d: metres from its middle; deep: L; fade: weight per texel."""
        w = step(wide + 0.009, wide - 0.004, d) * fade
        m.darken(t, sel, deep * w)
        t.h[sel] -= 0.004 * w

    def steel(sel, tone, seed):
        m.coat(t, sel, "nod_main", tone, seed)
        m.retint(t, sel, to=(80, 2.0))
        t.rough[sel] = np.clip(0.52 + 0.16 * (noise(p[sel], 2.5, 3, seed + 40) - 0.5), 0.42, 0.85)

    def slats(sel, surface, a, c, seed, metres, **more):
        """Long narrow slats from the ridge to the ground that fan out, 5 to 25 cm wide, told apart by their tone; now and then a joint begins late."""
        rng = np.random.default_rng(seed)
        ends = np.cumsum(rng.choice((0.05, 0.08, 0.10, 0.13, 0.17, 0.21, 0.25), 60, p=(0.10, 0.17, 0.2, 0.2, 0.15, 0.1, 0.08))) / metres - 0.02
        i = np.searchsorted(ends, a)
        e = 0.005
        scale = np.linalg.norm(surface(a + e, c, **more) - surface(np.maximum(a - e, 0), c, **more), axis=-1) / (a + e - np.maximum(a - e, 0))
        tone, late = rng.uniform(-2.0, 2.0, 70), np.where(rng.random(70) < 0.25, rng.uniform(0.3, 0.6, 70), 0.0)
        m.darken(t, sel, tone[i])
        fade = step(1.0, 0.62, c)
        for k in (i - 1, i):
            k = np.maximum(k, 0)
            joints(sel, np.abs(a - ends[k]) * scale, 0.0070, 7.0, fade * step(late[k] - 0.02, late[k] + 0.03, c) * step(0.02, 0.05, scale))

    fallen_ = (z < 0.75) & (np.hypot(x - 3.62, y - 2.02) < 0.62) & (y > 1.45) & damaged
    s = t["vault"]
    steel(s, -17, 3)
    v, c = where(p[s], rear)
    # Few large plates that follow the shell: the crown, a row beside it, the flank.
    k = np.abs(c)
    row1, row2 = 0.21 + 0.05 * v, 0.52 - 0.07 * v
    metre = np.where(k < row2, 3.2, 3.6)  # along the arch, per unit of the second number
    joints(s, np.abs(k - row1) * metre, 0.008, 9)
    joints(s, np.abs(k - row2) * metre, 0.008, 9)
    plate = np.zeros(len(k), int)
    for lo, hi, cuts_, lean in ((0 * k, row1, (0.55,), 0.0), (row1, row2, (0.36, 0.72), 0.25), (row2, 0 * k + 1, (0.24, 0.63), -0.22)):
        in_, at = (k >= lo) & (k < hi), v - lean * (k - 0.4)
        for at_ in cuts_:
            joints(s, np.where(in_, np.abs(at - at_) * 2.8, 9), 0.008, 9)
            plate += in_ * (at > at_)
        plate += 3 * (k >= hi)
    m.darken(t, s, np.array((1.5, -1.5, 0.0, -1.0, 2.0, -2.0, 1.5, -1.5, 2.0))[np.clip(plate, 0, 8)])
    black = []  # after finish(): what lies open to the sky would turn grey
    m.darken(t, s, -3 + 7 * step(0.40, 0.10, k) + 4 * (noise(p[s], 1.3, 4, 15) - 0.5) * 2)  # one darkish grey all over; the crown gets more light
    for side in (-1, 1):
        s = t["jaw"] & ((y - AXIS) * side > 0) & ~fallen_
        steel(s, -17, 11 + side)
        a, c = where(p[s], jaw, 1.35, side=side)
        slats(s, jaw, a, c, 11 + side, 2.6, side=side)
        run = c + 0.05 * (noise(p[s], 1.6, 3, 14) - 0.5)
        black.append((s, 0.90 * step(0.42, 0.12, run) if side < 0 else 0.55 * step(0.95, 0.70, run)))
        if side < 0:  # one smooth run from nearly black at the ridge to polished steel at the ground
            m.darken(t, s, np.interp(run, (0.0, 0.22, 0.40, 0.55, 0.70, 0.84, 1.0), (28, 26, 15, -4, -27, -48, -58)))
            t.rough[s] = np.clip(t.rough[s] - 0.14 * step(0.5, 0.9, run), 0.34, 0.85)
        else:
            m.darken(t, s, np.interp(run, (0.0, 0.5, 0.8, 1.0), (21, 19, 14, 2)))
        if damaged and side < 0:
            sooty = np.linalg.norm((p[s] - jaw(1.0, 0.46, -1)) / (0.62, 0.75, 0.6), axis=1) + 0.5 * (noise(p[s], 2.6, 4, 16) - 0.5)
            m.darken(t, s, 24 * step(1.05, 0.35, sooty) * step(0.80, 0.62, c))
    s = t["jaw"] & fallen_
    steel(s, -14, 5)
    s = t["lining"]
    steel(s, 2, 21)  # plain and even: the light side of the claws is their inner one
    t.ao[s] = np.maximum(t.ao[s], 0.62)
    t.rough[s] = 0.75
    nod_steel(t, t["lip"], "machinery", -8)
    nod_steel(t, t["bone"], "machinery", -10, 0.8)
    nod_steel(t, t["strut"], "nod_panel", -14, 0.8)
    nod_steel(t, t["edge"], "nod_panel", 2, 0.8)
    s = t["core"]
    steel(s, -14, 31)
    m.darken(t, s, np.interp(z[s] + 0.08 * (noise(p[s], 1.5, 3, 32) - 0.5), (0.0, 0.30, 0.60, 0.95), (-40, -27, -4, 9)))

    # Tail: polished black with bright runs, fluted plates behind, the neck of pale bronze.
    s = t["tail"]
    # Lacquer without joints; the light runs down the corner that looks at the player, over the tall hood and the head of the middle one, as in the sprite.
    metal(t, s, rgb(20, 20, 23), 0.4, 0.15, 0.55)
    lit = np.clip(n[s] @ unit((0.46, -0.87, 0.17)).astype(np.float32), 0, 1)
    tall, small = x[s] < -2.81, x[s] > -2.30
    where_ = np.where(tall, step(1.90, 2.20, z[s]) * step(3.02, 2.80, z[s]), np.where(small, 0.35, step(1.20, 1.45, z[s])))
    shine = step(0.925, 0.970, lit) * where_
    m.darken(t, s, -16 * step(0.80, 0.94, lit) * where_)
    t.col[s] = mix(t.col[s], rgb(248, 249, 255), shine)
    t.metal[s] *= 1 - shine
    s = t["rib"]
    metal(t, s, rgb(20, 20, 23), 0.4, 0.15, 0.55)
    s = t["neck"]
    metal(t, s, rgb(112, 97, 74), 0.8, 0.42, 0.5)
    a = np.degrees(np.arctan2(y[s] - AXIS, x[s] - DOME[0]))
    flute = line(a, 60, 9) * (np.hypot(x[s] - DOME[0], y[s] - AXIS) < 0.30) * (z[s] < DOME[1])
    t.col[s] *= ((0.55 + 0.7 * noise(p[s], (8, 8, 2), 3, 91)) * (1 - 0.5 * flute))[:, None]
    t.h[s] -= 0.008 * flute
    s = t["dome"]
    metal(t, s, rgb(56, 53, 52), 1.3, 0.30, 0.6)
    a = np.degrees(np.arctan2(y[s] - AXIS, x[s] - DOME[0]))
    slit = line(a, 22.5, 5)
    t.col[s] *= 1 - 0.32 * slit[:, None]
    t.h[s] -= 0.008 * slit
    s = t["eye"]
    t.col[s], t.rough[s] = rgb(20, 20, 30), 0.2
    t.glow[s] = rgb(10, 10, 30)
    metal(t, t["claw"], rgb(40, 37, 35), 1.4, 0.45, 0.4)

    m.finish(t, t["vault jaw lining lip bone strut edge core"])
    for s, w in black:
        nod_black(t, s, w)
    for name in ("vault", "jaw"):  # the light of the game is warm: painted a little cold it looks like bare steel
        m.retint(t, t[name], to=(265, 2.2))
    m.retint(t, t["core"], to=(265, 2.0))
    nod_black(t, t["shade"], 0.95)
    nod_black(t, t["bone"], 0.80)
    for name in ("edge", "strut", "lip"):
        m.retint(t, t[name], to=(265, 1.8))
    # The tail comes out of an opening in the roof: a narrow black gap round it, and shade on the tail just above.
    roof, skin = t["vault"] & (x < -1.2) & (np.abs(y - AXIS) < 0.8), t["tail"] & (x > -2.9)
    gap, _ = cKDTree(p[skin]).query(p[roof], distance_upper_bound=0.4, workers=8)
    m.darken(t, roof, 9 * step(0.26, 0.05, gap))
    nod_black(t, roof, 0.95 * step(0.062, 0.050, gap))
    t.h[roof] -= 0.012 * step(0.062, 0.050, gap)
    over, _ = cKDTree(p[roof]).query(p[skin], distance_upper_bound=0.4, workers=8)
    dim = step(0.16, 0.02, over)
    t.col[skin] *= (1 - 0.85 * dim)[:, None]
    t.ao[skin] = np.minimum(t.ao[skin], 1 - 0.8 * dim)
    t.rough[skin] = mix(t.rough[skin], np.float32(0.8), dim)

    # The owner's colour: bands, and the panels between the dark ribs of the middle vault.
    s = t["nave"]
    calm_red(t, s, 0, (), 7)
    rib_ = line_distance(p[s], nave, RIBS)
    m.darken(t, s, 6 * step(0.12, 0.03, rib_))
    s = t["team"]
    calm_red(t, s, 4, ((0.05, -2.9, 0.6, 0.35), (1.5, -2.7, 0.5, 0.30), (-0.2, -0.6, 1.6, 0.30), (3.2, 1.2, 0.7, 0.35)), 2, low=z[s])
    calm_red(t, t["keel"], -28, ((2.3, 0.0, 1.0, 0.30),), 4)
    # Paint on the jaws: the rib that comes down from the ridge, red above and bare steel below.
    for side in (-1, 1):
        s = t["jaw"] & ((y - AXIS) * side > 0) & ~fallen_
        d = line_distance(p[s], jaw, (JAW_RIB,), False, side=side)
        nod_black(t, s, step(0.074, 0.066, d))  # a thin dark rim: between red and steel the edge would show pale
        s[s] = d < 0.052
        calm_red(t, s, -4, (), 5)
        s = t["jaw"] & ((y - AXIS) * side > 0) & ~fallen_
        m.darken(t, s, -5 * step(0.045, 0.030, line_distance(p[s], jaw, ((JAW_RIB[-1], (0.67, 0.80), (0.66, 0.985)),), False, side=side)))
    t.rough[t["team nave"]] = np.maximum(t.rough[t["team nave"]], 0.68)  # no pale sky on the faces of the insets
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(205, 40, 28), rgb(255, 40, 22), 0.3

    s = t["seal"]
    nod_steel(t, s, "machinery", -16)
    out, side, up = (k.astype(np.float32) for k in SIGN)
    for k in (-1, 1):
        one = s & ((y - AXIS) * k > 0)
        d = ((p[one] - rear(SEAL[0], -k * SEAL[1])) * (1, -k, 1)).astype(np.float32)
        u, w = d @ side * -k, d @ up
        near = d @ out > 0.05
        keep = one.copy()
        keep[one] = near
        sign(t, keep, u[near], w[near], SIGN_WIDE * 0.945)

    s = t["torn beam"]
    nod_steel(t, s, "machinery", -10)
    nod_black(t, t["torn"], 0.95 * step(0.28, 0.44, noise(p[t["torn"]], 9, 3, 62)))
    if not damaged:
        return
    s = t["torn"]
    deep = np.linalg.norm((p[s] - rear(*WOUND)) / (1.2, 1.2, 0.8), axis=1) < 1
    nod_black(t, s, np.where(deep, 0.95, 0.0))
    m.darken(t, t["beam"], 12)
    for one in (t["core"] & (z > 0.3), t["lining"] & (y < AXIS)):  # behind the gash it is black
        inside = np.linalg.norm((p[one] - rear(*WOUND)) / (1.3, 1.3, 1.0), axis=1)
        nod_black(t, one, step(1.0, 0.85, inside))
    whole = t["vault nave jaw team strut edge lip bone lining"]
    d, _ = cKDTree(p[t["torn"]][::5]).query(p[whole], distance_upper_bound=0.9, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.05)
    tip = whole & (y > 1.0) & (x > 1.5)
    m.darken(t, tip, 22 * step(0.42, 0.10, d[tip[whole]]))
    near = np.zeros(len(z), np.float32)
    near[whole] = step(0.80, 0.1, d) * step(0.80, 0.70, d)
    near[t["jaw"]] = 0  # none on the polished foot
    crack = fractures(p * (0.42, 0.55, 0.9) + (0.2, 0, 0.6)) * step(0.44, 0.60, near + 0.42 * (noise(p, 1.4, 2, 32) - 0.45)) * (near > 0)
    m.cracks(t, slice(None), crack.astype(np.float32))
