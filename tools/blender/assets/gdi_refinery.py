"""Tiberium Refinery of GDI, 4x3 cells: an own design for this side. Its layout follows Westwood's concept art, a few
ideas come from the building of the mod Rewire, others from the original sprite.

On a round body lie separate thick roof plates with dark gaps, two pairs of fans and a hatch of four metal panels; below
them runs a ring in the owner's colour. A wing with a level top, curved like a blade, stands on either side of the bay, which is open towards +X between two
leaning legs of rusty steel. Behind the drum two level bands run together in a pointed arch, as in the concept art: a
broad crescent on the left and a narrow one on the right, with a wedge-shaped pit for the tanks between them and the pair of
chimneys at the point. Two ball tanks stand on a ribbed platform outside the right band. The harvester docks where it does at Nod's refinery
(nod_refinery.py): its tail at x = 1.5, on the axis y = 0."""
import math

import gdi_harvester as harvester
import grabber
from buildup_poses import Bone, disc, late, mix, ramp
from kit import prune, solid

NAME = "gdi_refinery"
FOLDER, ART = "structures/gdi", "structures/gdi/refinery_art.tres"
SIZE = {"": 2048, "damaged": 2048, "flame": 256, "container": 1024, "container_damaged": 1024}
VARIANTS = ("", "damaged", "flame", "container", "container_damaged")
PARTS = ["plate", "deck", "wall", "rib", "box", "skirt", "joint", "leg", "floor", "team", "frame", "steel", "tank", "copper", "cap", "hatch", "dark", "black", "bay", "pad", "strip", "bowl", "lamp", "inner", "torn", "beam", "flame"]
PARTS += [name for name in grabber.PARTS + harvester.PARTS if name not in PARTS]  # for the grabber and the container
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 30.0
# The two lamps beside the bay flash together, 17 frames of two ticks.
CHASE = {"seconds": 34 / 15, "steps": 13, "row_delay": 0, "warm": (1.0, 0.92, 0.75), "pale": (1.0, 0.96, 0.85), "flare": (0.85, 0.80, 0.70), "deep": (0.55, 0.52, 0.45)}

MIDDLE, TOP, UNDER = (-0.65, 0.0), 1.62, 1.30  # the round roof
HATCH = (-1.40, 0.12, 0.72)  # from, to, half its width
FANS = [(x, y) for y in (-1.13, 1.13) for x in (-1.02, -0.26)]
CHIMNEY, SECOND, STACK = (-3.36, 0.50), (-3.26, 0.90), 2.78
TANK, SMALL = (-2.72, 0.27), (-1.92, 0.28)  # both stand upright in the pit
BALLS = ((-1.76, 2.04), (-0.36, 2.44))
BALL = (0.50, 1.24)  # radius, height of the middle
LEG = ((1.54, 1.46, 0.0), (1.08, 0.70, 1.42))  # one leg of the doorway, from foot to top
LAMPS = [(1.48, -0.67, 1.13), (1.48, 0.67, 1.13)]
PAD = [(0.60, -2.86), (1.02, -2.97), (2.35, -2.97), (3.97, -1.28), (3.93, 1.10), (3.64, 1.86), (2.47, 2.70), (1.75, 2.87), (0.70, 2.20), (-0.60, 0.95), (-0.60, -0.95), (0.0, -2.20)]
RAMP = [(2.84, -1.64), (2.84, 1.64), (1.74, 1.64), (1.74, -1.64)]  # the striped field lies in front of the doorway
FLOOR = [(1.70, -0.98), (1.70, 0.98), (-0.90, 1.06), (-0.90, -1.06)]

GRAB = grabber.Grabber(rail=0.90, inner=-0.82, outer=1.06, ceiling=UNDER, park=1.02, way=grabber.HIGH)

# Two wings with a level top. Seen from above each is a blade: "outer" bulges out, "inner" is hollow (start, pull and end of
# either curve), and a short straight edge cuts off the tip. The first joints end at the drum ("root": their directions).
# joints: where the plates of the deck meet, and their paint. walls: (side, from joint, to joint, low, high, paint, L up or down),
# heights in shares of the wall; all of it is painted.
LEVEL = 0.90
NEAR = {"bone": "near", "root": (225, 250, 275), "outer": ((-1.95, -1.20), (-1.40, -2.62), (0.58, -2.90)), "inner": ((0.12, -1.48), (0.00, -2.26), (0.67, -2.65)), "count": 7,
        "joints": (3, 6), "deck": (("gdi_dark", 6), ("gdi_sand", 15), ("gdi_main", 5)),
        "walls": (("outer", 0, 2, -1, 2, "gdi_dark", 6), ("outer", 2, 5, -1, 0.40, "gdi_shade", 7), ("outer", 2, 5, 0.40, 2, "gdi_light", 9), ("outer", 5, 7, -1, 2, "gdi_main", 7),
                  ("inner", 0, 5, -1, 2, "gdi_dark", 2), ("inner", 5, 7, -1, 0.46, "gdi_shade", 5), ("inner", 5, 7, 0.46, 2, "gdi_main", 5))}
FAR = {"bone": "far", "root": (60, 50), "outer": ((0.20, 1.58), (0.60, 2.64), (1.74, 2.84)), "inner": ((0.86, 1.08), (1.10, 2.08), (1.89, 2.62)), "count": 6,
       "joints": (3, 5), "deck": (("gdi_dark", 5), ("gdi_sand", 18), ("gdi_main", 4)),
       "walls": (("outer", 0, 3, -1, 2, "gdi_main", 7), ("outer", 3, 6, -1, 2, "gdi_dark", 5),
                 ("inner", 0, 3, -1, 2, "gdi_dark", 5), ("inner", 3, 6, -1, 0.40, "gdi_shade", 8), ("inner", 3, 5, 0.40, 2, "gdi_light", 9), ("inner", 5, 6, 0.40, 2, "gdi_main", 7))}


def curve(a, c, e, n):
    """n + 1 points from a to e on a curve that is pulled towards c."""
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, e)) for t in (i / n for i in range(n + 1))]


# The arch behind the drum: two more level plateaus, higher than the wings, given joint by joint. A number stands for a point
# inside the drum in that direction. "seen": first and last joint of either side that is not inside the drum.
BACK = 1.26
LEFT = {"bone": "shell", "level": BACK, "lines": ([256] + curve((-1.65, -1.74), (-3.03, -1.38), (-3.80, -0.02), 7), [240, 222, 206] + curve((-2.26, -0.68), (-2.76, -0.33), (-3.35, 0.14), 4) + [(-3.86, 0.14)]), "root": (0, 0, 0),
        "joints": (3, 5, 7), "deck": (("gdi_main", 4), ("gdi_dark", 6), ("gdi_sand", 18), ("gdi_main", 3)),
        "walls": (("outer", 0, 3, -1, 2, "gdi_main", 7), ("outer", 3, 5, -1, 0.52, "gdi_shade", 7), ("outer", 3, 5, 0.52, 2, "gdi_dark", 7), ("outer", 5, 8, -1, 2, "gdi_light", 7), ("inner", 0, 8, -1, 2, "gdi_dark", 5))}
RIGHT = {"bone": "shell", "level": BACK, "lines": ([(-3.62, 0.18), (-3.47, 0.58), (-3.28, 1.235), (-3.00, 1.17), (-2.74, 1.11), (-2.50, 1.13), (-2.17, 1.27), (-1.86, 1.47), 120],
                                                   [(-3.38, 0.18), (-3.28, 0.53), (-3.10, 0.98), (-2.88, 0.90), (-2.64, 0.82), (-2.40, 0.82), 148, 138, 126]), "seen": ((0, 8), (0, 6)),
         "joints": (2, 5), "deck": (("gdi_sand", 17), ("gdi_dark", 6), ("gdi_main", 5)),
         "walls": (("outer", 0, 2, -1, 2, "gdi_main", 7), ("outer", 2, 5, -1, 2, "gdi_dark", 7), ("outer", 5, 8, -1, 2, "gdi_main", 7), ("inner", 0, 8, -1, 2, "gdi_dark", 5))}
# The platform of the ball tanks, a third arc from the point to the far wing.
DECK = [(-3.26, 1.10)] + curve((-3.20, 1.42), (-2.50, 2.72), (-0.70, 2.90), 6) + [(0.10, 2.92), (0.85, 2.86), (1.45, 2.78), (0.55, 2.00), (0.10, 1.50), (-1.50, 1.20), (-2.30, 1.00), (-2.80, 1.00)]
PIPE_ENDS = ((-2.72, -0.76), (-3.36, -0.28))  # of the pipe on the left band
# Bites out of two outer walls when damaged: first and last joint, how far they reach into the deck, height of the floor inside.
TORN, BREAK = (2, 4, 0.34, 0.62), (3, 5, 0.52, 0.34)
EDGE = 0.10  # width of the coloured edge on top
BADGE = (-0.35, -2.16, 0.50, -16)  # emblem on the near wing: place, size and turn


# --- Plates.


def arc(b, line, start, end, segs, part):
    """Part of a ring around the Z axis; line is its closed outline of (radius, z)."""
    rows = []
    with solid(b):
        for i in range(segs + 1):
            a = math.radians(start + (end - start) * i / segs)
            rows.append([b.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in line])
        n = len(line)
        for lo, hi in zip(rows, rows[1:]):
            for i in range(n):
                b.face((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]), part)
            for i in (0, n - 1):
                b._seam(lo[i], hi[i])
        for row in (rows[0], rows[-1]):
            b.face(row, part)
            for i in range(n):
                b._seam(row[i], row[(i + 1) % n])


def patch(b, low, high, toward, part):
    """Armour plate without a back: the outline `high` over the outline `low`, looking along `toward`."""
    import numpy as np

    low, high = [np.array(p, float) for p in low], [np.array(p, float) for p in high]
    if sum(np.dot(np.cross(low[i] - low[0], low[i + 1] - low[0]), toward) for i in range(1, len(low) - 1)) < 0:
        low, high = low[::-1], high[::-1]
    lo, hi = [b.bm.verts.new(p) for p in low], [b.bm.verts.new(p) for p in high]
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        b.face((lo[i], lo[j], hi[j], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def spot(degrees, r, z=0.0):
    a = math.radians(degrees)
    return MIDDLE[0] + r * math.cos(a), MIDDLE[1] + r * math.sin(a), z


def clip(poly, other):
    """What two convex outlines (counter-clockwise) have in common."""
    out = list(poly)
    for i, a in enumerate(other):
        c = other[(i + 1) % len(other)]
        far = [(c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0]) for p in out]
        new = []
        for j, p in enumerate(out):
            q, sp, sq = out[(j + 1) % len(out)], far[j], far[(j + 1) % len(out)]
            if sp >= 0:
                new.append(p)
            if sp * sq < 0:
                k = sp / (sp - sq)
                new.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        out = new
    return out


def shrink(line, d):
    """The outline moved inwards by d."""
    out = []
    for i in range(len(line)):
        (x0, y0), (x, y), (x1, y1) = line[i - 1], line[i], line[(i + 1) % len(line)]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        nx, ny = -(y - y0) / a - (y1 - y) / c, (x - x0) / a + (x1 - x) / c
        k = min(1.6, 2 / max(nx * nx + ny * ny, 1e-6))
        out.append((x + nx * k * d, y + ny * k * d))
    return out


def flat(b, outline, z, up, part, cut=0.014):
    """Plate with a chamfered rim that lies on a level surface."""
    patch(b, [(x, y, z - 0.01) for x, y in outline], [(x, y, z + up) for x, y in shrink(outline, cut)], (0, 0, 1), part)


def block(b, outline, z0, z1, part, cap=True):
    with solid(b):
        b.loft([[(x, y, z) for x, y in outline] for z in (z0, z1)], part, cap=cap)


def blade(wing):
    """The points of a wing at its joints, from the root to the tip: along the outer and along the inner side."""
    if "lines" in wing:
        return tuple([q if isinstance(q, tuple) else spot(q, 1.62)[:2] for q in side] for side in wing["lines"])
    root = [spot(a, 1.60)[:2] for a in wing["root"]]
    outer = curve(*wing["outer"], wing["count"])
    return outer, root + curve(*wing["inner"], len(outer) - 1 - len(root))


def bank():
    """The two edges of the pit, each with the inner side on the right hand."""
    return blade(LEFT)[1][7:2:-1], blade(RIGHT)[1][:7]


def beads():
    """The small lamps on the slopes of the pit."""
    out = []
    for line in bank():
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            d = math.hypot(x1 - x0, y1 - y0)
            n = max(1, round(d / 0.21))
            for i in range(n):
                k = (i + 0.5) / n
                x, y = mix(x0, x1, k) + 0.10 * (y1 - y0) / d, mix(y0, y1, k) - 0.10 * (x1 - x0) / d
                if math.hypot(x - MIDDLE[0], y - MIDDLE[1]) > 1.92:
                    out.append((x, y, BACK - 0.32))
    return out


def inside(line, x, y):
    """Whether a place lies in an outline of any shape."""
    hit = False
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


def round_(line):
    """The same outline, counter-clockwise."""
    return line if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(line, line[1:] + line[:1])) > 0 else line[::-1]


