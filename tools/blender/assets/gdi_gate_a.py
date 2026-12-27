"""GDI gate, 3x1 cells, along X. After the original (GAGATE_A): a grille of upright slats in a striped frame of the
owner's colour, thinner at the top, that sinks into a slot between two concrete slabs. The slats are paint on one flat
panel. In the middle, on both faces, a round plate with GDI's sign is bolted to both rails. It stands in a row with gdi_wall."""
import math

NAME = "gdi_gate_a"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_gate_a_art.tres"
SIZE = {"": 1024, "damaged": 1024, "barrier": 1024, "barrier_damaged": 1024}
VARIANTS = ("", "damaged", "barrier", "barrier_damaged")
PARTS = ["slab", "rubble", "lip", "slot", "frame", "post", "grille", "torn", "sign"]
LENGTH, HEIGHT = 2.95, 1.15
RAIL, HEAD, POST = 0.17, round(HEIGHT - 0.15, 3), 2.76  # top of the lower rail, bottom of the upper rail, inner side of the end posts
PITCH = 2 * (POST - 0.05) / 25  # from slat to slat; one stands in the middle
PANEL = 0.055  # how far the grille lies behind the frame
# The plate with the sign: height of its middle and radius, so that it lies on both rails; how far it stands out from them.
SIGN_Z, SIGN_R, SIGN_OUT = (RAIL + HEAD) / 2, (HEAD - RAIL) / 2 + 0.045, 0.028
# Closed at the first frame; forwards it opens. DOOR because ArtComponent keeps clips of role GATE hidden: "GATE" once
# the game can open gates.
ROLE = "DOOR"


def sink(depth):
    return lambda t: {"barrier": ((0, 0, -depth * t), (0, 0, 0))}


def loops(depth, seconds=2.64):
    entry = ({"barrier": (None, (0, 0, 0))}, {"open": (seconds, sink(depth))}, ROLE, False)
    return {"barrier": entry, "barrier_damaged": entry}


LOOPS = loops(HEIGHT - 0.06)
NEXT_ROLE = {"barrier": "GATE"}
# What is broken out of the top: (from x, to x at the top, from x, to x at the bottom of the gap, its height).
GAPS = ((-1.92, -1.40, -1.72, -1.58, 0.62), (0.18, 1.50, 0.52, 1.30, 0.55))


def half(z):
    """Half the thickness: a wedge with a slim ridge."""
    return 0.33 - 0.222 * z


def lean(z):
    """How far a slat lies to the right at height z. The faces lean back, so upright slats would look tilted from the
    game camera; with this they stand exactly vertical in the picture, in both gates."""
    return half(z) - half(0.58)


def plate(b, outline, part, inset=0.0):
    """Outline in (x, z), counter-clockwise from the front, through the whole barrier."""
    b.prism([(x, half(z) - inset, z) for x, z in outline], [(x, inset - half(z), z) for x, z in outline], part, floor=True)


def rail(b, x0, x1, z0, z1, part="frame", cut=0.0):
    section = [(-half(z0), z0), (half(z0), z0), (half(z1), z1), (-half(z1), z1)]
    if cut:
        section[2:] = [(half(z1 - cut), z1 - cut), (half(z1) - cut, z1), (cut - half(z1), z1), (-half(z1 - cut), z1 - cut)]
    b.slab(section, "x", x0, x1, part)


def grille(b, outline, rim=False):
    """The flat panel that carries the painted slats, on both sides; with rim also its broken edge."""
    rows = [[b.bm.verts.new((x, s * (half(z) - PANEL), z)) for x, z in outline] for s in (-1, 1)]
    b.face(rows[0], "grille")
    b.face(rows[1][::-1], "grille")
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        if rim and min(outline[i][1], outline[j][1]) > RAIL:
            b.face((rows[0][j], rows[0][i], rows[1][i], rows[1][j]), "torn")
    for row in rows:
        for i in range(n):
            b._seam(row[i], row[(i + 1) % n])


def sign_plate(b, outline, back=False):
    """Plate on both faces: outline in (x, z) around its middle, counter-clockwise from the front, leaning with the slats.
    back: also its rear side, where the grille behind it is broken away."""
    for s in (-1, 1):
        rings = [[(x + lean(SIGN_Z + z), s * (half(SIGN_Z + z) + out), SIGN_Z + z) for x, z in outline[::-s]] for out in (-PANEL, SIGN_OUT)]
        b.prism(*rings, "sign", floor=back)


def round_plate(segments=24):
    return [(SIGN_R * math.cos(math.tau * i / segments), SIGN_R * math.sin(math.tau * i / segments)) for i in range(segments)]


