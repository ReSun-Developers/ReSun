"""Helpers that several asset files share: solids and plates (solid, prune, strip, bevelled, holed, ragged), a pose for buildups
(unroll), and, for the models that are not repainted by TEXTURING.md yet, the older paint (coat, groove, sandy) and the older
running gear (ring, pod, guard, outline, paint_tracks)."""
import contextlib
import math

from buildup_poses import mix, ramp


@contextlib.contextmanager
def solid(b):
    """Turns the faces built inside outwards; for closed bodies whose winding would be a nuisance to work out."""
    import bmesh

    count = len(b.bm.faces)
    yield
    b.bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[count:])


def prune(b, keep=(), spare=None, turns=12, ups=(10, 32, 60)):
    """Removes the faces that cannot be seen from any side above the ground. keep: parts or bones to leave alone;
    spare(bone, part, normal): True for single faces to leave alone. turns, ups: the directions to look from; units
    turn, so narrow gaps need more of them."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    bm = b.bm
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    names = {i: n for n, i in b.ids.items()}
    ways = [Vector((0, 0, 1))]
    for up in ups:
        for i in range(turns):
            a, e = math.tau * (i + 0.5) / turns, math.radians(up)
            ways.append(Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))))
    spots = {}
    for tri in bm.calc_loop_triangles():
        p, q, r = (loop.vert.co for loop in tri)
        size = max((p - q).length, (q - r).length, (r - p).length)
        n = min(10, max(2, int(size / 0.12)))
        spots.setdefault(tri[0].face, []).extend(
            p * ((i + 0.2) / (n + 0.4)) + q * ((j + 0.2) / (n + 0.4)) + r * (1 - (i + j + 0.4) / (n + 0.4)) for i in range(n + 1) for j in range(n + 1 - i))
    gone = []
    for f, points in spots.items():
        if names[f[b.part]] in keep or (b.bones and b.bones[f[b._bone]] in keep):
            continue
        if spare and spare(b.bones[f[b._bone]], names[f[b.part]], f.normal):
            continue
        views = [w for w in ways if w.dot(f.normal) > 0.02]
        if not any(tree.ray_cast(p + f.normal * 0.002, w)[0] is None for p in points for w in views):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")


def strip(b, line, y0, y1, out, inn, part):
    """Bar bent along a line of (x, z): from y0 to y1, `out` above the line and `inn` below it."""
    rings = []
    for i, (x, z) in enumerate(line):
        a, c = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        d = math.hypot(c[0] - a[0], c[1] - a[1])
        nx, nz = -(c[1] - a[1]) / d, (c[0] - a[0]) / d
        rings.append([(x + nx * h, y, z + nz * h) for h, y in ((-inn, y0), (-inn, y1), (out, y1), (out, y0))])
    with solid(b):
        b.loft(rings, part)


def bevelled(b, outline, axis, lo, hi, part, cut=0.03, inset=0.03):
    """Plate like Builder.slab with chamfered rims on both faces; the outline must be convex."""
    n = len(outline)

    def smaller(by):
        lines = []
        for i in range(n):
            (ax, ay), (bx, by_) = outline[i], outline[(i + 1) % n]
            d = math.hypot(bx - ax, by_ - ay)
            nx, ny = -(by_ - ay) / d, (bx - ax) / d
            lines.append((nx, ny, nx * ax + ny * ay + by))
        pts = []
        for i in range(n):
            (a, c, e), (f, g, h) = lines[i - 1], lines[i]
            det = a * g - c * f
            pts.append(((e * g - c * h) / det, (a * h - e * f) / det))
        return pts

    put = {"x": lambda u, v, w: (w, u, v), "y": lambda u, v, w: (u, w, v), "z": lambda u, v, w: (u, v, w)}[axis]
    small = smaller(inset)
    with solid(b):
        b.loft([[put(u, v, w) for u, v in pts] for pts, w in ((small, lo), (outline, lo + cut), (outline, hi - cut), (small, hi))], part)


def holed(b, frame, outer, hole, part, thick, deep=None):
    """Flat plate with a ragged hole. frame(u, v, w) gives the place, w is the height over the plate; outer and hole are
    outlines of (u, v). The break is as deep as the plate is thick; deep adds a pit with a closed bottom below it."""
    import bmesh

    def fill(w, faces_up):
        loops = [[b.bm.verts.new(frame(u, v, w)) for u, v in line] for line in (outer, hole)]
        edges = [b.bm.edges.new((ring[i], ring[(i + 1) % len(ring)])) for ring in loops for i in range(len(ring))]
        faces = [g for g in bmesh.ops.triangle_fill(b.bm, use_beauty=True, edges=edges)["geom"] if isinstance(g, bmesh.types.BMFace)]
        up = [frame(0, 0, 1)[i] - frame(0, 0, 0)[i] for i in range(3)]
        for f in faces:
            f.normal_update()
            if (sum(f.normal[i] * up[i] for i in range(3)) > 0) != faces_up:
                f.normal_flip()
            f[b.part] = b.ids[part if faces_up else "inner"]
            if b.bone is not None:
                f[b._bone] = b.bones.index(b.bone)
            f.smooth = True
        for ring in loops:
            for i in range(len(ring)):
                b._seam(ring[i], ring[(i + 1) % len(ring)])
        return loops[1]

    top = fill(0, True)
    mid = [sum(u for u, _ in hole) / len(hole), sum(v for _, v in hole) / len(hole)]
    low = fill(-thick, False) if deep is None else [b.bm.verts.new(frame(mix(u, mid[0], -0.12), mix(v, mid[1], -0.12), -deep)) for u, v in hole]
    n = len(hole)
    area = sum(hole[i][0] * hole[(i + 1) % n][1] - hole[(i + 1) % n][0] * hole[i][1] for i in range(n))
    for i in range(n):
        j = (i + 1) % n
        quad = (top[i], top[j], low[j], low[i])
        b.face(quad if area > 0 else quad[::-1], "torn")
    if deep is not None:
        b.face(low if area > 0 else low[::-1], "torn")


def ragged(u0, u1, v0, v1, seed=3, teeth=3, bite=0.35):
    """Outline of a hole inside a rectangle, counter-clockwise."""
    import random

    r = random.Random(seed)
    out, w, h = [], u1 - u0, v1 - v0
    for (ax, ay), (bx, by) in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
        for i in range(teeth):
            s = (i + 0.5 * r.random()) / teeth
            inward = (r.random() * bite if i % 2 else r.random() * 0.08) * min(w, h)
            d = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / d, (bx - ax) / d
            out.append((mix(ax, bx, s) + nx * inward, mix(ay, by, s) + ny * inward))
    return out


def unroll(start, end, axis, small=0.03, lift=0.0):
    """Grows along one axis out of the pivot."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(small, 1, ramp(f, start, end, "smooth"))
        return (0, 0, -lift * (1 - ramp(f, start, end))), 0, tuple(s if i == axis else 1 for i in range(3))

    return pose


