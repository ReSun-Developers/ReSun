"""GDI War Factory (GAWEAP), 4x3 cells. Vehicles leave towards +X.

The shapes are those of the clay in gdi_war_factory_clay.json: every solid with its corners and sides, every pipe, lamp and fan
as a middle line with a radius. shape() takes them as they are and only leaves out what nobody sees, hollows the hall and
opens the door side. Plates, seams, slats, windows, louvres, bolts, fan blades and wear are painted: colour, height and
light edges (see under "Paint"). Extra meshes: three red lamps and the inside of the hall.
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
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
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
            # The lower edge dips under the next leaf: a step of 6 mm is less than a pixel and would show as a dotted line.
            x, z = polar(r - (0.0065 if i == 0 and k < LEAVES - 1 else 0), mix(a0, a1, i / n))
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
# Only materials, plate layouts and places of dirt; the recipes are in materials.py, the rules in TEXTURING.md.
# Team colour as in the original: high roof, slats, annex and the boxes beside the slats.


def paint_roofs(t):
    """High roof (team), low roof with the fans, channel of the pipe."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    m.coat(t, t["roof"], "team")
    s = t["roof"] & (t.n[:, 2] > 0.95)
    m.raised(t, s, x[s], y[s], (-3.82, -3.32, -1.22, -0.66), 3)
    m.seam(t, s, np.where(x[s] > PIPE_X, y[s] + 0.80, 9), "roof")
    (ya, za), (yb, zb) = SLANT
    s = t["roof"] & (t.n[:, 1] < -0.3) & (np.abs(t.n[:, 0]) < 0.3)
    u, v = x[s], ((y[s] - ya) * (yb - ya) + (z[s] - za) * (zb - za)) / math.hypot(yb - ya, zb - za)
    m.seam(t, s, np.where(u > PIPE_X, v - 0.30, 9))
    m.seam(t, s, np.where((u > PIPE_X) & (v < 0.30), u + 2.66, 9))
    for a in (-3.82, -3.46):
        m.hole(t, s, u, v, (a, a + 0.27, 0.27, 0.42), "glass", 0.02, 0.045)

    s = t["fanroof"] & (t.n[:, 2] > 0.9)
    u, v = x[s], y[s]
    m.plates(t, s, u, v, [(-9, PIPE_X, -9, 0.46, "gdi_main"), (-9, PIPE_X, 0.46, 9, "gdi_light"), (PIPE_X, 9, -9, 0.10, "gdi_dark"),
                          (PIPE_X, 9, 0.10, 1.04, "gdi_main"), (PIPE_X, 9, 1.04, 9, "gdi_light")], "roof")
    m.hatch(t, s, u, v, (-2.86, -2.54, 0.30, 0.84))
    m.coat(t, t["ring"], "steel_dark")
    for (cx, cy, _, r), *_ in FANS:
        m.seam(t, s, np.hypot(u - cx, v - cy) - r - 0.075, "roof")
    f = t["fan"]
    m.coat(t, f, "gap")
    for (cx, cy, _, _), *_, (_, _, _, r) in FANS:
        d = np.hypot(x - cx, y - cy)
        k = f & (d < r + 0.02) & (t.n[:, 2] > 0.7)
        a, q = np.arctan2(y[k] - cy, x[k] - cx), d[k] / r
        turn_ = ((a + 1.25 * q) / (math.tau / 6)) % 1
        blade = np.maximum(step(0.12, 0.18, turn_) * step(0.80, 0.70, turn_) * step(0.96, 0.90, q), step(0.32, 0.28, q))
        t.col[k] = mix(t.col[k], m.shade(m.P["steel_dark"][None], -12), blade)
        t.h[k] += 0.030 * turn_ * blade
        t.ao[k] = np.maximum(t.ao[k], 0.75)
    # One line over all the faces that the pipe crosses.
    s = t["roof fanroof"] & ((t.n[:, 1] < -0.3) | (t.n[:, 2] > 0.3)) & (np.abs(x - PIPE_X) < 0.22) & (y < 1.5)
    ground = step(0.115, 0.105, np.abs(x[s] - PIPE_X))
    t.col[s] = mix(t.col[s], m.P["machinery"], ground)
    t.team[s] *= 1 - ground
    t.h[s] -= 0.035 * step(0.120, 0.100, np.abs(x[s] - PIPE_X))


