"""GDI Barracks (GAPILE), 2x2 cells: two rows of low bunkers with sloping walls, joined by two round, ribbed bridges.

Built anew in December 2026 from a wireframe drawn over the original sprite: px = 48 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z.
Every row is a short and a long hall with a dark red gap between them; the long one ends in a point of three framed panels in the
owner's colour. How the parts are made follows Westwood's render: walls with recessed bays, thick roof plates that hang over, a raised
roof block, two deep slots, the portal with grey door, stairs and lamps, the ramp beside it. The rows run along X with the points at
+X; the player sees the stairs at -Y. The far side is never seen and has no portal of its own.
The roofs lie 4 cm above those of the sprite and the long halls carry a raised block: the player asked for a slightly taller building.
The damaged version is the same model with pieces bitten out of it (bite())."""
import math

from buildup_poses import Bone, disc, late, mix, ramp
from kit import prune, solid
from materials_gdi import framed_bay, only, patchwork, ragged_holes

NAME = "gdi_barracks"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_barracks_art.tres"
SIZE = {"": 1536, "damaged": 1536, "flag": 256, "flag_damaged": 256}
VARIANTS = ("", "damaged", "flag", "flag_damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["roof", "block", "eave", "wall", "bay", "red", "plinth", "frame", "canvas", "slot", "cheek", "stairs", "door", "ramp", "rail", "tube", "pad",
         "steel", "pole", "lamp", "torn", "inner", "beam", "fallen", "cloth", "hoop", "cradle", "backing", "debris"]
BEVEL = 0.010
SHARP = 28.0
# The two lamps of the portal take turns, the one on the mast flashes with the right one (06_working.gif).
CHASE = {"seconds": 1.6, "steps": 8, "row_delay": 4, "warm": (0.8, 0.8, 0.75), "pale": (0.85, 0.85, 0.95), "flare": (0.65, 0.65, 0.8), "deep": (0.4, 0.4, 0.55)}

SLAB, LIP = 0.04, 0.10  # top of the pad and of the plinth under the walls
EAVE, ROOF, BLOCK = 0.61, 0.70, 0.765  # lower and upper side of the roof plates, top of the raised blocks
OVER = 0.05  # how far the roofs hang over
# A row across: foot, eaves, eaves, foot. The halls lean back a little more on the far side.
FRONT, BACK = (-1.54, -1.12, -0.46, 0.0), (0.17, 0.49, 1.12, 1.74)
# A hall along X: ends of its roof, ends of its foot; the long ones end in a point (x, y).
HALLS = {"front short": (FRONT, (-1.52, -0.58), (-1.66, -0.50), None), "front long": (FRONT, (-0.31, 1.32), (-0.34, 1.24), (1.65, -0.76)),
         "back short": (BACK, (-1.45, -0.55), (-1.60, -0.48), None), "back long": (BACK, (-0.29, 1.23), (-0.34, 1.26), (1.65, 1.00))}
PORTAL, CHEEK, RAMP = (0.13, 0.73), 0.13, (0.85, 1.13)
DOOR_Y, LANDING = -1.17, 0.21
TUBES = (-1.00, 0.78)
# The bridges: middle of the arch, its half width and height; ends (inside the walls), middles of the hoops, half their width, how far they stand out.
ARCH, REACH, HOOPS, HOOP, PROUD = (0.300, 0.262, 0.285), (-0.500, 0.535), (-0.350, -0.165, 0.020, 0.205, 0.390), 0.040, 0.075
# Sunken fields of the south walls: (from, to along the wall, from, to up it, in the owner's colour or not). The low ones lie.
FIELDS = {"front short": ((0.055, 0.270, 0.10, 0.52, False), (0.055, 0.270, 0.60, 0.88, True), (0.315, 0.830, 0.09, 0.47, True), (0.315, 0.575, 0.55, 0.88, False),
                          (0.625, 0.945, 0.55, 0.88, False)),
          "back short": ((0.055, 0.300, 0.13, 0.52, False), (0.055, 0.300, 0.60, 0.88, True), (0.350, 0.700, 0.13, 0.88, False), (0.750, 0.945, 0.13, 0.52, False),
                         (0.750, 0.945, 0.60, 0.88, True)),
          "back long": ((0.045, 0.420, 0.14, 0.50, True), (0.045, 0.200, 0.58, 0.88, False), (0.240, 0.420, 0.58, 0.88, False), (0.470, 0.710, 0.13, 0.88, False),
                        (0.755, 0.960, 0.13, 0.88, False))}
SLOTS = [(0.05, 0.965, 0.375, 0.460), (0.05, 0.965, 0.765, 0.850)]  # two long slits in the west part of the front long hall
MAST, MAST2, POLE = (-0.15, -0.80), (-0.28, 1.05), (1.36, 0.10)
LAMPS = ((PORTAL[0] + CHEEK / 2, -1.40, 0.47), (PORTAL[1] - CHEEK / 2, -1.40, 0.47))
MAST_LAMP = (MAST[0], MAST[1], 2.54)
PAD = [(-1.72, -1.63), (1.17, -1.63), (1.80, -0.67), (2.0, -0.02), (2.0, 0.47), (1.85, 0.95), (1.54, 1.60), (1.31, 2.0), (-1.72, 2.0)]


def points(outline, each):
    """The outline with every side cut into `each` pieces. (gdi_radar uses it too.)"""
    out = []
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        out += [(x0 + (x1 - x0) * i / each, y0 + (y1 - y0) * i / each) for i in range(each)]
    return out


def quad(b, pts, part, toward):
    """Flat face that looks along `toward`, whatever the order of its corners."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


def panelled(b, corners, holes, part, rim, back, deep):
    """Sloping wall with recessed fields. corners: lower left, lower right, upper right, upper left, seen from outside; holes:
    [(u0, u1, v0, v1)], each 0 to 1. The wall stays one sheet, so nothing lies on it like a sticker."""
    import numpy as np

    c = [np.array(q, float) for q in corners]
    n = np.cross(c[1] - c[0], c[3] - c[0])
    n /= np.linalg.norm(n)
    at = lambda u, v, w=0.0: mix(mix(c[0], c[1], u), mix(c[3], c[2], u), v) - n * w  # noqa: E731
    us = sorted({0.0, 1.0, *(h[0] for h in holes), *(h[1] for h in holes)})
    vs = sorted({0.0, 1.0, *(h[2] for h in holes), *(h[3] for h in holes)})
    grid = {(u, v): b.bm.verts.new(at(u, v)) for u in us for v in vs}
    for u0, u1 in zip(us, us[1:]):
        for v0, v1 in zip(vs, vs[1:]):
            if not any(h[0] <= u0 and u1 <= h[1] and h[2] <= v0 and v1 <= h[3] for h in holes):
                b.face((grid[u0, v0], grid[u1, v0], grid[u1, v1], grid[u0, v1]), part)
    for line in ([(u, vs[0]) for u in us], [(u, vs[-1]) for u in us], [(us[0], v) for v in vs], [(us[-1], v) for v in vs]):
        for p, q in zip(line, line[1:]):
            b._seam(grid[p], grid[q])
    for u0, u1, v0, v1 in holes:
        ring = [(u, v0) for u in us if u0 <= u <= u1] + [(u, v1) for u in us[::-1] if u0 <= u <= u1]
        around = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        middle = at((u0 + u1) / 2, (v0 + v1) / 2)
        # The upper side is undercut by 4 degrees: square to the front walls the game camera would see it as a sliver, a row of dark dots.
        low = lambda u, v: at(u, v + (0.07 * deep / np.linalg.norm(c[3] - c[0]) if v == v1 else 0), deep)  # noqa: E731
        for p, q in zip(around, around[1:] + around[:1]):
            quad(b, [at(*p), at(*q), low(*q), low(*p)], rim, middle - (at(*p) + at(*q)) / 2)
        quad(b, [low(u, v) for u, v in around], back, n)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            b._seam(grid[p], grid[q])


def smaller(tri, by):
    """A triangle with every side moved inwards by so many metres."""
    import numpy as np

    p = [np.array(q, float) for q in tri]
    a = [np.linalg.norm(p[i - 1] - p[i - 2]) for i in range(3)]  # the side opposite each corner
    area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
    middle = sum(k * q for k, q in zip(a, p)) / sum(a)
    return [middle + (q - middle) * (1 - by * sum(a) / area) for q in p]


def point(b, name):
    """The end of a long hall: three triangles, each a heavy frame round a sunken panel in the owner's colour."""
    import numpy as np

    (fs, rs, rn, fn), (_, x1), (_, fx), (tx, ty) = HALLS[name]
    p1, p3, tip = (fx - 0.012, fs + 0.015, LIP - 0.002), (fx - 0.012, fn - 0.015, LIP - 0.002), (tx - 0.02, ty, LIP - 0.002)  # the corners of the walls: no slit
    t1, t3 = (x1 - OVER, rs + OVER, EAVE + 0.01), (x1 - OVER, rn - OVER, EAVE + 0.01)
    for tri, toward in (((p1, tip, t1), (1, -1, 0.6)), ((tip, t3, t1), (1, 0, 0.6)), ((tip, p3, t3), (1, 1, 0.6))):
        o = [np.array(q, float) for q in tri]
        n = np.cross(o[1] - o[0], o[2] - o[0])
        n /= np.linalg.norm(n)
        inner = smaller(tri, 0.035)
        low = [q - n * 0.016 for q in inner]
        for i in range(3):
            j = (i + 1) % 3
            quad(b, [o[i], o[j], inner[j], inner[i]], "frame", n)
            quad(b, [inner[i], inner[j], low[j], low[i]], "frame", sum(inner) / 3 - (inner[i] + inner[j]) / 2)
        quad(b, low, "canvas", n)


