"""Missile launcher set up for firing, 1x1 cell: the deployed form of nod_icbm.py. It looks towards +X, the lower right of the
screen, like the original sprite (GAICBM).

After the sprite and its buildup: the outriggers come out, first behind, then in front, and stand on the ground; then the cradle
with the missile swings up around the back of the frame until it stands upright behind the truck, its ladder in the owner's
colour towards the cab. All parts and their paint come from nod_icbm.py; there is nothing on it that moves afterwards. The
original has no damaged picture; here the missile's first stage is torn open, a claw is gone and the cab burnt."""
import math

import nod_icbm as car
from nod_icbm import HINGE, K, LEGS, SHOT, STOWED

NAME = "nod_deployed_icbm"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_icbm_art.tres"
SIZE = 1024
GRADE = (1.5, 0.95, 1.06)  # see paint_lib.grade
SHARP = car.SHARP
VARIANTS = ("", "damaged")
PARTS = car.PARTS + ["torn"]
BEVEL = 0.007
TURN = dict(rot=(0, 0, -90), scale=K)  # +Y of the truck becomes +X
WOUND = dict(y=-0.62, half=0.36)  # hole in the first stage: middle and half length along the missile


def upright(b):
    """Everything built inside is in the axes of the lying cradle."""
    # Turning by 90 degrees around the hinge: (y, z) goes to (hy - (z - hz), hz + (y - hy)).
    return b.at(loc=(0, HINGE[0] + HINGE[1], HINGE[1] - HINGE[0]), rot=(90, 0, 0))


def tear(b):
    """Opens the missile's skin on the side of the player's camera: jagged edge, rim and a dark inside with ribs."""
    import bmesh
    import numpy as np

    skin = b.ids["missile"]
    # Two bands of the long first stage have to go: cut it into rings first.
    r = 0.192
    long = [f for f in b.bm.faces if f[b.part] == skin and f.calc_area() > 0.15 and max(v.co.y for v in f.verts) - min(v.co.y for v in f.verts) > 2]
    bone = b.bones.index("cradle")
    cols = sorted({round(math.degrees(math.atan2(v.co.z - SHOT, v.co.x)), 2) for f in long for v in f.verts})
    bmesh.ops.delete(b.bm, geom=long, context="FACES")
    rng = np.random.default_rng(17)
    y0, y1 = -2.070, 0.700
    n = len(cols)
    # Columns of the skin that are open: the side towards -Y of the building and the ladder's right edge.
    def at(a, y, rad):
        return b.bm.verts.new((rad * math.cos(math.radians(a)), y, SHOT + rad * math.sin(math.radians(a))))

    hole = {i for i, a in enumerate(cols) if -100 < ((a + (cols[(i + 1) % n] - a) % 360 / 2) + 180) % 360 - 180 < 60}
    lo, hi = {}, {}
    for i, a in enumerate(cols):
        edge = i in hole and (i - 1) % n in hole
        lo[i] = WOUND["y"] - (WOUND["half"] * rng.uniform(0.75, 1.2) if edge else 0.04)
        hi[i] = WOUND["y"] + (WOUND["half"] * rng.uniform(0.75, 1.2) if edge else 0.04)
    ring = {k: [at(a, y, r) for a, y in zip(cols, ys)] for k, ys in (("a", [y0] * n), ("b", [lo[i] for i in range(n)]), ("c", [hi[i] for i in range(n)]), ("d", [y1] * n))}
    deep = {k: [at(a, y, r * 0.86) for a, y in zip(cols, ys)] for k, ys in (("b", [lo[i] for i in range(n)]), ("c", [hi[i] for i in range(n)]))}
    b.bone = "cradle"
    for i in range(n):
        j = (i + 1) % n
        def quad(p, q, part, turn=False):
            v = (p[i], q[i], q[j], p[j])
            b.face(v[::-1] if turn else v, part)

        quad(ring["a"], ring["b"], "missile")
        quad(ring["c"], ring["d"], "missile")
        if i in hole:
            quad(ring["b"], deep["b"], "torn")
            quad(deep["c"], ring["c"], "torn")
        else:
            quad(ring["b"], ring["c"], "missile")
            quad(deep["b"], deep["c"], "torn", True)
    # Edges of the hole along the missile.
    for i in range(n):
        if (i in hole) != ((i - 1) % n in hole):
            v = (ring["b"][i], ring["c"][i], deep["c"][i], deep["b"][i])
            b.face(v if i in hole else v[::-1], "torn")
    # Bulkheads that close the inside, a tank and broken pipes.
    for y, k in ((WOUND["y"] - 0.45, 1), (WOUND["y"] + 0.45, -1)):
        vs = [at(a, y, r * 0.86) for a in cols]
        b.face(vs[::-1] if k > 0 else vs, "torn")
        side = "b" if k > 0 else "c"
        for i in range(n):
            j = (i + 1) % n
            v = (vs[i], deep[side][i], deep[side][j], vs[j])
            b.face(v if k < 0 else v[::-1], "torn")
    b.tube([(-0.02, WOUND["y"] - 0.44, SHOT - 0.01), (-0.02, WOUND["y"] - 0.02, SHOT - 0.01)], [0.105, 0.085], 8, "steel", cap=True)
    b.tube([(0.080, WOUND["y"] - 0.44, SHOT - 0.08), (0.085, WOUND["y"] + 0.02, SHOT - 0.09), (0.150, WOUND["y"] + 0.12, SHOT - 0.05)], 0.013, 5, "clamp", cap=True)
    b.tube([(0.030, WOUND["y"] + 0.44, SHOT - 0.09), (0.060, WOUND["y"] + 0.16, SHOT - 0.10), (0.120, WOUND["y"] + 0.07, SHOT - 0.13)], 0.013, 5, "clamp", cap=True)