def follow(b, line, profile, part):
    """Bar along a line of (x, y, z) with sharp corners; profile: closed outline of (outwards, up). Outwards is on the
    right hand when walking along the line."""
    rows = []
    for i, (x, y, z) in enumerate(line):
        ways = []
        for p, q in ([(line[i - 1], line[i])] if i else []) + ([(line[i], line[i + 1])] if i + 1 < len(line) else []):
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            ways.append(((q[1] - p[1]) / d, -(q[0] - p[0]) / d))
        nx, ny = sum(w[0] for w in ways), sum(w[1] for w in ways)
        k = len(ways) / (nx * nx + ny * ny)
        rows.append([(x + nx * k * o, y + ny * k * o, z + u) for o, u in profile])
    with solid(b):
        b.loft(rows, part)


def toward(b, points, way, part):
    """Face whose front looks towards `way`."""
    import numpy as np

    q = np.array(points, float)
    if np.dot(sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1)), way) < 0:
        points = points[::-1]
    f = b.face([b.bm.verts.new(p) for p in points], part)
    for e in f.edges:
        e.seam = True


# What is left of a wall in a bite: (along, height), and the edge of the deck behind it: (along, how far in), all as shares.
STUMP = ((0.0, 1.0), (0.055, 0.97), (0.10, 0.70), (0.19, 0.76), (0.25, 0.46), (0.36, 0.55), (0.43, 0.30), (0.52, 0.42), (0.60, 0.26), (0.69, 0.50), (0.77, 0.40), (0.85, 0.80), (0.93, 0.88), (1.0, 1.0))
NOTCH = ((0.055, 0.0), (0.12, 0.42), (0.22, 0.36), (0.30, 0.80), (0.42, 0.66), (0.53, 1.0), (0.63, 0.62), (0.74, 0.82), (0.82, 0.34), (0.93, 0.0))


def on_curve(points, u):
    """The place at the share u of the way along a line."""
    long = [math.dist(a, c) for a, c in zip(points, points[1:])]
    d = u * sum(long)
    for a, c, w in zip(points, points[1:], long):
        if d <= w + 1e-9:
            return tuple(mix(p, q, d / w) for p, q in zip(a, c))
        d -= w
    return tuple(points[-1])


def notch(outer, bite):
    """The broken edge of the deck, seen from above."""
    k0, k1, deep, _ = bite
    piece = outer[k0:k1 + 1]
    (x0, y0), (x1, y1) = piece[0], piece[-1]
    d = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / d, (x1 - x0) / d
    if nx * (MIDDLE[0] - x0) + ny * (MIDDLE[1] - y0) < 0:
        nx, ny = -nx, -ny
    return [(x + nx * deep * w, y + ny * deep * w) for (x, y), w in ((on_curve(piece, u), w) for u, w in NOTCH)], (nx, ny)


def bitten(b, outer, foot, level, bite):
    """Takes the wall between two joints away and leaves a stump with thick torn edges; behind it a dark hold with broken beams."""
    import bmesh
    from mathutils import Vector

    k0, k1, deep, floor = bite
    line, (nx, ny) = notch(outer, bite)
    b.bm.normal_update()
    gone = []
    for k in range(k0, k1):
        mid = sum((Vector(p) for p in ((*foot[k], 0.02), (*foot[k + 1], 0.02), (*outer[k], level - 0.03), (*outer[k + 1], level - 0.03))), Vector()) / 4
        gone += [f for f in b.bm.faces if len(f.verts) == 4 and (f.calc_center_median() - mid).length < 0.01]
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")
    down, up = [(*p, 0.02) for p in foot[k0:k1 + 1]], [(*p, level - 0.03) for p in outer[k0:k1 + 1]]
    share = sorted({u for u, _ in STUMP} | {i / (k1 - k0) for i in range(1, k1 - k0)})
    high = lambda u: next(mix(h0, h1, (u - u0) / (u1 - u0)) for (u0, h0), (u1, h1) in zip(STUMP, STUMP[1:]) if u <= u1)  # noqa: E731
    at = lambda u, h, w=0.0: tuple(p + w * n for p, n in zip((mix(p, q, h) for p, q in zip(on_curve(down, u), on_curve(up, u))), (nx, ny, 0)))  # noqa: E731
    for u0, u1 in zip(share, share[1:]):
        h0, h1 = high(u0), high(u1)
        toward(b, [at(u0, 0), at(u1, 0), at(u1, h1), at(u0, h0)], (-nx, -ny, 0.1), "wall")
        toward(b, [at(u0, h0), at(u1, h1), at(u1, h1 - 0.02, 0.08), at(u0, h0 - 0.02, 0.08)], (0, 0, 1), "torn")
    # The hold: its floor, and walls below the broken edge of the deck.
    toward(b, [(x - 0.10 * nx * (i in (0, len(line) - 1)), y - 0.10 * ny * (i in (0, len(line) - 1)), floor * level) for i, (x, y) in enumerate(line)], (0, 0, 1), "inner")
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        for z0, z1, part in ((level - 0.03, level - 0.10, "torn"), (level - 0.10, floor * level, "inner")):
            toward(b, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], (-nx, -ny, 0), part)
    a, c = on_curve(outer[k0:k1 + 1], 0.34), on_curve(outer[k0:k1 + 1], 0.66)
    low = level - 0.14
    b.beam((a[0] + 0.95 * deep * nx, a[1] + 0.95 * deep * ny, low), (a[0] + 0.10 * deep * nx, a[1] + 0.10 * deep * ny, low - 0.05), 0.075, 0.085, "beam")
    b.beam((c[0] + 0.90 * deep * nx, c[1] + 0.90 * deep * ny, low), (c[0] + 0.42 * deep * nx, c[1] + 0.42 * deep * ny, low - 0.13), 0.075, 0.085, "beam")


def wing_(b, wing, wound=None):
    """A wing with straight walls and hard edges: a level deck and a coloured edge along the curve and round the cut-off tip.
    wound: a bite out of the outer wall and the deck, see TORN."""
    level = wing.get("level", LEVEL)
    b.bone = wing["bone"]
    outer, inner = blade(wing)
    first = len(wing.get("root", ()))
    line = outer + inner[::-1]
    turned = round_(line) != line
    way = lambda q: q[::-1] if turned else q  # noqa: E731
    foot = shrink(way(line), -0.05)
    with solid(b):
        b.loft([[(x, y, 0.02) for x, y in foot], [(x, y, level - 0.03) for x, y in way(line)]], "wall", top="deck", cap=not wound)
    if wound:
        k0, k1 = wound[:2]
        bitten(b, outer, way(foot)[:len(outer)], level, wound)
        deck = way(outer[:k0 + 1] + notch(outer, wound)[0] + outer[k1:] + inner[::-1])
        toward(b, [(x, y, level - 0.03) for x, y in deck], (0, 0, 1), "deck")
    side = lambda which, q: q if (which == "outer") != turned else q[::-1]  # noqa: E731
    if "seen" in wing:
        (o0, o1), (i0, i1) = wing["seen"]
        edges = [side("outer", outer[o0:o1 + 1]), side("inner", inner[i0:i1 + 1])]
    else:
        edges = [way(outer + inner[:first - 1:-1])]  # begins and ends in the body
    rails = [[(x, y, level) for x, y in q] for q in edges]
    if wound:
        o0 = wing["seen"][0][0] if "seen" in wing else 0
        piece = outer[k0:k1 + 1]
        p, q = ((*on_curve(piece, u), level) for u in (0.06, 0.90))
        whole = way(edges[0]) if turned else edges[0]  # runs like the outer side
        first_, rest = [(x, y, level) for x, y in whole[:k0 - o0 + 1]] + [p], [q] + [(x, y, level) for x, y in whole[k1 - o0:]]
        rails = [way(first_), way(rest)] + rails[1:]
    for piece in rails:
        follow(b, piece, [(-EDGE, -0.05), (-EDGE, 0.045), (0.022, 0.045), (0.040, 0.025), (0.046, -0.105), (0.0, -0.105)], "team")
    for q in edges:
        follow(b, [(x, y, 0.0) for x, y in q], [(0.02, 0.02), (0.085, 0.02), (0.085, 0.12), (0.05, 0.15), (0.02, 0.15)], "frame")


def slab(b, outline, z0, z1, part, cut=0.022):
    """Thick plate with a chamfered upper rim."""
    with solid(b):
        b.loft([[(x, y, z) for x, y in q] for q, z in ((outline, z0), (outline, z1 - cut), (shrink(outline, cut), z1))], part)