def broken_plate():
    """Its upper right corner went with the rail that held it."""
    whole = round_plate()
    r = SIGN_R
    return [p for i, p in enumerate(whole) if not 1 < i < 6] [2:] + whole[:2] + [(0.80 * r, 0.34 * r), (0.74 * r, 0.50 * r), (0.55 * r, 0.52 * r), (0.46 * r, 0.74 * r), (0.27 * r, 0.80 * r)]


def ceiling(x):
    """Height up to which the damaged grille is there."""
    top = HEAD
    for a, d, a1, d1, z in GAPS:
        if a < x < d:
            t = (x - a) / (a1 - a) if x < a1 else (d - x) / (d - d1) if x > d1 else 1.0
            top = min(top, HEAD + (z - HEAD) * min(1.0, t))
    return top


def broken_edge():
    """Upper edge of the damaged grille from right to left: in the gaps every slat is broken at a height of its own."""
    line = [(POST, HEAD)]
    for k in range(12, -13, -1):
        x = k * PITCH
        z = ceiling(x)
        if z > HEAD - 0.02:
            if line[-1][1] < HEAD:
                line.append((x + PITCH / 2, HEAD))
            continue
        if line[-1][1] == HEAD:
            line.append((x + PITCH / 2, HEAD))
        z += 0.13 * math.sin(k * 7.3)
        line += [(x + 0.062, z - 0.03 * math.cos(k * 3.1)), (x - 0.062, z + 0.04 * math.cos(k * 3.1)), (x - PITCH / 2, z - 0.10)]
    return [(x + lean(z) * (z < HEAD), z) for x, z in line] + [(-POST, HEAD)]


def barrier(b, damaged):
    b.bone = "barrier"
    low = [(-POST, RAIL - 0.02), (POST, RAIL - 0.02)]
    if not damaged:
        grille(b, low + [(POST, HEAD + 0.02), (-POST, HEAD + 0.02)])
        rail(b, -LENGTH, LENGTH, HEAD, HEIGHT)
        sign_plate(b, round_plate())
        for s in (-1, 1):
            x0, x1 = sorted((s * POST, s * LENGTH))
            plate(b, [(x0, RAIL), (x1, RAIL), (x1, HEAD), (x0, HEAD)], "post")
    else:
        g, k = GAPS
        grille(b, low + broken_edge(), rim=True)
        sign_plate(b, broken_plate(), back=True)
        # What is left of the upper rail and the posts, with ragged ends.
        z0, z1 = HEAD, HEIGHT
        for outline in ([(-2.62, z0), (g[0] + 0.03, z0), (g[0] - 0.05, z0 + 0.06), (g[0] + 0.01, z1), (-2.46, z1), (-2.52, z0 + 0.08)],
                        [(g[1], z0), (k[0] + 0.10, z0), (k[0] + 0.02, z0 + 0.07), (k[0] - 0.04, z1), (g[1] + 0.07, z1), (g[1] - 0.03, z0 + 0.08)],
                        [(k[1] + 0.03, z0), (LENGTH, z0), (LENGTH, z1 - 0.03), (LENGTH - 0.03, z1), (k[1] - 0.02, z1), (k[1] + 0.09, z0 + 0.09)]):
            plate(b, outline, "frame")
        plate(b, [(POST, RAIL), (LENGTH, RAIL), (LENGTH, HEAD), (POST, HEAD)], "post")
        plate(b, [(-LENGTH, RAIL), (-POST, RAIL), (-POST, 0.93), (-2.83, 0.80), (-2.88, 0.86), (-LENGTH, 0.70)], "post")
    rail(b, -LENGTH, LENGTH, 0.0, RAIL, cut=0.012)