def coat(t, sel, shade):
    """The owner's colour on big plates: calm, a few chips on the edges only."""
    from paint_lib import mix, noise, step, team_paint

    team_paint(t, sel, shade, 0.70)
    p = t.p[sel]
    run = noise(p, (7, 7, 0.9), 4, 61)
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.62, 0.22 * step(0.54, 0.80, run))


def groove(t, sel, mask, amount=0.6, depth=0.005):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def sandy(t, sel, colour, dirt=1.0, seed=0):
    """GDI's worn paint, one tone per plate: soft clouds, runs from above, grime in the corners, pale chipped edges."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    if not sel.any():
        return
    p, colour = t.p[sel], rgb(*colour)
    wall = 1 - np.abs(t.n[sel, 2]) ** 2
    big, mid, fine = noise(p, 1.9, 4, 21 + seed), noise(p, 9, 3, 22), noise(p, 38, 3, 23)
    c = colour * (0.82 + 0.34 * big + 0.12 * (fine - 0.5))[:, None]
    run = noise(p, (13, 13, 1.7), 4, 24)
    c = mix(c, colour * np.array((0.54, 0.50, 0.44), np.float32), 0.42 * dirt * (0.35 + 0.65 * wall) * step(0.53, 0.75, run))
    smear = noise(p, (5, 5, 9), 4, 25)
    c = mix(c, rgb(84, 70, 46), 0.26 * dirt * step(0.585, 0.70, smear))
    c = mix(c, c * 0.30, 0.80 * step(0.62, 0.15, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.45 + 0.04, 1), 0.60 * edge * step(0.36, 0.60, mid))
    chip = step(0.76, 0.82, fine * 0.55 + 0.45 * edge) * step(0.42, 0.56, mid)
    c = mix(c, rgb(88, 82, 72), 0.8 * chip)
    t.col[sel] = c
    t.rough[sel] = 0.72 + 0.2 * (big - 0.5)
    t.metal[sel] = 0.4 * chip
    t.h[sel] += 0.0010 * mid - 0.0012 * chip



def ring(y, pts):
    """Outline for a loft towards +Y from (x, z) points that run counter-clockwise seen from behind (x right, z up)."""
    return [(x, y, z) for x, z in pts[::-1]]


def track_outline(y0, y1, h, inset=0.0):
    """Track seen from the side, (y, z): flat below, both ends rising."""
    i = inset
    return [(y0 + 0.20 + i * 0.4, i), (y1 - 0.20 - i * 0.4, i), (y1 - 0.055 - i, h * 0.42), (y1 - i, h * 0.72), (y1 - 0.04 - i, h - i),
            (y0 + 0.04 + i, h - i), (y0 + i, h * 0.72), (y0 + 0.055 + i, h * 0.42)]


def pod(b, xs, ys, h, r, wheels, bone_of, track="track", well="well"):
    """Track with a recessed side and turning road wheels, on the right side; the guard is not included."""
    (x0, x1), (y0, y1) = xs, ys
    outer, inner = track_outline(y0, y1, h), track_outline(y0, y1, h, 0.030)
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(outer, x0), put(outer, x1), put(inner, x1), put(inner, x1 - 0.055)], [track, track, well], top=well)
    ends = (y0 + 0.215, y1 - 0.215)
    for i in range(wheels):
        y = ends[0] + (ends[1] - ends[0]) * i / (wheels - 1)
        b.bone = bone_of(i)
        with b.at(loc=(x1 - 0.055, y, r + 0.030), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(r, 0.0, "wheel"), (r, 0.042, "wheel"), (r * 0.45, 0.034, "wheel"), (0, 0.055, "wheel")], 9)


def guard(b, xs, ys, part):
    """Broad plate over a track: sloping ends and outer side, a second plate on top, a skirt."""
    (x0, x1), (y0, y1) = xs, ys
    x1 += 0.022
    b.loft([[(x0, y0 - 0.015, 0.205), (x1, y0 - 0.015, 0.205), (x1, y1 + 0.02, 0.205), (x0, y1 + 0.02, 0.205)],
            [(x0, y0 - 0.015, 0.262), (x1, y0 - 0.015, 0.262), (x1, y1 + 0.02, 0.248), (x0, y1 + 0.02, 0.248)],
            [(x0, y0 + 0.060, 0.335), (x1 - 0.085, y0 + 0.060, 0.335), (x1 - 0.085, y1 - 0.130, 0.335), (x0, y1 - 0.130, 0.335)]], part)
    b.prism([(x0 + 0.030, y0 + 0.13, 0.334), (x1 - 0.115, y0 + 0.13, 0.334), (x1 - 0.115, y1 - 0.21, 0.334), (x0 + 0.030, y1 - 0.21, 0.334)],
            [(x0 + 0.045, y0 + 0.145, 0.356), (x1 - 0.130, y0 + 0.145, 0.356), (x1 - 0.130, y1 - 0.225, 0.356), (x0 + 0.045, y1 - 0.225, 0.356)], part)


def outline(u, v, cu, cv, hu, hv, r, width):
    """Closed line with round corners around (cu, cv)."""
    import numpy as np
    from paint_lib import step

    d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
    return step(width, width * 0.4, np.abs(d))


def paint_tracks(t, height, axles, radius):
    """Links on the tracks, dark recesses, road wheels. axles: their places along Y."""
    from paint_lib import line, metal, mix, noise, rgb, step

    import numpy as np

    p, n = t.p, t.n
    s = t["track"]
    metal(t, s, rgb(64, 62, 60), 1.6, 0.6, 0.45)
    q = p[s]
    # Distance along the band, good enough on the flat parts and the ends.
    steep = np.abs(n[s, 1]) > 0.6
    along = np.where(steep, q[:, 2], q[:, 1])
    side = np.abs(n[s, 0]) > 0.7
    gap = line(along, 0.052, 0.014) * ~side
    edge = line(np.where(np.abs(q[:, 2] - height / 2) < height * 0.36, q[:, 2], q[:, 1]), 0.052, 0.016) * side
    t.col[s] *= 1 - 0.75 * np.maximum(gap, edge)[:, None]
    t.h[s] -= 0.008 * np.maximum(gap, edge)
    t.col[s] = mix(t.col[s], rgb(112, 86, 60), 0.45 * step(0.46, 0.70, noise(q, 9, 4, 53)))
    s = t["well"]
    metal(t, s, rgb(44, 42, 40), 0.5, 0.8, 0.2)
    s = t["wheel"]
    metal(t, s, rgb(132, 118, 92), 1.0, 0.55, 0.45)
    axles = np.array(axles)
    y = p[s, 1]
    v = y - axles[np.argmin(np.abs(y[:, None] - axles[None]), axis=1)]
    w = p[s, 2] - radius - 0.030
    a, r = np.degrees(np.arctan2(w, v)), np.hypot(v, w) / radius
    hole = step(0.30, 0.22, np.hypot((r - 0.64) * 1.4, ((a % 120) - 60) * np.radians(1) * r * 0.75))
    dark = np.maximum(hole, 0.8 * step(0.90, 0.95, r))
    t.col[s] *= 1 - 0.75 * dark[:, None]
    t.h[s] -= 0.004 * hole


def bitten(b, place, line, deep, part="torn"):
    """Thickness of a plate along a broken edge that runs through its outline (holed() is for a hole inside a plate). line: the points of
    the edge, in the order of the outline, which runs counter-clockwise seen from outside; place(point, w): their place, w below the plate."""
    for p, q in zip(line, line[1:]):
        quad = [b.bm.verts.new(place(*a)) for a in ((p, 0), (p, deep), (q, deep), (q, 0))]
        b.face(quad, part)
        b._seam(quad[0], quad[3])


# --- Models on a mount of the GDI Upgrade Center (UpgradeVisual.gd draws everything that moves in one clip "idle") ---
FOOT = 0.545  # radius of what stands inside the rim of the mount
STEP = 4 / 15  # seconds per picture: 900 / Rate(220) = 4 ticks of 1/15 s


class Hidden(dict):
    """LOOPS of a model that has no moving parts of its own: the pipeline finds the bones of the damaged body, but install.py,
    which makes one clip of every entry, sees nothing."""

    def items(self):
        return ()


def pictures(t, values, ease=0.35):
    """Value at t (0 to 1) of a row with one value per picture of the sprite: holds it, then changes quickly to the next."""
    f = (t % 1.0) * len(values)
    i = int(f)
    s = max(0.0, (f - i - 1 + ease) / ease)
    s = s * s * (3 - 2 * s)
    return values[i] + (values[(i + 1) % len(values)] - values[i]) * s


def smooth(t, values):
    """The same for a movement: glides through the pictures."""
    f = (t % 1.0) * len(values)
    i = int(f)
    a, b_, c, d = (values[(i + k) % len(values)] for k in (-1, 0, 1, 2))
    s = f - i
    if b_ == c:
        return b_
    m0, m1 = (0 if a == b_ else (c - a) / 2), (0 if c == d else (d - b_) / 2)
    return (2 * s**3 - 3 * s**2 + 1) * b_ + (s**3 - 2 * s**2 + s) * m0 + (-2 * s**3 + 3 * s**2) * c + (s**3 - s**2) * m1


def turntable(b, layers, segs=20):
    """Stack of round plates: (radius, z, part) from the lid up; the last one closes the top."""
    r, z, part = layers[-1]
    b.lathe((0, 0, 0), layers + [(0, z, part)], segs, back=135 + 180 / segs)


def ball(b, centre, r, low, high, bands, segs, part):
    """Part of a sphere between two angles (degrees above its middle)."""
    line = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), part) for a in (low + (high - low) * i / bands for i in range(bands + 1))]
    b.lathe(centre, line, segs, back=135 + 180 / segs)


def burst(b, first, inside, middle, depth=0.045, rough=0.03, seed=3, part="torn"):
    """Blows a hole into the faces made since number `first`: drops those whose middle is inside(), makes the edge ragged and
    gives it a thickness towards `middle`."""
    import random

    import bmesh
    from mathutils import Vector

    rng, bm, middle = random.Random(seed), b.bm, Vector(middle)
    bm.faces.ensure_lookup_table()
    near = [f for f in bm.faces[first:] if len(f.verts) > 3 and any(inside(v.co) for v in f.verts)]
    cut = bmesh.ops.triangulate(bm, faces=near)["faces"]
    bm.faces.ensure_lookup_table()
    shell = set(bm.faces[first:]) | set(cut)
    gone = [f for f in shell if inside(f.calc_center_median())]
    edges = {e for f in gone for e in f.edges}
    keep = [e for e in edges if any(f not in gone for f in e.link_faces)]
    bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY")
    hollow = sum((v.co for e in keep for v in e.verts), Vector()) / max(1, 2 * len(keep))
    verts = {v for e in keep for v in e.verts}
    for v in verts:
        reach = (v.co - middle).length
        v.co += (hollow - v.co).normalized() * rng.uniform(-0.4, 1.0) * rough
        v.co = middle + (v.co - middle).normalized() * reach
    deep = {v: bm.verts.new(v.co + (middle - v.co).normalized() * depth) for v in verts}
    for e in keep:
        f = e.link_faces[0]
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, deep[p], deep[q]), part)
        b._seam(p, q)
    bm.verts.ensure_lookup_table()


def chunks(b, places):
    """Rubble: (x, y, z of the floor, size, turn, part)."""
    for x, y, z, s, yaw, part in places:
        b.box((x, y, z + s * 0.28), (s, s * 0.75, s * 0.6), part, yaw=yaw, taper=s * 0.17)
