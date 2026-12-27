"""Deployed Mobile Sensor Array, 1x1 cell: the vehicle on its four legs with the mast up and the dish open.

All shapes of the vehicle and its paint come from gdi_mobile_sensor_array.py. As in the original sprite (GADPSA) the
vehicle looks to the lower right of the screen, which is +X here, and the buildup starts with the vehicle as it drives:
the legs swing out, the mast goes up on two rams, a folded dish comes out of its head and opens like an umbrella."""
import math

import gdi_mobile_sensor_array as vehicle
from buildup_poses import Bone, mix, ramp

NAME = "gdi_deployed_sensor_array"
FOLDER = "structures/gdi"
ART = "structures/gdi/gdi_deployed_sensor_array_art.tres"
SIZE = 1024
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "damaged")
PARTS = vehicle.PARTS
# The sprite's glint on the dish: five frames of 4 ticks each.
CHASE = {"seconds": 1.4, "steps": 7, "warm": (0.55, 0.62, 1.0), "energy": 3.0}

PETALS, HUB_R, MID_R, RIM_R = 9, 0.075, 0.225, 0.370
HUB = (vehicle.MAST_X, -0.560, 2.400)
TILT = math.radians(28)  # the dish looks forward and this much down
AXIS = (0.0, math.cos(TILT), -math.sin(TILT))
UP = (0.0, math.sin(TILT), math.cos(TILT))
FOCUS = 0.250
LOST, LOOSE = (6, 7), 5  # petals of the damaged dish that are gone or hang


def dish_point(r, angle, back=0.0):
    """Point of the dish in the axes of the vehicle; back moves it behind the surface."""
    deep = 1.75 * r * r - back
    side, high = r * math.sin(angle), r * math.cos(angle)
    return tuple(HUB[i] + (side if i == 0 else 0.0) + high * UP[i] + deep * AXIS[i] for i in range(3))


def petal_angle(k):
    return math.tau * (k + 0.5) / PETALS


def petal(b, k):
    half = math.pi / PETALS * 0.965
    a = petal_angle(k)
    front, back = ([[dish_point(r, a + s * half, d) for s in (-1, 1)] for r in (HUB_R, MID_R, RIM_R)] for d in (0.0, 0.022))
    f, g = ([[b.bm.verts.new(p) for p in row] for row in side] for side in (front, back))
    for i in (0, 1):
        b.face((f[i][0], f[i + 1][0], f[i + 1][1], f[i][1]), "dish")
        b.face((g[i][1], g[i + 1][1], g[i + 1][0], g[i][0]), "dish_back")
        for s, order in ((0, 1), (1, -1)):
            quad = (g[i][s], g[i + 1][s], f[i + 1][s], f[i][s])[::order]
            b.face(quad, "dish_back")
    b.face((f[2][0], g[2][0], g[2][1], f[2][1]), "dish_back")
    for side in (f, g):
        for i in range(3):
            b._seam(side[i][0], side[i][1])
        for i in (0, 1):
            for s in (0, 1):
                b._seam(side[i][s], side[i + 1][s])


def along(s, up=0.0, side=0.0):
    """Point on the axis of the dish, s in front of its hub."""
    return tuple(HUB[i] + s * AXIS[i] + up * UP[i] + (side if i == 0 else 0.0) for i in range(3))


def dish(b, damaged):
    b.bone = "arm"
    # Arm out of the head of the mast, joint, hub.
    b.tube([(HUB[0], -0.90, HUB[2] + 0.03), (HUB[0], -0.72, HUB[2] + 0.03), along(-0.075)], [0.060, 0.060, 0.048], 8, "mast_steel", cap=True)
    b.tube([along(-0.100), along(-0.050), along(0.010), along(0.020)], [0.060, 0.092, 0.092, 0.070], 9, "mast_dark", cap=True)
    if not damaged:
        for a in (0.0, 120.0, 240.0):
            c = math.radians(a)
            b.tube([along(0.0, 0.060 * math.cos(c), 0.060 * math.sin(c)), along(FOCUS, 0.018 * math.cos(c), 0.018 * math.sin(c))], 0.008, 4, "mast_steel")
    else:
        b.tube([along(0.0, 0.05), along(FOCUS * 0.55, 0.045), along(FOCUS * 0.8, 0.10)], 0.008, 4, "mast_steel", cap=True)
    if not damaged:
        b.tube([along(FOCUS - 0.035), along(FOCUS), along(FOCUS + 0.035)], [0.030, 0.036, 0.024], 7, "feed", cap=True)
    for k in range(PETALS):
        if damaged and k in LOST:
            continue
        b.bone = f"petal_{k}"
        if damaged and k == LOOSE:
            # Its hinge has given way: turned back around the hub's edge and dropped a little.
            first = len(b.bm.verts)
            petal(b, k)
            turn_about(b, first, dish_point(HUB_R, petal_angle(k)), hinge(k), -48)
        else:
            petal(b, k)


