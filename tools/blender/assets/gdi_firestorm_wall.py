"""Section of GDI's Firestorm Defense (GAFSDF), one cell: a low bed of emitter bars between two rails, held down by clamps; where
a run ends, turns or branches stands a round emitter on a plate. Flat enough to drive over. The Firestorm Generator switches it on.

After the original sprite: 16 pictures of the section at rest, 16 damaged (the emitter gone, bars left only at the joints with the
neighbours), and both again while the defence is on, which is then all pale blue light. The original has no standing wall of
light: now and then a blue column of 9 m shoots up from an emitter (FSIDLE). What it shows where something is destroyed (FSGRND,
FSAIR) are effects of their own and not part of this file.

Models:
- body, damaged:              the metal, in pieces named by neighbours like gdi_wall (one mesh for each shape, see walls.py);
- field, field_damaged:       the light of the active section, the same pieces, to be shown together with the body;
- burst:                     the column, with one clip "burst" of 20 ticks that plays once. Pass this root through WallConnections.show_pieces
                             with the same joined sides as the intact field. Its mesh mask allows only ends, tees and crosses.

Seams: whatever light there is on the border between two cells depends only on the distance from the middle of the run, and the
bars are spaced evenly on into the next cell."""
import math
import random
import sys

import walls
from walls import E, N, S, W

NAME = "gdi_firestorm_wall"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_firestorm_wall_art.tres"
SIZE = {"": 2048, "damaged": 1024, "field": 1024, "field_damaged": 512, "burst": 512}
VARIANTS = tuple(SIZE)
SEGMENTS = 7  # of the column
PARTS = ["plate", "ring", "well", "fin", "rail", "bed", "bar", "clamp", "torn", "scorch", "debris", "grid", "crown", "core", "halo", "sheen"] + [f"ribbon{i}" for i in range(SEGMENTS)]
BEVEL = 0.010
AO_IN_COLOUR = 0.0
DOUBLE = True
CONNECTS = ("GDI_FIRESTORM_WALL",)
PIECES = {k: v for k, v in walls.shape_pieces().items() if k in walls.SHAPES}

HUB = 0.70  # half the plate of an emitter
RING, INNER, WELL = 0.60, 0.385, 0.355  # the raised ring, and the opening in it
RAIL = (0.585, 0.685)
SIDE = 0.597  # half the length of a bar
BARS, BAR_TOP = 6, 0.085  # to a cell, evenly on into the next one
# Keep the illuminated strip and the field in register with the narrower metal emitter.
BAR_HALF = 0.048
BURST_MASK = walls.masks(lambda sides: sides.bit_count() in (1, 3, 4))
SEGS = 16
TICKS = 20  # of a column, at 15 a second
HIGH, WIDE, FOOT = 9.0, 0.62, 0.02  # of the column; WIDE is half its width
TURNS = (-45, -105, 15)  # azimuths the ribbons of a column face; the first looks at the camera


def bar_at(i):
    return (i - (BARS - 1) / 2) * 2.0 / BARS


# --- Metal


def corner(a, h):
    """Point of the plate's outline at the angle a: a square with its corners cut off."""
    c, s = abs(math.cos(a)), abs(math.sin(a))
    r = min(h / max(c, 1e-6), h / max(s, 1e-6), 1.90 * h / (c + s))
    return r * math.cos(a), r * math.sin(a)


