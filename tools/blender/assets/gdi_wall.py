"""GDI wall, one cell, one mesh for every shape (walls.SHAPES). After the original (GAWALL) and the shapes of Rewire: a gold
plate whose coping rises in two hooks towards the middle, collared posts at the edges of the cell, sloping concrete slabs
leaning on both sides. Corners have a square post with a hole and a low block outside, open ends a faceted concrete bunker.
Three stages: whole, damaged (slabs cracked, hooks and posts broken) and ruined (stumps of the posts, rubble)."""
import walls

NAME = "gdi_wall"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_wall_art.tres"
SIZE = {"": 1024, "damaged": 1024, "ruined": 512}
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


def hook(b, tip, state, seed):
    line = [(tip, 1.05), (max(tip, 0.21), 1.045), (0.33, 1.0), (0.40, 0.95), (0.60, 0.97), (0.645, 1.045), (0.56, 1.08), (0.45, 1.10), (0.32, 1.11), (tip, 1.11)]
    if state:
        # Bitten off at the tip, or down to its root.
        if seed % 3 == 1:
            line = [(0.44, 0.99), (0.49, 0.95), (0.60, 0.97), (0.645, 1.045), (0.58, 1.07), (0.54, 1.045), (0.50, 1.085), (0.46, 1.06)]
        else:
            line = [(0.23, 1.035), (0.33, 1.0), (0.40, 0.95), (0.60, 0.97), (0.645, 1.045), (0.56, 1.08), (0.45, 1.10), (0.36, 1.105), (0.31, 1.07)]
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
        return "coping" if normal.z > 0.35 else "core"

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
    from gdi_component_tower import prune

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


def paint(t, variant):
    from paint_lib import armour, fractures, mix, noise, rgb, step

    import numpy as np

    p, at = walls.local(t.p, 3 if variant == "ruined" else 6)
    # Another place in the noise for every shape.
    q = (p + np.stack([at * 2.7, at * 1.3, 0 * at], 1)).astype(np.float32)
    z = p[:, 2]
    s = t["slab coping"]
    c = mix(rgb(136, 135, 129), rgb(180, 179, 172), noise(q[s], 3.0, 5, 5))
    c = mix(c, rgb(118, 108, 84), 0.40 * step(0.54, 0.76, noise(q[s], (8, 8, 1.6), 4, 7)))
    c = mix(c, rgb(122, 104, 66), 0.55 * step(0.16, 0.02, z[s] + 0.10 * (noise(q[s], 9, 4, 8) - 0.5)))
    c = mix(c, rgb(214, 213, 206), 0.6 * t.edge[s])
    c = c * np.where(t["coping"][s], 0.86, 1.0)[:, None]
    t.col[s] = c * (0.86 + 0.26 * noise(q[s], 34, 3, 6))[:, None]
    t.rough[s] = 0.9
    t.h[s] += 0.004 * noise(q[s], 26, 3, 9)
    armour(t, t["core"], rgb(164, 137, 70), 0.8, 1.0)  # the tone of gdi_component_tower, which stands in the same runs
    if variant != "ruined":
        # The socket in the cap of a corner.
        s = t["coping"] & (z > 1.11) & (at == 3)
        hole = step(0.125, 0.112, np.hypot(*(p[s, :2] - sum(PILLAR) / 2).T))
        t.col[s] = mix(t.col[s], rgb(24, 23, 22), hole)
        t.h[s] -= 0.02 * hole
    if variant != "ruined":
        # Plate joints that run on from the pillar of a corner down its foot.
        s = t["core"] & (at == 3) & (p[:, :2].min(1) < PILLAR[0] + 0.01)
        side = np.where(np.abs(t.n[s, 0]) > np.abs(t.n[s, 1]), p[s, 1], p[s, 0])
        joint = np.maximum(step(0.013, 0.006, np.abs(np.abs(side - sum(PILLAR) / 2) - 0.19)), step(0.013, 0.006, np.abs(z[s] - 0.13)))
        t.col[s] *= 1 - 0.55 * joint[:, None]
        t.h[s] -= 0.006 * joint
        # Shade where the pillar stands on the foot.
        s = t["core coping"] & (at == 3) & (z > LEDGE - 0.02) & (z < LEDGE + 0.2) & (p[:, :2].min(1) < PILLAR[0] + 0.01)
        out = np.maximum(PILLAR[0] - p[s, :2].min(1), z[s] - LEDGE)
        t.col[s] *= 1 - 0.45 * step(0.05, 0.0, out)[:, None]
    if variant:
        # Shot to pieces: pits and lumps, the hollows dark.
        s = t["slab coping" if variant == "damaged" else "slab coping core"]
        lump = noise(q[s], 6.5, 4, 37)
        t.h[s] += 0.050 * lump
        t.col[s] *= (0.78 + 0.32 * step(0.28, 0.66, lump))[:, None]
    s = t["torn"]
    c = mix(rgb(92, 88, 81), rgb(150, 145, 135), noise(q[s], (9, 9, 9), 4, 34))
    t.col[s], t.rough[s] = c * (0.72 + 0.5 * noise(q[s], 40, 3, 35))[:, None], 0.95
    t.h[s] += 0.020 * noise(q[s], 12, 4, 36)
    if variant:
        s = t["slab core coping"]
        crack = fractures(p) * s * step(0.52, 0.62, noise(q, 1.9, 2, 32))
        t.col *= 1 - 0.65 * crack[:, None]
        t.h -= 0.006 * crack
        soot = step(0.50, 0.72, noise(q, 2.4, 4, 33)) * step(0.0, 0.45, z)
        t.col[:] = mix(t.col, rgb(40, 37, 34) * (0.6 + 0.8 * noise(q, 14, 3, 34))[:, None], np.where(t["core torn"], 0.55, 0.20) * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
