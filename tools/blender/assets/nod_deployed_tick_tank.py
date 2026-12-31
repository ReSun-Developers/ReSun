"""Nod Tick Tank dug in, 1x1 cell. It looks towards +X, the lower right of the screen, like the original sprite.

After the sprite (GATICK) and its buildup: the tank drives its nose into the ground until it stands almost upright,
the deck towards the player. Meanwhile the turret slides along the rail on the hump to the tank's back plate, which is
now the top. Hull, turret and their paint come from nod_tick_tank.py.

The sprite is lighter on skirts and scoops than the vehicle is, and the sign has to stand upright. So the buildup starts with thin covers
on these faces, painted like the vehicle; while the tank tips over they sink into the hull, the back end first (see covers(), veil()).

The turret of the finished building is a model of its own, but the buildup clip has only the parts of the body. So the
body carries a second turret below the ground, which only the buildup brings up."""
import math

import nod_tick_tank as tank

NAME = "nod_deployed_tick_tank"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_tick_tank_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 512}
AO_IN_COLOUR = tank.AO_IN_COLOUR
BEVEL = tank.BEVEL
SHARP = tank.SHARP
VARIANTS = ("", "damaged", "turret")
PARTS = tank.PARTS + ["earth", "torn", "old_skirt", "old_scoop", "old_hump", "old_rail"]

TILT = 80.0
C, S = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
STAND = (-0.085, 0.0, -0.40)  # where the middle of the tank's belly ends up
RING = (0.390, 0.0, 0.745)
SPARE = (0.0, 0.0, -2.10)  # the turret for the buildup
SOCKETS = [("main", "turret", RING, *tank.SOCKETS[0][3:])]
COVERS = {"cover_r": 1, "cover_l": -1}
SKIRT, SCOOP, RAIL = 22, 34, 32  # L lighter than on the vehicle, before the light of the game
REST = 0.006  # how deep the covers lie below the skin at the end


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


def burst(at, normal, across, size, depth, seed, count=11):
    """Cutter for broken(): a star with uneven rays, from just outside a face to `depth` below it."""
    import numpy as np

    n = np.array(normal, float) / np.linalg.norm(normal)
    e1 = np.array(across, float) - n * np.dot(across, n)
    e1 /= np.linalg.norm(e1)
    e2, rng = np.cross(n, e1), np.random.default_rng(seed)
    rays = [(math.tau * (i + rng.uniform(-0.3, 0.3)) / count, rng.uniform(0.92, 1.18) if i % 2 else rng.uniform(0.50, 0.78)) for i in range(count)]
    return [[tuple(np.array(at) + (e1 * math.cos(a) * size[0] + e2 * math.sin(a) * size[1]) * r * k + n * h) for a, r in rays] for h, k in ((-depth, 0.80), (0.04, 1.03))]


def broken(b, parts, cutters, where=lambda c: True):
    """Really breaks pieces off: cuts the closed bodies of the named parts (whose faces lie `where`) with the cutters, lofts that grow outwards or
    upwards. The new faces are "torn". Comes after all at()."""
    import bmesh
    import bpy

    bones = b._bone is not None
    b.bm.normal_update()
    ids, layer, bone = {b.ids[n] for n in parts.split()}, b.part, b._bone
    chosen = [f for f in b.bm.faces if f[layer] in ids and where(f.calc_center_median())]
    owner = chosen[0][bone] if bones else 0

    def add(name, bm):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        return ob

    body = bmesh.new()
    layers = {n: body.faces.layers.int.new(n) for n in (("part", "bone") if bones else ("part",))}
    twin = {v: body.verts.new(v.co) for v in dict.fromkeys(v for f in chosen for v in f.verts)}
    for f in chosen:
        g = body.faces.new([twin[v] for v in f.verts])
        g[layers["part"]] = f[layer]
        if bones:
            g[layers["bone"]] = f[bone]
        g.smooth = True
    ob = add("whole", body)
    knives = []
    for rings in cutters:
        bm = bmesh.new()
        n = {k: bm.faces.layers.int.new(k) for k in layers}
        rows = [[bm.verts.new(p) for p in ring] for ring in rings]
        faces = [bm.faces.new((lo[i], lo[(i + 1) % len(lo)], hi[(i + 1) % len(lo)], hi[i])) for lo, hi in zip(rows, rows[1:]) for i in range(len(lo))]
        faces += [bm.faces.new(rows[0][::-1]), bm.faces.new(rows[-1])]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        bmesh.ops.triangulate(bm, faces=faces)
        for f in bm.faces:
            f[n["part"]], f.smooth = b.ids["torn"], True
            if bones:
                f[n["bone"]] = owner
        knives.append(add("knife", bm))
        mod = ob.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object, mod.use_self = "DIFFERENCE", "EXACT", knives[-1], True
    cut = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bmesh.ops.delete(b.bm, geom=chosen, context="FACES")
    for f in b.bm.faces:
        f.tag = True  # new faces take the places of deleted ones, so counting does not find them
    b.bm.from_mesh(cut)
    object.__setattr__(b, "part", b.bm.faces.layers.int["part"])
    if bones:
        object.__setattr__(b, "_bone", b.bm.faces.layers.int["bone"])
    b.bm.normal_update()
    fresh = {f for f in b.bm.faces if not f.tag}
    torn = b.ids["torn"]
    assert any(f[b.part] == torn for f in fresh)
    for e in {e for f in fresh for e in f.edges}:
        near = e.link_faces
        e.seam = len(near) != 2 or near[0][b.part] != near[1][b.part] or near[0].normal.angle(near[1].normal, 0) > (1.2 if near[0][b.part] == torn else 0.7)
    for o in (ob, *knives):
        bpy.data.objects.remove(o)