def hub(b, first=0, count=SEGS, whole=True):
    """The emitter: plate and ring in one skin around a well. first, count: only these sixteenths, closed at both breaks."""
    rows = [("s", HUB + 0.02, -0.02, "plate"), ("s", HUB, 0.070, "plate"), ("s", HUB - 0.035, 0.100, "plate"), ("c", 0.632, 0.100, "ring"), ("c", RING, 0.135, "ring"),
            ("c", INNER, 0.135, "ring"), ("c", WELL, 0.100, "well"), ("c", WELL, 0.028, "well")]
    line = []
    for k in range(count + (not whole)):
        a = math.tau * (first + k) / SEGS
        line.append([b.bm.verts.new((*(corner(a, r) if kind == "s" else (r * math.cos(a), r * math.sin(a))), z)) for kind, r, z, _ in rows])
    for k in range(count):
        p, q = line[k], line[(k + 1) % len(line)]
        for i in range(len(rows) - 1):
            b.face((p[i], q[i], q[i + 1], p[i + 1]), rows[i][3])
            if i in (1, 2, 5):
                b._seam(p[i], q[i])
    b._seam(line[0][0], line[0][1])
    for i in range(3, len(rows) - 1):
        b._seam(line[0][i], line[0][i + 1])
    if whole:
        b.face([p[-1] for p in line], "well")
        for p, q in zip(line, line[1:] + line[:1]):
            b._seam(p[-1], q[-1])
        # The coil in the middle and its three fins.
        b.lathe((0, 0, 0), [(0.115, 0.028, "fin"), (0.095, 0.080, "fin"), (0.055, 0.105, "fin"), (0.0, 0.105, "fin")], 10)
        for a in (20, 140, 260):
            with b.at(rot=(0, 0, a)):
                b.box((0.225, 0, 0.060), (0.17, 0.060, 0.066), "fin", taper=0.012)
    else:
        for p, flip in ((line[0], False), (line[-1], True)):
            low = b.bm.verts.new((p[-1].co.x, p[-1].co.y, 0.0))
            ring = [*p, low]
            b.face(ring[::-1] if flip else ring, "torn")
            for u, v in zip(ring, ring[1:] + ring[:1]):
                b._seam(u, v)
        p = [q[-1] for q in line]
        low = [b.bm.verts.new((v.co.x, v.co.y, 0.0)) for v in p]
        for u, v, x, y in zip(p, p[1:], low, low[1:]):
            b.face((u, v, y, x), "well")


def rail(b, side, y0, y1, caps=(False, False)):
    """Along Y; caps: ends that are seen because the rail broke off."""
    i, o = RAIL
    section = ((o + 0.022, -0.02), (o, 0.080), (o - 0.02, 0.104), (i + 0.015, 0.104), (i, 0.085), (i, 0.012))
    ends = [[b.bm.verts.new((side * x, y, z)) for x, z in section] for y in (y0, y1)]
    for k in range(len(section) - 1):
        f = (ends[0][k], ends[1][k], ends[1][k + 1], ends[0][k + 1])
        b.face(f if side > 0 else f[::-1], "rail")
    b._seam(ends[0][0], ends[1][0])
    for ring, cap, turn in ((ends[0], caps[0], side < 0), (ends[1], caps[1], side > 0)):
        if cap:
            b.face(ring[::-1] if turn else ring, "torn")
            for u, v in zip(ring, ring[1:] + ring[:1]):
                b._seam(u, v)


def clamp(b, side, y):
    """Steel claw over the rail; two prongs hold it in the ground beside it, as in the original."""
    half = 0.058
    line = ((0.752, -0.02), (0.738, 0.060), (0.672, 0.134), (0.565, 0.134), (0.540, 0.085))
    rows = [[b.bm.verts.new((side * x, y + s * half, z)) for x, z in line] for s in (-1, 1)]
    for k in range(len(line) - 1):
        f = (rows[0][k], rows[1][k], rows[1][k + 1], rows[0][k + 1])
        b.face(f if side > 0 else f[::-1], "clamp")
        if k in (0, 2, 3):
            b._seam(rows[0][k], rows[1][k])
    for row, turn in ((rows[0], side < 0), (rows[1], side > 0)):
        b.face(row[::-1] if turn else row, "clamp")
        for u, v in zip(row, row[1:] + row[:1]):
            b._seam(u, v)
    for s in (-1, 1):
        b.beam((side * 0.72, y + s * 0.022, 0.050), (side * 0.90, y + s * 0.098, 0.004), 0.058, 0.058, "clamp")


