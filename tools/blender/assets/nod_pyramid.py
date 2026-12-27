"""Pyramid of Nod, 4x4 cells: three storeys of dark, rust-stained plates with grooves between them, a triangular plate in
the owner's colour with the sign of the Brotherhood on every side and a crystal on top. After the sprite NTPYRA (not the
pyramid with girders from the films); the original has no buildup. The walls stand straight on a flat, thin apron of
trodden earth.

grimy() is also used by the Temple of Nod and the Montauk."""
import math

import numpy as np

from nod_hand_of_nod import rubble, soot, unit, wound

NAME = "nod_pyramid"
FOLDER, ART = "structures/nod", "structures/nod/nod_pyramid_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["stone", "lip", "slot", "team", "crystal", "shard", "inner", "beam", "torn", "field", "earth"]
BEVEL = 0.018

HALF, TOP = 3.42, 4.90  # half the side on the ground, and where the slopes would meet
SLOPE = TOP / HALF
JOINTS_Z = (0.47, 1.98, 3.48)  # lower edges of the three glowing joints
GAP, DEEP = 0.15, 0.15
SIGN = (2.70, 0.0118)  # height of the middle of the sign, metres per unit of its outline
CAP = (3.70, 0.75, 4.90)
# Wounds of the damaged one: point, radius.
FACE, CORNER, RIBS = (0.05, -1.44, 2.92), (-2.37, -2.34, 1.55), (2.47, 1.05, 1.35)
LOW = (-0.75, -2.65, 1.10)


FALLEN, TURN = np.array((-0.45, -3.33, 0.44)), (-10, 5, 9)  # the sign that came down


def turned():
    x, y, z = (math.radians(a) for a in TURN)
    rx = np.array(((1, 0, 0), (0, math.cos(x), -math.sin(x)), (0, math.sin(x), math.cos(x))))
    ry = np.array(((math.cos(y), 0, math.sin(y)), (0, 1, 0), (-math.sin(y), 0, math.cos(y))))
    rz = np.array(((math.cos(z), -math.sin(z), 0), (math.sin(z), math.cos(z), 0), (0, 0, 1)))
    return rz @ ry @ rx


def half(z):
    return HALF * (1 - z / TOP)


def on_face(side, u, z, out=0.0):
    """Point on a slope: 0 looks to -Y, 1 to +X, 2 to +Y, 3 to -X; u runs to the right as seen from outside."""
    n = unit((0, -SLOPE, 1))
    p = np.array((u, -half(z), z)) + n * out
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
    return np.array((c * p[0] - s * p[1], s * p[0] + c * p[1], p[2]))


def ring(z, inset=0.0, cut=0.07):
    from asset_lib import rect

    h = half(z) - inset
    return rect(0, 0, z, h, h, cut)


def foot(b):
    """The lowest storey, straight down to the ground."""
    b.loft([ring(0.015), ring(JOINTS_Z[0] - 0.05), ring(JOINTS_Z[0], 0.045)], ["stone", "lip"], cap=False, floor=False)


def apron(b):
    """Trodden earth round the foot: a few centimetres thick, with a soft, irregular outline inside the 4x4 cells."""
    n, rows = 26, ([], [], [], [])
    for side in range(4):
        for i in range(n):
            t = 2 * i / n - 1
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            wall, near = np.array((t * (HALF - 0.12), -(HALF - 0.12))), np.array((t * HALF, -HALF))
            wide = 0.15 + 0.17 * (1 - abs(t) ** 5) + 0.07 * math.sin(i * 0.85 + side * 2.3) + 0.045 * math.sin(i * 1.93 + side) + 0.025 * math.sin(i * 3.1)
            wide = min(max(wide, 0.12), 0.46)
            # Rounded at the corners of the walls.
            turn = 0 if i else -45
            out = np.array((math.sin(math.radians(turn)), -math.cos(math.radians(turn)))) * 0.85 * wide * (1.15 if not i else 1.0)
            for row, p, z in zip(rows, (near + out, near + out * 0.90, near + out * 0.40, wall), (-0.02, 0.005, 0.026, 0.036)):
                row.append((c * p[0] - s * p[1], s * p[0] + c * p[1], z))
    b.loft(list(rows), "earth", cap=False, floor=False)
    rng = np.random.default_rng(9)
    for _ in range(26):  # a few real stones
        side, t, d, size = rng.integers(0, 2), rng.uniform(-3.4, 3.4), rng.uniform(0.07, 0.24), rng.uniform(0.05, 0.12)
        x, y = (t, -HALF - d) if side == 0 else (HALF + d, t)
        rubble(b, ((x, y, size, "earth"),), seed=int(rng.integers(1, 99)))