def hinge(k):
    """Turning axis of a petal; a positive angle folds it forward along the axis of the dish."""
    a = petal_angle(k)
    out = [math.sin(a) * (i == 0) + math.cos(a) * UP[i] for i in range(3)]
    return (out[1] * AXIS[2] - out[2] * AXIS[1], out[2] * AXIS[0] - out[0] * AXIS[2], out[0] * AXIS[1] - out[1] * AXIS[0])


def turn_about(b, first, centre, axis, degrees):
    from mathutils import Matrix, Vector

    b.bm.verts.ensure_lookup_table()
    m = Matrix.Rotation(math.radians(degrees), 3, Vector(axis))
    for v in b.bm.verts[first:]:
        v.co = m @ (v.co - Vector(centre)) + Vector(centre)


def wound(b, corners, inward, part, seed):
    """Closes an opening of four corners with a plate that has a torn hole; its edge is bent inwards."""
    import random

    rnd = random.Random(seed)
    lerp = lambda a, c, t: tuple(u + (v - u) * t for u, v in zip(a, c))  # noqa: E731
    outer = []
    for i in range(4):
        a, c = corners[i], corners[(i + 1) % 4]
        outer += [a, lerp(a, c, 1 / 3), lerp(a, c, 2 / 3)]
    middle = tuple(sum(c[i] for c in corners) / 4 for i in range(3))
    edge = [lerp(p, middle, rnd.uniform(0.16, 0.50)) for p in outer]
    deep = [tuple(u + v * rnd.uniform(0.5, 1.0) for u, v in zip(lerp(p, middle, 0.12), inward)) for p in edge]
    rows = [[b.bm.verts.new(p) for p in row] for row in (outer, edge, deep)]
    n = len(outer)
    for k, name in ((0, part), (1, "torn")):
        for i in range(n):
            j = (i + 1) % n
            b.face((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]), name)
    for row in rows:
        for i in range(n):
            b._seam(row[i], row[(i + 1) % n])


def shape(b, variant):
    damaged = variant == "damaged"
    v = vehicle
    with b.at(rot=(0, 0, -90)):
        v.running_gear(b, "base", axles=False)
        v.hull(b)
        v.mast_bed(b)
        v.legs(b, True, lambda sx, sy: ("f" if sy > 0 else "r") + ("r" if sx > 0 else "l"))
        v.rams(b, 90, ("ram_0", "ram_1", "ram_2"))
        b.bone = "mast"
        x, y, z = v.PIVOT
        # Turned up around the pivot.
        with b.at(loc=(0, y + z, z - y), rot=(90, 0, 0)):
            if damaged:
                rows = v.mast(b, skip=((2, 6), (2, 5)))
                lo, hi = rows[2], rows[3]
                for side, inward, seed in ((6, (-0.05, 0, 0), 5), (5, (-0.03, 0, 0.045), 8)):
                    j = (side + 1) % 8
                    wound(b, (lo[side], lo[j], hi[j], hi[side]), inward, "mast", seed)
            else:
                v.mast(b)
        dish(b, damaged)
        if damaged:
            debris(b)


