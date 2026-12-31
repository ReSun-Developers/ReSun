"""Kodiak, GDI's command ship, landed: 7.4 m long, 3 m wide. The bow points to +X.

Volumes traced on the sprite (reports/gdi_kodiak.trace.json), forms after Westwood's film stills: one long slab-sided forward hull that ends
in a sloping hood over a window slot and a chin, two boxy engine pods with deep intakes and a silver dome in the flank, a flat back with one
large plate, and the command tower that grows out of it with a long front slope, its sensor drum and two blades on the roof.
Everything smaller than that is paint. The original has no buildup: the ship stands on the map or it does not.
Lamps after the original: both strobes on the pods (lights), the position lamp behind the nose ("bow") and the two landing lights
that run through white, amber and red ("landing"); the damaged ship keeps the bow lamp and one flickering strobe."""
import math

import numpy as np
from buildup_poses import mix
from kit import chunks, prune, solid

NAME = "gdi_kodiak"
FOLDER = "structures/gdi"
ART = "structures/gdi/gdi_kodiak_art.tres"
SIZE = {"": 2048, "damaged": 2048, "bow": 64, "bow_damaged": 64, "landing": 256, "landing_damaged": 256}
AO_IN_COLOUR = 0.0
BEVEL = 0.012
SHARP = 32
VARIANTS = ("", "damaged", "bow", "bow_damaged", "landing", "landing_damaged")
PARTS = ["pod", "front", "frame", "intake", "vane", "band", "dome", "ring", "deck", "plate", "bar", "trench", "tower", "post", "blade", "drum", "steel",
         "neck", "bow", "cabin", "slot", "chin", "lamp", "skid", "leg", "torn", "core", "beam", "scrap", "arm", "rim", "aerial", "white", "amber", "red"]
AXIS = -0.27  # the ship's middle lies here, as on the sprite
POD = 1.12  # middle of a pod, from there
TICK = 900 / 350 / 15  # seconds per picture of the original's lamps
NAME_MIDDLE, NAME_GAP = 2.16, 0.185  # of the lettering on the neck; from there to the seam in it
SENSOR = (-3.04, 0.0, 1.565)
SCAN_AXIS = np.array((0.24, math.sqrt(1 - 0.24 ** 2), 0.0))
RAKE = math.tan(math.radians(19))  # intake brow projects ahead of the sill
STROBE = (-0.60, 1.20, 0.985)
BOW_LAMP = (2.89, -0.425, 0.275)
LANDING = ((2.22, -0.425, 0.275), (2.55, -0.425, 0.275))
DOME = (-1.25, 0.47, 0.30)  # x, z, radius on the flank of a pod


def along(b, rows, part, floor=True, cap=True):
    """Skin along the ship: rows of (x, [(y, z)])."""
    with solid(b):
        b.loft([[(x, y, z) for y, z in line] for x, line in rows], part, floor=floor, cap=cap)


def across(b, line, y0, y1, part, cut=0.0):
    """Body with one side view, (x, z), from y0 to y1; cut: how much the outer sides lean in above."""
    with solid(b):
        b.loft([[(x, y0, z) for x, z in line], [(x, y1, z) for x, z in line]], part)


# x, how far out it goes, bottom, shoulder, top
STATIONS = ((-3.44, 0.30, 0.33, 0.67, 0.75), (-3.22, 0.33, 0.27, 0.70, 0.78), (-1.90, 0.37, 0.12, 0.81, 0.93), (-0.84, 0.37, 0.11, 0.85, 0.98),
            (-0.82, 0.32, 0.16, 0.81, 0.93), (-0.54, 0.32, 0.16, 0.81, 0.93), (-0.52, 0.37, 0.11, 0.85, 0.98), (0.12, 0.38, 0.11, 0.84, 0.955), (1.04, 0.36, 0.125, 0.73, 0.835))
KINDS = ("frame", "pod", "pod", "band", "band", "band", "pod", "front", "front", "rim", "intake")


def section(s, half, low, eave, top, less=0.0):
    """Outline of a pod seen from the front; s: side of the ship. The outer shoulder is broader than the inner one."""
    y = [-half + 0.07, half - 0.07, half, half, half - 0.045, half - 0.15, -half + 0.08, -half, -half]
    z = [low, low, low + 0.10, eave - 0.03, eave + 0.55 * (top - eave), top, top, eave, low + 0.10]
    if less:
        y = [v - math.copysign(less, v) for v in y]
        z = [w + less if i in (0, 1, 2, 8) else w - less for i, w in enumerate(z)]
    return [(s * (POD + v), w) for v, w in zip(y, z)]


def mouth(x, line):
    """Tilt the whole duct section, including the lip and the recessed throat."""
    return [(x + RAKE * (z - 0.48), y, z) for y, z in line]


def vane(b, x, y, half, low, top, depth):
    """A recessed divider parallel to the lip, extending to the back wall."""
    with solid(b):
        line = ((-depth, low), (-0.05, low), (-0.05, top), (-depth, top))
        b.loft([[(x + dx + RAKE * (z - 0.48), v, z) for dx, z in line] for v in (y - half, y + half)], "vane")


def pod(b, s, damaged):
    x, *last = STATIONS[-1]
    table, kinds = list(STATIONS), list(KINDS)
    if damaged:  # more rows where the skin breaks
        for share in (0.66, 0.33):
            table.insert(2, tuple(mix(p, q, share) for p, q in zip(STATIONS[1], STATIONS[2])))
            kinds.insert(1, "pod")
    rows = [[(x0, y, z) for y, z in section(s, *size)] for x0, *size in table[:-1]]
    for dx, inset in ((0.0, 0.0), (0.025, 0.028), (0.025, 0.065), (-0.31, 0.085)):
        rows.append(mouth(x + dx, section(s, *last, inset)))
    with solid(b):
        b.loft(rows, kinds)
    _, low, _, top = last
    for v in (-0.15, 0.0, 0.15):
        vane(b, x, s * (POD + v), 0.023, low + 0.07, top - 0.07, 0.31)
    dome_x, dome_z, r = DOME
    with b.at(loc=(dome_x, s * (POD + 0.355), dome_z), rot=(90 if s < 0 else -90, 0, 0)):
        b.lathe((0, 0, 0), [(r + 0.055, -0.08, "ring"), (r + 0.055, 0.035, "ring"), (r + 0.02, 0.055, "ring"), (r, 0.055, "ring"), (r - 0.02, 0.0, "dome"),
                            (r * 0.86, 0.104, "dome"), (r * 0.64, 0.183, "dome"), (r * 0.34, 0.229, "dome"), (0, 0.24, "dome")], 20)


