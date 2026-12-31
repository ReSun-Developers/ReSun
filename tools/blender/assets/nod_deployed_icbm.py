"""Missile launcher set up for firing, 1x1 cell: the deployed form of nod_icbm.py. It looks towards +X, the lower right of the
screen, like the original sprite (GAICBM).

After the sprite and its buildup: the outriggers come out, first behind, then in front, and stand on the ground; then the cradle
with the missile swings up around the back of the frame until it stands upright behind the truck, its ladder in the owner's
colour towards the cab. All parts and their paint come from nod_icbm.py; there is nothing on it that moves afterwards. The
original has no damaged picture; here a blast has broken off the top of one rail and torn the missile open behind it, a claw, a rung and
a drum are gone and the side of the cab is burst."""
import math

import nod_icbm as car
from nod_icbm import HINGE, K, LEGS, SHOT, SIDES, STOWED, UPPER

NAME = "nod_deployed_icbm"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_icbm_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
SHARP = car.SHARP
VARIANTS = ("", "damaged")
PARTS = car.PARTS + ["torn", "burst", "spar", "scrap", "railbit", "drumbit"]
BEVEL = 0.007
TURN = dict(rot=(0, 0, -90), scale=K)  # +Y of the truck becomes +X
MID, HALF = 1.092, 0.235  # hole in the second stage: its middle and half its length along the missile
START, SECTOR = -90 - 720 / SIDES, (1, 6)  # sides of the missile that it takes, counted from START; the player looks at -45 degrees
# Outline of that hole, twice per side: how far it reaches down and up, in parts of HALF. Few and uneven teeth.
TEAR = [(0, 0), (0, 0), (0.25, 0.62), (0.85, 0.45), (0.60, 1.15), (0.72, 0.92), (1.15, 1.02), (0.55, 0.50), (0.78, 0.66), (0, 0), (0, 0)]
CAB_HOLE = [(1.500, 0.300), (1.545, 0.222), (1.610, 0.262), (1.665, 0.205), (1.735, 0.250), (1.790, 0.330), (1.755, 0.395), (1.775, 0.470), (1.690, 0.455), (1.655, 0.520), (1.590, 0.470), (1.525, 0.485), (1.540, 0.405)]


def upright(b):
    """Everything built inside is in the axes of the lying cradle."""
    # Turning by 90 degrees around the hinge: (y, z) goes to (hy - (z - hz), hz + (y - hy)).
    return b.at(loc=(0, HINGE[0] + HINGE[1], HINGE[1] - HINGE[0]), rot=(90, 0, 0))