def paint_slats(t):
    """Boards that overlap like roof tiles, with a smooth lighter band across them."""
    import materials as m
    import numpy as np
    from paint_lib import step

    m.coat(t, t["slope"], "team")
    s = t["slope"] & (t.n[:, 1] < -0.3) & (t.n[:, 2] > 0.3)
    x, y, z = t.p[s].T
    run = ((y - LO[0]) * (HI[0] - LO[0]) + (z - LO[1]) * (HI[1] - LO[1])) / SLOPE
    band = step(BAND[0], BAND[0] + 0.006, run) * step(BAND[1], BAND[1] - 0.006, run)
    f = (run / 0.14) % 1
    m.darken(t, s, (1 - band) * (4 + 9 * step(0.60, 0.85, f) + 18 * step(0.84, 0.90, f)) - 3 * band)
    t.h[s] += (1 - band) * 0.030 * (1 - f) + band * 0.040
    m.runs(t, s, x, run, np.where(run < BAND[0], BAND[0] - run, 1.62 - run))
    m.seam(t, s, np.where(band > 0.5, x + 1.50, 9))
    m.seam(t, s, np.minimum(np.abs(run - BAND[0]), np.abs(run - BAND[1])))


def paint_rear(t):
    """The dark block below the slit with the sockets of the pipes; walls towards the rear edge of the map."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    m.coat(t, t["block"], "gdi_dark", -5)
    s = t["block"] & (t.n[:, 1] < -0.5)
    u, v = x[s], z[s]
    m.plates(t, s, u, v, [(-9, -3.48, -9, 0.56, "gdi_dark"), (-9, -3.48, 0.56, 0.98, "gdi_main"), (-3.48, 9, 0.68, 0.98, "gdi_dark"),
                          (-3.48, -2.94, -9, 0.68, "gdi_main"), (-2.94, 9, -9, 0.68, "gdi_light"), (-9, 9, 0.98, 9, "gdi_shade")])
    m.vent(t, s, u, v, (-3.86, -3.58, 0.18, 0.44))
    m.hatch(t, s, u, v, (-2.84, -2.49, 0.16, 0.56))
    for a, c, r in ((-3.70, 0.82, 0.075), (-3.30, 0.42, 0.075), (PIPE_X, 0.90, 0.060)):
        d = np.hypot(u - a, v - c)
        t.col[s] = mix(t.col[s], m.P["steel_dark"], step(r + 0.062, r + 0.054, d))
        t.col[s] = mix(t.col[s], m.P["gap"], step(r + 0.022, r + 0.012, d))
        t.h[s] += 0.02 * step(r + 0.070, r + 0.050, d)
    m.spill(t, s, u, v, [(-3.78, 0.16, 0.12, 0.14), (-3.70, 0.70, 0.13, 0.12), (-3.30, 0.30, 0.22, 0.12)])
    s = t["block fanroof"] & (t.n[:, 0] < -0.9)
    u, v = y[s], z[s]
    m.plates(t, s, u, v, [(-9, -0.32, -9, 0.60, "gdi_dark"), (-9, -0.32, 0.60, 9, "gdi_main"), (-0.32, 0.55, -9, 0.80, "gdi_main"),
                          (0.55, 9, -9, 0.80, "gdi_light"), (-0.32, 9, 0.80, 9, "gdi_dark")])
    m.vent(t, s, u, v, (0.80, 1.28, 0.28, 0.63))
    s = t["fanroof"] & (np.abs(t.n[:, 1]) > 0.5)
    m.coat(t, s, "gdi_dark")


def paint_annex(t):
    """Team box at the back with its open end: a collar, a grey room and yellow lockers."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = t.p.T
    m.coat(t, t["annex"], "team")
    s = t["annex"] & (t.n[:, 2] > 0.9)
    u, v = x[s], y[s]
    m.seam(t, s, np.where(np.abs(v - 2.2) < 9, u + 1.72, 9), "roof")
    m.seam(t, s, np.where(u < -1.72, v - 2.42, 9), "roof")
    m.seam(t, s, np.where((u < -1.72) & (v < 2.42), u + 3.02, 9), "roof")
    m.raised(t, s, u, v, (-2.72, -2.02, 1.72, 2.20), 3)
    s = t["annex"] & (t.n[:, 1] > 0.3)
    m.seam(t, s, np.where(z[s] < 0.544, x[s] + 2.4, 9))
    m.coat(t, t["mouth"], "gdi_main")
    s = t["mouth"] & (t.n[:, 0] > 0.9)
    m.coat(t, s, "gdi_light")
    s = t["mouth"] & (t.n[:, 2] > 0.9) & (z > 0.5)
    m.plates(t, s, x[s], y[s], [(-9, 9, -9, 2.36, "gdi_main"), (-9, 9, 2.36, 9, "gdi_dark")], "roof")
    s = t["alcove"]
    m.coat(t, s, "steel_dark")
    lamp = lambda k: rgb(96, 60, 9) * k[:, None]  # noqa: E731
    s = t["alcove"] & (t.n[:, 1] < -0.9)
    for u0 in (-0.885, -0.735):
        inside = m.hole(t, s, x[s], z[s], (u0, u0 + 0.12, 0.19, 0.37), "warning", 0, 0, deep=-0.01)
        t.glow[s] = np.maximum(t.glow[s], lamp(inside))
    s = t["locker"]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    m.coat(t, s, "gap")
    a, c = (y[s] - 1.70) / 0.21, (z[s] - 0.19) / 0.150
    near = np.minimum(np.minimum(a % 1, 1 - a % 1) * 0.21, np.minimum(c % 1, 1 - c % 1) * 0.15)
    lid = step(0.015, 0.022, near) * (a < 3) * (a > 0) * (c > 0) * (c < 2)
    t.col[s] = mix(t.col[s], m.P["warning"] * (0.85 + 0.15 * noise(t.p[s], 5, 2, 85))[:, None], lid)
    t.glow[s] = lamp(lid)