def hall(b, name):
    (fs, rs, rn, fn), (x0, x1), (fx0, fx1), tip = HALLS[name]
    b.bone = name
    foot = [(fx0, fs), (fx1, fs)] + ([tip] if tip else []) + [(fx1, fn), (fx0, fn)]
    cx, cy = (fx0 + fx1) / 2, (fs + fn) / 2
    ring = lambda k, z: [(cx + (x - cx) * k, cy + (y - cy) * k, z) for x, y in foot]  # noqa: E731
    b.loft([ring(1, 0.0), ring(1, LIP - 0.015), ring(0.98, LIP)], "plinth", floor=False, cap=False)
    # Walls, from the plinth up into the roof plate.
    z0, z1, s0, s1, n0, n1 = LIP - 0.002, EAVE + 0.01, fs + 0.015, rs + OVER, fn - 0.015, rn - OVER
    w0, w1, e0, e1 = fx0 + 0.012, x0 + OVER, fx1 - 0.012, x1 - OVER
    south = lambda a0, a1, c0, c1: [(a0, s0, z0), (c0, s0, z0), (c1, s1, z1), (a1, s1, z1)]  # noqa: E731
    if name == "front long":
        xa, xb = PORTAL[0] + 0.03, PORTAL[1] - 0.03
        panelled(b, south(w0, w1, xa, xa), SLOTS, "wall", "slot", "slot", 0.07)
        panelled(b, south(xb, xb, e0, e1), [], "wall", "wall", "wall", 0)
        back = -1.13
        quad(b, [(xa, back, LIP), (xb, back, LIP), (xb, back, z1), (xa, back, z1)], "inner", (0, -1, 0))
        sill = mix(s0, s1, (0.15 - z0) / (z1 - z0))  # leans like the wall, or the slab shows at its ends
        quad(b, [(xa, sill, 0.15), (xb, sill, 0.15), (xb, back, 0.15), (xa, back, 0.15)], "inner", (0, 0, 1))
        quad(b, [(xa, s0, z0), (xb, s0, z0), (xb, sill, 0.15), (xa, sill, 0.15)], "inner", (0, -1, 0))
        for x, n in ((xa, 1), (xb, -1)):
            quad(b, [(x, s0, z0), (x, back, z0), (x, back, z1), (x, s1, z1)], "inner", (n, 0, 0))
    else:
        panelled(b, south(w0, w1, e0, e1), [f[:4] for f in FIELDS[name]], "wall", "bay", "bay", 0.022)
    quad(b, [(e0, n0, z0), (w0, n0, z0), (w1, n1, z1), (e1, n1, z1)], "wall", (0, 1, 1))
    quad(b, [(w0, s0, z0), (w0, n0, z0), (w1, n1, z1), (w1, s1, z1)], "red" if tip else "wall", (-1, 0, 0))
    if tip:
        point(b, name)
    else:
        quad(b, [(e0, s0, z0), (e0, n0, z0), (e1, n1, z1), (e1, s1, z1)], "red", (1, 0, 0))
    # Roof: one thick plate that hangs over, and on the long halls a raised block at the end above the point.
    box = lambda by, z, xa=x0, xb=x1: [(xa + by, rs + by, z), (xb - by, rs + by, z), (xb - by, rn - by, z), (xa + by, rn - by, z)]  # noqa: E731
    b.loft([box(0, EAVE), box(0, ROOF - 0.030), box(0.030, ROOF)], ["eave", "roof"], top="roof")
    if tip:
        b.loft([box(0.050, ROOF - 0.01, x1 - 0.56), box(0.050, BLOCK - 0.025, x1 - 0.56), box(0.075, BLOCK, x1 - 0.56)], "block", floor=False)


def portal(b):
    """Two cheeks that slope down to the front, stairs between them, the grey door under the eaves; the ramp beside it."""
    b.bone = "ramps"
    x0, x1 = PORTAL
    c0, c1 = x0 + CHEEK, x1 - CHEEK
    side = [(-1.98, 0.0), (-1.98, 0.085), (-1.31, 0.475), (-1.13, 0.625), (-1.05, 0.625), (-1.05, 0.0)]
    for xa in (x0, c1):
        with solid(b):
            b.loft([[(x, y, z) for y, z in side] for x in (xa, xa + CHEEK)], "cheek")
        # Housing of the lamp, seated on the cheek.
        mid = xa + CHEEK / 2
        y, z = LAMPS[0][1:]
        with solid(b):
            b.loft([[(mid + s, yy, zz) for yy, zz in ((y, z - 0.07), (y, z + 0.055), (-1.20, z + 0.105), (-1.20, z - 0.07))] for s in (-0.055, 0.055)], "steel")
        quad(b, [(mid - 0.040, y - 0.004, z - 0.045), (mid + 0.040, y - 0.004, z - 0.045), (mid + 0.040, y - 0.004, z + 0.037), (mid - 0.040, y - 0.004, z + 0.037)], "lamp", (0, -1, 0))
    quad(b, [(c0 - 0.01, DOOR_Y, LANDING - 0.02), (c1 + 0.01, DOOR_Y, LANDING - 0.02), (c1 + 0.01, DOOR_Y, EAVE + 0.02), (c0 - 0.01, DOOR_Y, EAVE + 0.02)], "door", (0, -1, 0))
    steps, ya, yb = 5, -1.44, -1.96
    side = [(DOOR_Y + 0.02, 0.0), (DOOR_Y + 0.02, LANDING), (ya, LANDING)]
    for k in range(steps):
        y, z = mix(ya, yb, (k + 1) / steps), mix(LANDING, 0.02, (k + 1) / steps)
        side += [(side[-1][0], z), (y, z)]
    side.append((yb, 0.0))
    for (y, z), (yy, zz) in zip(side[1:], side[2:]):
        quad(b, [(c0 - 0.01, y, z), (c1 + 0.01, y, z), (c1 + 0.01, yy, zz), (c0 - 0.01, yy, zz)], "stairs", (0, -1, 1))
    # The ramp: a wedge down to the ground with a raised rail on both sides and a flat plate at its foot.
    b.bone = "ramp"
    b.box((sum(RAMP) / 2, -1.86, 0.02), (RAMP[1] - RAMP[0] - 0.03, 0.10, 0.04), "rail", taper=0.008)
    r0, r1 = RAMP
    (ya, za), (yb, zb) = (-1.17, 0.505), (-1.84, 0.045)
    outline = [(r0, None), (r0, 0.050), (r0 + 0.05, 0.050), (r0 + 0.05, 0.0), (r1 - 0.05, 0.0), (r1 - 0.05, 0.050), (r1, 0.050), (r1, None)]
    for i, ((xa, wa), (xb, wb)) in enumerate(zip(outline, outline[1:])):
        place = lambda x, w, y, z: (x, y, 0.0 if w is None else z + w)  # noqa: E731
        quad(b, [place(xa, wa, yb, zb), place(xb, wb, yb, zb), place(xb, wb, ya, za), place(xa, wa, ya, za)], "ramp" if i == 3 else "rail",
             ((-1, 0, 0), (0, 0, 1), (1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, 1), (1, 0, 0))[i])
    verts = [b.bm.verts.new((x, yb, 0.0 if w is None else zb + w)) for x, w in outline]
    b.face(verts[::-1], "rail")


def tube(b, x, bone, open_=False):
    """Bridge between the rows: a straight half round shell with broad hoops that runs into both walls, in a cradle of beams that spans the
    gap as well. open_: with a dark lining, because the shell has a hole."""
    import numpy as np

    b.bone = bone
    z0, wide, high = ARCH

    def shell(rows, parts, inwards=False):
        count = 10
        grid = [[b.bm.verts.new((x + wide * k * math.cos(a), y, z0 + high * k * math.sin(a))) for a in (math.radians(-12 + 204 * i / count) for i in range(count + 1))] for y, k in rows]
        for lo, hi, part in zip(grid, grid[1:], parts):
            for i in range(count):
                face = (lo[i], hi[i], hi[i + 1], lo[i + 1])
                b.face(face[::-1] if inwards else face, part)

    low = 1 - PROUD
    rows, parts = [(REACH[0], low)], []
    for y in HOOPS:
        rows += [(y - HOOP, low), (y - HOOP + 0.010, 1.0), (y + HOOP - 0.010, 1.0), (y + HOOP, low)]
        parts += ["tube", "hoop", "hoop", "hoop"]
    shell(rows + [(REACH[1], low)], [*parts, "tube"])
    if open_:
        shell([(-0.24, low - 0.09), (0.27, low - 0.09)], ["inner"], True)
        for y, toward in ((-0.24, 1), (0.27, -1)):  # and ends, or the walls of the halls would show in there
            k = low - 0.09
            quad(b, [(x + wide * k * math.cos(a), y, z0 + high * k * math.sin(a)) for a in (math.radians(-12 + 204 * i / 10) for i in range(11))], "inner", (0, toward, 0))
        for turns in ((8, 26, 46), (128, 104, 84)):  # what is left of the hoop in the hole: two bent stubs
            stub = [np.array((x + wide * 0.85 * math.cos(math.radians(a)), HOOPS[2] + 0.01 * k, z0 + high * (0.85 - 0.06 * (k == 2)) * math.sin(math.radians(a)))) for k, a in enumerate(turns)]
            for p, q in zip(stub, stub[1:]):
                b.beam(p, q, 0.055, 0.030, "beam")
    # The cradle ends inside the sloping walls; under it a dark block instead of a view of the bare slab.
    wall = lambda foot, eaves, z: mix(foot, eaves, (z - LIP) / (EAVE + 0.01 - LIP))  # noqa: E731
    outline = [(-0.335, 0.175), (0.335, 0.175), (0.335, 0.320), (0.285, 0.320), (0.262, 0.262), (-0.262, 0.262), (-0.285, 0.320), (-0.335, 0.320)]
    with solid(b):
        b.loft([[(x + u, y, z) for (u, z), y in zip(outline, ends)] for ends in
                ([wall(FRONT[3] - 0.015, FRONT[2] - OVER, z) - 0.03 for _, z in outline], [wall(BACK[0] + 0.015, BACK[1] + OVER, z) + 0.03 for _, z in outline])], "cradle")
    b.box((x, 0.085, 0.10), (0.54, 0.34, 0.16), "inner")


def snapped(b, foot, long, radius, top):
    """Piece of a pole with a ragged break at its upper end (top) or its lower one."""
    x, y, z = foot
    ring = lambda at, k=1.0: [(x + radius * k * math.cos(math.tau * i / 6), y + radius * k * math.sin(math.tau * i / 6), at(i)) for i in range(6)]  # noqa: E731
    rag = (0.00, 0.075, -0.045, 0.030, -0.060, 0.10)
    ends = [ring(lambda i: z), ring(lambda i: z + long + rag[i])] if top else [ring(lambda i: z + rag[i] * 0.7), ring(lambda i: z + long)]
    with solid(b):
        b.loft(ends, "pole")


def dish_mast(b, x, y):
    b.tube([(x, y, ROOF), (x, y, 1.36)], 0.030, 6, "pole", cap=True)
    b.box((x + 0.02, y - 0.01, 1.10), (0.12, 0.12, 0.17), "steel", floor=True, taper=0.015)
    b.box((x, y, 1.32), (0.22, 0.10, 0.09), "pole", floor=True, taper=0.012, yaw=45)
    with b.at(loc=(x + 0.085, y + 0.065, 1.10), rot=(66, 0, 128)):  # looks away to the right
        b.lathe((0, 0, 0), [(0.0, -0.030, "steel"), (0.070, -0.012, "steel"), (0.095, 0.030, "steel"), (0.076, 0.030, "steel"), (0.0, 0.0, "pole")], 10)