def torn_stage(b):
    """The second stage with a burst hole on the player's side: jagged edges with the thickness of the skin, a dark inside, rests of the frame."""

    y0, y1, r = UPPER

    def at(a, y, rad):
        # On the flat sides of the missile, not on the circle.
        side = 360 / SIDES
        mid = math.radians((math.floor((a - START) / side + 1e-6) + 0.5) * side + START)
        flat = math.cos(math.radians(side / 2)) / math.cos(math.radians(a) - mid)
        return b.bm.verts.new((rad * flat * math.cos(math.radians(a)), y, SHOT + rad * flat * math.sin(math.radians(a))))

    side = 360 / SIDES
    angles = []  # finer where the hole is
    for k in range(SIDES):
        angles += [k, k + 0.5] if SECTOR[0] <= k < SECTOR[1] else [k]
    n, lo, hi = len(angles), [], []
    for k in angles:
        i = round(2 * (k - SECTOR[0]))
        down, up = TEAR[i] if 0 <= i < len(TEAR) else (0, 0)
        lo.append(MID - max(0.005, HALF * down))
        hi.append(MID + max(0.005, HALF * up))
    a = [k * side + START for k in angles]
    rings = {name: [at(q, y, rad) for q, y in zip(a, ys)] for name, ys, rad in (
        ("foot", [y0] * n, r), ("lo", lo, r), ("hi", hi, r), ("head", [y1] * n, r), ("lo_in", lo, r * 0.88), ("hi_in", hi, r * 0.88))}
    for i in range(n):
        j = (i + 1) % n
        hole = SECTOR[0] + 0.5 <= angles[i] < SECTOR[1] - 0.5

        def quad(p, q, part, turn=False):
            v = (rings[p][i], rings[q][i], rings[q][j], rings[p][j])
            b.face(v[::-1] if turn else v, part)

        quad("foot", "lo", "stage")
        quad("hi", "head", "stage")
        if hole:
            quad("lo", "lo_in", "torn")
            quad("hi_in", "hi", "torn")
        else:
            quad("lo", "hi", "stage")
    # Inside: a dark pipe that is closed at both ends.
    inner = [k * side + START for k in range(0, SIDES)]
    tube = [[at(q, y, r * 0.87) for q in inner] for y in (MID - 0.272, MID + 0.272)]
    for i in range(SIDES):
        if not SECTOR[0] < i < SECTOR[1]:  # one side beyond the end of the hole, or one looks past it to the ground
            j = (i + 1) % SIDES
            b.face((tube[0][j], tube[1][j], tube[1][i], tube[0][i]), "burst")
    b.face(tube[0][::-1], "burst")
    b.face(tube[1], "burst")
    # What is left of the frame: one stringer along the missile and the stump of a ring.
    c, q = r * 0.84 * math.cos(math.radians(-28)), r * 0.84 * math.sin(math.radians(-28))
    b.tube([(c, MID - 0.27, SHOT + q), (c - 0.02, MID + 0.02, SHOT + q), (c, MID + 0.27, SHOT + q)], 0.018, 5, "spar", cap=True)
    b.tube([(r * 0.84 * math.cos(math.radians(d)), MID - 0.02 + w, SHOT + r * 0.84 * math.sin(math.radians(d))) for d, w in ((-124, 0), (-98, 0), (-74, 0.035))], 0.018, 5, "spar", cap=True)


def burst_cab(b):
    """Swaps the right side of the cab for one with a hole in it."""
    import bmesh

    from kit import holed

    b.bm.normal_update()
    face = max((f for f in b.bm.faces if f[b.part] == b.ids["cab"] and f.normal.x > 0.99), key=lambda f: f.calc_area())
    outer = [(v.co.y, v.co.z) for v in face.verts]
    bmesh.ops.delete(b.bm, geom=[face], context="FACES_ONLY")
    holed(b, lambda u, v, w: (car.CAB_X + w, u, v), outer, CAB_HOLE, "cab", 0.03, deep=0.36)


def debris(b):
    """Pieces of skin on the deck and beside the truck, the end of the rail, the lost drum."""
    from kit import solid

    for x, y, z, yaw, lx, ly, part in ((0.050, -1.080, 0.520, 20, 0.24, 0.17, "scrap"), (0.600, -0.760, 0.035, 65, 0.28, 0.18, "scrap"), (0.545, 0.640, 0.030, -20, 0.17, 0.13, "scrap"), (0.560, -1.270, 0.028, 10, 0.16, 0.10, "scrap")):
        with b.at(loc=(x, y, z), rot=(9, 12, yaw)):
            with solid(b):
                b.slab([(-lx / 2, -ly / 2), (lx * 0.35, -ly * 0.42), (lx * 0.22, -ly * 0.1), (lx / 2, ly * 0.12), (lx * 0.2, ly / 2), (-lx * 0.4, ly * 0.30)], "z", -0.018, 0.018, part)
    with b.at(loc=(0.665, -0.330, 0.000), rot=(0, 0, 24)):
        with solid(b):
            b.loft([[(-0.052, y0, 0.004), (0.052, y1, 0.004), (0.052, y2, 0.104), (-0.052, y3, 0.104)] for y0, y1, y2, y3 in ((-0.215, -0.170, -0.225, -0.180), (0.160, 0.215, 0.150, 0.195))], "railbit")
    with b.at(loc=(0.640, 1.000, 0.000), rot=(0, 0, 52)):  # the lost drum, dented
        with solid(b):
            b.loft([[(r * math.cos(q), y, max(0.004, 0.100 + dz + r * math.sin(q))) for q in (math.tau * i / 10 for i in range(10))] for y, r, dz in ((-0.127, 0.082, 0), (-0.100, 0.113, 0), (0.010, 0.098, -0.016), (0.090, 0.112, 0), (0.122, 0.070, -0.010))], "drumbit")


