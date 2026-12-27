"""GDI War Factory (GAWEAP), 4x3 cells. Vehicles leave towards +X.

The shapes are those of the clay in gdi_war_factory_clay.json: every solid with its corners and sides, every pipe, lamp and fan
as a middle line with a radius. shape() takes them as they are and only leaves out what nobody sees, hollows the hall and
opens the door side. Plates, seams, slats, windows, louvres, bolts, fan blades and wear are painted: colour, height and
light edges (see the helpers under "Paint"). Extra meshes: three red lamps and the inside of the hall.
The door is a model of its own: three curved leaves slide into each other under the deck and take the slats below them
along, so the way out is as wide as the drum and 1.29 m high."""
import json
import math
import os

from buildup_poses import Bone, late, mix, ramp
from gdi_construction_yard import holed, prune, ragged, solid, unroll

NAME = "gdi_war_factory"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_war_factory_art.tres"
SIZE = {"": 2048, "damaged": 2048, "door": 512}
VARIANTS = ("", "damaged", "door")
PARTS = ["roof", "slope", "annex", "hopper", "cheek", "crate", "fanroof", "block", "wall", "mouth", "board", "deck", "header", "frame", "pipe",
         "foot", "floor", "notch", "ring", "fan", "lampbody", "lamp", "red", "inner", "hallfloor", "locker", "alcove", "door", "slat", "torn", "steel"]
BEVEL = 0.012
SHARP = 28.0

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gdi_war_factory_clay.json")) as _f:
    CLAY = json.load(_f)

Y0, Y1 = -1.08, 1.08  # the door
AX, AZ, R = -0.863, 0.60, 0.90  # axis and radius of the drum
WEST, BACK, FRONT, SOUTH, NORTH = -3.94, -2.39, -0.843, -1.365, 1.5  # rear edge of the building; the hall
HIGH, LOW, LIP = 1.71, 1.469, 1.503  # the two levels of the roof; lower edge of the wall over the door
CEILING = HIGH - 0.05  # of the hall
KNEE = (-1.634, 1.875)  # outer bend of the struts
STRUTS = {"Strut rear": (-2.39, -2.21), "Strut front": (-1.023, -0.843)}
LO, HI = (-2.705, 0.05), (-1.645, 1.576)  # the slats between the struts
SLOPE = math.hypot(HI[0] - LO[0], HI[1] - LO[1])
BAND = (0.56, 0.84)  # the lighter band across the slats
PIPE_X = -3.07
SLANT = ((-1.669, 1.17), (-1.365, 1.71))  # the slanted face of the high roof, (y, z)
FANS = [CLAY[f"Fan {i}"]["rings"] for i in (1, 2)]
LAMPS = [CLAY[f"Floodlight {i}"]["rings"] for i in range(1, 6)]
LEAVES, SLATS = 3, 4
SLAT = (AZ - 0.05) / SLATS
# The slats begin right below the lowest leaf and lean forward to the foot of the lower door. LAP: how far each one lies behind
# the one above; HANG: its height along the slope.
LEAN, SILL, LAP = 18.9, (AX + R - 0.020, AZ - 0.004), 0.006
HANG = (SILL[1] - 0.052 - SLATS * LAP * math.sin(math.radians(LEAN))) / math.cos(math.radians(LEAN)) / SLATS

CHASE = {"seconds": 3.6, "steps": 8, "row_delay": 1, "energy": 2.6, "warm": (0.9, 0.9, 0.85), "flash": (1.0, 1.0, 1.0), "pale": (0.9, 0.92, 1.0),
         "flare": (0.7, 0.75, 0.9), "deep": (0.4, 0.45, 0.6)}