def roof(b, damaged):
    b.bone = "roof"
    x0, x1, w = HATCH
    m = (x0 + x1) / 2
    ring = lambda r, n=30: [spot(360 / n * (i + 0.5), r)[:2] for i in range(n)]  # noqa: E731
    cell = lambda u0, u1, v0=w + 0.014: [(u0, -3), (u1, -3), (u1, -v0), (u0, -v0)]  # noqa: E731
    for s in (-1, 1):
        side = lambda q, s=s: q if s < 0 else [(x, -y) for x, y in q[::-1]]  # noqa: E731
        if damaged and s < 0:  # over the wound only a dark floor is left
            for u0, u1, top, part in ((-2.2, -0.62, TOP - 0.10, "joint"), (-0.62, 0.12, UNDER + 0.02, "inner"), (0.12, 1.0, TOP - 0.10, "joint")):
                block(b, clip(ring(1.66), cell(u0, u1, w)), UNDER - 0.02, top, part)
        else:
            block(b, side(clip(ring(1.66), cell(-2.2, 1.0, w))), UNDER, TOP - 0.10, "joint")
        # Thick plates of uneven size and height, with gaps between them.
        for i, (u0, u1, r, z0, z1, part) in enumerate(((-2.40, -1.44, 1.78, TOP - 0.22, TOP - 0.02, "plate"), (-1.42, -0.655, 1.86, TOP - 0.22, TOP + 0.050, "plate"), (-0.635, 0.13, 1.83, TOP - 0.20, TOP + 0.030, "plate"),
                                                       (0.15, 0.62, 1.86, TOP - 0.22, TOP + 0.055, "plate"), (0.64, 1.20, 1.78, TOP - 0.22, TOP - 0.07, "plate"))):
            q = clip(ring(r), cell(u0, u1))
            if damaged and s < 0 and i == 2:
                torn = [(-0.635, -1.42), (-0.55, -1.30), (-0.47, -1.36), (-0.38, -1.10), (-0.24, -1.20), (-0.14, -0.94), (-0.02, -1.12), (0.05, -1.04), (0.13, -1.26), (0.13, -w - 0.014), (-0.635, -w - 0.014)]
                with solid(b):
                    b.loft([[(x, y, z) for x, y in torn] for z in (z0 + 0.04, z1)], "torn", top=part)
                continue
            slab(b, side(q), z0, z1, part)
        # A dark rail with hinges beside the hatch.
        b.box((m, (w - 0.02) * s, TOP + 0.03), (x1 - x0 + 0.06, 0.07, 0.09), "frame", taper=0.012)
        for x in (-1.10, -0.20):
            b.box((x, (w - 0.02) * s, TOP + 0.07), (0.20, 0.13, 0.08), "steel", taper=0.015)
    # Under the plates a ring in the owner's colour, in the shadow a band of bare steel.
    with b.at(loc=(*MIDDLE, 0)):
        for a0, a1, n in ((27, 272, 21), (291, 333, 4)) if damaged else ((27, 333, 26),):
            arc(b, [(1.58, 1.13), (1.80, 1.13), (1.84, 1.16), (1.84, 1.29), (1.78, 1.33), (1.58, 1.33)], a0, a1, n, "team")
        if damaged:  # closes the view under the roof where the ring is gone
            arc(b, [(1.50, 1.02), (1.64, 1.02), (1.64, UNDER + 0.01), (1.50, UNDER + 0.01)], 268, 295, 4, "inner")
        arc(b, [(1.60, 1.00), (1.71, 1.00), (1.71, 1.14), (1.60, 1.14)], 44, 316, 20, "tank")
    for i, (x, y) in enumerate(FANS):
        if damaged and i == 1:
            continue
        with b.at(loc=(x, y, TOP + (0.050 if i % 2 == 0 else 0.030))):
            b.lathe((0, 0, 0), [(0.325, -0.03, "frame"), (0.325, 0.035, "frame"), (0.295, 0.055, "frame"), (0.262, 0.050, "bowl"), (0.240, 0.004, "bowl"), (0, 0.004, "bowl")], 18)
            b.lathe((0, 0, 0), [(0.070, 0.004, "steel"), (0.052, 0.045, "steel"), (0, 0.050, "steel")], 7)
    # The hatch: four panels.
    b.box((m, 0, TOP - 0.18), (x1 - x0, 2 * w - 0.06, 0.26), "joint")
    for i, (u0, u1, v0, v1) in enumerate(((x0, m, -w, 0), (m, x1, -w, 0), (x0, m, 0, w), (m, x1, 0, w))):
        if damaged and i == 1:
            with b.at(loc=((u0 + u1) / 2, (v0 + v1) / 2, TOP - 0.03), rot=(7, 9, 5)):
                b.box((0, 0, 0), (0.66, 0.60, 0.03), "hatch", taper=0.01)
            continue
        flat(b, [(u0 + 0.010, v0 + 0.012), (u1 - 0.010, v0 + 0.012), (u1 - 0.010, v1 - 0.012), (u0 + 0.010, v1 - 0.012)], TOP - 0.06, 0.05 + 0.012 * (i in (1, 2)), "hatch")
    # A coloured bar behind it, over the pit.
    b.box((x0 - 0.06, 0, TOP - 0.08), (0.13, 2 * w - 0.10, 0.26), "team", taper=0.02)
    # In front a thick plate (its grille is paint), and below it the coloured lip.
    front = [(x1 + 0.02, -w + 0.02)] + [spot(a, 1.62)[:2] for a in (-24, -12, 0, 12, 24)] + [(x1 + 0.02, w - 0.02)]
    slab(b, front, UNDER + 0.14, TOP + 0.02, "plate")
    with b.at(loc=(*MIDDLE, 0)):
        arc(b, [(1.52, UNDER), (1.68, UNDER), (1.71, UNDER + 0.03), (1.71, UNDER + 0.13), (1.67, UNDER + 0.16), (1.52, UNDER + 0.16)], -26, 26, 6, "team")
    for y in (-0.36, 0.36):
        b.box((0.99, y, UNDER - 0.01), (0.18, 0.16, 0.12), "team", taper=0.015, floor=True)
    # Floor of the pit behind it.
    b.box((-1.83, 0, UNDER - 0.10), (0.84, 1.44, 0.06), "bay")


def drum(b):
    """The body under the roof: a slanted skirt with ribs, as in the sprite, every other panel set back; at the player's side
    a louvred box, a low locker and pipes stand in front of it. The bay takes the side towards +X."""
    b.bone = "drum"
    foot, head = 1.92, 1.66
    with b.at(loc=(*MIDDLE, 0)):
        for i in range(14):
            a0, a1 = 40 + 20 * i, 40 + 20 * (i + 1)
            d = 0.07 * (i % 2)
            q = [((r - d) * math.cos(math.radians(a)), (r - d) * math.sin(math.radians(a)), z) for r, z in ((foot, 0.02), (head, 1.08)) for a in ((a0, a1) if z < 1 else (a1, a0))]
            mid = math.radians((a0 + a1) / 2)
            patch(b, [(x * 0.97, y * 0.97, z) for x, y, z in q], q, (math.cos(mid), math.sin(mid), 0.2), "skirt" if i % 2 else "box")
        for i in range(15):
            x, y, _ = spot(40 + 20 * i, head + 0.12)
            if any(inside(outer + inner[::-1], x, y) for outer, inner in (blade(NEAR), blade(FAR), blade(LEFT), blade(RIGHT))):
                continue
            b.ridge((0, 0, 0), 40 + 20 * i, 0.12, [(foot + 0.06, 0.02), (foot + 0.055, 0.12), (head + 0.055, 1.08)], [(foot - 0.10, 0.02), (foot - 0.10, 0.12), (head - 0.10, 1.08)], "rib")
        for turn in (306,):
            with b.at(rot=(0, 0, turn)):
                b.box((1.78, 0.02, 0.76), (0.30, 0.52, 0.46), "box", taper=0.03, floor=True)
                b.box((2.02, 0.10, 0.19), (0.34, 0.60, 0.34), "box", taper=0.035)
                b.box((2.02, 0.10, 0.385), (0.26, 0.24, 0.05), "steel", taper=0.02)
                b.tube([(1.98, -0.30, 0.02), (1.98, -0.30, 0.44), (1.92, -0.30, 0.54), (1.74, -0.30, 0.56)], 0.055, 8, "steel")