def masts(b, damaged):
    b.bone = "mast"
    x, y = MAST
    b.box((x, y, ROOF + 0.02), (0.18, 0.18, 0.07), "steel", taper=0.02)
    if damaged:  # snapped: a ragged stump, the upper piece leans out of its split
        snapped(b, (x, y, ROOF), 0.70, 0.031, True)
        head = {"loc": (x - 0.010, y - 0.018, 1.29), "rot": (9, -17, 0)}
        long, at = 0.78, 0.56
    else:
        head = {"loc": (x, y, ROOF)}
        long, at = MAST_LAMP[2] - ROOF, 2.22 - ROOF
    with b.at(**head):
        if damaged:
            snapped(b, (0, 0, 0), long, 0.027, False)
        else:
            b.tube([(0, 0, 0), (0, 0, long)], 0.027, 6, "pole", cap=True)
        b.box((0.01, 0, at), (0.13, 0.13, 0.20), "steel", floor=True, taper=0.015)
        with b.at(loc=(-0.075, -0.09, at - 0.02), rot=(78, 0, -35)):
            b.lathe((0, 0, 0), [(0.0, -0.035, "steel"), (0.095, -0.012, "steel"), (0.135, 0.04, "steel"), (0.110, 0.04, "steel"), (0.0, 0.0, "pole")], 10)
        b.box((0, 0, long), (0.14, 0.13, 0.11), "pole", floor=True, yaw=45)
    if not damaged:  # one lens, turned to the player, as large as the head: no frame
        k, z = math.sqrt(0.5), MAST_LAMP[2]
        quad(b, [(x + k * (0.067 + u), y - k * (0.067 - u), z + v) for u, v in ((-0.066, -0.052), (0.066, -0.052), (0.066, 0.052), (-0.066, 0.052))], "lamp", (1, -1, 0))
    b.bone = "mast2"
    x, y = MAST2
    b.box((x, y, ROOF + 0.02), (0.16, 0.16, 0.07), "steel", taper=0.02)
    if damaged:  # snapped off, its head lies on the roof
        snapped(b, (x, y, ROOF), 0.24, 0.030, True)
        b.beam((x + 0.16, y - 0.10, ROOF + 0.05), (x + 0.42, y - 0.30, ROOF + 0.05), 0.055, 0.055, "pole")
        b.box((x + 0.42, y - 0.30, ROOF + 0.05), (0.15, 0.13, 0.12), "steel", yaw=30, taper=0.015)
    else:
        dish_mast(b, x, y)
    b.bone = "pole"
    x, y = POLE
    b.lathe((x, y, 0), [(0.105, 0.03, "steel"), (0.095, 0.10, "steel"), (0.040, 0.13, "pole"), (0.030, 2.90, "pole"), (0.0, 2.97, "pole")], 8)


# --- Damage: the finished model with pieces bitten out of it.

DOWN = (0.34, -0.16, 1.0)  # the way a bite goes through walls and roofs; no face lies along it
# (bone, parts or None for all, lowest z it reaches, z of the outline, outline (x, y))
BITES = [
    ("front short", None, 0.28, ROOF, [(-1.28, -0.66), (-1.36, -0.86), (-1.27, -0.97), (-1.35, -1.16), (-1.24, -1.38), (-1.12, -1.22), (-0.97, -1.33), (-0.84, -1.17), (-0.74, -1.40), (-0.60, -1.28),
                                       (-0.40, -1.16), (-0.40, -0.92), (-0.62, -0.84), (-0.64, -0.70), (-0.80, -0.60), (-0.96, -0.70), (-1.14, -0.57)]),
    ("front long", None, 0.42, ROOF, [(0.44, -1.30), (0.62, -1.24), (0.74, -1.34), (0.92, -1.26), (1.04, -1.36), (1.17, -1.22), (1.21, -1.02), (1.10, -0.92), (1.19, -0.76), (1.02, -0.62), (0.90, -0.74),
                                      (0.74, -0.58), (0.60, -0.78), (0.42, -0.70), (0.48, -0.94), (0.30, -1.04)]),
    ("back short", None, 0.30, ROOF, [(-1.24, 1.30), (-1.28, 1.95), (-1.75, 1.95), (-1.70, 1.06), (-1.40, 1.02), (-1.32, 0.92), (-1.22, 0.98), (-1.14, 0.84), (-1.02, 0.92), (-0.96, 0.76), (-0.80, 0.88), (-0.70, 0.70), (-0.60, 0.80), (-0.40, 0.74), (-0.40, 1.30)]),
    ("back long", None, 0.55, ROOF, [(0.04, 0.72), (0.16, 0.60), (0.26, 0.68), (0.42, 0.60), (0.50, 0.76), (0.40, 0.88), (0.46, 1.00), (0.28, 0.96), (0.14, 1.02), (0.12, 0.86)]),
    ("back long", None, 0.40, ROOF, [(0.58, 1.26), (0.66, 1.02), (0.60, 0.90), (0.74, 0.80), (0.86, 0.92), (0.98, 0.78), (1.10, 0.92), (1.36, 0.88), (1.36, 1.30)]),
    ("front long", ("canvas",), 0.10, 0.30, [(1.42, -0.80), (1.38, -0.95), (1.30, -0.92), (1.20, -0.74), (1.26, -0.50), (1.24, -0.32), (1.36, -0.36), (1.44, -0.52), (1.40, -0.66)]),
    # The cloth of the back point hangs in rags; behind it stands red primer ("backing").
    ("back long", ("canvas",), 0.05, 0.30, [(1.16, 0.62), (1.25, 0.52), (1.27, 0.66), (1.36, 0.60), (1.37, 0.72), (1.47, 0.72), (1.44, 0.84), (1.56, 0.86), (1.52, 1.00), (1.62, 1.06), (1.50, 1.14), (1.52, 1.30),
                                                (1.36, 1.24), (1.30, 1.40), (1.12, 1.36), (1.17, 1.16), (1.10, 1.02), (1.21, 0.94), (1.14, 0.80)]),
    ("back long", ("canvas",), 0.05, 0.30, [(1.24, 0.24), (1.31, 0.33), (1.36, 0.31), (1.38, 0.42), (1.32, 0.46), (1.26, 0.40), (1.19, 0.42), (1.20, 0.30)]),
    ("tube 2", ("tube", "hoop"), 0.36, 0.55, [(0.74, -0.13), (0.83, -0.10), (0.93, -0.15), (0.99, -0.08), (0.965, 0.00), (1.03, 0.05), (1.01, 0.13), (0.93, 0.11), (0.90, 0.19), (0.82, 0.16), (0.79, 0.07), (0.70, 0.05), (0.76, -0.03)]),
    ("pad", None, -1.0, 0.0, [(1.66, -1.10), (1.58, -0.72), (1.70, -0.62), (1.62, -0.44), (1.74, -0.34), (1.66, -0.10), (1.80, -0.02), (1.76, 0.18), (1.90, 0.26), (2.20, 0.30), (2.20, -1.10)]),
]


def bite(b, bone, parts, low, level, outline, thick=0.055):
    """Cuts a hole of any outline through all faces of this bone above `low`, along DOWN, and gives the break its thickness. Builder.at()
    counts on the order of the corners, which this breaks: bite last."""
    import numpy as np
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    way = np.array(DOWN)
    flat = lambda p: Vector((p[0] - way[0] * (p[2] - level), p[1] - way[1] * (p[2] - level)))  # noqa: E731
    hole = [Vector(p) for p in outline]
    if sum(p.cross(q) for p, q in zip(hole, hole[1:] + hole[:1])) < 0:
        hole.reverse()
    lo, hi = [min(p[i] for p in hole) for i in (0, 1)], [max(p[i] for p in hole) for i in (0, 1)]
    b.bm.normal_update()
    names = {i: n for n, i in b.ids.items()}
    for f in list(b.bm.faces):
        if b.bones[f[b._bone]] != bone or names[f[b.part]] in ("inner", "beam", "torn", "plinth", "fallen", "backing", "debris") or parts and names[f[b.part]] not in parts:
            continue
        if max(v.co.z for v in f.verts) < low:
            continue
        own = [flat(v.co) for v in f.verts]
        if any(max(p[i] for p in own) < lo[i] or min(p[i] for p in own) > hi[i] for i in (0, 1)):
            continue
        n, o = np.array(f.normal), np.array(f.verts[0].co)
        area = sum(p.cross(q) for p, q in zip(own, own[1:] + own[:1]))
        k, m = len(own), len(hole)
        verts, _, faces, _, _, owner = delaunay_2d_cdt(own + hole, [], [list(range(k))[::1 if area > 0 else -1], list(range(k, k + m))], 1, 1e-5)
        if not any(1 in w and 0 in w for w in owner):
            continue
        kept = [face for face, w in zip(faces, owner) if 0 in w and 1 not in w]

        def back(p):
            q = np.array((p.x, p.y, level), float)
            return q + way * (np.dot(o - q, n) / np.dot(way, n))

        gone = {frozenset((i, j)) for face, w in zip(faces, owner) if 0 in w and 1 in w for i, j in zip(face, face[1:] + face[:1])}
        deep = {"canvas": 0.012, "pad": 0.036, "tube": 0.030, "hoop": 0.030}.get(names[f[b.part]], thick)
        part, b.bone = names[f[b.part]], b.bones[f[b._bone]]
        smooth = {i: b.bm.verts.new(back(verts[i])) for face in kept for i in face}
        for face in kept:
            turned = face if area > 0 else face[::-1]
            b.face([smooth[i] for i in turned], part)
        sides = {}
        for face in kept:
            for i, j in zip(face, face[1:] + face[:1]):
                sides.setdefault(frozenset((i, j)), []).append((i, j))
        for key, users in sides.items():
            i, j = users[0]
            if len(users) == 1:
                b._seam(smooth[i], smooth[j])
                if key in gone and part in ("roof", "wall", "frame", "block", "bay", "canvas", "pad", "tube", "hoop"):
                    p, q = back(verts[i]), back(verts[j])
                    if np.linalg.norm(p - q) > 0.004:
                        inside = np.cross(q - p, n) * (1 if area > 0 else -1)
                        quad(b, [p, q, q - n * deep, p - n * deep], "torn", inside)
        b.bm.faces.remove(f)
    for v in [v for v in b.bm.verts if not v.link_faces]:
        b.bm.verts.remove(v)


def scraps(b, least=0.024):
    """Takes away what the bites left hanging in the air: pieces of skin without a hold, smaller than `least` square metres."""
    import bmesh

    skin, seen = {b.ids[n] for n in ("canvas", "torn", "wall", "bay", "roof", "frame", "eave", "red", "block")}, set()
    side = lambda e: frozenset(tuple(round(c, 3) + 0.0 for c in v.co) for v in e.verts)  # noqa: E731
    users = {}
    for f in b.bm.faces:
        for e in f.edges:
            users.setdefault(side(e), []).append(f)
    gone = []
    for f in b.bm.faces:
        if f in seen:
            continue
        seen.add(f)
        piece, todo = [], [f]
        while todo:
            g = todo.pop()
            piece.append(g)
            for h in [h for e in g.edges for h in users[side(e)]]:
                if h not in seen:
                    seen.add(h)
                    todo.append(h)
        if sum(g.calc_area() for g in piece) < least and all(g[b.part] in skin for g in piece):
            gone += piece
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")