def paint_cheeks(t):
    """Arch, foot and flat side of the two pieces beside the door, with the slots of the original on the shoulder."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    n, cheek = t.n, t["cheek"]
    r, a = np.hypot(x - AX, z - AZ), np.degrees(np.arctan2(z - AZ, x - AX))
    m.coat(t, cheek, "gdi_main")
    # Outer side: the arch is a lighter band along the outline, the foot a plate of its own.
    s = cheek & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) > 1.3)
    arch, low = (r[s] > 0.80) & (z[s] > 0.66), z[s] <= 0.66
    for mask, name in ((arch, "gdi_light"), (low & (x[s] > -0.30), "gdi_dark")):
        one = np.zeros(len(s), bool)
        one[np.flatnonzero(s)[mask]] = True
        m.coat(t, one, name)
    m.seam(t, s, np.where(z[s] > 0.66, r[s] - 0.80, 9))
    m.seam(t, s, z[s] - 0.66)
    m.seam(t, s, np.where(low, x[s] + 0.30, 9))
    # Over the arch: q runs across, w along it.
    s = cheek & (np.abs(n[:, 1]) < 0.3) & (z > 0.70) & (z < 1.60) & (x > -0.52)
    q, w = np.abs(y[s]) - 1.08, a[s] * 0.0178
    m.plates(t, s, q, w, [(-9, 9, -9, 0.60, "gdi_main"), (-9, 9, 0.60, 1.06, "gdi_light"), (-9, 9, 1.06, 9, "gdi_dark")])
    m.vent(t, s, q, w, (0.10, 0.35, 0.68, 0.98))
    # Foot: a flap on its slope, a dark sole.
    s = cheek & (np.abs(n[:, 1]) < 0.3) & (z < 0.70) & (z > 0.244) & (n[:, 0] > 0.3)
    q, v = np.abs(y[s]) - 1.08, (z[s] - 0.243) / 0.447 * 0.53
    m.plates(t, s, q, v, [(-9, 9, -9, 9, "gdi_light")])
    m.hatch(t, s, q, v, (0.10, 0.34, 0.08, 0.40), -5)
    s = cheek & (n[:, 0] > 0.9) & (z < 0.25)
    m.coat(t, s, "machinery")
    # The dark rubber along the drum, on the arch and on its inner side.
    s = cheek & (np.abs(n[:, 1]) < 0.3) & (z > 0.244)
    t.col[s] = mix(t.col[s], m.P["rubber"], step(0.050, 0.042, np.abs(y[s]) - 1.08))
    s = cheek & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) < 1.3)
    m.coat(t, s, "gdi_shade")
    lip = np.maximum(step(0.955, 0.945, r[s]) * (z[s] > AZ), step(0.055, 0.045, x[s] - 0.187 + 0.17 * (z[s] - 0.05) / 0.55) * (z[s] <= AZ))
    t.col[s] = mix(t.col[s], m.P["rubber"], lip)
    t.h[s] += 0.015 * lip


def paint_frame(t):
    """Struts, wall over the door, lamps, pipes: the dark outline of the building."""
    import materials as m
    import numpy as np

    x, y, z = t.p.T
    m.coat(t, t["frame header"], "machinery", 3)
    s = t["frame"] & ((x < -2.2) | (x > -1.03))
    along = np.where(y[s] < KNEE[0], np.hypot(y[s] - KNEE[0], z[s] - KNEE[1]), y[s] - KNEE[0] + 40)
    for at, half in ((0.20, 0.09), (1.24, 0.09), (40.22, 0.09), (41.72, 0.08), (43.05, 0.09)):  # clamps
        d = half - np.abs(along - at)
        one = np.zeros(len(s), bool)
        one[np.flatnonzero(s)[d > 0]] = True
        m.coat(t, one, "machinery", 9)
        t.h[s] += 0.012 * (d > 0)
    s = t["frame header"] & (t.n[:, 0] > 0.9) & (x > -0.86) & (z > 1.50) & (y > SOUTH)
    for _, (_, at, _, _) in LAMPS:
        d = m.box(y[s], z[s], at - 0.065, at + 0.065, 1.54, 1.83)
        m.stripes(t, s, (y[s] + z[s]) * 0.707, (d > 0).astype(np.float32), 0.13)
        t.h[s] += 0.012 * (d > 0)
    s = t["pipe"]
    m.coat(t, s, "steel_dark", -6)
    for at in (-1.02, -0.10, 0.92):  # flanges
        ring = (np.abs(y[s] - at) < 0.045) & (x[s] > -3.2)
        m.darken(t, s, -12.0 * ring)
        t.h[s] += 0.012 * ring
    m.coat(t, t["lampbody"], "machinery")
    s = t["lamp"]
    middle = np.min([np.hypot(y[s] - at, z[s] - h) for _, (_, at, h, _) in LAMPS], axis=0) if s.any() else 0
    m.coat(t, s, "machinery")
    glass = np.clip((0.078 - middle) / 0.008, 0, 1)[:, None]
    t.col[s] = t.col[s] * (1 - glass) + np.array((0.94, 0.90, 0.82), np.float32) * glass
    t.glow[s] = np.array((0.50, 0.46, 0.39), np.float32) * glass
    t.rough[s] = 0.25
    s = t["red"]
    m.coat(t, s, "machinery")
    s = s & (z >= HIGH + 0.149)
    t.col[s], t.glow[s], t.rough[s] = (0.75, 0.10, 0.06), (0.88, 0.15, 0.05), 0.35


def paint_deck(t):
    """Dark sheet over the hall, with gratings beside the wedges."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    s = t["deck"]
    u, v, _ = t.p[s].T
    m.plates(t, s, u, v, [(-9, -1.62, -9, -0.60, "steel_dark"), (-1.62, 9, -9, -0.60, "steel_dark", 6), (-9, 9, -0.60, 0.98, "steel_dark", -3),
                          (-9, -1.40, 0.98, 9, "steel_dark", 5), (-1.40, 9, 0.98, 9, "steel_dark")], "roof")
    for v0, v1 in ((-0.655, -0.505), (0.065, 0.295), (0.865, 0.985)):
        inside = m.hole(t, s, u, v, (-2.18, -1.05, v0, v1), frame=0)
        t.col[s] = mix(t.col[s], m.P["steel_dark"], inside * step(0.0, 0.05, np.abs((u / 0.10) % 1 - 0.5) - 0.25))
    m.raised(t, s, u, v, (-2.10, -1.74, -1.14, -0.80), 0, name="gdi_light")
    m.raised(t, s, u, v, (-1.52, -1.16, -1.20, -0.76), 6)
    m.vent(t, s, u, v, (-2.08, -1.56, 1.10, 1.38))
    t.ao[s] = np.maximum(t.ao[s], 0.55)  # seen bare while the building unfolds