def feet(b, s):
    """Two landing skids under each pod."""
    for x0, x1, y in ((-2.78, -1.88, 1.40), (-1.22, -0.20, 1.50)):
        across(b, [(x0, 0.0), (x1, 0.0), (x1 + 0.06, 0.07), (x1 - 0.10, 0.085), (x0 + 0.10, 0.085), (x0 - 0.06, 0.07)], s * (y - 0.10), s * (y + 0.09), "skid")
        for x in (mix(x0, x1, 0.22), mix(x0, x1, 0.78)):
            b.beam((x, s * (y - 0.02), 0.06), (x, s * (y - 0.18), 0.40), 0.10, 0.10, "leg")


def intake(b, s):
    """The smaller intake between a pod and the neck."""
    lip = 1.10
    def row(x, inset):
        y0, y1 = 0.395 + inset, 0.765 - inset
        z0, z1 = 0.18 + inset, 0.695 - inset
        c = 0.045
        line = [(y0 + c, z0), (y1 - c, z0), (y1, z0 + c), (y1, z1 - c),
                (y1 - c, z1), (y0 + c, z1), (y0, z1 - c), (y0, z0 + c)]
        return mouth(x, [(s * y, z) for y, z in line])
    with solid(b):
        b.loft([row(0.39, 0), row(lip, 0), row(lip + 0.02, 0.018), row(lip + 0.02, 0.05), row(lip - 0.24, 0.065)],
               ["deck", "deck", "rim", "intake"], floor=False)
    for y in (0.53, 0.63):
        vane(b, lip, s * y, 0.017, 0.235, 0.64, 0.24)


def back(b, damaged):
    """The flat back between the pods, with the trench in front of the tower."""
    def row(x, z, half=0.80):
        return x, [(-half + 0.10, 0.30), (half - 0.10, 0.30), (half, 0.45), (half, z - 0.07), (half - 0.08, z), (-half + 0.08, z), (-half, z - 0.07), (-half, 0.45)]
    under = [row(x, 1.10 - 0.043 * (x + 1.51)) for x in (-1.25, -1.00, -0.75)] if damaged else []
    along(b, [row(-2.50, 0.80, 0.42), row(-2.30, 1.02, 0.52), row(-2.06, 1.04, 0.78), row(-2.05, 0.86, 0.78), row(-1.52, 0.86, 0.80), row(-1.51, 1.10), *under, row(-0.42, 1.06), row(0.32, 1.00), row(0.56, 0.91, 0.745)],
          ["deck", "deck", "trench", "trench", "trench"] + ["deck"] * 3 * damaged + ["deck", "deck", "deck"])
    across(b, [(-1.90, 0.80), (-1.72, 0.80), (-1.73, 0.93), (-1.87, 0.96)], -0.50, 0.50, "bar")


def big_plate(b):
    """The one large plate of the back: thick, with sloping rims."""
    def ring(d, h):
        return [(x, y, z + h) for x, y, z in ((-1.46 + d, -0.68 + d, 1.10), (-0.80 - d, -0.68 + d, 1.075), (-0.80 - d, 0.68 - d, 1.075), (-1.46 + d, 0.68 - d, 1.10))]
    with solid(b):
        b.loft([ring(0, -0.06), ring(0, 0.026), ring(0.06, 0.078)], "plate")


def bar(b):
    across(b, [(-0.72, 1.00), (-0.44, 1.00), (-0.44, 1.10), (-0.50, 1.145), (-0.66, 1.15), (-0.72, 1.11)], -0.74, 0.74, "bar")


def tower(b, damaged):
    """Grows out of the back: long front slope, the row of windows in a steep face, a roof that ends far behind the foot."""
    side = [(-2.05, 0.62), (-2.05, 1.08), (-2.66, 1.21), (-2.80, 1.375), (-2.92, 1.415), (-3.42, 1.385), (-3.50, 1.30), (-3.48, 1.10), (-2.95, 0.86), (-2.90, 0.62)]
    lean = {1.21: 0.02, 1.375: 0.045, 1.415: 0.10, 1.385: 0.10, 1.30: 0.03}
    def row(s):
        return [(x, s * (0.545 - lean.get(z, 0.0)), z) for x, z in side]
    with solid(b):
        b.loft([row(-1), row(1)], "tower")
    b.box((-3.05, 0.0, 0.46), (0.24, 0.62, 0.92), "post")
    # Westwood's flight close-up shows a gold scanner gearbox above a dark bearing.
    x, y, z = SENSOR
    b.lathe((x, y, z - 0.195), [(0.155, 0, "drum"), (0.155, 0.09, "drum"), (0.120, 0.12, "drum"), (0, 0.12, "drum")], 12)
    across(b, [(x - 0.20, z - 0.06), (x - 0.12, z - 0.11), (x + 0.14, z - 0.11),
               (x + 0.22, z - 0.035), (x + 0.22, z + 0.045), (x + 0.11, z + 0.11),
               (x - 0.15, z + 0.11), (x - 0.20, z + 0.055)], -0.19, 0.19, "arm")
    for sign in (-1, 1):
        blade(b, sign)
        b.beam((x - 0.11, sign * 0.13, z + 0.08), (x - 0.20, sign * 0.13, z + 0.51), 0.038, 0.038, "aerial")


