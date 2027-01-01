"""GDI wall, one cell, one mesh for every shape (walls.SHAPES). After the original (GAWALL) and the shapes of Rewire: a gold
plate whose coping rises in two hooks towards the middle, collared posts at the edges of the cell, sloping concrete slabs
leaning on both sides. Corners have a square post with a hole and a low block outside, open ends a faceted concrete bunker.
Three stages: whole, damaged (slabs cracked, hooks and posts broken) and ruined (stumps of the posts, rubble)."""
import walls

NAME = "gdi_wall"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_wall_art.tres"
SIZE = {"": 2048, "damaged": 2048, "ruined": 512}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "damaged", "ruined")
PARTS = ["slab", "core", "coping", "torn"]
CONNECTS = ("GDI_WALL", "GDI_GATE_A", "GDI_GATE_B", "GDI_COMPONENT_TOWER")
PIECES = walls.shape_pieces()
SHARP = 24
BEVEL = 0.014
# The contact face at the edge of the cell, upright and flat; gdi_component_tower has the same on its blocks.
CONTACT_HALF, CONTACT_TOP = 0.26, 0.93
# Corner: the pillar and the box at its foot, from their outer to their inner faces, in x and in y.
PILLAR, FOOT, LEDGE = (-0.39, 0.18), (-0.58, 0.22), 0.57
CORE, TOE, BACK = 0.19, 0.80, 0.13  # half the plate's thickness, foot of the slabs, where they touch the plate


def box(x0, x1, y0, y1, z0, z1, cut=0.0):
    """Points of a block, its upper edges cut off."""
    out = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1 - cut)]
    return out + [(x, y, z1) for x in (x0 + cut, x1 - cut) for y in (y0 + cut, y1 - cut)] if cut else out


def metalled(normal, at):
    """Gold sides, grey top."""
    return "coping" if normal.z > 0.35 and abs(at.y) < 0.5 else "core"


def post(b, state, seed):
    lower = box(-0.235, 0.235, 0.865, 1.0, 0, 0.655)
    c = CONTACT_HALF
    collar = [(x, y, z) for x in (-c, c) for y in (0.855, 1.0) for z in (0.65, 0.86)] + [(x, y, CONTACT_TOP) for x in (-0.20, 0.20) for y in (0.88, 1.0)]
    walls.solid(b, lower, "core")
    if state == "" or seed % 3:
        walls.solid(b, collar, "coping", "torn", [((0.17, 0.95, 0.90), (0.8, -0.35, 0.6))] if state else ())
    else:  # the collar is gone, the post broken
        walls.solid(b, box(-0.215, 0.215, 0.865, 1.0, 0.66, 0.90), "core", "torn", [((-0.05, 0.93, 0.82), (0.45, -0.2, 1.0))])


# Lower rear edge of a hook, deep in the plate: its end is undercut, or a sliver of it shows as a row of dark dots.
REAR = (0.50, 0.965)


def hook(b, tip, state, seed):
    line = [(tip, 1.05), (max(tip, 0.21), 1.045), (0.33, 1.0), (0.40, 0.95), REAR, (0.645, 1.045), (0.56, 1.08), (0.45, 1.10), (0.32, 1.11), (tip, 1.11)]
    if state:
        # Bitten off at the tip, or down to its root.
        if seed % 3 == 1:
            line = [(0.44, 0.99), (0.46, 0.95), REAR, (0.645, 1.045), (0.58, 1.07), (0.54, 1.045), (0.50, 1.085), (0.46, 1.06)]
        else:
            line = [(0.23, 1.035), (0.33, 1.0), (0.40, 0.95), REAR, (0.645, 1.045), (0.56, 1.08), (0.45, 1.10), (0.36, 1.105), (0.31, 1.07)]
    walls.plate(b, line, 0.235, lambda n, at: "torn" if state and n.y < -0.35 and at.y < 0.56 else "coping")


def slab_points(side, mitre, start=0.075):
    """Slab on one side of an arm. mitre: another arm is there; the two slabs meet in a valley on the diagonal."""
    if mitre:
        return [(side * x, y, z) for x, y, z in (
            (BACK, BACK, 0), (BACK, 0.74, 0), (0.74, 0.74, 0), (0.74, 0.74, 0.165), (0.25, 0.25, 0.72), (0.25, 0.74, 0.72), (BACK, BACK, 0.77), (BACK, 0.74, 0.77))]
    return [(side * x, y, z) for y in (start, 0.74) for x, z in ((BACK, 0), (TOE, 0), (TOE, 0.10), (0.25, 0.72), (BACK, 0.77))]