def quad(b, pts, part, toward):
    """Face that looks along `toward`, whatever the order of its corners."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


def clay(b, name, part, bone=None, skip=None):
    """One solid of the clay. part and bone may be functions of the middle and the normal of a side; skip(middle, normal): True
    for sides to leave out. Edges sharper than 40 degrees become seams, so the arch of the cheeks unfolds in one piece."""
    from mathutils import Vector

    piece = CLAY[name]
    pts = [Vector(c) for c in piece["corners"]]
    verts = [b.bm.verts.new(p) for p in pts]
    sides = {}
    for side in piece["sides"]:
        normal = sum(((pts[i] - pts[side[0]]).cross(pts[j] - pts[side[0]]) for i, j in zip(side[1:], side[2:])), Vector()).normalized()
        middle = sum((pts[i] for i in side), Vector()) / len(side)
        if skip and skip(middle, normal):
            continue
        if bone:
            b.bone = bone(middle, normal) if callable(bone) else bone
        kind = part(middle, normal) if callable(part) else part
        b.face([verts[i] for i in side], kind)
        for i, j in zip(side, side[1:] + side[:1]):
            sides.setdefault(frozenset((i, j)), []).append((normal, kind))
    for edge, near in sides.items():
        if len(near) != 2 or near[0][1] != near[1][1] or near[0][0].angle(near[1][0]) > math.radians(40):
            b._seam(*(verts[i] for i in edge))
    for v in verts:
        if not v.link_faces:
            b.bm.verts.remove(v)


def piped(b, line, r, cap=False):
    """Pipe with a UV seam at every bend, so that the pieces between them unfold without overlapping."""
    segs, first = 14, len(b.bm.verts)
    b.tube(line, r, segs, "pipe", cap=cap)
    b.bm.verts.ensure_lookup_table()
    for k in range(1, len(line) - 1):
        ring = b.bm.verts[first + k * segs:first + (k + 1) * segs]
        for i in range(segs):
            b._seam(ring[i], ring[(i + 1) % segs])


def sheet(b, at, outline, toward, part, torn=()):
    """Flat piece with a free outline of (u, v), concave if need be; at the edges between the points numbered in `torn` it shows its
    thickness."""
    import numpy as np

    pts = [np.array(at(u, v), float) for u, v in outline]
    n = sum(np.cross(p - pts[0], q - pts[0]) for p, q in zip(pts[1:], pts[2:]))
    n /= np.linalg.norm(n)
    flip = np.dot(n, toward) < 0
    n = -n if flip else n
    verts = [b.bm.verts.new(p) for p in pts]
    b.face(verts[::-1] if flip else verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])
    mid = sum(pts[i] for i in torn) / len(torn)
    for i, j in zip(torn, torn[1:]):
        quad(b, [pts[i], pts[j], pts[j] - n * 0.06, pts[i] - n * 0.06], "torn", mid - (pts[i] + pts[j]) / 2)


def polar(r, a):
    return AX + r * math.cos(math.radians(a)), AZ + r * math.sin(math.radians(a))


def hall(b):
    """Two walls and the deck of the clay, open towards the door; inside a plain room. Nothing reaches into the way of the
    vehicles: |y| < 1.07."""
    b.bone = "hall"
    for name in ("Hall block", "High roof (L)"):
        clay(b, name, "wall", "hall", lambda m, n: m.x < BACK - 0.01 or n.x > 0.9 or n.z < -0.9 or n.z > 0.1)
    b.bone = "hall"
    quad(b, [(FRONT, SOUTH, LIP), (FRONT, NORTH, LIP), (FRONT, NORTH, HIGH), (FRONT, SOUTH, HIGH)], "header", (1, 0, 0))
    quad(b, [(FRONT, Y0, LIP), (FRONT, Y1, LIP), (FRONT - 0.09, Y1, LIP), (FRONT - 0.09, Y0, LIP)], "header", (0, 0, -1))
    b.bone = "deck"
    quad(b, [(BACK, SOUTH, HIGH), (FRONT, SOUTH, HIGH), (FRONT, NORTH, HIGH), (BACK, NORTH, HIGH)], "deck", (0, 0, 1))
    clay(b, "Cross bar", "frame")
    b.bone = "hall"
    back, front, w0, w1, z0, top = BACK + 0.02, -0.913, Y0 - 0.14, Y1 + 0.14, 0.05, CEILING
    quad(b, [(back, w0, z0), (back, w1, z0), (back, w1, top), (back, w0, top)], "inner", (1, 0, 0))
    quad(b, [(back, w0, z0), (front, w0, z0), (front, w0, top), (back, w0, top)], "inner", (0, 1, 0))
    quad(b, [(back, w1, z0), (front, w1, z0), (front, w1, top), (back, w1, top)], "inner", (0, -1, 0))
    quad(b, [(back, w0, top), (front, w0, top), (front, w1, top), (back, w1, top)], "inner", (0, 0, -1))
    quad(b, [(back, w0, z0 + 0.004), (front, w0, z0 + 0.004), (front, w1, z0 + 0.004), (back, w1, z0 + 0.004)], "hallfloor", (0, 0, 1))


def on(u, v, w):
    """Place on the slats: u is x, v the way up along the slope, w the height over it."""
    uy, uz = (HI[0] - LO[0]) / SLOPE, (HI[1] - LO[1]) / SLOPE
    return u, LO[0] + uy * v - uz * w, LO[1] + uz * v + uy * w


def slope(b, damaged):
    b.bone = "slope"
    slanted = lambda n: n.z > 0.3 and n.y < -0.3  # noqa: E731
    clay(b, "Slat face", lambda m, n: "slope" if slanted(n) else "board" if n.y < -0.9 or n.z > 0.9 else "wall", None,
         lambda m, n: damaged and slanted(n))
    if damaged:
        xa, xb = STRUTS["Strut rear"][1] - 0.02, STRUTS["Strut front"][0] + 0.02
        holed(b, on, [(xa, 0), (xb, 0), (xb, SLOPE), (xa, SLOPE)], ragged(xa + 0.15, xb - 0.17, 0.92, 1.50, 11, 5, 0.34), "slope", 0.05, 0.34)
        for x, v in ((-1.92, 0.88), (-1.52, 0.96)):
            b.beam(on(x, v, -0.18), on(x + 0.10, v + 0.66, -0.05), 0.045, 0.045, "steel")


def frame(b, damaged):
    """The two struts, each cut at the knee into a leg and a level part, so that they can unfold in the buildup."""
    for i, (name, (xa, xb)) in enumerate(STRUTS.items()):
        line = [(y, z) for x, y, z in CLAY[name]["corners"] if abs(x - xb) < 0.01]
        outer = [min(line, key=lambda p: math.dist(p, q)) for q in ((-2.912, 0.05), KNEE, (1.665, 1.875), (1.665, 1.24))]
        inner = [min(line, key=lambda p: math.dist(p, q)) for q in ((-2.705, 0.05), (-1.552, 1.71), (1.5, 1.71), (1.5, 1.24))]

        def piece(top, low):
            with solid(b):
                b.loft([[(x, y, z) for y, z in low + top[::-1]] for x in (xa, xb)], "frame")

        b.bone = f"strut {i}"
        piece(outer[:2], inner[:2])
        b.bone = f"rim {i}"
        if damaged and i == 1:
            # A piece is broken out; it lies on the deck.
            y0, y1, z0, z1 = -0.30, 0.22, HIGH, KNEE[1]
            piece([outer[1], (y0, z1)], [inner[1], (y0 + 0.05, z0)])
            piece([(y1 - 0.04, z1), *outer[2:]], [(y1, z0), *inner[2:]])
            for y, d in ((y0, 1), (y1, -1)):
                for j, (dx, dz) in enumerate(((-0.05, 0.12), (0.02, 0.05), (0.055, 0.11))):
                    b.beam((-0.933 + dx, y - 0.03 * d, HIGH + dz), (-0.933 + dx, y + d * (0.06 + 0.03 * (j % 2)), HIGH + dz), 0.045, 0.045, "torn")
            b.beam((-1.28, 0.02, HIGH + 0.06), (-1.12, 0.27, HIGH + 0.10), 0.15, 0.11, "frame")
        else:
            piece(outer[1:], inner[1:])
    b.bone = "floor"
    for name in ("Foot rear", "Foot front"):
        clay(b, name, "foot")


def lamps(b):
    b.bone = "lamps"
    for (x0, y, z0, r), (x1, _, z1, _) in LAMPS:
        with b.at(loc=(x0, y, z0), rot=(0, 90 - math.degrees(math.atan2(z1 - z0, x1 - x0)), 0)):
            d = math.hypot(x1 - x0, z1 - z0)
            b.lathe((0, 0, 0), [(0, 0, "lampbody"), (r, 0, "lampbody"), (r, d, "lamp"), (0, d, "lamp")], 14)
    # Red lamps on sticks beside the first wedge.
    b.bone = "house 0"
    for x in (-2.02, -1.62, -1.22):
        b.lathe((x, -0.56, HIGH), [(0.018, 0, "red"), (0.018, 0.15, "red"), (0.036, 0.15, "red"), (0.036, 0.21, "red"), (0, 0.24, "red")], 6)


def face(i, x, t):
    """Place on the slanted face (i = 0) or the top (1) of the high roof at the rear; t runs from its lower or south edge."""
    (ya, za), (yb, zb) = (SLANT, (SLANT[1], (-0.49, HIGH)))[i]
    return x, mix(ya, yb, t), mix(za, zb, t)


def breach(b):
    """The rear corner of the high roof is blown open across its upper edge; behind it a dark room with bent beams."""
    xa, xb = WEST, BACK
    side = [(xa, 0), (xb, 0), (xb, 1), (-3.21, 1), (-3.28, 0.76), (-3.23, 0.60), (-3.36, 0.44), (-3.45, 0.52), (-3.54, 0.31), (-3.61, 0.47),
            (-3.72, 0.50), (-3.68, 0.70), (-3.80, 0.82), (-3.77, 1), (xa, 1)]
    over = [(xb, 1), (xa, 1), (xa, 0), (-3.77, 0), (-3.71, 0.15), (-3.79, 0.30), (-3.64, 0.42), (-3.57, 0.66), (-3.46, 0.48), (-3.37, 0.56), (-3.30, 0.33),
            (-3.19, 0.22), (-3.21, 0), (xb, 0)]
    sheet(b, lambda u, v: face(0, u, v), side, (0, -1, 0.6), "roof", range(3, 14))
    sheet(b, lambda u, v: face(1, u, v), over, (0, 0, 1), "roof", range(3, 13))
    ra, rb, y0, y1, z0, z1 = WEST + 0.03, PIPE_X - 0.05, -1.60, -0.72, 1.175, HIGH - 0.02
    quad(b, [(ra, y0, z0), (rb, y0, z0), (rb, y1, z0 + 0.12), (ra, y1, z0 + 0.12)], "torn", (0, 0, 1))
    quad(b, [(ra, y1, z0), (rb, y1, z0), (rb, y1, z1), (ra, y1, z1)], "torn", (0, -1, 0))
    (ya, za), (yb, zb) = SLANT
    quad(b, [(ra, y0, z0), (ra, y1, z0), (ra, y1, zb - 0.01), (ra, yb + 0.01, zb - 0.01), (ra, ya + 0.02, za)], "torn", (1, 0, 0))
    b.beam((-3.82, -1.42, 1.30), (-3.28, -1.16, 1.66), 0.05, 0.05, "steel")
    b.beam((-3.62, -1.48, 1.20), (-3.44, -0.95, 1.68), 0.045, 0.045, "steel")
    b.beam((-3.24, -1.42, 1.24), (-3.30, -1.02, 1.60), 0.04, 0.04, "steel")


def rear(b, damaged):
    b.bone = "rear"
    clay(b, "Fan roof block (low)", "fanroof")
    clay(b, "Rear block", "block")
    clay(b, "Rear lower block", "block")
    hit = lambda m, n: damaged and (n.y < -0.5 or n.z > 0.95)  # noqa: E731
    clay(b, "High roof (L)", "roof", None, lambda m, n: m.x > -2.45 or abs(n.x) < 0.5 and m.x > -2 or n.z < -0.9 or hit(m, n))
    if not damaged:
        quad(b, [face(1, x, t) for x, t in ((WEST, 0), (BACK, 0), (BACK, 1), (WEST, 1))], "roof", (0, 0, 1))
    else:
        breach(b)
    # The slit below the high roof, closed a hand's breadth inside.
    b.box(((WEST + BACK) / 2 + 0.03, -0.92, 1.12), (BACK - WEST - 0.06, 1.24, 0.10), "notch")
    for rings in FANS:
        with b.at(loc=rings[0][:3]):
            z0 = rings[0][2]
            b.lathe((0, 0, 0), [(r, z - z0, part) for (_, _, z, r), part in zip(rings, ("ring", "ring", "ring", "fan"))] + [(0, rings[-1][2] - z0, "fan")], 24)
    rings = CLAY["Roof pipe"]["rings"]
    line, r = [tuple(q[:3]) for q in rings], rings[0][3]
    if damaged:
        # Broken on the slanted face: the lower piece stands out of the block, the upper one hangs over the edge.
        at = lambda t, by: (PIPE_X, mix(line[2][1], line[3][1], t) - by, mix(line[2][2], line[3][2], t))  # noqa: E731
        piped(b, [*line[:3], at(0.12, 0.03)], r, cap=True)
        piped(b, [at(0.55, 0.10), at(0.75, 0.04), *line[3:]], r, cap=True)
    else:
        piped(b, line, r, cap=True)
    b.bone = "pipes"
    for i in (1, 2):
        rings = CLAY[f"Wall pipe {i}"]["rings"]
        line, r = [tuple(q[:3]) for q in rings], rings[0][3]
        if damaged and i == 1:
            piped(b, line[:3], r, cap=True)
            piped(b, [line[3], (line[3][0] + 0.02, line[3][1], 0.28)], r, cap=True)
        else:
            piped(b, line, r)


def annex(b):
    b.bone = "annex"
    clay(b, "Annex", "annex")
    x_in = min(c[0] for c in CLAY["Annex mouth"]["corners"] if c[0] > -1.0)
    clay(b, "Annex mouth", lambda m, n: "locker" if n.x > 0.9 and m.x < x_in + 0.02 else "alcove" if m.x > x_in + 0.02 and abs(n.x) < 0.1 and m.x > -0.76 else "mouth")


def hopper(b):
    b.bone = "hopper"
    for name in ("Yellow block", "Yellow shelf", "Yellow block leg"):
        clay(b, name, "hopper")


def rubble(b):
    b.bone = "floor"
    for x, y, h, s, yaw, part in ((-1.62, -2.82, 0.05, 0.14, 25, "slope"), (-0.62, -2.40, 0.06, 0.16, 62, "cheek"), (-0.22, -2.36, 0.05, 0.10, 10, "hopper"),
                                  (-3.52, -2.38, 0.05, 0.09, 75, "torn"), (-0.80, -2.72, 0.04, 0.09, 50, "torn"), (0.10, -1.86, 0.05, 0.12, 40, "cheek")):
        b.box((x, y, 0.04 + h * 0.8), (s, s * 0.7, h * 1.6), part, yaw=yaw, taper=0.02)


def door(b):
    n = 5
    for k in range(LEAVES):
        # Leaf 0 is the upper one; the lower ones slide in under it.
        b.bone = f"leaf {k}"
        a0, a1 = (2, 1, 0)[k] * 30 + (0 if k == 2 else -1.5), (2, 1, 0)[k] * 30 + (33 if k == 0 else 30)
        r = R - 0.006 * k
        rings = []
        for i in range(n + 1):
            x, z = polar(r, mix(a0, a1, i / n))
            xi, zi = polar(r - 0.012, mix(a0, a1, i / n))
            rings.append([(xi, Y0 + 0.012, zi), (xi, Y1 - 0.012, zi), (x, Y1 - 0.012, z), (x, Y0 + 0.012, z)])
        with solid(b):
            b.loft(rings, "door")
    for k in range(SLATS):
        b.bone = f"slat {k}"
        lap = 0.015 if k else 0.0
        with b.at(loc=(SILL[0], 0, SILL[1]), rot=(0, -LEAN, 0)):
            b.box((-LAP * k - 0.008, 0, -HANG * k + (lap - HANG) / 2), (0.016, Y1 - Y0 - 0.02, HANG + lap), "slat", floor=True)


def shape(b, variant):
    if variant == "door":
        door(b)
        return
    damaged = variant == "damaged"
    clay(b, "Pad", "floor", "floor")
    hall(b)
    clay(b, "Cheek south", "cheek", "flank 0")
    clay(b, "Cheek north", "cheek", "flank 1")
    slope(b, damaged)
    frame(b, damaged)
    for i in (0, 1):
        clay(b, f"Crate {i + 1}", "crate", f"house {i}")
    lamps(b)
    rear(b, damaged)
    annex(b)
    hopper(b)
    if damaged:
        rubble(b)
    prune(b, ("floor", "inner", "hallfloor"))


def lights(b, damaged):
    toward = (0.62, -0.60, 0.50)
    for i, (_, (x, y, z, _)) in enumerate(LAMPS):
        if damaged and i in (1, 4):
            continue
        for row in {i, 8 - i} - {8}:  # up the row and back again
            b.glow((x + 0.05, y - 0.05, z + 0.01), toward, 0.38, 0.38, row)


def hinge(k):
    """Upper front edge of a slat of the closed door: x and z."""
    a, along = math.radians(LEAN), -HANG * k + (0.015 if k else 0.0)
    return SILL[0] - LAP * k * math.cos(a) - along * math.sin(a), SILL[1] - LAP * k * math.sin(a) + along * math.cos(a)


def opening(t):
    """First the slats swing back upright and go up behind the lowest leaf, then all leaves turn back under the deck."""
    back, up, turn = ramp(t, 0.0, 0.16, "smooth"), ramp(t, 0.10, 0.42, "smooth"), ramp(t, 0.34, 1.0, "smooth")
    out = {f"leaf {k}": ((0, 0, 0), (0, -(30 * k + 27) * turn, 0)) for k in range(LEAVES)}
    for k in range(SLATS):
        x, z = hinge(k)
        lift = 0.012 * back
        out[f"slat {k}"] = (((AX + R - 0.075 - 0.020 * k - x) * back, 0, mix(lift, AZ + SLAT + 0.015 - z, up)), (0, LEAN * back, 0))
    return out


_DOOR = {f"leaf {k}": (None, (AX, 0, AZ)) for k in range(LEAVES)}
_DOOR.update({f"slat {k}": (f"leaf {LEAVES - 1}", (hinge(k)[0], 0, hinge(k)[1])) for k in range(SLATS)})
LOOPS = {"door": (_DOOR, {"open": (1.4, opening)}, "DOOR", False)}


def buildup():
    def spread(f):
        s = max(0.02, ramp(f, 0.4, 5))
        return (0, 0, -0.03 * (1 - ramp(f, 1, 2))), 0, (s, s, 1)

    def pole(start, end):
        """Stands upright on the knee, then folds down onto the deck."""

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(0.05, 1, ramp(f, start, (start + end) / 2, "smooth"))
            return (0, 0, 0), math.radians(100 * (1 - ramp(f, (start + end) / 2, end, "smooth"))), (1, s, 1)

        return pose

    def strut(f):
        if f < 7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), math.radians(118 * (1 - ramp(f, 7, 9.5, "smooth"))), (1, 1, 1)

    def grown(start, end):
        """Swells out of the front strut."""

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(0.05, 1, ramp(f, start, end, "smooth"))
            return (0, 0, 0), 0, (s, 1, s)

        return pose

    table = {
        "floor": Bone((0.4, 0, 0), spread),
        "flank 1": Bone((0, 0, 0), late(1.8, 3, 5)),
        "hall": Bone((0, NORTH, 0), lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 3 else ((0, 0, -1.7 * (1 - ramp(f, 3, 5))), 0, (1, mix(0.12, 1, ramp(f, 4.5, 7.5, "smooth")), 1))),
        "flank 0": Bone((0, 0, 0), lambda f: ((0, 0, -30.0), 0, (1, 1, 1)) if f < 4.5 else ((0, 2.0 * (1 - ramp(f, 4.5, 7.5, "smooth")), 0), 0, (1, 1, 1))),
        "deck": Bone((0, NORTH, 0), unroll(5, 7.8, 1, 0.12)),
        "slope": Bone((0, SOUTH, 0), late(1.7, 7, 9)),
        "house 0": Bone((0, 0, HIGH), unroll(12.5, 14, 2)),
        "house 1": Bone((0, 0, HIGH), unroll(13, 14.5, 2)),
        "lamps": Bone((-0.95, 0, KNEE[1]), grown(13.2, 15)),
        "hopper": Bone((0, 0, 0), late(1.2, 11, 13)),
        "rear": Bone((0, 0, 0), late(1.9, 14.5, 18)),  # in one piece with its pipe, as in the sprite
        "pipes": Bone((0, 0, 0), late(1.0, 16, 18.5)),
        "annex": Bone((0, 0, 0), late(1.4, 14, 17)),
    }
    for i, (xa, _) in enumerate(STRUTS.values()):
        table[f"strut {i}"] = Bone((xa, LO[0], LO[1]), strut, "X")
        table[f"rim {i}"] = Bone((xa, KNEE[0], KNEE[1]), pole(9 + 0.4 * i, 12.6 + 0.4 * i), "X")
    # Hidden in the finished building, seen while the slope and the deck are still missing.
    south = [(BACK, SOUTH, 0.05), (FRONT, SOUTH, 0.05), (FRONT, SOUTH, HIGH), (BACK, SOUTH, HIGH)]
    lid = [(BACK, SOUTH, HIGH - 0.02), (FRONT, SOUTH, HIGH - 0.02), (FRONT, NORTH, HIGH - 0.02), (BACK, NORTH, HIGH - 0.02)]
    return 20, table, 2.0, [("hall", PARTS.index("inner") + 1, [south, lid])]


# --- Paint -----------------------------------------------------------------------------------------------------------------
# Everything that is not in the clay is drawn here. A thing that stands out or lies deeper gets three layers: height (the
# normal map), its own shadow, and the light on its edges.


def flat(t, sel):
    """Two coordinates in the plane of every texel's face: along the ground and up (or back), every kind of face far from the
    others."""
    import numpy as np

    p, n = t.p[sel], np.abs(t.n[sel])
    up, side = n[:, 2] > 0.80, n[:, 0] > n[:, 1]
    u = np.where(up, p[:, 0], np.where(side, p[:, 1] + 31.0, p[:, 0]))
    v = np.where(up, p[:, 1] + 57.0, p[:, 2] / np.maximum(np.sqrt(1 - n[:, 2] ** 2), 0.5) + np.where(side, 0.0, 19.0))
    return u, v


SAND = dict(base=(174, 149, 100), pale=(205, 180, 128), ochre=(204, 156, 58), grey=(128, 113, 86), dark=(58, 53, 52))
BROWN = dict(base=(148, 118, 74), pale=(172, 140, 92), ochre=(182, 134, 54), grey=(104, 88, 70), dark=(50, 45, 44))
TEAM = dict(base=(192, 192, 192), pale=(222, 222, 222), ochre=(242, 242, 242), grey=(140, 140, 140), dark=(70, 68, 66))


def worn(t, sel, tones, seed=1, chips=1.0, dirt=1.0, team=False, size=1.0):
    """GDI paint after Westwood's render: ragged fields of pale, ochre and greyed paint without any straight border, flakes down
    to the dark primer in clusters, runs of dirt, worn edges."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, n, edge, ao = t.p[sel], t.n[sel], t.edge[sel], t.ao[sel]
    base, pale, ochre, grey, dark = (rgb(*tones[k]) for k in ("base", "pale", "ochre", "grey", "dark"))
    wall = 1 - np.abs(n[:, 2]) ** 2
    u, v = flat(t, sel)
    q = np.stack([u, v, u * 0 + seed * 3.7], 1).astype(np.float32)
    q = q + 0.05 * np.stack([noise(q, 5, 3, seed + 50 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    fine, mid = noise(p, 42, 3, 23), noise(p, 11, 3, 22)
    rag = 0.16 * (fine - 0.5) + 0.20 * (mid - 0.5)
    field = lambda f, s: noise(q * np.array((1.0, 1.7, 1.0), np.float32), f / size, 3, seed + s)  # noqa: E731
    c = mix(base * 0.90, base * 1.10, noise(p, 1.6, 3, seed + 1))
    c = mix(c, pale, 0.75 * step(0.50, 0.56, field(2.3, 2) + rag))
    c = mix(c, grey, 0.70 * step(0.55, 0.61, field(2.9, 3) + rag))
    c = mix(c, ochre, 0.85 * step(0.54, 0.585, field(2.0, 4) + rag))
    # Flakes: many small ones in a few places. Where paint ends it has a light border below and a shadow above.
    crowd = step(0.46, 0.68, field(1.25, 5)) + 0.5 * step(0.52, 0.66, field(3.4, 8))

    def flakes(du, dv):
        r = q + np.array((du, dv, 0), np.float32)
        return step(0.690, 0.715, 0.70 * noise(r, (8, 17, 1), 5, seed + 6) + 0.30 * noise(r, (30, 44, 1), 2, seed + 7) + 0.13 * crowd * chips + 0.12 * edge)

    bare = flakes(0, 0) * min(1.0, chips * 1.2)
    rim = np.clip(flakes(0.006, 0.012) - bare, 0, 1)
    run = noise(np.stack([u, v, u * 0], 1).astype(np.float32), (13, 1.5, 1), 4, seed + 24)
    c = mix(c, c * rgb(150, 132, 116), 0.75 * dirt * wall * step(0.50, 0.70, run))
    smear = noise(q, (2.6, 6.5, 1), 4, seed + 25)
    c = mix(c, dark * 1.3, 0.45 * dirt * step(0.56, 0.72, smear))
    c = c * (0.90 + 0.20 * fine)[:, None]
    c = mix(c, np.minimum(c * 1.5 + 0.03, 1), np.clip(0.75 * edge * step(0.32, 0.58, mid) + 0.45 * rim, 0, 1))
    c = mix(c, dark * (0.8 + 0.5 * mid)[:, None], 0.88 * bare)
    c = mix(c, c * 0.30, 0.80 * step(0.66, 0.12, ao))
    t.col[sel] = c
    t.rough[sel] = 0.68 + 0.20 * (mid - 0.5) + 0.15 * step(0.56, 0.72, smear)
    t.metal[sel] = 0.35 * bare
    t.h[sel] += 0.0012 * mid + 0.0006 * fine - 0.0022 * bare
    if team:
        t.team[sel] = 1 - 0.92 * bare


def seam(t, sel, d, width=0.011, deep=0.012, dark=0.80, lit=0.30):
    """Joint between two plates. d: signed distance to it; the light falls on the edge on its negative side."""
    import numpy as np
    from paint_lib import mix, noise, step

    p = t.p[sel]
    alive = 0.55 + 0.45 * step(0.30, 0.55, noise(p, 7, 3, 61))
    cut = step(width, width * 0.35, np.abs(d))
    t.col[sel] *= 1 - (dark * alive * cut + 0.22 * step(width * 5, width, np.abs(d)) * (1 - cut))[:, None]
    lip = step(-width * 3.2, -width * 1.6, d) * step(-width * 0.6, -width * 1.4, d) * alive
    t.col[sel] = mix(t.col[sel], np.minimum(t.col[sel] * 1.5 + 0.02, 1), lit * 2 * lip)
    t.h[sel] -= deep * cut


def box_sdf(u, v, u0, u1, v0, v1, cut=0.0):
    """Distance to the border of a rectangle, positive inside; cut takes off its corners."""
    import numpy as np

    d = np.minimum(np.minimum(u - u0, u1 - u), np.minimum(v - v0, v1 - v))
    if cut:
        a, c = np.minimum(u - u0, u1 - u), np.minimum(v - v0, v1 - v)
        d = np.minimum(d, (a + c - cut) * 0.707)
    return d


def plate(t, sel, u, v, box, lift=0.02, cut=0.03, tint=None, shade=1.0, bolts=True):
    """A plate that lies on the surface: raised in the normal map, with a shadow below and right of it and light on its upper edge."""
    import numpy as np
    from paint_lib import mix, step

    u0, u1, v0, v1 = box
    d = box_sdf(u, v, u0, u1, v0, v1, cut)
    inside = step(-0.003, 0.004, d)
    low = box_sdf(u, v, u0 + 0.012, u1 + 0.018, v0 - 0.035, v1 - 0.02, cut)
    t.col[sel] *= 1 - (0.62 * step(-0.012, 0.012, low) * (1 - inside) + 0.35 * step(-0.03, 0.0, d) * (1 - inside))[:, None]
    if tint is not None:
        t.col[sel] = mix(t.col[sel], t.col[sel] * tint, inside)
    t.col[sel] *= (1 + (shade - 1) * inside)[:, None]
    border = inside * step(0.020, 0.008, d)
    top = np.minimum(v1 - v, (u - u0) * 1.4) < np.minimum(v - v0, (u1 - u) * 1.4)
    t.col[sel] = mix(t.col[sel], np.minimum(t.col[sel] * 1.65 + 0.03, 1), 0.75 * border * top)
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.55, 0.75 * border * ~top)
    t.h[sel] += lift * step(-0.006, 0.012, d)
    if bolts:
        e = 0.040 + cut * 0.3
        dots(t, sel, u, v, [(a, c) for a in (u0 + e, u1 - e) for c in (v0 + e, v1 - e)])


def recess(t, sel, u, v, box, deep=0.03, tone=0.16, cut=0.0):
    """A hole with a dark ground: shadow from its upper edge, light on the lower lip."""
    import numpy as np
    from paint_lib import mix, step

    u0, u1, v0, v1 = box
    d = box_sdf(u, v, u0, u1, v0, v1, cut)
    inside = step(-0.004, 0.004, d)
    lip = step(-0.026, -0.010, d) * (1 - inside)
    below = (v < v0 + 0.004) | (u > u1 - 0.004)
    t.col[sel] = mix(t.col[sel], np.minimum(t.col[sel] * 1.7 + 0.04, 1), 0.80 * lip * below)
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.5, 0.80 * lip * ~below)
    ground = np.full((len(u), 3), 0.10, np.float32) * np.array((1.0, 0.96, 0.92), np.float32) * (0.45 + 1.1 * step(v1, v0, v))[:, None] * tone / 0.16
    t.col[sel] = mix(t.col[sel], ground, inside)
    t.team[sel] *= 1 - inside
    t.rough[sel] = np.where(inside > 0.5, 0.9, t.rough[sel])
    t.h[sel] -= deep * step(-0.008, 0.010, d)
    return inside


def dots(t, sel, u, v, places, r=0.011):
    """Bolt heads."""
    import numpy as np
    from paint_lib import step

    for a, c in places:
        d = np.hypot(u - a, v - c)
        near = d < 3 * r
        if near.any():
            t.col[sel] *= 1 - (0.55 * step(1.9 * r, 1.1 * r, np.hypot(u - a - 0.004, v - c + 0.006)) * near)[:, None]
            t.col[sel] *= (1 + 1.5 * step(r, 0.5 * r, np.hypot(u - a + 0.002, v - c - 0.003)))[:, None]
            t.h[sel] += 0.007 * step(1.2 * r, 0.4 * r, d)


def louvre(t, sel, u, v, box, pitch=0.055):
    """Grille of slanted blades in a frame."""
    import numpy as np
    from paint_lib import mix, step

    inside = recess(t, sel, u, v, box, 0.02, 0.10)
    f = ((v - box[2]) / pitch) % 1
    blade = step(0.35, 0.50, f) * inside
    t.col[sel] = mix(t.col[sel], np.array((0.30, 0.27, 0.23), np.float32) * (0.45 + 0.9 * step(0.5, 0.95, f))[:, None], blade)
    t.h[sel] += 0.018 * f * inside


def yard(t, sel, light=1.0):
    """Pale worn concrete with yellow-brown stains."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    big, fine = noise(p, 1.1, 5, 9), noise(p, 26, 3, 10)
    c = mix(rgb(124, 124, 112), rgb(172, 171, 154), step(0.25, 0.75, big)) * light
    c = mix(c, rgb(150, 122, 74), 0.50 * step(0.56, 0.74, noise(p, 1.9, 5, 11)))
    c = mix(c, rgb(84, 82, 76), 0.35 * step(0.60, 0.72, noise(p, 4.5, 4, 12)))
    c = mix(c, rgb(58, 54, 48), 0.6 * step(0.55, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.84 + 0.32 * fine[:, None])
    t.rough[sel] = 0.93
    t.h[sel] += 0.003 * fine


def hazard(t, sel, d, amount):
    """Black and yellow stripes along the signed distance d."""
    import numpy as np
    from paint_lib import mix, rgb, step

    stripe = step(0.40, 0.60, np.abs((d / 0.075) % 1 - 0.5) * 2)
    t.col[sel] = mix(t.col[sel], mix(rgb(26, 25, 24), rgb(204, 150, 34), stripe), amount)


def paint_door(t):
    from paint_lib import line, metal, mix, noise, rgb, step

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T

    def groove(sel, mask, amount=0.6, depth=0.005):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    # Polished steel with clouds in it, and the pattern of dark leaves that meet at the lower rim.
    s = t["door"]
    metal(t, s, rgb(214, 213, 208), 0.25, 0.30, 0.40)
    v = np.degrees(np.arctan2(z[s] - AZ, x[s] - AX)) / 90  # 0 at the lower rim, 1 at the deck
    u = (y[s] - Y0) / (Y1 - Y0)
    wrap = np.stack([v * 1.4, y[s], v * 0], 1).astype(np.float32)
    cloud = noise(wrap, (2.6, 1.5, 1), 4, 90)
    t.col[s] *= (0.60 + 0.62 * step(0.30, 0.66, cloud))[:, None]
    brush = noise(wrap, (3, 60, 1), 3, 91)
    t.col[s] *= (0.92 + 0.16 * brush)[:, None]
    left, middle, right = 0.52 - 0.30 * v**1.9, 0.52 + 0.065 * np.sin(np.pi * np.clip(v / 0.95, 0, 1)), 0.52 + 0.37 * v**1.05
    leaf1, leaf2 = (u > left) & (u < middle) & (v < 0.93), (u > middle) & (u < right) & (v < 0.86)
    t.col[s] *= np.where(leaf1, 0.40 + 0.35 * (u - left) / np.maximum(middle - left, 0.01), 1)[:, None]
    t.col[s] *= np.where(leaf2, 0.46 + 0.42 * (u - middle) / np.maximum(right - middle, 0.01), 1)[:, None]
    for at, stop in ((left, 0.93), (middle, 0.95), (right, 0.92)):
        groove(s, step(0.0075, 0.003, np.abs(u - at)) * (v < stop) * (v > 0.0), 0.70)
    groove(s, step(0.012, 0.005, np.abs(v - 0.93)) * (u > left) * (u < middle), 0.6)
    t.col[s] *= (1 - 0.45 * step(0.14, 0.03, v) - 0.35 * step(0.90, 1.02, v))[:, None]
    # Rubber along the cheeks and the dark bar along the lower rim.
    side = np.minimum(u, 1 - u) * (Y1 - Y0)
    rim = np.maximum(step(0.050, 0.040, side), step(0.040, 0.034, v))
    t.col[s] = mix(t.col[s], rgb(32, 32, 35) * (0.8 + 0.5 * brush)[:, None], rim)
    t.col[s] = mix(t.col[s], rgb(150, 150, 150), 0.5 * (step(0.046, 0.042, v) * step(0.034, 0.038, v)))
    t.h[s] += 0.012 * rim
    t.rough[s] = np.where(rim > 0.5, 0.75, t.rough[s])
    s = t["slat"]
    metal(t, s, rgb(128, 133, 146), 0.45, 0.5, 0.45)
    front = np.abs(n[s, 0]) > 0.6
    w, h = (y[s] - Y0) / (Y1 - Y0), (z[s] - 0.05) / (AZ - 0.05)
    # Planks on the left, a bare braced sheet on the right of one diagonal.
    diag = w - (0.47 + 0.36 * h)
    groove(s, line(z[s] - 0.05, SLAT / 3, 0.010) * front * (diag < 0), 0.45, 0.004)
    t.col[s] *= np.where(front & (diag > 0), 0.72, 1.0)[:, None]
    groove(s, step(0.010, 0.005, np.abs(diag)) * front, 0.6)
    inner = np.minimum(np.minimum(diag - 0.05, 0.95 - w), np.minimum(h - 0.12, 0.88 - h))
    groove(s, step(0.008, 0.003, np.abs(inner)) * front, 0.5)
    t.col[s] = mix(t.col[s], rgb(150, 154, 164), 0.6 * step(0.012, 0.006, np.abs(diag + 0.016)) * front)
    t.col[s] *= (0.7 + 0.5 * noise(p[s], (3, 3, 9), 4, 77))[:, None]
    t.col[s] *= (1 - 0.55 * step(0.90, 1.0, h))[:, None]


def paint_slats(t):
    """Boards that overlap like roof tiles, with the lighter band across them."""
    import numpy as np
    from paint_lib import mix, noise, step

    s = t["slope"] & (t.n[:, 1] < -0.3) & (t.n[:, 2] > 0.3)
    p = t.p[s]
    x, y, z = p.T
    run = ((y - LO[0]) * (HI[0] - LO[0]) + (z - LO[1]) * (HI[1] - LO[1])) / SLOPE
    band = step(BAND[0], BAND[0] + 0.006, run) * step(BAND[1], BAND[1] - 0.006, run)
    pitch = 0.0885
    k, f = np.floor(run / pitch), (run / pitch) % 1
    one = noise(np.stack([k * 7.7, x * 0.7, k * 0], 1).astype(np.float32), 1.0, 2, 81)
    grain = noise(p, (3, 40, 40), 3, 83)
    board = (0.66 + 0.34 * one) * (0.90 + 0.2 * grain) * (1 - 0.72 * step(0.66, 0.98, f)) * (1 + 0.55 * step(0.16, 0.04, f)) * (1 - 0.10 * f)
    board *= 1 - 0.40 * step(1.25, 1.62, run)
    t.col[s] *= mix(np.maximum(board, 0.08), np.float32(1.12), band)[:, None]
    t.h[s] += (1 - band) * 0.026 * (1 - f) + band * 0.040
    # The band throws a shadow on the board below it and catches the light on its upper edge.
    t.col[s] *= 1 - (0.60 * step(BAND[0] - 0.045, BAND[0] - 0.004, run) * (run < BAND[0]))[:, None]
    t.col[s] = mix(t.col[s], np.minimum(t.col[s] * 1.5, 1), 0.7 * step(BAND[1] - 0.022, BAND[1] - 0.010, run) * band)
    for at in (-1.86, -1.46):
        seam(t, s, np.where(band > 0.5, x - at - 0.10 * (run - 0.7), 9.0), 0.008)
    # Guide rails along the struts lie in shadow.
    t.col[s] *= 1 - (0.55 * step(0.07, 0.0, np.minimum(x + 2.21, -1.023 - x)))[:, None]


def paint_roof(t):
    """The high roof at the rear: the channel of the pipe, two windows in the slanted face, few joints."""
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    # Channel: one line over all the faces that the pipe crosses.
    s = t["roof fanroof"] & ((t.n[:, 1] < -0.3) | (t.n[:, 2] > 0.3)) & (np.abs(x - PIPE_X) < 0.22) & (y < 1.5)
    d = np.abs(x[s] - PIPE_X)
    ground = step(0.103, 0.097, d)
    dull = np.array((0.075, 0.072, 0.070), np.float32)
    t.col[s] = mix(t.col[s], np.minimum(t.col[s] * 1.55 + 0.02, 1), 0.7 * step(0.128, 0.118, d) * step(0.100, 0.108, d))
    t.col[s] = mix(t.col[s], dull, ground)
    t.team[s] *= 1 - ground
    t.h[s] -= 0.035 * step(0.110, 0.092, d)
    (ya, za), (yb, zb) = SLANT
    up = math.hypot(yb - ya, zb - za)
    s = t["roof"] & (t.n[:, 1] < -0.3) & (np.abs(t.n[:, 0]) < 0.3)
    u, v = x[s], ((y[s] - ya) * (yb - ya) + (z[s] - za) * (zb - za)) / up
    seam(t, s, np.where(u < PIPE_X, v - 0.205, 9), 0.010)
    seam(t, s, np.where(u > PIPE_X, v - 0.300, 9), 0.010)
    seam(t, s, np.where((v < 0.205) & (u < PIPE_X), u + 3.62, 9), 0.009)
    seam(t, s, np.where((v > 0.300) & (u > PIPE_X), u + 2.70, 9), 0.009)
    for a in (-3.80, -3.46):
        recess(t, s, u, v, (a, a + 0.25, 0.275, 0.400), 0.035, 0.12, 0.02)
    dots(t, s, u, v, [(a, 0.045) for a in (-3.86, -3.70, -3.54, -3.38, -3.22, -2.90, -2.72, -2.54)])
    s = t["roof"] & (t.n[:, 2] > 0.95)
    u, v = x[s], y[s]
    plate(t, s, u, v, (-3.84, -3.30, -1.28, -0.86), 0.020, 0.05, np.array((1.10, 1.02, 0.90)))
    seam(t, s, np.where(u > PIPE_X, v + 0.93, 9), 0.010)
    seam(t, s, np.where((u < PIPE_X) & (v > -0.80), u + 3.46, 9), 0.009)
    dots(t, s, u, v, [(a, -1.31) for a in (-2.88, -2.70, -2.52)])


def paint_low_roof(t):
    """The low roof with the fans: a dark ring round each, blades on the sunk discs."""
    import numpy as np
    from paint_lib import metal, mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["fanroof"] & (t.n[:, 2] > 0.9)
    u, v = x[s], y[s]
    seam(t, s, np.where(u < PIPE_X, v - 0.47 - 0.05 * (u + 3.5), 9), 0.012)
    seam(t, s, np.where(u > PIPE_X, v - 0.12, 9), 0.011)
    seam(t, s, np.where(u > PIPE_X, v - 0.98, 9), 0.011)
    seam(t, s, np.where((u > PIPE_X) & (v > 0.12) & (v < 0.98), u + 2.70, 9), 0.009)
    seam(t, s, np.where(u < PIPE_X, v - 1.38, 9), 0.010)
    for (cx, cy, _, r), *_ in FANS:
        a = np.hypot(u - cx, v - cy)
        near = np.hypot(u - cx - 0.03, v - cy + 0.03)
        t.col[s] *= 1 - (0.55 * step(r + 0.10, r, near) * (a > r))[:, None]
        dots(t, s, u, v, [(cx + (r + 0.055) * math.cos(k), cy + (r + 0.055) * math.sin(k)) for k in np.arange(8) * math.pi / 4 + 0.4], 0.010)
    metal(t, t["ring"], rgb(88, 88, 92), 1.0, 0.5, 0.6)
    s = t["fan"]
    metal(t, s, rgb(20, 20, 22), 0.2, 0.8, 0.3)
    for (cx, cy, _, _), *_, (_, _, _, r) in FANS:
        d = np.hypot(x - cx, y - cy)
        m = s & (d < r + 0.02) & (t.n[:, 2] > 0.7)
        a, q = np.arctan2(y[m] - cy, x[m] - cx), d[m] / r
        f = ((a + 1.25 * q) / (math.tau / 7)) % 1
        blade = step(0.10, 0.16, f) * step(0.86, 0.74, f) * step(0.20, 0.26, q) * step(0.96, 0.90, q)
        tone = rgb(178, 178, 184) * (0.32 + 0.85 * f * (0.65 + 0.35 * q))[:, None]
        t.col[m] = mix(t.col[m], tone, blade)
        t.h[m] += 0.030 * f * blade
        hub = step(0.27, 0.23, q)
        t.col[m] = mix(t.col[m], rgb(96, 96, 100) * (0.8 + 0.7 * step(0.16, 0.05, np.hypot(x[m] - cx + 0.02, y[m] - cy - 0.02) / r))[:, None], hub)
        t.h[m] += 0.03 * step(0.27, 0.10, q)
        t.metal[m] = 0.6
        t.col[m] *= (1 - 0.5 * step(0.80, 1.0, q))[:, None]
        t.ao[m] = np.maximum(t.ao[m], 0.75)
        t.col[m] *= (0.8 + 0.4 * noise(t.p[m], 20, 3, 70))[:, None]


def paint_rear(t):
    """The block below the slit: sockets round the pipes, a grille, few joints. The walls towards the rear edge of the map."""
    import numpy as np
    from paint_lib import mix, rgb, step

    x, y, z = t.p.T
    s = t["block"] & (t.n[:, 1] < -0.5)
    u, v = x[s], z[s]
    seam(t, s, np.where(u < -3.49, v - 0.55, 9), 0.011)
    seam(t, s, np.where(v < 0.95, u + 3.49, 9), 0.011)
    seam(t, s, np.where((u > -3.49), v - 0.70 - 0.12 * step(-3.05, -2.98, u), 9), 0.010)
    seam(t, s, v - 0.985, 0.012)
    seam(t, s, np.where((u > -3.49) & (v < 0.70), u + 2.98, 9), 0.010)
    plate(t, s, u, v, (-2.90, -2.48, 0.18, 0.56), 0.02, 0.04, np.array((1.20, 1.12, 0.98)))
    louvre(t, s, u, v, (-3.88, -3.58, 0.18, 0.42), 0.05)
    for a, c, r in ((-3.70, 0.82, 0.075), (-3.30, 0.42, 0.075), (PIPE_X, 0.90, 0.060)):
        d = np.hypot(u - a, v - c)
        collar = step(r + 0.060, r + 0.052, d)
        t.col[s] *= 1 - (0.5 * step(r + 0.13, r + 0.05, np.hypot(u - a - 0.015, v - c + 0.03)))[:, None]
        t.col[s] = mix(t.col[s], rgb(66, 64, 64) * (1 + 0.8 * step(r + 0.035, r + 0.055, d) * (v > c))[:, None], collar)
        t.col[s] *= 1 - (0.8 * step(r + 0.018, r + 0.002, d))[:, None]
        t.h[s] += 0.02 * step(r + 0.062, r + 0.045, d)
    # Towards -X.
    s = t["block roof fanroof annex"] & (t.n[:, 0] < -0.9)
    u, v = y[s], z[s]
    seam(t, s, np.where((u < 1.5) & (u > -0.31), v - 0.78, 9), 0.011)
    seam(t, s, np.where((u < 1.5) & (u > -0.31) & (v < 0.78), u - 0.55, 9), 0.011)
    seam(t, s, np.where(u < -0.32, v - 0.62, 9), 0.011)
    louvre(t, s, u, v, (0.78, 1.28, 0.30, 0.62))


def paint_annex(t):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["annex"] & (t.n[:, 2] > 0.9)
    u, v = x[s], y[s]
    plate(t, s, u, v, (-1.52, -1.10, 1.80, 2.62), 0.018, 0.05, np.array((1.08, 1.03, 0.94)))
    seam(t, s, np.where(u < -1.6, v - 1.86, 9), 0.011)
    seam(t, s, np.where(v > 1.86, u + 2.16, 9), 0.011)
    seam(t, s, np.where(v < 1.86, u + 2.62, 9), 0.011)
    seam(t, s, np.where((v > 1.86), u + 3.20, 9), 0.011)
    s = t["annex"] & (t.n[:, 1] > 0.3)
    u, v = x[s], z[s]
    seam(t, s, np.where(v < 0.544, u + 2.7, 9), 0.011)
    seam(t, s, np.where(v < 0.544, u + 1.6, 9), 0.011)
    # The open end: a worn collar, a grey room behind it with yellow lockers on the left.
    s = t["mouth"] & (t.n[:, 0] > 0.9)
    t.col[s] = np.minimum(t.col[s] * 1.3, 1)
    s = t["mouth"] & (t.n[:, 2] > 0.9) & (z > 0.5)
    seam(t, s, y[s] - 2.30, 0.010)
    s = t["alcove"]
    t.col[s] = rgb(92, 88, 80) * (0.6 + 0.6 * noise(t.p[s], 5, 3, 71))[:, None] * (0.4 + 0.6 * step(-0.93, -0.62, x[s]))[:, None]
    t.rough[s] = 0.9
    s = t["alcove"] & (t.n[:, 1] < -0.9)  # the wall that the player sees: two yellow lockers
    for u0 in (-0.880, -0.735):
        plate(t, s, x[s], z[s], (u0, u0 + 0.125, 0.198, 0.362), 0.02, 0.0, np.array((4.2, 2.9, 0.85)), 1.0, False)
        t.glow[s] = mix(t.glow[s], rgb(90, 56, 8), step(0.0, 0.01, box_sdf(x[s], z[s], u0, u0 + 0.125, 0.198, 0.362)))
    s = t["alcove"] & (t.n[:, 2] > 0.9)
    t.col[s] *= 1.5
    s = t["locker"]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    a, c = (y[s] - 1.70) / 0.158, (z[s] - 0.19) / 0.150
    f, g = a % 1, c % 1
    box = np.minimum(np.minimum(f, 1 - f), np.minimum(g, 1 - g))
    door_ = step(0.07, 0.11, box) * (a < 4) * (a > 0) * (c > 0) * (c < 2)
    tone = rgb(224, 160, 34) * (0.55 + 0.55 * g + 0.25 * noise(t.p[s], 14, 3, 85))[:, None]
    slot = step(0.09, 0.05, np.abs(g - 0.72)) * step(0.28, 0.24, np.abs(f - 0.5))
    t.col[s] = mix(rgb(34, 31, 28), tone * (1 - 0.7 * slot)[:, None], door_)
    t.glow[s] = mix(np.zeros(3, np.float32), rgb(104, 66, 10), door_ * (1 - slot))
    t.rough[s] = 0.5


def paint_cheeks(t):
    """Arch, foot and flat side of the two pieces beside the door."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = t.p.T
    n = t.n
    cheek = t["cheek"]
    r, a = np.hypot(x - AX, z - AZ), np.degrees(np.arctan2(z - AZ, x - AX))
    # Flat side: the arch is a band of its own along the outline, the foot begins at a joint.
    s = cheek & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) > 1.3)
    arch = np.where((z[s] > 0.69) & (r[s] > 0.5), r[s] - 0.80, 9)
    seam(t, s, arch, 0.012, 0.014)
    seam(t, s, np.where(x[s] > -0.55, z[s] - 0.69 - 0.0 * x[s], 9), 0.013, 0.014)
    seam(t, s, np.where(z[s] < 0.69, (x[s] + 0.30) + 0.25 * (z[s] - 0.3), 9), 0.011)
    seam(t, s, np.where((r[s] > 0.80) & (z[s] > 0.69), (a[s] - 38) * 0.0157, 9), 0.011)
    t.col[s] *= 1 - (0.35 * step(0.17, 0.0, z[s] - 0.69) * (z[s] > 0.69) * (r[s] < 0.80) + 0.25 * step(0.10, 0.0, 0.80 - r[s]) * (r[s] < 0.80) * (z[s] > 0.69))[:, None]
    # Top of the arch.
    s = cheek & (np.abs(n[:, 1]) < 0.3) & (z > 0.70) & (z < 1.60) & (x > -0.52)
    q = np.where(y[s] < 0, -y[s], y[s]) - 1.08  # 0 beside the drum, 0.42 at the outer side
    seam(t, s, (a[s] - 33) * 0.0178, 0.013, 0.014)
    seam(t, s, (a[s] - 58) * 0.0178, 0.013, 0.014)
    seam(t, s, np.where(a[s] < 33, q - 0.27, 9), 0.010)
    dots(t, s, a[s] * 0.0178, q, [(k * 0.0178, c) for k in (30.0, 36.0, 55.0, 61.0) for c in (0.08, 0.34)], 0.012)
    t.col[s] = mix(t.col[s], rgb(34, 33, 35), 0.9 * step(0.036, 0.026, q))
    # Foot: a plate on its slope, dark teeth where it meets the ground.
    s = cheek & (np.abs(n[:, 1]) < 0.3) & (z < 0.70) & (z > 0.244) & (n[:, 0] > 0.3)
    q, v = np.abs(y[s]) - 1.08, (z[s] - 0.243) / 0.447 * 0.53
    plate(t, s, y[s], v, (*sorted((math.copysign(1.13, 1), 1.40)), 0.05, 0.36), 0.018, 0.04, np.array((1.10, 1.02, 0.88)))
    plate(t, s, y[s], v, (-1.45, -1.18, 0.05, 0.36), 0.018, 0.04, np.array((1.10, 1.02, 0.88)))
    t.col[s] = mix(t.col[s], rgb(34, 33, 35), 0.9 * step(0.030, 0.022, q))
    s = cheek & (n[:, 0] > 0.9) & (z < 0.25)
    f = ((y[s] + 1.08) / 0.060) % 1
    tooth = step(0.20, 0.30, f) * step(0.80, 0.70, f) * step(0.150, 0.140, z[s])
    t.col[s] = mix(t.col[s], rgb(24, 23, 24), 0.9 * tooth)
    t.h[s] -= 0.03 * tooth
    # Inside of the arch along the drum: the dark rim.
    s = cheek & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) < 1.3)
    lip = np.maximum(step(0.955, 0.945, r[s]) * (z[s] > AZ), step(0.055, 0.045, x[s] - 0.187 + 0.17 * (z[s] - 0.05) / 0.55) * (z[s] <= AZ))
    t.col[s] = mix(t.col[s] * 0.85, rgb(36, 36, 39) * (0.6 + 0.8 * noise(t.p[s], 9, 3, 72))[:, None], lip)
    t.h[s] += 0.015 * lip
    # Shoulder.
    s = cheek & (n[:, 2] > 0.95)
    plate(t, s, x[s], np.abs(y[s]), (-0.80, -0.57, 1.13, 1.45), 0.015, 0.03, np.array((1.08, 1.02, 0.92)), bolts=False)


