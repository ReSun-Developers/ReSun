"""Deployed Mobile Sensor Array, 1x1 cell: the vehicle on its four legs with the mast up and the dish open.

The vehicle and its paint come from gdi_mobile_sensor_array.py, so both stand exactly in the same place. As in the original sprite (GADPSA) the
vehicle looks to the lower right of the screen, which is +X here, and the buildup starts with the vehicle as it drives:
the legs swing out, the mast goes up on two rams, a folded dish comes out of a mount on its head and opens to the sky."""
import math

import gdi_mobile_sensor_array as vehicle
from buildup_poses import Bone, mix, ramp
from gdi_amphibious_apc import dress

NAME = "gdi_deployed_sensor_array"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_deployed_sensor_array_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = vehicle.BEVEL, vehicle.SHARP
VARIANTS = ("", "damaged")
PARTS = vehicle.PARTS
# The sprite's glint on the dish: five frames of 4 ticks each.
CHASE = {"seconds": 1.4, "steps": 7, "warm": (0.55, 0.62, 1.0), "energy": 2.0}

PETALS, HUB_R, MID_R, RIM_R = 9, 0.070, 0.205, 0.335
DEEP = 1.1  # depth of the bowl: DEEP * r * r
AXIS_Y = vehicle.PIVOT[1] + vehicle.PIVOT[2] - vehicle.MAST_Z  # middle of the raised mast
TOP = vehicle.PIVOT[2] - vehicle.PIVOT[1] + vehicle.SLIDE + 0.990
HUB = (vehicle.MAST_X, -0.450, 2.392)  # over the front edge of the mast's head
TILT = math.radians(60)  # the bowl opens to the sky: forward and this much up. Its rim passes over the head of the mast
AXIS = (0.0, math.cos(TILT), math.sin(TILT))
UP = (0.0, -math.sin(TILT), math.cos(TILT))
FOCUS = 0.175
LOST, SNAPPED = (6, 7), 4  # petals of the damaged dish that are gone or broken off half way


def dish_point(r, angle, back=0.0):
    """Point of the dish in the axes of the vehicle; back moves it behind the surface."""
    deep = DEEP * r * r - back
    side, high = r * math.sin(angle), r * math.cos(angle)
    return tuple(HUB[i] + (side if i == 0 else 0.0) + high * UP[i] + deep * AXIS[i] for i in range(3))


def petal_angle(k):
    return math.tau * (k + 0.5) / PETALS


def petal(b, k, snapped=False):
    """Curved plate, 2.5 cm thick. snapped: ends in a torn edge behind its middle."""
    half = math.pi / PETALS * 0.965
    a = petal_angle(k)
    radii = (HUB_R, MID_R, RIM_R)
    ends = ((MID_R + 0.050, MID_R + 0.012) if snapped else (RIM_R, RIM_R))
    front, back = ([[dish_point(ends[j] if i == 2 else r, a + s * half, d) for j, s in enumerate((-1, 1))] for i, r in enumerate(radii)] for d in (0.0, 0.025))
    f, g = ([[b.bm.verts.new(p) for p in row] for row in side] for side in (front, back))
    for i in (0, 1):
        b.face((f[i][0], f[i + 1][0], f[i + 1][1], f[i][1]), "dish")
        b.face((g[i][1], g[i + 1][1], g[i + 1][0], g[i][0]), "back")
        for s, order in ((0, 1), (1, -1)):
            b.face((g[i][s], g[i + 1][s], f[i + 1][s], f[i][s])[::order], "back")
    b.face((f[2][0], g[2][0], g[2][1], f[2][1]), "torn" if snapped else "back")


def along(s, up=0.0, side=0.0):
    """Point on the axis of the dish, s in front of its hub."""
    return tuple(HUB[i] + s * AXIS[i] + up * UP[i] + (side if i == 0 else 0.0) for i in range(3))


def dish(b, damaged):
    # Short arm on the front of the mast's head, trunnion, hub.
    b.bone = "arm"
    x, y, z = along(-0.058)
    b.box((x, (AXIS_Y + 0.150 + y) / 2, z - 0.030), (0.105, y - AXIS_Y - 0.150, 0.110), "joint", floor=True, taper=0.008)
    b.tube([(x - 0.088, y, z), (x + 0.088, y, z)], 0.052, 10, "joint", cap=True)
    b.tube([along(-0.050), along(0.008), along(0.022)], [0.070, 0.070, 0.052], 11, "joint", cap=True)
    # The receiver stays when the dish breaks: the game shows its light in both states.
    b.tube([along(0.0), along(FOCUS - 0.030)], [0.030, 0.024], 7, "joint")
    b.tube([along(FOCUS - 0.050), along(FOCUS - 0.030), along(FOCUS + 0.030), along(FOCUS + 0.045)], [0.026, 0.052, 0.052, 0.034], 9, "feed", cap=True)
    for k in range(PETALS):
        if damaged and k in LOST:
            continue
        b.bone = f"petal_{k}"
        petal(b, k, damaged and k == SNAPPED)