def blade(b, sign):
    """Opposed level vanes on a common axis. The top ribs are painted."""
    axis = sign * SCAN_AXIS
    side = np.cross((0, 0, 1), axis)
    def row(at, half, height):
        q = np.array(SENSOR) + axis * at
        return [tuple(q + side * half * u + (0, 0, height * v)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    with solid(b):
        b.loft([row(0.15, 0.065, 0.038), row(0.29, 0.068, 0.038), row(0.36, 0.138, 0.045),
                row(1.02, 0.115, 0.038), row(1.15, 0.060, 0.025)], ["arm", "blade", "blade", "blade"])


def hull(x, half, low, top):
    """Section of the forward hull."""
    c = 0.055
    return x, [(-half + 0.09, low), (half - 0.09, low), (half, low + 0.10), (half, top - c), (half - c, top), (-half + c, top), (-half, top - c), (-half, low + 0.10)]


def forward(b, damaged):
    """One long slab, a dark collar behind the nose, the hood, the window slot under its brow and the chin."""
    along(b, [hull(0.55, 0.40, 0.24, 0.94), *(hull(x, 0.403, 0.23, 0.943) for x in (0.95, 1.25, 1.60) if damaged), hull(2.66, 0.41, 0.21, 0.95)], "neck", cap=False)
    along(b, [hull(2.62, 0.375, 0.22, 0.915), hull(2.76, 0.375, 0.22, 0.915)], "slot")
    side = [(2.72, 0.17), (3.72, 0.13), (3.82, 0.16), (3.93, 0.385), (3.93, 0.43), (3.80, 0.44), (3.80, 0.515), (3.97, 0.525), (3.96, 0.585), (3.62, 0.745), (3.24, 0.915), (2.72, 0.955)]
    kinds = ["chin", "chin", "chin", "chin", "slot", "slot", "slot", "bow", "bow", "bow", "bow", "bow"]
    c = 0.05
    def row(y, d):
        s = math.copysign(1, y)
        out = []
        for x, z in side:
            high = max(0.0, min(1.0, (z - 0.55) / 0.2)) if x > 2.8 else 1.0 if z > 0.9 else 0.0
            out.append((x, y, z - d * (high > 0.1)))
        return out
    first = len(b.bm.faces)
    with solid(b):
        b.loft([row(-0.42, c), row(-0.42 + c, 0), row(0.42 - c, 0), row(0.42, c)], "bow")
    b.bm.faces.ensure_lookup_table()
    n = len(side)
    for i, f in enumerate(b.bm.faces[first:first + 3 * n]):
        f[b.part] = b.ids[kinds[i % n]]
    # The low cabin on the hood.
    with solid(b):
        b.loft([[(2.86, y, 0.90), (3.46, y, 0.78), (3.26, z, 0.975), (2.90, z, 0.985)] for y, z in ((-0.25, -0.20), (0.25, 0.20))], "cabin")


def thruster(b, x, z, r, s):
    """Swivel thruster in the flank: a ring with a short nozzle that looks down."""
    with b.at(loc=(x, s * 0.40, z), rot=(90 if s < 0 else -90, 0, 0)):
        b.lathe((0, 0, 0), [(r, -0.03, "ring"), (r, 0.05, "ring"), (r * 0.80, 0.075, "ring"), (r * 0.74, 0.045, "dome"), (0, 0.075, "dome")], 16)
    y = s * (0.40 + 0.085)
    b.lathe((x + 0.02, y, 0.0), [(r * 0.46, z - r * 1.30, "leg"), (r * 0.50, z - r * 0.55, "leg"), (r * 0.36, z - r * 0.15, "leg"), (0, z - r * 0.10, "leg")], 12)


# ---- damage --------------------------------------------------------------------------------------------------

def unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


def tear(b, first, part, places, seed, middle, thick=0.04, cuts=2):
    """Breaks a hole through the thin skin made since face number `first`: straight, sharp corners, and the thickness of the plate all round.
    part: one or several; places: [(centre, radius along x, y, z)], which run into one another; middle: a point under the skin."""
    import bmesh
    from mathutils import Vector

    bm, rng = b.bm, np.random.default_rng(seed)
    parts = {b.ids[name] for name in part.split()}
    holes = []
    for centre, radius in places:
        c = np.array(centre, float)
        down_way = unit(np.array(middle) - c)
        e1 = unit(np.cross(down_way, (0.0, 1.0, 0.2)))
        holes.append((c, np.array(radius, float), rng.uniform(0.70, 1.25, 11), e1, np.cross(down_way, e1)))

    def away(co, hole):
        c, r, spikes, e1, e2 = hole
        d = (np.array(co) - c) / r
        way = math.atan2(d @ e2, d @ e1) / math.tau * 11
        return float(np.linalg.norm(d)) / mix(spikes[int(way // 1) % 11], spikes[int(way // 1 + 1) % 11], way % 1)

    def dist(co):
        return min(away(co, hole) for hole in holes)

    def mine():
        bm.faces.ensure_lookup_table()
        return [f for f in bm.faces[first:] if f[b.part] in parts and min(dist(f.calc_center_median()), *(dist(v.co) for v in f.verts)) < 1.35]

    for _ in range(cuts):
        edges = {e for f in mine() for e in f.edges if e.calc_length() > 0.16}
        bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in mine() if len(f.verts) > 3])
    inside = {f for f in mine() if dist(f.calc_center_median()) < 1}
    for _ in range(2):  # no single teeth
        inside |= {f for g in inside for e in g.edges for f in e.link_faces if f not in inside and f[b.part] in parts and sum(any(h in inside for h in x.link_faces) for x in f.edges) > 1}
    border = [e for e in dict.fromkeys(e for f in inside for e in f.edges) if sum(f in inside for f in e.link_faces) == 1 and len(e.link_faces) == 2]
    down = {}
    for v in dict.fromkeys(v for e in border for v in e.verts):
        v.normal_update()
        way = (Vector(middle) - v.co).normalized()
        d = -v.normal if v.normal.dot(way) < 0 else v.normal
        out = v.co - Vector(min(holes, key=lambda hole: away(v.co, hole))[0])
        out = (out - d * out.dot(d)).normalized()
        v.co += out * float(rng.uniform(-0.04, 0.03)) - d * float(rng.uniform(0.0, 0.035))
        down[v] = bm.verts.new(v.co + d * thick * float(rng.uniform(0.35, 2.0)) + out * -0.02)
    for e in border:
        f = next(f for f in e.link_faces if f not in inside)
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, down[p], down[q]), "torn")
        b._seam(p, q)
    bmesh.ops.delete(bm, geom=list(inside), context="FACES")


def pocket(b, middle, deep):
    """A black hollow behind each hole made by tear(), so that no back of a sheet shows in there."""
    rims = {e for f in b.bm.faces if f[b.part] == b.ids["torn"] for e in f.edges if len(e.link_faces) == 1}
    while rims:
        loop_, grown = set(), [min(rims, key=lambda e: tuple(e.verts[0].co))]
        while grown:
            e = grown.pop()
            if e in rims:
                rims.remove(e)
                loop_.add(e)
                grown += [o for v in e.verts for o in v.link_edges if o in rims]
        edges = sorted(loop_, key=lambda e: tuple(e.verts[0].co) + tuple(e.verts[1].co))
        verts = list(dict.fromkeys(v for e in edges for v in e.verts))
        hollow = sum((np.array(v.co) for v in verts), np.zeros(3)) / len(verts)
        way = unit(middle - hollow)
        size = max(np.linalg.norm(np.array(v.co) - hollow) for v in verts)
        far = min(deep, 1.2 * size)
        floor = {v: b.bm.verts.new(tuple(mix(np.array(v.co), hollow, 0.10) + way * far)) for v in verts}
        tip = b.bm.verts.new(tuple(hollow + way * (far + 0.02)))
        for e in edges:
            loop = next(x for x in e.link_faces[0].loops if x.edge == e)
            p, q = loop.vert, loop.link_loop_next.vert
            b.face((q, p, floor[p], floor[q]), "core")
            b.face((floor[q], floor[p], tip), "core")
            b._seam(p, q)


def scrap(b, corners, thick=0.022):
    """A flat piece of plate that still stands or hangs in a hole; corners: its outline, any way round."""
    p = np.array(corners, float)
    n = unit(sum((np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1)), np.zeros(3))) * thick / 2
    front, rear = ([b.bm.verts.new(tuple(q + s * n)) for q in p] for s in (1, -1))
    b.face(front, "scrap")
    b.face(rear[::-1], "scrap")
    for i in range(len(p)):
        k = (i + 1) % len(p)
        b.face((front[k], front[i], rear[i], rear[k]), "scrap")