def bar(b, y, x0=-SIDE, x1=SIDE, caps=(False, False), tilt=(0, 0, 0)):
    """Bar across the bed: sloping sides, a flat top that carries the light."""
    line = ((-0.076, 0.012), (-BAR_HALF, BAR_TOP), (BAR_HALF, BAR_TOP), (0.076, 0.012))
    with b.at(loc=((x0 + x1) / 2, y, 0), rot=tilt):
        h = (x1 - x0) / 2
        ends = [[b.bm.verts.new((x, v, z)) for v, z in line] for x in (-h, h)]
        for k in range(3):
            b.face((ends[0][k], ends[1][k], ends[1][k + 1], ends[0][k + 1]), "bar")
            b._seam(ends[0][k], ends[1][k])
        b._seam(ends[0][3], ends[1][3])
        for ring, cap, turn in ((ends[0], caps[0], True), (ends[1], caps[1], False)):
            if cap:
                b.face(ring[::-1] if turn else ring, "torn")
                for u, v in zip(ring, ring[1:] + ring[:1]):
                    b._seam(u, v)


def flat(b, z, points, part):
    b.face([b.bm.verts.new((x, y, z)) for x, y in points], part)


def arm(b, y0):
    """From y0 to the next cell at +Y."""
    for s in (-1, 1):
        rail(b, s, y0, 1.0)
        clamp(b, s, 0.85)
    flat(b, 0.014, ((-SIDE, y0), (SIDE, y0), (SIDE, 1.0), (-SIDE, 1.0)), "bed")
    bar(b, bar_at(BARS - 1))


def run(b):
    for s in (-1, 1):
        rail(b, s, -1.0, 1.0)
        for y in (-2 / 3, 2 / 3):
            clamp(b, s, y)
    flat(b, 0.014, ((-SIDE, -1.0), (SIDE, -1.0), (SIDE, 1.0), (-SIDE, 1.0)), "bed")
    for i in range(BARS):
        bar(b, bar_at(i))


def stub(b, n):
    """What is left of an arm at +Y: two rails that end at different places, a whole bar at the joint, half of another."""
    a, c = ((0.52, 0.70), (0.72, 0.48))[n % 2]
    rail(b, -1, a, 1.0, (True, False))
    rail(b, 1, c, 1.0, (True, False))
    clamp(b, -1 if a < c else 1, 0.85)
    line = ((-SIDE, a + 0.02), (-0.42, a + 0.13), (-0.33, a + 0.03), (-0.14, max(a, c) + 0.05), (0.02, max(a, c) - 0.09), (0.16, max(a, c) + 0.02), (0.33, c + 0.14), (0.45, c + 0.03), (SIDE, c + 0.05), (SIDE, 1.0), (-SIDE, 1.0))
    flat(b, 0.014, line, "bed")
    bar(b, bar_at(BARS - 1))
    if n % 2:
        bar(b, 0.56, 0.10, 0.60, (True, False), (0, 9, -9))
        twisted(b, -0.40, 0.62, 100)
    else:
        bar(b, 0.58, -0.60, -0.06, (False, True), (0, -9, 7))
        twisted(b, 0.34, 0.66, 75)


def twisted(b, x, y, yaw):
    """A bar torn off at one end and bent up."""
    with b.at(loc=(x, y, 0), rot=(0, 0, yaw)):
        b.tube([(-0.20, 0.0, 0.03), (0.02, 0.01, 0.045), (0.16, 0.04, 0.10), (0.21, 0.10, 0.20), (0.16, 0.17, 0.26)], [0.042, 0.042, 0.038, 0.034, 0.030], 5, "bar", cap=True)


