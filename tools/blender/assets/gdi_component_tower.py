"""GDI Component Tower (GACTWR), 1x1 cell: four stout legs around a dark core, and the ring that carries a weapon.

After the original sprite: grey blocks on the ends of the legs, curved ribs along the recess with its blinking lamp, the
owner's colour on the rim. The weapon modules import RING, module() and the paints from here."""
import contextlib
import math

from buildup_poses import Bone, mix, ramp

NAME = "gdi_component_tower"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_component_tower_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
VARIANTS = ("", "damaged")
PARTS = ["gold", "sand", "rib", "cap", "core", "slab", "collar", "team", "lid", "steel", "lamp", "torn", "rubble"]
# Height of the lid a weapon stands on. Rim of the tower: from 0.53 to 0.62 m around the middle, 2 cm higher than the lid.
RING, LID, RIM = 1.28, 0.53, 0.62
# The end of a leg has the section of gdi_wall's posts (gdi_wall.CONTACT_*), so that a wall goes on without a step: half the
# width of the grey block and its height, half the width of the leg below it.
BLOCK, BLOCK_TOP, SHIN = 0.26, 0.93, 0.235
HOLE = 0.085  # radius of the sockets in the lid
CHASE = {"seconds": 1.6, "steps": 6, "warm": (0.8, 0.8, 0.8), "pale": (0.85, 0.85, 0.9), "flare": (0.6, 0.6, 0.7), "deep": (0.4, 0.4, 0.5)}

# Side view of a leg that points along +X, as (x, z): the inner edge is a curve from the toe up to the ring.
CURVE = [(0.93, 0.05), (0.82, 0.22), (0.69, 0.46), (0.59, 0.70), (0.52, 0.94), (0.49, 1.13)]
RIBS = [0.225, 0.225, 0.22, 0.205, 0.195, 0.185]  # half the clear width between the two ribs of a leg, along CURVE
LEGS = {"x": 0, "y": 90, "-x": 180, "-y": -90}


@contextlib.contextmanager
def solid(b):
    """Turns the faces built inside outwards; for closed bodies whose winding would be a nuisance to work out."""
    import bmesh

    count = len(b.bm.faces)
    yield
    b.bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[count:])