def pad(b, damaged, thick=0.075, part="slab"):
    b.bone = "pad"
    for s in (-1, 1):
        rings = []
        for z, end, cut, outer, inner in ((0.0, 3.0, 0.10, 0.82, 0.345), (thick - 0.015, 3.0, 0.10, 0.82, 0.41), (thick, 2.985, 0.10, 0.805, 0.43)):
            ring = [(-end + cut, -outer), (end - cut, -outer), (end, -outer + cut), (end, -inner), (-end, -inner), (-end, -outer + cut)]
            rings.append([(-x * s, y * -s, z) if s > 0 else (x, y, z) for x, y in ring])
        # The side towards the slot is a layer of its own.
        rows = [[b.bm.verts.new(p) for p in ring] for ring in rings]
        for k in range(2):
            for i in range(6):
                j = (i + 1) % 6
                b.face((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]), "lip" if i == 3 else part)
            b._seam(rows[k][3], rows[k + 1][3])
            b._seam(rows[k][4], rows[k + 1][4])
        b.face(rows[2], part)
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.965, s * 3.0))
        b.slab([(-0.42, 0.0), (0.42, 0.0), (0.42, 0.05), (-0.42, 0.05)], "x", x0, x1, "lip")
    b.face([b.bm.verts.new(p) for p in ((-2.98, -0.36, 0.012), (2.98, -0.36, 0.012), (2.98, 0.36, 0.012), (-2.98, 0.36, 0.012))], "slot")
    if damaged:
        for x, y, size, yaw, what in ((-2.35, -0.62, 0.20, 20, "rubble"), (-1.55, -0.55, 0.13, 55, "rubble"), (0.72, -0.58, 0.19, 35, "rubble"), (1.05, -0.70, 0.12, 70, "rubble"),
                                      (0.95, 0.60, 0.17, 15, "rubble"), (-1.75, 0.62, 0.14, 50, "rubble")):
            b.box((x, y, thick + size * 0.28), (size, size * 0.8, size * 0.6), what, yaw=yaw, taper=size * 0.16)


def shape(b, variant):
    if variant.startswith("barrier"):
        barrier(b, variant.endswith("damaged"))
    else:
        pad(b, variant == "damaged")