def ruin(b, m):
    """The damaged section: burnt earth thrown up in the middle, stubs at the joints, pieces of the emitter where there was one."""
    rng = random.Random(m + 3)
    k = 15
    rag = [rng.uniform(0.50, 1.18) for _ in range(k)]
    rows = [[b.bm.verts.new((math.cos(math.tau * i / k) * 0.56 * f * rag[i], math.sin(math.tau * i / k) * 0.56 * f * rag[i], z + (rng.uniform(-0.022, 0.030) if z > 0 else 0))) for i in range(k)]
            for f, z in ((1.0, -0.012), (0.74, 0.040), (0.34, 0.032))]
    for low, high in zip(rows, rows[1:]):
        for i in range(k):
            b.face((low[i], low[(i + 1) % k], high[(i + 1) % k], high[i]), "scorch")
    b.face(rows[-1], "scorch")
    for i, (a, side) in enumerate(walls.SIDES):
        if m & side:
            with b.at(rot=(0, 0, a)):
                stub(b, i + (m == N | S))
    if m not in (N | S, E | W):
        free = {0: (9, 1), N: (9, 14), N | E: (8, 12), N | E | S: (6, 10), 15: (4, 11)}[m]
        with b.at(loc=(-0.03, -0.03, -0.004), rot=(2.5, -3, 4)):
            hub(b, free[0], 4, False)
        with b.at(loc=(0.02, 0.0, -0.006), rot=(-3, 3, -6)):
            hub(b, free[1], 2, False)
        with b.at(loc=(0.06, 0.02, -0.02), rot=(16, 10, 30)):
            b.lathe((0, 0, 0), [(0.105, 0.0, "fin"), (0.085, 0.080, "fin"), (0.050, 0.098, "fin"), (0.0, 0.098, "fin")], 8)
    else:
        bar(b, 0.04, -0.42, 0.18, (True, True), (0, 7, 24))
    for _ in range(5):
        a, r, s = rng.uniform(0, 360), rng.uniform(0.25, 0.80), rng.uniform(0.06, 0.12)
        b.box((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), s * 0.28), (s * 1.4, s, s * 0.6), "debris", yaw=rng.uniform(0, 90), taper=s * 0.15)


def whole(b, m):
    if m in (N | S, E | W):
        run(b)
        return
    hub(b)
    for a, side in walls.SIDES:
        if m & side:
            with b.at(rot=(0, 0, a)):
                arm(b, HUB - 0.03)


# --- Light


def light(b, m, damaged):
    """Sheets of light a little above the metal, and a halo on the ground."""
    flat(b, 0.020, ((-1, -1), (1, -1), (1, 1), (-1, 1)), "halo")
    top = 0.114  # just above the rails, below the clamps
    if damaged:
        for a, side in walls.SIDES:
            if m & side:
                with b.at(rot=(0, 0, a)):
                    flat(b, top, ((-0.70, 0.50), (0.70, 0.50), (0.70, 1.0), (-0.70, 1.0)), "grid")
        return
    if m == N | S:
        flat(b, top, ((-0.70, -1), (0.70, -1), (0.70, 1), (-0.70, 1)), "grid")
        return
    for a, side in walls.SIDES:
        if m & side:
            with b.at(rot=(0, 0, a)):
                flat(b, top, ((-0.70, HUB), (0.70, HUB), (0.70, 1.0), (-0.70, 1.0)), "grid")
    rim = [math.tau * k / SEGS for k in range(SEGS)]
    out, inn = [b.bm.verts.new((*corner(a, HUB), top)) for a in rim], [b.bm.verts.new((0.612 * math.cos(a), 0.612 * math.sin(a), top)) for a in rim]
    for k in range(SEGS):
        b.face((out[k], out[(k + 1) % SEGS], inn[(k + 1) % SEGS], inn[k]), "sheen")
    b.lathe((0, 0, 0), [(0.630, 0.143, "crown"), (0.350, 0.143, "crown")], SEGS)
    b.lathe((0, 0, 0), [(0.355, 0.116, "core"), (0.0, 0.116, "core")], SEGS)


OVER = 0.22  # a segment reaches this far into the next ones; both fade out there


def column(b):
    """Upright ribbons, cut across into segments that move on their own."""
    for i in range(SEGMENTS):
        b.bone = f"part{i}"
        z0, z1 = FOOT + HIGH * i / SEGMENTS - OVER * (i > 0), FOOT + HIGH * (i + 1) / SEGMENTS + OVER * (i < SEGMENTS - 1)
        for a in TURNS:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            f = [b.bm.verts.new((-s * u, c * u, z)) for u, z in ((-WIDE, z0), (WIDE, z0), (WIDE, z1), (-WIDE, z1))]
            b.face(f, f"ribbon{i}")
            for p, q in zip(f, f[1:] + f[:1]):
                b._seam(p, q)


GROWTH = (0.0, 0.22, 0.40, 0.60, 0.80, 1.0)  # height in the first six pictures


