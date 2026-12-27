"""Sandbags (GASAND), one cell, one mesh for every shape (walls.SHAPES). After the original and photographs of real ones: three
soft layers, lengthwise, crosswise and lengthwise again, so that the joints never line up. A crosswise bag lies on the edge
between two cells, half in each. Two stages like the original: whole, and what is left at the edges of the cell.
Neutral: both sides use them. The bags are data (heap(), rest()), so that paint() knows each one from its own middle."""
import functools
import math
import random

import walls

NAME = "gdi_sandbags"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_sandbags_art.tres"
SIZE = {"": 1024, "damaged": 512}
VARIANTS = ("", "damaged")
MOST = 32  # bags in one shape
PARTS = [f"bag{i}" for i in range(MOST)] + ["sand"]
CONNECTS = ("GDI_SANDBAGS", "GDI_GATE_A", "GDI_GATE_B", "GDI_COMPONENT_TOWER")
PIECES = walls.shape_pieces()
SHARP = 75
BEVEL = 0.03
LAYER = 0.185
TONES = {"tan": (142, 113, 62), "olive": (112, 97, 52), "pale": (160, 132, 80), "brown": (118, 88, 48), "rust": (116, 66, 42)}


def bag(x, y, layer, length=0.70, wide=0.46, high=0.215, yaw=0.0, tilt=0.0, tone=None, drop=0.0, firm=False):
    """length runs along Y before the turn; firm: no chance in it, for the bags on the edge between two cells."""
    return dict(x=x, y=y, z=layer * LAYER - drop, layer=layer, length=length, wide=wide, high=high, yaw=yaw, tilt=tilt, tone="tan" if firm else tone, firm=firm)


def turn(bags, degrees):
    a = math.radians(degrees)
    return [{**g, "x": g["x"] * math.cos(a) - g["y"] * math.sin(a), "y": g["x"] * math.sin(a) + g["y"] * math.cos(a), "yaw": g["yaw"] + degrees} for g in bags]


def arm():
    """From the middle part to the edge of the cell at +Y."""
    return [bag(-0.235, 0.667, 0), bag(0.235, 0.667, 0), bag(0, 0.60, 1, 0.76, 0.42, yaw=90), bag(0, 1.0, 1, 0.76, 0.42, yaw=90, firm=True),
            bag(0, 0.667, 2, 0.70, 0.46)]


def heap(name, m):
    out = [g for i, side in enumerate((walls.N, walls.E, walls.S, walls.W)) if m & side for g in turn(arm(), -90 * i)]
    cross = [bag(0, 0.2, 1, 0.76, 0.42, yaw=90), bag(0, -0.2, 1, 0.76, 0.42, yaw=90)]
    if name == "straight":
        out += [bag(-0.235, 0, 0), bag(0.235, 0, 0), {**cross[0], "tone": "rust"}, cross[1], bag(0, 0, 2, tone="pale")]
        for g in out:  # the shape seen most often: nothing on top that catches the eye in every cell
            if g["layer"] == 2 and not g["tone"]:
                g["tone"] = "tan"
    elif name == "single":
        out += [bag(-0.23, -0.31, 0, 0.64, yaw=7), bag(0.23, -0.29, 0, 0.64, yaw=-6), bag(-0.22, 0.30, 0, 0.64, yaw=-8), bag(0.24, 0.31, 0, 0.64, yaw=5),
                bag(0.03, 0.70, 0, 0.62, 0.36, 0.19, 84), bag(-0.03, -0.71, 0, 0.60, 0.36, 0.19, 97), *cross, bag(0.02, 0.0, 2, 0.66, 0.46, yaw=14)]
    elif name == "end":
        out += [bag(-0.24, 0, 0), bag(0.24, 0, 0), bag(-0.23, -0.55, 0, 0.62, yaw=9), bag(0.24, -0.53, 0, 0.62, yaw=-8), bag(0.01, -0.82, 0, 0.74, 0.38, 0.20, 86),
                *cross, bag(0, -0.57, 1, 0.70, 0.40, yaw=96, drop=0.01), bag(0.01, -0.06, 2, 0.66, 0.46, yaw=-8), bag(-0.02, -0.50, 2, 0.60, 0.38, 0.17, 78, drop=0.02)]
    elif name == "corner":
        out += [bag(-0.25, 0.02, 0), bag(0.14, -0.25, 0, yaw=90), bag(-0.34, -0.33, 0, 0.66, 0.46, 0.18, -43, tone="brown"),
                bag(0.02, 0.22, 1, 0.74, 0.40, yaw=90), bag(0.22, 0.02, 1, 0.74, 0.40), bag(-0.11, -0.11, 1, 0.78, 0.44, yaw=45), bag(-0.02, -0.02, 2, 0.74, 0.50, 0.24, 45)]
    elif name == "tee":
        out += [bag(-0.235, 0, 0), *cross, bag(0.02, 0, 2, 0.76, 0.56, 0.25, 8)]
    else:
        out += [*cross, bag(0, 0, 2, 0.80, 0.60, 0.26, 38)]
    return out


