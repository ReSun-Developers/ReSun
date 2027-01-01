"""Nod wall, one cell, one mesh for every shape (walls.SHAPES). After the original (NAWALL), Rewire and the press pictures:
dark cast concrete that rises from the middle to the edges of the cell, a pale worn rim under its top and a bold saw of pale blades, a "W"
from buttress to buttress (painted, see fangs()), and an A-shaped buttress across the run. Corners have the buttress on the diagonal, open ends taper to a blade.
Three stages: whole, damaged (a ragged heap on a foot in one piece, a leg of the buttress gone) and ruined (stumps at the edges of the cell).

The gates of Nod stand in the same row and use cast(), rim() and broken() of this file, so that the row has one concrete."""
import walls
from kit import prune

NAME = "nod_wall"
FOLDER, ART = "structures/nod", "structures/nod/nod_wall_art.tres"
SIZE = {"": 2048, "damaged": 2048, "ruined": 512}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "damaged", "ruined")
PARTS = ["wall", "brace", "rubble"]
CONNECTS = ("NOD_WALL", "NOD_GATE_A", "NOD_GATE_B", "GDI_COMPONENT_TOWER")
PIECES = walls.shape_pieces()
SHARP = 24
BEVEL = 0.014
HALF, TOP, DIP = 0.235, 1.05, 0.70  # half the wall's thickness, its height at the edge of the cell and beside the buttress
TOE = 1.0


def section(y, top, half=HALF):
    cut = min(0.05, half * 0.6)
    return [(half, y, 0), (-half, y, 0), (-half, y, top - cut), (cut - half, y, top), (half - cut, y, top), (half, y, top - cut)]


def crest(y):
    """Height of the wall, y metres from the middle of the cell."""
    return DIP + (TOP - DIP) * min(1.0, max(0.0, (y - 0.19) / 0.57))


def block(b, state, seed, blade=False):
    """Half a run towards +Y; blade: the open end."""
    if state:
        return broken_block(b, seed, blade)
    rings = [section(0.0, DIP), section(0.19, DIP), section(0.76, TOP), section(1.0, TOP)]
    if blade:
        rings[3] = section(1.0, TOP - 0.02, 0.035)
    b.loft(rings, "wall", floor=False)


