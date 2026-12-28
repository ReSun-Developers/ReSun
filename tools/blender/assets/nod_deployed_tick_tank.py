"""Nod Tick Tank dug in, 1x1 cell. It looks towards +X, the lower right of the screen, like the original sprite.

After the sprite (GATICK) and its buildup: the tank drives its nose into the ground until it stands almost upright,
the deck towards the player. Meanwhile the turret slides along the rail on the hump to the tank's back plate, which is
now the top. Hull, turret and their paint come from nod_tick_tank.py.

The turret of the finished building is a model of its own, but the buildup clip has only the parts of the body. So the
body carries a second turret below the ground, which only the buildup brings up."""
import math

import nod_tick_tank as tank

NAME = "nod_deployed_tick_tank"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_tick_tank_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 512}
VARIANTS = ("", "damaged", "turret")
PARTS = tank.PARTS + ["earth", "torn"]

TILT = 80.0
C, S = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
STAND = (-0.36, 0.0, -0.25)  # where the middle of the tank's belly ends up
RING = (0.015, 0.0, 0.880)
SPARE = (0.0, 0.0, -1.75)  # the turret for the buildup
SOCKETS = [("main", "turret", RING, 0.94, True, (0, 0, 0.315))]


def turned(y, z, tilt):
    """Offset (X, Z) in the building of a point (y, z) of the tank, nose down by `tilt` degrees."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return y * c + z * s, z * c - y * s


def wound(b, target, across, shift, size, depth, seed):
    """Tears a hole into the flat face nearest to `target`: jagged lip, walls and a floor inside. The hole lies
    `shift` from the middle of the face along the direction `across`."""
    import bmesh
    import numpy as np
    from mathutils import Vector

    f = min((f for f in b.bm.faces if len(f.verts) == 4), key=lambda f: (f.calc_center_median() - Vector(target)).length)
    part = next(n for n, i in b.ids.items() if i == f[b.part])
    corners = [np.array(v.co) for v in f.verts]
    n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
    n /= np.linalg.norm(n)
    e1 = np.array(across, float) - n * np.dot(across, n)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    mid = np.mean(corners, 0) + e1 * shift
    flat = [np.array((np.dot(p - mid, e1), np.dot(p - mid, e2))) for p in corners]
    bmesh.ops.delete(b.bm, geom=[f], context="FACES")
    rng = np.random.default_rng(seed)
    angles = sorted([math.atan2(p[1], p[0]) for p in flat] + list(np.linspace(-3.0, 3.0, 11) + rng.uniform(-0.12, 0.12, 11)))
    outer, lip, deep = [], [], []
    for a in angles:
        d = np.array((math.cos(a), math.sin(a)))
        # Where the ray meets the border of the face, which may be slightly warped.
        reach, edge = min((np.cross(p, q - p) / np.cross(d, q - p), i) for i, (p, q) in enumerate(zip(flat, flat[1:] + flat[:1]))
                          if np.cross(d, q - p) > 1e-9)
        p, q = flat[edge], flat[(edge + 1) % 4]
        along = np.dot(d * reach - p, q - p) / np.dot(q - p, q - p)
        r = min(rng.uniform(0.65, 1.15) / math.hypot(d[0] / size[0], d[1] / size[1]), 0.90 * reach)

        def at(k, h):
            return b.bm.verts.new(mid + e1 * d[0] * k + e2 * d[1] * k + n * h)

        outer.append(b.bm.verts.new(corners[edge] * (1 - along) + corners[(edge + 1) % 4] * along))
        lip.append(at(r, rng.uniform(-0.012, 0.016)))
        deep.append(at(r * 0.80, -depth))
    for i in range(len(angles)):
        j = (i + 1) % len(angles)
        b.face((outer[i], outer[j], lip[j], lip[i]), part)
        b.face((lip[i], lip[j], deep[j], deep[i]), "torn")
    b.face(deep, "torn")
    for ring in (lip, deep):
        for i in range(len(ring)):
            b._seam(ring[i], ring[(i + 1) % len(ring)])
    b._seam(lip[0], deep[0])


def dug_in(b, damaged):
    import bmesh
    import numpy as np

    b.bone = "hull"
    with b.at(loc=STAND, rot=(-TILT, 0, -90)):
        tank.hull(b)
        if damaged:
            wound(b, (0.249, -0.37, 0.678), (0, 1, 0), -0.13, (0.17, 0.085), 0.15, 5)
            inside = min(b.bm.faces, key=lambda f: abs(f.calc_center_median().x - 0.592) + abs(f.calc_center_median().z - 0.21) + 9 * (f.calc_area() < 0.3))
            bmesh.ops.delete(b.bm, geom=[inside], context="FACES")
            wound(b, (0.633, -0.12, 0.21), (0, 1, 0), -0.46, (0.20, 0.125), 0.10, 8)
            # The outer wall of a tray is gone but for a stump.
            gone = [f for f in b.bm.faces if all(v.co.x > 0.55 and v.co.z > 0.485 and v.co.y < -0.19 for v in f.verts) 
                    and f.calc_center_median().x < 0.61 and any(abs(v.co.x - 0.557) > 1.5e-3 for v in f.verts)]
            bmesh.ops.delete(b.bm, geom=gone, context="FACES")
            b.box((0.575, -0.575, 0.480), (0.044, 0.758, 0.036), "hull", floor=True)
            b.slab([(-0.50, 0.49), (-0.20, 0.49), (-0.20, 0.515), (-0.40, 0.535), (-0.445, 0.515)], "x", 0.555, 0.600, "team")
            b.slab([(-0.955, 0.49), (-0.80, 0.49), (-0.90, 0.545), (-0.975, 0.570)], "x", 0.555, 0.600, "team")
    # Collar that levels the turret.
    b.bone = "collar"
    b.lathe((RING[0], RING[1], 0), [(0.13, 0.735, "dark"), (0.205, 0.825, "steel"), (0.225, 0.835, "steel"), (0.225, 0.862, "steel"),
                                    (0.200, 0.875, "dark"), (0.0, 0.875, "dark")], 14)
    # Earth thrown up all round, more where the nose went in.
    b.bone = "earth"
    rng = np.random.default_rng(12)
    rings, count = [[], [], [], []], 20
    for i in range(count):
        a = math.tau * i / count
        x, y = math.cos(a), math.sin(a)
        k = 1 / (abs(x) ** 3 + abs(y) ** 3) ** (1 / 3)
        rough = rng.uniform(0.93, 1.05)
        crest = 0.115 + 0.060 * max(0, x) + rng.uniform(-0.035, 0.045)
        for ring, (rx, ry, z) in zip(rings, ((0.70, 0.93, -0.02), (0.60, 0.84, crest * 0.62), (0.46, 0.73, crest), (0.08, 0.40, crest * 0.75))):
            ring.append((x * k * rx * rough + 0.02, y * k * ry * rough, z))
    b.loft(rings, "earth", floor=False)
    for x, y, s, yaw in ((0.66, -0.42, 0.10, 20), (0.60, 0.50, 0.12, 50), (0.10, -0.90, 0.09, 65), (-0.36, -0.82, 0.12, 10), (0.70, 0.08, 0.07, 35)):
        with b.at(loc=(x, y, 0.03), rot=(12, 20, yaw)):
            b.prism([(-s / 2, -s / 2, -0.03), (s / 2, -s * 0.4, -0.03), (s * 0.45, s / 2, -0.03), (-s * 0.4, s * 0.45, -0.03)],
                    [(-s * 0.3, -s * 0.25, s * 0.6), (s * 0.28, -s * 0.3, s * 0.5), (s * 0.25, s * 0.3, s * 0.65), (-s * 0.2, s * 0.25, s * 0.5)], "earth", floor=True)
    if damaged:
        for x, y, z, yaw, lx, ly, part in ((0.48, -0.66, 0.135, 25, 0.24, 0.10, "team"), (0.62, -0.18, 0.115, 70, 0.17, 0.12, "skirt"), (0.20, -0.86, 0.07, -15, 0.13, 0.09, "steel")):
            with b.at(loc=(x, y, z), rot=(10, 16, yaw)):
                b.slab([(-lx / 2, -ly / 2), (lx * 0.35, -ly / 2), (lx / 2, 0), (lx * 0.2, ly / 2), (-lx * 0.4, ly * 0.35)], "z", -0.018, 0.018, part)
    else:
        b.bone = "turret"
        with b.at(loc=SPARE):
            tank.turret(b)


def shape(b, variant):
    if variant == "turret":
        tank.turret(b)
    else:
        dug_in(b, variant == "damaged")


def buildup():
    from buildup_poses import Bone, mix, ramp, rise
    from mathutils import Euler, Vector

    def lean(f):
        return TILT * ramp(f, 1, 17, "smooth")

    def base(f):
        k = lean(f) / TILT
        return STAND[0] * k, STAND[2] * k

    def hull(f):
        x, z = base(f)
        return (x - STAND[0], 0, z - STAND[2]), math.radians(lean(f) - TILT), (1, 1, 1)

    # Way of the turret in the tank's axes (y, z): off its ring, along the rail, over the edge to the back plate.
    ex, ez = RING[0] - STAND[0], RING[2] - STAND[2]
    end = (ex * C - ez * S, ex * S + ez * C)
    way = [(0.0, *tank.RING[1:]), (0.18, 0.16, 0.77), (0.30, -0.05, 0.80), (0.66, -0.66, 0.84), (0.84, -0.94, 0.80), (1.0, *end)]

    def spare(f):
        u = ramp(f, 4, 18, "smooth")
        k = next(i for i in range(1, len(way)) if u <= way[i][0])
        s = (u - way[k - 1][0]) / (way[k][0] - way[k - 1][0])
        y, z = (mix(way[k - 1][i], way[k][i], s) for i in (1, 2))
        x, h = turned(y, z, lean(f))
        dx, dz = base(f)
        # Stands up straight on the way and turns to its place of rest in the end.
        pitch = lean(f) * (1 - min(1.0, max(0.0, (u - 0.1) / 0.9)))
        q = Euler((0, math.radians(pitch), 0)).to_quaternion() @ Euler((0, 0, math.radians(-90 * (1 - ramp(f, 16, 20, "smooth"))))).to_quaternion()
        axis, angle = q.to_axis_angle()
        bones["turret"].axis = Vector(axis)
        return (x + dx - SPARE[0], 0, h + dz - SPARE[2]), angle, (1, 1, 1)

    def collar(f):
        # Rises out of the back plate once that is the top.
        s = max(0.02, ramp(f, 15.5, 18))
        return (0, 0, -0.16 * (1 - s)), 0, (s, s, 1)

    bones = {"hull": Bone(STAND, hull), "turret": Bone(SPARE, spare), "collar": Bone((RING[0], 0, 0.80), collar),
             "earth": Bone((0, 0, 0), rise(0.30, 3, 15, 0.7))}
    return 20, bones


def paint(t, variant):
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    world, normal = t.p.copy(), t.n.copy()
    x, y, z = world.T
    if variant == "turret":
        tank.paint_turret(t, np.ones(len(x), bool))
        return
    spare = z < -1.30
    loose = t["earth torn"] | (np.hypot(x - RING[0], y) < 0.23) & (z > 0.73) & t["steel dark"]
    debris = t["team skirt steel"] & ~spare & (z < 0.20) & (z > 0.0) & ((x > 0.40) | (y < -0.74))
    hull = ~(spare | loose | debris)
    # What is underground now is seen while the tank digs in.
    t.ao[hull] = np.where(z[hull] < 0.22, np.maximum(t.ao[hull], 0.75), t.ao[hull])
    t.ao[spare] = np.maximum(t.ao[spare], 0.80)
    # Back to the axes of the tank.
    px, pz = x - STAND[0], z - STAND[2]
    t.p[hull] = np.stack([-y, px * C - pz * S, px * S + pz * C], 1)[hull]
    t.n[hull] = np.stack([-normal[:, 1], normal[:, 0] * C - normal[:, 2] * S, normal[:, 0] * S + normal[:, 2] * C], 1)[hull]
    t.p[spare] -= np.array(SPARE, np.float32)
    tank.paint_hull(t, hull, TILT)
    tank.paint_turret(t, spare)
    t.p[:], t.n[:] = world, normal
    tank.paint_common(t, loose | debris)
    s = t["earth"]
    p = world[s]
    soil = mix(rgb(74, 58, 42), rgb(122, 98, 70), noise(p, 5, 5, 71))
    soil *= (0.72 + 0.50 * noise(p, 26, 4, 72))[:, None]
    t.col[s] = mix(soil, rgb(140, 122, 96), 0.5 * step(0.62, 0.72, noise(p, 34, 2, 73)))
    t.rough[s] = 0.95
    t.h[s] += 0.020 * noise(p, 14, 4, 74)
    # Soil clings to the plates above the ground.
    s = hull & (z > 0)
    clod = step(0.30, 0.10, z[s] + 0.22 * (noise(world[s], 10, 4, 75) - 0.5))
    t.col[s] = mix(t.col[s], rgb(104, 82, 58), 0.40 * clod * (1 - 0.4 * t.team[s]))
    t.rough[s] = np.maximum(t.rough[s], 0.9 * clod)
    s = t["torn"]
    t.col[s] = rgb(70, 62, 58) * (0.30 + 0.9 * noise(world[s], 22, 4, 76))[:, None]
    t.rough[s], t.metal[s] = 0.8, 0.3
    if variant == "damaged":
        crack = fractures(world * 1.8) * t["team hull skirt steel"] * step(0.50, 0.60, noise(world, 2.2, 2, 77)) * hull
        t.col *= 1 - 0.8 * crack[:, None]
        t.h -= 0.004 * crack
        for spot, r in (((0.26, -0.25, 0.38), 0.30), ((-0.23, -0.64, 0.36), 0.32), ((0.10, -0.58, 0.72), 0.20)):
            d = np.linalg.norm(world - np.array(spot), axis=1)
            soot = step(r, r * 0.55, d + 0.20 * (noise(world, 9, 4, 78) - 0.5))
            t.col[:] = mix(t.col, rgb(24, 23, 25), 0.82 * soot)
            t.rough[:] = np.maximum(t.rough, 0.9 * soot)
        t.glow[t["tail"]] = 0
        t.col[t["tail"]] *= 0.35