def slab(b, side, mitre, state, seed, start):
    points = slab_points(side, mitre, start)
    if state:
        walls.shards(b, points, "slab", "torn", seed, "z" if seed % 2 else "y", 3, (0.66, 0.90), 0.045, 4)
    else:
        walls.solid(b, points, "slab")


def arm(b, m, side, state, seed):
    """Everything but the plate towards the neighbour at `side`, one of the bits of m."""
    quarters = {walls.N: 0, walls.E: 1, walls.S: 2, walls.W: 3}[side]
    near = walls.turned(m, 4 - quarters)  # the neighbours as this arm sees them, itself at +Y
    with b.at(rot=(0, 0, -90 * quarters)):
        post(b, state, seed)
        bend = near in (walls.N | walls.E, walls.N | walls.W)  # of a corner
        start = FOOT[1] - 0.01 if bend else 0.075
        hook(b, 0.19 if bend else 0.07 if near in (walls.N, walls.N | walls.S) or (near == 7 or near == 13) else 0.27, state, seed)
        slab(b, 1, near & walls.E, state, seed, start)
        slab(b, -1, near & walls.W, state, seed + 11, start)


def core(b, m, turn, low, state):
    """The gold plate along Y, as far as there are neighbours."""
    half = [(0.0, low), (0.17, low), (0.37, 0.98), (0.62, 1.035), (0.87, 0.90), (0.87, 0.0)]
    if state:
        half = [(0.0, low - 0.10), (0.10, low), (0.22, low - 0.14), (0.33, 0.95), (0.42, 0.87), (0.62, 1.03), (0.87, 0.90), (0.87, 0.0)]
    bare = [(0.0, low), (0.10, low), (0.10, 0.0)]
    right, left = (half if m & s else bare for s in (walls.N, walls.S))
    line = [(-y, z) for y, z in left[::-1]] + right[1:]
    with b.at(rot=(0, 0, turn)):
        walls.plate(b, [(0 if abs(y) < 1e-6 else y, z) for y, z in line][::-1], CORE, metalled)


def bunker(b, state, seed, low=1.0):
    """Faceted end of a run, towards +Y."""
    rings = [[(0.80, 0.075, 0), (0.80, 0.50, 0), (0.40, 0.97, 0)], [(0.80, 0.075, 0.10), (0.80, 0.50, 0.10), (0.40, 0.97, 0.10)],
             [(0.474, 0.075, 0.468), (0.474, 0.50, 0.468), (0.27, 0.85, 0.49)], [(0.25, 0.075, 0.72), (0.25, 0.42, 0.72), (0.16, 0.66, 0.68)],
             [(0.15, 0.075, 0.87), (0.15, 0.36, 0.85), (0.10, 0.50, 0.80)]]
    points = [(s * x, y, z * low) for ring in rings for x, y, z in ring for s in (-1, 1)]
    if state:
        walls.shards(b, points, "slab", "torn", seed, "y", 4, (0.74, 0.92), 0.05, 4)
    else:
        walls.solid(b, points, "slab", sharp=20)


def corner(b, state):
    """Outside a corner between +Y and +X: one stepped gold body, a closed box as the foot and the pillar rising out of it. The
    slabs begin at the sides of the box."""
    (x0, x1), (f0, f1), c = PILLAR, FOOT, 0.022

    def skin(normal, at):
        return "core"

    walls.solid(b, box(f0, f1, f0, f1, 0, LEDGE, 0.03), skin, "torn", [
        ((-0.50, -0.50, 0.53), (-0.75, -0.55, 0.75)), ((0.13, -0.55, 0.46), (0.55, -0.9, 0.6)), ((-0.56, 0.10, 0.44), (-0.95, 0.35, 0.45))] if state else ())
    walls.solid(b, box(x0, x1, x0, x1, LEDGE - 0.07, 1.06), "core", "torn", [((-0.29, -0.32, 0.97), (-0.55, -0.75, 0.9))] if state else ())
    walls.solid(b, box(x0 - c, 0.265, x0 - c, 0.265, 1.045, 1.15, 0.03), "coping", "torn", [((-0.24, -0.24, 1.07), (-0.62, -0.78, 0.15))] if state else ())