def broken_block(b, seed, blade):
    """The same half run, shot to a ragged heap: one body, whole at the foot, above it lumps of unequal height whose skin has come off in
    places. At the edge of the cell it has the whole outline, where the neighbour goes on; an open end is broken off at a slant."""
    import random

    rng = random.Random(seed)
    s = rng.choice((-1, 1))
    lumps = [(0.62, 0.0), (rng.uniform(0.42, 0.50), 0.09)]
    rng.shuffle(lumps)
    lumps.append((rng.uniform(0.70, 0.84), 0.03))  # a shoulder before the high end
    ends = [0.02, rng.uniform(0.30, 0.38), rng.uniform(0.52, 0.60), rng.uniform(0.72, 0.78)]
    # Along the run: (y, height, how much of the skin is off on the side s, on the other one).
    rows = []
    for (high, off), y0, y1 in zip(lumps, ends, ends[1:]):
        tilt = rng.uniform(-0.09, 0.09)
        for y, k in ((y0 + 0.025 * bool(rows), -0.5), (y1 - 0.01, 0.5)):
            rows.append((y, min(high + tilt * k, crest(y) - 0.02), off + rng.uniform(0.0, 0.05), rng.uniform(0.0, 0.05) + 0.4 * off))
    if blade:
        rows += [(0.80, rng.uniform(0.84, 0.92), 0.02, 0.0), (0.91, 0.80, 0.0, 0.03), (1.0, rng.uniform(0.66, 0.74), 0.0, 0.0)]
    else:
        rows += [(ends[-1] + 0.03, rng.uniform(0.84, 0.94), 0.03, 0.0), (rng.uniform(0.86, 0.90), TOP, 0.0, 0.0), (1.0, TOP, 0.0, 0.0)]
    rings, kinds = [], []
    for i, (y, high, *off) in enumerate(rows):
        full = not blade and i >= len(rows) - 2
        half = 0.045 if blade and i == len(rows) - 1 else HALF - 0.10 * (blade and i == len(rows) - 2)
        side = []
        for k, e in ((1, off[s < 0]), (-1, off[s > 0])):
            foot = min(rng.uniform(0.33, 0.45), high - 0.10)
            j = 0 if full or i == 0 else rng.uniform(-0.028, 0.028)
            edge = high - 0.05 if full else high - rng.uniform(0.03, 0.09)
            at = max(half - e, 0.03)
            side.append([(k * half, y, 0), (k * half, y, foot), (k * at, y + j * 0.4, foot + 0.02), (k * at, y + j, edge), (k * max(at - 0.05 - (0 if full else rng.uniform(0, 0.05)), 0.012), y - j, high if full else high + rng.uniform(-0.035, 0.03))])
        # Counter-clockwise, seen from the end the run grows to.
        rings.append([b.bm.verts.new(p) for p in side[0][:1] + side[1] + side[0][:0:-1]])
        kinds.append((full, off[s < 0] > 0.035, off[s > 0] > 0.035))
    parts = []
    for i in range(len(rings) - 1):
        lo, hi = rings[i], rings[i + 1]
        full = kinds[i][0] and kinds[i + 1][0]
        bare = [kinds[i][k] or kinds[i + 1][k] for k in (1, 2)]
        # Points of a ring: 0 right foot; 1 to 5 left, going up; 6 to 9 right, coming down.
        skin = {1: "wall", 2: "rubble" if bare[1] else "wall", 3: "rubble" if bare[1] else "wall", 4: "wall" if full else "rubble", 5: "wall" if full else "rubble",
                6: "wall" if full else "rubble", 7: "rubble" if bare[0] else "wall", 8: "rubble" if bare[0] else "wall", 9: "wall"}
        parts.append(skin)
        for k, part in skin.items():
            m = (k + 1) % 10
            b.face((lo[k], lo[m], hi[m], hi[k]), part)
    for i, skin in enumerate(parts):
        for k in skin:
            if k > 1 and skin[k] != skin[k - 1] or k in (1, 4, 7):
                b._seam(rings[i][k], rings[i + 1][k])
            if i and parts[i - 1][k] != skin[k]:
                b._seam(rings[i][k], rings[i][(k + 1) % 10])
    b.face(rings[-1], "rubble" if blade else "wall")
    for k in range(10):
        b._seam(rings[-1][k], rings[-1][(k + 1) % 10])


def heap(b, seed, sides):
    """What has come down: unequal pieces beside the runs, some leaning on the wall, small ones between them. sides: 0 to 3, the runs, from +Y
    clockwise."""
    import math
    import random

    from mathutils import Matrix, Vector

    rng = random.Random(seed)
    for n, side in enumerate(sides):
        for k in ((1, -1) if len(sides) < 3 else (rng.choice((1, -1)),)):
            big = (n == 0) == (k > 0)
            y = rng.uniform(0.42, 0.70)
            spots = [(k * (HALF + 0.05), y, rng.uniform(0.21, 0.27) if big else rng.uniform(0.12, 0.16), True), (k * rng.uniform(0.33, 0.42), y + rng.choice((-0.2, 0.19)), rng.uniform(0.06, 0.10), False),
                     (k * rng.uniform(0.40, 0.56), y + rng.uniform(-0.12, 0.12), rng.uniform(0.045, 0.065), False)]
            for x, y, size, leans in spots if big else spots[:2]:
                points = [Vector((i * size * rng.uniform(0.30, 0.62), j * size * rng.uniform(0.34, 0.75), h * size * rng.uniform(0.16, 0.36))) for i in (-1, 1) for j in (-1, 1) for h in (-1, 1)]
                pose = Matrix.Rotation(rng.uniform(-0.6, 0.6), 4, "Z") @ Matrix.Rotation(k * rng.uniform(0.7, 1.0) if leans else rng.uniform(-0.3, 0.3), 4, "Y")
                low = min((pose @ p).z for p in points)
                turn = Matrix.Rotation(math.radians(-90 * side), 4, "Z")
                walls.solid(b, points, rng.choice(("wall", "rubble")), pose=turn @ Matrix.Translation((x, y, -low - 0.012)) @ pose)