def rafter(b, a, c, wide, seed):
    """Burnt beam that broke at c: uneven in thickness, bent out of line, with a splintered end."""
    import numpy as np

    rng = np.random.default_rng(seed)
    a, c = np.array(a, float), np.array(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    side = np.cross((0, 0, 1.0), d)
    side /= np.linalg.norm(side)
    up = np.cross(d, side)
    rings = []
    for t, k in ((0.0, 1.0), (0.45, 1.05), (0.80, 0.90), (1.0, 0.60)):
        off = rng.uniform(-0.010, 0.010, 3) * (t > 0)
        rag = rng.permutation([-0.05, 0.01, 0.05, 0.11]) if t == 1 else np.zeros(4)
        rings.append([a + (c - a) * t + off + (side * x + up * y) * wide / 2 * k * rng.uniform(0.85, 1.12) + d * e for (x, y), e in zip(((-1, -1), (1, -1), (1, 1), (-1, 1)), rag)])
    with solid(b):
        b.loft(rings, "beam")


def wreck(b):
    """What the damaged building has more: dark rooms behind the holes, broken rafters and roof plates in them, rubble."""
    import numpy as np

    for name, ((fs, rs, rn, fn), (x0, x1), (_, fx), tip) in HALLS.items():
        b.bone = name
        xa, xb, ya, yb, z0, z1 = x0 + 0.10, x1 - 0.10, rs + 0.09, rn - 0.09, 0.16, EAVE
        south, north = mix(fs, rs, 0.30) + 0.05, mix(fn, rn, 0.30) - 0.05
        quad(b, [(xa, south, z0), (xb, south, z0), (xb, north, z0), (xa, north, z0)], "inner", (0, 0, 1))
        for p, q, r, s, n in (((xa, north, z0), (xb, north, z0), (xb, yb, z1), (xa, yb, z1), (0, -1, 0)), ((xa, south, z0), (xa, north, z0), (xa, yb, z1), (xa, ya, z1), (1, 0, 0)),
                              ((xb, south, z0), (xb, north, z0), (xb, yb, z1), (xb, ya, z1), (-1, 0, 0))):
            quad(b, [p, q, r, s], "inner", n)
            quad(b, [np.array(e) - np.array(n) * 0.012 for e in (p, q, r, s)], "inner", [-k for k in n])  # the wall outside is gone in places
        if name == "front long":  # behind the torn cloth of the point: a dark room and the red ribs that carried it
            p = [np.array(q) for q in ((fx, fs, 0.08), (*tip, 0.08), (fx, fn, 0.08), (x1 - OVER, rs + OVER, EAVE), (x1 - OVER, rn - OVER, EAVE))]
            in_ = np.array((-0.13, 0, -0.03))
            for k in (1, -1):
                at = in_ + np.array((-0.012, 0, 0)) * (k < 0)
                quad(b, [p[0] + at, p[1] + at, p[3] + at], "inner", (k, -k, 0.6 * k))
                quad(b, [p[1] + at, p[4] + at, p[3] + at], "inner", (k, 0, 0.6 * k))
            in_ = np.array((-0.075, 0, -0.03))
            for a, c in ((mix(p[0], p[1], 0.78), mix(p[1], p[3], 0.55)), (mix(p[3], p[4], 0.5), p[1]), (mix(p[1], p[4], 0.45), mix(p[1], p[3], 0.45))):
                b.beam(a + in_, c + in_, 0.06, 0.06, "backing")
        elif tip:
            p1, tp, p3 = (fx - 0.012, fs + 0.015, LIP - 0.002), (tip[0] - 0.02, tip[1], LIP - 0.002), (fx - 0.012, fn - 0.015, LIP - 0.002)
            t1, t3 = (x1 - OVER, rs + OVER, EAVE + 0.01), (x1 - OVER, rn - OVER, EAVE + 0.01)
            for tri in ((p1, tp, t1), (tp, t3, t1), (tp, p3, t3)):
                o = [np.array(q) for q in tri]
                n = np.cross(o[1] - o[0], o[2] - o[0])
                n /= np.linalg.norm(n)
                quad(b, [q - n * 0.050 for q in o], "backing", n)
    b.bone = "front short"
    rafter(b, (-1.30, -0.52, 0.60), (-1.24, -1.12, 0.52), 0.075, 1)
    rafter(b, (-0.98, -0.50, 0.60), (-0.90, -0.80, 0.55), 0.080, 2)
    rafter(b, (-0.74, -0.62, 0.58), (-1.06, -1.12, 0.24), 0.075, 3)  # fallen in
    with b.at(loc=(-1.12, -0.98, 0.27), rot=(-22, 14, 12)):
        b.box((0, 0, 0), (0.42, 0.34, 0.05), "fallen", floor=True)
    b.bone = "front long"
    rafter(b, (0.60, -0.55, 0.60), (0.64, -0.93, 0.56), 0.080, 4)
    rafter(b, (1.05, -0.62, 0.58), (0.78, -1.14, 0.30), 0.080, 5)  # fallen in
    with b.at(loc=(0.72, -0.98, 0.28), rot=(-20, 10, -14)):
        b.box((0, 0, 0), (0.44, 0.32, 0.05), "fallen", floor=True)
    # Pale rubble in the middle of the holes.
    for bone, x, y, z in (("front short", -0.97, -0.96, 0.33), ("front long", 0.86, -0.98, 0.33)):
        b.bone = bone
        for dx, dy, dz, size, turn in ((0, 0, 0, (0.19, 0.13, 0.09), (12, -18, 25)), (0.15, 0.07, -0.02, (0.11, 0.09, 0.08), (-15, 10, 70)), (-0.13, -0.06, -0.03, (0.10, 0.12, 0.07), (8, 22, 5)),
                                       (0.05, -0.15, -0.04, (0.12, 0.07, 0.07), (0, -12, 140))):
            with b.at(loc=(x + dx, y + dy, z + dz), rot=turn):
                b.box((0, 0, 0), size, "debris", floor=True, taper=0.018)
    b.bone = "back short"
    rafter(b, (-1.10, 0.62, 0.46), (-1.05, 1.06, 0.50), 0.070, 6)
    rafter(b, (-0.74, 0.62, 0.52), (-0.80, 1.16, 0.36), 0.075, 7)
    b.bone = "back long"
    rafter(b, (0.30, 1.06, 0.58), (0.22, 0.74, 0.40), 0.070, 8)
    rafter(b, (0.98, 0.66, 0.50), (0.90, 1.12, 0.42), 0.070, 9)
    b.bone = "pad"
    for x, y, h, s, yaw, part in ((-1.20, -1.585, 0.05, 0.11, 25, "debris"), (-0.42, -1.58, 0.05, 0.09, 62, "debris"), (1.62, -0.86, 0.06, 0.13, 10, "fallen"), (1.52, -0.30, 0.05, 0.09, 75, "debris"),
                                  (1.55, -0.10, 0.06, 0.13, 40, "debris"), (-0.42, 0.10, 0.06, 0.12, 30, "fallen")):
        b.box((x, y, SLAB + h * 0.7), (s, s * 0.7, h * 1.6), part, yaw=yaw, taper=0.015)
    for x, y, s, yaw in ((1.84, -0.52, 0.15, 20), (1.89, -0.18, 0.11, 65), (1.93, 0.12, 0.09, 5), (1.74, -0.78, 0.11, 48), (1.99, -0.36, 0.08, 30)):  # pieces of the slab
        b.box((x, y, 0.025), (s, s * 0.75, 0.075), "debris", yaw=yaw, taper=0.018)


def body(b, damaged):
    b.bone = "pad"
    b.loft([[(x * k, y * k, z) for x, y in PAD] for k, z in ((1.0, 0.0), (1.0, SLAB - 0.008), (0.995, SLAB))], "pad", floor=False)
    for name in HALLS:
        hall(b, name)
    portal(b)
    for i, x in enumerate(TUBES):
        tube(b, x, f"tube {i + 1}", damaged and i == 1)
    masts(b, damaged)
    if damaged:
        wreck(b)
        for item in BITES:
            bite(b, *item)
    # The walls behind the tubes stay: they lie open until the tubes come in the buildup.
    prune(b, ("pad", "inner"), lambda bone, part, n: not damaged and bone in HALLS and (part == "bay" or part == "wall" and n.y < -0.3))
    if damaged:
        scraps(b)


# --- The flag hangs on a chain of bones, one for each strip.

STRIPS, FLAG_LONG, FLAG_HIGH, FLAG_TOP, FLAG_YAW = 7, 1.21, 0.94, 2.84, 14.0
MISSING = {(5, 0), (6, 0), (5, 1), (6, 1), (4, 2), (6, 2), (5, 2), (6, 3), (2, 4), (3, 5), (2, 5), (4, 5)}


def flag(b, damaged):
    c, s = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
    rows = 6
    step = FLAG_LONG / STRIPS
    for side in (-1, 1):
        grid, torn = {}, {(i + k, j + m) for i, j in MISSING for k in (0, 1) for m in (0, 1)}

        def vert(i, j):
            if (i, j) not in grid:
                u, d, down = 0.026 + i * step, side * 0.006, FLAG_HIGH * j / rows
                if damaged and i and (i, j) in torn:  # ragged, not cut along the squares
                    u += 0.055 * math.sin(7.3 * i + 3.1 * j)
                    down += 0.050 * math.sin(4.7 * i + 9.2 * j)
                z = FLAG_TOP - 0.06 * i / STRIPS - down
                grid[i, j] = b.bm.verts.new((POLE[0] + u * c - d * s, POLE[1] + u * s + d * c, z))
            return grid[i, j]

        for i in range(STRIPS):
            b.bone = f"strip {i}"
            for j in range(rows):
                if damaged and (i, j) in MISSING:
                    continue
                piece = [vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j)]
                # Torn edges run across the squares.
                if damaged and (i + 1, j) in MISSING and (i, j + 1) in MISSING:
                    piece.pop(2)
                elif damaged and (i + 1, j) in MISSING and (i, j - 1) in MISSING:
                    piece.pop(3)
                b.face(piece if side < 0 else piece[::-1], "cloth")


def flag_joints():
    c, s = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
    step = FLAG_LONG / STRIPS
    return {f"strip {i}": (f"strip {i - 1}" if i else None, (POLE[0] + (0.026 + i * step) * c, POLE[1] + (0.026 + i * step) * s, FLAG_TOP - 0.4)) for i in range(STRIPS)}


WAVE_BACK = 2.0  # the cloth swings back from its place, so that it is never seen wider than at rest


def wave(t):
    """A bend that runs outwards along the cloth."""
    pose = {}
    for i in range(STRIPS):
        phase = math.tau * (t - i * 0.13)
        pose[f"strip {i}"] = ((0, 0, 0), (2.0 * math.sin(phase + 0.8) * (i > 0), 0, (4 + 2.4 * i) * math.sin(phase) - WAVE_BACK))
    return pose


LOOPS = {"flag": (flag_joints(), {"wave": (28 / 15, wave)}, "ACTIVE", False), "flag_damaged": (flag_joints(), {"wave": (28 / 15, wave)}, "ACTIVE", False)}


def shape(b, variant):
    if variant.startswith("flag"):
        flag(b, variant == "flag_damaged")
    else:
        body(b, variant == "damaged")


def lights(b, damaged):
    for row, (x, y, z) in enumerate(LAMPS):
        b.glow((x, y - 0.022, z - 0.004), (0.25, -1, 0.2), 0.28, 0.24, row)
    if not damaged:
        x, y, z = MAST_LAMP
        b.glow((x + 0.070, y - 0.070, z), (0.7, -0.7, 0.3), 0.26, 0.24, 1)


