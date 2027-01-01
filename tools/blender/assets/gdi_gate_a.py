"""GDI gate, 3x1 cells, along X. After the original (GAGATE_A): a grille of upright slats in a striped frame of the
owner's colour, thinner at the top, that sinks into a slot between two concrete slabs. The slats are paint on one flat
panel and stand upright seen from the front (as the player asked), not in the picture of the game's camera. In the middle, on both faces, a round plate with GDI's sign is bolted to both rails. It stands in a row with gdi_wall."""
import math

NAME = "gdi_gate_a"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_gate_a_art.tres"
SIZE = {"": 1024, "damaged": 1024, "barrier": 1024, "barrier_damaged": 1024}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "damaged", "barrier", "barrier_damaged")
PARTS = ["slab", "rubble", "lip", "slot", "frame", "post", "grille", "torn", "sign"]
LENGTH, HEIGHT = 2.95, 1.15
RAIL, HEAD, POST = 0.17, round(HEIGHT - 0.15, 3), 2.76  # top of the lower rail, bottom of the upper rail, inner side of the end posts
SPACING = 2 * (POST - 0.05) / 39  # from slat to slat, 39 of them; one stands in the middle
SLAT = 0.31 * SPACING  # half the width of a slat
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
    """Plate on both faces: outline in (x, z) around its middle, counter-clockwise from the front, upright.
    back: also its rear side, where the grille behind it is broken away."""
    for s in (-1, 1):
        rings = [[(x, s * (half(SIGN_Z + z) + out), SIGN_Z + z) for x, z in outline[::-s]] for out in (-PANEL, SIGN_OUT)]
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
    for k in range(19, -20, -1):
        x = k * SPACING
        z = ceiling(x)
        if z > HEAD - 0.02:
            if line[-1][1] < HEAD:
                line.append((x + SPACING / 2, HEAD))
            continue
        if line[-1][1] == HEAD:
            line.append((x + SPACING / 2, HEAD))
        z += 0.13 * math.sin(k * 7.3)
        line += [(x + SLAT - 0.004, z - 0.03 * math.cos(k * 3.1)), (x - SLAT + 0.004, z + 0.04 * math.cos(k * 3.1)), (x - SPACING / 2, z - 0.10)]
    return line + [(-POST, HEAD)]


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
        # Splinters of concrete, flat and long ones, each lying on another side.
        for x, y, (l, w, h), turn, cut in ((-2.35, -0.62, (0.25, 0.15, 0.10), (7, -5, 20), 0.035), (-1.62, -0.56, (0.11, 0.07, 0.06), (-14, 9, 55), 0.02),
                                           (0.72, -0.58, (0.20, 0.17, 0.13), (12, 14, 35), 0.05), (0.98, -0.70, (0.15, 0.07, 0.045), (4, -11, 74), 0.02), (0.60, -0.73, (0.07, 0.06, 0.05), (20, 0, 10), 0.015),
                                           (0.95, 0.60, (0.23, 0.12, 0.09), (-9, 8, 15), 0.03), (-1.75, 0.62, (0.13, 0.12, 0.08), (15, -12, 50), 0.035), (-1.50, 0.70, (0.07, 0.05, 0.04), (0, 16, 80), 0.012)):
            with b.at(loc=(x, y, thick - 0.012), rot=turn):
                k = cut
                b.loft([[(-l / 2, -w / 2 + k, 0), (-l / 2 + 2 * k, -w / 2, 0), (l / 2, -w / 2, 0), (l / 2, w / 2 - 2 * k, 0), (l / 2 - k, w / 2, 0), (-l / 2, w / 2, 0)],
                        [(-l / 2 + k, -w / 2 + 2 * k, h), (-l / 2 + 2 * k, -w / 2 + k, h * 0.9), (l / 2 - 2 * k, -w / 2 + k, h * 0.7), (l / 2 - k, w / 2 - 2 * k, h * 0.75), (l / 2 - k, w / 2 - k, h * 0.8), (-l / 2 + k, w / 2 - k, h)]],
                       "rubble")


def shape(b, variant):
    if variant.startswith("barrier"):
        barrier(b, variant.endswith("damaged"))
    else:
        pad(b, variant == "damaged")