def girder(b, p, q, wide, high, part, web):
    """Steel beam with two flanges and a web between them."""
    p, q = Vec(p), Vec(q)
    d = (q - p).normalized()
    side = Vec((0, 0, 1)).cross(d).normalized()
    up = d.cross(side)
    for k, w, h, name in ((-1, 0.045, high, part), (1, 0.045, high, part), (0, wide - 0.08, high * 0.45, web)):
        c = side * (k * (wide / 2 - 0.022))
        with solid(b):
            b.loft([[tuple(e + c + side * (u * w / 2) + up * (v * h / 2)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (p, q)], name)


def Vec(p):
    from mathutils import Vector

    return Vector(p)


def bay(b):
    """Room for the container: slanted walls and a grille, and the doorway, two legs of rusty steel that lean towards each
    other. Nothing reaches into the way of the container, |y| < 0.60."""
    b.bone = "bay"
    with solid(b):
        b.loft([[(x, y, z) for y, z in ((-1.12, 0.02), (1.12, 0.02), (0.76, UNDER), (-0.76, UNDER))] for x in (-0.99, -0.89)], "bay")
    b.box((-0.87, 0, 0.55), (0.06, 1.10, 0.66), "steel", floor=True)
    b.box((-0.84, 0, 0.55), (0.03, 0.90, 0.50), "inner", floor=True)
    for s in (-1, 1):
        with solid(b):
            b.loft([[(x, y * s, z) for y, z in ((1.10, 0.02), (1.20, 0.02), (0.84, UNDER), (0.72, UNDER))] for x in (-0.92, 1.00)], "bay")
        for x in (-0.35, 0.86):
            b.beam((x, 1.07 * s, 0.04), (x, 0.735 * s, UNDER - 0.04), 0.09, 0.10, "leg")
        # The leg with its foot, a bracket at the top and a thin ram behind it.
        (x0, y0, z0), (x1, y1, z1) = LEG
        girder(b, (x0, y0 * s, z0 + 0.06), (x1, y1 * s, z1), 0.27, 0.24, "leg", "frame")
        block(b, [(x0 - 0.22, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 + 0.22)), (x0 - 0.22, s * (y0 + 0.22))], 0.02, 0.10, "frame")
        b.box((x0, y0 * s, 0.15), (0.28, 0.32, 0.12), "steel", taper=0.03)
        b.box((x1 - 0.02, (y1 + 0.01) * s, z1 - 0.02), (0.28, 0.32, 0.18), "frame", taper=0.03, floor=True)
        b.beam((0.92, 1.24 * s, 0.10), (1.10, 0.90 * s, 1.10), 0.06, 0.06, "steel")
        # Folded arm under the rim, above and beside the way of the container; it carries the lamp.
        b.box((0.98, 0.68 * s, UNDER - 0.06), (0.24, 0.13, 0.18), "team", taper=0.02, floor=True)
        b.beam((0.98, 0.67 * s, UNDER - 0.10), (1.34, 0.67 * s, UNDER - 0.22), 0.10, 0.11, "frame")
        b.beam((1.06, 0.67 * s, UNDER - 0.24), (1.34, 0.67 * s, UNDER - 0.19), 0.05, 0.05, "steel")
        b.box((1.36, 0.67 * s, UNDER - 0.19), (0.13, 0.12, 0.17), "dark", taper=0.02, floor=True)
    for x, y, z in LAMPS:
        with b.at(loc=(x - 0.04, y, z - 0.01), rot=(0, 72, 0)):
            b.lathe((0, 0, 0), [(0.062, -0.05, "steel"), (0.080, 0.0, "steel"), (0.080, 0.03, "steel"), (0.060, 0.03, "lamp"), (0.045, 0.06, "lamp"), (0, 0.072, "lamp")], 9)
    GRAB.fixed(b)


def arch(b, damaged):
    """The two bands behind the drum, the slopes of the pit between them and a bent pipe between two sockets."""
    wing_(b, LEFT, TORN if damaged else None)
    wing_(b, RIGHT)
    b.bone = "shell"
    for line in bank():
        follow(b, [(x, y, 0) for x, y in line], [(-0.02, 0.30), (-0.02, BACK - 0.12), (0.02, BACK - 0.12), (0.18, BACK - 0.52), (0.18, 0.30)], "dark")
    (x0, y0), (x1, y1) = PIPE_ENDS
    z = BACK - 0.03
    for x, y in PIPE_ENDS:
        b.lathe((x, y, z), [(0.19, 0.0, "frame"), (0.19, 0.045, "frame"), (0.155, 0.055, "frame"), (0.135, 0.015, "black"), (0, 0.015, "black")], 14)
    if damaged:
        b.tube([(x1, y1, z), (x1, y1, z + 0.12), (mix(x1, x0, 0.10), mix(y1, y0, 0.10), z + 0.19), (mix(x1, x0, 0.42), mix(y1, y0, 0.42), z + 0.23)], 0.062, 7, "steel", cap=True)
    else:
        b.tube([(x0, y0, z), (x0, y0, z + 0.12)] + [(mix(x0, x1, k), mix(y0, y1, k), z + 0.19) for k in (0.10, 0.90)] + [(x1, y1, z + 0.12), (x1, y1, z)], 0.062, 7, "steel")
    # Collars round the feet of the chimneys, which stand in the band at the point.
    for x, y in (CHIMNEY, SECOND):
        b.lathe((x, y, BACK), [(0.225, -0.06, "frame"), (0.225, 0.085, "frame"), (0.195, 0.11, "frame"), (0.15, 0.11, "frame")], 11)
    # A low step carries on round the drum to the far wing.
    follow(b, [(*spot(a, 2.02)[:2], 0) for a in (62, 77, 92, 107, 124)], [(-0.30, 0.02), (-0.30, 0.62), (-0.03, 0.62), (0.0, 0.59), (0.05, 0.02)], "rib")


def upright(b, x, y, r, line, part="tank", n=16):
    b.lathe((x, y, 0), [(r * k, z, name) for k, z, name in line], n)


def plant(b, damaged):
    """In the pit a tall banded tank, a small one and the pair of chimneys; behind the roof two ball tanks."""
    b.bone = "tanks"
    x, y = TANK
    block(b, [(-3.40, 0.10), (-2.20, -0.75), (-2.10, 0.86), (-3.14, 0.96)], 0.0, 0.40, "bay")
    band = lambda z: [(1.0, z, "steel"), (1.20, z + 0.02, "steel"), (1.20, z + 0.09, "steel"), (1.0, z + 0.11, "tank")]  # noqa: E731
    low = [(1.10, 0.30, "tank"), (1.10, 0.80, "tank"), (0.86, 0.94, "tank"), (0.86, 1.10, "tank")] + band(1.18) + [(0.90, 1.36, "tank"), (0.90, 1.50, "tank")] + band(1.62) + [(1.0, 1.96, "tank")]
    if damaged:
        upright(b, x, y, 0.33, low + [(0.96, 1.98, "inner"), (0.80, 1.70, "inner"), (0, 1.70, "inner")], n=18)
        for i, high in enumerate((0.26, 0.12, 0.20, 0.06, 0.16, 0.04, 0.10)):
            a0, a1 = math.tau * i / 7 + 1.2, math.tau * (i + 1) / 7 + 1.2
            on = lambda q, k, z: (x + k * math.cos(q), y + k * math.sin(q), z)  # noqa: B023, E731
            with solid(b):
                b.loft([[on(a0, k, 1.95), on(a1, k, 1.95), on((a0 + a1) / 2 + 0.1, k - 0.2 * high, 1.97 + high)] for k in (0.33, 0.30)], "steel")
        b.tube([(x + 0.20, y - 0.42, 0.40), (x + 0.20, y - 0.42, 1.50), (x + 0.24, y - 0.50, 1.72), (x + 0.32, y - 0.64, 1.78)], 0.045, 6, "steel", cap=True)
    else:
        upright(b, x, y, 0.33, low + band(1.98) + [(0.92, 2.14, "steel"), (0.78, 2.30, "steel"), (0.45, 2.42, "steel"), (0, 2.46, "steel")], n=18)
        b.tube([(x, y, 2.42), (x, y, 2.60), (x + 0.03, y - 0.07, 2.70), (x + 0.11, y - 0.24, 2.70), (x + 0.18, y - 0.38, 2.58), (x + 0.20, y - 0.42, 2.40), (x + 0.20, y - 0.42, 0.40)], 0.045, 6, "steel")
    for z in (1.10, 1.58):
        b.beam((x + 0.13, y - 0.27, z), (x + 0.22, y - 0.46, z), 0.07, 0.04, "frame")
    x, y = SMALL
    b.lathe((x, y, 0), [(0.27, 0.30, "tank"), (0.27, 1.40, "tank"), (0.22, 1.50, "tank"), (0.22, 1.62, "tank"), (0.32, 1.66, "steel"), (0.32, 1.76, "steel"), (0.27, 1.79, "steel"), (0.25, 1.74, "tank"), (0, 1.75, "tank")], 14)
    b.tube([(x, y - 0.04, 1.70), (x, y - 0.04, 1.96), (x + 0.03, y + 0.02, 2.05), (x + 0.10, y + 0.20, 2.05), (x + 0.13, y + 0.32, 1.94), (x + 0.13, y + 0.34, 1.20)], 0.060, 7, "steel")
    # Two balls of copper with white caps, equal in size, on legs.
    b.bone = "balls"
    block(b, round_(DECK), 0.0, 0.16, "frame")
    flat(b, round_(shrink(round_(DECK), 0.05)), 0.16, 0.02, "dark")
    r, z = BALL
    for i, (x, y) in enumerate(BALLS):
        for k in range(4):
            a = math.radians(45 + 90 * k)
            b.beam((x + 0.98 * r * math.cos(a), y + 0.98 * r * math.sin(a), 0.16), (x + 0.86 * r * math.cos(a), y + 0.86 * r * math.sin(a), z - 0.10 * r), 0.09, 0.09, "leg")
        b.lathe((x, y, 0), [(0.16, 0.16, "tank"), (0.16, z - 0.85 * r, "tank")], 8)
        torn = damaged and i == 1
        b.lathe((x, y, z), [(0.0, -r, "copper")] + [(q * r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), name) for a, q, name in ((-62, 1, "copper"), (-34, 1, "copper"), (-10, 1, "copper"), (-9, 1.06, "frame"), (3, 1.06, "copper"), (4, 1, "copper"), (30, 1, "copper"), (54, 1, "copper"))]
                + ([(0.44 * r, 0.70 * r, "inner"), (0, 0.4 * r, "inner")] if torn else [(0.54 * r, 0.84 * r, "cap"), (0.54 * r, 1.04 * r, "cap"), (0.44 * r, 1.12 * r, "cap"), (0, 1.12 * r, "cap")]), 18)
    (x0, y0), (x1, y1) = BALLS
    d = math.dist(*BALLS)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    b.tube([(x0 + 0.95 * r * ux, y0 + 0.95 * r * uy, z + 0.16), (x1 - 0.95 * r * ux, y1 - 0.95 * r * uy, z + 0.16)], 0.050, 7, "steel")
    # Thin pipes: from the rear tank to the band, from the front one to the far wing.
    b.tube([(x0 - 0.40, y0 + 0.04, z - 0.12), (-2.86, y0 + 0.04, z - 0.12), (-2.94, y0 - 0.04, z - 0.12), (-2.94, 1.16, z - 0.12)], 0.045, 6, "cap")
    b.tube([(x0 - 0.36, y0 - 0.20, z - 0.24), (-2.60, y0 - 0.20, z - 0.24), (-2.60, 1.12, z - 0.24)], 0.045, 6, "cap")
    for i in range(2):
        k = 0.19 * i
        b.tube([(x1 + 0.42 - 0.3 * k, y1 - 0.16 + k, z - 0.20), (0.44 + 0.9 * k, y1 - 0.16 + k, z - 0.20), (0.50 + 0.9 * k, y1 - 0.16 + k, z - 0.28), (0.50 + 0.9 * k, y1 - 0.16 + k, 0.18)], 0.045, 6, "cap")
    b.bone = "chimneys"
    for i, (x, y) in enumerate((CHIMNEY, SECOND)):
        foot = [(0.165, 0.0, "copper"), (0.165, 1.02, "copper"), (0.130, 1.10, "steel"), (0.130, 1.72, "frame"), (0.095, 1.78, "steel")]
        if damaged and i:
            b.lathe((x, y, 0), foot[:3] + [(0.130, 1.56, "torn"), (0, 1.50, "torn")], 10)
            with b.at(loc=(x, y + 0.02, 1.56), rot=(-62, 14, 0)):
                b.lathe((0, 0, 0), [(0.10, 0.05, "steel"), (0.10, 0.60, "steel"), (0.125, 0.62, "black"), (0.125, 0.84, "black"), (0.08, 0.84, "inner"), (0, 0.78, "inner")], 9)
        else:
            top = STACK - 0.12 * i
            b.lathe((x, y, 0), foot + [(0.095, top - 0.36, "black"), (0.128, top - 0.34, "black"), (0.128, top - 0.22, "steel"), (0.100, top - 0.20, "steel"), (0.100, top - 0.10, "black"), (0.122, top - 0.09, "black"), (0.122, top, "black"), (0.088, top, "inner"), (0.080, top - 0.08, "inner"), (0, top - 0.08, "inner")], 11)
    for z in (1.30,) if damaged else (1.30, 2.16):
        b.beam((CHIMNEY[0], CHIMNEY[1] - 0.19, z), (SECOND[0], SECOND[1] + 0.19, z), 0.26, 0.05, "frame")
    b.beam((-3.30, 0.52, 1.62), (-2.96, 0.32, 1.62), 0.06, 0.05, "frame")


def yard(b):
    """Beside the doorway: a rusty mast on the far wing, black hoses on the ground and a control box."""
    b.bone = "far"
    x, y = 0.84, 1.80
    z = LEVEL - 0.03
    b.box((x, y, z + 0.09), (0.24, 0.24, 0.14), "frame", taper=0.03)
    b.lathe((x, y, z), [(0.070, 0.12, "leg"), (0.070, 0.72, "frame"), (0.050, 0.76, "steel"), (0.050, 1.10, "black"), (0.068, 1.12, "black"), (0.068, 1.22, "steel"), (0.042, 1.25, "steel"), (0.042, 1.44, "steel"), (0, 1.45, "steel")], 8)
    b.bone = "bay"
    for i in range(3):
        d = 0.13 * i
        b.tube([(0.84 + d, 1.20 - 0.4 * d, 0.46), (0.98 + d, 1.34 - 0.4 * d, 0.44), (1.08 + d, 1.45 - 0.4 * d, 0.22), (1.18 + d, 1.60 - 0.4 * d, 0.09), (1.62 + 0.7 * d, 2.16 - 0.6 * d, 0.085), (1.78 + 0.7 * d, 2.28 - 0.6 * d, 0.03)], 0.050, 6, "black")
    with b.at(loc=(2.14, 2.34, 0.0), rot=(0, 0, 50)):
        b.box((0, 0, 0.20), (0.36, 0.26, 0.36), "box", taper=0.03)
        b.box((-0.02, -0.135, 0.22), (0.22, 0.03, 0.18), "dark", taper=0.004)