def prune(b, keep=()):
    """Removes the faces that cannot be seen from any side above the ground. keep: parts or bones to leave alone."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    bm = b.bm
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    names = {i: n for n, i in b.ids.items()}
    ways = [Vector((0, 0, 1))]
    for up in (8, 32, 60):
        for i in range(12):
            a, e = math.tau * (i + 0.5) / 12, math.radians(up)
            ways.append(Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))))
    spots = {}
    for tri in bm.calc_loop_triangles():
        p, q, r = (loop.vert.co for loop in tri)
        size = max((p - q).length, (q - r).length, (r - p).length)
        n = min(7, max(2, int(size / 0.09)))
        spots.setdefault(tri[0].face, []).extend(
            p * ((i + 0.3) / (n + 0.6)) + q * ((j + 0.3) / (n + 0.6)) + r * (1 - (i + j + 0.6) / (n + 0.6)) for i in range(n + 1) for j in range(n + 1 - i))
    gone = []
    for f, points in spots.items():
        if names[f[b.part]] in keep or (b.bones and b.bones[f[b._bone]] in keep):
            continue
        views = [w for w in ways if w.dot(f.normal) > 0.03]
        if not any(tree.ray_cast(p + f.normal * 0.002, w)[0] is None for p in points for w in views):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")


def arc(b, line, start, end, segs, part, caps=True):
    """Part of a ring around the Z axis; line is its closed outline of (radius, z)."""
    with solid(b):
        _arc(b, line, start, end, segs, part, caps)


def _arc(b, line, start, end, segs, part, caps):
    rows = []
    for i in range(segs + 1):
        a = math.radians(start + (end - start) * i / segs)
        rows.append([b.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in line])
    n = len(line)
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.face((lo[i], hi[i], hi[j], lo[j]), part)
    for row in rows[:: len(rows) - 1]:
        for i in range(n):
            b._seam(row[i], row[(i + 1) % n])
    for lo, hi in zip(rows, rows[1:]):
        for i in (0, n - 1):
            b._seam(lo[i], hi[i])
    if caps:
        b.face(rows[0], part)
        b.face(rows[-1][::-1], part)


def plate(b, outline, half, part, cut=0.05, inset=0.05):
    """Thick plate in the XZ plane; its outer end (the largest x) has bevelled corners."""
    far = max(x for x, _ in outline)

    def ring(y, back):
        return [(min(x, far - back), y, z) for x, z in outline]

    with solid(b):
        b.loft([ring(-half, inset), ring(-half + cut, 0), ring(half - cut, 0), ring(half, inset)], part)


def rib(b, points, half_inner, side, part="rib", wide=0.085, thick=0.075):
    """Curved strip along the inner edge of a leg."""
    rings = rib_rings(points, half_inner, side, wide, thick)
    with solid(b):
        b.loft(rings, part)


def rib_rings(points, half_inner, side, wide=0.085, thick=0.075):
    rings = []
    for i, (x, z) in enumerate(points):
        before, after = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d = math.hypot(after[0] - before[0], after[1] - before[1])
        tx, tz = (after[0] - before[0]) / d, (after[1] - before[1]) / d
        nx, nz = -tz, tx  # towards the middle of the tower
        y0 = side * half_inner[i]
        y1 = y0 + side * wide
        rings.append([(x - nx * 0.03, y0, z - nz * 0.03), (x - nx * 0.03, y1, z - nz * 0.03),
                (x + nx * thick, y1, z + nz * thick), (x + nx * thick, y0, z + nz * thick)])
    return rings


# The broken leg above its foot, as (x, z): what is left of the wall on either side, and of the front as (y, z).
WALLS = {-1: [(0.655, 0.55), (0.93, 0.55), (0.925, 0.572), (0.905, 0.60), (0.885, 0.70), (0.80, 0.735), (0.775, 0.71), (0.745, 0.905), (0.67, 0.93), (0.655, 0.995),
              (0.625, 0.985), (0.575, 1.105), (0.49, 1.13), (0.52, 0.94), (0.59, 0.70)],
         1: [(0.655, 0.55), (0.93, 0.55), (0.93, 0.775), (0.895, 0.79), (0.87, 0.67), (0.785, 0.625), (0.765, 0.655), (0.69, 0.66), (0.675, 0.80),
             (0.645, 0.815), (0.625, 0.93), (0.545, 0.955), (0.535, 1.06), (0.505, 1.045), (0.52, 0.94), (0.59, 0.70)]}
FRONT = [(-0.17, 0.55), (0.17, 0.55), (0.17, 0.715), (0.135, 0.735), (0.11, 0.62), (0.015, 0.595), (-0.01, 0.64), (-0.06, 0.63), (-0.085, 0.57), (-0.17, 0.60)]


def stump(b):
    """The broken leg: a hollow shell of concrete, torn open at the top, rubble and bent rods in it, a rough dark ground far behind."""
    import random

    rng = random.Random(5)
    with solid(b):
        for side, line in WALLS.items():
            # The inner rim lies deeper than the outer one, here more, there less: an edge without an even band.
            inner = [(x - rng.uniform(0.0, 0.05) * (z > 0.57), max(0.55, z - rng.uniform(0.0, 0.07) * (z > 0.57))) for x, z in line]
            b.loft([[(x, side * 0.160, z) for x, z in inner], [(x, side * 0.215, z) for x, z in line]], "torn", "gold")
    with solid(b):  # its front stands a little behind the ends of the walls and reaches into them
        inner = [(y, max(0.55, z - rng.uniform(0.0, 0.05) * (z > 0.57))) for y, z in FRONT]
        b.loft([[(0.860, y, z) for y, z in inner], [(0.915, y, z) for y, z in FRONT]], "torn", "gold")
    with solid(b):  # what fell inside, a slope of broken stone
        b.loft([[(x, y, z) for x, z in line] for y, line in (
            (-0.165, [(0.55, 0.54), (0.89, 0.54), (0.87, 0.60), (0.78, 0.575), (0.70, 0.68), (0.53, 0.72)]),
            (-0.05, [(0.55, 0.54), (0.89, 0.54), (0.85, 0.565), (0.77, 0.64), (0.69, 0.62), (0.52, 0.80)]),
            (0.06, [(0.55, 0.54), (0.89, 0.54), (0.88, 0.585), (0.80, 0.56), (0.72, 0.66), (0.53, 0.70)]),
            (0.165, [(0.55, 0.54), (0.89, 0.54), (0.86, 0.62), (0.79, 0.60), (0.69, 0.59), (0.52, 0.76)]))], "rubble")
    rows = [[b.bm.verts.new((x + (rng.uniform(-0.045, 0.045) if abs(y) < 0.2 else 0), y, z)) for y in (-0.215, -0.13, -0.045, 0.05, 0.13, 0.215)]
            for x, z in ((0.60, 0.56), (0.565, 0.71), (0.535, 0.86), (0.505, 1.0), (0.485, 1.12))]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(5):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), "rubble")
    for line in ([(0.80, -0.11, 0.56), (0.80, -0.10, 0.74), (0.86, -0.07, 0.86)], [(0.76, 0.07, 0.58), (0.77, 0.08, 0.76), (0.72, 0.12, 0.88)],
                 [(0.50, 0.0, 1.10), (0.64, 0.02, 1.03), (0.71, 0.05, 0.92)]):
        b.tube(line, 0.017, 6, "steel", cap=True)


# The second wound: a hole in the top of the leg to the right, its middle and its half size along and across the leg.
HOLE_AT, HOLE_SIZE = (0.725, -0.02), (0.100, 0.130)


def torn_top(b, first):
    """Opens the top of a whole leg: the flat of its roof becomes a fine net with a ragged hole, a dark hollow lies below."""
    import random

    import bmesh
    from mathutils import Vector

    b.bm.faces.ensure_lookup_table()
    roof = [f for f in b.bm.faces[first:] if len(f.verts) == 4 and max(abs(v.co.y) for v in f.verts) < 0.18 and all(v.co.z > 0.88 for v in f.verts) and f.normal.z > 0.3]
    assert len(roof) == 2, len(roof)
    bmesh.ops.delete(b.bm, geom=roof, context="FACES_ONLY")
    rng = random.Random(8)
    angle = [math.tau * (i + rng.uniform(-0.25, 0.25)) / 13 for i in range(13)]
    size = [rng.uniform(0.74, 1.18) for _ in angle]

    def height(x):
        return 0.89 + (0.93 - x) * 0.20 / 0.21 if x > 0.72 else 1.09 + (0.72 - x) * 0.04 / 0.23

    def ring(k, deep):
        return [Vector((HOLE_AT[0] + k * r * HOLE_SIZE[0] * math.cos(a), HOLE_AT[1] + k * r * HOLE_SIZE[1] * math.sin(a), 0)) for a, r in zip(angle, size)], deep

    def put(points, deep):
        return [b.bm.verts.new((p.x, p.y, height(p.x) - deep * (1 if deep < 0.03 else rng.uniform(0.7, 1.2)))) for p in points]

    # The roof round the hole: the outline of the flat, with the fold between its two planes, and the hole's own fold.
    outline = [Vector(p) for p in ((0.93, -0.175, 0), (0.93, 0.175, 0), (0.72, 0.175, 0), (0.49, 0.175, 0), (0.49, -0.175, 0), (0.72, -0.175, 0))]
    edge, _ = ring(1.0, 0)
    whole = []  # the hole with points on the fold
    for p, q in zip(edge, edge[1:] + edge[:1]):
        whole.append(p)
        if (p.x - 0.72) * (q.x - 0.72) < 0:
            whole.append(p.lerp(q, (0.72 - p.x) / (q.x - p.x)))
    rim = put(whole, 0)
    border = put(outline, 0)
    for front in (True, False):
        keep = [v for v in rim if (v.co.x > 0.7199 if front else v.co.x < 0.7201)]
        a = [v for v in border if (v.co.x > 0.7199 if front else v.co.x < 0.7201)]
        # One polygon: along the border from fold to fold, then back along the hole.
        s = 1 if front else -1
        a.sort(key=lambda v: math.atan2(s * v.co.y, s * (v.co.x - 0.72) + 1e-4))
        keep.sort(key=lambda v: -math.atan2(s * (v.co.y - HOLE_AT[1]), s * (v.co.x - 0.72) + 1e-4))
        for tri in _cut([v for v in a + keep]):
            b.face(tri, "gold")
    low, deeper = put(whole, 0.035), put([p.lerp(Vector((*HOLE_AT, 0)), 0.12) for p in whole], 0.12)
    n = len(whole)
    for up, down, part in ((rim, low, "torn"), (low, deeper, "rubble")):
        for i in range(n):
            j = (i + 1) % n
            b.face((up[i], up[j], down[j], down[i]), part)
            b._seam(up[i], up[j])
    b.face(deeper, "rubble")


def _cut(verts):
    """Triangles of one flat polygon, seen from above and counter-clockwise."""
    from mathutils.geometry import tessellate_polygon

    out = []
    for i, j, k in tessellate_polygon([[v.co.copy() for v in verts]]):
        p, q, r = verts[i], verts[j], verts[k]
        out.append((p, q, r) if (q.co - p.co).cross(r.co - p.co).z > 0 else (p, r, q))
    return out


def leg(b, name, broken, holed=False):
    b.bone = f"leg {name}"
    turn = LEGS[name]
    with b.at(rot=(0, 0, turn)):
        plate(b, [(0.93, 0.05), (1.0, 0.05), (0.985, 0.56), (0.655, 0.56), (0.69, 0.46), (0.82, 0.22)], SHIN, "sand", 0.05, 0.04)
        if broken:
            stump(b)
        else:
            first = len(b.bm.faces)
            plate(b, [(0.655, 0.55), (0.93, 0.55), (0.93, 0.89), (0.72, 1.09), (0.49, 1.13), (0.52, 0.94), (0.59, 0.70)], 0.215, "gold", 0.04, 0.03)
            if holed:
                torn_top(b, first)
        half = RIBS
        for side in (-1, 1):
            if broken and side > 0:
                rib(b, CURVE[:3], half, side)
                rib(b, CURVE[4:], half[4:], side)
            else:
                rib(b, CURVE, half, side)
        # Dark web behind the ribs. In the buildup it comes up with the core.
        b.bone = "core"
        front, top = (0.52, 0.40) if broken else (0.86, 0.52)  # behind the broken leg out of the way of its hollow
        b.prism([(0.30, -0.17, 0.05), (front, -0.17, 0.05), (front, 0.17, 0.05), (0.30, 0.17, 0.05)],
                [(0.30, -0.17, 1.10), (top, -0.17, 1.10), (top, 0.17, 1.10), (0.30, 0.17, 1.10)], "core")
        if not broken:
            b.bone = f"cap {name}"
            from asset_lib import rect

            h = BLOCK
            b.loft([rect(0.90, 0, 0.62, 0.10, h - 0.02), rect(0.90, 0, 0.65, 0.10, h), rect(0.90, 0, BLOCK_TOP - 0.07, 0.10, h),
                    rect(0.905, 0, BLOCK_TOP, 0.095, h - 0.06)], "cap")


def shape(b, variant):
    from asset_lib import rect

    damaged = variant == "damaged"
    b.bone = "slab"
    b.loft([rect(0, 0, 0.0, 1.0, 1.0, 0.60), rect(0, 0, 0.055, 1.0, 1.0, 0.60), rect(0, 0, 0.085, 0.97, 0.97, 0.59)], "slab", floor=False)
    b.bone = "core"
    b.lathe((0, 0, 0), [(0.47, 0.07, "core"), (0.40, 0.50, "core"), (0.38, 1.08, "core")], 12)
    # Recess towards the player: a sloping dark plate with a duct, the lamp stands at its foot.
    with b.at(rot=(0, 0, -45)):
        b.prism([(0.40, -0.40, 0.08), (0.80, -0.40, 0.08), (0.80, 0.40, 0.08), (0.40, 0.40, 0.08)],
                [(0.30, -0.12, 0.95), (0.40, -0.12, 0.95), (0.40, 0.12, 0.95), (0.30, 0.12, 0.95)], "core")
        b.beam((0.70, 0, 0.34), (0.44, 0, 0.98), 0.13, 0.05, "steel")
        b.prism([(0.62, -0.10, 0.08), (0.80, -0.10, 0.08), (0.80, 0.10, 0.08), (0.62, 0.10, 0.08)],
                [(0.62, -0.075, 0.33), (0.735, -0.075, 0.27), (0.735, 0.075, 0.27), (0.62, 0.075, 0.33)], "steel")
        with b.at(loc=(0.765, 0, 0.185), rot=(0, 72, 0)):
            b.lathe((0, 0, 0), [(0.058, -0.01, "steel"), (0.058, 0.020, "steel"), (0.043, 0.020, "lamp"), (0.0, 0.034, "lamp")], 10)
    for name in LEGS:
        leg(b, name, damaged and name == "-y", damaged and name == "x")
    b.bone = "ring"
    b.lathe((0, 0, 0), [(0.40, 1.06, "collar"), (0.55, 1.10, "collar"), (0.57, 1.15, "collar"), (0.52, 1.16, "collar")], 20)
    b.lathe((0, 0, 0), [(LID + 0.005, RING, "lid"), (0.0, RING, "lid")], 32)
    line = [(LID, 1.13), (RIM - 0.03, 1.13), (RIM, 1.16), (RIM, RING - 0.01), (RIM - 0.025, RING + 0.02), (LID, RING + 0.02)]
    if damaged:
        arc(b, line, -72, 236, 27, "team")
        b.lathe((0, 0, 0), [(LID - 0.03, 1.12, "torn"), (LID + 0.005, RING, "torn")], 32)
        rubble(b)
    else:
        arc(b, line, -135, 225, 32, "team", caps=False)
    prune(b, ("slab",))


def rubble(b):
    """What broke off the leg towards -Y."""
    from asset_lib import rect

    b.bone = "slab"
    with b.at(loc=(-0.38, -0.88, 0.05), rot=(24, 8, 35)):
        b.loft([rect(0, 0, 0, 0.13, 0.10, 0.03), rect(0, 0, 0.15, 0.13, 0.10, 0.03), rect(0, 0, 0.19, 0.10, 0.07, 0.02)], "cap")
    with b.at(loc=(0.50, -0.80, 0.12), rot=(0, 12, -28)):
        b.beam((-0.17, 0, 0), (0.13, 0, 0.0), 0.08, 0.075, "rib")
    for x, y, s, yaw, part in ((-0.60, -0.74, 0.09, 20, "gold"), (0.30, -0.93, 0.07, 65, "gold"), (0.62, -0.62, 0.06, 10, "cap"), (-0.20, -0.95, 0.06, 40, "team")):
        b.box((x, y, 0.07 + s * 0.3), (s, s * 0.8, s * 0.7), part, yaw=yaw, taper=s * 0.16)


def lights(b, damaged):
    a, tilt = math.radians(-45), math.radians(18)
    n = (math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt))
    b.glow((0.80 * math.cos(a), 0.80 * math.sin(a), 0.197), n, 0.30, 0.20, 0)


def claw(lean):
    """A leg comes up through the slab as a splayed claw, stands above the rising lid and closes over the core."""

    def pose(f):
        if f < 4.2:
            return (0, 0, -30.0), 0, (1, 1, 1)
        shut = ramp(f, 6.4, 10.4, "smooth")
        return (0, 0, mix(-1.15, 0, ramp(f, 4.2, 8.0, "smooth"))), math.radians(lean) * (1 - shut), (1, 1, 1)

    return pose


def insides():
    """Inner sides of the legs, sides and upper ends of the ribs, slopes of the webs. The finished tower hides them, so only the buildup has them."""
    from mathutils import Matrix, Vector

    out = []
    for name, turn in LEGS.items():
        spin = Matrix.Rotation(math.radians(turn), 3, "Z")
        for part, half, line in (("sand", SHIN - 0.01, [(0.93, 0.05), (0.82, 0.22), (0.69, 0.46), (0.655, 0.56)]),
                                 ("gold", 0.205, [(0.655, 0.55), (0.59, 0.70), (0.52, 0.94), (0.49, 1.13)])):
            faces = [[(x0, half, z0), (x0, -half, z0), (x1, -half, z1), (x1, half, z1)] for (x0, z0), (x1, z1) in zip(line, line[1:])]
            out.append((f"leg {name}", PARTS.index(part) + 1, [[spin @ Vector(p) for p in face] for face in faces]))
        faces = []
        for side in (-1, 1):
            rings = rib_rings(CURVE, RIBS, side)
            faces += [[lo[0], lo[3], hi[3], hi[0]][::-side] for lo, hi in zip(rings, rings[1:])]
            faces.append(rings[-1][::side])
        out.append((f"leg {name}", PARTS.index("rib") + 1, [[spin @ Vector(p) for p in face] for face in faces]))
        web = [(0.86, -0.17, 0.05), (0.86, 0.17, 0.05), (0.52, 0.17, 1.10), (0.52, -0.17, 1.10)]
        out.append(("core", PARTS.index("core") + 1, [[spin @ Vector(p) for p in web]]))
    return out


def buildup():
    from buildup_poses import disc

    def body(f):
        """The lid lies in the slab like a hatch, then it goes up with the core below it."""
        if f < 3.7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.3, 1, ramp(f, 3.7, 4.7))
        return (0, 0, -1.185 * (1 - ramp(f, 4.9, 9.4, "smooth"))), 0, (s, s, 1)

    table = {"slab": Bone((0, 0, 0), disc(1, 3.9)), "core": Bone((0, 0, 0), body), "ring": Bone((0, 0, 0), body)}
    for name, turn in LEGS.items():
        c, s = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))
        lean = {"x": 32, "-x": -32, "y": -32, "-y": 32}[name]
        for part in ("leg", "cap"):
            table[f"{part} {name}"] = Bone((0.8 * c, 0.8 * s, 0), claw(lean), axis="Y" if c else "X")
    return 11, table, 2.0, insides()


# --- The collar every weapon module puts around the ring, and paints for the whole family.


def module(b, part="collar", clamp="steel"):
    """Body of a weapon module: a slim band around the rim. The weapon itself is the variant "turret"."""
    arc(b, [(RIM + 0.005, 1.17), (RIM + 0.030, 1.17), (RIM + 0.038, 1.18), (RIM + 0.038, 1.235), (RIM + 0.030, 1.245), (RIM + 0.005, 1.245)],
        -135, 225, 32, part, caps=False)
    for a in (-135, -45, 45, 135):
        with b.at(rot=(0, 0, a)):
            b.prism([(RIM + 0.012, -0.055, 1.15), (RIM + 0.062, -0.045, 1.15), (RIM + 0.062, 0.045, 1.15), (RIM + 0.012, 0.055, 1.15)],
                    [(RIM + 0.012, -0.055, 1.265), (RIM + 0.052, -0.045, 1.265), (RIM + 0.052, 0.045, 1.265), (RIM + 0.012, 0.055, 1.265)], clamp, floor=True)


# Every weapon module uses these parts and weapon_paint(), then adds its own marks and calls weapon_seal().
WEAPON_PARTS = ["gold", "sand", "team", "steel", "dark", "gun", "collar", "hole", "red", "torn"]


def weapon_paint(t):
    """Coats of a weapon: worn mustard and sand, steel, burnt barrels. At the scale of a small turret."""
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, step

    if t["gold"].any():
        from gdi_wall import gather

        for part, name, tone, seed, worn in (("gold", "gdi_light", 3, 15, 0.5), ("sand", "gdi_sand", 11, 17, 0.3)):
            m.coat(t, t[part], name, tone - 1, seed)
            clean = t.col[t[part]].copy()
            g.flaked(t, t[part], name, tone, seed, worn)
            gather(t, t[part], clean, 505 + seed)
        m.retint(t, t["gold"], strong=1.08)
        m.retint(t, t["sand"], 3, strong=0.92)
    m.coat(t, t["team"], "team", 4)
    m.coat(t, t["steel"], "steel", -12)
    g.bare_steel(t, t["steel"], 18, streak=0.3, dark=0.5)
    m.coat(t, t["dark"], "machinery", 4)
    m.coat(t, t["gun"], "machinery", 0)
    m.coat(t, t["collar"], "steel_dark", -14)
    s = t["gun dark collar"]
    m.smudge(t, s, "gdi_brown", 0.30 * step(0.46, 0.66, noise(t.p[s], 9, 4, 19)))
    s = t["hole torn"]
    t.col[s], t.rough[s] = 0.45 * m.P["gap"], 0.95


def weapon_seal(t):
    """Wear, dirt and ink over the marks of a weapon; the last step."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, rgb, step

    paint_, bright = t["gold sand"], t["hole red torn"]
    s = t["gold sand team"]
    if s.any():  # the collar has none of them
        from gdi_wall import gather

        g.hull_light(t, s, 0.7, 20)
        clean = t.col[s].copy()
        g.hull_wear(t, s, 21, 0 * t.p[s, 0] + 0.4, 0.55)
        gather(t, s, clean, 507)
        m.smudge(t, paint_, "stain", 0.22 * step(0.52, 0.68, noise(t.p[paint_], 7, 4, 22)))
        m.weathered(t, t["team"], 0.07)
        g.nicks(t, s, 23, 1.3)
        m.rubbed(t, t["gun dark"])
        m.grime(t, s, 0.55)
    t.bend[~bright] *= step(0.56, 0.50, noise(t.p[~bright], 5.0, 3, 24))  # ink only in places
    m.contact(t, ~bright, 0.4)
    m.finish(t, ~bright, 0.4)
    m.darken(t, ~bright, -4)
    m.retint(t, t["steel dark gun collar"], strong=0.7)
    t.metal[~bright] = np.minimum(t.metal[~bright], 0.3)
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(176, 34, 24), rgb(150, 22, 12), 0.35