def paint_walls(t):
    """Side of the slope and of the hall, the board over the slats, the team boxes, the wedges."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    n = t.n
    m.coat(t, t["wall"], "gdi_dark")
    s = t["wall"] & (n[:, 0] > 0.9)
    m.plates(t, s, y[s], z[s], [(-9, -2.10, -9, 0.60, "gdi_dark"), (-2.10, 9, -9, 0.60, "gdi_shade"), (-9, 9, 0.60, 9, "gdi_dark")])
    m.coat(t, t["board"], "gdi_light")
    s = t["hopper"]
    m.coat(t, s, "team")
    s = s & (n[:, 2] < 0.5)
    down = np.where(z[s] > 0.7, 1.057, 0.50) - z[s]
    along = np.where(np.abs(n[s, 0]) > 0.9, y[s], x[s] * 1.41)
    m.seam(t, s, down - 0.075)
    slots = step(0.0, 0.05, np.abs((along / 0.13) % 1 - 0.5) - 0.26) * step(0.150, 0.158, down) * step(0.232, 0.224, down) * (z[s] < 0.7)
    t.col[s] = mix(t.col[s], m.shade(m.P["gdi_red"][None], -9), slots)
    t.team[s] *= 1 - slots
    s = t["crate"]
    m.plates(t, s, x[s], y[s], [(-9, -1.90, -9, 9, "gdi_light"), (-1.90, -1.36, -9, 9, "gdi_main"), (-1.36, 9, -9, 9, "gdi_dark")])
    m.coat(t, t["notch"], "gap")
    m.coat(t, t["steel"], "steel_dark")


def paint_hall(t):
    """The room behind the door: posts, lit strips and lockers are painted on its walls."""
    import materials as m
    import numpy as np
    from paint_lib import mix, rgb, step

    x, y, z = t.p.T
    n = t.n
    s = t["inner"]
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    m.coat(t, s, "steel_dark")
    s = t["inner"] & (np.abs(n[:, 2]) < 0.5)
    u, v = np.where(np.abs(n[s, 0]) > 0.5, y[s] + 10, x[s]), z[s]
    for c in (-2.22, -1.72, -1.22, 9.28, 10.72):
        m.raised(t, s, u, v, (c - 0.06, c + 0.06, 0.0, 1.80), 8, 0.02, 0)
    m.raised(t, s, u, v, (-1.64, -1.30, 0.08, 0.80), 0, name="gdi_main")
    m.raised(t, s, u, v, (9.45, 10.55, 0.08, 1.12), -8)
    for u0, u1, v0 in ((-2.12, -1.82, 1.00), (-1.62, -1.32, 1.00), (9.5, 10.5, 1.28)):
        lit = step(-0.004, 0.004, m.box(u, v, u0, u1, v0, v0 + 0.06))
        t.col[s] = mix(t.col[s], rgb(255, 236, 200), lit)
        t.glow[s] = mix(t.glow[s], rgb(190, 130, 60), lit)
    s = t["hallfloor"]
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    m.coat(t, s, "steel_dark", -3)
    edge = np.minimum(y[s] - Y0, Y1 - y[s])
    m.stripes(t, s, (x[s] + y[s]) * 0.707, step(0.32, 0.31, edge) * step(0.14, 0.15, edge), 0.30, 0.6)


def paint_pad(t):
    """The slab: bare concrete without joints, as in Westwood's render. Its life comes from the traffic out of the door."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    m.concrete(t, t["foot"])
    s = t["floor"]
    m.concrete(t, s)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    # Seen bare while the building unfolds.
    inside = (u > WEST) & (u < FRONT) & (v > np.where(u < BACK, -2.26, LO[0])) & (v < np.where(u < -1.02, 2.99, NORTH))
    t.ao[s] = np.where(inside, 0.95, t.ao[s])
    rim = np.min([4.0 - u, v + 3.0, 3.0 - v, (4.0 - u + (v + 1.2) * 0.88) * 0.75], axis=0)
    m.concrete(t, s, rim)
    bound = np.minimum(np.minimum(u - 0.10, (1.11 + (v + 1.02) * 0.24) - u), np.minimum(v + 1.05, 1.10 - v))
    bound = np.minimum(bound, (2.04 - u - np.abs(v - 0.55) * 0.9) * 0.7)
    m.stripes(t, s, (v - u) * 0.707, step(-0.005, 0.010, bound), 0.52, 0.75)
    # One vehicle left straight, one turned a little to each side: centre at the door, slope, distance between the tracks, strength.
    out = 0.6 * step(0.06, 0.14, u)
    for i, (at, turn, apart, k) in enumerate(((0.02, 0.02, 1.02, 1.0), (-0.16, -0.15, 0.94, 0.35), (0.20, 0.17, 1.10, 0.25))):
        for side in (-0.5, 0.5):
            m.tracks(t, s, u, v - at - turn * np.maximum(u, 0) ** 1.4 / 1.6 - side * apart, k * out, 5 * i + side)
    # Others turned off to both sides, as the tracks of the original fan out: side, start, radius, angle, distance between the tracks, strength.
    for i, (to, at, start, radius, turn, apart, k) in enumerate(((-1, 0.05, 0.75, 1.75, 62, 1.02, 0.8), (-1, 0.00, 0.35, 1.30, 84, 0.94, 0.3),
                                                                 (1, 0.05, 0.85, 1.70, 58, 1.02, 0.75), (1, 0.00, 0.40, 1.25, 82, 0.94, 0.25))):
        along, across = m.curve(u, to * v - at, start, radius, turn)
        for side in (-0.5, 0.5):
            m.tracks(t, s, along, across - side * apart, k * out, 20 + 5 * i + side)
    for a, b, size in ((1.45, -0.28, 0.14), (2.55, 0.10, 0.12)):  # oil
        d = np.hypot((u - a) * 0.8, v - b) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.60 * step(size, size * 0.4, d))
    near = np.maximum(u - 0.19, 0) + np.maximum(np.abs(v) - 1.5, 0)
    m.smudge(t, s, "mud", 0.35 * step(0.40, 0.05, near + 0.5 * (noise(p, 3, 3, 76) - 0.5)))