def wreck(b):
    """The wounds of the sprite: rear of the near pod down to its dome, the edge of the deck beside it, the big plate, the root of the neck."""
    y = -POD
    tear(b, 0, "pod frame", [((-3.06, y + 0.08, 0.82), (0.66, 0.56, 0.36)), ((-2.42, y - 0.22, 0.86), (0.40, 0.32, 0.30)), ((-2.02, y - 0.36, 0.80), (0.30, 0.22, 0.24)), ((-3.36, y - 0.24, 0.50), (0.26, 0.24, 0.24))],
         4, (-2.70, y, 0.30))
    tear(b, 0, "pod", [((-1.78, y + 0.36, 0.90), (0.46, 0.24, 0.26)), ((-1.26, y + 0.36, 0.95), (0.39, 0.21, 0.24))], 9, (-1.55, y, 0.40))
    pocket(b, np.array((-2.30, y, 0.12)), 0.42)
    tear(b, 0, "deck", [((-1.36, -0.80, 1.02), (0.24, 0.22, 0.22)), ((-0.92, -0.80, 1.00), (0.26, 0.18, 0.20)), ((-1.10, -0.36, 1.09), (0.43, 0.43, 0.18))], 11, (-1.10, -0.35, 0.60))
    pocket(b, np.array((-1.10, -0.40, 0.45)), 0.45)
    tear(b, 0, "plate", [((-1.10, -0.28, 1.17), (0.43, 0.40, 0.25)), ((-1.33, -0.62, 1.12), (0.17, 0.20, 0.22)), ((-0.93, -0.62, 1.12), (0.13, 0.20, 0.22))], 5, (-1.10, -0.30, 0.70))
    tear(b, 0, "neck", [((1.22, -0.30, 0.94), (0.51, 0.38, 0.27)), ((0.98, -0.40, 0.74), (0.40, 0.28, 0.34)), ((1.62, -0.40, 0.86), (0.26, 0.18, 0.15))], 7, (1.25, 0.0, 0.40))
    pocket(b, np.array((1.25, 0.0, 0.40)), 0.40)
    for p, c, w in (((-3.30, y - 0.26, 0.34), (-2.20, y + 0.02, 0.46), 0.07), ((-2.94, y + 0.30, 0.50), (-2.86, y - 0.30, 0.40), 0.06), ((-2.42, y + 0.30, 0.56), (-2.36, y - 0.32, 0.46), 0.06),
                    ((-1.42, -0.62, 0.86), (-0.80, -0.20, 0.80), 0.07), ((-1.95, -0.70, 0.72), (-1.10, -0.76, 0.78), 0.05), ((0.86, -0.20, 0.72), (1.62, -0.30, 0.76), 0.06), ((1.24, -0.36, 0.56), (1.16, -0.02, 0.84), 0.05)):
        b.beam(p, c, w, w, "beam")
    # Plates that stand on in the holes: frames across the pod, sheets that hang from a rim, one piece of the big plate in the pit.
    for x, line in ((-2.92, ((-0.32, 0.20), (0.30, 0.20), (0.34, 0.52), (0.20, 0.60), (0.12, 0.44), (-0.02, 0.62), (-0.10, 0.40), (-0.24, 0.55), (-0.34, 0.42))),
                    (-2.40, ((-0.34, 0.20), (0.32, 0.20), (0.35, 0.66), (0.22, 0.72), (0.10, 0.50), (-0.04, 0.70), (-0.16, 0.46), (-0.30, 0.68), (-0.36, 0.50)))):
        scrap(b, [(x + 0.05 * v, y + v, w) for v, w in line], 0.03)
    for corners in (((-3.24, y - 0.30, 0.44), (-2.92, y - 0.345, 0.42), (-2.86, y - 0.33, 0.62), (-2.98, y - 0.31, 0.56), (-3.08, y - 0.30, 0.70)),
                    ((-2.74, y - 0.35, 0.40), (-2.30, y - 0.362, 0.42), (-2.34, y - 0.35, 0.60), (-2.46, y - 0.34, 0.76), (-2.54, y - 0.35, 0.58), (-2.68, y - 0.33, 0.66)),
                    ((-2.76, y + 0.10, 0.56), (-2.44, y + 0.16, 0.52), (-2.40, y - 0.10, 0.44), (-2.62, y - 0.16, 0.42)),
                    ((-2.20, y - 0.02, 0.70), (-1.90, y + 0.02, 0.74), (-1.86, y - 0.20, 0.62), (-2.04, y - 0.28, 0.54), (-2.26, y - 0.18, 0.58)),
                    ((-1.92, -0.80, 0.70), (-1.62, -0.74, 0.76), (-1.58, -0.90, 0.80), (-1.80, -0.98, 0.72)),
                    ((-1.36, -0.76, 0.78), (-1.10, -0.70, 0.84), (-1.04, -0.90, 0.88), (-1.26, -0.94, 0.80)),
                    ((-1.34, -0.36, 0.86), (-1.00, -0.46, 0.94), (-0.94, -0.16, 1.00), (-1.14, -0.06, 0.96), (-1.30, -0.14, 0.88)),
                    ((-0.98, -0.60, 0.86), (-0.78, -0.62, 0.92), (-0.80, -0.38, 0.96), (-0.94, -0.42, 0.88)),
                    ((0.84, -0.412, 0.66), (1.04, -0.42, 0.70), (1.02, -0.45, 0.42), (0.90, -0.445, 0.30), (0.86, -0.43, 0.46)),
                    ((1.58, -0.415, 0.80), (1.78, -0.415, 0.76), (1.72, -0.44, 0.56), (1.63, -0.43, 0.62)),
                    ((0.96, -0.30, 0.74), (1.28, -0.22, 0.80), (1.22, -0.02, 0.86), (1.00, -0.06, 0.78)),
                    ((1.36, -0.34, 0.76), (1.60, -0.32, 0.86), (1.56, -0.12, 0.90), (1.38, -0.16, 0.80))):
        scrap(b, corners)