def covers(b, start):
    """Thin copies of the faces that are painted differently on the vehicle, REST below the skin; start: number of the first face of the hull."""
    from mathutils import Vector

    b.bm.normal_update()
    b.bm.faces.ensure_lookup_table()
    names = {i: n for n, i in b.ids.items()}
    hull = [(f, names[f[b.part]], f.calc_center_median(), f.normal.copy()) for f in b.bm.faces[start:]]
    for bone, side in COVERS.items():
        b.bone = bone
        down = Vector((side, 0, 1)).normalized() * REST
        for f, part, c, n in hull:
            if c.x * side > 0 and (part == "scoop" and n.dot(down) > 0.1 * REST or part == "skirt" and side > 0 and n.x > 0.6) or part == "rail" and side > 0 and n.z > 0.5:
                b.face([b.bm.verts.new(v.co - down) for v in f.verts], "old_" + part)
        if side > 0:
            # Around the sign on the slope of the hump: from (lower x, z, upper x, z) at both ends.
            ends = {-0.865: (0.310, 0.7644, 0.1776, 0.9128), -0.700: (0.318, 0.762, 0.184, 0.916)}
            low, high = ([Vector((x0 + (x1 - x0) * k, y, z0 + (z1 - z0) * k)) - down for y, (x0, z0, x1, z1) in ends.items()] for k in (0.06, 0.95))
            b.face([b.bm.verts.new(p) for p in (low[0], low[1], high[1], high[0])], "old_hump")


def tipped(b, damaged):
    """The tank on its nose. Comes last, because it drops the faces that nobody can see, see tank.thin()."""
    b.bm.verts.ensure_lookup_table()
    others = list(b.bm.verts)
    for v in others:
        v.co.z -= 50  # out of the way of thin(), which looks at the tank alone
    b.bone = "hull"
    with b.at(loc=STAND, rot=(-TILT, 0, -90)):
        start = len(b.bm.faces)
        tank.hull(b)
        if not damaged:
            covers(b, start)
    if damaged:
        def place(p):
            y, z = p[1], p[2]
            x, h = turned(y, z, TILT)
            return x + STAND[0], -p[0], h + STAND[2]

        # The corner that stands up on the left is gone, and shells have struck the skirt and the hump.
        jag = [(0.415, -1.06), (0.425, -0.930), (0.500, -0.905), (0.492, -0.815), (0.580, -0.795), (0.572, -0.690), (0.645, -0.672), (0.760, -0.560)]
        rows = []
        for i, z in enumerate((-0.05, 0.16, 0.36, 0.52, 0.80)):
            rows.append([(x + 0.016 * math.sin(2.3 * i + 1.7 * k), y + 0.022 * math.sin(3.1 * i + 2.9 * k), z) for k, (x, y) in enumerate(jag)] + [(0.90, -0.56, z), (0.90, -1.12, z), (0.415, -1.12, z)])
        cutters = [rows, burst((0.648, -0.500, 0.235), (0.99, 0, -0.14), (0, 1, 0), (0.115, 0.090), 0.10, 8), burst((0.252, -0.545, 0.818), (0.76, 0, 0.65), (0, 1, 0), (0.150, 0.082), 0.16, 5)]
        broken(b, "skirt band sponson scoop track hump", [[[place(p) for p in ring] for ring in knife] for knife in cutters], lambda c: c.y < 0.001 and c.z > -20)
    tank.thin(b, keep=("collar", "rim", "rim_front", "rim_hump", "turret", *COVERS), spare=lambda bone, part, n: n.z < -0.5)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts:
        if v.co.z < -20:
            v.co.z += 50