def hinge(k):
    """Turning axis of a petal; a positive angle folds it forward along the axis of the dish."""
    a = petal_angle(k)
    out = [math.sin(a) * (i == 0) + math.cos(a) * UP[i] for i in range(3)]
    return (out[1] * AXIS[2] - out[2] * AXIS[1], out[2] * AXIS[0] - out[0] * AXIS[2], out[0] * AXIS[1] - out[1] * AXIS[0])


def shape(b, variant):
    damaged = variant == "damaged"
    v = vehicle
    x, y, z = v.PIVOT
    with b.at(rot=(0, 0, -90)):
        v.running_gear(b, "base", axles=False)
        v.hull(b)
        v.mast_bed(b)
        v.legs(b, True, lambda sx, sy: ("f" if sy > 0 else "r") + ("r" if sx > 0 else "l"))
        v.rams(b, 90, ("ram_0", "ram_1", "ram_2"))
        dish(b, damaged)
        b.bone = "mast"
        with b.at(loc=(0, y + z, z - y + v.SLIDE), rot=(90, 0, 0)):  # turned up around the pivot
            v.mast(b)
        if damaged:
            debris(b)
    if damaged:
        wound(b, "mast", HIT, (v.MAST_X, AXIS_Y, HIT[2]), 0.75, 5)
        wound(b, "base", (-0.040, -0.250, 0.845), (-0.160, -0.500, 0.600), 1.0, 9)
        with b.at(rot=(0, 0, -90)):  # what the holes show
            b.box((v.MAST_X, AXIS_Y, HIT[2] - 0.110), (0.21, 0.19, 0.62), "core", floor=True)
            b.bone = "base"
            pit(b, (-0.338, 0.002), (-0.700, -0.170), 0.400, (0.845, 0.700))
            # Bent frame and a pipe in the dark.
            b.beam((-0.320, -0.400, 0.640), (0.000, -0.330, 0.700), 0.045, 0.060, "torn")
            b.tube([(-0.130, -0.690, 0.560), (-0.150, -0.400, 0.610), (-0.080, -0.190, 0.560)], 0.030, 7, "torn")
    # The buildup starts with the mast down and the dish folded: what they hide at the end is seen then.
    v.close(b, spare=lambda bone, part, normal: part in ("dish", "back", "tip", "bed", "deck", "rod") or (bone == "mast" and part != "core"))


HIT = (0.350, AXIS_Y + 0.205, 1.700)  # the hole in the mast


def pit(b, xs, ys, floor, tops):
    """Dark inside of the housing, seen from within: floor and four walls whose tops lie just under its plates."""
    (x0, x1), (y0, y1) = xs, ys
    v = {(i, j, k): b.bm.verts.new((xs[i], ys[j], tops[j] if k else floor)) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    for face in (((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)),
                 ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))):
        b.face([v[c] for c in face], "core")


def wound(b, bone, at, middle, flat, seed):
    """Hole of 0.15 m round `at` (axes of the vehicle) in whatever is there, its torn edge bent towards `middle`."""
    import bmesh
    from kit import burst
    from mathutils import Vector

    at = Vector(struct(at))
    b.bone = bone
    # Smaller faces round it first: burst() only drops whole ones.
    for i in range(3):
        for off in (-0.17, -0.10, -0.035, 0.035, 0.10, 0.17):
            near = [f for f in b.bm.faces if all(min(v.co[k] for v in f.verts) < at[k] + 0.12 and max(v.co[k] for v in f.verts) > at[k] - 0.12 for k in range(3))]
            way = Vector([float(k == i) for k in range(3)])
            bmesh.ops.bisect_plane(b.bm, geom=list({x for f in near for x in (*f.verts, *f.edges)}) + near, plane_co=at + off * way, plane_no=way)
    b.bm.verts.ensure_lookup_table()
    burst(b, 0, lambda p: ((p - at) * Vector((1, 1, flat))).length < 0.150, struct(middle), 0.050, 0.030, seed)


def debris(b):
    """The lost petals: one leans on the guard, one lies on the deck."""
    from mathutils import Euler, Matrix, Vector

    b.bone = "base"
    for k, at, rot in ((6, (0.500, -0.500, 0.372), (4, 3, 35)), (7, (0.215, -0.150, 0.420), (10, -5, 250))):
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
            b.glow((x + 0.03, y + 0.03, z + 0.03), (0.612, 0.612, 0.5), 0.24, 0.24, 0)


def struct(p):
    """From the axes of the vehicle to those of the building."""
    return (p[1], -p[0], p[2])