def joint(b, z):
    """Dark groove all round, with a tube at its back."""
    b.loft([ring(z, 0.02), ring(z + 0.001, DEEP), ring(z + 0.045, DEEP + 0.01), ring(z + 0.055, DEEP - 0.03), ring(z + 0.105, DEEP - 0.01), ring(z + 0.115, DEEP + 0.03), ring(z + GAP, DEEP + 0.02), ring(z + GAP + 0.001, 0.05)],
           "slot", cap=False, floor=False)


def storey(b, z0, z1, close=False):
    rings = [ring(z0, 0.05), ring(z0 + 0.05), ring(z1 - 0.05), ring(z1, 0.045)]
    if close:  # only a collar under the crystal
        rings[1:3] = [ring(z0 + 0.02, 0.01), ring(z0 + 0.03, 0.01)]
    b.loft(rings, ["lip", "stone", "lip"], top="slot", cap=close, floor=False)


def emblem():
    """The outlines of the official sign out of paint_lib.py, which cannot be imported in Blender (it needs Pillow)."""
    import ast
    import os

    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "paint_lib.py")) as f:
        found = {n.targets[0].id: n.value for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    return [ast.literal_eval(found[name]) for name in ("NOD_FRAME", "NOD_INNER", "NOD_TAIL")]


# The plate of the sign: the triangle in which the shield of the emblem fits, its corners cut a little.
PLATE = ((46.0, -20.0), (54.0, -20.0), (121.6, 92.5), (117.6, 99.0), (-17.6, 99.0), (-21.6, 92.5))


def sign(b, side, loose=False):
    """Triangular plate of the owner's colour; sunk in it the exact emblem: black shield, raised frame, raised tail."""
    NOD_FRAME, NOD_INNER, NOD_TAIL = emblem()
    mid, k = SIGN
    up = 1 / math.hypot(1, 1 / SLOPE)

    def place(points, out, grow=1.0, centre=50.0):
        pts = [((x - 50) * k * grow, (50 - centre + (centre - y) * grow) * k) for x, y in points]
        area = sum(a[0] * c[1] - a[1] * c[0] for a, c in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area > 0 else pts[::-1]
        return [tuple(on_face(side, u, mid + v * up, out)) for u, v in pts]

    b.loft([place(PLATE, -0.03), place(PLATE, 0.060), place(PLATE, 0.080, 0.965, 60.0), place(NOD_FRAME, 0.080, 1.07), place(NOD_FRAME, 0.035, 1.06)], "team", top="field", floor=loose)
    b.loft([place(NOD_FRAME, 0.033), place(NOD_FRAME, 0.085), place(NOD_FRAME, 0.095, 0.985), place(NOD_INNER, 0.095, 1.01), place(NOD_INNER, 0.034)], "team", cap=False, floor=False)
    lo, hi = ([b.bm.verts.new(p) for p in place(NOD_TAIL, h)] for h in (0.033, 0.090))
    n = len(lo)
    for i in range(n):
        j = (i + 1) % n
        b.face((lo[i], lo[j], hi[j], hi[i]), "team")
        b._seam(hi[i], hi[j])
        if i % 12 == 0:
            b._seam(lo[i], hi[i])
    b.face(hi, "team")


def crystal(b, damaged):
    z0, w, tip = CAP
    from asset_lib import rect

    b.loft([rect(0, 0, z0 - 0.07, w - 0.10, w - 0.10), rect(0, 0, z0, w - 0.10, w - 0.10)], "slot", cap=False, floor=False)
    base = [rect(0, 0, z0, w - 0.10, w - 0.10), rect(0, 0, z0 + 0.001, w, w), rect(0, 0, z0 + 0.05, w, w)]
    if not damaged:
        b.loft(base + [rect(0, 0, tip, 0.012, 0.012)], "crystal", floor=False)
        return
    # Broken off: the outline of the stump goes up and down.
    n, rows = 6, ([], [], [], [])
    high = {0: (0.62, 0.70, 0.52, 0.34, 0.22, 0.48), 1: (0.74, 0.80, 0.62, 0.40, 0.55, 0.42), 2: (0.36, 0.30, 0.52, 0.45, 0.30, 0.35), 3: (0.40, 0.55, 0.48, 0.66, 0.58, 0.66)}
    for side in range(4):
        for i in range(n):
            t, k = 2 * i / n - 1, high[side][i]
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for row, (h, z) in zip(rows, ((w, z0 + 0.001), (w, z0 + 0.05), (w * (1 - k) + 0.012, z0 + 0.05 + (tip - z0 - 0.05) * k), (w * (1 - k) * 0.55, z0 + 0.10 + (tip - z0) * k * 0.42))):
                x, y = t * h, -h
                row.append((c * x - s * y, s * x + c * y, z))
    b.loft(list(rows), ["crystal", "crystal", "shard"], top="shard", floor=False)


def shape(b, variant):
    damaged = variant == "damaged"
    walls(b, damaged)
    # Every slope is a piece of its own in the texture.
    b.bm.edges.ensure_lookup_table()
    for e in b.bm.edges:
        lead = [abs(v.co.x) - abs(v.co.y) for v in e.verts]
        if all(abs(d) < 0.075 for d in lead) and lead[0] * lead[1] >= 0 and all(abs(v.co.x) > 0.3 for v in e.verts):
            if (lead[0] + lead[1] >= 0) == (e.verts[0].co.x * e.verts[0].co.y > 0):
                e.seam = True


def walls(b, damaged):
    foot(b)
    apron(b)
    for k, z in enumerate(JOINTS_Z):
        joint(b, z)
        storey(b, z + GAP, JOINTS_Z[k + 1] if k < 2 else CAP[0] - 0.02, close=k == 2)
    crystal(b, damaged)
    if damaged:
        # The sign on the left fell off; its place is a crater.
        wound(b, FACE, 0.62, 0.32, ("stone",), seed=11, away=(0, 0.82, -0.45), squash=(1.0, 1.0, 1.0), cuts=4)
        wound(b, CORNER, 0.62, 0.34, ("stone", "lip"), seed=12, away=(0.62, 0.62, -0.35), squash=(1.0, 1.0, 1.1), cuts=4)
        wound(b, LOW, 0.42, 0.20, ("stone",), seed=13, away=(0, 0.8, -0.5), cuts=4)
        wound(b, RIBS, 0.86, 0.36, ("stone",), seed=14, away=(-0.8, 0, -0.5), squash=(1, 1.15, 0.85), cuts=4)
        # Steel ribs behind the broken plates.
        for u in (0.62, 1.02, 1.42):
            b.beam(on_face(1, u, 0.78, -0.13), on_face(1, u * 0.93, 1.98, -0.13), 0.07, 0.09, "beam")
        for z in (1.10, 1.52):
            b.beam(on_face(1, 0.30, z, -0.17), on_face(1, 1.95, z, -0.17), 0.06, 0.08, "beam")
        b.beam(on_face(0, -0.42, 2.78, -0.17), on_face(0, 0.45, 3.02, -0.17), 0.06, 0.08, "beam")
    for side in range(4):
        if not (damaged and side == 0):
            sign(b, side)
    if damaged:
        # What broke off lies in front, inside the footprint.
        with b.at(loc=FALLEN - turned() @ on_face(0, 0, SIGN[0]), rot=TURN):
            sign(b, 0, loose=True)
        rubble(b, ((-1.72, -3.66, 0.20, "team"), (0.72, -3.74, 0.13, "team"), (-2.30, -3.62, 0.28, "stone"), (-2.75, -3.72, 0.18, "stone"), (-3.20, -3.35, 0.26, "stone"),
                   (-1.20, -3.80, 0.16, "stone"), (0.85, -3.62, 0.22, "stone"), (3.62, 1.35, 0.30, "stone"), (3.70, 0.55, 0.17, "stone"), (3.66, 2.10, 0.20, "stone"),
                   (3.75, -0.80, 0.14, "stone"), (-0.55, -3.45, 0.14, "crystal"), (1.40, -3.70, 0.12, "crystal")), seed=4)


CHASE = {"seconds": 2.74, "steps": 16, "row_delay": 0, "energy": 2.6, "warm": (0.55, 0.05, 0.02), "flash": (1.0, 0.16, 0.08), "pale": (1.0, 0.12, 0.06), "flare": (0.42, 0.035, 0.015), "deep": (0.55, 0.03, 0.01)}
DARK = {(0, 0): (0.10, 0.34), (1, 0): (0.44, 0.60), (0, 1): (0.02, 0.30), (1, 1): (0.62, 1.0), (0, 2): (0.0, 0.4)}


def lights(b, damaged):
    """The joints glow up together and fade. The lamp is the middle of a strip, so the strips overlap."""
    n = unit((0, -SLOPE, 1))
    for k, z in enumerate(JOINTS_Z):
        z += GAP / 2
        long = 2 * half(z) - 0.10
        count = max(3, round(long / 0.62))
        for side in range(4):
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for i in range(count):
                t = (i + 0.5) / count
                lo, hi = DARK.get((side, k), (2, 2))
                if damaged and lo <= t <= hi:
                    continue
                p = on_face(side, (t - 0.5) * long, z, 0.01)
                b.glow(p, (c * n[0] - s * n[1], s * n[0] + c * n[1], n[2]), long / count / 0.35, 0.42, 0)


# ---- paint ---------------------------------------------------------------------------------------------------

def grimy(t, sel, colour, rust=1.0, wear=1.0, scale=1.0):
    """Dark plate or stone of the large Nod buildings: olive and brown runs from above, worn edges, dust low down."""
    from paint_lib import mix, noise, rgb, step

    q = t.p[sel]
    k = scale
    fine, big = noise(q, 21 * k, 3, 2), noise(q, 1.2 * k, 4, 1)
    runs = noise(q, (3.6 * k, 3.6 * k, 0.55 * k), 4, 3)
    c = mix(colour * 0.84, colour * 1.18, big)
    c = mix(c, rgb(74, 66, 34), 0.62 * rust * step(0.50, 0.70, noise(q, (2.0 * k, 2.0 * k, 0.8 * k), 4, 4)))
    c = mix(c, rgb(112, 72, 34), 0.62 * rust * step(0.58, 0.76, runs))
    c = mix(c, colour * 0.45, 0.6 * step(0.55, 0.15, t.ao[sel]))
    c = mix(c, np.minimum(colour * 1.9, 1), 0.60 * wear * t.edge[sel] * step(0.35, 0.6, fine))
    t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
    t.rough[sel] = 0.68 + 0.24 * (runs - 0.5)
    t.metal[sel] = 0.25
    t.h[sel] += 0.0018 * fine


def pebbles(q):
    """Stones strewn over the earth: weight and colour for every texel."""
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(17)
    u, d = rng.uniform(-3.9, 3.9, 2600), HALF + rng.uniform(0.0, 0.45, 2600)
    side = rng.integers(0, 4, 2600)
    seeds = np.where((side < 2)[:, None], np.stack([u, np.where(side == 0, -d, d)], 1), np.stack([np.where(side == 2, -d, d), u], 1))
    size = 0.012 + 0.050 * rng.random(2600) ** 3
    tones = np.stack([(0.30 + 0.26 * rng.random(2600))] * 3, 1) * np.array((1.0, 0.92, 0.80))
    dist, i = cKDTree(seeds).query(q[:, :2], k=4, workers=8)
    edge = (size[i] - dist) / size[i]
    best = edge.argmax(1)
    rows = np.arange(len(q))
    e = np.clip(edge[rows, best], 0, 1)
    return np.clip(e * 4, 0, 1).astype(np.float32), (tones[i[rows, best]] * (0.55 + 0.6 * e)[:, None]).astype(np.float32)


def burst(t, center, reach, spokes=13, seed=1):
    """Cracks that run out from an impact, as weights."""
    from paint_lib import noise, step

    d = t.p - np.array(center, np.float32)
    r = np.linalg.norm(d, axis=1)
    out = np.zeros(len(r), np.float32)
    near = r < reach * 1.1
    if not near.any():
        return out
    n = -unit((center[0] if abs(center[0]) > abs(center[1]) * 0.8 else 0, center[1] if abs(center[1]) > abs(center[0]) * 0.8 else 0, 0.001))
    u = d[near] @ np.array((-n[1], n[0], 0), np.float32)
    v = d[near, 2] * 1.2
    a = np.arctan2(v, u) / math.tau + 0.10 * (noise(t.p[near], 2.6, 3, 60 + seed) - 0.5) * 2
    cell = a * spokes
    each = np.sin(np.floor(cell + 0.5) * 12.9898 + seed) * 0.5 + 0.5
    width = np.maximum(0.004, 0.022 * (1 - r[near] / reach))
    gap = np.abs(cell - np.round(cell)) / spokes * math.tau * r[near]
    out[near] = step(width, width * 0.4, gap) * (r[near] < reach * (0.55 + 0.5 * each))
    return out


def paint(t, variant):
    from paint_lib import fractures, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    s = t["stone"]
    grimy(t, s, rgb(45, 45, 48), 0.25)
    # Rust runs down from the joints in long tongues, olive slime spreads between them.
    along = np.where(np.abs(n[s, 1]) > np.abs(n[s, 0]), x[s], y[s])
    q = np.stack([along * 3.0, np.floor(np.arctan2(y[s], x[s]) / 1.5708 + 0.5) * 9.7, 0 * along], 1).astype(np.float32)
    joint_ = np.array((*JOINTS_Z, CAP[0]))
    over = joint_[np.minimum(np.searchsorted(joint_, z[s]), 3)] - z[s]
    olive = step(0.50, 0.66, noise(p[s], (1.5, 1.5, 0.8), 4, 48))
    t.col[s] = mix(t.col[s], rgb(66, 62, 34), 0.70 * olive * step(0.30, 0.55, noise(p[s], 9, 3, 49)))
    long_ = noise(q, 0.8, 4, 45)
    tongue = step(0.25, -0.05, over - 3.4 * np.maximum(long_ - 0.50, 0) * 1.6) * step(0.50, 0.58, long_)
    speck = step(0.34, 0.62, noise(p[s], (13, 13, 3), 3, 46))
    t.col[s] = mix(t.col[s], rgb(88, 62, 34), 0.62 * tongue * speck)
    # The corners are rubbed and rusty.
    side = np.maximum(np.abs(x), np.abs(y)) - np.minimum(np.abs(x), np.abs(y))
    corner = step(0.40, 0.03, side[s] + 0.42 * (noise(p[s], 3.0, 4, 41) - 0.45))
    t.col[s] = mix(t.col[s], rgb(100, 72, 38), 0.55 * corner * (0.4 + 0.6 * speck))
    # Splashed earth at the foot.
    dust = step(0.34, 0.02, z[s] + 0.42 * (noise(p[s], (3.4, 3.4, 1.2), 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(98, 80, 54), 0.70 * dust)
    grimy(t, t["lip"], rgb(80, 79, 81), 0.4)
    # Joints: black like in the original, with a dull tube at the back; the light of the flashes is a model of its own.
    s = t["slot"]
    metal(t, s, rgb(17, 16, 18), 0.2, 0.75, 0.2)
    for zj in JOINTS_Z:
        tube = step(0.030, 0.014, np.abs(z[s] - zj - 0.080)) * (np.maximum(np.abs(x[s]), np.abs(y[s])) < HALF * (1 - z[s] / TOP) - 0.05)
        t.col[s] = mix(t.col[s], rgb(30, 14, 14), tube)
    # Sign: plate, frame and tail in the owner's colour, the shield black.
    s = t["team"]
    team_paint(t, s, 0.93, 0.80)
    t.col[s] *= (1 - 0.25 * step(0.54, 0.72, noise(p[s], (8, 8, 1.6), 4, 52)))[:, None]
    metal(t, t["field"], rgb(18, 17, 19), 0.5, 0.55, 0.3)
    # Trodden earth: dark at the wall, the colour of plain ground at the edge, sand and stones between.
    s = t["earth"]
    q = p[s]
    far = np.clip(np.maximum(np.abs(q[:, 0]), np.abs(q[:, 1])) - HALF, 0, 1)
    c = mix(rgb(84, 69, 48), rgb(112, 94, 67), noise(q, 2.1, 5, 60))
    c = mix(c, rgb(146, 123, 84), 0.60 * step(0.50, 0.70, noise(q, 1.5, 5, 61)) * step(0.42, 0.22, far))
    c = mix(c, rgb(60, 51, 38), 0.55 * step(0.54, 0.70, noise(q, 3.2, 4, 62)))
    grain = noise(q, 42, 3, 63)
    c = c * (0.78 + 0.44 * grain)[:, None]
    stone, tone = pebbles(q)
    c = mix(c, tone, 0.9 * stone)
    c = mix(c, rgb(42, 36, 28), 0.50 * step(0.13, 0.0, far + 0.10 * (noise(q, 4, 3, 64) - 0.5)))
    c = mix(c, rgb(104, 87, 63) * (0.9 + 0.2 * grain)[:, None], 0.85 * step(0.020, 0.006, q[:, 2]))
    t.col[s], t.rough[s] = c, 0.95
    t.h[s] += 0.010 * noise(q, 5, 4, 65) + 0.004 * grain + 0.014 * stone
    t.ao[s] = np.maximum(t.ao[s], 0.45)
    # Crystal: dark blue glass; the lower part mirrors the ground.
    s = t["crystal"]
    k = (z[s] - CAP[0]) / (CAP[2] - CAP[0])
    side_u = np.minimum(np.abs(x[s]), np.abs(y[s])) / np.maximum(np.maximum(np.abs(x[s]), np.abs(y[s])), 1e-3)
    lead = np.where(np.abs(n[s, 1]) > np.abs(n[s, 0]), x[s], -y[s]) / np.maximum(np.maximum(np.abs(x[s]), np.abs(y[s])), 1e-3)
    horizon = step(0.02, -0.02, k - 0.30 - 0.20 * lead)
    c = mix(rgb(46, 46, 108), rgb(92, 92, 160), step(0.3, 1.0, k))
    c = mix(c, rgb(84, 84, 112), 0.9 * horizon)
    rim = np.maximum(step(0.93, 0.985, side_u) * (k > 0.04), step(0.075, 0.05, k) * (k > 0.0))
    c = mix(c, rgb(150, 150, 235), 0.75 * rim)
    t.col[s] = c * (0.92 + 0.16 * noise(p[s], 3, 3, 43))[:, None]
    t.glow[s] = mix(rgb(8, 8, 26), rgb(5, 5, 10), horizon) * (1 + 1.2 * rim[:, None])
    t.rough[s], t.metal[s] = 0.10, 0.0
    s = t["shard"]
    t.col[s] = mix(rgb(40, 40, 92), rgb(120, 120, 205), noise(p[s], 9, 3, 44))
    t.rough[s] = 0.25
    metal(t, t["beam"], rgb(118, 96, 78), 1.0, 0.6, 0.45)
    torn_(t)
    if variant == "damaged":
        crack = fractures(p * (0.36, 0.36, 0.5) + (0, 0, 0.2)) * step(0.52, 0.60, noise(p, 0.55, 2, 32))
        for i, (c_, r) in enumerate(((FACE, 1.35), (LOW, 1.25), (RIBS, 1.7), (CORNER, 1.3))):
            crack = np.maximum(crack, burst(t, c_, r, 13, i + 1))
        crack = crack * t["stone lip team field"]
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.010 * crack
        vein = fractures(p * (1.1, 1.1, 1.1) - (0, 0, 4.2)) * t["crystal"]
        t.col[:] = mix(t.col, rgb(150, 150, 225), 0.8 * vein)
        for c_, r in ((FACE, 0.95), (CORNER, 0.95), (LOW, 0.75), (RIBS, 1.15), ((0.1, -0.5, 4.5), 0.5)):
            soot(t, c_, r)
        t.col[t["crystal"]] = np.maximum(t.col[t["crystal"]], rgb(30, 30, 62))


def torn_(t):
    from nod_hand_of_nod import torn

    torn(t, t["torn"])