def rest(name):
    if name == "stump_a":
        return [bag(0.24, 0.64, 0, yaw=13), bag(-0.24, 0.72, 0, 0.66, 0.44, 0.17, -24, tone="olive"), bag(0.07, 0.80, 1, 0.70, 0.42, 0.20, 74, 7, "tan", 0.02)]
    if name == "stump_b":
        return [bag(-0.23, 0.68, 0, 0.68, 0.45, 0.20, -11, tone="tan"), bag(0.29, 0.56, 0, 0.62, 0.50, 0.09, 38, tone="rust"), bag(0.20, 0.86, 0, 0.60, 0.40, 0.18, 84, tone="olive")]
    return [bag(-0.12, 0.10, 0, 0.60, 0.48, 0.09, 58, tone="brown")]


@functools.lru_cache(None)
def layout(variant):
    """Name of the piece -> its bags, with the little irregularities of piled things."""
    out = {}
    for k, (name, m) in enumerate((n, 0) for n in walls.STUMPS) if variant else enumerate(walls.SHAPES.items()):
        rng = random.Random(40 + k)
        bags = rest(name) if variant else heap(name, m)
        for g in bags:
            if not g["firm"]:
                g["x"] += rng.uniform(-0.02, 0.02)
                g["y"] += rng.uniform(-0.02, 0.02)
                g["yaw"] += rng.uniform(-6, 6)
                g["tilt"] += rng.uniform(-3, 3)
                g["length"] *= rng.uniform(0.95, 1.05)
                g["wide"] *= rng.uniform(0.95, 1.07)
                g["high"] *= rng.uniform(0.94, 1.10)
            # One brick red bag in a shape, as in the original, and not on top.
            red = g["layer"] < 2 and not any(o["tone"] == "rust" for o in bags)
            g["tone"] = g["tone"] or rng.choices(list(TONES), (6, 4, 4, 3, 2.5 * red))[0]
        out[name] = bags
    return out


def matrix(g):
    """Bag to piece, 4x4; numpy, because paint() runs outside Blender."""
    import numpy as np

    a, e = math.radians(g["yaw"]), math.radians(g["tilt"])
    yaw = np.array(((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)))
    out = np.eye(4)
    out[:3, :3] = yaw @ np.array(((1, 0, 0), (0, math.cos(e), -math.sin(e)), (0, math.sin(e), math.cos(e))))
    out[:3, 3] = g["x"], g["y"], g["z"]
    return out