def brace_points(toe, half, top, sides=(-1, 1), thick=0.17):
    """A-shaped plate across the run, along X, its edges cut off."""
    out = []
    for s in sides:
        for y in (-1, 1):
            out += [(s * (toe - 0.03), y * thick, 0), (s * (toe - 0.03), y * thick, 0.05), (s * (half - 0.02), y * thick, top - 0.045),
                    (s * toe, y * (thick - 0.045), 0), (s * toe, y * (thick - 0.045), 0.075), (s * half, y * (thick - 0.045), top)]
    if len(sides) == 1:
        out += [(0, y * thick, z) for y in (-1, 1) for z in (0, top - 0.045)]
    return out


def brace(b, state, seed, toe=TOE, half=0.34, top=1.07, sides=(-1, 1)):
    """Damaged: each leg is broken through; the upper part has slipped, and of one leg only the foot is left below a bite."""
    points = brace_points(toe, half, top, sides)
    if not state:
        return walls.solid(b, points, "brace")
    import random

    rng = random.Random(seed)
    for s in sides:
        hard = s == (1 if seed % 2 else -1) or len(sides) == 1
        u = half + (0.42 if hard else 0.58) * (toe - half)  # where the leg is broken, from the middle of the wall
        z = top * (toe - u) / (toe - half)
        gap = 0.13 if hard else 0.035
        a, c = rng.uniform(0.35, 0.7), rng.uniform(-0.35, 0.35)
        walls.solid(b, points, "brace", "rubble", [((s * u, 0, z), (-s, c, a)), ((s * toe, 0.13, 0.05), (0.5 * s, 0.9, 0.5))] + [((s * (u + 0.1), -0.1, z - 0.03), (-0.3 * s, -0.9, 0.7))] * hard)
        walls.solid(b, [p for p in points if p[0] * s > 0] + [(0, y, h) for y in (-0.17, 0.17) for h in (0, top)], "brace", "rubble",
                    [((s * (u - gap), 0, z), (s, -c, -a)), ((s * half, 0.12 * c, top - 0.05), (0.6 * s, 0.5, 1.0)), ((s * (u - gap), 0.10, z * 0.7), (0.8 * s, 0.9, -0.2))]
                    + [((0, 0, top - 0.13), (0.45 * s, -0.4, 1))] * hard
                    + [((s * (half + 0.10), -0.17, top - 0.32), (0.5 * s, -1, 0.35 + 0.3 * a)), ((s * half * 0.4, 0.17, top - 0.10), (0.1, 0.8, 0.9))])


def boss(b, state, seed):
    """Flat block over a crossing, down to the ground in the corners between the runs."""
    points = [(x * k, y * k, z) for z, k in ((0.0, 1.0), (1.01, 1.0), (1.07, 0.85)) for x, y in ((0.33, 0.20), (0.20, 0.33), (-0.20, 0.33), (-0.33, 0.20), (-0.33, -0.20), (-0.20, -0.33), (0.20, -0.33), (0.33, -0.20))]
    cuts = [((0.16, -0.16, 0.98), (0.8, -0.5, 0.9)), ((-0.05, 0.22, 0.95), (-0.5, 0.9, 0.8)), ((0.24, 0.02, 0.62), (1, 0.3, -0.2))] if state else ()
    walls.solid(b, points, "brace", "rubble", cuts)


def whole(b, name, m, state):
    k = 10 * list(walls.SHAPES).index(name)
    for i, side in enumerate((walls.N, walls.E, walls.S, walls.W)):
        blade = not m & side and side in (walls.N, walls.S) and name in ("single", "end")
        if m & side or blade:
            with b.at(rot=(0, 0, -90 * i)):
                block(b, state, 2 + i + k, blade)
    if name == "corner":
        with b.at(rot=(0, 0, 45)):
            brace(b, state, 7 + k, 1.05, 0.30, 1.13)
    elif name in ("tee", "cross"):
        boss(b, state, 8 + k)
        if name == "tee":
            brace(b, state, 9 + k, sides=(-1,), half=0.33, top=1.04)
    else:
        brace(b, state, 7 + k)
    if state:
        heap(b, 3 + k, [i for i, side in enumerate((walls.N, walls.E, walls.S, walls.W)) if m & side or (side in (walls.N, walls.S) and name in ("single", "end"))])