def buildup():
    from mathutils import Vector

    v = vehicle

    def lift(f):
        # Never quite flat: with the mast exactly on the axes the game shaded the top of its foot dark in some frames and light in others.
        return mix(0.06, 90, ramp(f, 14, 29, "smooth"))

    def mast(f):
        a = math.radians(lift(f))
        back = v.slid(lift(f)) - v.SLIDE
        return (back * math.cos(a), 0, back * math.sin(a)), math.radians(90) - a, (1, 1, 1)

    first, _ = v.ram_line(0)
    last, final = v.ram_line(90)

    def ram(stage):
        def pose(f):
            length, a = v.ram_line(lift(f))
            back = (0.0, v.OUT * (length - first) / (last - first) - v.OUT, length - last)[stage]
            return (back * math.cos(a), 0, back * math.sin(a)), final - a, (1, 1, 1)

        return pose

    def leg(sx, sy, foot):
        start = 3 if sy > 0 else 6

        def pose(f):
            swing, drop = 1 - ramp(f, start, start + 5, "smooth"), 1 - ramp(f, start + 4, start + 7, "smooth")
            return (0, 0, v.LEG_UP * drop + (v.FOOT_UP * drop if foot else 0)), math.radians(sx * sy * 170) * swing, (1, 1, 1)

        return pose

    inside, above = (v.MAST_X, AXIS_Y, TOP - 0.20), (v.MAST_X, AXIS_Y, TOP + 0.10)

    def shift(f, pivot):
        """Folded and small out of the hatch on top of the mast, then over to its front edge, growing; far away as long as the mast is moving."""
        t = ramp(f, 30.5, 32.5, "smooth")
        s = mix(0.30, 1.0, ramp(f, 30.5, 33, "smooth"))
        place = [mix(mix(i, a, ramp(f, 29, 30.5, "smooth")), h, t) + (p - h) * s for i, a, h, p in zip(inside, above, HUB, pivot)]
        move = [a - p for a, p in zip(place, pivot)]
        return struct(move) if f >= 28.5 else (0, 0, -30.0), (s, s, s)

    def arm(f):
        loc, s = shift(f, HUB)
        return loc, 0, s

    def fold(k):
        def pose(f):
            loc, s = shift(f, dish_point(HUB_R, petal_angle(k)))
            return loc, math.radians(66) * (1 - ramp(f, 32.5, 35.5, "smooth")), s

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


def dish_axes(p):
    """Distance from the axis of the dish, angle round it in degrees, distance in front of the hub."""
    import numpy as np

    q = p - np.array(HUB, np.float32)
    up, front = q @ np.array(UP, np.float32), q @ np.array(AXIS, np.float32)
    return np.hypot(q[:, 0], up), np.degrees(np.arctan2(q[:, 0], up)), front


def lay_down(t):
    """Texels back into the axes of the vehicle, and the mast back down: then the paint of the vehicle fits. Gives the real places."""
    import numpy as np

    v = vehicle
    p, n = (np.stack([-a[:, 1], a[:, 0], a[:, 2]], 1) for a in (t.p, t.n))
    real = p.copy()
    mast = t[v.MAST_PARTS] & ~(t["core"] & (p[:, 2] < 1.0))
    y0, z0 = v.PIVOT[1:]
    p[mast] = np.stack([p[mast, 0], y0 + (p[mast, 2] - z0 - v.SLIDE), z0 - (p[mast, 1] - y0)], 1)
    n[mast] = np.stack([n[mast, 0], n[mast, 2], -n[mast, 1]], 1)
    t.p, t.n = p, n
    # The clip starts with the mast down: no shade of the raised one on what is open then, or the paint jumps when the vehicle deploys.
    bare = t["mast clamp bed house yoke"]
    t.ao[bare] = np.maximum(t.ao[bare], 0.75)
    # Same for the legs: what is the front while they are folded stands in the gap beside the tracks later.
    legs = t["leg foot"] & (p[:, 2] > 0.03)
    t.ao[legs] = np.maximum(t.ao[legs], 0.66)
    return real