def flash():
    """The clip: it shoots up in five ticks, stands and flickers, then thins out and falls to pieces."""
    rng = random.Random(7)
    gone = [rng.uniform(9, 13) for _ in range(SEGMENTS)]
    gone[-1], gone[0] = 8.5, 13.5
    size = HIGH / SEGMENTS

    def pose(t):
        f = t * TICKS
        k = min(int(f), 4)
        grown = GROWTH[k] + (GROWTH[k + 1] - GROWTH[k]) * min(1.0, f - k)
        out = {}
        for i in range(SEGMENTS):
            up = min(1.0, max(0.0, grown * SEGMENTS - i))
            left = 1 - min(1.0, max(0.0, (f - gone[i]) / 5.0))
            wide = (0.70 + 0.30 * min(1.0, f / 5)) * (0.92 + 0.10 * math.sin(f * 2.3 + i * 1.9)) * left ** 0.7
            tall = up * (0.35 + 0.65 * left)
            if min(wide, tall) < 0.02:
                wide = tall = 0.001
            drift = 0.05 * (1 - left)
            out[f"part{i}"] = ((drift * math.sin(i * 2.1), drift * math.cos(i * 2.9), size * (up - tall) / 2), (0, 0, 0), (wide, wide, tall))
        return out

    return pose


COLUMN = {f"part{i}": (None, (0, 0, FOOT + HIGH * i / SEGMENTS)) for i in range(SEGMENTS)}
LOOPS = {"field": (None, None, "SPECIAL"), "field_damaged": (None, None), "burst": (COLUMN, {"burst": (TICKS / 15, flash())}, "SPECIAL")}


def shape(b, variant):
    if variant == "burst":
        column(b)
        return
    for name, m in walls.SHAPES.items():
        b.bone = name
        with b.at(loc=(PIECES[name][0], 0, 0)):
            if variant.startswith("field"):
                light(b, m, variant == "field_damaged")
            elif variant == "damaged":
                ruin(b, m)
            else:
                whole(b, m)


# --- Materials: light is a blended material, its opacity the alpha of the base texture.


