"""Which piece of a wall shows with which neighbours. The four sides are bits: 1 = +Y, 2 = +X, 4 = -Y, 8 = -X."""
import contextlib
import math

N, E, S, W = 1, 2, 4, 8
SIDES = ((0, N), (-90, E), (180, S), (90, W))  # how far a piece made for +Y is turned for each side


def masks(test):
    """The set of neighbour combinations that pass, as one number."""
    return sum(1 << m for m in range(16) if test(m))


def opposite(side):
    return side << 2 & 15 or side >> 2


def straight(m):
    return m in (N | S, E | W)


ARM = [(a, masks(lambda m, s=s: m & s)) for a, s in SIDES]
# The open end of a run, and both ends of a single wall.
END = [(a, masks(lambda m, s=s: m == opposite(s) or (m == 0 and s in (N, S)))) for a, s in SIDES]
# Made for the outer corner between -X and -Y, with neighbours at +Y and +X.
CORNER = [(a, masks(lambda m, c=c: m == c)) for a, c in ((0, N | E), (-90, E | S), (180, S | W), (90, W | N))]
HUB = [(0, masks(lambda m: m not in (0, N, E, S, W, N | S, E | W)))]
CROSS = [(0, masks(lambda m: m == 15))]
# Stands across a run: made for one along Y.
ACROSS = [(0, masks(lambda m: m in (0, N, S, N | S, N | S | E, N | S | W))), (90, masks(lambda m: m in (E, W, E | W, E | W | N, E | W | S)))]
DIAGONAL = [(0, masks(lambda m: m in (N | E, S | W))), (90, masks(lambda m: m in (E | S, W | N)))]


def crumble(b, start, height, amount, seed):
    """Damage: everything built since vertex number `start` and above `height` gets a ragged top."""
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[start:]:
        k = max(0.0, v.co.z - height)
        if k:
            r = [math.sin(seed + v.co.x * 37.1 + v.co.y * 61.7 + v.co.z * 23.3 + i * 2.1) for i in range(3)]
            v.co.x += 0.10 * amount * r[0]
            v.co.y += 0.10 * amount * r[1] * (abs(v.co.y) < 0.95)
            v.co.z -= min(k, amount * (0.45 + 0.45 * r[2]) * k)


# --- One mesh for each shape: a wall cell then shows a single object, and no two pieces cross in it.


def turned(m, quarters):
    """The neighbours m, turned clockwise (from +Y towards +X) by quarters of a circle."""
    return (m << quarters | m >> (4 - quarters)) & 15


def _copies(m):
    out = {}
    for k in range(4):
        out.setdefault(turned(m, k), (-90 * k, 1 << turned(m, k)))
    return list(out.values())


# Shape -> its neighbours as it is built. A wall without neighbours is built along Y and stands along X, as in the original.
SHAPES = {"single": 0, "end": N, "straight": N | S, "corner": N | E, "tee": N | E | S, "cross": 15}
STUMPS = {"stump_a": [(0, masks(lambda m: m & N)), (180, masks(lambda m: m & S))],
          "stump_b": [(-90, masks(lambda m: m & E)), (90, masks(lambda m: m & W))], "crumbs": [(0, 0xFFFF)]}
PITCH = 3.0


def shape_pieces():
    """PIECES for make.py: the six shapes, and the pieces of the ruined wall."""
    out = {name: ((i - 2.5) * PITCH, [(90, 1)] if m == 0 else _copies(m)) for i, (name, m) in enumerate(SHAPES.items())}
    out.update({name: ((i - 1) * PITCH, copies) for i, (name, copies) in enumerate(STUMPS.items())})
    return out


def local(p, count):
    """Texel positions as seen from the middle of the piece they belong to; count: pieces that lie side by side."""
    import numpy as np

    q = p.copy()
    at = np.clip(np.round(p[:, 0] / PITCH + (count - 1) / 2), 0, count - 1)
    q[:, 0] -= (at - (count - 1) / 2) * PITCH
    return q, at