def grow(start, end):
    """Unfolds from flat on the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    zero = (0, 0, 0.02)
    return 20, {
        "pad": Bone((0, 0, 0), disc(1, 3.2)), "front long": Bone(zero, grow(3, 8)), "back long": Bone(zero, grow(5, 9)), "front short": Bone(zero, grow(8.6, 11.5)),
        "back short": Bone(zero, grow(10.5, 13.5)), "ramp": Bone((0, -1.4, 0.02), grow(8, 10.5)), "ramps": Bone((0, -1.4, 0.02), grow(9.5, 13)), "tube 1": Bone((-0.88, 0, 0.02), grow(12.8, 14.6)),
        "tube 2": Bone((0.86, 0, 0.02), grow(13.8, 15.6)), "mast": Bone((0, 0, 0), late(2.0, 6.5, 9.5)), "mast2": Bone((0, 0, 0), late(0.95, 9, 11)),
        "pole": Bone((0, 0, 0), late(3.02, 9.5, 13))}


def eagle(size=512):
    """The dark parts of GDI's sign: the disc without its light fields."""
    from paint_lib import gdi_disc, gdi_emblem

    return gdi_disc(size) * (1 - gdi_emblem(size))


# --- Paint -----------------------------------------------------------------------------------------------------------------
# Only materials, plates and places of dirt; the recipes are in materials.py, the rules in TEXTURING.md. The accent of the barracks is
# worn red primer: in the gap between the halls, round the slots, the owner's panels and the points.


def on_wall(name, p):
    """Along and up the sloping south wall of a hall, 0 to 1."""
    (fs, rs, _, _), (x0, x1), (fx0, fx1), _ = HALLS[name]
    a0, a1, c0, c1 = fx0 + 0.012, x0 + OVER, fx1 - 0.012, x1 - OVER
    v = (p[:, 2] - LIP) / (EAVE + 0.01 - LIP)
    left, right = mix(a0, a1, v), mix(c0, c1, v)
    return (p[:, 0] - left) / (right - left), v


def of_hall(t, name):
    """The texels of one hall."""
    import numpy as np

    (fs, _, _, fn), _, (fx0, fx1), tip = HALLS[name]
    x, y = t.p[:, 0], t.p[:, 1]
    return (y > fs - 0.05) & (y < fn + 0.03) & (x > fx0 - 0.03) & (x < (tip[0] if tip else fx1) + 0.03) & np.ones(len(x), bool)


def strong(t, sel, name, tone, much=1.0, rough=0.85, turn=0):
    """Coat that has to keep its colour in the game: laid on after finish(), without dirt or ink, matt, so that the sky does not wash it
    out, and with little occlusion."""
    import materials as m
    import numpy as np

    m.coat(t, sel, name, tone)
    m.retint(t, sel, turn, much)
    t.rough[sel], t.metal[sel] = rough, 0
    t.ao[sel] = np.maximum(t.ao[sel], 0.85)


def scratches(t, sel, seed, colour, weight, crowd=0.52):
    """Fine scratches of 4 to 12 cm in three directions, in clusters. crowd: from which value of the noise on; higher is fewer."""
    import materials as m
    import numpy as np
    from paint_lib import mix as blend, noise, step

    p, (u, v) = t.p[sel], m.flat(t, sel)
    w = np.zeros(len(u), np.float32)
    for k, angle in enumerate((12, -38, 74)):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        q = np.stack([(u * c + v * s) * 11, (v * c - u * s) * 95, u * 0], 1).astype(np.float32)
        w = np.maximum(w, step(0.690, 0.725, noise(q, 1, 2, seed + k)) * step(crowd, crowd + 0.05, noise(p, 3.2, 3, seed + 10 + k)))
    t.col[sel] = blend(t.col[sel], m.P[colour], weight * w)
    t.h[sel] -= 0.001 * w