def stump(b, seed):
    a, s = seed % 2, 1 - 2 * (seed % 2)
    points = section(0.36, 0.59) + section(0.62, 0.98) + section(1.0, TOP)
    walls.solid(b, points, "wall", "rubble", [((0.04 * s, 0.92, 0.84 - 0.08 * a), (0.45 * s, -0.25, 1.0)), ((0, 0.72, 0.64 - 0.10 * a), (-0.35 * s, -0.80, 0.8)),
                                              ((0.10 * s, 0.50, 0.33), (0.8 * s, -0.8, 0.5)), ((-0.16 * s, 0.85, 0.63), (-1.0 * s, 0.1, 0.45)),
                                              ((0.17 * s, 0.86, 0.53), (0.9 * s, 0.1, 0.5)), ((-0.12 * s, 0.56, 0.29), (-0.8 * s, -0.7, 0.45))])
    walls.crumbs(b, [(0.36 * s, 0.62, 0.20, "wall"), (-0.40 * s, 0.76, 0.15, "wall"), (0.12 * s, 0.24, 0.13, "rubble"), (0.70 * s, 0.34, 0.11, "wall"), (-0.55 * s, 0.30, 0.08, "rubble")], seed)


def shape(b, variant):
    if variant == "ruined":
        for name in walls.STUMPS:
            b.bone = name
            with b.at(loc=(PIECES[name][0], 0, 0)):
                if name == "crumbs":
                    walls.crumbs(b, [(0.14, -0.10, 0.13, "wall"), (-0.26, 0.12, 0.10, "rubble"), (0.34, 0.20, 0.08, "wall"), (-0.10, -0.36, 0.08, "rubble")], 8)
                else:
                    stump(b, 1 if name == "stump_a" else 2)
    else:
        for name, m in walls.SHAPES.items():
            b.bone = name
            with walls.inside_cell(b, PIECES[name][0]):
                whole(b, name, m, variant)
    prune(b)


# --- Paint. ---


def cast(t, sel, q, tone, calm=1.0, seed=0):
    """Nod's dark cast concrete, for walls and gates: near black and neutral, with soft clouds, damp runs, pores and fine grit. Nothing in it is
    large or strong enough to be found again in the next cell of a row. q: places in metres that the noise is read at; tone: lightness (L)
    per texel; calm: 0 where the part goes on in a neighbour, so that both have the same tone there. Without finish()."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    up = np.abs(t.n[sel, 2])
    side = step(0.8, 0.5, up)
    by = 9 * (noise(q, 2.3, 4, 401 + seed) - 0.5) * calm + 9 * (noise(q, 6.5, 4, 402 + seed) - 0.5) * (0.4 + 0.6 * calm)
    by -= 6 * side * step(0.50, 0.68, noise(q * np.array((9, 9, 0.9), np.float32), 1.0, 4, 403 + seed)) * (0.3 + 0.7 * calm)
    by += 4 * side * step(0.56, 0.70, noise(q * np.array((17, 17, 1.6), np.float32), 1.0, 3, 404 + seed))
    grit = noise(q, 34, 3, 405) - 0.5
    pore = step(0.70, 0.76, noise(q, 26, 2, 406)) * step(0.40, 0.60, noise(q, 3.1, 2, 407 + seed))
    by += 16 * grit - 9 * pore
    main = m.P["nod_main"]
    t.col[sel] = m.shade(np.broadcast_to(main, (int(sel.sum()), 3)), np.asarray(tone) - 33 + by)
    m.retint(t, sel, to=(275, 1.3))  # the sun of the game adds the yellow
    t.metal[sel], t.team[sel] = 0, 0
    t.rough[sel] = np.clip(0.86 + 0.25 * grit, 0.6, 1)
    t.h[sel] += 0.004 * noise(q, 13, 4, 408) + 0.0015 * grit - 0.003 * pore


def weather(t, sel, q, calm=1.0, high=0.20, k=0.62, worn=11.0):
    """What stands on the ground: dark damp in the creases, ragged dirt at the foot, edges worn pale in places."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    z, ao = t.p[sel, 2], t.ao[sel]
    rag = noise(q, 6.5, 4, 411) - 0.5
    m.darken(t, sel, 9 * step(0.62, 0.22, ao) + 6 * step(0.55, 0.0, z) * step(0.8, 0.4, np.abs(t.n[sel, 2])))
    m.smudge(t, sel, "mud", k * step(1.0, 0.1, (z + 0.24 * rag) / high) * (0.45 + 0.55 * step(0.36, 0.58, noise(q, 2.1, 2, 412)) * calm))
    m.smudge(t, sel, "stain", 0.16 * step(0.52, 0.66, noise(q, 4.4, 4, 413)) * step(0.75, 0.1, z) * calm)
    edge = t.edge[sel] * step(0.42, 0.58, noise(q, 7.5, 3, 414)) * step(0.10, 0.25, z)
    m.darken(t, sel, -worn * edge)