def clod(b, x, y, out, long, wide, high, seed):
    """Broken piece of the ground's crust, lifted where it leans against the hull. out: degrees, away from the hull."""
    import numpy as np

    k = np.random.default_rng(seed).uniform(0.85, 1.15, 12)
    with b.at(loc=(x, y, 0), rot=(0, 0, out - 90)):
        b.prism([(-long / 2, -0.03, -0.04), (long / 2, -0.03, -0.04), (long * 0.46 * k[0], wide * 0.6 * k[1], -0.02), (long * 0.10 * k[2], wide * k[3], -0.02), (-long * 0.40 * k[4], wide * 0.75 * k[5], -0.02)],
                [(-long * 0.42 * k[6], -0.02, high * k[7]), (long * 0.40 * k[8], -0.02, high * 0.80 * k[9]), (long * 0.33, wide * 0.36, high * 0.62 * k[10]), (long * 0.04, wide * 0.50, high * 0.50),
                 (-long * 0.30, wide * 0.40, high * 0.72 * k[11])], "earth")


def dug_in(b, damaged):
    # Low collar that levels the turret.
    b.bone = "collar"
    b.lathe((RING[0], RING[1], 0), [(0.200, 0.640, "ring"), (0.226, 0.690, "ring"), (0.226, 0.722, "ring"), (0.205, 0.738, "ring"), (0.0, 0.738, "ring")], 16)
    # The crust of the ground, broken and pushed up a little where the hull went in. It does not go all round.
    for bone, pieces in RIM.items():
        b.bone = bone
        for i, piece in enumerate(pieces):
            clod(b, *piece, seed=len(bone) * 10 + i)
    if damaged:
        for x, y, z, yaw, lx, ly, part in ((0.93, -0.46, 0.030, 25, 0.24, 0.10, "fender"), (0.60, -0.92, 0.030, 70, 0.19, 0.13, "skirt"), (0.02, -0.93, 0.026, -15, 0.13, 0.09, "sponson")):
            with b.at(loc=(x, y, z), rot=(8, 10, yaw)):
                b.slab([(-lx / 2, -ly / 2), (lx * 0.10, -ly * 0.30), (lx * 0.35, -ly / 2), (lx / 2, 0), (lx * 0.2, ly / 2), (-lx * 0.10, ly * 0.22), (-lx * 0.4, ly * 0.45)], "z", -0.016, 0.016, part)
    else:
        b.bone = "turret"
        with b.at(loc=SPARE):
            tank.turret(b)
    tipped(b, damaged)


# (x, y, direction, length, width, height) of the clods, by when they come up.
RIM = {"rim": [(-0.09, -0.665, -97, 0.12, 0.08, 0.035), (0.10, -0.668, -87, 0.30, 0.13, 0.060), (0.30, -0.665, -96, 0.13, 0.09, 0.075), (0.40, -0.655, -62, 0.10, 0.12, 0.040), (0.05, 0.665, 92, 0.24, 0.12, 0.060), (0.30, 0.665, 84, 0.18, 0.10, 0.050)],
       "rim_front": [(0.440, -0.560, -12, 0.23, 0.13, 0.070), (0.455, -0.385, 14, 0.12, 0.09, 0.040), (0.455, 0.430, -6, 0.17, 0.12, 0.060), (0.445, 0.605, 22, 0.17, 0.13, 0.070)],
       "rim_hump": [(0.600, -0.315, -78, 0.18, 0.08, 0.040), (0.715, -0.170, -9, 0.27, 0.12, 0.070), (0.725, 0.015, 9, 0.11, 0.09, 0.045), (0.715, 0.180, 4, 0.24, 0.14, 0.062)]}


def shape(b, variant):
    if variant == "turret":
        tank.turret(b)
    else:
        dug_in(b, variant == "damaged")