def ground(b, damaged):
    b.bone = "pad"
    line = PAD
    if damaged:
        # A corner of the pad broke away and tipped.
        line = PAD[:2] + [(1.92, -2.97), (1.98, -2.74), (2.20, -2.66), (2.30, -2.38), (2.62, -2.34), (2.78, -2.10), (3.10, -2.18)] + PAD[3:]
        piece = [(2.02, -2.95), (2.36, -2.95), (3.02, -2.26), (2.82, -2.17), (2.66, -2.42), (2.36, -2.46), (2.24, -2.72)]
        with b.at(loc=(2.52, -2.60, 0.0), rot=(4, -3, 0)):
            b.loft([[(x - 2.52, y + 2.60, z) for x, y in piece] for z in (-0.02, 0.028)], "pad", floor=False)
    b.loft([[(x, y, z) for x, y in q] for q, z in ((line, 0.0), (line, 0.024), (shrink(line, 0.022), 0.036))], "pad", floor=False)
    b.loft([[(x, y, z) for x, y in q] for q, z in ((FLOOR, 0.02), (shrink(FLOOR, 0.012), 0.044))], "floor", floor=False)
    b.bone = "strip"
    b.loft([[(x, y, z) for x, y in q] for q, z in ((RAMP, 0.02), (shrink(RAMP, 0.012), 0.048))], "strip", floor=False)




def ruin(b):
    """Beams in the holes and what fell down."""
    b.bone = "roof"
    for p, q, w in (((-0.45, -0.76, 1.53), (-0.42, -1.62, 1.50), 0.085), ((-0.70, -1.40, 1.50), (0.20, -1.28, 1.47), 0.07), ((0.02, -0.74, 1.53), (-0.03, -1.30, 1.44), 0.085)):
        b.beam(p, q, w, w, "beam")
    for x, y, w, yaw, part in ((-0.36, -1.47, 0.10, 25, "plate"), (-0.17, -1.38, 0.06, 70, "steel"), (-0.52, -1.42, 0.05, 50, "beam")):
        b.box((x, y, UNDER + 0.02 + 0.22 * w), (w, 0.75 * w, 0.5 * w), part, yaw=yaw, taper=0.2 * w)
    # The cap of the ball tank rolled away.
    with b.at(loc=(2.62, 1.98, 0.16), rot=(24, 12, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.12, "cap"), (0.25, -0.12, "cap"), (0.25, 0.06, "cap"), (0.20, 0.10, "cap"), (0, 0.10, "cap")], 14)
    # A plate that was thrown out leans on the wall.
    with b.at(loc=(1.02, -2.52, 0.12), rot=(14, -32, 28)):
        b.prism([(-0.22, -0.18, 0), (0.20, -0.22, 0), (0.26, 0.10, 0), (-0.05, 0.20, 0)], [(-0.21, -0.17, 0.035), (0.19, -0.21, 0.035), (0.25, 0.09, 0.035), (-0.05, 0.19, 0.035)], "plate", floor=True)
    b.bone = "pad"
    for x, y, s, yaw, part in ((1.62, -2.62, 0.17, 20, "plate"), (0.92, -2.05, 0.14, 60, "team"), (1.36, -2.12, 0.12, 35, "plate"), (1.75, -2.35, 0.09, 75, "plate"), (0.72, -1.78, 0.10, 15, "plate"),
                               (1.98, -1.42, 0.10, 50, "steel"), (3.30, 0.80, 0.10, 10, "pad"), (3.12, 1.05, 0.07, 70, "pad"), (1.45, -1.80, 0.08, 45, "steel")):
        b.box((x, y, 0.03 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def body(b, damaged):
    ground(b, damaged)
    drum(b)
    bay(b)
    roof(b, damaged)
    wing_(b, NEAR, BREAK if damaged else None)
    wing_(b, FAR)
    arch(b, damaged)
    yard(b)
    plant(b, damaged)
    if damaged:
        ruin(b)
    prune(b, ("pad", "strip", "drum"))  # the drum stands bare in the buildup until the wings come


# --- The flare on the taller chimney: tongues that swell and tear off for 2.7 s, then a small pilot flame.

TONGUES = {"root": (0.0, 0.0, 0.0, 0.115, 0.40), "left": (-0.03, -0.02, 0.10, 0.125, 0.52), "right": (0.03, 0.03, 0.22, 0.135, 0.56), "tip": (0.0, 0.0, 0.46, 0.095, 0.46)}
FLARE, CALM = 40 / 15, 86 / 15


def flame(b):
    x, y = CHIMNEY
    for name, (dx, dy, dz, r, h) in TONGUES.items():
        b.bone = name
        line = [(0.0, 0.0), (0.62, 0.09), (1.0, 0.26), (0.88, 0.45), (0.52, 0.68), (0.20, 0.88), (0.0, 1.0)]
        first = len(b.bm.verts)
        b.lathe((x + dx, y + dy, STACK - 0.03 + dz), [(r * k, h * v, "flame") for k, v in line], 7)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            # Curled, not a turned drop.
            k = (v.co.z - STACK - dz) / h
            v.co.x += 0.30 * r * math.sin(5 * k + 9 * dz)
            v.co.y += 0.30 * r * math.cos(4 * k + 7 * dz) - 0.30 * r


def flare(t):
    now = t * CALM / FLARE  # 0 to 1 while it burns high
    out = {}
    for i, name in enumerate(TONGUES):
        flick = math.sin(math.tau * (t * 43 + i * 0.31))
        if now >= 1 or name == "root" and now < 0.0:
            size, up, wide = (0.55 + 0.10 * flick, 0.0, 0.55) if name == "root" else (0.02, -0.3, 0.02)
        else:
            start = 0.10 * i
            k = max(0.0, min(1.0, (now - start) / (1 - start)))
            swell = math.sin(math.pi * k) ** 0.7
            size, wide = 0.05 + (1.15 + 0.15 * flick) * swell, 0.05 + 1.10 * swell
            up = (0.0, 0.10, 0.24, 0.42)[i] * k
            if name == "root":
                size, wide = max(size, 0.55 + 0.10 * flick), max(wide, 0.55)
            if swell < 0.03:
                up = -0.3
        out[name] = ((0.03 * math.sin(math.tau * (9 * t + 0.2 * i)), 0.03 * math.cos(math.tau * (8 * t + 0.3 * i)), up), (6 * flick, 5 * math.sin(math.tau * (31 * t + i * 0.4)), 0), (wide, wide, size))
    return out


LOOPS = {
    "flame": ({n: (None, (CHIMNEY[0] + dx, CHIMNEY[1] + dy, STACK - 0.05 + dz)) for n, (dx, dy, dz, _, _) in TONGUES.items()}, {"burn": (CALM, flare)}, "ACTIVE", False),
    # The grabber and what it carries: the original's NAREFN_A. The game plays it while a harvester unloads.
    "container": GRAB.loop(),
    "container_damaged": GRAB.loop(),
}
CLIP_DATA = {"container": {"clip_name": "dock", "loop": False}}
NEXT_ROLE = {"container": "PRE_PRODUCTION"}


def shape(b, variant):
    if variant == "flame":
        flame(b)
    elif variant.startswith("container"):
        GRAB.moving(b)
    else:
        body(b, variant == "damaged")


def lights(b, damaged):
    for x, y, z in LAMPS:
        if damaged and y < 0:
            continue
        b.glow((x + 0.09, y - 0.05, z - 0.01), (0.612, -0.612, 0.5), 0.46, 0.36, 0)


def grow(start, end):
    """Unfolds from flat on the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def sweep(start, end):
    """A leaf slides out of the round body, low at first, and then rises."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.45, 1, ramp(f, start, end - 0.5, "smooth"))
        return (0, 0, 0), 0, (s, s, mix(0.10, 1, ramp(f, start + 0.5, end, "smooth")))

    return pose


def buildup():
    zero = (*MIDDLE, 0)

    drum = grow(4.0, 8.5)

    def cover(f):
        """The roof opens out on the ground and rides up on the drum, which has no inner side."""
        s = mix(0.30, 1, ramp(f, 1.5, 5, "smooth"))
        return (0, 0, -30.0 if f < 1.5 else -UNDER * (1 - max(0.03, ramp(f, 4.0, 8.5, "smooth")))), 0, (s, s, 1)

    return 20, {"pad": Bone((1.9, 0, 0), disc(1, 4.0)), "strip": Bone((0.6, 0, 0), disc(2.8, 4.5)), "drum": Bone(zero, drum), "bay": Bone(zero, drum),
                "tanks": Bone((0, 0, 0), late(2.05, 6.5, 11.0)), "balls": Bone((0, 0, 0), late(2.3, 8.0, 12.0)), "chimneys": Bone((0, 0, 0), late(2.5, 8.5, 13.5)), "roof": Bone(zero, cover),
                "shell": Bone(zero, sweep(8.5, 12.5)), "far": Bone(zero, sweep(10.0, 14.0)), "near": Bone(zero, sweep(11.5, 15.5))}



# --- Paint. Colours and wear come from materials.py and materials_gdi.py; here is only what lies where.

# Plates of the roof between the modelled gaps: from, to along x, then (from, to, paint, L) along y, first the player's side.
ROOF = ((-9, -1.43, ((-9, -1.22, "gdi_dark", 3), (-1.22, 0, "gdi_sand", 19), (0, 9, "gdi_main", 4))),
        (-1.43, -0.645, ((-9, -1.52, "gdi_sand", 20), (-1.52, 0, "gdi_main", 5), (0, 1.52, "gdi_dark", 5), (1.52, 9, "gdi_light", 12))),
        (-0.645, 0.14, ((-9, 0, "gdi_dark", 4), (0, 9, "gdi_light", 13))),
        (0.14, 0.63, ((-9, -1.16, "gdi_sand", 20), (-1.16, -0.72, "gdi_dark", 2), (-0.72, 0.72, "gdi_light", 9), (0.72, 1.30, "gdi_sand", 18), (1.30, 9, "gdi_dark", 5))),
        (0.63, 9, ((-9, -0.72, "gdi_dark", 5), (-0.72, 0.72, "gdi_light", 9), (0.72, 9, "gdi_main", 2))))
GRILLE = ((0.26, 0.42), (0.72, 0.33))  # of the front plate: x and half its width at both ends


def wall_places(p):
    """For the walls of the four wings: which wing and side a texel belongs to, metres along that side, and its joints in metres."""
    import numpy as np

    best, name, along, joints = np.full(len(p), 9.0), np.zeros(len(p), int), np.zeros(len(p)), []
    for wing in (NEAR, FAR, LEFT, RIGHT):
        outer, inner = blade(wing)
        for line in (outer, inner, [outer[-1], inner[-1]]):
            q, run, marks = np.array(line, float), 0.0, [0.0]
            for a, c in zip(q, q[1:]):
                w = np.linalg.norm(c - a)
                k = np.clip((p[:, :2] - a) @ (c - a) / w**2, 0, 1)
                d = np.linalg.norm(p[:, :2] - a - k[:, None] * (c - a), axis=1)
                hit = d < best - 1e-6
                best[hit], name[hit], along[hit] = d[hit], len(joints), run + k[hit] * w
                run += w
                marks.append(run)
            joints.append(marks)
    return name, along, joints


def one_of(sel, inside):
    """Selection within a selection."""
    import numpy as np

    out = np.zeros(len(sel), bool)
    out[np.flatnonzero(sel)[inside]] = True
    return out


def rusty(t, sel, w):
    """Rust on bare steel: brown, not the pink that thin red over grey gives in the game."""
    import materials as m
    import numpy as np
    from paint_lib import mix

    c = m.shade(np.broadcast_to(m.P["rust"], (int(sel.sum()), 3)), -3)
    t.col[sel] = mix(t.col[sel], c * np.array((0.92, 1.0, 0.72), np.float32), np.clip(w * 1.15, 0, 0.92))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.88), w)
    t.metal[sel] *= 1 - np.clip(w * 1.3, 0, 1)