def body(b, damaged):
    for s in (-1, 1):
        pod(b, s, damaged and s < 0)
        feet(b, s)
        intake(b, s)
        thruster(b, 1.40, 0.50, 0.23, s)
        thruster(b, 3.22, 0.36, 0.13, s)
        x, y, z = STROBE
        b.lathe((x, s * y, z - 0.02), [(0.075, 0, "steel"), (0.065, 0.045, "steel"), (0.050, 0.05, "lamp"), (0.035, 0.09, "lamp"), (0, 0.10, "lamp")], 8)
        for x, y, z in (*LANDING, BOW_LAMP):
            b.box((x, s * 0.41, z), (0.11, 0.05, 0.085), "steel", floor=True, taper=0.01)
    back(b, damaged)
    big_plate(b)
    bar(b)
    tower(b, damaged)
    forward(b, damaged)
    # Front gear: one foot under the neck, a skid under the chin.
    for x0, x1, half in ((1.22, 1.58, 0.44), (3.38, 3.82, 0.36)):
        across(b, [(x0, 0.0), (x1, 0.0), (x1 + 0.05, 0.07), (x0 - 0.05, 0.07)], -half, half, "skid")
        b.box(((x0 + x1) / 2 - 0.05, 0, 0.17), (0.18, 0.34, 0.26), "leg")
    if damaged:  # last: once faces are gone, solid() can no longer tell which ones are new
        wreck(b)
        chunks(b, ((-3.10, -1.62, 0, 0.16, 25, "pod"), (-2.62, -1.70, 0, 0.10, 70, "steel"), (1.02, -0.62, 0, 0.12, 40, "neck"), (0.78, -0.98 + 0.45, 0, 0.09, 10, "steel"),
                   (-1.55, -1.70, 0, 0.09, 50, "pod"), (1.86, -0.66, 0, 0.13, 65, "neck"), (-0.72, -0.86, 0.94, 0.10, 20, "plate")))


def shape(b, variant):
    if variant.startswith(("bow", "landing")):
        return lens(b, variant)
    with b.at(loc=(0, AXIS, 0)):
        body(b, variant == "damaged")
    prune(b, keep=("torn", "core", "beam", "scrap"))


# ---- lamps ---------------------------------------------------------------------------------------------------

def lens(b, variant):
    """The lit glasses: one body per colour on a bone of its own, of which the clip shows one at a time."""
    spots = LANDING if variant.startswith("landing") else (BOW_LAMP,)
    for i, colour in enumerate(("white", "amber", "red") if variant.startswith("landing") else ("white",)):
        b.bone = colour
        for x, y, z in spots:
            b.box((x, y - 0.027, z), (0.085, 0.022, 0.062), colour, floor=True)


HIDDEN = ((0, 0, -0.4), (0, 0, 0), (0.001, 0.001, 0.001))
SHOWN = ((0, 0, 0), (0, 0, 0), (1, 1, 1))


def bow(t):
    """22 pictures, lit in the first six."""
    return {"white": SHOWN if t * 22 < 4 else HIDDEN}


def landing(t):
    f = t * 12
    return {name: SHOWN if a <= f < c else HIDDEN for name, a, c in (("white", 0, 1), ("amber", 1, 3), ("red", 3, 5))}


def dead(t):
    return {name: HIDDEN for name in ("white", "amber", "red")}


_BOW = {"white": (None, (BOW_LAMP[0], BOW_LAMP[1], BOW_LAMP[2]))}
_LANDING = {name: (None, (2.385, -0.425, 0.275)) for name in ("white", "amber", "red")}
LOOPS = {"bow": (_BOW, {"blink": (22 * TICK, bow)}), "bow_damaged": (_BOW, {"blink": (22 * TICK, bow)}),
         "landing": (_LANDING, {"blink": (12 * TICK, landing)}), "landing_damaged": (_LANDING, {"blink": (12 * TICK, dead)})}
PLACE = {"bow": (0, AXIS, 0), "landing": (0, AXIS, 0)}
NO_SHADOW = ("bow", "bow_damaged", "landing", "landing_damaged")
CHASE = {"seconds": 12 * TICK, "steps": 12, "row_delay": 0, "energy": 3.0, "warm": (0.75, 0.80, 1.0), "flash": (0.95, 0.97, 1.0),
         "pale": (0.70, 0.75, 1.0), "flare": (0.40, 0.45, 1.0), "deep": (0.12, 0.12, 0.6)}
# On, nearly off, on and out: two rows in one place, the second two pictures later.
CHASE_DAMAGED = {"seconds": 11 * 900 / 220 / 15, "steps": 11, "row_delay": 2, "energy": 2.4, "warm": (0.05, 0.05, 0.08), "pale": (0.30, 0.32, 0.55), "flare": (0.25, 0.28, 0.6)}


def lights(b, damaged):
    x, y, z = STROBE
    for s in (1,) if damaged else (-1, 1):
        at = np.array((x, AXIS + s * y, z + 0.05))
        for row in (0, 1) if damaged else (0,):
            b.glow(at + (0, 0, 0.05 + 0.004 * row), (0, 0, 1), 0.34, 0.34, row, up=(0, 1, 0))
            b.glow(at + (0.04 + 0.004 * row, -0.04, 0.01), (1, -1, 0.4), 0.34, 0.34, row)


# ---- paint ---------------------------------------------------------------------------------------------------
# q: places in the coordinates of the ship, y from its middle. Joints far apart, T-shaped, never the same on both sides of an edge.

def one_of(sel, inside):
    """Selection within a selection."""
    out = np.zeros(len(sel), bool)
    out[np.flatnonzero(sel)[inside]] = True
    return out