def debris(b):
    """The two lost petals lie on a guard and on the deck."""
    from mathutils import Euler, Matrix, Vector

    b.bone = "base"
    for k, at, rot in ((6, (0.520, -0.480, 0.385), (4, 3, 35)), (7, (0.200, -0.330, 0.405), (8, -4, 250))):
        first = len(b.bm.verts)
        petal(b, k)
        a = petal_angle(k)
        middle, chord = Vector(dish_point(MID_R, a)), Vector(dish_point(RIM_R, a)) - Vector(dish_point(HUB_R, a))
        chord.normalize()
        across = Vector(dish_point(MID_R, a + 0.1)) - Vector(dish_point(MID_R, a - 0.1))
        across.normalize()
        # Into axes of its own first, flat, then to its place.
        flat = Matrix((across, chord, across.cross(chord)))
        turn = Euler([math.radians(c) for c in rot], "XYZ").to_matrix()
        b.bm.verts.ensure_lookup_table()
        for q in b.bm.verts[first:]:
            q.co = turn @ (flat @ (q.co - middle)) + Vector(at)


def lights(b, damaged):
    if not damaged:
        with b.at(rot=(0, 0, -90)):
            x, y, z = along(FOCUS + 0.030)
            b.glow((x + 0.03, y + 0.03, z + 0.03), (0.612, 0.612, 0.5), 0.34, 0.34, 0)


def struct(p):
    """From the axes of the vehicle to those of the building."""
    return (p[1], -p[0], p[2])