def shape(b, variant):
    from kit import prune

    hurt = variant == "damaged"
    with b.at(**TURN):
        b.bone = "truck"
        car.cab(b, hurt)
        if hurt:
            burst_cab(b)
        car.carrier(b, hurt)
        car.running_gear(b)
        if hurt:
            debris(b)
        for name in LEGS:
            b.bone = f"leg_{name}"
            car.outrigger(b, name)
        car.rams(b, 90.0, ("tube", "rod"))
        b.bone = "cradle"
        with upright(b):
            car.cradle(b, torn_stage if hurt else None)
    # What swings or slides shows other sides on its way.
    prune(b, keep=("cradle", "tube", "rod", *(f"leg_{n}" for n in LEGS)), spare=lambda bone, part, normal: part in ("deck", "engine", "generator", "drum") and normal.z > 0, turns=24, ups=(8, 30, 60))


def ram_poses(f_lift):
    """Moves of tube and rod relative to the finished launcher, from the angle of the cradle."""
    foot, head90, a90 = car.ram(90.0)

    def tube(f):
        return (0, 0, 0), -math.radians(car.ram(f_lift(f))[2] - a90), (1, 1, 1)

    def rod(f):
        _, head, a = car.ram(f_lift(f))
        return ((head[0] - head90[0]) * K, 0, (head[1] - head90[1]) * K), -math.radians(a - a90), (1, 1, 1)

    return tube, rod


