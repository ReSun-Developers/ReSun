"""Sandbags (GASAND), one cell, one mesh for every shape (walls.SHAPES). After the original and photographs of real ones: two rows of bags lengthwise, a layer
crosswise, one row on top. The bags are data (heap(), rest()); pile() then drops them one after the other, and each sinks into what lies below it and hangs over
its edges, so that no row is straight. The lower rows reach 20 cm into the next cell on one side and stay back on the other: there is no joint through the whole
wall at the edge of a cell. A run along one axis is built from other bags than one along the other.
Neutral: both sides use them. Two stages like the original: whole, and what is left at the edges of the cell."""
import functools
import math
import random

import walls
from walls import E, N, S, W

NAME = "gdi_sandbags"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_sandbags_art.tres"
SIZE = {"": 2048, "damaged": 1024}
VARIANTS = ("", "damaged")
MOST = 24  # bags in one shape
PARTS = [f"bag{i}" for i in range(MOST)] + ["sand"]
CONNECTS = ("GDI_SANDBAGS", "GDI_GATE_A", "GDI_GATE_B", "GDI_COMPONENT_TOWER")
SHARP = 80
BEVEL = 0.02
AO_IN_COLOUR = 0.0
DOUBLE = True

_SHAPES = walls.shape_pieces()
WHOLE = {"single": 0, "end": N, "straight": N | S, "straight_b": N | S, "corner": N | E, "tee": N | E | S, "cross": 15}
RUIN = {"stump_a": N, "stump_b": E, "crumbs": 15, "scatter": 0}
PIECES = {name: ((i - 3) * walls.PITCH, {"straight": [(0, 1 << (N | S))], "straight_b": [(90, 1 << (E | W))]}.get(name) or _SHAPES[name][1]) for i, name in enumerate(WHOLE)}
PIECES.update({name: ((i - 1.5) * walls.PITCH, copies) for i, (name, copies) in enumerate(
    {**walls.STUMPS, "crumbs": [(0, 0xFFFE)], "scatter": [(0, 1)]}.items())})

TONES = {"tan": (96, 77, 45), "olive": (79, 70, 42), "pale": (108, 89, 55), "brown": (83, 63, 38), "rust": (86, 50, 38)}


def bag(x, y, layer, length=0.70, wide=0.56, high=0.29, yaw=0.0, tone=None, ends=None, flat=False):
    """length runs along Y before the turn. ends: "s" sewn shut or "t" tied, for the ends at -Y and +Y; flat: burst and empty."""
    return dict(x=x, y=y, layer=layer, length=length, wide=wide, high=high, yaw=yaw, tone=tone, ends=ends, flat=flat)


def turn(bags, degrees):
    a = math.radians(degrees)
    return [{**g, "x": g["x"] * math.cos(a) - g["y"] * math.sin(a), "y": g["x"] * math.sin(a) + g["y"] * math.cos(a), "yaw": g["yaw"] + degrees} for g in bags]


def across(x, y, yaw=90.0, length=0.96, **more):
    return bag(x, y, 1, length, 0.53, 0.27, yaw, **more)


def top(x, y, yaw=0.0, length=0.73, wide=0.60, **more):
    return bag(x, y, 2, length, wide, 0.275, yaw, **more)


ROWS = 0.28  # of the lowest layer, from the middle of the wall


def arm():
    """From the middle part over the edge of the cell at +Y. Turned by half a circle it is the arm of the next cell, and the two interlock."""
    return [bag(ROWS, 0.867, 0), bag(-ROWS, 0.467, 0), across(0, 0.75, 94), top(0.015, 0.668, 5)]


NEXT = bag(-ROWS, 1.133, 0)  # the bag of the next cell that reaches into this one


