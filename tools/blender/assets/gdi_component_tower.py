"""GDI Component Tower (GACTWR), 1x1 cell: four stout legs around a dark core, and the ring that carries a weapon.

After the original sprite: grey blocks on the ends of the legs, curved ribs along the recess with its blinking lamp, the
owner's colour on the rim. The weapon modules import RING, module() and the paints from here."""
import contextlib
import math

from buildup_poses import Bone, mix, ramp

NAME = "gdi_component_tower"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_component_tower_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["gold", "sand", "rib", "cap", "core", "slab", "collar", "team", "lid", "steel", "lamp", "torn"]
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


def leg(b, name, broken):
    b.bone = f"leg {name}"
    turn = LEGS[name]
    with b.at(rot=(0, 0, turn)):
        plate(b, [(0.93, 0.05), (1.0, 0.05), (0.985, 0.56), (0.655, 0.56), (0.69, 0.46), (0.82, 0.22)], SHIN, "sand", 0.05, 0.04)
        if broken:
            plate(b, [(0.655, 0.55), (0.93, 0.55), (0.91, 0.66), (0.80, 0.63), (0.76, 0.76), (0.66, 0.72), (0.63, 0.93), (0.55, 0.98),
                      (0.52, 0.94), (0.59, 0.70)], 0.215, ["gold", "torn", "gold"], 0.03, 0.0)
            for y in (-0.10, 0.09):
                b.tube([(0.74, y, 0.60), (0.75, y, 0.82), (0.83, y * 1.3, 0.93)], 0.018, 5, "steel", cap=True)
            b.tube([(0.50, 0.0, 1.10), (0.66, 0.02, 1.02), (0.74, 0.05, 0.90)], 0.022, 5, "steel", cap=True)
        else:
            plate(b, [(0.655, 0.55), (0.93, 0.55), (0.93, 0.89), (0.72, 1.09), (0.49, 1.13), (0.52, 0.94), (0.59, 0.70)], 0.215, "gold", 0.04, 0.03)
        half = RIBS
        for side in (-1, 1):
            if broken and side > 0:
                rib(b, CURVE[:3], half, side)
                rib(b, CURVE[4:], half[4:], side)
            else:
                rib(b, CURVE, half, side)
        # Dark web behind the ribs. In the buildup it comes up with the core.
        b.bone = "core"
        b.prism([(0.30, -0.17, 0.05), (0.86, -0.17, 0.05), (0.86, 0.17, 0.05), (0.30, 0.17, 0.05)],
                [(0.30, -0.17, 1.10), (0.52, -0.17, 1.10), (0.52, 0.17, 1.10), (0.30, 0.17, 1.10)], "core")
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
        leg(b, name, damaged and name == "-y")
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


# Every weapon module uses these parts and weapon_paint(), then adds its own marks.
WEAPON_PARTS = ["gold", "sand", "team", "steel", "dark", "gun", "collar", "hole", "red", "torn"]


def weapon_paint(t):
    from paint_lib import metal, rgb, team_paint

    t.h[:] = 0
    plaster(t, t["gold"], ((150, 110, 44), (198, 154, 68)), 1.0, 0.5, 1.4)
    plaster(t, t["sand"], ((176, 148, 88), (214, 186, 122)), 1.0, 0.5, 1.4)
    team_paint(t, t["team"], 0.86, 0.66)
    metal(t, t["steel"], rgb(132, 134, 142), 1.0, 0.45, 0.65)
    metal(t, t["dark"], rgb(58, 59, 66), 1.0, 0.5, 0.6)
    metal(t, t["gun"], rgb(44, 45, 50), 1.3, 0.38, 0.8)
    metal(t, t["collar"], rgb(74, 76, 88), 0.8, 0.5, 0.6)
    s = t["hole torn"]
    t.col[s], t.rough[s] = rgb(12, 12, 14), 0.9
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(190, 40, 26), rgb(170, 26, 14), 0.3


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


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    # Along the leg (0 at the middle of the tower) and across it.
    along, across = np.maximum(np.abs(x), np.abs(y)), np.minimum(np.abs(x), np.abs(y))
    # The slab lies bare during the buildup.
    t.ao[t["slab"] & ((across < 0.36) | (np.hypot(x, y) < 0.5)) & (along < 1.0)] = 1

    def groove(sel, mask, amount=0.55, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    plaster(t, t["gold"])
    plaster(t, t["sand"], SAND)
    plaster(t, t["rib"], ((188, 164, 104), (226, 202, 142)), 1.0, 0.5)
    concrete(t, t["slab"])
    metal(t, t["cap"], rgb(140, 141, 146), 1.0, 0.55, 0.45)
    metal(t, t["core"], rgb(54, 55, 62), 0.8, 0.6, 0.5)
    metal(t, t["steel"], rgb(92, 95, 106), 1.0, 0.5, 0.6)
    metal(t, t["collar"], rgb(66, 68, 80), 0.8, 0.5, 0.6)
    lid(t, t["lid"], 0.28, HOLE)
    team_paint(t, t["team"], 0.86, 0.66)
    torn(t, t["torn"])
    # A groove down the middle of the grey blocks, bolts beside it, and a framed plate on the end of each leg.
    s = t["cap"] & (z > 0.55)
    groove(s, line(across[s], 9, 0.016), 0.5)
    bolt = np.minimum(np.hypot(across[s] - 0.17, z[s] - 0.71), np.hypot(across[s] - 0.17, z[s] - 0.82))
    groove(s & (along > 0.98), step(0.022, 0.016, bolt)[along[s] > 0.98], 0.55, -0.004)
    s = t["sand"] & (along > 0.93) & (np.maximum(np.abs(n[:, 0]), np.abs(n[:, 1])) > 0.9)
    frame = np.maximum(across[s] / 0.145, np.abs(z[s] - 0.30) / 0.17)
    groove(s, step(0.88, 0.93, frame) * step(1.05, 1.0, frame), 0.6)
    slat = line(z[s] - 0.30, 0.068, 0.026) * (frame < 0.78)
    groove(s, slat, 0.75, 0.006)
    s = t["steel"] & (z > 0.33)
    groove(s, line(z[s], 0.065, 0.020), 0.6)
    s = t["collar"] & (z < 1.12)
    groove(s, line(np.degrees(np.arctan2(y[s], x[s])), 15, 4.0), 0.5)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(214, 216, 220), rgb(120, 122, 128), 0.25
    dirt(t, t["sand rib slab core"], 0.28)
    if variant == "damaged":
        wounds(t, t["gold sand rib slab team"], ((0.0, -0.72, 0.78, 0.36, 0.8), (0.0, -0.60, 1.2, 0.30, 0.9), (0.62, 0.30, 0.95, 0.24, 0.6)), 1.5)