def debris(b):
    """Pieces of the skin on the deck and beside the truck."""
    for x, y, z, yaw, lx, ly, part in ((0.02, -1.150, 0.560, 20, 0.22, 0.16, "missile"), (0.560, -0.700, 0.030, 65, 0.26, 0.17, "missile"), (0.590, 0.720, 0.025, -20, 0.17, 0.13, "crate"), (0.500, -1.150, 0.022, 10, 0.15, 0.09, "steel")):
        with b.at(loc=(x, y, z), rot=(7, 10, yaw)):
            b.slab([(-lx / 2, -ly / 2), (lx * 0.35, -ly / 2), (lx / 2, 0), (lx * 0.2, ly / 2), (-lx * 0.4, ly * 0.35)], "z", -0.014, 0.014, part)


def shape(b, variant):
    hurt = variant == "damaged"
    with b.at(**TURN):
        b.bone = "truck"
        car.cab(b)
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
            car.cradle(b, 14 if hurt else 12)
            if hurt:
                tear(b)  # last: it deletes faces, and b.at() counts on their order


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
        return 90.0 * ramp(f, 14, 29, "smooth")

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
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    world = t.p.copy()
    # Axes of the truck, then of the lying cradle for everything that hangs on it.
    p = np.stack([-world[:, 1], world[:, 0], world[:, 2]], 1) / K
    n = np.stack([-t.n[:, 1], t.n[:, 0], t.n[:, 2]], 1)
    x, y, z = p.T
    swung = t["team missile tip bell torn"] | t["clamp steel"] & (y < -1.93) & (z > 0.66) & (np.abs(x) < 0.27)
    # The hinge pin and the head of the ram stay in the axes of the truck; what lies on the ground too.
    swung &= ~((z < 0.60) & (y > -1.75))
    lying = np.stack([x, HINGE[0] + (z - HINGE[1]), HINGE[1] - (y - HINGE[0])], 1)
    turned = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)
    p[swung], n[swung] = lying[swung], turned[swung]
    keep = t.p, t.n
    t.p, t.n = p.astype(np.float32), n
    car.paint_truck(t, t.p, t.n, np.ones(len(p), bool), erect=True)
    # Seen while the cradle is still down: no dark shadow of the finished pose on the deck and on the ladder.
    t.p, t.n = keep
    t.ao[:] = np.maximum(t.ao, 0.45)
    s = t["torn"]
    q = world[s]
    t.col[s] = rgb(58, 50, 46) * (0.35 + 0.9 * noise(q, 24, 4, 76))[:, None]
    t.rough[s], t.metal[s] = 0.85, 0.3
    if variant == "damaged":
        crack = fractures(world * 1.6) * t["hull missile plate team"] * step(0.52, 0.62, noise(world, 2.0, 2, 77))
        t.col *= 1 - 0.75 * crack[:, None]
        t.h -= 0.003 * crack
        hole = (K * (HINGE[0] - (SHOT - HINGE[1])), -0.10, K * (HINGE[1] + WOUND["y"] - HINGE[0]))
        for spot, r in ((hole, 0.42), ((1.42, 0.0, 0.45), 0.40), ((-1.0, 0.0, 0.45), 0.34)):
            d = np.linalg.norm((world - np.array(spot, np.float32)) * (1, 1, 0.75), axis=1)
            soot = step(r, r * 0.40, d + 0.26 * (noise(world, 7, 4, 78) - 0.5))
            t.col[:] = mix(t.col, rgb(22, 21, 22), 0.84 * soot)
            t.rough[:] = np.maximum(t.rough, 0.9 * soot)
        # Embers: small, and only deep inside the hole; they fade into the soot.
        s = t["torn"]
        heat = step(0.62, 0.80, noise(world[s], 30, 4, 79)) * step(0.30, 0.08, np.linalg.norm(world[s] - np.array(hole, np.float32), axis=1))
        t.glow[s] = rgb(150, 46, 10) * heat[:, None]
        t.glow[t["glass tail"]] = 0
        s = t["lamp"] & (world[:, 1] < 0)
        t.glow[s] = 0
        t.col[s] *= 0.4