def heap(name, m):
    out = [g for i, side in enumerate((N, E, S, W)) if m & side for g in turn(arm(), -90 * i)]
    if name == "straight":
        out += [bag(ROWS, 0.2, 0), bag(-ROWS, -0.2, 0), across(0.01, 0.25, 85), across(-0.01, -0.25, 96), top(-0.03, 0.0, -7, 0.68)]
    elif name == "straight_b":
        out += [bag(ROWS, 0.2, 0), bag(-ROWS, -0.2, 0), across(-0.02, 0.26, 97), across(0.02, -0.23, 88), top(0.03, 0.01, 9, 0.68, 0.64)]
    elif name == "single":
        out += [bag(0.29, 0.30, 0, yaw=8), bag(-0.29, 0.34, 0, yaw=-6), bag(0.28, -0.36, 0, yaw=-7), bag(-0.30, -0.33, 0, yaw=10), bag(0.03, 0.80, 0, 0.72, 0.42, 0.23, 84), bag(-0.03, -0.82, 0, 0.70, 0.42, 0.23, 98),
                across(0.0, 0.40, 82, 0.84), across(0.02, -0.05, 95, 0.90), across(-0.02, -0.46, 99, 0.80), top(0.02, 0.10, 14), bag(-0.02, -0.42, 2, 0.60, 0.46, 0.22, 74)]
    elif name == "end":
        out += [bag(ROWS, 0.2, 0), bag(-ROWS, -0.2, 0), bag(ROWS + 0.02, -0.46, 0, 0.66, yaw=9), bag(-0.05, -0.80, 0, 0.92, 0.46, 0.25, 84), across(0.0, 0.25, 87), across(0.01, -0.25, 95, 0.92),
                across(0.0, -0.62, 82, 0.74), top(-0.02, 0.02, -6, 0.66), bag(0.02, -0.50, 2, 0.60, 0.46, 0.22, 102)]
    elif name == "corner":
        out += [bag(0.20, -0.29, 0, yaw=88), bag(-0.29, -0.20, 0, yaw=4), bag(-0.42, -0.45, 0, 0.62, 0.44, 0.22, 46), across(-0.03, 0.27, 98), across(-0.03, -0.21, 78, 0.98), top(-0.05, -0.05, 42, 0.76, 0.60)]
    elif name == "tee":
        out += [bag(-ROWS, -0.2, 0), across(-0.02, 0.25, 87), across(0.0, -0.25, 95), top(-0.03, 0.01, 8, 0.70, 0.64)]
    else:
        out += [across(0, 0.24, 92), across(0, -0.24, 84), top(0.01, 0, 38, 0.74, 0.62)]
    return out


def rest(name):
    if name == "stump_a":
        return [bag(0.32, 0.66, 0, yaw=14), bag(-0.30, 0.74, 0, 0.68, yaw=-17), bag(0.02, 0.30, 0, 0.62, 0.50, yaw=64, flat=True, tone="olive"), across(0.05, 0.74, 74, 0.86)]
    if name == "stump_b":
        return [bag(-0.29, 0.70, 0, yaw=-9), bag(0.33, 0.50, 0, 0.66, yaw=33), bag(0.18, 0.86, 0, 0.60, 0.42, 0.24, 80), across(-0.10, 0.62, 118, 0.74, tone="tan")]
    if name == "crumbs":
        return [bag(-0.16, 0.06, 0, 0.64, 0.52, yaw=58, flat=True, tone="brown"), bag(0.20, -0.16, 0, 0.62, 0.50, 0.25, -30)]
    return [bag(0.30, 0.22, 0, yaw=18), bag(-0.27, 0.30, 0, yaw=-24), bag(-0.12, -0.34, 0, yaw=78), bag(0.02, 0.10, 1, 0.70, 0.50, 0.26, 38), bag(0.56, -0.40, 0, 0.64, 0.52, yaw=-38, flat=True, tone="brown"),
            bag(-0.68, -0.18, 0, 0.62, 0.48, 0.24, 12, tone="rust"), bag(0.12, 0.80, 0, 0.62, 0.48, 0.23, 66)]


SPILLS = {"stump_a": (-0.02, 0.24, 0.42), "stump_b": (0.12, 0.26, 0.36), "crumbs": (-0.24, -0.10, 0.40), "scatter": (0.46, -0.52, 0.44)}


