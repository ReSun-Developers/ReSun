"""Nod wall, one cell, one mesh for every shape (walls.SHAPES). After the original (NAWALL), Rewire and the press pictures:
dark, uneven concrete blocks that rise from the middle to the edges of the cell, pale teeth hanging down and standing up on
their sides (painted, see saw()), and an A-shaped buttress across the run. Corners have the buttress on the diagonal, open ends taper to a blade.
Three stages: whole, damaged (cracked and bitten) and ruined (stumps at the edges of the cell)."""
import walls

NAME = "nod_wall"
FOLDER, ART = "structures/nod", "structures/nod/nod_wall_art.tres"
SIZE = {"": 1024, "damaged": 1024, "ruined": 512}
VARIANTS = ("", "damaged", "ruined")
# nod_gate_a and nod_gate_b build on this list and call paint(): keep it, and gate_base() below.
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


def saw(run, z):
    """Distance in metres into the teeth on a flank, below 0 outside them. run: distance from the middle of the cell, so that the
    pattern meets itself at every edge between cells and is the same in all shapes."""
    import numpy as np

    top = np.interp(run, (0.19, 0.76), (DIP, TOP)) - 0.05
    down = top - z
    out = 0.05 - down  # rim under the top edge, that the teeth hang from
    for at, wide, low in ((1.0, 0.135, 0.12), (0.70, 0.125, 0.34), (0.43, 0.10, 0.22)):
        long = np.interp(at, (0.19, 0.76), (DIP, TOP)) - 0.05 - low
        out = np.maximum(out, wide * (1 - down / long) - np.abs(run - at))
    for at, wide, high in ((0.855, 0.075, 0.62), (0.565, 0.085, 0.50)):
        out = np.maximum(out, wide * (1 - z / high) - np.abs(run - at))
    return out


def block(b, state, seed, blade=False):
    """Half a run towards +Y; blade: the open end."""
    if state:
        points = [p for y, top in ((0.02, DIP), (0.72, TOP), (0.80 if blade else 1.0, TOP)) for p in section(y, top)]
        if blade:
            points += section(1.0, TOP - 0.03, 0.05)
        walls.shards(b, points, "wall", "rubble", seed, "y", 5, (0.68, 0.92), 0.05, 5, 0.04)
        return
    rings = [section(0.0, DIP), section(0.19, DIP), section(0.76, TOP), section(1.0, TOP)]
    if blade:
        rings[3] = section(1.0, TOP - 0.02, 0.035)
    b.loft(rings, "wall", floor=False)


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
    points = brace_points(toe, half, top, sides)
    if state:
        walls.shards(b, points, "brace", "rubble", seed, "x", 5, (0.68, 0.92), 0.04, 5, 0.03)
    else:
        walls.solid(b, points, "brace")


def boss(b, state, seed):
    """Flat block over a crossing."""
    points = [(x * k, y * k, z) for z, k in ((0.46, 1.0), (1.01, 1.0), (1.07, 0.85)) for x, y in ((0.33, 0.20), (0.20, 0.33), (-0.20, 0.33), (-0.33, 0.20), (-0.33, -0.20), (-0.20, -0.33), (0.20, -0.33), (0.33, -0.20))]
    if state:
        walls.shards(b, points, "brace", "rubble", seed, None, 5, (0.72, 0.90), 0.0, 4)
    else:
        walls.solid(b, points, "brace")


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
        walls.crumbs(b, [(0.62, 0.42, 0.17, "wall"), (0.86, -0.36, 0.12, "rubble"), (-0.66, 0.40, 0.15, "wall"), (-0.48, -0.62, 0.11, "rubble"), (0.45, -0.70, 0.09, "wall")], 3)


def stump(b, seed):
    a, s = seed % 2, 1 - 2 * (seed % 2)
    points = section(0.36, 0.59) + section(0.62, 0.98) + section(1.0, TOP)
    walls.solid(b, points, "wall", "rubble", [((0.04 * s, 0.92, 0.84 - 0.08 * a), (0.45 * s, -0.25, 1.0)), ((0, 0.72, 0.64 - 0.10 * a), (-0.35 * s, -0.80, 0.8)),
                                              ((0.10 * s, 0.50, 0.33), (0.8 * s, -0.8, 0.5)), ((-0.16 * s, 0.85, 0.63), (-1.0 * s, 0.1, 0.45)),
                                              ((0.17 * s, 0.86, 0.53), (0.9 * s, 0.1, 0.5)), ((-0.12 * s, 0.56, 0.29), (-0.8 * s, -0.7, 0.45))])
    walls.crumbs(b, [(0.36 * s, 0.62, 0.20, "wall"), (-0.40 * s, 0.76, 0.15, "wall"), (0.12 * s, 0.24, 0.13, "rubble"), (0.70 * s, 0.34, 0.11, "wall"), (-0.55 * s, 0.30, 0.08, "rubble")], seed)


def shape(b, variant):
    from gdi_component_tower import prune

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