def paint_deck(t):
    """Dark sheet over the hall, with beams and gaps beside the wedges."""
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["deck"]
    metal(t, s, rgb(80, 80, 79), 0.6, 0.78, 0.25)
    u, v = x[s], y[s]
    t.col[s] *= (0.72 + 0.50 * noise(t.p[s], 2.6, 4, 64))[:, None]
    for v0, v1 in ((-0.655, -0.505), (0.065, 0.295), (0.865, 0.985)):  # gaps with a grating below
        inside = recess(t, s, u, v, (-2.20, -1.03, v0, v1), 0.03, 0.10)
        grate = line(u, 0.052, 0.016) * inside
        t.col[s] = mix(t.col[s], rgb(74, 73, 72), 0.8 * grate)
        t.h[s] += 0.02 * grate
    plate(t, s, u, v, (-2.16, -1.58, -1.25, -0.72), 0.016, 0.03, None, 0.86)
    plate(t, s, u, v, (-1.52, -1.06, -1.25, -0.72), 0.016, 0.03, np.array((1.05, 1.08, 1.16)), 1.18)
    plate(t, s, u, v, (-2.16, -1.40, 1.03, 1.44), 0.016, 0.03, None, 1.08)
    plate(t, s, u, v, (-1.34, -1.06, 1.03, 1.44), 0.016, 0.03, None, 0.82)
    plate(t, s, u, v, (-2.06, -1.80, -1.10, -0.86), 0.022, 0.02, np.array((3.0, 2.35, 1.40)))
    moss = step(0.50, 0.68, noise(t.p[s], 3.5, 4, 84))
    t.col[s] = mix(t.col[s], rgb(64, 60, 36), 0.55 * moss)
    t.col[s] = mix(t.col[s], rgb(96, 78, 50), 0.40 * step(0.55, 0.70, noise(t.p[s], 6, 4, 86)))