def concrete(t, damaged):
    """The slabs and the rubble on them, as on gdi_wall."""
    from paint_lib import fractures, mix, noise, rgb, step

    p, s = t.p, t["slab rubble"]
    c = mix(rgb(128, 126, 118), rgb(172, 170, 160), noise(p[s], 3.0, 5, 5))
    c = mix(c, rgb(118, 104, 74), 0.45 * step(0.52, 0.74, noise(p[s], (7, 7, 2.2), 4, 7)))
    c = mix(c, rgb(112, 94, 66), 0.45 * step(0.34, 0.04, p[s, 2] + 0.25 * (noise(p[s], 7, 4, 8) - 0.5)))
    c = mix(c, rgb(200, 198, 188), 0.4 * t.edge[s])
    t.col[s] = c * (0.84 + 0.30 * noise(p[s], 34, 3, 6))[:, None]
    t.rough[s] = 0.9
    t.h[s] += 0.004 * noise(p[s], 26, 3, 9)
    if damaged:
        q = p.copy()
        q[:, 0] -= 6 * (p[:, 0] / 6).round()
        crack = fractures(q) * step(0.42, 0.52, noise(p, 1.9, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack


def sign(t, s):
    """GDI's sign on its plate: gold fields on a dark disc in a steel rim with bolts. Reads the same way on both faces.
    Not in the owner's colour: gold stands out from the pale slats, and the rails show the owner."""
    from paint_lib import gdi_disc, gdi_emblem, metal, mix, noise, rgb, stamp, step

    import numpy as np

    p, z = t.p[s], t.p[s, 2] - SIGN_Z
    x = (p[:, 0] - lean(t.p[s, 2])) * np.where(p[:, 1] < 0, 1, -1)
    face = np.abs(t.n[s, 1]) > 0.8
    metal(t, s, rgb(104, 103, 104), 1.0, 0.5, 0.5)
    r, turn = np.hypot(x, z), np.degrees(np.arctan2(z, x))
    bolt = np.hypot(r - 0.945 * SIGN_R, np.radians((turn + 22.5) % 45 - 22.5) * SIGN_R)
    t.col[s] *= (1 - 0.60 * face * step(0.021, 0.014, bolt))[:, None]
    t.h[s] += 0.004 * face * step(0.021, 0.014, bolt)
    size = 0.89 * 2 * SIGN_R
    u, v = 0.5 + x / size, 0.5 + z / size
    disc, fields = stamp(gdi_disc(), u, v) * face, stamp(gdi_emblem(), u, v) * face
    grain = 0.86 + 0.28 * noise(p, 30, 3, 6)
    worn = 1 - 0.8 * step(0.62, 0.74, noise(p, 13, 4, 77))
    t.col[s] = mix(t.col[s], rgb(30, 28, 27) * grain[:, None], 0.94 * disc)
    t.col[s] = mix(t.col[s], rgb(214, 164, 66) * (grain * (0.80 + 0.30 * noise(p, 3.2, 4, 78)))[:, None], fields * worn)
    t.metal[s] = mix(t.metal[s], 0.1, disc)
    t.h[s] += 0.004 * fields - 0.004 * disc


def paint(t, variant):
    from paint_lib import armour, fractures, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    damaged = variant.endswith("damaged")
    p, n = t.p, t.n
    x, y, z = p.T
    concrete(t, variant == "damaged")
    s = t["slab"]
    c = mix(t.col[s], rgb(142, 112, 58), 0.50 * step(0.46, 0.66, noise(p[s], (2.4, 5, 3), 4, 51)) * step(3.0, 2.3, np.abs(x[s])))
    t.col[s] = c
    metal(t, t["lip"], rgb(128, 128, 126), 1.0, 0.55, 0.4)
    s = t["slot"]
    t.col[s], t.rough[s] = rgb(20, 20, 21), 0.95
    # Frame in the owner's colour with black stripes on the rails.
    s = t["frame post"]
    team_paint(t, s, 0.92, 0.70)
    s = t["frame"] & (np.abs(n[:, 0]) < 0.7)
    # Diagonals that run on from the front over the top to the back.
    along = x[s] + np.select([np.abs(n[s, 2]) > 0.75, y[s] < 0], [y[s] + half(HEIGHT) + HEIGHT, z[s]], 2 * HEIGHT + 2 * half(HEIGHT) - z[s])
    dark = step(-0.012, 0.012, np.abs((along / 0.24) % 1 - 0.5) * 0.24 - 0.062)
    t.col[s] = mix(t.col[s], rgb(26, 24, 22) * (0.8 + 0.5 * noise(p[s], 20, 3, 52))[:, None], dark)
    t.team[s] *= 1 - dark
    # The grille: upright slats with bevelled sides before a dark ground, all in paint and relief.
    s = t["grille"]
    if s.any():
        along = x[s] - lean(z[s])
        off = np.abs((along / PITCH + 0.5) % 1 - 0.5) * PITCH  # from the middle of the slat
        slat, face = step(0.069, 0.061, off), step(0.060, 0.047, off)
        metal(t, s, rgb(46, 45, 44), 0.0, 0.7, 0.3)
        ground = 1.25 * t.col[s] * (0.60 + 0.40 * step(0.069, 0.095, off))[:, None]
        rough, bare = t.rough[s], t.metal[s]
        armour(t, s, rgb(226, 204, 178), 0.9, 0.9)
        worn = noise(np.stack([np.round(along / PITCH) * 3.7, y[s], z[s] * 0.7], 1).astype(np.float32), 1.0, 2, 53)
        lit = t.col[s] * ((0.62 + 0.38 * face) * (0.82 + 0.34 * worn))[:, None]
        t.col[s] = mix(ground, lit, slat)
        t.rough[s], t.metal[s] = mix(rough, t.rough[s], slat), mix(bare, t.metal[s], slat)
        # The frame throws its shade on them.
        t.col[s] *= (1 - 0.45 * step(HEAD - 0.10, HEAD - 0.01, z[s]))[:, None]
        t.h[s] += 0.022 * step(0.069, 0.046, off)
    if t["sign"].any():
        sign(t, t["sign"])
    s = t["torn"]
    t.col[s], t.rough[s] = rgb(70, 62, 54) * (0.45 + noise(p[s], 14, 3, 9))[:, None], 0.9
    low = t["frame post grille sign"]
    dust = step(0.30, 0.02, z[low] + 0.2 * (noise(p[low], 7, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(118, 100, 74), 0.40 * dust * (1 - 0.6 * t.team[low]))
    if damaged and variant != "damaged":
        crack = fractures(p * (0.62, 1, 1)) * t["frame post"] * step(0.44, 0.54, noise(p, 1.9, 2, 32))
        # Fewer and longer ones in the plate, so that the sign can still be read.
        crack = np.maximum(crack, 0.9 * fractures(p * (0.80, 0.80, 0.80)) * step(0.42, 0.50, noise(p, 2.6, 2, 35)) * t["sign"])
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.005 * crack
        soot = np.zeros(len(p), np.float32)
        for cx, cz, r in ((-1.65, 0.75, 0.55), (0.85, 0.72, 0.85), (-0.35, 0.55, 0.32), (2.45, 0.62, 0.34), (-2.85, 0.85, 0.40)):
            d = np.hypot(x - cx, z - cz) + 0.45 * r * (noise(p, 6, 4, 33) - 0.5)
            soot = np.maximum(soot, step(r, r * 0.35, d))
        soot = soot * (1 - 0.55 * t["sign"])  # the sign stays recognisable
        t.col[:] = mix(t.col, rgb(24, 22, 21), 0.82 * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