def paint_pods(t, q, n):
    import materials as m
    from paint_lib import gdi_disc, gdi_emblem, noise, stamp, step
    from paint_lib import mix as blend

    x, y, z = q.T
    out = np.abs(y) - POD
    s = t["pod"]
    m.coat(t, s, "gdi_main", 1)
    flank = s & (np.abs(n[:, 1]) > 0.7)
    top = s & (n[:, 2] > 0.7)
    near = y < 0
    for sel, layout in ((flank & near, [(-9, -2.72, -9, 9, "gdi_main", -5), (-2.72, -1.62, -9, 9, "gdi_main", 3), (-1.62, -0.80, 0.60, 9, "gdi_light", -4), (-1.62, -0.80, -9, 0.60, "gdi_main", -2), (-0.56, 9, -9, 9, "gdi_main", 2)]),
                        (flank & ~near, [(-9, -2.30, -9, 9, "gdi_main", -2), (-2.30, -0.80, -9, 9, "gdi_main", 2), (-0.56, 9, -9, 9, "gdi_main")])):
        m.plates(t, sel, x[sel], z[sel], layout)
    for sel, layout in ((top & near, [(-9, -2.35, -9, 9, "gdi_main", 1), (-2.35, -0.80, -9, 9, "gdi_light", -4), (-0.56, 9, -9, 9, "gdi_main", -3)]),
                        (top & ~near, [(-9, -1.55, -9, 9, "gdi_light", -5), (-1.55, -0.80, -9, 9, "gdi_main", -3), (-0.56, 9, -9, 9, "gdi_main", 1)])):
        m.plates(t, sel, x[sel], out[sel], layout, "roof")
    # What sits on the flanks: one louvre, one service flap, the emblem behind the dome.
    f = flank & near
    m.vent(t, f, x[f], z[f], (-3.10, -2.86, 0.44, 0.62), 0.034, 0.030)
    m.hatch(t, f, x[f], z[f], (-0.40, -0.10, 0.30, 0.58), 4, 0.03)
    size, cx, cz = 0.44, -2.17, 0.49
    side = np.sign(-y[flank])
    u, v = 0.5 + side * (x[flank] - cx) / size, 0.5 + (z[flank] - cz) / size
    kept = step(0.32, 0.44, noise(t.p[flank], 11, 4, 201))
    t.col[flank] = blend(t.col[flank], m.P["gdi_shade"], 0.85 * kept * stamp(gdi_disc(), u, v))
    t.col[flank] = blend(t.col[flank], m.shade(m.P["gdi_pale"][None], 7)[0], 0.92 * kept * stamp(gdi_emblem(), u, v))
    m.hatch(t, top, x[top], out[top], (-2.00, -1.62, -0.12, 0.16), 4, 0.04)
    # Sunken belt.
    s = t["band"]
    m.coat(t, s, "machinery", 1)
    rib = step(0.10, 0.18, np.abs((x[s] / 0.070) % 1 - 0.5) - 0.12) * (np.abs(n[s, 0]) < 0.5)
    m.darken(t, s, 7 - 14 * rib)
    t.h[s] += 0.010 * rib
    m.coat(t, t["frame"], "machinery", 0)
    m.coat(t, t["rim"], "gdi_main", 2)
    # Louvres across the back of the intakes, a few of them scraped.
    s = t["intake"]
    m.coat(t, s, "gap")
    bar_ = step(0.02, 0.10, np.abs((z[s] / 0.095) % 1 - 0.5) - 0.24) * (np.abs(n[s, 0]) > 0.6)
    t.col[s] = blend(t.col[s], m.P["steel_dark"] * 0.75, 0.9 * bar_)
    t.h[s] += 0.012 * bar_