def paint_frame(t):
    import numpy as np
    from paint_lib import metal, mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["frame header"]
    metal(t, s, rgb(56, 57, 60), 1.0, 0.55, 0.4)
    run = noise(t.p[s], (14, 14, 1.6), 4, 65)
    t.col[s] *= (0.70 + 0.55 * noise(t.p[s], 5, 4, 66))[:, None]
    t.col[s] = mix(t.col[s], rgb(92, 76, 56), 0.35 * step(0.56, 0.72, run))
    t.col[s] = mix(t.col[s], rgb(150, 148, 142), 0.55 * t.edge[s] * step(0.40, 0.60, noise(t.p[s], 16, 3, 67)))
    # Joints of the struts beside the knee and half-way, each with bolts.
    s = t["frame"] & ((x < -2.2) | (x > -1.03))
    along = np.where(y[s] < KNEE[0], np.hypot(y[s] - KNEE[0], z[s] - KNEE[1]), y[s] - KNEE[0] + 40)
    for at in (0.20, 1.24, 40.22, 41.72, 43.05):
        seam(t, s, along - at, 0.009, 0.010, 0.7, 0.4)
    middle = np.where(x[s] < -2, -2.30, -0.933)
    wide = np.abs(t.n[s, 0]) < 0.3
    for at in (0.12, 0.28, 1.17, 1.31, 40.14, 40.30, 41.65, 41.79, 42.98):
        for side in (-0.055, 0.055):
            dots(t, s, np.where(wide, along, 9), x[s] - middle, [(at, side)], 0.012)
    # Yellow and black brackets below the lamps, on the front of the strut and the wall under it.
    s = t["frame header"] & (t.n[:, 0] > 0.9) & (x > -0.86) & (z > 1.50) & (y > SOUTH)
    seam(t, s, z[s] - HIGH, 0.012, 0.012, 0.8, 0.5)
    t.col[s] *= np.where(z[s] < HIGH, 0.70, 1.0)[:, None]
    for (_, (_, at, _, _)) in LAMPS:
        d = box_sdf(y[s], z[s], at - 0.052, at + 0.052, 1.545, 1.835, 0.03)
        hazard(t, s, y[s] + z[s], step(-0.002, 0.004, d) * (0.75 + 0.25 * step(0.35, 0.5, noise(t.p[s], 14, 3, 68))))
        t.col[s] *= 1 - (0.6 * step(-0.022, -0.002, d) * (d < 0))[:, None]
        t.h[s] += 0.018 * step(-0.004, 0.012, d)
    metal(t, t["pipe"], rgb(78, 79, 83), 0.9, 0.45, 0.6)
    s = t["pipe"]
    t.col[s] *= (0.75 + 0.5 * noise(t.p[s], 6, 4, 69))[:, None]
    for at in (-1.02, -0.10, 0.92):  # joints of the pipe
        near = np.abs(y[s] - at) * (x[s] > -3.2) + 9 * (x[s] < -3.2)
        t.col[s] *= (1 - 0.7 * step(0.012, 0.006, np.abs(near - 0.034)) + 0.35 * step(0.030, 0.024, near))[:, None]
        t.h[s] += 0.012 * step(0.036, 0.028, near)
    metal(t, t["lampbody"], rgb(52, 52, 56), 0.9, 0.5, 0.5)
    s = t["lampbody"]
    t.col[s] *= np.where(x[s] > -0.845, 0.45, 1.0)[:, None]