def cover(t, sel, reach, hole):
    """The steel lid with its four sockets: rolled, rubbed bright in fields, dust along the rim and round the holes."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p = t.p[sel]
    x, y = p[:, 0], p[:, 1]
    m.coat(t, sel, "steel_dark", 0)
    q = np.stack([(0.94 * x + 0.34 * y) * 2.2, (0.94 * y - 0.34 * x) * 6, 0 * x], 1).astype(np.float32)
    field = noise(p, 4.2, 4, 481)
    m.darken(t, sel, 5 * step(0.52, 0.68, noise(q, 1.4, 4, 482)) - 7 * step(0.55, 0.70, noise(q, 1.4, 4, 483)) * step(0.42, 0.58, field) + 6 * step(0.50, 0.40, field))
    d = np.min([np.hypot(x - a, y - c) for a, c in ((reach, 0), (-reach, 0), (0, reach), (0, -reach))], axis=0)
    rag = noise(p, 8, 4, 484) - 0.5
    m.smudge(t, sel, "mud", 0.60 * step(LID - 0.10, LID, np.hypot(x, y) + 0.10 * rag) + 0.35 * step(hole + 0.075, hole + 0.01, d + 0.06 * rag))
    m.smudge(t, sel, "stain", 0.22 * step(0.52, 0.66, noise(p, 5, 4, 485)))
    m.retint(t, sel, to=(268, 5.0), w=0.80)
    m.darken(t, sel, -7 * step(hole + 0.020, hole + 0.012, d))
    pit = step(hole + 0.002, hole - 0.004, d)
    t.col[sel] = mix(t.col[sel], 0.3 * m.P["gap"], pit)
    t.rough[sel] = np.maximum(t.rough[sel], pit)
    t.metal[sel] = np.minimum(t.metal[sel], 0.3) * (1 - pit)
    t.ao[sel] = np.maximum(t.ao[sel], 0.9) * (1 - 0.95 * pit)  # the lid lies bare without a weapon
    t.h[sel] -= 0.012 * step(hole + 0.006, hole - 0.012, d)


def paint(t, variant):
    """The materials of gdi_wall, so that a tower does not stand out in a run."""
    import gdi_wall as wall
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import line, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    # Along the leg (0 at the middle of the tower) and across it.
    along, across = np.maximum(np.abs(x), np.abs(y)), np.minimum(np.abs(x), np.abs(y))
    # The slab lies bare during the buildup.
    g.quiet(t, t["slab"])
    wall.ochre(t, t["gold"], 0, 1)
    wall.ochre(t, t["sand"], 3, 6, 0.6)
    m.retint(t, t["sand"], strong=0.80)
    m.coat(t, t["rib"], "gdi_sand", 17)
    m.retint(t, t["rib"], strong=0.85)
    s = t["rib"]
    clean = t.col[s].copy()
    g.pitted(t, s, 491, 0.30)
    wall.gather(t, s, clean, 501)
    m.smudge(t, s, "mud", 0.45 * step(0.34, 0.04, z[s] + 0.24 * (noise(p[s], 6, 4, 492) - 0.5)))
    g.nicks(t, s, 493, 1.2)
    wall.stone(t, t["slab"], 30, -4, 0)
    s = t["slab"]
    m.smudge(t, s, "stain", 0.50 * step(0.40, 0.64, noise(p[s], 3.4, 4, 498)))
    m.smudge(t, s, "mud", 0.40 * step(0.50, 0.68, noise(p[s], 6.0, 4, 499)))
    wall.trim(t, t["cap"], 1)
    wall.broken_edges(t, t["cap"], 5, 0.6)
    m.coat(t, t["core"], "machinery", 5)
    m.smudge(t, t["core"], "gdi_shade", 0.22 * step(0.44, 0.66, noise(p[t["core"]], 5, 4, 494)))
    m.coat(t, t["steel"], "steel_dark", -16)
    m.coat(t, t["collar"], "machinery", 6)
    m.coat(t, t["team"], "team", -4)
    # A framed plate on the end of each leg, seen where no wall follows; a groove down the grey blocks.
    s = t["sand"] & (along > 0.93) & (np.maximum(np.abs(n[:, 0]), np.abs(n[:, 1])) > 0.9)
    frame = np.maximum(across[s] / 0.145, np.abs(z[s] - 0.30) / 0.17)
    g.grooves(t, s, step(0.88, 0.93, frame) * step(1.05, 1.0, frame), 0.45)
    g.grooves(t, s, line(z[s] - 0.30, 0.068, 0.026) * (frame < 0.78), 0.62, 0.006)
    s = t["steel"] & (z > 0.33)
    g.grooves(t, s, line(z[s], 0.065, 0.022), 0.6)
    s = t["collar"] & (z < 1.12)
    g.grooves(t, s, line(np.degrees(np.arctan2(y[s], x[s])), 15, 4.0), 0.5)
    s = t["team"]
    g.hull_wear(t, s, 495, 0 * z[s] + 0.4, 0.5)
    m.weathered(t, s, 0.07)
    m.flakes(t, s, "used", None, 0.4, 0.35)
    g.nicks(t, s, 496, 1.2)
    m.darken(t, t["slab"], 2)  # it gets no shade and no ink from what stands on it: it lies bare during the buildup
    # Ends of the legs, seen where no wall follows. The tower never turns, so what faces the shaded side may be lighter.
    out = np.where(np.abs(x) > np.abs(y), n[:, 0] * np.sign(x), n[:, 1] * np.sign(y)) > 0.6
    foot = t["sand"] & (along > 0.60)
    t.ao[foot] = np.maximum(t.ao[foot], 0.85)
    s = t["gold sand rib cap core steel collar team"]
    wall.calm(t, s)
    t.bend[foot | t["cap"]] *= 0.5
    m.contact(t, s, 0.4)
    m.finish(t, s, 0.5)
    shade = np.clip(n[:, 0], 0, 1)
    m.darken(t, foot, -(11 + 6 * shade)[foot])
    s = t["cap"]
    m.darken(t, s, -np.where(out, 5 + 13 * shade, 3 + 7 * shade)[s])
    s = t["gold sand rib cap core steel collar team slab"]
    t.rough[t["team"]] = np.maximum(t.rough[t["team"]], 0.62)
    m.darken(t, t["team"], -10)  # the ring is the clearest yellow of the sprite
    m.retint(t, t["core steel collar"], to=(262, 2.5))
    t.metal[s] = np.minimum(t.metal[s], 0.3)
    cover(t, t["lid"], 0.28, HOLE)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(214, 216, 220), rgb(120, 122, 128), 0.25
    s = t["torn"]
    if variant == "damaged":
        wall.broken_stone(t, s)
        # Breaks: burnt and dirty, the pale stone shows in few places.
        fresh = step(0.60, 0.68, noise(p[s], 3.6, 3, 502))
        m.darken(t, s, 15 - 15 * fresh + 14 * (noise(p[s], 9, 4, 503) - 0.5))
        m.smudge(t, s, "soot", (1 - fresh) * 0.75 * step(0.44, 0.60, noise(p[s], 6, 4, 504)))
        inside = t["rubble"]
        wall.broken_stone(t, inside, 3)
        # The stones that fell in catch some light, the ground of the hollow and the hole are nearly black.
        q = p[inside]
        deep = np.maximum(step(-0.66, -0.58, q[:, 1]) * step(0.62, 0.72, q[:, 2]) * (np.abs(q[:, 0]) < 0.3), q[:, 0] > 0.5)
        m.darken(t, inside, 17 + 24 * deep)
        s = t["gold sand rib slab team cap"]  # craters in the lid would pass for sockets
        d = wall.weights(t, s)
        wall.shot(t, s, 7, d)
        # Hits on the sides that the player sees: a broken spot with cracks round it.
        hits = [np.argmin(((p[s] - c) ** 2).sum(1)) for c in ((0.16, -0.95, 0.50), (0.96, 0.05, 0.42), (0.55, -0.72, 0.09), (0.74, -0.30, 1.20))]
        crack = wall.rifts(t, s, hits, 21, 0.50, 0.015)
        far = np.min([np.linalg.norm(p[s] - p[s][i], axis=1) for i in hits], 0) + 0.07 * (noise(p[s], 12, 4, 486) - 0.5)
        pit = step(0.065, 0.045, far)
        m.smudge(t, s, "gdi_light", 0.8 * step(0.10, 0.07, far))
        m.darken(t, s, 24 * crack + 16 * pit + 14 * step(0.10, 0.07, far))
        t.team[s] *= 1 - step(0.10, 0.07, far)
        t.h[s] -= 0.006 * crack + 0.02 * pit
        near = np.full(len(p), 0.0, np.float32)
        for cx, cy, cz, r in ((0.0, -0.72, 0.80, 0.34), (0.0, -0.60, 1.24, 0.28), (0.72, -0.02, 1.06, 0.17)):
            near = np.maximum(near, step(r, 0.4 * r, np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) + 0.8 * r * (noise(p, 6, 4, 497) - 0.5)))
        m.smudge(t, s, "soot", 0.70 * near[s])


# --- Paints that gdi_radar, gdi_firestorm_generator and nod_stealth_generator import from here. The tower does not use them.


GOLD = ((138, 101, 40), (184, 143, 62))
SAND = ((158, 138, 90), (198, 176, 122))


def plaster(t, sel, tones=GOLD, wear=1.0, runs=1.0, scale=1.0):
    """GDI building paint as on the Power Plant: soft variation, brown runs from the top edges, paler worn edges."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    big, fine, mid = noise(p, 2.2 * scale, 4, 12), noise(p, 24 * scale, 3, 13), noise(p, 11 * scale, 3, 16)
    run = noise(p, (9 * scale, 9 * scale, 1.3 * scale), 4, 14)
    lo, hi = rgb(*tones[0]), rgb(*tones[1])
    c = mix(lo, hi, step(0.25, 0.75, big))
    c = mix(c, lo * 0.62, 0.50 * runs * step(0.55, 0.76, run) * (1 - 0.75 * np.abs(t.n[sel, 2])))
    c = mix(c, lo * 0.45, 0.6 * step(0.45, 0.10, t.ao[sel]))
    c = mix(c, hi * 1.22, 0.75 * wear * t.edge[sel] * step(0.36, 0.58, mid))
    chip = step(0.86, 0.90, fine * 0.5 + 0.5 * t.edge[sel] * wear)
    c = mix(c, rgb(96, 90, 82), 0.8 * chip)
    t.col[sel] = c * (0.93 + 0.14 * fine[:, None])
    t.rough[sel] = 0.72 + 0.2 * (run - 0.5)
    t.metal[sel] = 0.4 * chip
    t.h[sel] += 0.0015 * fine - 0.0012 * chip