def paint_team(t, q, n):
    """Fronts of the pods and the whole bow, clean; joints only where the form has them."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = q.T
    out = np.abs(y) - POD
    s = t["front bow cabin chin"]
    m.coat(t, s, "team", 6)
    s = t["front"]
    m.seam(t, s, x[s] - 0.125)
    flank = s & (np.abs(n[:, 1]) > 0.7)
    m.seam(t, flank, np.where(x[flank] > 0.14, z[flank] - 0.36, 9))
    m.hatch(t, flank, x[flank], z[flank], (0.62, 0.86, 0.17, 0.30), 3, 0.02, seams="flap")
    top = s & (n[:, 2] > 0.7)
    m.seam(t, top, np.where(x[top] > 0.14, x[top] - 0.55, 9), "roof")
    m.vent(t, top, x[top], out[top], (0.24, 0.44, -0.13, 0.12), 0.036, 0.032)
    s = t["bow"]
    flank = s & (np.abs(n[:, 1]) > 0.7)
    top = s & (n[:, 2] > 0.4)
    m.seam(t, top, np.where(np.abs(y[top]) < 0.40, x[top] - 3.60, 9), "roof")
    m.seam(t, flank, np.where(z[flank] < 0.72, x[flank] - 3.48, 9))
    m.hatch(t, flank, x[flank], z[flank], (2.92, 3.12, 0.46, 0.76), 4, 0.03, seams="flap")
    s = t["cabin"]
    face = s & (n[:, 0] > 0.3)
    for c in (-0.125, 0.0, 0.125):
        m.hole(t, face, y[face], x[face], (c - 0.052, c + 0.052, 3.285, 3.425), "glass", 0.02, 0.012, -8)
    side = s & (np.abs(n[:, 1]) > 0.5)
    m.hole(t, side, x[side], z[side], (2.98, 3.20, 0.915, 0.958), "glass", 0.01, 0.015, -8)
    s = t["chin"]
    face = s & (n[:, 0] > 0.3)
    m.darken(t, s, 3)
    groove = np.min([np.abs(z[face] - c) for c in (0.235, 0.275)], axis=0)
    m.seam(t, face, np.where(np.abs(y[face]) < 0.30, groove, 9))
    s = t["slot"]
    m.coat(t, s, "gap", 2)
    face = s & (n[:, 0] > 0.5)
    pane = step(0.06, 0.12, np.abs((y[face] / 0.135) % 1 - 0.5) - 0.0)
    t.col[face] = m.mix(t.col[face], m.P["glass"], pane)
    t.rough[face] = np.where(pane > 0.5, 0.15, 0.9)


def paint_back(t, q, n):
    import materials as m
    from paint_lib import step

    x, y, z = q.T
    s = t["deck"]
    m.coat(t, s, "gdi_dark", 1)
    top = s & (n[:, 2] > 0.7)
    u, v = x[top], y[top]
    m.plates(t, top, u, v, [(-9, -1.40, -9, 9, "gdi_dark", 3), (-1.40, -0.40, -9, 9, "gdi_dark", 4), (-0.40, 0.44, -9, -0.36, "gdi_light", -1), (-0.40, 0.44, 0.36, 9, "gdi_light", -3), (-0.40, 0.44, -0.36, 0.36, "gdi_main", -2), (0.44, 9, -9, 9, "gdi_dark", 5)], "roof")
    # The steel hatch in the middle, with a worn warning stripe before it.
    d = m.box(u, v, -0.30, 0.27, -0.28, 0.28, 0.05)
    lid = one_of(top, d > 0)
    m.coat(t, lid, "machinery", -2, 3)
    m.retint(t, lid, strong=0.2)
    m.seam(t, top, d, "roof")
    m.seam(t, lid, np.where(m.box(x[lid], y[lid], -0.30, 0.27, -0.28, 0.28, 0.05) > 0.02, y[lid] + 0.02, 9), "roof")
    m.stripes(t, top, u - v, step(0.0, 0.008, m.box(u, v, 0.315, 0.385, -0.30, 0.30)), 0.16, 0.45)
    s = t["trench"]
    m.coat(t, s, "gap", 3)
    level = s & (n[:, 2] > 0.7)
    m.darken(t, level, -11 * step(0.0, 0.08, np.abs((y[level] / 0.17) % 1 - 0.5) - 0.22))
    s = t["plate"]
    m.coat(t, s, "gdi_main", 5, 4)
    top = s & (n[:, 2] > 0.7)
    m.plates(t, top, x[top], y[top], [(-9, 9, -9, 0.30, "gdi_main", 5), (-9, -1.08, 0.30, 9, "gdi_main", 2), (-1.08, 9, 0.30, 9, "gdi_light", -4)], "roof")
    s = t["bar"]
    m.coat(t, s, "gdi_main", 1, 6)
    top = s & (n[:, 2] > 0.7) & (x > -1)
    m.plates(t, top, y[top], x[top], [(-9, -0.42, -9, 9, "gdi_light"), (-0.42, 0.50, -9, 9, "gdi_main"), (0.50, 9, -9, 9, "gdi_light", -3)], "roof")
    ramp = s & (x < -1)
    m.coat(t, ramp, "gdi_dark", -2)


def paint_tower(t, q, n):
    import materials as m
    from paint_lib import mix as blend
    from paint_lib import step

    x, y, z = q.T
    s = t["tower"]
    m.coat(t, s, "gdi_main", 1, 8)
    side = s & (np.abs(n[:, 1]) > 0.7)
    m.plates(t, side, x[side], z[side], [(-9, -2.62, -9, 1.12, "gdi_dark", 4), (-9, 9, 1.12, 9, "gdi_main", 3), (-2.62, 9, -9, 1.12, "gdi_main", -3)])
    # Dark belt round the head, with the side windows in it.
    d = m.box(x[side], z[side], -3.36, -2.80, 1.205, 1.300, 0.02)
    m.hole(t, side, x[side], z[side], (-3.36, -2.80, 1.205, 1.300), "gap", 0.02, 0.025, -7)
    pane = step(0.0, 0.006, d - 0.012) * step(0.03, 0.09, np.abs((x[side] / 0.115) % 1 - 0.5))
    t.col[side] = blend(t.col[side], m.P["glass"], pane)
    t.rough[side] = np.where(pane > 0.5, 0.15, t.rough[side])
    face = s & (n[:, 0] > 0.55)
    m.coat(t, face, "gdi_light", 5, 9)
    for c in (-0.38, -0.228, -0.076, 0.076, 0.228, 0.38):
        m.hole(t, face, y[face], z[face], (c - 0.061, c + 0.061, 1.265, 1.353), "glass", 0.0, 0.012, -9)
    slope = s & (n[:, 0] > 0.1) & (n[:, 0] < 0.55) & (z < 1.25)
    m.plates(t, slope, y[slope], x[slope], [(-9, 0.18, -9, 9, "gdi_main", 2), (0.18, 9, -9, 9, "gdi_main", -4)], "roof")
    m.vent(t, slope, y[slope], x[slope], (0.27, 0.45, -2.56, -2.26), 0.045, 0.038)
    roof = s & (n[:, 2] > 0.8) & (z > 1.3)
    m.plates(t, roof, x[roof], y[roof], [(-9, -3.12, -9, 9, "gdi_main", -1), (-3.12, 9, -9, 9, "gdi_main", 4)], "roof")
    m.coat(t, t["post"], "machinery")
    m.coat(t, t["arm"], "gdi_main", 3, 12)
    s = t["blade"]
    m.coat(t, s, "machinery", -4)
    m.retint(t, s, to=(75, 9), w=0.7)
    p = q[s] - np.array(SENSOR)
    span = np.abs(p @ SCAN_AXIS)
    ribs = step(0.29, 0.45, np.abs(((span - 0.40) / 0.16) % 1 - 0.5)) * (n[s, 2] > 0.75)
    m.darken(t, s, -14 * ribs)
    t.h[s] += 0.011 * ribs
    m.coat(t, t["drum aerial"], "steel_dark", -8)


def neck_flank(t, q, n):
    """The long side: name, ladder, louvre panel, the row of leaning windows, as on Westwood's film stills."""
    import materials as m
    from paint_lib import step

    x, y, z = q.T
    s = t["neck"]
    m.coat(t, s, "gdi_main", 1, 11)
    top = s & (n[:, 2] > 0.7)
    m.plates(t, top, x[top], y[top], [(-9, 1.18, -9, 9, "gdi_main", -1), (1.18, 2.18, -9, 0.14, "gdi_light", -4), (1.18, 2.18, 0.14, 9, "gdi_main", -2), (2.18, 9, -9, 9, "gdi_main", 2)], "roof")
    m.hatch(t, top, x[top], y[top], (2.28, 2.52, -0.16, 0.16), 4, 0.05)
    s = s & (np.abs(n[:, 1]) > 0.7)
    u, v = x[s], z[s]
    m.plates(t, s, u, v, [(-9, 1.12, -9, 9, "gdi_main", -4), (1.12, 9, -9, 9, "gdi_main", 2)])
    m.seam(t, s, np.where((y[s] < 0) | (v < 0.69), u - NAME_MIDDLE - np.sign(y[s]) * NAME_GAP, 9))  # between "3A" and "KODIAK", as in the stills
    for c in (1.57, 1.93, 2.29):
        # Trapezoidal ports widen towards the roof.
        port = (u - c) / np.clip(0.42 + 0.58 * (v - 0.715) / 0.11, 0.42, 1.0)
        m.hole(t, s, port, v, (-0.105, 0.105, 0.715, 0.825), "glass", 0.0, 0.016, -8)
    m.vent(t, s, u, v, (0.90, 1.05, 0.52, 0.80), 0.036, 0.032)
    d = m.box(u, v, 1.20, 1.30, 0.44, 0.88) * (v > 0.72)
    rung = step(0.0, 0.05, np.abs((v / 0.070) % 1 - 0.5) - 0.24)
    m.darken(t, s, 26 * rung * step(0.0, 0.006, d))


def lettering(t, q, n):
    """Name on the flanks, after the wear: large, a little rubbed."""
    import materials as m
    from paint_lib import mix as blend
    from paint_lib import noise, stamp, step, text_mask

    x, y, z = q.T
    s = t["neck"] & (np.abs(n[:, 1]) > 0.7)
    text = stamp(text_mask("3A | KODIAK"), 0.5 - np.sign(y[s]) * (x[s] - NAME_MIDDLE) / 0.88, 0.5 + (z[s] - 0.565) / 0.165)
    text = text * (np.abs(x[s] - NAME_MIDDLE - np.sign(y[s]) * NAME_GAP) > 0.032)  # the seam stands where the line of the name is
    t.col[s] = blend(t.col[s], m.P["steel_dark"], 0.88 * text * step(0.27, 0.40, noise(t.p[s], 14, 4, 202)))