def pillow(b, g, part):
    """Filled bag: widest below the middle, its ends drawn in and hanging a little."""
    long, wide, high = g["length"] / 2, g["wide"] / 2, g["high"]
    plan = [(0.66, -1.0), (1.0, -0.52), (1.0, 0.52), (0.66, 1.0), (-0.66, 1.0), (-1.0, 0.52), (-1.0, -0.52), (-0.66, -1.0)]
    at = matrix(g)

    def put(u, v, z):
        p = at @ (u * wide, v * long, z * high, 1)
        return b.bm.verts.new((p[0], p[1], max(p[2], 0.0)))

    upper = g["layer"] == 2  # the underside of a bag on top cannot be seen
    mid = [put(u, v, (0.10 if upper else 0.32) if abs(v) == 1 else 0.24 if upper else 0.46) for u, v in plan]
    top = [put(u * 0.50, v * 0.56, 1.04) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    rows = [mid] if upper else [[put(u * 0.88, v * 0.90, 0) for u, v in plan], mid]
    if g["layer"] == 2:  # these make the outline
        mid = [put(u * 0.88, v * 0.88, 0.64 if abs(v) == 1 else 0.78) for u, v in plan]
        rows.append(mid)
    for low, high_row in zip(rows, rows[1:]):
        for i in range(8):
            j = (i + 1) % 8
            b.face((low[i], low[j], high_row[j], high_row[i]), part)
        b._seam(low[0], high_row[0])
        b._seam(low[4], high_row[4])
    for i in range(4):  # a long side, the two corners beside it and the end after it
        a = 2 * i + 1
        if i % 2 == 0:
            b.face((mid[a], mid[a + 1], top[i + 1], top[i]), part)
            b.face((mid[a - 1], mid[a], top[i]), part)
            b.face((mid[a + 1], mid[(a + 2) % 8], top[i + 1]), part)
        else:
            b.face((mid[a], mid[(a + 1) % 8], top[(i + 1) % 4], top[i]), part)
    b.face(top, part)


def spill(b, x, y, size, high, seed):
    """Sand that ran out."""
    rng = random.Random(seed)
    ring = [(x + math.cos(math.tau * i / 13) * size * rng.uniform(0.82, 1.0), y + math.sin(math.tau * i / 13) * size * rng.uniform(0.70, 0.85), 0) for i in range(13)]
    rim = [b.bm.verts.new(p) for p in ring]
    top = b.bm.verts.new((x, y, high))
    for i in range(13):
        b.face((rim[i], rim[(i + 1) % 13], top), "sand")


def cull(b, least=0.08):
    """Removes what the other bags hide: faces of which less than the share `least` shows from 20 degrees above the ground or higher.
    Stricter than gdi_component_tower.prune(), because piled bags leave cracks through which a little of everything can be seen."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    b.bm.normal_update()
    tree = BVHTree.FromBMesh(b.bm)
    ways = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            for e in map(math.radians, (20, 35, 60)) for a in (math.tau * (i + 0.5) / 16 for i in range(16))]
    spots = {}
    for tri in b.bm.calc_loop_triangles():
        p, q, r = (loop.vert.co for loop in tri)
        spots.setdefault(tri[0].face, []).extend(p * ((i + 0.3) / 6.6) + q * ((j + 0.3) / 6.6) + r * (1 - (i + j + 0.6) / 6.6) for i in range(7) for j in range(7 - i))
    gone = []
    for f, points in spots.items():
        views = [w for w in ways if w.dot(f.normal) > 0.05]
        seen = sum(any(tree.ray_cast(p + f.normal * 0.002, w)[0] is None for w in views) for p in points)
        if seen < least * len(points):
            gone.append(f)
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")


def shape(b, variant):
    for name, bags in layout(variant).items():
        b.bone = name
        with walls.inside_cell(b, PIECES[name][0]):
            for i, g in enumerate(bags):
                pillow(b, g, f"bag{i}")
            if name == "stump_a":
                spill(b, -0.10, 0.36, 0.34, 0.07, 3)
            elif name == "stump_b":
                spill(b, 0.16, 0.34, 0.38, 0.08, 4)
            elif name == "crumbs":
                spill(b, 0.04, -0.04, 0.33, 0.06, 5)
    cull(b)


def paint(t, variant):
    from paint_lib import line, mix, noise, rgb, step

    import numpy as np

    pieces = layout(variant)
    p, at = walls.local(t.p, len(pieces))
    for k, (name, bags) in enumerate(pieces.items()):
        for i, g in enumerate(bags):
            sel = t[f"bag{i}"] & (at == k)
            if not sel.any():
                continue
            back = np.linalg.inv(matrix(g))
            q = p[sel] @ back[:3, :3].T + back[:3, 3]
            u, v, w = q[:, 0] / g["wide"], q[:, 1] / g["length"], q[:, 2] / g["high"]
            own = (q + (k * 3.1 + i * 1.7, i * 2.3, 0)).astype(np.float32)
            if g["firm"]:  # the other half lies in the next cell: nothing of its own
                own = (np.abs(q)).astype(np.float32)
            ends = step(0.24, 0.48, np.abs(v))
            c = rgb(*TONES[g["tone"]]) * (0.80 + 0.36 * noise(own, 5, 4, 11))[:, None]
            # Folds: they run along the bag from its drawn ends and fade towards the full middle.
            fold = noise(own * (26, 4.5, 14), 1.0, 3, 12)
            c = c * (1 - 0.55 * (0.25 + 0.75 * ends) * step(0.56, 0.38, fold))[:, None]
            t.h[sel] += 0.012 * (0.25 + 0.75 * ends) * fold
            # Sewn hem across one end, a seam along the lower side.
            hem = line(np.where(v > 0, v - 0.40, 4), 9, 0.030)
            c = mix(c, c * 0.42, 0.75 * hem)
            t.h[sel] -= 0.005 * hem
            side = line(w - 0.40, 9, 0.07) * (np.abs(u) > 0.3)
            c = mix(c, c * 0.55, 0.5 * side)
            # Sun and wear on top, earth and damp below.
            c = mix(c, rgb(182, 154, 100), 0.34 * step(0.62, 1.0, w) * step(0.35, 0.62, noise(own, 9, 3, 13)))
            c = mix(c, rgb(62, 48, 26), 0.5 * step(0.50, 0.05, w) * (0.5 + 0.5 * noise(own, 8, 3, 14)))
            c = c * (0.86 + 0.28 * noise(own, 60, 2, 15))[:, None]
            t.col[sel] = c
            t.h[sel] += 0.0012 * noise(own, 90, 2, 16)
    s = t["sand"]
    if s.any():
        t.col[s] = mix(rgb(98, 80, 48), rgb(130, 108, 68), noise(p[s], 9, 4, 17)) * (0.84 + 0.32 * noise(p[s], 70, 2, 18))[:, None]
    # Deep shade in the joints.
    t.col *= (0.34 + 0.66 * step(0.12, 0.62, t.ao))[:, None]
    low = step(0.16, 0.0, p[:, 2] + 0.10 * (noise(p, 8, 3, 19) - 0.5))
    t.col[:] = mix(t.col, rgb(84, 70, 46), 0.40 * low)
    t.rough[:], t.metal[:] = 0.93, 0.0