def paint_walls(t):
    """Plates along the curves of the wings, vents, flaps and one big number; the tips are dark with three upright slats."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, stamp, step, text_mask

    s = t["wall"]
    m.coat(t, s, "gdi_dark")
    side = s & (np.abs(t.n[:, 2]) < 0.6)
    name, u, joints = wall_places(t.p[side])
    v = t.p[side, 2]
    for w, wing in enumerate((NEAR, FAR, LEFT, RIGHT)):
        level = wing.get("level", LEVEL)
        for i, which in enumerate(("outer", "inner")):
            here = name == 3 * w + i
            if not here.any():
                continue
            at, a, c = joints[3 * w + i], one_of(side, here), wing["walls"]
            n = len(at) - 1
            layout = [(at[k0] if k0 else -9, at[k1] if k1 < n else 9, z0 * level, z1 * level, *paint_) for q, k0, k1, z0, z1, *paint_ in c if q == which]
            m.plates(t, a, u[here], v[here], layout)
        tip = one_of(side, name == 3 * w + 2)
        if tip.any() and "lines" not in wing:
            m.coat(t, tip, "machinery", -3)
            q = u[name == 3 * w + 2] / joints[3 * w + 2][-1]
            slat = np.max([step(0.10, 0.085, np.abs(q - k)) for k in (0.20, 0.50, 0.80)], axis=0) * step(0.20, 0.215, t.p[tip, 2]) * step(0.74, 0.725, t.p[tip, 2])
            bright = one_of(tip, slat > 0.5)
            m.coat(t, bright, "steel_dark", 6)
            t.h[tip] += 0.03 * slat
    near, far, left, right = (one_of(side, name == k) for k in (0, 4, 6, 9))
    q = u[name == 0]
    j = joints[0]
    m.vent(t, near, q, t.p[near, 2], (j[5] + 0.10, j[5] + 0.42, 0.24, 0.46))
    m.hatch(t, near, q, t.p[near, 2], (j[3] - 0.02, j[3] + 0.34, 0.10, 0.31))
    m.vent(t, near, q, t.p[near, 2], (j[1] - 0.05, j[1] + 0.26, 0.26, 0.50))
    # The number, worn like the paint below it.
    mask, high = text_mask("03"), 0.29
    wide = high * mask.shape[1] / mask.shape[0]
    x0 = (j[2] + j[5]) / 2 - wide / 2
    ink = stamp(mask, (q - x0) / wide, (t.p[near, 2] - 0.445) / high) * (1 - 0.7 * step(0.60, 0.68, noise(t.p[near], 13, 4, 77)))
    t.col[near] = mix(t.col[near], m.P["gap"], 0.95 * ink)
    q, j = u[name == 4], joints[4]
    m.vent(t, far, q, t.p[far, 2], (j[5] + 0.10, j[5] + 0.36, 0.50, 0.70))
    m.hatch(t, far, q, t.p[far, 2], (j[3] + 0.12, j[3] + 0.44, 0.09, 0.30))
    q, j = u[name == 6], joints[6]
    m.vent(t, left, q, t.p[left, 2], (j[3] + 0.16, j[3] + 0.60, 0.80, 1.06))
    m.hatch(t, left, q, t.p[left, 2], (j[5] + 0.22, j[5] + 0.60, 0.34, 0.90))
    for sel, k, level in ((near, 0, LEVEL), (far, 4, LEVEL), (left, 6, BACK), (right, 9, BACK), (one_of(side, name == 1), 1, LEVEL)):
        m.runs(t, sel, u[name == k], t.p[sel, 2], level - 0.10 - t.p[sel, 2], 0.50)
    return side


def paint_decks(t):
    """The level tops of the wings: a few plates whose joints run across, and the emblem on the near one."""
    import materials as m
    import numpy as np

    s = t["deck"]
    m.coat(t, s, "gdi_dark")
    s = s & (t.n[:, 2] > 0.8)
    p = t.p[s]
    done = np.zeros(len(p), bool)
    for wing in (RIGHT, LEFT, FAR, NEAR):
        outer, inner = blade(wing)
        here = np.flatnonzero(~done & (np.abs(p[:, 2] - wing.get("level", LEVEL) + 0.03) < 0.06) & within(round_(outer + inner[::-1]), p))
        done[here] = True
        near, plate = np.full(len(here), 9.0, np.float32), np.zeros(len(here), int)
        for k in wing["joints"]:
            a, c = np.array(outer[k]), np.array(inner[k])
            d = (c - a) / np.linalg.norm(c - a)
            q = p[here, :2] - a
            off = q[:, 0] * d[1] - q[:, 1] * d[0]
            ahead = np.array(outer[k + 1]) - a if k + 1 < len(outer) else a - np.array(outer[k - 1])
            off = off * np.sign(ahead[0] * d[1] - ahead[1] * d[0])
            plate += off > 0
            near = np.minimum(near, np.abs(off))
        sel = np.zeros(len(s), bool)
        sel[np.flatnonzero(s)[here]] = True
        for i, (name, tone) in enumerate(wing["deck"]):
            m.coat(t, one_of(sel, plate == i), name, tone, 30 + 7 * i + len(outer))
        m.settled(t, sel, near)
        m.seam(t, sel, near, "roof")
    u, v = p[:, 0], p[:, 1]
    for rect in ((-1.42, -1.08, -1.86, -1.62),):  # beside the root of the near wing
        m.hatch(t, s, u, v, rect, 5, seams="roof")


def paint_badge(t):
    """The emblem on the near wing, inside one plate: dark disc and dark eagle, the fields round it pale and without the yellow of the plate.
    Goes over the wear of the plate and has half as much of its own."""
    import materials as m
    import numpy as np
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    s = t["deck"] & (t.n[:, 2] > 0.8) & (t.p[:, 2] < 1.0) & (t.p[:, 1] < -1.2)
    p = t.p[s]
    cx, cy, size, turn = BADGE
    ax, ay = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    a, c = 0.5 + ((p[:, 0] - cx) * ax + (p[:, 1] - cy) * ay) / size, 0.5 + ((p[:, 1] - cy) * ax - (p[:, 0] - cx) * ay) / size
    worn = 1 - 0.55 * step(0.64, 0.70, noise(p, 11, 4, 77))
    t.col[s] = mix(t.col[s], m.P["gap"], 0.94 * stamp(gdi_disc(), a, c) * worn)
    pale = m.shade(np.broadcast_to(m.P["steel"], (len(p), 3)), 7 + 10 * (noise(p, 6, 4, 78) - 0.5))
    t.col[s] = mix(t.col[s], pale, 0.94 * stamp(gdi_emblem(), a, c) * worn)


def within(line, p):
    """Whether texels lie in an outline of any shape, seen from above."""
    import numpy as np

    hit = np.zeros(len(p), bool)
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        cross = (y0 > p[:, 1]) != (y1 > p[:, 1])
        if y0 != y1:
            hit ^= cross & (p[:, 0] < x0 + (p[:, 1] - y0) / (y1 - y0) * (x1 - x0))
    return hit


def paint_roof(t):
    """The thick plates round the hatch, each cell of its own paint; seams round the fans; the ribbed grille in front."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = t.p.T
    n, plate = t.n, t["plate"]
    level = n[:, 2] > 0.8
    for x0, x1, rows in ROOF:
        cell = plate & (x >= x0) & (x < x1) & (z > 0.5)
        m.coat(t, cell, rows[0][2])
        layout = [(-9, 9, y0, y1, name, tone) for y0, y1, name, tone in rows]
        top = cell & level
        m.plates(t, top, x[top], y[top], layout, "roof")
        side = cell & ~level
        for y0, y1, name, tone in rows:
            m.coat(t, side & (y >= y0) & (y < y1), name, tone - 5)
        m.runs(t, side, np.degrees(np.arctan2(y[side], x[side] - MIDDLE[0])) * 0.032, z[side], TOP + 0.03 - z[side], 0.30)
    s = plate & level & (z > 1.3)
    u, v = x[s], y[s]
    off = np.min([np.hypot(u - a, v - c) for a, c in FANS], axis=0) - 0.325
    m.seam(t, s, off - 0.062, "roof")
    m.smudge(t, s, "soot", 0.42 * step(0.16, 0.0, off))
    m.vent(t, s, u, v, (-1.98, -1.56, -1.14, -0.88))
    m.hatch(t, s, u, v, (0.22, 0.55, -1.62, -1.26), 5, seams="roof")
    m.hatch(t, s, u, v, (-1.98, -1.58, 0.86, 1.18), 5, seams="roof")
    m.hatch(t, s, u, v, (0.23, 0.55, 0.84, 1.18), -4, seams="roof")
    # Grille: ribs that run together towards the front, as in the concept drawing.
    (x0, h0), (x1, h1) = GRILLE
    half = h0 + (h1 - h0) * (u - x0) / (x1 - x0)
    d = np.minimum(np.minimum(u - x0, x1 - u), half - np.abs(v))
    d = np.where(np.abs(v) < 0.6, d, -1)
    m.darken(t, s, 9 * step(-0.055, -0.045, d))
    t.h[s] += 0.012 * step(-0.060, -0.045, d)
    inside = step(-0.004, 0.004, d)
    fold = np.abs((4.5 * (v / half + 1)) % 1 - 0.5) * 2
    iron = m.shade(np.broadcast_to(m.P["steel_dark"], (len(u), 3)), -2 - 34 * step(0.35, 0.80, fold))
    t.col[s] = mix(t.col[s], iron, inside)
    t.rough[s], t.h[s] = mix(t.rough[s], np.float32(0.5), inside), t.h[s] - inside * (0.010 + 0.030 * fold)
    return cell