def whole(b, name, m, state):
    vertical, across = m & (walls.N | walls.S), m & (walls.E | walls.W)
    if vertical:
        core(b, m, 0, 0.82, state)
    if across:
        core(b, walls.turned(m, 3), -90, 0.80, state)
    for i, side in enumerate((walls.N, walls.E, walls.S, walls.W)):
        if m & side:
            arm(b, m, side, state, 3 + 2 * i + 7 * list(walls.SHAPES).index(name))
    if name == "single":
        walls.solid(b, box(-0.17, 0.17, -0.10, 0.10, 0, 0.76, 0.02), metalled)
        bunker(b, state, 5, 0.88)
        with b.at(rot=(0, 0, 180)):
            bunker(b, state, 9, 0.88)
    elif name == "end":
        with b.at(rot=(0, 0, 180)):
            bunker(b, state, 6)
    elif name == "corner":
        corner(b, state)
    else:
        if name in ("tee", "cross"):  # floor of the notch where the hooks meet
            walls.solid(b, box(-0.265 if name == "cross" else -0.17, 0.265, -0.265, 0.265, 0.55, 0.99 - 0.15 * bool(state), 0.03), "coping")
    if state:
        x = 0.80 if name != "corner" else -0.45
        walls.crumbs(b, [(0.86, 0.02, 0.13, "slab"), (0.93, 0.50, 0.09, "slab"), (-0.90, -0.12, 0.12, "slab"), (0.88, -0.60, 0.10, "core"), (x * -1.1, 0.70, 0.08, "slab")], 3)


def stump(b, seed):
    """What is left of a post at the edge of the cell, towards +Y: torn upright, a rag of the plate, stones towards the middle."""
    a = seed % 2
    s = 1 - 2 * a
    walls.solid(b, box(-0.225, 0.225, 0.78, 1.0, 0, 0.62), "core", "torn",
                [((0.10 * s, 0.90, 0.58), (0.45 * s, -0.25, 0.9)), ((-0.17 * s, 0.92, 0.54), (-0.8 * s, 0.15, 0.6)), ((0.0, 0.84, 0.50), (0.1 * s, -0.9, 0.55)), ((0.20 * s, 0.85, 0.2), (0.9 * s, -0.7, 0.1))])
    walls.solid(b, box(-CORE, CORE, 0.50, 0.86, 0, 0.40), "core", "torn",
                [((0, 0.70, 0.24), (0.25 * s, -0.75, 0.8)), ((0.10 * s, 0.70, 0.16), (0.9 * s, -0.4, 0.5)), ((-0.12 * s, 0.62, 0.10), (-0.8 * s, -0.6, 0.4))])
    walls.solid(b, box(-CONTACT_HALF, CONTACT_HALF, 0.87, 0.985, 0.36, 0.56), "coping", "torn",
                [((-0.10 * s, 0.9, 0.5), (0.9 * s, 0.0, 0.25)), ((-0.20 * s, 0.9, 0.50), (-0.6 * s, -0.3, 1.0))])
    walls.crumbs(b, [(-0.30 * s, 0.66, 0.15, "core"), (0.24 * s, 0.40, 0.15, "core"), (-0.44 * s, 0.44, 0.11, "slab"), (0.46 * s, 0.70, 0.13, "slab"),
                     (-0.12 * s, 0.30, 0.09, "core"), (0.62 * s, 0.30, 0.08, "slab"), (-0.62 * s, 0.82, 0.08, "core")], seed)


def shape(b, variant):
    from kit import prune

    if variant == "ruined":
        for name in walls.STUMPS:
            b.bone = name
            with b.at(loc=(PIECES[name][0], 0, 0)):
                if name == "crumbs":
                    walls.crumbs(b, [(0.10, -0.06, 0.12, "core"), (-0.24, 0.10, 0.09, "slab"), (0.30, 0.22, 0.07, "core"), (-0.08, -0.32, 0.08, "slab")], 8)
                else:
                    stump(b, 1 if name == "stump_a" else 2)
    else:
        for name, m in walls.SHAPES.items():
            b.bone = name
            with walls.inside_cell(b, PIECES[name][0]):
                whole(b, name, m, variant)
    prune(b)


# --- Paint. gdi_gate_a and gdi_component_tower stand in the same row and use the same three materials. ---