def buildup():
    from mathutils import Vector

    v = vehicle

    def lift(f):
        return 90 * ramp(f, 14, 29, "smooth")

    def mast(f):
        return (0, 0, 0), math.radians(90 - lift(f)), (1, 1, 1)

    first, _ = v.ram_line(0)
    last, final = v.ram_line(90)

    def ram(stage):
        def pose(f):
            length, a = v.ram_line(lift(f))
            back = (0.0, 0.42 * (length - first) / (last - first) - 0.42, length - last)[stage]
            return (back * math.cos(a), 0, back * math.sin(a)), final - a, (1, 1, 1)

        return pose

    def leg(sx, sy, foot):
        start = 3 if sy > 0 else 6

        def pose(f):
            swing, drop = 1 - ramp(f, start, start + 5, "smooth"), 1 - ramp(f, start + 4, start + 7, "smooth")
            return (0, 0, v.LEG_UP * drop + (v.FOOT_UP * drop if foot else 0)), math.radians(sx * sy * 170) * swing, (1, 1, 1)

        return pose

    inside = (v.MAST_X, -1.0, HUB[2] + 0.03)

    def shift(f, pivot):
        """Out of the head of the mast, growing; far away as long as the mast is moving."""
        t = ramp(f, 29, 32.5, "smooth")
        s = mix(0.22, 1.0, t)
        place = [mix(i, h, t) + (p - h) * s for i, h, p in zip(inside, HUB, pivot)]
        move = [a - p for a, p in zip(place, pivot)]
        return struct(move) if f >= 28.5 else (0, 0, -30.0), (s, s, s)

    def arm(f):
        loc, s = shift(f, HUB)
        return loc, 0, s

    def fold(k):
        def pose(f):
            loc, s = shift(f, dish_point(HUB_R, petal_angle(k)))
            return loc, math.radians(66) * (1 - ramp(f, 31.5, 35.5, "smooth")), s

        return pose

    table = {"base": Bone((0, 0, 0), lambda f: ((0, 0, 0), 0, (1, 1, 1))), "mast": Bone(struct(v.PIVOT), mast), "arm": Bone(struct(HUB), arm)}
    for i in range(3):
        table[f"ram_{i}"] = Bone(struct((v.MAST_X, *v.RAM_FOOT)), ram(i))
    for sy in (1, -1):
        for sx in (1, -1):
            name = ("f" if sy > 0 else "r") + ("r" if sx > 0 else "l")
            for kind in ("leg", "foot"):
                table[f"{kind}_{name}"] = Bone(struct((v.LEG_X * sx, v.LEG_Y[sy], 0)), leg(sx, sy, kind == "foot"), "Z")
    for k in range(PETALS):
        table[f"petal_{k}"] = Bone(struct(dish_point(HUB_R, petal_angle(k))), fold(k), Vector(struct(hinge(k))))
    return 36, table


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step

    import numpy as np

    v = vehicle
    here = t.p.copy()
    # Back to the axes of the vehicle, and the mast back down.
    p, n = (np.stack([-a[:, 1], a[:, 0], a[:, 2]], 1) for a in (t.p, t.n))
    mast = t[v.MAST_PARTS] & ~((p[:, 1] > -0.80) & (p[:, 2] > 2.0))
    y0, z0 = v.PIVOT[1:]
    p[mast] = np.stack([p[mast, 0], y0 + (p[mast, 2] - z0), z0 - (p[mast, 1] - y0)], 1)
    n[mast] = np.stack([n[mast, 0], n[mast, 2], -n[mast, 1]], 1)
    t.p, t.n = p, n
    v.paint(t, variant)
    # The dish: dark ribbed back, pale inside with rings, joints between the petals.
    q = np.stack([p[:, 0] - HUB[0], (p - np.array(HUB)) @ np.array(UP), (p - np.array(HUB)) @ np.array(AXIS)], 1)
    r, a = np.hypot(q[:, 0], q[:, 1]), np.degrees(np.arctan2(q[:, 0], q[:, 1]))
    s = t["dish_back"]
    metal(t, s, rgb(92, 96, 106), 0.9, 0.45, 0.55)
    ok = np.ones(int(s.sum())) if variant != "damaged" else (r[s] < 0.40) * 1.0
    rib = np.maximum(line(a[s] - 20, 40, 5.0), line(r[s] - MID_R, 9, 0.014)) * ok
    t.col[s] = mix(t.col[s], rgb(142, 144, 150), 0.7 * rib)
    t.h[s] += 0.004 * rib
    s = t["dish"]
    metal(t, s, rgb(186, 188, 180), 0.6, 0.42, 0.35)
    ok = np.ones(int(s.sum())) if variant != "damaged" else (r[s] < 0.40) * 1.0
    rings = np.maximum(line(r[s] - 0.145, 9, 0.007), line(r[s] - 0.295, 9, 0.007)) * ok
    t.col[s] *= 1 - 0.4 * np.maximum(rings, line(a[s], 40, 3.0) * step(0.11, 0.10, r[s]) * ok)[:, None]
    s = t["feed"]
    t.col[s], t.rough[s] = rgb(150, 164, 214), 0.25
    t.glow[s] = rgb(70, 92, 200) * 0.8
    if variant != "damaged":
        return
    s = t["torn"]
    t.col[s] = rgb(84, 76, 68) * (0.45 + 0.9 * noise(p[s], 22, 4, 9))[:, None]
    t.rough[s], t.metal[s] = 0.9, 0.3
    # Soot around the hole in the mast, at the broken dish and on the housing.
    soot = np.zeros(len(p))
    for centre, size in (((0.34, -0.93, 1.72), 0.46), (tuple(HUB), 0.30), ((-0.10, -0.35, 0.86), 0.36)):
        q = np.stack([-here[:, 1], here[:, 0], here[:, 2]], 1)
        away = np.linalg.norm(q - np.array(centre), axis=1)
        soot = np.maximum(soot, step(size, size * 0.35, away + 0.26 * (noise(here, 8, 4, 33) - 0.5)))
    # Breaks run out from the wounds only: it is steel.
    solid = t["hull mast mast_team team"]
    crack = fractures(here * 1.5) * solid * step(0.05, 0.45, soot) * step(0.44, 0.54, noise(here, 2.6, 2, 32))
    t.col *= 1 - 0.80 * crack[:, None]
    t.h -= 0.005 * crack
    # The window has a star of cracks and a hole.
    s = t["glass"]
    star = fractures(here * 3.2)[s]
    t.col[s] = mix(t.col[s], rgb(170, 178, 190), 0.65 * star)
    gone = step(0.085, 0.075, np.hypot(p[s, 0] + 0.06, p[s, 2] - 0.775) + 0.05 * (noise(p[s], 30, 2, 35) - 0.5)) * (n[s, 1] > 0.5)
    t.col[s], t.rough[s] = mix(t.col[s], rgb(8, 8, 9), gone), mix(t.rough[s], 0.9, gone)
    t.col[:] = mix(t.col, rgb(24, 23, 25), 0.82 * soot)
    t.rough[:] = np.maximum(t.rough, 0.9 * soot)
    s = t["feed lamp tail"]
    t.glow[s], t.col[s] = 0.0, rgb(92, 90, 84)