def paint_walls(t):
    """Side of the slope and of the hall, the board over the slats, the yellow boxes, the wedges."""
    import numpy as np
    from paint_lib import line, noise, rgb, step

    x, y, z = t.p.T
    n = t.n
    s = t["wall"] & (n[:, 0] > 0.9)
    seam(t, s, np.where(y[s] < -1.40, z[s] - 0.56, 9), 0.012)
    seam(t, s, np.where((y[s] < -1.40) & (z[s] > 0.56), z[s] - 1.02, 9), 0.012)
    seam(t, s, np.where(z[s] < 0.56, y[s] + 2.12, 9), 0.011)
    s = t["wall"] & (n[:, 0] < -0.9)
    seam(t, s, np.where(z[s] > LOW, y[s] - 0.55, 9), 0.011)
    s = t["board"]
    seam(t, s, np.where(n[s, 1] < -0.5, x[s] + 1.72, 9), 0.010)
    t.col[s] *= np.where(n[s, 1] < -0.5, 0.92, 1.0)[:, None]
    # Boxes beside the slope: lighter lid, dark edge under it, ticks and runs down their faces.
    s = t["hopper"] & (n[:, 2] < 0.5)
    top = np.where(z[s] > 0.7, 1.057, 0.50)
    down = top - z[s]
    along = np.where(np.abs(n[s, 0]) > 0.9, y[s], x[s] * 1.41)
    t.col[s] *= 0.74
    seam(t, s, 0.055 - down, 0.010, 0.012, 0.85, 0.5)
    long = 0.045 + 0.10 * noise(np.stack([np.floor(along / 0.05) * 3.1, z[s] * 0, z[s] * 0], 1).astype(np.float32), 1.0, 2, 82)
    tick = line(along, 0.050, 0.016) * step(0.065, 0.075, down) * step(0.075 + long, 0.065 + long, down)
    t.col[s] *= 1 - 0.75 * tick[:, None]
    t.h[s] -= 0.006 * tick
    t.col[s] *= (1 - 0.35 * step(0.18, 0.33, down))[:, None]
    s = t["hopper"] & (n[:, 2] > 0.9)
    seam(t, s, np.where(z[s] < 0.7, (x[s] + 0.843) + (y[s] + 1.5) * 0.55, 9), 0.010)
    # Wedges: one joint behind the nose, a dark foot.
    s = t["crate"]
    seam(t, s, x[s] + 1.42, 0.011)
    seam(t, s, np.where(n[s, 0] < 0.7, x[s] + 1.86, 9), 0.009)
    t.col[s] *= (1 - 0.55 * step(HIGH + 0.045, HIGH + 0.005, z[s]))[:, None]
    s = t["notch"]
    t.col[s] = rgb(20, 19, 19)
    t.rough[s] = 0.95
    s = t["steel"]
    t.col[s] = rgb(84, 82, 80) * (0.5 + noise(t.p[s], 12, 3, 63))[:, None]
    t.rough[s], t.metal[s] = 0.6, 0.5