def stone(t, s, seed=0, tone=0.0, high=0.42, weather=1.0):
    """Cast concrete of a wall that stands in the field: medium grey, open pores, washed fields, water marks from the top, earth that
    has splashed up the foot to the height `high` (0: none). Nothing in it is large or single: the same picture stands in every cell of a run."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, step

    if not s.any():
        return
    p = t.p[s]
    m.concrete(t, s)
    m.darken(t, s, 3.5 - tone)
    m.retint(t, s, strong=0.42)
    # Broad soft clouds, then the marks of water: narrow lanes, drawn out along the slope.
    m.darken(t, s, 6 * weather * (noise(p, 2.3, 4, 401 + seed) - 0.5))
    lane = noise(p * np.array((1, 1, 0.16), np.float32), 13, 4, 402 + seed)
    m.darken(t, s, weather * (6.5 * step(0.54, 0.70, lane) - 4.0 * step(0.44, 0.32, lane)) * step(0.02, 0.25, np.abs(t.n[s, 2]) < 0.99))
    m.smudge(t, s, "stain", 0.16 * weather * step(0.52, 0.72, noise(p, (7, 7, 1.2), 4, 403 + seed)))
    # Pores of the casting, single and in groups.
    w, much = g.spots(t, s, 620, (0.004, 0.013), 404 + seed, 0.55)
    t.col[s] = mix(t.col[s], m.shade(t.col[s], -17.0), 0.85 * weather * w * (0.4 + 0.6 * much))
    t.h[s] -= 0.003 * weather * w
    if high:
        climb = p[:, 2] + 0.26 * (noise(p, 5.5, 4, 405 + seed) - 0.5)
        m.smudge(t, s, "mud", 0.66 * weather * step(high, 0.02, climb) * step(0.30, 0.62, noise(p, 11, 4, 406 + seed) + 0.25 * step(0.16, 0.0, climb)))
    t.rough[s] = 0.92
    t.h[s] += 0.0035 * weather * noise(p, 26, 3, 9)


def broken_edges(t, s, seed=0, k=1.0):
    """Outer edges of stone: here and there a corner has come off and shows the paler, rougher inside. Never a line along an edge."""
    import materials as m
    from paint_lib import noise, step

    p = t.p[s]
    d = m.edge_distance(t)[s]
    bite = 0.034 * k * step(0.50, 0.62, noise(p, 5.2, 3, 411 + seed)) * (noise(p, 21, 3, 412 + seed) + 0.35) * step(0.44, 0.52, noise(p, 9, 3, 413 + seed))
    w = step(0.0, 0.006, bite - d)
    m.darken(t, s, -9 * w + 13 * step(0.010, 0.0, abs(bite - d - 0.004)) * (w < 0.5) * (bite > 0.012))
    t.h[s] -= 0.006 * w


def gather(t, s, clean, seed=0):
    """Specks and flakes of paint only in places, more of them at edges and at the foot; elsewhere the paint is as clean as `clean`, the colours before
    them. Evenly spread they look like freckles."""
    import materials as m
    from paint_lib import mix, noise, step

    p = t.p[s]
    near = 0.10 * step(0.09, 0.0, m.edge_distance(t)[s]) + 0.10 * step(0.30, 0.05, p[:, 2])
    t.col[s] = mix(clean, t.col[s], step(0.50, 0.60, noise(p, 2.9, 4, seed) + near))


def ochre(t, s, seed=0, tone=0.0, wear=1.0):
    """GDI's mustard on the posts and plates of a wall: sun and rain have worked on it, it has come off in ragged islands, earth sits at
    the foot. No joints: at this size they look like boards."""
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, step

    if not s.any():
        return
    p = t.p[s]
    m.coat(t, s, "gdi_light", 4 + tone, 3 + seed)
    clean = t.col[s].copy()
    g.flaked(t, s, "gdi_light", 5 + tone, 3 + seed, 0.7 * wear)
    gather(t, s, clean, 426 + seed)
    m.retint(t, s, strong=1.10)
    g.hull_light(t, s, 0.8, 421 + seed)
    g.hull_wear(t, s, 422 + seed, step(0.75, 0.10, p[:, 2]), 0.35 * wear)
    m.smudge(t, s, "stain", 0.20 * step(0.52, 0.66, noise(p, 6.0, 4, 423 + seed)))
    g.nicks(t, s, 424 + seed, wear)
    climb = p[:, 2] + 0.22 * (noise(p, 6.5, 4, 425 + seed) - 0.5)
    m.smudge(t, s, "mud", 0.36 * step(0.26, 0.02, climb))


def trim(t, s, seed=0, tone=0.0, weather=1.0):
    """The grey coping: cast like the slabs, darker, smoother, washed clean on top and with ochre dust in the corners."""
    import materials as m
    from paint_lib import noise, step

    if not s.any():
        return
    stone(t, s, 50 + seed, -9 + tone, 0, weather)
    p, up = t.p[s], t.n[s, 2]
    m.darken(t, s, -4 * step(0.6, 0.95, up) * step(0.40, 0.62, noise(p, 7, 4, 431 + seed)) + 4 * step(0.5, 0.0, up))


def broken_stone(t, s, seed=0):
    """The inside of cast concrete: rough and dull brown grey, stones in it, dark hollows."""
    import materials as m
    from paint_lib import mix, noise, step

    if not s.any():
        return
    p = t.p[s]
    m.concrete(t, s)
    m.retint(t, s, strong=0.55)
    m.darken(t, s, 15 + 15 * (noise(p, 7, 4, 441 + seed) - 0.5) + 11 * step(0.50, 0.36, noise(p, 24, 3, 442 + seed)))
    m.smudge(t, s, "stain", 0.25 * step(0.50, 0.66, noise(p, 9, 3, 443 + seed)))
    t.rough[s], t.metal[s] = 0.95, 0
    t.h[s] += 0.018 * noise(p, 13, 4, 444)


def apart(points, order, gap):
    """Indices from order, each at least gap from those taken before it."""
    import numpy as np

    taken = []
    for i in order:
        if all(np.linalg.norm(points[i] - points[j]) > gap for j in taken):
            taken.append(i)
    return taken


def rifts(t, s, seeds, seed=0, long=0.46, wide=0.014):
    """Cracks on any surface: three to five leave each of the points `seeds` (indices into the texels of s), bend, fork and thin out.
    There are none elsewhere. Returns the mask over s."""
    import numpy as np
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    p, n = t.p[s], t.n[s]
    rng = np.random.default_rng(600 + seed)
    at, width = [], []

    def run(start, normal, angle, length, w):
        a = np.cross(normal, (0.31, 0.22, 0.92))
        a /= np.linalg.norm(a) + 1e-6
        b = np.cross(normal, a)
        here, left = np.array(start, float), length
        while left > 0:
            piece = min(left, rng.uniform(0.03, 0.08))
            k = np.arange(0, piece, 0.004)
            way = np.cos(angle) * a + np.sin(angle) * b
            at.append(here + k[:, None] * way)
            width.append(w * ((left - k) / length) ** 0.7)
            here, left = here + piece * way, left - piece
            if left > 0.10 and rng.random() < 0.28:
                run(here, normal, angle + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), 0.55 * left, 0.65 * w * left / length)
            angle += rng.normal(0, 0.45)

    for i in seeds:
        count, first = rng.integers(3, 6), rng.uniform(0, 6.3)
        for k in range(count):
            run(p[i], n[i], first + 6.283 * (k + rng.uniform(-0.3, 0.3)) / count, long * rng.uniform(0.35, 1.0), wide)
    if not at:
        return np.zeros(len(p), np.float32)
    far, i = cKDTree(np.concatenate(at)).query(p, distance_upper_bound=0.05, workers=8)
    w = np.append(np.concatenate(width), 1.0)[i] * (0.6 + 0.8 * noise(p, 30, 2, 456))
    return step(w, 0.35 * w, far).astype(np.float32)


def shot(t, s, seed=0, d=None, at=None):
    """Stone and paint of a wall under fire: craters with a dark middle and a paler rim, cracks from the largest and from breaks, soot. d: distance to what is torn;
    at: places in metres round the middle of the model, for models of several pieces."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    p = (t.p if at is None else at)[s]
    rng = np.random.default_rng(451 + seed)
    out = (t.ao[s] > 0.35) & (p[:, 2] > 0.12)
    hits = p[out][rng.integers(0, max(out.sum(), 1), int(1.5 * len(p) / t.density**2))]
    size = (0.018 + 0.125 * rng.random(len(hits)) ** 3).astype(np.float32)  # many small ones, few large
    far, i = cKDTree(hits).query(p, workers=8)
    r = far / size[i] + 1.5 * (noise(p, 13, 4, 452) - 0.5)
    pit = step(1.0, 0.72, r)
    m.darken(t, s, 21 * pit * (0.5 + noise(p, 30, 3, 453)) - 6 * step(1.5, 1.05, r) * (1 - pit) + 3 * step(3.0, 1.2, r) * (1 - pit) - 4)
    t.h[s] -= 0.022 * step(1.1, 0.2, r)
    t.team[s] *= 1 - pit
    big = np.flatnonzero((r < 0.12) & (size[i] > 0.062) & out)
    sources = apart(t.p[s], rng.permutation(big)[:400], 0.45)
    if d is not None:
        sources = apart(t.p[s], [*rng.permutation(np.flatnonzero((d < 0.03) & (t.ao[s] > 0.55)))[:600], *sources], 0.34)
    crack = rifts(t, s, sources, seed)
    m.darken(t, s, 24 * crack)
    t.h[s] -= 0.006 * crack
    if d is not None:
        m.smudge(t, s, "soot", 0.42 * step(0.15, 0.02, d + 0.10 * (noise(p, 8, 3, 455) - 0.5)))