def buildup():
    from buildup_poses import Bone, mix, ramp, rise
    from mathutils import Euler, Matrix, Vector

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
    way = [(0.0, *tank.RING[1:]), (0.18, 0.16, 0.79), (0.30, -0.05, 0.87), (0.66, -0.66, 0.97), (0.84, -0.98, 0.90), (1.0, *end)]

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
        return (0, 0, -0.14 * (1 - s)), 0, (s, s, 1)

    def veil(side):
        """Covers: 4 mm above the skin at first; then they sink into the hull, the back end first, so that a line runs from the back to the nose."""
        out = Vector((side, 0, 1)).normalized()
        nose, long = Vector((0, 0.95, 0)), 1.95
        still = Matrix.Translation(STAND) @ Euler([math.radians(a) for a in (-TILT, 0, -90)]).to_matrix().to_4x4()

        def pose(f):
            # The line runs evenly over the hull, in about half a second for the lighter parts: at once it would be a flash.
            # Steep enough that a millimetre lost by the simplified clip in the game does not move it far.
            line = 1.02 - 0.57 * ramp(f, 2, 11)
            front = mix(0.004, 0.010, ramp(f, 1, 3))
            back = mix(front, front * (1 - 1 / line), ramp(f, 1, 2))
            front, back = (mix(v, -REST, ramp(f, 11, 14)) for v in (front, back))
            move, angle, _ = hull(f)
            carried = Matrix.Translation(Vector(STAND) + Vector(move)) @ Matrix.Rotation(angle, 4, "Y") @ Matrix.Translation(-Vector(STAND))
            lifted = Matrix.Translation(out * (front + REST)) @ Matrix.Translation(nose) @ Matrix.Rotation((back - front) / long, 4, out.cross(Vector((0, 1, 0)))) @ Matrix.Translation(-nose)
            m = carried @ still @ lifted @ still.inverted()
            axis, angle = m.to_quaternion().to_axis_angle()
            bones[name].axis = Vector(axis)
            return tuple(m @ Vector(STAND) - Vector(STAND)), angle, (1, 1, 1)

        name = next(n for n, k in COVERS.items() if k == side)
        return Bone(STAND, pose)

    def rim(start, end, way=0.0):
        """Clods: come up while the hull goes in, at the nose first, and stay at the place where the hull goes into the ground."""
        def pose(f):
            k = ramp(f, start, end, "smooth")
            return (way * (1 - ramp(f, 7, 10, "smooth")), 0, -0.13 * (1 - k)), 0, (1, 1, mix(0.4, 1, k))

        return Bone((0, 0, 0), pose)

    bones = {"hull": Bone(STAND, hull), "turret": Bone(SPARE, spare), "collar": Bone((RING[0], 0, 0.66), collar),
             "rim": rim(6, 11), "rim_front": rim(3, 5.5, 0.52), "rim_hump": rim(3.5, 6, 0.32)}
    bones.update({name: veil(side) for name, side in COVERS.items()})
    return 20, bones


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    world, normal = t.p.copy(), t.n.copy()
    x, y, z = world.T
    if variant == "turret":
        tank.paint_turret(t, np.ones(len(x), bool))
        return
    m.edge_distance(t)  # in the true places, before they change
    spare = z < -1.55
    collar = t["ring"] & (np.hypot(x - RING[0], y) < 0.24) & (z > 0.62)
    loose = t["earth torn"] | collar
    debris = t["fender skirt sponson"] & ~spare & (z < 0.09) & (z > 0.0) & ((x > 0.50) | (y < -0.74))
    hull = ~(spare | loose | debris)
    # What is underground now is seen while the tank digs in; the covers lie in the hull and got no light at all.
    t.ao[hull] = np.where(z[hull] < 0.10, np.maximum(t.ao[hull], 0.75), t.ao[hull])
    t.ao[spare] = np.maximum(t.ao[spare], 0.80)
    old = t["old_skirt old_scoop old_hump old_rail"]
    t.ao[old], t.bend[old], t.edge[old] = 0.80, 0, 0
    # Back to the axes of the tank, so that every patch is where it was on the vehicle.
    px, pz = x - STAND[0], z - STAND[2]
    t.p[hull] = np.stack([-y, px * C - pz * S, px * S + pz * C], 1)[hull]
    t.n[hull] = np.stack([-normal[:, 1], normal[:, 0] * C - normal[:, 2] * S, normal[:, 0] * S + normal[:, 2] * C], 1)[hull]
    t.p[old] += (np.stack([np.sign(t.p[:, 0]), 0 * x, 1 + 0 * x], 1) * REST * math.sqrt(0.5))[old].astype(np.float32)
    ids = t.part.copy()
    for part in ("skirt", "scoop", "hump", "rail"):
        t.part[t["old_" + part]] = t.ids[part]
    # finish() looks for creases near every point: whatever is in other axes has to be far away meanwhile.
    t.p[loose | debris] += 100
    tank.paint_hull(t, hull, upright=~old)
    # Lighter than the vehicle, like the sprite: skirts, scoops and the strip on the hump. The covers hide it at first.
    s = hull & ~old & t["skirt"] & (np.abs(t.n[:, 0]) > 0.6)
    m.darken(t, s, -SKIRT)
    s = hull & ~old & t["scoop"]
    m.darken(t, s, -SCOOP)
    s = hull & ~old & t["rail"] & (t.n[:, 2] > 0.5)  # its bevels have no cover
    m.darken(t, s, -RAIL)
    t.part[:] = ids
    t.p[hull] += 100
    t.p[spare] -= np.array(SPARE, np.float32)
    tank.paint_turret(t, spare)
    t.p[:], t.n[:] = world, normal
    tank.skin(t, collar, "machinery", -4, 6)
    m.finish(t, collar, 0.4)
    s = collar & (z > 0.735)
    ring = [(0.196 * math.cos(math.radians(a)), 0.196 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
    tank.bolts(t, s, x[s] - RING[0], y[s], ring, 0.009)
    tank.skin(t, debris & t["skirt sponson"], "nod_main", -8, 1, rust=0.5)
    tank.enamel(t, debris & t["fender"], 4, 4, chips=1.6)
    # The crust of the ground: ochre brown on top, dark and damp where it is broken.
    s = t["earth"]
    p = world[s]
    top = step(0.35, 0.75, normal[s, 2])
    soil = mix(rgb(62, 46, 28), rgb(112, 88, 48), noise(p, 9, 5, 71))
    soil = mix(rgb(44, 32, 21) * (0.7 + 0.6 * noise(p, 21, 4, 70))[:, None], soil, 0.25 + 0.75 * top)
    soil *= (0.62 + 0.70 * noise(p, 30, 4, 72))[:, None]
    t.col[s] = mix(soil, rgb(128, 116, 92), 0.55 * step(0.64, 0.70, noise(p, 24, 2, 73)))
    t.rough[s] = 0.95
    t.h[s] += 0.022 * noise(p, 16, 4, 74)
    t.ao[s] = np.maximum(t.ao[s], 0.55)
    if variant != "damaged":
        return
    from scipy.spatial import cKDTree

    torn = t["torn"]
    s = hull & ~t["track belly"] & (z > -0.15)
    d = np.full(len(x), 0.5, np.float32)
    d[s] = np.minimum(cKDTree(world[torn][::3]).query(world[s], distance_upper_bound=0.5, workers=8)[0], 0.5)
    m.wounds(t, s, d[s] * 1.6 + 0.06)
    mask = 0.8 * fractures(world * 2.2) * s * step(0.17, 0.03, d) * step(0.47, 0.58, noise(world, 5.0, 2, 77))
    m.cracks(t, slice(None), mask)
    torn_metal(t, torn, world, s)
    dead = t["tail"] & (y < 0)
    t.glow[dead] = 0
    t.col[dead] *= 0.35


def torn_metal(t, torn, world, skin):
    """Broken edges: dull steel as thick as the plate, ragged; behind it burnt and dark."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    p = world[torn]
    d = np.minimum(cKDTree(world[skin][::2]).query(p, distance_upper_bound=0.2, workers=8)[0], 0.2)
    # Never a line all along the break: in places wide and bright, in others burnt like the rest.
    wide = 0.004 + 0.030 * step(0.42, 0.70, noise(p, 7.5, 3, 78))
    rim = step(1.0, 0.75, (d + 0.012 * (noise(p, 38, 3, 81) - 0.5)) / wide) * step(0.40, 0.50, noise(p, 7.5, 3, 78))
    burnt = rgb(44, 38, 34) * (0.25 + 1.1 * noise(p, 22, 4, 76))[:, None]
    burnt = mix(burnt, rgb(92, 62, 40), 0.6 * step(0.56, 0.68, noise(p, 12, 4, 82)))
    burnt = mix(burnt, rgb(104, 102, 100), 0.7 * step(0.62, 0.70, noise(p, (9, 26, 9), 3, 83)))
    t.col[torn] = mix(burnt, rgb(98, 94, 88) * (0.55 + 0.8 * noise(p, 30, 3, 80))[:, None], rim)
    t.rough[torn], t.metal[torn], t.team[torn] = 0.9 - 0.4 * rim, 0, 0
    t.ao[torn] = np.maximum(t.ao[torn], 0.6 * rim)