def paint_hall(t):
    """The room behind the door: posts, lit strips and lockers are painted on its walls."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = t.p.T
    n = t.n
    s = t["inner"]
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    t.col[s] = mix(rgb(78, 79, 86), rgb(110, 108, 106), noise(t.p[s], 2.0, 3, 73))
    t.rough[s] = 0.85
    s = t["inner"] & (np.abs(n[:, 2]) < 0.5)
    u, v = np.where(np.abs(n[s, 0]) > 0.5, y[s] + 10, x[s]), z[s]
    for c in (-2.22, -1.72, -1.22, 9.28, 10.72):
        plate(t, s, u, v, (c - 0.06, c + 0.06, 0.0, 1.80), 0.03, 0.0, None, 1.15, False)
    for u0, u1, v0 in ((-2.12, -1.82, 1.00), (-1.62, -1.32, 1.00), (9.5, 10.5, 1.28)):
        lit = step(-0.004, 0.004, box_sdf(u, v, u0, u1, v0, v0 + 0.05))
        t.col[s] = mix(t.col[s], rgb(230, 180, 110), lit)
        t.glow[s] = mix(t.glow[s], rgb(190, 120, 50), lit)
    plate(t, s, u, v, (-1.64, -1.30, 0.08, 0.80), 0.03, 0.02, np.array((1.9, 1.35, 0.62)))
    plate(t, s, u, v, (9.45, 10.55, 0.08, 1.12), 0.02, 0.03, None, 0.8)
    s = t["hallfloor"]
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    t.col[s] = rgb(74, 75, 75) * (0.7 + 0.6 * noise(t.p[s], 4, 4, 74))[:, None]
    t.rough[s], t.metal[s] = 0.75, 0.25
    edge = np.minimum(y[s] - Y0, Y1 - y[s])
    hazard(t, s, (x[s] + y[s]) * 0.4, 0.75 * step(0.30, 0.28, edge) * step(0.16, 0.18, edge))


def paint_pad(t):
    """Stained concrete, the worn apron before the door, cleats and fanned-out marks of the vehicles."""
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    yard(t, t["foot"], 1.15)
    s = t["floor"]
    yard(t, s, 1.02)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    # Seen bare while the building unfolds.
    inside = (u > WEST) & (u < FRONT) & (v > np.where(u < BACK, -2.26, LO[0])) & (v < np.where(u < -1.02, 2.99, NORTH))
    t.ao[s] = np.where(inside, 0.95, t.ao[s])
    rim = np.min([u + 4.0, 4.0 - u, v + 3.0, 3.0 - v, (4.0 - u + (v + 1.2) * 0.88) * 0.75], axis=0)
    ochre = step(0.75, 0.0, rim + 1.1 * (noise(p, 1.6, 5, 86) - 0.5)) * step(0.2, 1.4, u)
    ochre = np.maximum(ochre, 0.9 * step(2.6, 3.7, u + 0.35 * v + 1.8 * (noise(p, 1.3, 4, 87) - 0.5)))
    t.col[s] = mix(t.col[s], rgb(158, 126, 66) * (0.8 + 0.4 * noise(p, 9, 3, 88))[:, None], 0.62 * ochre)
    t.col[s] *= np.array((1.05, 1.02, 0.92))
    # Kerb between the feet of the struts.
    plate(t, s, u, v, (-2.165, -1.068, -2.95, -2.80), 0.02, 0.0, None, 1.12, False)
    # Rays from the door outwards.
    a, r = np.degrees(np.arctan2(v, u + 0.45)), np.hypot(u + 0.45, v)
    rays = np.zeros(len(u))
    for i, at in enumerate((-62, -47, -36, -24, -13, -3, 9, 20, 33, 46)):
        width = 0.030 + 0.012 * (i % 3)
        d = np.abs(a - at - 1.2 * np.sin(r * 1.7 + i)) * r * 0.01745
        rays = np.maximum(rays, step(width, width * 0.4, d) * step(1.5 + 0.2 * (i % 2), 1.9, r) * step(4.6 + 0.3 * (i % 3), 3.2, r))
    rays *= step(0.28, 0.46, noise(p, (3, 3, 1), 4, 89))
    t.col[s] = mix(t.col[s], rgb(110, 84, 44), 0.62 * rays)
    bound = np.minimum(np.minimum(u - 0.10, (1.11 + (v + 1.02) * 0.24) - u), np.minimum(v + 1.05, 1.10 - v))
    bound = np.minimum(bound, (2.04 - u - np.abs(v - 0.55) * 0.9) * 0.7)
    apron = step(-0.005, 0.010, bound)
    chipped = step(0.36, 0.44, noise(p, 5, 4, 71)) * (0.6 + 0.4 * step(0.25, 0.45, noise(p, 17, 3, 72)))
    stripe = step(0.44, 0.56, np.abs(((v - u) / 0.36) % 1 - 0.5) * 2)
    t.col[s] = mix(t.col[s], mix(rgb(34, 32, 30), rgb(204, 148, 38), stripe) * (0.8 + 0.35 * noise(p, 12, 3, 75))[:, None], apron * (0.30 + 0.65 * chipped))
    for at, far, k in ((-0.78, 2.4, 0.85), (-0.52, 1.8, 0.45), (0.30, 1.6, 0.6), (0.74, 2.2, 0.8)):
        track = step(0.085, 0.07, np.abs(v - at)) * step(0.08, 0.13, u) * step(far, far * 0.55, u)
        t.col[s] *= 1 - (k * 0.85 * track * line(u, 0.066, 0.030) * step(0.26, 0.45, noise(p, 4, 3, 74)))[:, None]
    # Shade and oil where the building stands on it.
    t.col[s] *= (1 - 0.25 * step(0.5, 0.0, np.maximum(u - 0.19, 0) + np.maximum(np.abs(v) - 1.4, 0)) * step(0.45, 0.6, noise(p, 3, 4, 76)))[:, None]


def paint(t, variant):
    from paint_lib import fractures, mix, noise, rgb, step

    import numpy as np

    if variant == "door":
        paint_door(t)
        return
    x, y, z = t.p.T
    s = t["deck"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)  # seen bare while the building unfolds
    worn(t, t["cheek"], SAND, 3, 0.7)
    worn(t, t["crate"], SAND, 5, 0.7, 1.0)
    worn(t, t["mouth"], SAND, 10, 0.6)
    worn(t, t["board"], SAND, 9)
    worn(t, t["fanroof"], SAND, 12, 0.9, 1.2)
    worn(t, t["block"], BROWN, 7)
    worn(t, t["wall"], BROWN, 14)
    worn(t, t["roof"], TEAM, 16, 1.0, 0.8, True)
    worn(t, t["annex"], TEAM, 21, 1.25, 0.9, True)
    worn(t, t["slope"], TEAM, 26, 0.7, 0.7, True)
    worn(t, t["hopper"], TEAM, 28, 0.5, 0.8, True)
    paint_slats(t)
    paint_roof(t)
    paint_low_roof(t)
    paint_rear(t)
    paint_annex(t)
    paint_cheeks(t)
    paint_deck(t)
    paint_frame(t)
    paint_walls(t)
    paint_hall(t)
    paint_pad(t)
    s = t["lamp"]
    middle = np.min([np.hypot(y[s] - at, z[s] - h) for _, (_, at, h, _) in LAMPS], axis=0) if s.any() else 0
    glass = step(0.078, 0.070, middle)
    t.col[s] = mix(rgb(40, 40, 44), rgb(236, 238, 240), glass)
    t.glow[s] = mix(np.zeros(3, np.float32), rgb(120, 122, 126), glass)
    t.rough[s] = 0.25
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(220, 60, 30), rgb(230, 44, 14), 0.35
    s = s & (z < HIGH + 0.149)
    t.col[s], t.glow[s] = rgb(30, 28, 28), 0
    # Dirt low down.
    low = t["slope annex hopper cheek block wall mouth fanroof frame pipe"]
    dust = step(0.42, 0.04, z[low] + 0.28 * (noise(t.p[low], 5, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(84, 72, 54), 0.50 * dust * (1 - 0.45 * t.team[low]))
    s = t["torn"]
    t.col[s] = rgb(52, 47, 44) * (0.45 + noise(t.p[s], 12, 4, 9))[:, None]
    t.rough[s] = 0.95
    if variant == "damaged":
        crack = fractures(t.p * 0.7) * t["roof slope annex hopper cheek crate fanroof block wall mouth board floor deck"]
        crack = crack * step(0.52, 0.60, noise(t.p, 1.1, 2, 32)) * (1 - 0.5 * t["floor"])
        t.col *= 1 - 0.75 * crack[:, None]
        t.h -= 0.006 * crack
        soot = np.zeros(len(t.p))
        for (cx, cy, cz), near, far_ in (((-1.62, -2.0, 1.05), 0.34, 0.85), ((-3.52, -1.32, 1.62), 0.24, 0.62), ((-0.93, 0.0, KNEE[1]), 0.22, 0.60), ((-0.6, 1.4, 1.5), 0.10, 0.5)):
            d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
            soot = np.maximum(soot, step(far_, near, d + 0.45 * (noise(t.p, 4, 4, 33) - 0.5)))
        t.col[:] = mix(t.col, rgb(26, 25, 27), 0.82 * soot)
        t.team *= 1 - 0.5 * soot
        t.glow *= (1 - soot)[:, None]
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