def solid(b, points, part, torn=None, cuts=(), pose=None, sharp=42.0):
    """Convex body around the points. part: a name, or a function of a face's normal and middle that gives one. cuts: planes
    (point, normal); what lies on the side of the normal is broken off, the break is of part `torn`. pose: 4x4 matrix."""
    import bmesh
    from mathutils import Vector

    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=list({v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts[:], edges=bm.edges[:])
    flag = bm.faces.layers.int.new("torn")
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-4, plane_co=co, plane_no=no, clear_outer=True)
        rim = [e for e in bm.edges if e.is_boundary]
        if rim:
            for f in bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]:
                f[flag] = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.004)
    if len(bm.faces) < 4:
        bm.free()
        return
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    new = {v: b.bm.verts.new(pose @ v.co if pose else v.co) for v in bm.verts}
    for f in bm.faces:
        name = torn if f[flag] and torn else part if isinstance(part, str) else part(Vector(f.normal), f.calc_center_median())
        b.face([new[v] for v in f.verts], name)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
            b._seam(new[e.verts[0]], new[e.verts[1]])
    bm.free()


def shards(b, points, part, torn, seed, split="y", chops=2, bite=(0.62, 0.86), move=0.03, tilt=6.0, sink=0.03, keep=None):
    """The same body cracked in two across the axis `split` (None: in one piece), corners broken off, the parts out of line."""
    import random

    from mathutils import Euler, Matrix, Vector

    rng = random.Random(seed)
    pts = [Vector(p) for p in points]
    mid = sum(pts, Vector()) / len(pts)
    halves = [None]
    if split:
        no = Vector([rng.uniform(-0.45, 0.45) for _ in range(3)])
        no["xyz".index(split)] = 1.0
        no.normalize()
        halves = [(mid + no * 0.012, no), (mid - no * 0.012, -no)]
    for i, half in enumerate(halves):
        if keep is not None and i != keep:
            continue
        cuts = [half] if half else []
        for _ in range(chops):
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 1.0))).normalized()
            if half and d.dot(half[1]) > 0.2:
                d = (d - half[1] * 1.4 * d.dot(half[1])).normalized()
            cuts.append((mid + d * max((p - mid).dot(d) for p in pts) * rng.uniform(*bite), d))
        turn = Euler([math.radians(rng.uniform(-tilt, tilt)) for _ in range(3)]).to_matrix().to_4x4()
        away = -half[1] * rng.uniform(0.2, 1.0) * move if half else Vector()
        at = Matrix.Translation(mid + away - Vector((0, 0, rng.uniform(0, sink)))) @ turn @ Matrix.Translation(-mid)
        solid(b, points, part, torn, cuts, at)


def crumbs(b, spots, seed=1):
    """Broken stones on the ground: (x, y, size, part)."""
    import random

    from mathutils import Euler, Vector

    rng = random.Random(seed)
    for x, y, s, part in spots:
        points = [Vector((sx * s * rng.uniform(0.35, 0.6), sy * s * rng.uniform(0.3, 0.5), sz * s * rng.uniform(0.25, 0.45)))
                  for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        turn = Euler((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.3))).to_matrix().to_4x4()
        turn.translation = (x, y, s * 0.26)
        solid(b, points, part, pose=turn)


def plate(b, outline, half, part):
    """Upright plate along Y: outline in (y, z), counter-clockwise seen from +X. part as for solid()."""
    from mathutils import Vector

    n = len(outline)
    rows = [[b.bm.verts.new((s * half, y, z)) for y, z in outline] for s in (-1, 1)]
    name = (lambda normal, at: part) if isinstance(part, str) else part
    middle = Vector((0, 0, 0.5))
    b.face(rows[1], name(Vector((1, 0, 0)), middle))
    b.face(rows[0][::-1], name(Vector((-1, 0, 0)), middle))
    for i in range(n):
        j = (i + 1) % n
        (y0, z0), (y1, z1) = outline[i], outline[j]
        normal = Vector((0, z1 - z0, y0 - y1)).normalized()
        b.face((rows[1][i], rows[0][i], rows[0][j], rows[1][j]), name(normal, Vector((0, (y0 + y1) / 2, (z0 + z1) / 2))))
        for row in rows:
            b._seam(row[i], row[j])


@contextlib.contextmanager
def inside_cell(b, x):
    """Everything built inside goes to the place x, cut to the cell: broken parts that are out of line must not reach into
    the next one."""
    first = len(b.bm.verts)
    yield
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        v.co.x, v.co.y = (min(1.0, max(-1.0, c)) for c in (v.co.x, v.co.y))
        v.co.x += x