def old_red(t, sel, seed=0, high=EAVE, sound=0.0):
    """The one red of the building, as old paint on steel: faded in fields, scaled off to the brown coat below, scratched, bare at the
    worst spots, with dirt that has run down from the roof. high: where the streaks start; sound: above 0 more of
    the paint is left."""
    import materials as m
    import numpy as np
    from paint_lib import mix as blend, noise, step

    strong(t, sel, "gdi_red", -4)
    m.darken(t, sel, 9.0 * (t.n[sel, 1] < -0.5))  # the south walls stand in full sun and would look like another red
    m.retint(t, sel, to=(35, 36))
    p, (u, _) = t.p[sel], m.flat(t, sel)
    q = p + 0.05 * np.stack([noise(p, 9, 3, 80 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    faded = step(0.50, 0.60, noise(q, (3.4, 3.4, 5), 4, 83 + seed))
    m.darken(t, sel, -5 * faded + 7 * step(0.50, 0.60, noise(q, 4.5, 4, 84 + seed)))
    m.retint(t, sel, to=(46, 22), w=(0.5 * faded).astype(np.float32))
    # Scaled off, more of it low down and under the eaves.
    n = 0.62 * noise(q, (6, 6, 8), 4, 85 + seed) + 0.38 * noise(q, 24, 3, 86)
    n = n + 0.05 * step(0.22, 0.10, p[:, 2]) + 0.03 * step(high - 0.10, high, p[:, 2])
    off = step(0.553 + sound, 0.566 + sound, n)
    under = m.shade(np.broadcast_to(m.P["gdi_brown"], (len(p), 3)), -13 + 12 * (noise(p, 14, 3, 87) - 0.5))
    t.col[sel] = blend(t.col[sel], under, 0.92 * off)
    t.h[sel] -= 0.002 * off
    lane = np.stack([u * 13, p[:, 2] * 0.9, u * 0], 1).astype(np.float32)
    long = 0.10 + 0.50 * noise(lane * np.array((1, 0, 0), np.float32), 1, 2, 88 + seed)
    m.darken(t, sel, 11 * step(0.52, 0.62, noise(lane, 1, 3, 89 + seed)) * step(long, long * 0.2, high - p[:, 2]))
    scratches(t, sel, 90 + seed, "steel_dark", 0.38, 0.52)
    bare = step(0.640 + sound, 0.655 + sound, n) * step(0.50, 0.56, noise(p, 30, 2, 94))
    t.col[sel] = blend(t.col[sel], m.P["machinery"], 0.6 * bare)
    m.bared(t, sel, 0.40 * bare)
    t.rough[sel] = np.where(bare > 0.3, 0.55, np.maximum(t.rough[sel], 0.8))


def bolts(t, sel, u, v, at, size=0.026):
    """Single bolt heads in a dirty ring: at = [(u, v)]. Two or four at a plate, never a row round everything."""
    import materials as m
    import numpy as np
    from paint_lib import step

    for x, y in at:
        d = np.hypot(u - x, v - y)
        m.darken(t, sel, 20 * step(size * 0.95, size * 0.55, d) * step(size * 0.30, size * 0.45, d) + 7 * step(size * 0.45, size * 0.3, d))
        t.h[sel] += 0.006 * step(size * 0.55, size * 0.35, d)


# Plates of the roofs (x, x, y, y) and of the south walls (along from the left end, up from the foot; metres).
ROOF_PLATES = {
    "front short": [(-9, 9, -9, 9, "khaki"), (-9, -1.13, -0.70, 9, "drab"), (-1.02, 9, -9, -0.83, "khaki", 2), (-1.13, -0.98, -0.60, 9, "dirty", 4), (-0.98, -0.72, -0.62, 9, "ochre"), (-0.86, -0.63, -1.02, -0.70, "cream"),
                    (-1.12, -0.94, -0.99, -0.88, "ochre", -3), (-1.46, -1.20, -0.62, -0.53, "sand"), (-1.12, -0.86, -9, -1.050, "cream", -3), (-1.10, -0.86, -0.735, -0.703, "sand", 2), (-0.632, -0.60, -0.98, -0.74, "sand")],
    "front long": [(-9, 9, -9, 9, "khaki"), (-9, 0.02, -9, -0.78, "drab"), (0.02, 0.28, -0.80, 9, "drab", 2), (0.66, 9, -9, -0.92, "dirty", 5), (0.70, 9, -0.60, 9, "khaki", 3), (0.22, 0.63, -1.00, -0.745, "cream"),
                   (0.30, 0.61, -0.745, -0.60, "ochre"), (-0.09, -0.03, -0.70, -0.52, "sand"), (-0.26, -0.17, -9, -0.96, "sand"), (0.28, 0.60, -1.082, -1.050, "sand", 3), (-0.10, 0.20, -1.075, -1.043, "cream", -2),
                   (0.678, 0.710, -0.88, -0.60, "cream", -4), (0.02, 0.28, -0.832, -0.80, "ochre", 2)],
    "back short": [(-9, 9, -9, 9, "khaki"), (-1.00, 9, 0.72, 9, "drab", 2), (-0.84, -0.70, 0.86, 1.02, "dirty", 5), (-1.40, -1.10, 0.52, 0.66, "cream", -3), (-0.98, -0.72, 0.61, 0.75, "ochre"), (-0.74, 9, 0.51, 0.60, "sand"),
                   (-1.10, -0.84, 0.91, 9, "cream"), (-1.42, -1.12, 1.05, 9, "ochre", -2), (-0.64, -0.608, 0.66, 0.96, "cream", -4), (-1.10, -0.84, 0.858, 0.890, "sand")],
    "back long": [(-9, 9, -9, 9, "khaki"), (-9, 0.00, 0.80, 9, "drab"), (0.44, 9, -9, 0.80, "drab", 3), (-0.12, 0.05, 0.94, 9, "dirty", 5), (0.00, 0.42, 0.56, 0.81, "cream"), (0.10, 0.40, 0.81, 0.95, "ochre"),
                  (-0.24, -0.15, 0.56, 0.76, "sand"), (0.30, 0.62, 1.050, 1.083, "sand", 3), (0.442, 0.474, 0.56, 0.84, "cream", -4), (-0.22, 0.04, 0.842, 0.874, "ochre", 2), (0.56, 0.70, 0.52, 0.60, "ochre", -3)]}
BLOCK_PLATES = {"front long": [(-9, 9, -9, 9, "khaki"), (-9, 0.90, -9, 9, "drab", -2), (1.14, 9, -1.04, -0.84, "cream", -2), (0.86, 1.04, -9, -0.98, "sand"), (1.16, 9, -0.62, 9, "ochre", -2)],
                "back long": [(-9, 9, -9, 9, "khaki", 2), (-9, 0.82, 0.70, 9, "dirty", 6), (0.84, 1.02, 0.98, 9, "cream", -2), (1.04, 9, 0.52, 0.68, "sand"), (1.06, 9, 0.90, 9, "drab")]}
WALL_LONG = 0.66  # from foot to eaves along the slope
WALL_PLATES = {
    "front short": [(-9, 9, -9, 9, "khaki"), (0.30, 0.72, 0.30, 9, "drab"), (-9, 0.24, 0.585, 9, "cream", -3), (0.62, 9, 0.585, 9, "sand", -2), (-9, 0.05, 0.10, 0.34, "drab"), (0.28, 0.345, 0.38, 0.585, "ochre"), (0.625, 0.69, 0.34, 0.585, "sand"),
                    (1.02, 9, 0.02, 0.30, "ochre", -3), (0.05, 0.30, -9, 0.058, "sand"), (0.46, 0.70, -9, 0.058, "cream", -4), (0.80, 1.02, 0.312, 0.36, "ochre")],
    "back short": [(-9, 9, -9, 9, "khaki"), (-9, 0.36, 0.585, 9, "sand"), (0.36, 0.60, 0.585, 9, "drab"), (0.60, 9, 0.585, 9, "cream", -3), (-9, 0.06, 0.14, 0.44, "ochre"), (0.30, 0.38, 0.26, 0.585, "sand", -2), (0.72, 0.80, -9, 0.34, "drab"),
                   (0.98, 9, 0.20, 0.50, "sand", -3), (0.10, 0.34, -9, 0.08, "cream", -4)],
    "back long": [(-9, 9, -9, 9, "khaki"), (0.66, 0.72, 0.585, 9, "drab"), (-9, 0.66, 0.585, 9, "cream", -3), (0.72, 1.06, 0.585, 9, "sand"), (0.60, 0.70, 0.10, 0.42, "ochre"), (0.29, 0.32, 0.34, 0.585, "sand"),
                  (1.02, 1.12, 0.30, 0.585, "sand", -3), (1.02, 1.12, -9, 0.30, "drab"), (1.40, 9, 0.05, 0.56, "cream", -5), (0.10, 0.44, 0.028, 0.053, "ochre")],
    "front long": [(-9, 9, -9, 9, "drab"), (-9, 0.10, 0.30, 0.48, "sand", -2), (0.05, 0.16, 0.02, 0.20, "ochre", -3), (0.22, 0.42, 0.07, 0.18, "cream", -5), (0.10, 0.34, 0.560, 0.590, "cream", -4),
                   (1.05, 9, -9, 9, "khaki", 6), (1.30, 9, 0.27, 9, "sand"), (1.38, 9, 0.05, 0.24, "cream", -4)]}
# What stands in the fields that are not the owner's: (hall, number of the field) -> plates, measured like those of the walls.
FIELD_PLATES = {
    ("front short", 0): [(-9, 9, -9, 9, "drab"), (-9, 9, 0.24, 9, "sand", -4), (-9, 0.20, -9, 0.115, "khaki", 2)],
    ("front short", 3): [(-9, 9, -9, 9, "khaki"), (0.50, 9, -9, 0.49, "cream", -6), (-9, 0.46, 0.53, 9, "drab", -3)],
    ("front short", 4): [(-9, 9, -9, 9, "drab"), (0.84, 9, 0.44, 9, "sand"), (0.70, 0.84, 0.36, 0.46, "ochre", -2)],
    ("back short", 0): [(-9, 9, -9, 9, "drab"), (0.17, 9, 0.20, 9, "ochre", -3)],
    ("back short", 2): [(-9, 9, -9, 9, "khaki"), (-9, 0.60, 0.36, 9, "sand", -2)],
    ("back short", 3): [(-9, 9, -9, 9, "khaki", -2), (0.90, 9, -9, 0.22, "sand", -4)],
    ("back long", 1): [(-9, 9, -9, 9, "khaki", 2), (0.17, 9, 0.47, 9, "sand"), (-9, 0.17, -9, 0.44, "drab", -4)],
    ("back long", 2): [(-9, 9, -9, 9, "drab"), (0.46, 9, -9, 0.50, "cream", -5)],
    ("back long", 3): [(-9, 9, -9, 9, "drab"), (0.86, 9, 0.30, 9, "ochre", -2), (-9, 0.86, 0.44, 9, "sand", -3)],
    ("back long", 4): [(-9, 9, -9, 9, "khaki"), (1.20, 9, 0.34, 9, "cream", -5), (-9, 1.34, 0.10, 0.20, "drab")]}
# Black holes and bolts of roofs and walls, in the same measures.
ROOF_HOLES = {"front short": [(-0.92, -0.80, 0.030)], "front long": [(0.14, -0.62, 0.040), (0.20, -0.67, 0.028)], "back short": [(-1.05, 0.84, 0.035)], "back long": [(0.09, 0.72, 0.045), (0.60, 0.92, 0.030)]}
ROOF_BOLTS = {"front short": [(-0.84, -0.99), (-0.655, -0.99), (-0.655, -0.73)], "front long": [(0.25, -0.97), (0.60, -0.97), (0.60, -0.775), (0.33, -0.63)], "back short": [(-1.07, 0.95), (-0.87, 0.95)],
              "back long": [(0.03, 0.59), (0.39, 0.59), (0.39, 0.78)]}
WALL_HOLES = {"front short": [(0.33, 0.605, 0.050), (0.70, 0.27, 0.030), (1.09, 0.33, 0.035)], "back short": [(0.36, 0.60, 0.050), (0.84, 0.37, 0.035)], "back long": [(0.665, 0.51, 0.045), (1.10, 0.60, 0.035)],
              "front long": [(0.17, 0.110, 0.035), (1.28, 0.50, 0.035)]}


def paint_roofs(t):
    """Dull large plates with groups of pale and ochre ones set into them, a vent with two dark panes on every hall, dark edges below."""
    import materials as m
    import numpy as np

    x, y, _ = t.p.T
    for i, (name, plates) in enumerate(ROOF_PLATES.items()):
        s = t["roof"] & of_hall(t, name)
        patchwork(t, s, x[s], y[s], plates, seed=3 + i)
        ragged_holes(t, s, x[s], y[s], ROOF_HOLES[name], i, run=0)
        bolts(t, s, x[s], y[s], ROOF_BOLTS[name])
        if name in BLOCK_PLATES:
            s = t["block"] & of_hall(t, name)
            patchwork(t, s, x[s], y[s], BLOCK_PLATES[name], seed=13 + i)
    s = t["fallen"]
    patchwork(t, s, *m.flat(t, s), [(-9, 9, -9, 9, "khaki"), (-0.40, 9, -9, 9, "drab"), (-0.20, 0.10, -9, 9, "sand")], seed=21)
    m.coat(t, t["eave"], "gdi_shade", -5)
    top = t.n[:, 2] > 0.9
    for name, cx, cy, part in (("front long", 1.05, -0.79, "block"), ("back long", 0.96, 0.80, "block"), ("front short", -1.30, -0.90, "roof"), ("back short", -1.28, 0.94, "roof")):
        s = t[part] & of_hall(t, name) & top
        long = part == "block"
        u, v = (y[s] - cy, x[s] - cx) if long else (x[s] - cx, y[s] - cy)
        frame = (-0.175, 0.175, -0.105, 0.105)
        patchwork(t, only(t, s, m.box(u, v, *frame, 0.03) > 0), *(c[m.box(u, v, *frame, 0.03) > 0] for c in (u, v)), [(*frame, "sand")], seed=31, dirt=0.8)
        m.raised(t, s, u, v, frame, 0, 0.012, 0.03, rim=0.02)
        for k in (-0.080, 0.080):
            w = m.hole(t, s, u, v, (k - 0.056, k + 0.056, -0.064, 0.064), "gap", 0.02, 0)
            t.ao[s] = np.minimum(t.ao[s], 1 - 0.8 * w)


def field_of(t, name, k):
    """One sunken field of a south wall: selection, and along and up the wall in metres."""
    u0, u1, v0, v1, _ = FIELDS[name][k]
    here = t["bay"] & of_hall(t, name) & (t.p[:, 1] < HALLS[name][0][1] + 0.1)
    u, v = on_wall(name, t.p[here])
    near = (u > u0 - 0.02) & (u < u1 + 0.02) & (v > v0 - 0.05) & (v < v1 + 0.02)  # the field lies 0.027 lower; its last texels count too
    return only(t, here, near), u[near] * wall_metres(name), (v[near] + 0.027) * WALL_LONG  # it lies 22 mm deeper, along the normal


def wall_metres(name):
    """Mean length of a south wall."""
    _, (x0, x1), (fx0, fx1), _ = HALLS[name]
    return (fx1 - fx0 + x1 - x0) / 2 - OVER - 0.012


def paint_walls(t):
    """The same patchwork on the south walls, whose sunken fields have pale worn frames; the red and the owner's colour follow in
    paint_colours()."""
    import materials as m

    m.coat(t, t["wall"], "gdi_main", -15)
    m.coat(t, t["plinth"], "gdi_dark", 3)
    south = t["wall"] & (t.n[:, 1] < -0.5)
    for i, (name, plates) in enumerate(WALL_PLATES.items()):
        s = south & of_hall(t, name)
        long = wall_metres(name)
        u, v = on_wall(name, t.p[s])
        patchwork(t, s, u * long, v * WALL_LONG, plates, seed=41 + i, tone=WALL_TONE, dirt=0.7)
        for k, (u0, u1, v0, v1, owners) in enumerate(FIELDS.get(name, ())):
            field, a, c = field_of(t, name, k)
            if owners:
                m.coat(t, field, "gdi_main", -18, k + 1)
            else:
                patchwork(t, field, a, c, FIELD_PLATES[name, k], seed=51 + 7 * i + k, tone=(WALL_TONE[0] - 1, WALL_TONE[1] - 1), dirt=0.6)
            rect = (u0 * long, u1 * long, v0 * WALL_LONG, v1 * WALL_LONG)
            framed_bay(t, s, field, u * long, v * WALL_LONG, a, c, rect, ("sand", "khaki", "cream", "sand", "ochre")[(k + i) % 5], WALL_TONE[1] - 2, 0.028, 0 if owners else 0.050, k + 5 * i, None if owners else 14)
        ragged_holes(t, s, u * long, v * WALL_LONG, WALL_HOLES[name], 7 + i)
    m.coat(t, t["frame"], "gdi_main", 2)


WALL_TONE = (-10, 0)  # the walls lean to the sun, which would lift the dull plates to the level of the roofs


def paint_colours(t, damaged):
    """What the eye goes to: dark red between the halls, between the slots and at the upper right of the points; gold."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    worn = lambda sel: m.darken(t, sel, 3.5 * step(0.54, 0.64, noise(t.p[sel], (17, 17, 4), 4, 61)))  # noqa: E731  (rain on the gold, no blotches)
    old_red(t, t["red"])
    s = (t["wall"] | t["plinth"]) & of_hall(t, "front short") & (y < -1.0)
    u, _ = on_wall("front short", t.p[s])
    old_red(t, only(t, s, (u > 0.845) & (z[s] < 0.33) & (z[s] > 0.05)), 3)
    s = t["wall"] & of_hall(t, "front long") & (y < -1.0) & (x < PORTAL[0] + 0.05)
    u, v = on_wall("front long", t.p[s])
    m.darken(t, s, 7)
    band = only(t, s, (v > 0.50) & (v < 0.725) | (v > 0.89) & (x[s] > -0.08))
    old_red(t, band, 5, sound=0.035)
    m.retint(t, band, strong=1.35)  # small and in full sun, which bleaches it
    # Olive-black frames of the two slots.
    v = v * 0.66
    for _, _, v0, v1 in SLOTS:
        one = only(t, s, np.abs(v - (v0 + v1) * 0.33) < (v1 - v0) * 0.33 + 0.022)
        m.coat(t, one, "gdi_shade", -6)
        m.retint(t, one, to=(98, 13))
    m.coat(t, t["slot"], "gap", -4)
    t.ao[t["slot"]], t.rough[t["slot"]] = 0.05, 1
    lip = t["slot"] & (t.n[:, 1] > 0.3)  # the lower side of the slot catches light: that shows how deep it is
    m.coat(t, lip, "gdi_olive", -6)
    t.ao[lip] = 0.7
    old_red(t, t["rail"] & (x < RAMP[0] + 0.06) & (y > -1.84), 7)
    for name, all_ in FIELDS.items():
        for k, (_, _, v0, _, owners) in enumerate(all_):
            if owners:
                sel = field_of(t, name, k)[0]
                low = name == "front short" and v0 < 0.3
                strong(t, sel, "team", GOLD[1] - 7 * low, rough=0.95 if low else 0.8)  # the large one leans to the sun
                worn(sel)
                scratches(t, sel, 100, "gdi_shade", 0.22, 0.55)
    s = t["ramp"]
    strong(t, s, "team", GOLD[2], rough=0.5)
    way = np.hypot(y[s] + 1.17, z[s] - 0.505)
    m.darken(t, s, 6 * step(0.0, 0.10, np.abs((way / 0.10) % 1 - 0.5) - 0.30))
    t.h[s] += 0.010 * step(0.0, 0.10, 0.30 - np.abs((way / 0.10) % 1 - 0.5))
    # The points: cloth over ribs, up to the frame.
    s = t["canvas"]
    t.h[s] = 0
    strong(t, s, "team", GOLD[0], rough=0.62)
    p = t.p[s]
    ribs = np.full(len(p), 9.0)
    for name in ("front long", "back long"):
        (fs, rs, rn, fn), (_, x1), (_, fx), tip = HALLS[name]
        c = [np.array(q, np.float32) for q in ((fx, fs, LIP), (*tip, LIP), (fx, fn, LIP), (x1 - OVER, rs + OVER, EAVE), (x1 - OVER, rn - OVER, EAVE))]
        for a, b in ((mix(c[0], c[1], 0.36), c[3]), (mix(c[0], c[1], 0.68), c[3]), (mix(c[0], c[3], 0.42), mix(c[1], c[3], 0.42)), (mix(c[3], c[4], 0.5), c[1]), (mix(c[1], c[3], 0.5), mix(c[1], c[4], 0.5)), (mix(c[1], c[2], 0.5), c[4])):
            k = np.clip((p - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            d = np.linalg.norm(p - a - k[:, None] * (b - a), axis=1)
            ribs = np.minimum(ribs, np.sqrt(np.maximum(d**2 - 0.016**2, 0)))  # the cloth lies that far behind these lines
    t.h[s] += 0.030 * step(0.16, 0.02, ribs)  # drawn tight over the ribs, sagging between them
    m.darken(t, s, 8 * step(0.026, 0.012, ribs) + 4 * step(0.02, 0.16, ribs) - 3)
    worn(s)
    for name in ("front long", "back long"):
        (fs, _, _, fn), _, _, tip = HALLS[name]
        s = t["canvas frame"] & of_hall(t, name) & (x > 1.15)
        p = t.p[s]
        # Red above a torn edge, each point with its own: long tongues in front, small ragged bites at the back.
        front = name == "front long"
        up = (p[:, 2] - LIP) / (EAVE - LIP) + 0.75 * (p[:, 1] - tip[1]) / (fn - fs) * 2
        if front:
            up = up + 1.1 * (noise(p, (9, 9, 3), 3, 51) - 0.5) + 0.35 * (noise(p, 24, 3, 52) - 0.5)
        else:
            up = up + 0.9 * (noise(p, (4, 4, 7), 4, 57) - 0.5) + 0.55 * (noise(p, 17, 3, 58) - 0.5)
        level = POINT_RED[name] - (0.27 if damaged and not front else 0)
        # Brown undercoat shows in places along the tear; without it red and gold mix to purple between two texels.
        m.coat(t, only(t, s, up > level - 0.012 - 0.25 * np.maximum(noise(p, 13, 3, 60) - 0.52, 0)), "gdi_brown", -12)
        old_red(t, only(t, s, up > level), 9 if front else 12, sound=0.02)
    old_red(t, t["backing"], 14, sound=0.03)


# Lightness and strength of the accents, measured in the game picture against the sprite.
GOLD = (1, -8, -1)  # points, wall fields, ramp
POINT_RED = {"front long": 0.63, "back long": 0.56}


# Along Y and up; the light ones are the caps of the cheeks and a mended piece at their lower end.
CHEEK_PLATES = ([(-9, 9, -9, 9, "khaki"), (-9, -1.78, -9, 9, "sand"), (-1.52, -1.36, -9, 9, "ochre", -3)], [(-9, 9, -9, 9, "drab", 2), (-1.86, -1.62, -9, 9, "cream", -4), (-1.36, 9, -9, 9, "sand", -4)])


def paint_portal(t):
    """Cheeks with light tops, worn steps, the plain grey door with cut corners, the ramp."""
    import materials as m
    import numpy as np

    x, y, z = t.p.T
    for x0, seed in ((PORTAL[0], 71), (PORTAL[1] - CHEEK, 72)):
        s = t["cheek"] & (np.abs(x - x0 - CHEEK / 2) < CHEEK)
        patchwork(t, s, y[s], z[s], CHEEK_PLATES[seed == 72], seed=seed, tone=(-3, -1))
    m.coat(t, t["stairs"], "gdi_main", 4)
    m.coat(t, t["stairs"] & (np.abs(t.n[:, 1]) > 0.5), "gdi_shade", 0)
    s = t["rail"]
    patchwork(t, s, y[s], x[s], [(-9, 9, -9, 9, "khaki", -2), (-1.90, -1.80, -9, 0.98, "cream", -2), (-9, -1.90, 0.94, 9, "ochre"), (-1.62, -1.40, 1.05, 9, "sand")], seed=73)
    m.coat(t, t["ramp"], "gdi_main", 0)


def paint_door(t):
    """The lightest patch of the front: after finish(), as the portal is too narrow for ink."""
    import materials as m
    from paint_lib import step

    s = t["door"]
    m.coat(t, s, "gdi_shade", 0)
    u, v = t.p[s, 0] - sum(PORTAL) / 2, t.p[s, 2]
    d = m.box(u, v, -0.165, 0.165, 0.200, 0.600, 0.10)
    one = only(t, s, d > 0)
    m.coat(t, one, "steel_light", 2)
    t.metal[one], t.rough[one], t.ao[s] = 0, 0.6, 1
    t.h[s] += 0.02 * step(0.0, 0.01, d)
    s = t["lamp"]  # dark at rest: only the running light shows the lamps
    m.coat(t, s, "gdi_shade", -4)
    t.rough[s], t.metal[s] = 0.5, 0


def paint_bridges(t):
    """Dark grey sheets between pale blue-grey hoops, each hoop with a broken black slot round its middle; the cradle in worn mustard."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    s = t["tube hoop"]
    p = t.p[s]
    hoop = t["hoop"][s]
    m.coat(t, t["tube"], "steel_dark", -20)
    m.coat(t, t["hoop"], "steel", -10)
    m.retint(t, t["tube"], to=(268, 3))
    m.retint(t, t["hoop"], to=(262, 6))
    t.metal[s], t.rough[s] = 0, 0.62
    x0 = np.where(p[:, 0] < 0, *TUBES)
    a = np.degrees(np.arctan2((p[:, 2] - ARCH[0]) / ARCH[2], (p[:, 0] - x0) / ARCH[1]))
    off = np.min([np.abs(p[:, 1] - c) for c in HOOPS], axis=0)
    # Slots: 27 of every 36 degrees.
    slot = hoop * step(0.0105, 0.0075, off) * step(0.39, 0.36, np.abs((a / 36) % 1 - 0.5))
    m.darken(t, s, 46 * slot)
    t.h[s] -= 0.008 * slot
    # Sheets: a dark line where a hoop sits on them, one lap joint at every eighth of the round, dents and rain from the crown down.
    m.darken(t, s, ~hoop * 16 * step(HOOP + 0.018, HOOP + 0.002, off) + 5 * hoop * step(HOOP - 0.013, HOOP - 0.009, off))
    joint = ~hoop * step(1.6, 0.8, np.abs((a / 45 + 0.5) % 1 - 0.5) * 45)
    m.darken(t, s, 8 * joint)
    t.h[s] -= 0.003 * joint
    lane = noise(np.stack([p[:, 1] * 26, a / 60, 0 * a], 1).astype(np.float32), 1.0, 3, 32)
    m.darken(t, s, 9 * step(0.50, 0.68, lane) - 7 * step(0.60, 0.72, noise(p, 13, 3, 34)))
    m.smudge(t, s, "rust", 0.30 * step(0.60, 0.70, noise(p, (7, 16, 7), 4, 35)))
    # Dark where the arch dives into its cradle and under the eaves.
    m.darken(t, s, 26 * step(0.42, 0.27, p[:, 2] + 0.05 * (noise(p, 8, 2, 33) - 0.5)))
    s = t["cradle"]
    m.coat(t, s, "gdi_main", -6)
    m.darken(t, s, 12 * step(0.55, 0.70, noise(t.p[s], (6, 6, 3), 3, 36)) - 6 * step(0.300, 0.315, t.p[s, 2]))


def paint_steel(t):
    """Masts and poles are dark, their heads neutral grey."""
    import materials as m

    paint_bridges(t)
    m.coat(t, t["steel"], "steel_dark", 14)
    m.coat(t, t["pole"], "machinery", 0)


def paint_pad(t, damaged):
    """Bare concrete; a little dirt of boots in front of the stairs and between the halls."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    s = t["pad"]
    m.concrete(t, s)
    m.darken(t, s & (t.n[:, 2] < 0.9), 14)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    e = np.array(PAD, np.float32)
    rim = np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    m.concrete(t, s, rim)
    m.retint(t, s, 6, 0.60)
    m.darken(t, s, 5)
    m.smudge(t, s, "mud", 0.15 * step(0.0, 0.05, v) * step(0.20, 0.10, v) * step(0.34, 0.56, noise(p, 3.0, 4, 41)))
    m.smudge(t, s, "mud", 0.30 * step(-1.45, -1.60, v) * step(0.40, 0.60, noise(p, 3.4, 4, 42)))
    t.n[s], t.edge[s], t.bend[s] = (0, 0, 1), 0, 0
    # The pad lies bare during the buildup: no shade of what does not stand there yet.
    t.ao[s] = 1 if not damaged else np.maximum(t.ao[s], 0.6)


def paint_flag(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, stamp, step

    p, n = t.p, t.n
    s = t["cloth"]
    c, k = math.cos(math.radians(FLAG_YAW)), math.sin(math.radians(FLAG_YAW))
    u = ((p[:, 0] - POLE[0]) * c + (p[:, 1] - POLE[1]) * k - 0.026) / FLAG_LONG
    v = 1 - (FLAG_TOP - 0.06 * u - p[:, 2]) / FLAG_HIGH
    m.coat(t, s, "team", -17)
    t.h[s] = 0
    t.rough[s], t.team[s] = 0.92, 1
    q = np.stack([u * 1.2 + 0.35 * v, v * 0.3, u * 0], 1).astype(np.float32)
    m.darken(t, s, 10 * (noise(q, (9, 5, 1), 3, 4) - 0.5) + 7 * step(0.55, 0.75, noise(p, 5, 4, 6)))
    m.darken(t, s, 8 * step(0.45, 0.70, noise(np.stack([u * 6, v * 1.3, u * 0], 1).astype(np.float32), 3, 4, 8)) * step(0.2, 0.9, 1 - v))
    hem = np.minimum(np.minimum(u * FLAG_LONG, (1 - u) * FLAG_LONG), np.minimum(v, 1 - v) * FLAG_HIGH)
    m.darken(t, s, 7 * line(hem[s] - 0.035, 9, 0.012))
    # The emblem in dark; on the far side it is turned round so that it reads right there too.
    way = np.where(n[:, 0] * k - n[:, 1] * c > 0, 1.0, -1.0)
    size = 0.72
    mark = stamp(eagle(), 0.5 + way * (u - 0.44) * FLAG_LONG / size, 0.5 + (v - 0.5) * FLAG_HIGH / size)
    faded = mark * (0.95 - 0.30 * step(0.60, 0.78, noise(p, 9, 4, 9)))
    t.col[:] = mix(t.col, m.P["gap"], faded)
    t.team *= 1 - faded
    if variant == "flag_damaged":
        burnt = step(0.55, 0.95, u + 0.45 * (noise(p, 7, 4, 5) - 0.5)) * 0.65
        m.smudge(t, s, "soot", burnt)


def crack_lines(outline, seed):
    """Cracks that leave the corners of a hole outwards and fork: [(from, to, width at both ends)] in the plane of its outline."""
    import numpy as np

    rng = np.random.default_rng(seed)
    pts = np.array(outline, float)
    middle, lines = pts.mean(0), []

    def run(at, angle, long, wide, forks):
        count = max(2, round(long / 0.07))
        for i in range(count):
            angle += rng.uniform(-0.55, 0.55)
            to = at + long / count * np.array((math.cos(angle), math.sin(angle)))
            lines.append((at, to, wide * (1 - i / count), wide * (1 - (i + 1) / count) + 0.001))
            at = to
            if forks and i == count // 2 - 1:
                run(at, angle + rng.choice((-1, 1)) * rng.uniform(0.7, 1.1), long * 0.45, wide * 0.6, False)

    for i, p in enumerate(pts):
        before, after = pts[i - 1], pts[(i + 1) % len(pts)]
        if np.linalg.norm(p - middle) > np.linalg.norm((before + after) / 2 - middle) and rng.random() < 0.75:
            away = p - middle
            run(p, math.atan2(away[1], away[0]) + rng.uniform(-0.4, 0.4), rng.uniform(0.14, 0.30), rng.uniform(0.007, 0.011), True)
    return lines


def paint_damage(t):
    """Burnt and cracked round the holes only; the rest stays as in the whole building. Cloth tears, it does not crack."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    s = t["inner"]
    m.coat(t, s, "gap", 0)
    m.darken(t, s, -9 * step(0.50, 0.68, noise(t.p[s], 3.5, 4, 12)))
    s = t["torn"]
    m.coat(t, s, "steel_dark", -20)
    m.smudge(t, s, "rust", 0.40 * step(0.50, 0.64, noise(t.p[s], 3.5, 4, 9)))
    s = t["torn"] & (t.p[:, 2] < 0.06)
    m.coat(t, s, "concrete", -8)
    s = t["beam"]  # charred, bare metal where the skin has come off
    m.coat(t, s, "gap", 2)
    p = t.p[s]
    m.bared(t, s, 0.55 * step(0.60, 0.66, noise(p, (11, 11, 7), 4, 11)))
    m.smudge(t, s, "rust", 0.35 * step(0.55, 0.66, noise(p, 5, 3, 15)))
    t.rough[s] = 0.85
    s = t["debris"]
    m.coat(t, s, "concrete", -12)
    m.retint(t, s, strong=0.35)
    m.darken(t, s, 16 * step(0.45, 0.62, noise(t.p[s], 7, 3, 16)))
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    dry = t["roof block eave wall bay plinth"]
    x, y, z = t.p.T
    bridge = t["torn"] & (np.abs(x - TUBES[1]) < 0.34) & (np.abs(y - 0.05) < 0.36) & (z < 0.60)
    for name in HALLS:
        # Soot, hall by hall: a gap stops the fire.
        s = t["roof block eave wall bay red frame canvas"] & of_hall(t, name)
        holes = t["torn"] & ~bridge & of_hall(t, name) & (z > 0.2)
        d = np.minimum(cKDTree(t.p[holes][::5]).query(t.p[s], distance_upper_bound=0.5, workers=8)[0], 9)
        flat_ = t["roof block"][s]
        d = d * np.where(t["canvas frame red"][s], 4.0, np.where(flat_, 1.0, 1.7)) + 0.16 * (noise(t.p[s], 6, 4, 13) - 0.5)
        m.smudge(t, s, "soot", 0.85 * step(0.20, 0.02, d) * np.where(t.team[s] > 0.5, 0.6, 1))
    s = t["tube hoop"] & (x > 0)  # round the hole in the right bridge
    d = np.minimum(cKDTree(t.p[bridge]).query(t.p[s], distance_upper_bound=0.4, workers=8)[0], 9)
    m.smudge(t, s, "soot", 0.85 * step(0.16, 0.02, d + 0.12 * (noise(t.p[s], 9, 4, 17) - 0.5)))
    s = t["fallen"]
    m.smudge(t, s, "soot", 0.75 * step(0.30, 0.50, noise(t.p[s], 4, 4, 14)))
    way = np.array(DOWN)
    for i, (bone, parts, _, level, outline) in enumerate(BITES):
        if parts:  # cloth and bridge tear
            continue
        s = t["pad"] if bone == "pad" else dry & of_hall(t, bone) & (t.team < 0.5) & (np.abs(t.n[:, 0]) < 0.8)
        p = t.p[s]
        q = p[:, :2] - way[:2] * (p[:, 2:] - level)
        mask = np.zeros(len(p))
        for a, b, w0, w1 in crack_lines(outline, i + 3):
            near = np.flatnonzero((np.abs(q - (a + b) / 2) < np.linalg.norm(b - a) / 2 + 0.02).all(1))
            k = np.clip((q[near] - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            d = np.linalg.norm(q[near] - a - k[:, None] * (b - a), axis=1)
            w = mix(w0, w1, k)
            mask[near] = np.maximum(mask[near], step(w + 0.002, w - 0.002, d))
        m.darken(t, s, 24 * mask)
        t.h[s] -= 0.002 * mask
        t.rough[s] = np.maximum(t.rough[s], 0.8 * mask)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    if variant.startswith("flag"):
        return paint_flag(t, variant)
    damaged = variant == "damaged"
    # Parts that come later in the buildup must not leave their shade behind: under the masts and where the tubes meet the walls.
    x, y, z = t.p.T
    for a, b in (MAST, MAST2):
        t.ao[t["roof"] & (np.hypot(x - a, y - b) < 0.22)] = 1
    tubes = np.min([np.abs(x - at) for at in TUBES], axis=0) < 0.46
    s = t["wall bay plinth eave red"] & tubes & (np.abs(y - 0.05) < 0.62)
    t.ao[s] = np.maximum(t.ao[s], 0.9)
    s = t["wall plinth"] & (y < -1.0) & (x > PORTAL[0] - 0.12) & (x < RAMP[1] + 0.12)  # stairs and ramp come later too
    t.ao[s] = np.maximum(t.ao[s], 0.9)
    # Nor their ink in the corners (finish() draws it round every crease).
    t.bend[t["tube hoop cradle"]] = 0
    t.bend[t["steel roof"] & (z < ROOF + 0.05) & (np.min([np.hypot(x - a, y - b) for a, b in (MAST, MAST2)], axis=0) < 0.25)] = 0
    t.bend[t["cheek rail stairs ramp wall plinth"] & (np.abs(y - mix(FRONT[0] + 0.015, FRONT[1] + OVER, (z - LIP) / (EAVE + 0.01 - LIP))) < 0.05)] = 0
    t.bend[t["frame plinth"] & (z < LIP + 0.05)] = 0  # the ink would come and go there: a row of teeth
    t.ao[t["bay"]] = np.maximum(t.ao[t["bay"]], 0.7)
    paint_roofs(t)
    paint_walls(t)
    paint_portal(t)
    paint_steel(t)
    paint_pad(t, damaged)
    paint_ = t["roof block wall bay frame cheek stairs plinth rail fallen"]
    m.flakes(t, paint_ & ~t["wall bay"], size=0.5)  # not along the fields of the walls, they would get a light outline
    m.chips(t, t["roof block cheek"] & (z > 0.2), size=0.5)
    s = t["wall bay"] & (y < 0.6)
    m.smudge(t, s, "primer", 0.35 * step(0.735, 0.745, noise(t.p[s], (9, 9, 14), 5, 72) + 0.10 * noise(t.p[s], 1.7, 2, 73)))
    s = t["wall bay plinth frame cheek"]
    scratches(t, s, 110, "gdi_sand", 0.26, 0.52)
    scratches(t, s & ~t["cheek"], 120, "gdi_shade", 0.34, 0.52)
    s = t["wall bay"]
    m.runs(t, s, m.flat(t, s)[0] * 2.2, z[s] * 1.5, (EAVE - z[s]) * 1.5, 0.45)
    p = t.p[s]
    m.darken(t, s, 6 * step(0.56, 0.60, 0.6 * noise(p, (8, 8, 16), 3, 74) + 0.4 * noise(p, 34, 2, 75)))  # scuffs of a hand's size
    m.rubbed(t, t["pole eave"])
    m.foot(t, t["wall bay plinth frame cheek stairs rail"], SLAB, 0.25)
    m.grime(t, paint_, 0.55)
    m.contact(t, ~t["lamp pad"], 0.35)
    m.coat(t, t["inner"], "gap", -4)
    m.finish(t, ~t["pad lamp torn inner beam tube hoop debris"], 0.6)  # small halls: the ink of a big building would fill their walls
    m.retint(t, t["steel pole"], to=(100, 2))
    m.retint(t, t["steel"], to=(280, 4))  # neutral grey
    s = t["wall bay plinth cradle frame"]
    t.rough[s] = np.clip(t.rough[s] + 0.22, 0.60, 0.9)  # sloping towards the sun: glossy walls turn white and grey
    paint_door(t)
    paint_colours(t, damaged)
    m.flakes(t, t["ramp"], k=0.5, size=0.5)
    if damaged:
        paint_damage(t)