@functools.lru_cache(None)
def layout(variant):
    """Name of the piece -> its bags, with the irregularities of piled things."""
    out = {}
    for k, (name, m) in enumerate((RUIN if variant else WHOLE).items()):
        rng = random.Random(52 + k)
        bags = sorted(rest(name) if variant else heap(name, m), key=lambda g: g["layer"])
        plain = name.startswith("straight")  # seen most often: nothing in it that catches the eye in every cell
        last = None
        for i, g in enumerate(bags):
            g["seed"] = 97 * k + i
            near = 0.5 if abs(g["x"]) > 0.6 or abs(g["y"]) > 0.6 else 1.0
            g["x"] += rng.uniform(-0.022, 0.022) * near
            g["y"] += rng.uniform(-0.022, 0.022) * near
            g["yaw"] += rng.uniform(-6, 6) * near
            g["length"] *= rng.uniform(0.96, 1.06)
            g["wide"] *= rng.uniform(0.94, 1.07)
            g["high"] *= rng.uniform(0.88, 1.12)
            g["bend"] = rng.uniform(-0.05, 0.05)
            if plain and g["layer"] == 2:
                g["tone"] = "tan"
            if not g["tone"]:
                red = 0 if plain or g["layer"] == 2 or any(o["tone"] == "rust" for o in bags) else 2.5
                weights = [0 if t == last else w for t, w in zip(TONES, (6, 4.5, 2 if plain else 3.5, 3.5, red))]
                g["tone"] = last = rng.choices(list(TONES), weights)[0]
            g["ends"] = g["ends"] or rng.choice(("ss", "st", "ts", "ss"))
        out[name] = bags
    return out


# Along a bag from one end to its middle: place, width, height, both as shares of the full ones.
SEWN = [(1.00, 0.74, 0.10), (0.90, 0.88, 0.48), (0.62, 1.00, 0.90)]
TIED = [(1.00, 0.34, 0.26), (0.90, 0.17, 0.22), (0.80, 0.62, 0.62), (0.56, 0.98, 0.94)]
ROUND = [(1.0, 0.44), (0.80, 0.84), (0.30, 1.0), (-0.30, 1.0), (-0.80, 0.84), (-1.0, 0.44), (-0.74, 0.05), (0.74, 0.05)]