def gate_base(t):
    """The concrete that the gates start from, as it was when they were made."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    p, z = t.p, t.p[:, 2]
    big = noise(p, 2.6, 5, 5)
    c = mix(rgb(50, 50, 51), rgb(82, 81, 80), big)
    c = np.where(t["brace"][:, None], c * 1.25, c)
    run = step(0.46, 0.60, noise(p, (13, 13, 0.9), 3, 24)) * step(0.40, 1.0, z + 0.25 * (noise(p, (9, 9, 1), 3, 25) - 0.5)) * (np.abs(t.n[:, 2]) < 0.7) * t["wall"]
    c = mix(c, rgb(150, 148, 144), 0.62 * run)
    c = mix(c, rgb(140, 139, 136), 0.45 * (t.n[:, 2] > 0.7))
    c = mix(c, rgb(150, 148, 144), 0.45 * t.edge)
    c = mix(c, rgb(96, 82, 62), 0.45 * step(0.30, 0.03, z + 0.22 * (noise(p, 7, 4, 8) - 0.5)))
    t.col[:] = c * (0.84 + 0.30 * noise(p, 34, 3, 6))[:, None]
    t.rough[:], t.metal[:] = 0.8, 0.1
    t.h += 0.004 * noise(p, 26, 3, 9)


def paint(t, variant):
    from paint_lib import fractures, line, mix, noise, rgb, step

    import numpy as np

    if "pad" in t.ids:
        return gate_base(t)
    p, at = walls.local(t.p, 3 if variant == "ruined" else 6)
    q = (p + np.stack([at * 2.7, at * 1.3, 0 * at], 1)).astype(np.float32)
    x, y, z = p.T
    up = t.n[:, 2]
    # Cast in uneven lifts: broad patches, darker runs, pores.
    c = mix(rgb(29, 29, 31), rgb(64, 63, 62), step(0.22, 0.78, noise(q, (2.6, 2.6, 3.4), 5, 5)))
    c = mix(c, rgb(20, 20, 22), 0.55 * step(0.52, 0.74, noise(q, (9, 9, 1.4), 4, 24)) * (np.abs(up) < 0.7))
    c = np.where(t["brace"][:, None], c * 1.22, c)
    # Top faces are worn pale; the teeth are painted below.
    c = mix(c, rgb(112, 111, 108), 0.55 * step(0.55, 0.85, up) * t["wall brace"])
    # Teeth on the flanks of the runs: pale, in low relief, with a dark edge.
    n = np.abs(t.n[:, :2])
    along_y = (np.abs(np.abs(x) - HALF) < 0.09) & (n[:, 0] > n[:, 1]) & (np.abs(y) > np.abs(x) - 0.02)
    along_x = (np.abs(np.abs(y) - HALF) < 0.09) & (n[:, 1] > n[:, 0]) & (np.abs(x) > np.abs(y) - 0.02)
    flank = t["wall"] & (np.abs(up) < 0.6) & (along_y | along_x)
    into = saw(np.where(along_y, np.abs(y), np.abs(x)), z) + 0.012 * (noise(q, 11, 3, 28) - 0.5)
    tooth = step(-0.003, 0.004, into) * flank
    c = mix(c, rgb(146, 145, 140), tooth * (0.55 + 0.35 * noise(q, 7, 3, 25)))
    c = c * (1 - 0.60 * step(-0.045, -0.004, into) * (1 - tooth) * flank)[:, None]
    t.h += 0.030 * step(-0.012, 0.022, into) * flank
    if not variant:
        # Along the slanted back of the buttresses runs a groove.
        across = np.where(at == 3, np.abs(x - y) / np.sqrt(2), np.abs(y))
        groove = line(across, 9, 0.030) * step(0.30, 0.40, up) * step(0.92, 0.85, up) * t["brace"]
        c = mix(c, rgb(118, 117, 113), 0.42 * step(0.30, 0.40, up) * step(0.92, 0.85, up) * t["brace"])
        c *= 1 - 0.62 * groove[:, None]
        t.h -= 0.012 * groove
    c = mix(c, rgb(158, 156, 151), 0.55 * t.edge * step(0.30, 0.55, noise(q, 9, 3, 26)))
    c = mix(c, rgb(88, 76, 58), 0.42 * step(0.22, 0.02, z + 0.16 * (noise(q, 7, 4, 8) - 0.5)))
    c = c * (0.82 + 0.34 * noise(q, 34, 3, 6))[:, None]
    pore = step(0.74, 0.80, noise(q, 30, 2, 27)) * (np.abs(up) < 0.9)
    t.col[:] = c * (1 - 0.35 * pore[:, None])
    t.rough[:], t.metal[:] = 0.86, 0.0
    t.h += 0.006 * noise(q, 14, 4, 9) - 0.004 * pore
    if variant:
        lump = noise(q, 6.0, 4, 37)
        t.h += 0.055 * lump
        t.col *= (0.55 + 0.75 * step(0.32, 0.68, lump))[:, None]
    s = t["rubble"]
    d = mix(rgb(34, 34, 36), rgb(98, 96, 93), noise(q[s], (8, 8, 8), 4, 34))
    t.col[s], t.rough[s] = d * (0.72 + 0.5 * noise(q[s], 40, 3, 35))[:, None], 0.95
    t.h[s] += 0.022 * noise(q[s], 11, 4, 36)
    if variant:
        crack = fractures(p) * step(0.42, 0.54, noise(q, 1.9, 2, 32)) * t["wall brace"]
        t.col *= 1 - 0.75 * crack[:, None]
        t.h -= 0.006 * crack
        soot = step(0.54, 0.74, noise(q, 2.4, 4, 33)) * step(0.10, 0.6, z)
        t.col[:] = mix(t.col, rgb(22, 21, 21) * (0.6 + 0.8 * noise(q, 14, 3, 34))[:, None], 0.60 * soot)