def own_exports():
    import asset_lib

    opaque = asset_lib.final_material
    export = asset_lib.export

    def export_wall(objects, *args, **kwargs):
        # The column is skinned, so it cannot use the rigid PIECES splitter.
        for obj in objects:
            if obj.type == "MESH" and obj.name == f"{NAME}_burst":
                obj.name = f"{NAME}_burst__{BURST_MASK:04x}"
        export(objects, *args, **kwargs)

    asset_lib.export = export_wall

    def final_material(name, folder, strength):
        mat = opaque(name, folder, strength)
        if name.startswith((f"{NAME}_field", f"{NAME}_burst")):
            nt = mat.node_tree
            base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image.name.startswith("base"))
            base.image.name = "light_colour"  # else the previews would tint it as team colour
            base.image.alpha_mode = "STRAIGHT"
            nt.links.new(base.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
            mat.surface_render_method = "BLENDED"
        return mat

    asset_lib.final_material = final_material


if "bpy" in sys.modules:
    own_exports()


def see_through(t, opacity):
    """The usual files, then the opacity put into the alpha of the base texture."""
    import numpy as np

    t.team[:] = 1 - np.clip(opacity, 0, 1)

    def save(size, *args, **more):
        from PIL import Image

        type(t).save(t, size, *args, **more)
        path = f"{t.folder}/base.png"
        im = np.asarray(Image.open(path)).astype(np.float32)
        im[..., 3] = 255 * np.clip(im[..., 3] / 127.5 - 1, 0, 1)
        Image.fromarray(np.rint(im).astype(np.uint8)).save(path, optimize=True)

    t.save = save


DEEP, BLUE, PALE = (24, 22, 235), (104, 104, 255), (206, 208, 255)  # of the sprite


def on_bar(v):
    """How near a place along a run is to the middle of a bar, in metres."""
    import numpy as np

    d = 2.0 / BARS
    return np.abs((v / d + (0.5 if BARS % 2 else 0.0)) % 1 - 0.5) * d


def paint_light(t, variant):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, at = walls.local(t.p, 6)
    x, y = p[:, 0], p[:, 1]
    r = np.hypot(x, y)
    masks = np.array(list(walls.SHAPES.values()))[at.astype(int)]
    hurt = variant == "field_damaged"
    t.ao[:], t.rough[:], t.metal[:] = 1, 0.9, 0
    # Along the arm a place lies on, and across it.
    across_x = np.where(masks == (N | S), False, np.abs(x) > np.abs(y))
    along, side = np.where(across_x, np.abs(x), np.abs(y)), np.where(across_x, np.abs(y), np.abs(x))
    ragged = step(0.68, 0.79, along + 0.16 * (noise(p, 7, 3, 12) - 0.5)) if hurt else np.ones(len(x))
    c, a = np.zeros((len(x), 3), np.float32), np.zeros(len(x), np.float32)
    # Over the bars: a pale streak on each, blue between them and towards the rails.
    s = t["grid"]
    # Even spacing on both sides of the border, so the streaks meet the ones of the next cell.
    d = on_bar(along)
    streak = step(BAR_HALF * 1.33, BAR_HALF * 0.5, d) * step(0.60, 0.50, side)
    c[s] = mix(mix(rgb(*DEEP), rgb(*BLUE), step(0.12, 0.06, d)), rgb(*PALE), streak)[s]
    c[s] = mix(c[s], rgb(*BLUE), step(0.575, 0.615, side)[s])
    a[s] = ((0.39 + 0.27 * step(0.12, 0.06, d) + 0.28 * streak) * step(0.705, 0.665, side) * ragged)[s]
    # The plate of an emitter shines all over, paler towards the ring.
    s = t["sheen"]
    c[s], a[s] = mix(rgb(*BLUE), rgb(*PALE), 0.55 * step(0.74, 0.62, r))[s], 0.56
    s = t["crown"]
    # The metal of the ring stays to be seen between a white line outside and a fainter one inside.
    k = np.maximum(step(0.060, 0.015, np.abs(r - RING + 0.025)), 0.6 * step(0.045, 0.012, np.abs(r - INNER - 0.015)))
    c[s], a[s] = mix(rgb(*BLUE), rgb(255, 255, 255), k)[s], (0.22 + 0.70 * k)[s]
    s = t["core"]
    k = step(0.36, 0.10, r + 0.10 * (noise(p, 9, 3, 5) - 0.5))
    c[s], a[s] = mix(rgb(*DEEP), rgb(*BLUE), k)[s], (0.30 * step(0.16, 0.36, r))[s]
    # On the ground beside it the light fades out before the border of the cell.
    s = t["halo"]
    out = np.full(len(x), 9.0)
    for bit, along_, side_ in ((N, y, x), (E, x, y), (S, -y, x), (W, -x, y)):
        out = np.where((masks & bit) > 0, np.minimum(out, np.hypot(np.maximum(np.abs(side_) - HUB, 0), np.maximum((0.62 if hurt else 0.0) - along_, 0))), out)
    if not hurt:
        plate = np.hypot(np.maximum(np.abs(x) - HUB, 0), np.maximum(np.abs(y) - HUB, 0))
        out = np.where(masks != (N | S), np.minimum(out, plate), out)
    c[s] = mix(rgb(*DEEP), rgb(*BLUE), step(0.20, 0.0, out))[s]
    a[s] = (0.50 * np.clip(1 - out / 0.30, 0, 1) ** 2 * (0.7 if hurt else 1))[s]
    t.col[:] = c * 0.25
    t.glow[:] = c
    # Marks the ring for a shader that lets it pulse: 0 there, 1 elsewhere.
    t.rough[t["crown core"]] = 0.0
    see_through(t, a)


def paint_burst(t):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    which = np.argmax(np.stack([n[:, 0] * math.cos(math.radians(a)) + n[:, 1] * math.sin(math.radians(a)) for a in TURNS]), 0)
    turn = np.radians(np.array(TURNS))[which]
    u, z = -np.sin(turn) * p[:, 0] + np.cos(turn) * p[:, 1], p[:, 2]
    q = lambda k: np.stack([which * 7.0 + k, 0 * z, z], 1).astype(np.float32)  # noqa: E731
    flat_ = np.stack([u, which * 5.0, z], 1).astype(np.float32)
    # The column wavers; knots of white along it, a torn edge.
    middle = 0.26 * (noise(q(1.0), 1.1, 3, 5) - 0.5) + 0.16 * (noise(q(2.0), 3.6, 2, 6) - 0.5)
    fat = 0.26 + 0.22 * (noise(q(3.0), 1.6, 3, 7) - 0.5)
    d = np.abs(u - middle) / fat + 0.95 * (noise(flat_, 7, 3, 8) - 0.5) + 0.45 * (noise(flat_, (5, 1, 26), 2, 9) - 0.5)
    d = d + 1.1 * step(0.45, 0.0, FOOT + HIGH - z) + 0.9 * step(0.30, 0.0, z - FOOT)
    knots = step(0.35, 0.62, noise(q(4.0), 2.6, 3, 10))
    white = step(0.62, 0.20, d + 0.25 * (1 - knots))
    tones = (rgb(36, 34, 240), rgb(140, 122, 255), rgb(255, 250, 255))
    c = mix(mix(tones[0], tones[1], step(0.95, 0.55, d)), tones[2], white)
    a = 0.62 * step(1.42, 0.92, d) + 0.34 * white
    a *= step(WIDE, WIDE - 0.07, np.abs(u))
    # Each segment thins out into the next one with a ragged end, so that no straight cut shows when they drift apart.
    size = HIGH / SEGMENTS
    for i in range(SEGMENTS):
        s = t[f"ribbon{i}"]
        low, high = z[s] - (FOOT + i * size), FOOT + (i + 1) * size - z[s]
        rag = 0.30 * (noise(flat_[s], 5, 3, 11) - 0.5)
        k = np.ones(int(s.sum()), np.float32)
        if i:
            k *= step(-OVER + 0.02, OVER, low + rag * step(-OVER, 0.0, low))
        if i < SEGMENTS - 1:
            k *= step(-OVER + 0.02, OVER, high + rag * step(-OVER, 0.0, high))
        a[s] *= k ** 0.6
    t.ao[:], t.rough[:] = 1, 1
    t.col[:], t.glow[:] = c * 0.25, c
    see_through(t, a)


def paint(t, variant):
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    if variant.startswith("field"):
        paint_light(t, variant)
        return
    if variant == "burst":
        paint_burst(t)
        return
    import materials as m
    import materials_gdi as g

    damaged = variant == "damaged"
    p, at = walls.local(t.p, 6)
    x, y, z = p.T
    r = np.hypot(x, y)
    across_x = np.where(at == 2, False, np.abs(x) > np.abs(y))
    along, side = np.where(across_x, np.abs(x), np.abs(y)), np.where(across_x, np.abs(y), np.abs(x))
    # Another place in the noise for every shape.
    t.p = (p + np.stack([at * 2.7, at * 1.3, 0 * at], 1)).astype(np.float32)
    q = t.p
    m.coat(t, t["rail"], "steel_dark", 6)
    m.coat(t, t["bed"], "machinery", -4)
    m.coat(t, t["bar"], "machinery", 15)
    m.coat(t, t["well"], "machinery", -10)
    m.coat(t, t["fin debris"], "steel_dark", -4)
    m.coat(t, t["ring"], "steel", -9)
    m.coat(t, t["clamp"], "steel", -2)
    g.bare_steel(t, t["rail"], 101, streak=0.35, dark=0.45)
    g.bare_steel(t, t["ring"], 102, streak=0.3, dark=0.45)
    g.bare_steel(t, t["clamp fin"], 103, streak=0.3, dark=0.5)
    m.retint(t, t["ring"], to=(290, 13))
    m.retint(t, t["rail clamp fin"], strong=0.4)
    # The colours of a run meet at the border of two cells, whatever shapes they are: there each kind of metal has one even tone.
    if not damaged:
        for part in ("rail", "bed", "bar"):
            s = t[part]
            t.col[s] = mix(t.col[s], np.median(t.col[s], 0), step(0.76, 0.97, along[s]))
    # Plates of the emitters: GDI's worn mustard, a bolt in each corner.
    s = t["plate"]
    g.flaked(t, s, "gdi_main", 4, 104, 0.9)
    m.smudge(t, s, "gdi_brown", 0.45 * step(0.50, 0.64, noise(q[s], 4.0, 4, 105)))
    g.nicks(t, s, 106, 1.0)
    # Bars: a strip of dull lavender glass along the top, which is what glows when the defence is on.
    s = t["bar"] & (z > BAR_TOP - 0.02) & (t.n[:, 2] > 0.8)
    if not damaged:
        d = on_bar(along)
        k = step(BAR_HALF * 0.68, BAR_HALF * 0.55, d[s]) * step(SIDE - 0.035, SIDE - 0.050, side[s])
        t.col[s] = mix(t.col[s], rgb(128, 128, 190) * (0.78 + 0.35 * noise(q[s] * np.array((1, 1, 1), np.float32), 9, 3, 5))[:, None], k)
        t.rough[s], t.metal[s] = mix(t.rough[s], 0.25, k), t.metal[s] * (1 - k)
        t.h[s] -= 0.004 * k
    else:
        t.col[s] = mix(t.col[s], rgb(104, 104, 158), 0.75 * step(0.42, 0.55, noise(q[s], 7, 3, 5)))
    s = t["ring"]
    if not damaged:
        a = np.degrees(np.arctan2(y, x))
        gap = np.abs((a[s] / 45) % 1 - 0.5) * math.radians(45) * r[s]
        m.seam(t, s, math.radians(22.5) * r[s] - gap, "vehicle")
        s = t["plate"] & (z > 0.092)
        bolt = np.hypot(np.abs(x[s]) - 0.565, np.abs(y[s]) - 0.565)
        m.darken(t, s, 16 * step(0.044, 0.036, bolt) * step(0.018, 0.026, bolt))
    # It lies in the earth: dirt has drifted against every outer side and into the bed, dust on the plates.
    drift = z + 0.075 * (noise(q, 5.5, 4, 42) - 0.5) + 0.05 * (noise(q, 14, 3, 43) - 0.5)
    s = t["rail clamp plate"]
    outer = s & ((np.abs(t.n[:, 2]) < 0.9) | t["clamp"])
    even = np.where(t["rail"], step(0.76, 0.97, along), 0) * (not damaged)
    m.smudge(t, outer, "mud", 0.80 * step(0.072, 0.030, mix(drift, z, even)[outer]))
    m.smudge(t, t["plate"], "mud", 0.42 * step(0.50, 0.64, noise(q[t["plate"]], 6, 4, 107)))
    s = t["bed"]
    m.smudge(t, s, "mud", 0.55 * step(0.46, 0.62, noise(q[s], 6, 4, 108)) * (1 - step(0.76, 0.97, along[s])))
    m.smudge(t, t["well"], "soot", 0.4)
    solid_ = t["plate ring rail bar clamp fin debris"]
    m.contact(t, solid_, 0.35)
    m.finish(t, solid_, 0.4)
    t.metal[solid_] = np.minimum(t.metal[solid_], 0.3)
    s = t["torn"]
    m.coat(t, s, "machinery", 0)
    m.smudge(t, s, "rust", 0.40 * step(0.50, 0.64, noise(q[s], 9, 4, 9)))
    if damaged:
        s = t["scorch"]
        c = mix(rgb(33, 28, 23), rgb(80, 63, 38), step(0.20, 0.52, r + 0.35 * (noise(q, 5, 4, 3) - 0.5)))
        t.col[s] = (c * (0.72 + 0.56 * noise(q, 16, 4, 4))[:, None])[s]
        t.h[s] += 0.010 * noise(q[s], 18, 4, 5)
        t.rough[s], t.metal[s] = 0.97, 0
        s = t["plate ring rail bed bar clamp fin debris well"]
        from scipy.spatial import cKDTree

        near = np.minimum(cKDTree(q[t["torn"]][::4]).query(q[s], distance_upper_bound=0.4, workers=8)[0], 9)
        m.cracks(t, s, fractures(q[s] * 1.1) * step(0.24, 0.05, near) * (t["plate ring"][s]))
        m.smudge(t, s, "soot", 0.74 * step(0.95, 0.45, r[s] + 0.7 * (noise(q[s], 5, 4, 33) - 0.5)))
        m.smudge(t, s, "mud", 0.55 * step(0.48, 0.62, noise(q[s], 7, 4, 34)))