def buildup():
    from buildup_poses import Bone, ramp

    # The sprite has 30 frames: outriggers until 17, then the cradle.
    def lift(f):
        # Never exactly flat: a skinned face that lies exactly on an axis flickers in the engine.
        return max(0.05, 90.0 * ramp(f, 14, 29, "smooth"))

    def cradle(f):
        # The truck looks along +X, so that lifting its front end is a turn of -90 degrees around +Y.
        return (0, 0, 0), math.radians(90.0 - lift(f)), (1, 1, 1)

    def leg(name):
        s, _ = LEGS[name]
        start = 2 if name[0] == "r" else 5

        def pose(f):
            out, down = ramp(f, start, start + 6, "smooth"), ramp(f, start + 5, start + 9, "smooth")
            # Drawn in along x of the truck, which is -Y of the building.
            return (0, -s * STOWED[0] * (1 - out) * K, STOWED[1] * (1 - down) * K), 0, (1, 1, 1)

        return pose

    tube, rod = ram_poses(lift)
    foot, head, _ = car.ram(90.0)
    return 30, {"truck": Bone((0, 0, 0), lambda f: ((0, 0, 0), 0, (1, 1, 1))), "cradle": Bone((HINGE[0] * K, 0, HINGE[1] * K), cradle),
                "tube": Bone((foot[0] * K, 0, foot[1] * K), tube), "rod": Bone((head[0] * K, 0, head[1] * K), rod),
                **{f"leg_{n}": Bone((0, 0, 0), leg(n)) for n in LEGS}}


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import nod_tick_tank as tank
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    world = t.p.copy()
    # Axes of the truck, then of the lying cradle for everything that hangs on it.
    p = np.stack([-world[:, 1], world[:, 0], world[:, 2]], 1) / K
    n = np.stack([-t.n[:, 1], t.n[:, 0], t.n[:, 2]], 1)
    x, y, z = p.T
    high = (y < -1.60) & (z > 0.80)
    swung = t[" ".join(car.LADDER)] | t["torn burst spar"] & high
    p[swung] = np.stack([x, HINGE[0] + (z - HINGE[1]), HINGE[1] - (y - HINGE[0])], 1)[swung]
    n[swung] = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)[swung]
    t.p, t.n = p.astype(np.float32), n.astype(np.float32)
    car.paint_truck(t)
    if variant != "damaged":
        return
    p, n = t.p, t.n
    x, y, z = p.T

    tank.skin(t, t["scrap"], "nod_dark", -6, 41, wear=1.4)
    s = t["drumbit"]
    m.coat(t, s, "gdi_olive", 1, 21)
    m.retint(t, s, to=(78, 23))
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.55)
    along = (y[s] - 1.0) * math.cos(math.radians(52)) - (x[s] - 0.640) * math.sin(math.radians(52))
    nod.nod_black(t, s, 0.85 * step(0.024, 0.018, np.abs(np.abs(along) - 0.061)))
    s = t["railbit"]
    tank.enamel(t, s, 17, 5, chips=0.5)
    t.col[s] = mix(t.col[s], rgb(20, 19, 19), 0.9 * step(-0.28, -0.44, y[s] + 0.10 * (noise(p[s], 12, 4, 81) - 0.5)))
    fire = noise(p, 13, 4, 76)
    s = t["torn burst"]
    t.col[s] = mix(rgb(12, 11, 11), rgb(50, 34, 28), step(0.40, 0.70, fire[s]))
    t.rough[s], t.metal[s], t.team[s] = 0.95, 0.0, 0
    s = t["torn"]  # broken edge: a little lighter than the hole, uneven
    t.col[s] = mix(t.col[s], rgb(52, 46, 43), 0.6 * step(0.42, 0.60, noise(p[s], 21, 3, 77)))
    s = t["spar"]
    tank.skin(t, s, "steel_dark", -28, 42, wear=0.4, rust=1.0)
    # Soot round the wounds, a few cracks from them, the rest as on the whole launcher.
    skin = t["stage nose collar rail rung missile"] & swung
    a = np.degrees(np.arctan2(z - SHOT, x))
    off = np.abs((a + 51 + 180) % 360 - 180)
    far = np.hypot(np.maximum(np.abs(y - MID) - 0.75 * HALF, 0), np.maximum(off - 58, 0) / 57.3 * 0.20)
    w = 0.85 * step(0.30, 0.02, far + 0.24 * (noise(p, 8, 4, 78) - 0.5)) * skin
    w = np.maximum(w, 0.75 * step(0.22, 0.02, np.linalg.norm(p - np.array((0.26, 0.86, 0.65), np.float32), axis=1) + 0.16 * (noise(p, 9, 4, 79) - 0.5)) * t["rail rung"])
    w = np.maximum(w, 0.9 * step(-0.13, -0.05, x + 0.05 * (noise(p, 20, 3, 82) - 0.5)) * t["rung"] * (y > 1.30))  # end of the snapped rung
    hole = np.array((car.CAB_X, 1.650, 0.350), np.float32)
    w = np.maximum(w, 0.85 * step(0.36, 0.12, np.linalg.norm((p - hole) * np.array((0.7, 1, 1), np.float32), axis=1) + 0.20 * (noise(p, 9, 4, 80) - 0.5)) * t["cab"])
    t.col[:] = mix(t.col, rgb(20, 19, 19), w)
    t.rough[:] = np.maximum(t.rough, 0.92 * w)
    t.glow[t["cab"]] *= (1 - step(0.2, 0.5, w[t["cab"]]))[:, None]
    lines = [[(MID + 0.22, -30), (MID + 0.36, -48), (MID + 0.50, -32), (MID + 0.72, -44)], [(MID + 0.36, -48), (MID + 0.52, -66)], [(MID - 0.20, -20), (MID - 0.42, -8), (MID - 0.58, -22), (MID - 0.86, -12)]]
    s = t["missile stage nose collar"]
    crack = nod.crack_lines(np.stack([y[s], a[s] / 57.3 * 0.20], 1), [[(q, v / 57.3 * 0.20) for q, v in line] for line in lines], 0.022)
    m.darken(t, s, 30 * crack)
    t.h[s] -= 0.004 * crack
    s = t["lamp"] & (x > 0)
    t.glow[s] = 0
    t.col[s] *= 0.4