def pillow(b, g, part, under, real=True):
    """Filled bag. under(x, y): height of what lies below. It rests on that, half of its unevenness goes on to its upper side; its open ends hang."""
    rng = random.Random(g["seed"] if "seed" in g else 5)
    a = math.radians(g["yaw"])
    ca, sa, long, wide = math.cos(a), math.sin(a), g["length"] / 2, g["wide"] / 2
    high = 0.10 if g["flat"] else g["high"]
    ends = g["ends"] or "ss"
    line = [(-v, w, h) for v, w, h in (TIED if ends[0] == "t" else SEWN)] + [(0.0, 1.03, 1.0)] + [(v, w, h) for v, w, h in (TIED if ends[1] == "t" else SEWN)[::-1]]
    bend = g.get("bend", 0.0)

    def plan(u, v):
        x, y = u * wide + bend * (1 - 2 * v * v), v * long
        return g["x"] + x * ca - y * sa, g["y"] + x * sa + y * ca

    # The ground under it, smoothed along the bag; it is too stiff to follow it all the way down.
    floor = [[under(*plan(u * w * 0.8, v)) for u in (-1, 0, 1)] for v, w, _ in line]
    heights = sorted(z for row in floor for z in row)
    middle = heights[len(heights) // 2]
    floor = [[min(max(z, heights[-len(line)] - 0.11), middle + 0.05) for z in row] for row in floor]
    for _ in range(2):
        floor = [[(floor[max(i - 1, 0)][k] + 2 * floor[i][k] + floor[min(i + 1, len(floor) - 1)][k]) / 4 for k in range(3)] for i in range(len(floor))]
    mean = sum(map(sum, floor)) / (3 * len(floor))
    rows = []
    for (v, w, h), z3 in zip(line, floor):
        row = []
        for u, up in ROUND:
            k = u * w
            side = z3[1] + (z3[2 if u > 0 else 0] - z3[1]) * min(1.0, abs(u))
            base = (0.55 * side + 0.45 * mean if up > 0.2 else 0.8 * side + 0.2 * mean) - (0.03 if g["layer"] else 0.012)
            lump = 1 + rng.uniform(-0.055, 0.055)
            x, y = plan(k * lump, v)
            z = base + high * (0.42 + (up - 0.42) * h) * (lump if up > 0.5 else 1)
            if abs(v) == 1:  # the sewn hem and the tuft hang down a little
                z -= 0.25 * high
            row.append((x, y, max(z, 0.012 * (up > 0.2) - 0.01)))
        rows.append(row)
    if not real:
        return rows
    vs = [[b.bm.verts.new(p) for p in row] for row in rows]
    n = len(ROUND)
    for r0, r1 in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.face((r0[j], r0[i], r1[i], r1[j]), part)
        b._seam(r0[6], r1[6])
        b._seam(r0[7], r1[7])
    b.face(vs[0], part)
    b.face(vs[-1][::-1], part)
    return rows


def pile(b, bags, m):
    """Lays the bags one after the other; those of the next cells take part unseen."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    points, faces, tree = [], [], None
    ghosts = [{**g, "ghost": True} for i, side in enumerate((N, E, S, W)) if m & side for g in turn([NEXT], -90 * i)]

    def under(x, y):
        hit = tree.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0] if tree else None
        return max(hit.z, 0.0) if hit else 0.0

    real = {id(g): i for i, g in enumerate(bags)}
    for g in ghosts + bags:
        rows = pillow(b, g, f"bag{real.get(id(g), 0)}", under, id(g) in real)
        n, first = len(ROUND), len(points)
        points += [p for row in rows for p in row]
        faces += [(first + r * n + i, first + r * n + (i + 1) % n, first + (r + 1) * n + (i + 1) % n, first + (r + 1) * n + i) for r in range(len(rows) - 1) for i in range(n)]
        tree = BVHTree.FromPolygons(points, faces)


def spill(b, x, y, size, seed):
    """Sand that ran out: a low cone with a ragged foot below the ground."""
    rng = random.Random(seed)
    k = 14
    rag = [rng.uniform(0.75, 1.1) for _ in range(k)]
    with_ = [[(x + math.cos(math.tau * i / k) * size * f * rag[i], y + math.sin(math.tau * i / k) * size * 0.8 * f * rag[i], z) for i in range(k)] for f, z in ((1.0, -0.012), (0.55, 0.035))]
    rows = [[b.bm.verts.new(p) for p in row] for row in with_]
    tip = b.bm.verts.new((x + 0.02, y, 0.075))
    for i in range(k):
        j = (i + 1) % k
        b.face((rows[0][i], rows[0][j], rows[1][j], rows[1][i]), "sand")
        b.face((rows[1][i], rows[1][j], tip), "sand")


def cull(b, least=0.02):
    """Removes what the other bags hide: faces of which less than the share `least` shows from 20 degrees above the ground or higher.
    Stricter than kit.prune(), because piled bags leave cracks through which a little of everything can be seen."""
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
        spots.setdefault(tri[0].face, []).extend(p * ((i + 0.3) / 4.6) + q * ((j + 0.3) / 4.6) + r * (1 - (i + j + 0.6) / 4.6) for i in range(5) for j in range(5 - i))
    gone = []
    for f, points in spots.items():
        views = [w for w in ways if w.dot(f.normal) > 0.05]
        seen = sum(any(tree.ray_cast(p + f.normal * 0.002, w)[0] is None for w in views) for p in points)
        if seen < least * len(points):
            gone.append(f)
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")


def shape(b, variant):
    for k, (name, bags) in enumerate(layout(variant).items()):
        b.bone = name
        with b.at(loc=(PIECES[name][0], 0, 0)):
            if variant:
                spill(b, *SPILLS[name], k)
            pile(b, bags, 0 if variant else WHOLE[name])
    cull(b)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    pieces = layout(variant)
    p, at = walls.local(t.p, len(pieces))
    t.rough[:], t.metal[:] = 0.93, 0.0
    # Shade of the baked map, evened out: at the edge of a cell the neighbour is missing in it.
    border = step(0.62, 0.85, np.abs(p[:, :2]).max(1)) * (0 if variant else 1)
    deep = np.clip(t.ao, 0, 1)
    for k, (name, bags) in enumerate(pieces.items()):
        for i, g in enumerate(bags):
            sel = t[f"bag{i}"] & (at == k)
            if not sel.any():
                continue
            a, q = math.radians(g["yaw"]), p[sel] - (g["x"], g["y"], 0)
            u, v = (q[:, 0] * math.cos(a) + q[:, 1] * math.sin(a)) / (g["wide"] / 2), (q[:, 1] * math.cos(a) - q[:, 0] * math.sin(a)) / (g["length"] / 2)
            own = np.stack([u * g["wide"] / 2 + 3.1 * g["seed"], v * g["length"] / 2 + 1.7 * g["seed"], p[sel, 2]], 1).astype(np.float32)
            up, end = t.n[sel, 2], np.abs(v)
            c = np.broadcast_to(rgb(*TONES[g["tone"]]), (int(sel.sum()), 3)).copy()
            c *= (0.80 + 0.40 * noise(own, 4.5, 4, 11))[:, None]
            # The sun has bleached the crown in patches, damp earth has crept into the lower half.
            c = mix(c, rgb(140, 119, 80), 0.40 * step(0.50, 0.95, up) * step(0.40, 0.70, noise(own, 6, 4, 13)))
            c = mix(c, rgb(57, 47, 28), 0.60 * step(0.45, -0.35, up) * (0.45 + 0.55 * noise(own, 7, 3, 14)))
            c = mix(c, rgb(66, 56, 34), 0.40 * step(0.44, 0.74, noise(own, 5.0, 4, 18)))
            # Folds run from the drawn ends and fade out towards the full middle; a few cross the belly.
            pull = 0.18 + 0.82 * step(0.35, 0.90, end)
            fold = noise(own * np.array((21, 3.2, 12), np.float32), 1.0, 3, 12)
            c *= (1 - 0.42 * pull * step(0.60, 0.28, fold))[:, None]
            t.h[sel] += 0.016 * pull * fold
            sag = noise(own * np.array((3.0, 13, 6), np.float32), 1.0, 3, 19)
            t.h[sel] += 0.006 * sag * (1 - pull)
            # Seam of the sewn end with its thread, the string round a tied one.
            for sign, kind in ((-1, g["ends"][0]), (1, g["ends"][1])):
                w = v * sign - (0.86 if kind == "s" else 0.90)
                line = step(0.042, 0.018, np.abs(w))
                if kind == "s":
                    line = line * (0.45 + 0.55 * step(-0.2, 0.5, np.sin(own[:, 0] * 150)))
                    c = mix(c, c * 0.40, 0.85 * line)
                else:
                    c = mix(c, rgb(120, 106, 78), 0.7 * line)
                t.h[sel] -= 0.007 * line
            # Along one side the seam of the sack.
            side = step(0.05, 0.02, np.abs(u + 0.62 + 0.05 * (noise(own, 5, 2, 20) - 0.5))) * (up > 0)
            c = mix(c, c * 0.52, 0.55 * side)
            t.h[sel] -= 0.004 * side
            # Coarse weave: only just visible.
            weave = 0.5 + 0.25 * (np.sin(own[:, 0] * 260) + np.sin(own[:, 1] * 260))
            c *= (0.93 + 0.13 * weave * step(0.3, 0.6, noise(own, 3, 2, 21)))[:, None]
            t.h[sel] += 0.0010 * weave
            if g["flat"]:  # burst: a rip with sand in it
                rip = step(0.02, -0.06, np.abs(u - 0.1 + 0.5 * (noise(own, 6, 3, 22) - 0.5)) - 0.20 * np.clip(1 - end * 1.3, 0, 1)) * (up > 0.3)
                c = mix(c, rgb(128, 108, 72), rip)
                edge = step(0.0, 0.3, rip) * step(1.0, 0.7, rip)
                c *= (1 - 0.8 * edge)[:, None]
                c = mix(c, rgb(38, 33, 26), 0.40 * step(0.45, 0.62, noise(own, 4, 4, 23)) * (1 - rip))
            # Shade where it dips under its neighbours, the same at every end whether a neighbour is in the bake or not.
            deep[sel] = np.minimum(deep[sel], 1 - 0.70 * border[sel] * step(0.80, 1.0, end))
            t.col[sel] = c
    s = t["sand"]
    if s.any():
        q = p[s]
        c = mix(rgb(80, 63, 37), rgb(108, 88, 54), noise(q, 7, 4, 17)) * (0.82 + 0.36 * noise(q, 45, 2, 18))[:, None]
        t.col[s] = mix(c, rgb(74, 60, 36), step(0.035, 0.0, q[:, 2] + 0.02 * (noise(q, 9, 3, 24) - 0.5)))
        t.h[s] += 0.004 * noise(q, 30, 3, 25)
    t.col *= (0.24 + 0.76 * step(0.14, 0.70, deep))[:, None]
    low = step(0.17, 0.0, p[:, 2] + 0.10 * (noise(p, 7, 3, 19) - 0.5))
    m.smudge(t, t["sand"] | ~t["sand"], "mud", 0.42 * low)