def calm(t, s):
    """Before materials.finish(): its ink follows the creases only here and there. Round every edge it looks drawn."""
    from paint_lib import noise, step

    t.bend[s] *= step(0.56, 0.50, noise(t.p[s], 2.6, 3, 461))


def weights(t, s):
    """Distance from every texel of s to the torn material."""
    import numpy as np
    from scipy.spatial import cKDTree

    if not t["torn"].any():
        return np.full(int(s.sum()), 9.0, np.float32)
    return np.minimum(cKDTree(t.p[t["torn"]][::3]).query(t.p[s], distance_upper_bound=0.5, workers=8)[0], 9.0)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p, at = walls.local(t.p, 3 if variant == "ruined" else 6)
    z = p[:, 2]
    # Runs of repeating slabs read as pale concrete. Keep the splash band close to the foot.
    stone(t, t["slab"], tone=4, high=0.17, weather=0.25)
    broken_edges(t, t["slab"], k=0.65)
    ochre(t, t["core"])
    trim(t, t["coping"], tone=2, weather=0.35)
    broken_edges(t, t["coping"], 5, 0.6)
    if variant != "ruined":
        # The top of the corner's box is bare concrete, as in the sprite; its sides are one with the pillar.
        s = t["core"] & (at == 3) & (z > LEDGE - 0.035) & (z < LEDGE + 0.02) & (t.n[:, 2] > 0.5) & (p[:, :2].min(1) < PILLAR[0])
        trim(t, s, tone=2, weather=0.35)
        t.team[s] = 0
    s = t["slab core coping"]
    calm(t, s)
    m.contact(t, t["slab coping"], 0.4)
    m.contact(t, t["core"], 0.2)
    m.finish(t, s, 0.5)
    # The sprite's ochre stays readable in the shade; the box of the corner, low and sheltered, needs the most.
    lift = np.full(len(p), 3.0, np.float32)
    if variant != "ruined":
        here = (at == 3) & (p[:, :2].min(1) < PILLAR[0] + 0.02)
        lift = np.where(here, np.where(z < LEDGE, 10.0, 5.0), lift)
    m.darken(t, t["core"], -lift[t["core"]])
    # Loose stones beside the cell.
    side = np.abs(p[:, :2])
    s = t["slab core"] & (z < 0.14) & (side[:, 0] > 0.815) & (side[:, 1] > 0.27)
    if variant == "damaged":
        m.darken(t, s, -12)
    s = t["slab core coping"]
    t.metal[s] = np.minimum(t.metal[s], 0.25)
    if variant != "ruined":
        # The socket in the cap of a corner.
        s = t["coping"] & (z > 1.11) & (at == 3)
        d = np.hypot(*(p[s, :2] - sum(PILLAR) / 2).T)
        m.darken(t, s, 9 * step(0.21, 0.13, d + 0.05 * (noise(p[s], 14, 3, 461) - 0.5)))
        hole = step(0.125, 0.115, d)
        t.col[s] = mix(t.col[s], 0.5 * m.P["gap"], hole)
        t.ao[s] *= 1 - 0.9 * hole
        t.h[s] -= 0.02 * hole
    broken_stone(t, t["torn"])
    if variant:
        s = t["slab core coping"]
        shot(t, s, 0, weights(t, s), p)