def paint_steel(t, q, n):
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, rgb, step

    m.coat(t, t["steel"], "steel_dark", -8)
    s = t["dome"]
    m.coat(t, s, "steel", -8)
    g.bare_steel(t, s, 311, streak=0.4, dark=0.5)
    m.coat(t, t["ring"], "machinery", 6)
    m.rubbed(t, t["ring"])
    m.coat(t, t["leg"], "machinery", 2)
    m.coat(t, t["vane"], "steel", 2)
    m.coat(t, t["vane"] & (n[:, 0] > 0.8), "steel", 26)
    s = t["skid"]
    m.coat(t, s, "steel_dark", -14)
    m.rubbed(t, s)
    m.smudge(t, t["skid leg"], "mud", 0.55 * step(0.45, 0.62, noise(t.p[t["skid leg"]], 7, 4, 312)))
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(190, 196, 214), rgb(52, 56, 76), 0.25


GLASSES = {"white": (250, 250, 246), "amber": (255, 168, 0), "red": (255, 20, 6)}


def paint_lens(t):
    from paint_lib import rgb

    for name, colour in GLASSES.items():
        s = t[name]
        t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(*colour) * 0.6, rgb(*colour), 0.4, 0


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, step

    if variant.startswith(("bow", "landing")):
        return paint_lens(t)
    q = t.p - np.array((0, AXIS, 0), np.float32)
    n = t.n
    x, y, z = q.T
    paint_pods(t, q, n)
    paint_back(t, q, n)
    paint_tower(t, q, n)
    neck_flank(t, q, n)
    paint_team(t, q, n)
    paint_steel(t, q, n)
    ochre, team = t["pod deck plate bar tower neck arm scrap"], t["front bow cabin chin"]
    slant = (np.sort(np.abs(n), 1)[:, 1] > 0.35) & t["bow deck neck"]  # bevels: painted like the top, worn in a few short places
    slant &= noise(t.p, 1.9, 2, 336) < 0.62
    g.hull_light(t, ochre, 0.5)
    g.hull_light(t, team, 0.5, 321)
    g.hull_wear(t, ochre & ~slant, 322, step(0.5, 0.2, z[ochre & ~slant]).astype(np.float32), 0.8)
    g.hull_wear(t, team & ~slant, 323, step(0.5, 0.2, z[team & ~slant]).astype(np.float32), 0.4)
    wall = t["pod neck"] & (np.abs(n[:, 1]) > 0.7)
    g.rain_runs(t, wall, 0.86 - z[wall], 0.30, 324, 0.34)
    p = t.p[ochre]  # broad sunburnt and dull fields
    m.darken(t, ochre, 6 * step(0.50, 0.66, noise(p, (1.3, 2.4, 2.4), 5, 325)) - 4 * step(0.55, 0.68, noise(p, (1.9, 2.8, 2.8), 4, 326)))
    m.weathered(t, team, 0.05)
    m.flakes(t, ochre & ~slant, "used", size=0.7)
    some = team & ~slant & (noise(t.p, 1.7, 3, 327) > 0.56)
    m.flakes(t, some, k=0.4, size=0.5)
    m.chips(t, ochre & ~slant & (noise(t.p, 1.5, 3, 329) > 0.50) | some, size=0.55)
    g.nicks(t, ochre & ~slant | some, 328)
    lettering(t, q, n)
    m.foot(t, wall, 0.10, 0.30, k=0.45)
    m.grime(t, ochre, 0.5)
    m.contact(t, ~t["lamp"], 0.35)
    m.finish(t, ~t["lamp torn core intake"], 0.7)
    # What the sprite has part by part: bright flanks, the brightest place below the windows of the tower.
    flank = np.abs(n[:, 1]) > 0.7
    face = t["tower"] & (n[:, 0] > 0.55)
    for sel, by in ((t["pod"] & flank, 15), (t["pod"] & ~flank, 7), (t["neck"] & flank, 18), (t["neck"] & ~flank, 12.5), (t["deck"], 6), (t["deck"] & (x > -0.42), 8), (t["pod"] & flank & (x < -2.0), 3), (t["arm"], 6), (slant, -7), (t["scrap"], 8), (t["bar plate"] & (x > -1.5), 3), (t["tower"] & ~face, 2), (face, 32), (t["front"] & flank, 8), (t["bow"] & flank, 4), (t["trench"], -8)):
        w = step(0.10, 0.22, t.col[sel].max(1))
        m.darken(t, sel, -by * w)
    m.retint(t, ochre, turn=-0.5, strong=1.06)
    t.metal[:] = np.minimum(t.metal, 0.3)
    g.black_openings(t, t["slot intake trench"])
    dome = t["dome"] & (x < 0)
    t.metal[dome] = 0.82
    t.rough[dome] = np.clip(t.rough[dome], 0.30, 0.40)
    if variant == "damaged":
        paint_damage(t, q, n)


def paint_damage(t, q, n):
    import materials as m
    from paint_lib import fractures, noise, step
    from scipy.spatial import cKDTree

    x, y, z = q.T
    s = t["torn"]
    m.coat(t, s, "machinery", 1)
    m.smudge(t, s, "gdi_brown", 0.55 * step(0.50, 0.64, noise(t.p[s], 7, 4, 331)))
    m.retint(t, s, to=(78, 7), w=0.7)
    t.rough[s], t.metal[s] = 0.85, 0
    s = t["beam"]
    m.coat(t, s, "steel_dark", -14)
    m.smudge(t, s, "gdi_brown", 0.7 * step(0.45, 0.60, noise(t.p[s], 9, 4, 335)))
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    s = t["scrap"]
    t.ao[s] = np.maximum(t.ao[s], 0.84)
    m.darken(t, s, -8)
    m.smudge(t, s, "soot", 0.5 * step(0.56, 0.70, noise(t.p[s], 4, 4, 338)))
    s = t["core"]
    m.coat(t, s, "gap", -5)
    m.smudge(t, s, "gdi_brown", 0.35 * step(0.58, 0.68, noise(t.p[s], 8, 4, 332)))
    t.ao[s] = np.minimum(t.ao[s], 0.6)
    s = t["pod front plate deck bar neck tower trench"]
    wound = t["torn"] & (z > 0.2)
    d = np.minimum(cKDTree(t.p[wound][::3]).query(t.p[s], distance_upper_bound=0.9, workers=8)[0], 9)
    m.wounds(t, s, 1.30 * d + 0.08 + 0.14 * step(0.40, 0.60, noise(t.p[s], 2.6, 3, 337)))
    mask = np.zeros(len(z), np.float32)
    mask[s] = fractures(t.p[s] * 0.62) * step(0.34, 0.18, d + 0.7 * (noise(t.p[s], 1.8, 3, 333) - 0.5)) * step(0.44, 0.52, noise(t.p[s], 5.5, 3, 334))
    m.cracks(t, slice(None), mask)
    s = t["lamp"] & (y < 0)
    t.glow[s] = 0
    m.darken(t, s, 35)