def concrete(t, sel, stains=1.0):
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    c = mix(rgb(112, 113, 100), rgb(160, 159, 142), noise(p, 2.4, 5, 5))
    c = mix(c, rgb(150, 116, 60), 0.5 * stains * step(0.54, 0.74, noise(p, 3.1, 4, 8)))
    c = mix(c, rgb(66, 62, 54), 0.5 * step(0.45, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.88 + 0.24 * noise(p, 30, 3, 6))[:, None]
    t.rough[sel] = 0.92
    t.h[sel] += 0.003 * noise(p, 30, 3, 6)


def lid(t, sel, reach=0.27, hole=0.055):
    """Steel cover with the four sockets, as on the Power Plant."""
    import numpy as np
    from paint_lib import metal, mix, noise, rgb, step

    metal(t, sel, rgb(116, 119, 142), 0.6, 0.45, 0.55)
    x, y = t.p[sel, 0], t.p[sel, 1]
    d = np.min([np.hypot(x - a, y - c) for a, c in ((reach, 0), (-reach, 0), (0, reach), (0, -reach))], axis=0)
    ring, pit = step(hole + 0.024, hole + 0.017, d) * step(hole - 0.007, hole, d), step(hole, hole - 0.006, d)
    t.col[sel] = mix(t.col[sel] * (1 + 0.2 * ring[:, None]), rgb(14, 14, 18), pit)
    t.metal[sel] *= 1 - pit
    t.rough[sel] = np.maximum(t.rough[sel], pit)
    grime = step(LID - 0.09, LID - 0.01, np.hypot(x, y) + 0.05 * (noise(t.p[sel], 6, 3, 18) - 0.5))
    t.col[sel] *= 1 - 0.45 * grime[:, None]
    t.h[sel] += 0.002 * ring - 0.010 * step(hole + 0.012, hole - 0.012, d)


def grooves(t, sel, mask, amount=0.55, depth=0.004):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def dirt(t, sel, height=0.30, amount=0.45):
    """Dust from the ground, low down only."""
    from paint_lib import mix, noise, rgb, step

    low = step(height, 0.0, t.p[sel, 2] + 0.5 * height * (noise(t.p[sel], 7, 4, 42) - 0.5))
    t.col[sel] = mix(t.col[sel], rgb(104, 84, 56), amount * low)


def wounds(t, solid, spots, scale=1.0):
    """Cracks around the wounds and soot. spots: (x, y, z, radius of the soot[, strength])."""
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    p = t.p
    soot, near = np.zeros(len(p)), np.zeros(len(p))
    cloud = noise(p, 6 * scale, 4, 33) - 0.5
    for x, y, z, r, *k in spots:
        d = np.sqrt((p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2 + (p[:, 2] - z) ** 2)
        soot = np.maximum(soot, (k[0] if k else 1.0) * step(r, r * 0.35, d + 0.8 * r * cloud))
        near = np.maximum(near, step(r * 2.1, r * 1.1, d + r * cloud))
    crack = fractures(p * scale) * solid * np.maximum(near, step(0.60, 0.66, noise(p, 1.3, 2, 32)))
    t.col *= 1 - 0.8 * crack[:, None]
    t.h -= 0.006 * crack
    t.col[:] = mix(t.col, rgb(28, 27, 30), 0.85 * soot)
    t.rough[:] = np.maximum(t.rough, 0.9 * soot)
    t.metal *= 1 - 0.7 * soot


def torn(t, sel):
    from paint_lib import noise, rgb

    t.col[sel] = rgb(62, 52, 44) * (0.35 + 1.0 * noise(t.p[sel], 12, 4, 9))[:, None]
    t.rough[sel] = 0.95