def paint_steel(t, damaged):
    """Everything that is no paint: skirt, legs, frames, tanks, balls, chimneys, fans, hatch."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import line, mix, noise, step

    x, y, z = t.p.T
    n = t.n
    s = t["skirt"]
    m.coat(t, s, "steel_dark", -12)
    m.darken(t, s, 16 * line(z[s], 0.155, 0.030))
    t.h[s] -= 0.008 * line(z[s], 0.155, 0.030)
    m.coat(t, t["rib"], "gdi_main", -2)
    m.coat(t, t["box"], "gdi_dark", 3)
    # The louvred box beside the doorway stands 306 degrees round the drum.
    a = math.radians(306)
    along, out = (x - MIDDLE[0]) * -math.sin(a) + y * math.cos(a), (x - MIDDLE[0]) * math.cos(a) + y * math.sin(a)
    s = t["box"] & (out > 1.88) & (np.abs(along) < 0.40) & (z > 0.5) & (n[:, 2] < 0.6) & (x > MIDDLE[0]) & (y < 0)
    m.coat(t, s, "gdi_light", 0)
    m.vent(t, s, along[s], z[s], (-0.17, 0.21, 0.60, 0.92), 0.052, 0.034)
    s = t["box"] & (z < 0.5) & (x > 1.9)
    m.coat(t, s, "gdi_main", 0)
    m.coat(t, t["joint dark"], "gap", 5)
    m.coat(t, t["frame"], "machinery", 3)
    m.coat(t, t["black"], "machinery", -8)
    m.coat(t, t["bay"], "steel_dark", -24)
    s = t["leg"]
    m.coat(t, s, "steel_dark", -8)
    q = t.p[s]
    rusty(t, s, 0.80 * step(0.50, 0.60, 0.7 * noise(q, (9, 9, 2.6), 4, 65) + 0.3 * noise(q, 26, 3, 64)))
    m.smudge(t, s, "soot", 0.60 * step(0.54, 0.68, noise(q, (8, 8, 2), 4, 66)))
    m.coat(t, t["steel"], "steel", 2)
    g.bare_steel(t, t["steel"], 31, streak=0.7, dark=0.8)
    s = t["tank"]
    m.coat(t, s, "steel_dark", -10)
    g.bare_steel(t, s, 41, streak=0.8, dark=0.7)
    s = t["cap"]
    m.coat(t, s, "steel_light", 6)
    g.bare_steel(t, s, 47, streak=0.45, dark=0.5)
    # The balls: copper-red primer, dark at the belt, washed down from the caps. An accent of this building, from the sprite.
    s = t["copper"]
    m.coat(t, s, "gdi_red", -3)
    q = t.p[s]
    m.retint(t, s, to=(47, 24))
    m.darken(t, s, 14 * (noise(q, 2.2, 4, 51) - 0.5) + 7 * step(0.52, 0.66, noise(q, (12, 12, 2), 4, 52)) - 9 * step(0.56, 0.68, noise(q, (7, 7, 3), 4, 53)))
    ball = np.min([np.hypot(x[s] - a, y[s] - c) for a, c in BALLS], axis=0) < 0.6
    m.smudge(t, s, "soot", 0.55 * ball * step(BALL[1] + 0.20, BALL[1] - 0.25, z[s] + 0.25 * (noise(q, 6, 3, 54) - 0.5)))
    # Fans: eight curved blades in a dark bowl.
    s = t["bowl"]
    m.coat(t, s, "gap")
    for fx, fy in FANS:
        here = s & (np.hypot(x - fx, y - fy) < 0.315)
        dx, dy = x[here] - fx, y[here] - fy
        r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
        k = ((a + 120 * r) / 45) % 1
        one = step(0.04, 0.12, k) * step(0.72, 0.60, k) * step(0.250, 0.238, r)
        c = m.shade(np.broadcast_to(m.P["steel_dark"], (len(k), 3)), -20 + 22 * k + 6 * np.cos(np.radians(a + 45)))
        t.col[here] = mix(t.col[here], c, one)
        t.h[here] += 0.014 * one * k
        t.rough[here] = 0.9 - 0.45 * one
        t.ao[here] = np.maximum(t.ao[here], 0.75)
    # The hatch: four sheets of bare steel, brushed lengthwise, brighter towards the cross of joints, rust from the rims.
    s = t["hatch"]
    u, w = x[s] - (HATCH[0] + HATCH[1]) / 2, y[s]
    q = t.p[s]
    m.coat(t, s, "steel_dark", 2)
    m.darken(t, s, 26 * (noise(q, (2.4, 1.5, 1), 4, 41) - 0.5) + 14 * (noise(q, (5, 48, 5), 3, 42) - 0.5) - 13 * step(0.30, 0.02, np.minimum(np.abs(u), np.abs(w))) - 3 * (u * w > 0))
    rust_ = step(0.590, 0.650, 0.6 * noise(q, 13, 4, 43) + 0.4 * noise(q, 2.6, 3, 44))
    rusty(t, s, 0.72 * rust_)
    m.smudge(t, s, "soot", 0.45 * step(0.54, 0.66, noise(q, (3.2, 7, 1), 4, 45)))
    # Room: ribbed roof, walls with one line, grille at the back.
    s = t["bay"] & (z > UNDER)
    m.darken(t, s, 10 * line(y[s], 0.115, 0.030))
    s = t["inner"]
    m.coat(t, s, "gap")
    m.darken(t, s, -14 * step(0.3, 0.6, noise(t.p[s], 3, 3, 9)) + 14 * line(z[s], 0.085, 0.036))
    m.rubbed(t, t["frame black leg"])
    s = t["frame tank leg"]
    m.smudge(t, s, "stain", 0.30 * step(0.54, 0.70, noise(t.p[s], (6, 6, 1.6), 4, 14)))
    s = t["steel black"] & (np.hypot(x - CHIMNEY[0], y - CHIMNEY[1]) < 0.3) & (z > STACK - 0.4)
    m.smudge(t, s, "soot", 0.75 * step(STACK - 0.38, STACK - 0.05, z[s]))
    s = t["steel black"] & (np.hypot(x - SECOND[0], y - SECOND[1]) < 0.2) & (z > STACK - 0.5)
    m.smudge(t, s, "soot", 0.6 * step(STACK - 0.5, STACK - 0.2, z[s]))


def paint_pit(t, damaged):
    """The ribbed platform of the ball tanks, and the rows of small lamps on the slopes of the pit."""
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["dark"] & (t.n[:, 2] > 0.7) & (z < 0.25) & (y > 0.9)
    m.coat(t, s, "machinery", 6)
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.66, noise(t.p[s], 2.4, 4, 82)))
    m.darken(t, s, 14 * line(x[s], 0.115, 0.050))
    t.h[s] -= 0.012 * line(x[s], 0.115, 0.050)
    slope = t["dark"] & (z > 0.70) & (z < BACK - 0.08) & (np.hypot(x - MIDDLE[0], y) > 1.85) & (x < -1.9)
    for i, at in enumerate(beads()):
        if damaged and (i % 3 == 0 or i < 4):
            continue
        d = np.linalg.norm(t.p - np.array(at, np.float32), axis=1)
        s = slope & (d < 0.115)
        t.col[s] = mix(t.col[s], rgb(210, 190, 140), 0.45 * step(0.115, 0.035, d[s]))
        s = slope & (d < 0.036)
        t.col[s], t.glow[s], t.rough[s] = rgb(248, 244, 230), rgb(250, 236, 200), 0.3


def tyres(t, s, k):
    """Where the wheels of the harvester run: two narrow, faded lines from the bay straight to the rim, two more pairs turn off."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    p = t.p[s]
    u, v = p[:, 0], p[:, 1]
    dark = np.zeros(len(u))
    for i, (turn, much) in enumerate(((0.0, 1.0), (0.17, 0.62), (-0.21, 0.50))):
        away = np.maximum(u - 1.75, 0)
        middle, slope = turn * away**1.7, turn * 1.7 * away**0.7
        for side in (-0.42, 0.42):
            off = np.abs(v - middle - side) / np.sqrt(1 + slope**2)
            q = np.stack([u, v - middle, 0 * u + i + side], 1).astype(np.float32)
            faded = 0.45 + 0.55 * step(0.36, 0.60, noise(q, (1.3, 5, 1), 3, 83 + i))
            dark = np.maximum(dark, much * faded * (0.85 * step(0.062, 0.040, off) * (0.75 + 0.5 * noise(q, (9, 60, 1), 2, 84)) + 0.22 * step(0.15, 0.05, off)))
    m.smudge(t, s, "soot", np.clip(k * dark, 0, 1).astype(np.float32))


def paint_ground(t, damaged):
    """The slab with the traffic of the harvester, the striped field, the floor of the room."""
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, step

    s = t["pad"]
    m.concrete(t, s)
    m.darken(t, s & (t.n[:, 2] < 0.8), 16)
    s = s & (t.n[:, 2] > 0.8)
    p = t.p[s]
    u, v, _ = p.T
    e, rim = np.array(PAD, np.float32), np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    m.concrete(t, s, rim)
    m.retint(t, s, -8, 0.70)
    m.darken(t, s, 4)
    tyres(t, s, 0.50)
    for a, c, size in ((3.10, 0.12, 0.17), (2.95, -0.75, 0.10), (1.50, -2.30, 0.13)):
        d = np.hypot((u - a) * 0.8, v - c) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.60 * step(size, size * 0.4, d))
    # Dust of Tiberium, where the load was shaken: traces only, dull.
    d = np.hypot(u - 2.95, np.abs(v) - 0.95) + 0.9 * (noise(p, 3.6, 4, 78) - 0.5)
    t.col[s] = mix(t.col[s], np.array((0.33, 0.40, 0.20), np.float32), 0.30 * step(0.42, 0.10, d) * step(0.45, 0.60, noise(p, 16, 3, 79)))
    # Lies open for a while in the buildup.
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    s = t["strip"]
    m.concrete(t, s)
    m.retint(t, s, -8, 0.70)
    m.darken(t, s, 6)
    u, v = t.p[s, 0], t.p[s, 1]
    # Worn down to the concrete, most where the wheels pass, drawn out the way they run.
    wheel = step(0.26, 0.05, np.abs(np.abs(v) - 0.42))
    q = np.stack([u, v, 0 * u], 1).astype(np.float32)
    gone = step(0.565, 0.605, 0.7 * noise(q, (3.2, 13, 1), 5, 15) + 0.3 * noise(q, (22, 40, 1), 3, 16) + 0.075 * wheel - 0.02)
    m.stripes(t, s, (u - v) * 0.707 - 0.158, (1 - 0.92 * gone).astype(np.float32), 0.50, 0.0)
    m.smudge(t, s, "mud", 0.30 * wheel * step(0.44, 0.62, noise(q, (1.6, 9, 1), 4, 17)))
    tyres(t, s, 0.62)
    s = t["floor"]
    m.coat(t, s, "machinery", 2)
    m.darken(t, s, 10 * line(t.p[s, 0], 0.13, 0.03))
    m.smudge(t, s, "mud", 0.55 * step(0.46, 0.62, noise(t.p[s], 2.6, 4, 45)))


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if variant == "flame":
        return paint_flame(t)
    if variant.startswith("container"):
        grabber.load_paint(t)
        grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=variant.endswith("damaged"))
        return
    damaged = variant == "damaged"
    x, y, z = t.p.T
    n = t.n
    s = t["joint"] & (n[:, 2] > 0.7)
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    paint_steel(t, damaged)
    paint_pit(t, damaged)
    paint_walls(t)
    paint_decks(t)
    paint_roof(t)
    s = t["plate"] & (z < 0.45)  # pieces that lie about
    m.coat(t, s, "gdi_main", -2)
    team = t["team"]
    m.coat(t, team, "team", 4)
    m.weathered(t, team, 0.08)
    paint_ = t["plate deck wall rib box"]
    top = t["plate deck"] & (n[:, 2] > 0.8)
    g.hull_light(t, paint_, 1.15)
    # The specks and streaks of the wear gather at the foot, in the corners and in a few fields; elsewhere the paint is calmer.
    low = step(0.9, 0.1, z[paint_]) * 0.6 + 0.4 * step(0.8, 0.4, t.ao[paint_])
    calm = t.col[paint_].copy()
    g.hull_wear(t, paint_, 131, low.astype(np.float32), 1.0)
    q = t.p[paint_]
    where = np.clip(0.16 + 0.55 * step(0.34, 0.04, z[paint_]) + 0.45 * step(0.75, 0.45, t.ao[paint_]) + 0.75 * step(0.53, 0.64, noise(q, 1.5, 3, 137)), 0, 1)
    t.col[paint_] = mix(calm, t.col[paint_], where.astype(np.float32))
    # Fields where the sun has eaten the paint: chalky on the roof, dull and brown on the walls.
    p = t.p[top]
    m.darken(t, top, -5 * step(0.53, 0.63, noise(p, (1.6, 2.4, 1), 5, 141)) + 9 * step(0.54, 0.64, noise(p, (2.6, 1.5, 1), 5, 142)))
    m.smudge(t, top, "gdi_brown", 0.28 * step(0.55, 0.68, noise(p, 3.3, 5, 143)))
    m.darken(t, paint_, -4)
    m.flakes(t, paint_, "heavy", size=0.7)
    # On the rails only here and there a group of chips, never a row along the edge.
    some = team.copy()
    some[team] = noise(t.p[team], 1.7, 3, 139) > 0.57
    m.flakes(t, some, k=0.7, size=0.6)
    m.chips(t, paint_ | some, size=0.6)
    g.nicks(t, paint_ | some, 151)
    m.foot(t, t["wall rib box skirt leg"], 0.0, 0.36, k=0.65)
    m.grime(t, paint_ | t["skirt hatch"], 0.45)
    grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=damaged)
    paint_badge(t)
    m.contact(t, ~t["lamp pad strip floor"], 0.40)
    m.finish(t, ~t["pad strip floor lamp torn inner bowl"])
    m.retint(t, t["steel tank hatch frame black skirt cap leg"], strong=0.8)
    steel = t["steel tank hatch cap leg skirt frame"]
    t.metal[steel] = 0.3
    t.metal[paint_ | team] = np.minimum(t.metal[paint_ | team], 0.3)
    s = t["hatch"]
    t.rough[s] = np.clip(t.rough[s], 0.36, 0.9)
    s = t["copper"]  # matt: a shine turns this red into pink
    t.rough[s], t.metal[s] = np.maximum(t.rough[s], 0.74), 0
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(248, 246, 238), rgb(250, 240, 214), 0.3, 0
    if damaged:
        s = t["lamp"] & (y < 0)
        t.col[s], t.glow[s] = rgb(60, 58, 54), 0
    paint_ground(t, damaged)
    s = t["torn"]
    m.coat(t, s, "steel_dark", -13)
    q = t.p[s]
    m.darken(t, s, 14 * (noise(q, 9, 4, 8) - 0.5))
    rusty(t, s, 0.75 * step(0.47, 0.60, noise(q, 6, 4, 9)))
    bare = step(0.60, 0.66, noise(q, 10, 4, 10))
    t.col[s] = mix(t.col[s], m.P["steel_dark"], 0.60 * bare)
    t.rough[s], t.metal[s] = 0.8, 0
    s = t["beam"]
    m.coat(t, s, "steel_dark", -14)
    rusty(t, s, 0.70 * step(0.44, 0.58, noise(t.p[s], (9, 9, 6), 4, 19)))
    if damaged:
        paint_damage(t)