def red_parts(t):
    """Worn red primer, as in the original: the wall with the sockets of the pipes, and the roof between the boxes and the lamps."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    s = t["block"] & (t.n[:, 1] < -0.5)
    p, c = t.p[s], t.col[s]
    painted = step(0.12, 0.25, (c.max(1) - c.min(1)) / np.maximum(c.max(1), 0.01))
    m.retint(t, s, to=(39, 25), w=painted * (0.45 + 0.55 * step(0.40, 0.55, noise(p, 2.4, 4, 140))))
    m.darken(t, s, 9 * painted)
    s = t["deck"]
    p = t.p[s]
    k = 0.9 * step(-1.62, -1.40, p[:, 0] + 0.35 * (noise(p, 2.2, 4, 141) - 0.5)) * step(0.36, 0.50, noise(p, 3.2, 4, 142))
    k *= 1 - 0.8 * step(0.52, 0.60, noise(p, 9, 4, 143))  # worn through to the sheet
    grey = t.col[s] @ np.array((0.3, 0.59, 0.11), np.float32)
    grey = np.clip(grey / np.maximum(np.median(grey), 0.01), 0.35, 1.2)
    t.col[s] = mix(t.col[s], 0.80 * m.P["gdi_red"] * grey[:, None], k)
    t.metal[s] *= 1 - k
    t.rough[s] = mix(t.rough[s], np.float32(0.6), k)


def paint_door(t):
    """Polished drum with the pattern of dark leaves that meet at its lower rim; painted slats below."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    s = t["door"]
    m.coat(t, s, "polished")
    p = t.p[s]
    cloud = noise(p, (2.2, 1.6, 2.2), 5, 90) - 0.5
    m.darken(t, s, -95 * cloud * step(0.02, 0.10, np.abs(cloud)) - 26 * (noise(p, (45, 3, 45), 3, 91) - 0.5))
    v = np.degrees(np.arctan2(z[s] - AZ, x[s] - AX)) / 90  # 0 at the lower rim, 1 at the deck
    u = (y[s] - Y0) / (Y1 - Y0)
    left, middle, right = 0.52 - 0.30 * v**1.9, 0.52 + 0.065 * np.sin(np.pi * np.clip(v / 0.95, 0, 1)), 0.52 + 0.37 * v**1.05
    for lo, hi, top, by in ((left, middle, 0.93, 38), (middle, right, 0.86, 28)):
        k = np.clip((u - lo) / np.maximum(hi - lo, 0.01), 0, 1)
        m.darken(t, s, by * (1 - 0.7 * k) * (u > lo) * (u < hi) * (v < top))
    for at in (left, middle, right):
        m.seam(t, s, np.where((v < 0.93) & (v > 0), (u - at) * 2.1, 9), "vehicle")
    rim = np.maximum(step(0.060, 0.050, np.minimum(u, 1 - u) * (Y1 - Y0)), step(0.040, 0.034, v))
    t.col[s] = mix(t.col[s], m.P["rubber"], rim)
    t.metal[s] *= rim < 0.5
    t.rough[s] = np.where(rim > 0.5, 0.75, t.rough[s])
    t.h[s] += 0.012 * rim
    s = t["slat"]
    m.coat(t, s, "steel_dark")
    w, h = (y[s] - Y0) / (Y1 - Y0), (z[s] - 0.05) / (AZ - 0.05)
    diag = w - (0.47 + 0.36 * h)
    m.darken(t, s, -7.0 * (diag > 0))
    m.seam(t, s, np.where(np.abs(t.n[s, 0]) > 0.6, diag * 2.0, 9), "vehicle")
    k = ((z[s] - 0.05) / (SLAT / 2)) % 1
    m.darken(t, s, 10 * step(0.26, 0.12, k) * (diag < 0))
    t.h[s] -= 0.004 * step(0.26, 0.12, k) * (diag < 0)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import fractures, noise, step

    if variant == "door":
        paint_door(t)
        m.contact(t, t["door slat"])
        m.retint(t, t["door slat"], strong=0.35)
        m.darken(t, t["slat"], 3)
        t.metal[t["slat"]] = step(0.30, 0.62, t.metal[t["slat"]])
        s = t["door"]
        t.metal[s] = np.where(t.rough[s] > 0.7, 0, m.KIND["polished"][3])
        return
    for part in (paint_roofs, paint_slats, paint_rear, paint_annex, paint_cheeks, paint_frame, paint_deck, paint_walls, paint_hall, paint_pad):
        part(t)
    body = t["slope annex hopper cheek block wall mouth fanroof frame pipe"]
    whole = t["cheek crate fanroof block mouth board wall roof annex slope hopper"]
    m.flakes(t, whole & (t.team < 0.5))
    m.flakes(t, t["roof annex slope hopper"], k=0.8)
    m.weathered(t, t["roof annex slope hopper"])
    m.rubbed(t, t["frame header pipe ring lampbody deck"])
    m.chips(t, t["cheek crate fanroof block mouth board"])
    m.chips(t, t["roof annex slope hopper"])
    m.foot(t, body, 0.05)
    m.grime(t, t["cheek crate fanroof block wall mouth board roof annex slope hopper"])
    m.contact(t, t["slope annex hopper cheek block wall mouth fanroof roof crate board deck floor foot"])
    m.finish(t, ~t["floor foot torn lamp red"])
    # The pieces beside the door are more olive than the boxes on the roof.
    m.retint(t, t["cheek"] & (t.team < 0.3), 8, 0.80)
    m.retint(t, t["wall mouth board"] & (t.team < 0.3), 6, 0.92)
    red_parts(t)
    s = t["torn"]
    m.coat(t, s, "machinery")
    m.smudge(t, s, "rust", 0.45 * step(0.52, 0.66, noise(t.p[s], 3.5, 4, 9)))
    if variant == "damaged":
        from scipy.spatial import cKDTree

        whole = t["roof slope annex hopper cheek crate fanroof block wall mouth board deck frame"]
        d, _ = cKDTree(t.p[s][t.p[s][:, 2] > 0.3][::7]).query(t.p[whole], distance_upper_bound=0.6, workers=8)
        m.wounds(t, whole, np.minimum(d, 9))
        near = np.zeros(len(t.p), np.float32)
        near[whole] = step(0.60, 0.25, np.minimum(d, 9))
        s = t["floor"]
        near[s] = 0.9 * step(2.1, 0.8, np.hypot(t.p[s, 0] + 0.7, t.p[s, 1] + 2.4))  # below the hole in the slats
        m.cracks(t, slice(None), fractures(t.p * 0.75) * step(0.45, 0.62, near + 0.3 * (noise(t.p, 2, 2, 32) - 0.5)))