def fangs(run, way, z, top):
    """Metres into the pale paint of the flanks, negative outside: a broad rim under the top edge and the saw, after the original. From buttress to
    buttress three blades hang from the rim and two stand on the ground between them, so that the dark between them is a bold zigzag. run:
    metres from the middle of the cell; way: 0 or 1, for the two sides of a cell, whose blades differ a little. The blade in the middle of
    the "W" is on the edge of the cell and the same for both."""
    import numpy as np

    rim = 0.175
    out = rim - (top - z)
    for k, blades in enumerate((((1.0, 0.225, 0.24), (0.420, 0.205, 0.26), (0.705, 0.215, -0.52)), ((1.0, 0.225, 0.24), (0.395, 0.215, 0.22), (0.715, 0.195, -0.57)))):
        for at, wide, tip in blades:
            if tip > 0:  # hangs: from the rim down to the tip
                share = (z - tip) / np.maximum(np.interp(at, (0.19, 0.76), (DIP, TOP)) - rim - tip, 0.1)
                end = z - tip
            else:  # stands on the ground
                share, end = 1 - z / -tip, -tip - z
            half = 0.5 * (0.060 + (wide - 0.060) * np.clip(share, 0, 1.25))
            out = np.where(way == k, np.maximum(out, np.minimum(half - np.abs(run - at), end)), out)
    return out


def rim(t, sel, q, into, pale, k=1.0):
    """The pale rim: worn and washed out concrete in low relief with a ragged border. into: metres into it, negative outside."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    into = into + 0.012 * (noise(q, 13, 4, 421) - 0.5) + 0.010 * (noise(q, 38, 2, 422) - 0.5)
    w = k * step(-0.006, 0.010, into)
    kept = w * (0.62 + 0.38 * step(0.36, 0.56, noise(q, 8, 4, 423)))
    m.darken(t, sel, 4.5 * step(-0.035, -0.006, into) * (1 - w) * k)
    c = m.shade(np.broadcast_to(m.P["nod_panel"], (int(sel.sum()), 3)), np.asarray(pale) - 46 + 13 * (noise(q, 30, 3, 424) - 0.5) + 7 * (noise(q, 6, 3, 425) - 0.5))
    t.col[sel] = mix(t.col[sel], c, 0.92 * kept)
    t.h[sel] += 0.010 * w


def broken(t, sel, q, tone=29.0, seed=0, coarse=False):
    """Fresh breaks in this concrete: rough, with pale grit and dark holes; darker towards what lies deep. coarse: lumps, pits and stones of 2 to
    6 cm, that tell a break from an old face at the normal zoom."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    lump, grit = noise(q, 8, 4, 431 + seed) - 0.5, noise(q, 27, 3, 432) - 0.5
    by = 22 * lump + 34 * grit + 8 * step(0.62, 0.72, noise(q, 19, 2, 433)) - 12 * step(0.55, 0.25, t.ao[sel])
    t.col[sel] = m.shade(np.broadcast_to(m.P["nod_main"], (int(sel.sum()), 3)), tone - 33 + by)
    if coarse:
        stones, pits = step(0.565, 0.625, noise(q, 15, 3, 434)), step(0.555, 0.63, noise(q, 12, 3, 435))
        m.darken(t, sel, 17 * pits - 15 * stones * (1 - pits))
        t.h[sel] += 0.012 * stones - 0.018 * pits
    m.retint(t, sel, to=(85, 1.0))
    t.metal[sel], t.team[sel], t.rough[sel] = 0, 0, 0.95
    t.h[sel] += 0.012 * lump + 0.012 * grit