def paint_damage(t):
    """Burnt and cracked round the wounds; everything else stays as in the whole building."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    level = t.n[:, 2] > 0.7
    s = t["pad"] & level
    cracks(t, s, (x[s], y[s]), ((2.35, -2.30, 1.7, 4), (3.20, 0.85, 0.95, 3), (1.1, -2.2, 0.7, 2)), 5, 0.030)
    s = t["plate joint hatch"] & level & (z > 1.3)
    cracks(t, s, (x[s], y[s]), ((-0.66, -1.25, 0.55, 4), (0.16, -1.15, 0.5, 4), (-0.2, -0.4, 0.7, 3), (-1.5, 1.2, 0.6, 3)), 3, 0.020)
    s = t["deck wall team"] & (y < -1.7) & (x < 1.3) & (z < 1.10)
    cracks(t, s, (x[s], y[s] + 0.8 * z[s]), ((-1.15, -2.00 + 0.8 * LEVEL, 0.45, 4), (-0.40, -2.35 + 0.8 * LEVEL, 0.45, 4)), 7, 0.020)
    from scipy.spatial import cKDTree

    burnt = np.zeros(len(t.p))
    for c, near, far in (((SECOND[0], SECOND[1], 1.5), 0.15, 0.40), ((TANK[0], TANK[1], 1.75), 0.20, 0.55), ((-0.27, -0.37, 1.60), 0.18, 0.50), ((BALLS[1][0], BALLS[1][1], 1.55), 0.18, 0.45), ((1.3, -0.95, 0.9), 0.08, 0.35)):
        d = np.linalg.norm(t.p - np.array(c, np.float32), axis=1)
        burnt = np.maximum(burnt, step(far, near, d + 0.45 * (noise(t.p, 4, 4, 33) - 0.5)))
    wound = t["torn"] & (y < -0.8) & (z > 0.2)
    d = np.minimum(cKDTree(t.p[wound][::7]).query(t.p, distance_upper_bound=0.6, workers=8)[0], 9)
    burnt = np.maximum(burnt, step(0.34, 0.04, d + 0.40 * (noise(t.p, 5, 4, 34) - 0.5)))
    burnt[t["pad strip floor beam"]] *= 0.4
    # The cut faces stay lighter than what lies behind them, only blackened in places and towards the depth.
    burnt[t["torn"]] = 0
    s = t["torn"] & (z > 0.05)
    m.smudge(t, s, "soot", 0.60 * step(0.56, 0.70, noise(t.p[s], 5, 3, 35)))
    burnt[t["inner"]] = 0
    # The torn ends of the rails do not flash white.
    s = t["team"] & (t.team < 0.5) & (d < 0.60)
    m.darken(t, s, 26)
    t.metal[s] = 0
    m.smudge(t, np.ones(len(t.p), bool), "soot", 0.88 * burnt)
    # Floor and walls of the holes: black, with soot, a little rust and dust where something fell.
    s = t["inner"] & (((y < -0.9) & (z > 0.25)) | (x < -2.3))
    q = t.p[s]
    m.coat(t, s, "gap", -4)
    rusty(t, s, 0.40 * step(0.57, 0.66, noise(q, 7, 4, 36)))
    m.smudge(t, s, "mud", 0.35 * step(0.58, 0.68, noise(q, 11, 4, 37)))


def paint_flame(t):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, s = t.p, t["flame"]
    z = p[:, 2] - STACK
    k = step(-0.05, 0.75, z + 0.25 * (noise(p, 7, 3, 4) - 0.5))
    c = mix(np.broadcast_to(rgb(255, 214, 120), (len(p), 3)), rgb(232, 96, 22), step(0.0, 0.5, k))
    c = mix(c, rgb(120, 26, 10), step(0.5, 1.0, k))
    t.col[s], t.glow[s], t.rough[s] = (c * 0.35)[s], c[s], 1.0


def cracks(t, sel, uv, roots, seed=1, width=0.020, dark=0.80, deep=0.010):
    """Breaks that run out from where something hit: every arm wanders, forks and gets thinner until it ends; near the
    middle a few pieces have sunk. uv: two coordinates in metres for the chosen texels; roots: (u, v, length, arms)."""
    import random

    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    import numpy as np

    rng = random.Random(seed)
    pts, wide = [], []

    def walk(u, v, a, length, w):
        gone = 0.0
        while gone < length:
            d = rng.uniform(0.05, 0.15)
            a += rng.gauss(0, 0.20) + (rng.choice((-1, 1)) * rng.uniform(0.4, 0.8) if rng.random() < 0.22 else 0)
            for i in range(24):
                k = i / 24
                left_ = 1 - (gone + d * k) / length
                pts.append((u + math.cos(a) * d * k, v + math.sin(a) * d * k))
                wide.append(w * (0.22 + 0.78 * max(left_, 0)) * (0.75 + 0.5 * rng.random()))
            u, v, gone = u + math.cos(a) * d, v + math.sin(a) * d, gone + d
            if rng.random() < 0.30 and length - gone > 0.12 and w > 0.006:
                walk(u, v, a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), (length - gone) * rng.uniform(0.35, 0.8), w * 0.62)

    for u, v, length, arms in roots:
        turn = rng.uniform(0, math.tau)
        for i in range(arms):
            walk(u, v, turn + math.tau * i / arms + rng.uniform(-0.35, 0.35), length * rng.uniform(0.55, 1.1), width)
    q = np.stack(uv, 1)
    d, i = cKDTree(np.array(pts)).query(q, workers=8, distance_upper_bound=0.12)
    w = np.append(np.array(wide), 0.001)[np.minimum(i, len(wide))]
    d = np.where(np.isfinite(d), d, 9.0) + 0.004 * (noise(t.p[sel], 45, 2, 91) - 0.5)
    core = step(w * 0.5, w * 0.22, d)
    lip = step(w * 0.5 + 0.020, w * 0.5 + 0.004, d) * (1 - core) * step(0.42, 0.60, noise(t.p[sel], 17, 3, 92))
    t.col[sel] *= (1 - dark * core)[:, None] * (1 + 0.20 * lip)[:, None]
    t.h[sel] -= deep * core
    t.team[sel] *= 1 - 0.8 * core
    return core


# --- Not used here any more: gdi_radar.py paints with it.


def sandy(t, sel, colour, dirt=1.0, seed=0, wear=1.0):
    """GDI's worn paint, one tone per plate. Marks have firm outlines: sun-bleached fields on top, brown runs below edges,
    a few stains, spots where the paint is off down to the metal; dark in recesses, pale along edges."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    if not sel.any():
        return
    p, colour, ao, edge = t.p[sel], rgb(*colour), t.ao[sel], t.edge[sel]
    top = np.abs(t.n[sel, 2]) ** 2
    wall = 1 - top
    big, mid, fine = noise(p, 1.9, 4, 21 + seed), noise(p, 9, 3, 22), noise(p, 38, 3, 23)
    c = colour * (0.86 + 0.26 * big + 0.06 * (fine - 0.5))[:, None]
    pale = step(0.47, 0.59, noise(p, 2.2, 4, 27) + 0.10 * (mid - 0.5))
    c = mix(c, np.minimum(c * 1.20 + 0.030, 1), (0.25 + 0.60 * top) * pale)
    stain = step(0.565, 0.635, 0.75 * noise(p, (2.4, 2.4, 4), 4, 25) + 0.25 * mid)
    c = mix(c, colour * np.array((0.46, 0.42, 0.38), np.float32), 0.46 * dirt * stain)
    run = noise(p, (10, 10, 1.3), 4, 24)
    c = mix(c, colour * np.array((0.42, 0.37, 0.31), np.float32), 0.55 * dirt * wall * step(0.55, 0.66, run))
    rust = step(0.585, 0.64, noise(p, (15, 15, 2.0), 4, 28)) * step(0.45, 0.58, noise(p, 2.6, 3, 29))
    c = mix(c, rgb(118, 66, 34), 0.55 * dirt * rust * (0.25 + 0.75 * wall))
    # Recesses, joints and what lies below an edge.
    c = mix(c, c * np.array((0.27, 0.25, 0.25), np.float32), 0.92 * step(0.74, 0.22, ao))
    c = mix(c, np.minimum(c * 1.50 + 0.06, 1), 0.80 * wear * step(0.25, 0.75, edge) * step(0.36, 0.50, mid))
    bare = 0.60 * noise(p, 7.5, 4, 30) + 0.24 * mid + 0.16 * fine + 0.13 * edge - 0.045 / max(wear, 0.1) + 0.045
    rim, bare = step(0.612, 0.626, bare) * wear, step(0.632, 0.646, bare) * wear
    c = mix(c, c * 0.45, rim)
    c = mix(c, rgb(104, 99, 92) * (0.75 + 0.5 * fine)[:, None], 0.92 * bare)
    t.col[sel] = c
    t.rough[sel] = 0.74 + 0.16 * (big - 0.5) - 0.22 * bare
    t.metal[sel] = 0.45 * bare
    t.h[sel] += 0.0010 * mid - 0.0016 * bare