def paint_dish(t, real, pale, dark):
    """Dark ribbed back, pale worn inside with rings, joints between the petals. What lies about has no rings."""
    import materials as m
    import numpy as np
    from paint_lib import step

    r, a, _ = dish_axes(real)
    whole = (r < RIM_R + 0.02) & (real[:, 2] > 1.8)
    s = t["back"]
    m.coat(t, s, *dark)
    f = s & whole
    rib = np.maximum(step(0.020, 0.014, np.abs((a[f] / 40) % 1 - 0.5) * np.radians(40) * r[f]), step(0.018, 0.012, np.abs(r[f] - MID_R)))
    m.darken(t, f, -9 * rib)
    t.h[f] += 0.012 * rib
    s = t["dish"]
    m.coat(t, s, *pale)
    t.ao[s] = np.maximum(t.ao[s], 0.85)  # it lies in its own shade; the sprite's is the palest place
    f = s & whole
    ring = np.maximum(step(0.009, 0.005, np.abs(r[f] - 0.145)), step(0.009, 0.005, np.abs(r[f] - 0.265)))
    # The half towards the mast lies in the shade, as in the sprite.
    m.darken(t, f, 14 * step(0.12, -0.12, real[f, 1] - HUB[1] - 0.06))
    m.darken(t, f, 12 * ring + 16 * step(0.095, 0.075, r[f]) + 9 * step(RIM_R - 0.022, RIM_R - 0.014, r[f]))
    s = t["joint"]
    m.coat(t, s, "steel_dark", -20)
    s = t["feed"]
    m.coat(t, s, "machinery", 4)
    r, _, d = dish_axes(real)
    f = s & (d > FOCUS + 0.028)
    t.col[f], t.rough[f], t.metal[f] = (0.44, 0.50, 0.70), 0.2, 0
    t.glow[f] = (0.17, 0.23, 0.50)


def wounded(t, real, lamps="box spot beacon tail"):
    """Damage: burnt metal in the holes, soot close around them, breaks that run out of them, dead lamps, a shot wind screen."""
    import materials as m
    import numpy as np
    from paint_lib import fractures, mix, noise, step

    s = t["torn"]
    m.coat(t, s, "steel_dark", -20)
    m.coat(t, t["core"], "gap", 0)
    away = np.full(len(real), 9.0, np.float32)
    for at, size in ((HIT, 1.0), ((-0.040, -0.250, 0.845), 1.0), ((0.05, HUB[1] - 0.02, HUB[2]), 0.75)):
        away = np.minimum(away, np.linalg.norm((real - np.array(at, np.float32)) * np.array((1, 1, 0.75), np.float32), axis=1) / size)
    away = away + 0.16 * (noise(real, 9, 4, 33) - 0.5)
    on = ~t["core"] & ~t["torn"]
    m.smudge(t, on, "soot", 0.80 * step(0.30, 0.13, away[on]))
    crack = fractures(real * 1.5) * t["mast house cab"] * step(0.46, 0.26, away) * step(0.42, 0.54, noise(real, 2.6, 2, 32))
    m.cracks(t, on, crack[on])
    s = t["pane"] & (t.n[:, 1] > 0.42)
    hit = np.hypot(t.p[s, 0] + 0.075, t.p[s, 2] - 0.740) + 0.05 * (noise(t.p[s], 30, 2, 35) - 0.5)
    star = fractures(real * 3.0)[s] * step(0.18, 0.10, hit)
    t.col[s] = mix(t.col[s], np.array((0.42, 0.46, 0.48), np.float32), 0.7 * star)
    t.col[s] = mix(t.col[s], m.P["gap"], step(0.056, 0.046, hit))
    s = t[lamps]
    lit = s & (t.glow.max(1) > 0.002)
    t.glow[s] = 0
    t.col[lit] = m.shade(np.broadcast_to(m.P["machinery"], (int(lit.sum()), 3)), 14)


def deep(t, real):
    """Last of all: dull torn edges, and the inside behind the holes, black and uneven, lighter only where a frame or a cable runs through it."""
    import numpy as np
    from paint_lib import noise, rgb, step

    s = t["torn"]  # small sheets that lie flat flash white in the sun
    t.col[s], t.rough[s], t.metal[s] = np.minimum(t.col[s], 0.26), 0.95, 0
    s = t["core"]
    c = rgb(13, 12, 11) * (0.5 + 1.2 * noise(real[s], 14, 4, 71))[:, None]
    rib = step(0.40, 0.46, np.abs((real[s, 1] / 0.115) % 1 - 0.5)) * step(0.35, 0.55, noise(real[s], 7, 3, 72))
    t.col[s] = c * (1 + 1.6 * rib)[:, None]
    t.rough[s], t.metal[s], t.team[s] = 1.0, 0, 0


def paint(t, variant):
    import materials as m
    import numpy as np

    v = vehicle
    damaged = variant == "damaged"
    m.edge_distance(t)  # in the true axes, before they change
    real = lay_down(t)
    under = t["mast"] & (t.n[:, 2] < -0.45)  # what one sees of the mast when it stands
    t.ao[under] = np.maximum(t.ao[under], 0.92)

    def layout(t):
        v.layout(t)
        paint_dish(t, real, ("steel_dark", -4), ("steel_dark", -32))
        if damaged:
            wounded(t, real)

    dress(t, layout, v.PAINTED, v.METAL + " dish back" + (" torn" if damaged else ""), v.TONES, v.worn, v.soiled)
    if damaged:
        deep(t, real)