def paint(t, variant):
    from paint_lib import fractures, noise, step

    import materials as m
    import numpy as np

    p, at = walls.local(t.p, 3 if variant == "ruined" else 6)
    q = (p + np.stack([at * 2.7, at * 1.3, 0 * at], 1)).astype(np.float32)
    x, y, z = p.T
    n = np.abs(t.n)
    up = t.n[:, 2]
    reach = np.maximum(np.abs(x), np.abs(y))
    calm = step(0.985, 0.80, reach)
    wall, brace = t["wall"], t["brace"]
    # The run goes on in the next cell: no rounding and no worn edge there, which draw a pale line down the wall.
    on = wall & (reach > 0.965) & (np.where(np.abs(x) > np.abs(y), n[:, 0], n[:, 1]) < 0.7)
    t.edge[on] = t.bend[on] = 0
    tan = t.tan[t.on]
    tan[on] = 0, 0, 1
    t.tan[t.on] = tan
    tone = np.full(len(p), 15.0, np.float32)
    tone[wall] = np.where(up[wall] > 0.6, 34, 14)
    # The outer slopes of the buttresses are pale, their sides dark, with a shallow field along the middle of the slope.
    slope = step(0.24, 0.34, up) * brace
    tone = tone + 20 * slope
    s = wall | brace
    cast(t, s, q[s], tone[s], calm[s])
    if not variant:
        across = np.where(at == 3, np.abs(x - y) / np.sqrt(2), np.where(np.abs(x) > 0.30, np.abs(y), 9))
        off = across + 0.020 * (noise(q, 12, 3, 441) - 0.5)
        field = step(0.062, 0.046, off) * slope * step(0.92, 0.86, up) * step(0.09, 0.16, z)
        m.darken(t, s, (6.5 * field - 7 * step(0.060, 0.085, off) * step(0.35, 0.55, noise(q, 7, 3, 442)) * slope)[s])
        t.h -= 0.006 * field
    # Rim and fangs on the flanks of the runs.
    along_y = ((np.abs(np.abs(x) - HALF) < 0.09) | ((np.abs(x) < HALF) & (np.abs(y) > 0.75))) & (n[:, 0] > n[:, 1]) & (np.abs(y) > np.abs(x) - 0.02)
    along_x = (np.abs(np.abs(y) - HALF) < 0.09) & (n[:, 1] > n[:, 0]) & (np.abs(x) > np.abs(y) - 0.02)
    flank = wall & (np.abs(up) < 0.8) & (along_y | along_x)
    run = np.where(along_y, y, x)
    way = ((run > 0) ^ (np.where(along_y, x, y) > 0)).astype(int)
    f = flank
    top = np.interp(np.abs(run), (0.19, 0.76), (DIP, TOP))
    worn = 0.014 * (noise(q, 3.0, 2, 443) - 0.5) * calm
    saw = fangs(np.abs(run) + worn, way, z, top)
    rim(t, f, q[f], saw[f], 49.0, step(0.95, 0.8, np.abs(up))[f])
    pale = f & (saw > 0)
    weather(t, s, q[s], calm[s], 0.20, np.where(pale[s], 0.24, 0.62), np.where(wall[s], 5.0, 11.0))
    s = t["rubble"]
    broken(t, s, q[s], 29.0, 0, True)
    weather(t, s, q[s], 1.0, 0.12, 0.45)
    if variant:
        s = wall | brace
        crack = (fractures(p) * step(0.46, 0.58, noise(q, 1.9, 2, 444)) * calm)[s]
        m.darken(t, s, 15 * crack)
        t.h[s] -= 0.006 * crack
        soot = step(0.56, 0.74, noise(q, 2.4, 4, 445)) * step(0.10, 0.6, z) * calm
        m.smudge(t, np.ones(len(p), bool), "gap", 0.55 * soot)