def paint_slab(t, damaged):
    """The slabs and the rubble on them, of the concrete of gdi_wall; ochre earth along the lane, dark where the gate rubs."""
    import gdi_wall as wall
    import materials as m
    from paint_lib import noise, step

    import numpy as np

    s = t["slab rubble"]
    wall.stone(t, s, 20, 3, 0)
    wall.broken_edges(t, s, 21, 0.8)
    p = t.p[s]
    lane = step(2.75, 2.1, np.abs(p[:, 0]) + 0.5 * (noise(p, 2.2, 3, 471) - 0.5))
    m.smudge(t, s, "stain", 0.66 * lane * step(0.34, 0.56, noise(p, (2.4, 5, 3), 4, 51)))
    m.smudge(t, s, "mud", 0.50 * lane * step(0.48, 0.66, noise(p, (3.4, 7, 3), 4, 472)))
    # Two worn lanes where vehicles drive over it.
    wheel = step(0.24, 0.10, np.abs(np.abs(p[:, 0] + 0.1 * (noise(p, 1.6, 2, 473) - 0.5)) - 0.62))
    m.darken(t, s, 7 * wheel * step(0.36, 0.60, noise(p, (9, 2, 9), 4, 474)))
    # Earth and grease along the slot and at the ends, where the slab meets the post of the next wall.
    slot = step(0.60, 0.42, np.abs(p[:, 1]) + 0.14 * (noise(p, 6, 4, 475) - 0.5))
    end = step(2.70, 2.98, np.abs(p[:, 0]) + 0.22 * (noise(p, 5, 4, 476) - 0.5)) * step(0.62, 0.40, np.abs(p[:, 1]))
    m.smudge(t, s, "soot", 0.46 * np.maximum(slot, 0.9 * end))
    if damaged:
        wall.shot(t, s, 3, None, t.p - np.stack([6 * (t.p[:, 0] / 6).round(), 0 * t.p[:, 1], 0 * t.p[:, 2]], 1).astype(np.float32))


def sign(t, s):
    """GDI's sign on its plate: gold fields on a dark disc in a steel rim with bolts, painted years ago. Reads the same way on both
    faces. Not in the owner's colour: gold stands out from the slats, and the rails show the owner."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m
    import numpy as np

    p, z = t.p[s], t.p[s, 2] - SIGN_Z
    x = p[:, 0] * np.where(p[:, 1] < 0, 1, -1)
    face = np.abs(t.n[s, 1]) > 0.8
    m.coat(t, s, "steel_dark", -4)
    m.retint(t, s, strong=0.6)
    r, turn = np.hypot(x, z), np.degrees(np.arctan2(z, x))
    bolt = np.hypot(r - 0.945 * SIGN_R, np.radians((turn + 22.5) % 45 - 22.5) * SIGN_R)
    m.darken(t, s, 16 * face * step(0.024, 0.016, bolt))
    t.h[s] += 0.004 * face * step(0.021, 0.014, bolt)
    size = 0.89 * 2 * SIGN_R
    u, v = 0.5 + x / size, 0.5 + z / size
    disc, fields = stamp(gdi_disc(), u, v) * face, stamp(gdi_emblem(), u, v) * face
    grain = (0.88 + 0.24 * noise(p, 30, 3, 6))[:, None]
    worn = 1 - 0.75 * step(0.63, 0.70, 0.7 * noise(p, 9, 4, 77) + 0.3 * noise(p, 34, 3, 79) + 0.05)
    t.col[s] = mix(t.col[s], m.P["machinery"] * 0.62 * grain, 0.95 * disc)
    t.col[s] = mix(t.col[s], m.P["gdi_light"] * 1.36 * grain * (0.82 + 0.30 * noise(p, 3.2, 4, 78))[:, None], fields * worn)
    t.metal[s] = mix(t.metal[s], 0.1, disc)
    t.h[s] += 0.003 * fields - 0.004 * disc


def paint_grille(t, s):
    """Upright slats of folded sheet in front of a dark ground, in paint and relief: every slat has a narrow lit side and a darker one with a
    hard fold between them, and its own tone. Old khaki and sand paint, some rubbed to grey steel. Wear sits in clusters on a few slats
    and at their ends; spread evenly over all of them it would look like timber."""
    import materials as m
    import materials_gdi as g
    from paint_lib import mix, noise, step

    import numpy as np

    p = t.p[s]
    x, y, z = p.T
    which = np.round(x / SPACING).astype(int)
    off = x - which * SPACING  # from the middle of the slat
    slat, fold = step(SLAT + 0.002, SLAT - 0.002, np.abs(off)), step(-0.36 * SLAT - 0.002, -0.36 * SLAT + 0.002, off)
    m.coat(t, s, "gdi_sand", 30)
    m.retint(t, s, 9, strong=0.52)
    # Its own tone and hue: dull ochre, sand, bare grey. The same number never comes twice in a row.
    luck = np.random.default_rng(12).permutation(np.tile(np.arange(5), 9))
    for i in range(1, len(luck)):
        if luck[i] == luck[i - 1]:
            luck[i] = (luck[i] + 2) % 5
    kind = luck[np.clip(which + 22, 0, 44)]
    m.darken(t, s, np.array((0.0, 3.0, -2.0, -2.0, 1.0))[kind])
    m.smudge(t, s, "gdi_light", 0.48 * (kind == 1))
    m.smudge(t, s, "steel", 0.66 * (kind == 3) + 0.34 * (kind == 0))
    own = np.stack([which * 3.7, y, z], 1).astype(np.float32)
    # Nine slats have lost paint: a field at the foot or the head, chips and pits round it.
    old = np.isin(which, (-16, -15, -9, -5, 6, 7, 11, 16, 18))
    end = step(0.42, 0.24, z) + step(HEAD - 0.22, HEAD - 0.08, z)
    bare = old * step(0.60, 0.63, 0.7 * noise(own, 4.2, 3, 53) + 0.3 * noise(p, 26, 3, 54) + 0.16 * end)
    clean = t.col[s].copy()
    g.hull_wear(t, s, 56, 0 * z + 0.6, 0.9)
    t.col[s] = mix(clean, t.col[s], old * step(0.50, 0.58, noise(own, 3.4, 3, 60) + 0.12 * end))
    m.smudge(t, s, "steel_dark", 0.70 * bare)
    climb = z + 0.24 * (noise(own, 5.5, 4, 57) - 0.5)
    m.smudge(t, s, "mud", 0.34 * step(0.44, 0.18, climb))
    m.smudge(t, s, "soot", 0.20 * step(HEAD - 0.16, HEAD - 0.02, z + 0.14 * (noise(own, 6, 3, 58) - 0.5)))
    # Rust has run down from the upper rail.
    for at, long, wide in ((-2.31, 0.46, 0.016), (-1.10, 0.30, 0.013), (-0.82, 0.62, 0.018), (0.93, 0.38, 0.014), (1.32, 0.55, 0.017), (2.18, 0.34, 0.014)):
        wave = 0.012 * (noise(np.stack([z, 0 * z + at, 0 * z], 1).astype(np.float32), 7, 2, 61) - 0.5)
        m.smudge(t, s, "rust", 0.42 * step(wide, 0.4 * wide, np.abs(x - at - wave)) * step(HEAD - long, HEAD - 0.3 * long, z))
    # The same side of every fold catches the light. In gdi_gate_b the player sees the other face.
    lit = m.shade(t.col[s], np.where(fold > 0.5, 0.0, 10.0))
    ground = np.broadcast_to(m.P["machinery"] * 0.62, lit.shape) * (0.75 + 0.5 * noise(p, 12, 3, 59))[:, None]
    ground = m.shade(ground, 9.0 * (y < 0))
    t.col[s] = mix(ground, lit, slat)
    t.rough[s], t.metal[s] = 0.85 + (t.rough[s] - 0.85) * slat, t.metal[s] * slat
    t.h[s] += 0.012 * step(SLAT + 0.003, SLAT - 0.004, np.abs(off)) + 0.005 * step(SLAT, 0.36 * SLAT, np.abs(off + 0.36 * SLAT))


def paint(t, variant, other=False):
    """other: for gdi_gate_b, where the player sees the other face, and the end at +X stands in the light instead of in the shade."""
    import gdi_wall as wall
    import materials as m
    import materials_gdi as g
    from paint_lib import mix, noise, step

    import numpy as np

    damaged = variant.endswith("damaged")
    p, n = t.p, t.n
    x, y, z = p.T
    if t["slab"].any():
        paint_slab(t, variant == "damaged")
        m.coat(t, t["lip"], "steel_dark", -8)
        m.smudge(t, t["lip"], "mud", 0.55 * step(0.40, 0.62, noise(p[t["lip"]], 5, 4, 477)))
        m.contact(t, t["slab rubble lip"], 0.5)
        s = t["slot"]
        t.col[s], t.rough[s] = 0.75 * m.P["gap"], 0.95
        return
    # Frame in the owner's colour with black stripes on the rails.
    s = t["frame post"]
    m.coat(t, s, "team", 6)
    s = t["frame"] & (np.abs(n[:, 0]) < 0.7)
    # Diagonals that run on from the front over the top to the back.
    # The ledge of the lower rail, where the grille stands, goes on from either side.
    top, low, back = np.abs(n[s, 2]) > 0.75, z[s] < 0.5, 2 * HEIGHT + 2 * half(HEIGHT)
    along = x[s] + np.select([top & low & (y[s] < 0), top & low, top, y[s] < 0],
                             [y[s] + half(RAIL) + RAIL, back - RAIL - half(RAIL) + y[s], y[s] + half(HEIGHT) + HEIGHT, z[s]], back - z[s])
    dark = step(-0.010, 0.010, np.abs((along / 0.24) % 1 - 0.5) * 0.24 - 0.062)
    dark = dark * (1 - 0.85 * step(0.61, 0.66, 0.7 * noise(p[s], 5.5, 4, 52) + 0.3 * noise(p[s], 30, 3, 50)))
    t.col[s] = mix(t.col[s], m.P["machinery"] * 0.62, dark)
    t.team[s] *= 1 - dark
    s = t["frame post"]
    clean = t.col[s].copy()
    g.hull_wear(t, s, 60, step(0.8, 0.1, z[s]), 0.6)
    m.weathered(t, s, 0.16)
    m.flakes(t, s, "used", None, 0.75, 0.5)
    g.nicks(t, s, 61, 1.2)
    climb = z[s] + 0.20 * (noise(p[s], 6, 4, 62) - 0.5)
    m.smudge(t, s, "mud", 0.46 * step(0.22, 0.03, climb))
    end = n[s, 0] > 0.7
    if other:
        t.col[s] = mix(t.col[s], clean, 0.6 * end)
    if t["grille"].any():
        paint_grille(t, t["grille"])
    if t["sign"].any():
        sign(t, t["sign"])
        s = t["sign"]
        g.hull_wear(t, s, 63, 0 * z[s] + 0.5, 0.7)
        m.smudge(t, s, "stain", 0.30 * step(0.52, 0.68, noise(p[s], 5, 4, 64)))
    s = t["frame post grille sign"]
    wall.calm(t, s)
    m.contact(t, s, 0.4)
    m.finish(t, s, 0.45)
    t.metal[s] = np.minimum(t.metal[s], 0.3)
    # In gdi_gate_b the player sees the other face, and it stands in the shade there.
    m.darken(t, s, -5 * step(0.3, 0.7, n[s, 1]))
    if other and t["grille"].any():
        m.darken(t, t["grille"], 13 * step(0.3, 0.7, n[t["grille"], 1]))  # the sprite's slats are dull on this side
    s = t["frame post"] & (n[:, 0] > 0.7)
    m.darken(t, s, -12 if other else 8)
    s = t["torn"]
    if s.any():
        # Dark inside, the torn rims of the sheet a little lighter and rusty in places.
        m.coat(t, s, "machinery", -9)
        rim = step(0.030, 0.0, m.edge_distance(t)[s] + 0.022 * (noise(p[s], 17, 3, 68) - 0.5))
        m.darken(t, s, -14 * rim)
        m.smudge(t, s, "rust", 0.30 * rim * step(0.46, 0.62, noise(p[s], 9, 4, 65)))
        t.metal[s] = 0
    if damaged:
        paint_breaks(t)


def paint_breaks(t):
    """Soot round the gaps in the top, holes of splinters, cracks. The owner's colour and the sign stay readable."""
    import gdi_wall as wall
    import materials as m
    from paint_lib import noise, step

    import numpy as np

    p = t.p
    x, y, z = p.T
    whole = t["frame post grille sign"]
    s = t["frame post sign"]  # rips that run from the gaps
    edge = np.random.default_rng(32).permutation(np.flatnonzero(wall.weights(t, s) < 0.02))[:400]
    crack = wall.rifts(t, s, wall.apart(p[s], edge, 0.40), 32, 0.30, 0.009)
    m.darken(t, s, 24 * crack)
    t.h[s] -= 0.005 * crack
    soot = np.zeros(len(p), np.float32)
    for cx, cz, r in ((-1.65, 0.80, 0.42), (0.85, 0.80, 0.62), (2.45, 0.62, 0.26), (-2.85, 0.90, 0.34)):
        d = np.hypot(x - cx, z - cz) + 0.9 * r * (noise(p, 5, 4, 33) - 0.5) + 0.8 * r * (noise(p, 15, 4, 34) - 0.5)
        soot = np.maximum(soot, step(r, r * 0.45, d))
    m.smudge(t, whole, "soot", (0.80 * soot * (1 - 0.45 * t["sign"]))[whole])
    # Splinters went through the slats: small holes with a bent, paler rim.
    s = t["grille"]
    rng = np.random.default_rng(66)
    for hx, hz in zip(rng.uniform(-2.5, 2.6, 13), rng.uniform(0.28, 0.80, 13)):
        r = rng.uniform(0.022, 0.050)
        for side in (-1, 1):
            d = np.hypot(x[s] - side * hx, z[s] - hz) + 0.02 * (noise(p[s], 24, 3, 67) - 0.5) + (np.sign(y[s]) != side) * 9
            m.darken(t, s, 45 * step(r, 0.75 * r, d) - 7 * step(1.5 * r, 1.1 * r, d) * step(r, 1.1 * r, d))
            t.h[s] -= 0.01 * step(r, 0.6 * r, d)
