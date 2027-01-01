"""Materials of Nod, on top of materials.py: dark plates, olive dust, real black, worn team paint, hoses, flues, concrete.

Made for the Nod power plant and measured in the game; every function says what it should give there (L, C, hue). None of them knows a building:
places come in as arguments, in metres. Order: these, then materials.finish() for everything but slabs, team parts and what is black, then
nod_black() and nod_slot(). `sel` is a selection of texels, as in materials.py."""
import math


def nod_plates(t, sel, u, v, joints, levels=(), base=-6.0, tone=2.5, seed=0):
    """The dark skin of a Nod building: panels that run along the form, barely apart in tone, with few long seams. u: across the form in
    metres; joints: where a panel ends, in u, empty for one skin without any seam; levels: (first panel, last panel, v) of the few seams across, which meet them as a T.
    In the game: L 34, C 3, hue 97 on the lit front, L 22 to 23, C 5, hue 86 on the shaded side."""
    import materials as m
    import numpy as np

    joints = np.asarray(joints, np.float32)
    panel, index = np.searchsorted(joints, u), np.flatnonzero(sel)
    near = np.min(np.abs(u[:, None] - joints), axis=1, initial=9.0)
    part = np.zeros(len(u), int)
    for a, c, at in levels:
        inside = (panel >= a) & (panel <= c)
        near = np.where(inside, np.minimum(near, np.abs(v - at)), near)
        part += inside & (v > at)
    for i in np.unique(panel):
        for k in np.unique(part[panel == i]):
            one = np.zeros(len(sel), bool)
            one[index[(panel == i) & (part == k)]] = True
            m.coat(t, one, "nod_main", base + tone * (2 * (((i * 0.618 + k * 0.38) % 1)) - 1), seed + i + 9 * k)
    m.seam(t, sel, near, "wall")
    t.h[sel] *= 0.4  # else the seams catch the light as pale lines
    return near


def nod_grime(t, sel, across, down, k=1.0, seed=0, broad=0.0):
    """What lies on Nod's dark steel instead of rust: a little olive and ochre dust in the pores, long narrow streaks along the form.
    across, down: metres across the form and along it, so that streaks run towards the ground also on cones. broad: L up and down of wide
    soft streaks where a large skin has no seams: 4 to 6. The patches of the paint below them add 6 or 7 L up and down, so look at the lit side
    and try another seed, here and in nod_plates(), if a dark one lies in its middle; above 6 the two together look like a stain or a burn.
    In the game, on nod_plates: C 3 in the light and 5 in the shade, hue 86 to 97; more is an olive cast."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    m.retint(t, sel, to=(270, 1.5), w=0.8)  # the sun of the game adds the yellow
    q = np.stack([across, down, down * 0], 1).astype(np.float32)
    field = step(0.38, 0.62, noise(q, (1.5, 1.1, 1), 3, 200 + seed))
    if broad:
        wave = across + 0.10 * (noise(q, (1.2, 1.6, 1), 3, 205 + seed) - 0.5)
        run = np.stack([wave, down, down * 0], 1).astype(np.float32)  # both noises are long along the form: a round one leaves blots
        lane = 0.6 * noise(run, (3.4, 0.42, 1), 3, 206 + seed) + 0.4 * noise(run, (8.0, 0.5, 1), 3, 207 + seed)
        m.darken(t, sel, broad * (step(0.50, 0.64, lane) - step(0.48, 0.34, lane)))
        m.smudge(t, sel, "stain", 0.03 * broad * step(0.50, 0.66, noise(q, (5.5, 1.1, 1), 4, 208 + seed)))
    m.smudge(t, sel, "gdi_olive", 0.12 * k * step(0.47, 0.66, noise(q, (10, 3.2, 1), 4, 201 + seed)) * field)
    m.smudge(t, sel, "stain", 0.28 * k * step(0.60, 0.68, noise(q, (26, 15, 1), 3, 202 + seed)) * field)
    m.smudge(t, sel, "gap", 0.38 * k * step(0.50, 0.72, noise(q, (7.5, 0.7, 1), 4, 203 + seed)))
    m.darken(t, sel, -5 * k * step(0.56, 0.70, noise(q, (13, 1.0, 1), 4, 204 + seed)))


def nod_black(t, sel, w=1.0):
    """Nod's black: bands, slots, undersides, openings; not for large outer faces that must show their form, there nod_steel() in "machinery".
    The sky lifts black paint by 10 L or more, so this one also takes the light away in the occlusion map and is half metal. w: weight per texel. After finish(). In the game: L 1 to 7, C 0 to 2 (no hue)."""
    import numpy as np

    from paint_lib import mix, rgb, step

    w = np.broadcast_to(np.float32(w), (int(sel.sum()),))
    t.col[sel] = mix(t.col[sel], rgb(5, 5, 6), np.minimum(1, 2.5 * w))
    t.team[sel] *= 1 - step(0.5, 1.0, w)  # ends where it is dark already, else a pale fringe shows
    t.metal[sel] = mix(t.metal[sel], np.float32(0.5), w)  # black metal mirrors nothing: 1 is a hole without form, 0 a dark grey
    t.rough[sel] = mix(t.rough[sel], np.float32(0.97), w)
    t.ao[sel] = mix(t.ao[sel], np.minimum(t.ao[sel], 0.12), w)


def nod_slot(t, sel, off, along, half=0.045, deep=0.012):
    """Black upright slot; off: metres from its middle line, along: distance to its nearer end, positive inside. After finish().
    In the game: L 5 to 13, C 1 to 2 (no hue)."""
    from paint_lib import step

    w = step(half, half - 0.010, abs(off)) * step(-0.005, 0.005, along)
    nod_black(t, sel, w)
    t.h[sel] -= deep * w


def nod_team(t, sel, tone=41.0, bites=1.0, seed=0, low=None):
    """Blades, collars and ribs in the owner's colour, the brightest paint of the building, on old steel: faded fields, scratches in clusters, dirt
    runs, short ragged chips in some places of the edges, never a line along them. Keep finish(), foot() and weathered() away from it. bites: how
    many chips, 0 to 2; low: metres above what the part stands on, for the dust at its foot. The hue is the owner's: every tone here is neutral.
    The owner's colour takes away half of every step of L and more, so they are large here. In the game with a red owner:
    L 45 to 47, C 67 to 71 on tops and collars, L 27 to 31, C 49 to 55 on sides. Few scratches in few clusters: more of them look like marble."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel] = 0, np.clip(t.rough[sel] + 0.16, 0.42, 0.8)
    t.ao[sel] = np.maximum(t.ao[sel], 0.85)  # else blades that stand in a corner lose the owner's colour
    p, d = t.p[sel], m.edge_distance(t)[sel]
    n = np.abs(t.n[sel])
    u = np.where((n[:, 0] > n[:, 1]) & (n[:, 2] < 0.6), p[:, 1], p[:, 0])  # like flat(), but slopes count as tops: less stretched
    v = np.where(n[:, 2] < 0.6, p[:, 2], p[:, 1])
    side = step(0.8, 0.5, np.abs(t.n[sel, 2]))
    # Faded fields with ragged borders, fine scuffs, and rain that has run down the sides.
    fade = 9 * step(0.47, 0.55, noise(p, 3.1, 5, 260 + seed)) + 8 * step(0.53, 0.60, noise(p, 5.5, 5, 263 + seed))
    fade += (22 + 12 * side) * (noise(p, 22, 3, 264 + seed) - 0.5) + 16 * (noise(p, 52, 2, 268 + seed) - 0.5) + 12 * step(0.55, 0.66, noise(p, 15, 4, 265 + seed))
    fade += side * 13 * step(0.54, 0.64, noise(p, (17, 17, 1.6), 3, 266 + seed)) * step(0.42, 0.58, noise(p, 2.4, 2, 267 + seed))
    # Scratches: short, thin, in clusters that each have their own direction; the deepest go down to the steel.
    deep, gone, pale = np.zeros((3, len(p)), np.float32)  # dark, and without the owner's colour: a texel further in, else a pale fringe shows
    for i, turned in enumerate((0.35, 1.0, 2.5)):
        c, k = math.cos(turned), math.sin(turned)
        q = np.stack([(u * c + v * k) * 5.5, (v * c - u * k) * 74, u * 0 + 7 * i], 1).astype(np.float32)
        crowd = step(0.60, 0.70, noise(p, 2.7, 3, 270 + i + seed))
        cut = noise(q, 1.0, 2, 274 + i + seed)
        fade += 13 * crowd * step(0.62, 0.70, cut) - 9 * crowd * step(0.36, 0.30, cut)
        deep = np.maximum(deep, crowd * step(0.75, 0.80, cut))
        gone = np.maximum(gone, crowd * step(0.82, 0.87, cut))
        pale = np.maximum(pale, step(0.60, 0.70, noise(p, 2.9, 3, 290 + i + seed) + 0.06 * side) * step(0.30, 0.24, cut))
    m.darken(t, sel, fade * (0.72 + 0.5 * side))
    # Chips down to dark steel: at the edges where a cluster lies, small, longer than high, each with its own ragged border.
    q = np.stack([u, v, u * 0], 1).astype(np.float32) + 0.03 * np.stack([noise(p, 14, 3, 280 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    near = step(0.055, 0.0, d) * step(0.46, 0.58, noise(p, 2.9, 3, 283 + seed))
    chip = 0.56 * noise(q, (15, 24, 1), 5, 284 + seed) + 0.44 * noise(q, (42, 60, 1), 2, 285 + seed) + 0.175 * near - 0.013 + 0.045 * (bites - 1)
    bare = np.maximum(step(0.640, 0.675, chip), deep)
    t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -15 + 14 * (noise(p, 26, 3, 286) - 0.5)), bare)
    # Fresh scratches only reach the pale primer: they carry the detail where the owner's colour is dark.
    pale = pale * (1 - bare) * (0.15 + 0.25 * side)
    t.col[sel] = mix(t.col[sel], m.P["steel_dark"], pale)
    t.team[sel] = 1 - np.maximum(np.maximum(step(0.690, 0.725, chip), gone), pale)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), bare)
    t.h[sel] -= 0.002 * bare
    if low is not None:
        w = 0.45 * step(0.13, 0.0, low + 0.16 * (noise(p, 9, 4, 287) - 0.5)) * (0.4 + 0.6 * step(0.38, 0.6, noise(p, 5, 3, 288)))
        t.col[sel] = mix(t.col[sel], rgb(70, 64, 54), w)
        t.rough[sel] = mix(t.rough[sel], np.float32(0.9), w)


def nod_steel(t, sel, name="machinery", tone=-6.0, dust=1.0, gloss=0.42):
    """Pipes, housings and frames: neutral dark steel, matt grey dust in ragged fields, bare only where it is rubbed. As paint, not as metal:
    bare metal mirrors the brown ground and looks like wood. name, tone: the paint of the part. In the game:
    pipes L 23, C 2, hue 99; the lightest parts ("nod_panel", 18) stay at or below L 50, C 2: more reads as white. Housings: nod_casing()."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    m.coat(t, sel, name, tone)
    m.retint(t, sel, to=(275, 2.0))
    p = t.p[sel]
    t.rough[sel] = np.clip(gloss + 0.3 * (noise(p, 5.0, 3, 213) - 0.5), 0.25, 0.9)
    t.metal[sel] = 0
    field = step(0.47, 0.60, noise(p, 3.6, 4, 211))
    m.darken(t, sel, dust * (5 * step(0.50, 0.62, noise(p, 5.0, 4, 210)) - 5 * field))
    m.rubbed(t, sel)


LILAC = (150, 150, 172)  # the cool grey-lilac of Nod's concrete and of the bare metal beside it, as in the sprites


def _shaded(t, sel, k=0.45):
    """The part of the baked shadow that lies in the colour; for paint that does not go through finish()."""
    t.col[sel] *= 1 - k * (1 - t.ao[sel])[:, None]


def nod_bare(t, sel, shade=1.0, rust=0.0, name=None):
    """Cool bare metal, or with name="pipe" brown burnt pipe; worn pale at the edges. rust: strength of the red-brown patches. Without
    finish(). In the game: metal L 43, C 6, hue 315; pipe L 33, C 12, hue 73."""
    from paint_lib import RUST, metal, mix, noise, rgb, step

    if name == "pipe":
        metal(t, sel, rgb(74, 60, 44) * shade, 1.0, 0.6, 0.5)
    else:
        metal(t, sel, rgb(*LILAC) * shade, 1.0, 0.5, 0.45)
    if rust:
        t.col[sel] = mix(t.col[sel], RUST, rust * step(0.55, 0.72, noise(t.p[sel], 7, 4, 10)))
    _shaded(t, sel)


def nod_casing(t, sel, up, low, high):
    """Machine housings: cool blue-grey metal with slats across the whole width, so that the sides look ribbed. up: metres above the ground;
    the slats lie between low and high. Without finish(). In the game: L 40 to 43, C 3 to 6, hue 305 to 330; slats L 20."""
    import numpy as np
    from paint_lib import line, metal, rgb

    metal(t, sel, rgb(*LILAC) * 0.80, 0.9, 0.6, 0.4)
    slat = line(up - low, 0.055, 0.024) * (up > low) * (up < high) * (np.abs(t.n[sel, 2]) < 0.5)
    t.col[sel] *= 1 - 0.6 * slat[:, None]
    t.h[sel] -= 0.010 * slat
    _shaded(t, sel)


def nod_hose(t, sel, along, pitch=0.075):
    """Thick ribbed hose, dark blue-grey; its round ribs catch the light. along: metres from its beginning. Without finish().
    In the game: L 25, C 1, from 14 between the ribs to 37 on them."""
    import numpy as np
    from paint_lib import metal, rgb, step

    metal(t, sel, rgb(46, 46, 54), 0.4, 0.7, 0.1)
    rib = 0.5 + 0.5 * np.cos(along / pitch * math.tau)
    t.col[sel] *= (0.35 + step(0.25, 0.75, rib))[:, None]
    t.h[sel] += 0.014 * rib
    _shaded(t, sel)


def nod_flue(t, sel, down, seed=0):
    """Inside of chimneys and mouths: burnt sheet, one dark grey all the way down, soot at the rim; down: metres below the rim.
    In the game: L 25 on the wall towards the camera, L 32 on the others, C 2, hue 67 to 109."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    m.coat(t, sel, "nod_dark", 6, seed)
    m.retint(t, sel, to=(275, 1.5))
    t.metal[sel], t.rough[sel], t.ao[sel] = 0, 0.85, np.maximum(t.ao[sel], 0.7)
    p = t.p[sel]
    m.smudge(t, sel, "gap", 0.75 * step(0.24, 0.03, down + 0.16 * (noise(p, 6, 4, 231) - 0.5)))
    m.smudge(t, sel, "gap", 0.35 * step(0.50, 0.68, noise(p * np.array((1, 1, 0.25), np.float32), 7, 4, 230)))


def nod_slab(t, sel, rim, lee, joints=None, stains=1.0, warm=False):
    """Nod's concrete: cool grey-lilac clouds, strong ochre stains at the rim and where water stands, a pitted rim worn pale. The player chose
    this look, with its soft joints, over plain concrete. rim: metres to the outer edge; lee: metres to the foot of what stands on it;
    joints: metres to the nearest joint, None for a slab without any. Without finish(). In the game:
    L 62, C 9, hue 301; stains L 62 to 66, C 25, hue 82. warm: sandy concrete, where sprite or render show it (Hand of Nod, war factory):
    aims at L 58, C 12, hue 88; darken() it where the original is darker."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    fine = noise(p, 30, 3, 6)
    low, high, gap, worn = ((132, 124, 102), (178, 167, 140), (62, 58, 48), (204, 197, 177)) if warm else ((122, 122, 142), (172, 172, 196), (66, 64, 70), (206, 206, 218))
    c = mix(rgb(*low), rgb(*high), noise(p, 2.4, 5, 5))
    where = 0.35 + 0.65 * np.maximum(step(0.40, 0.10, rim), step(0.35, 0.05, lee))
    stain = stains * where * step(0.50, 0.64, noise(p * np.array((1, 1, 0.4), np.float32), 3.6, 5, 7))
    c = mix(c, rgb(158, 128, 62), 0.85 * stain)
    c = mix(c, rgb(112, 106, 88), 0.55 * step(0.55, 0.72, noise(p, 7, 4, 8)))
    c = mix(c, rgb(*gap), 0.6 * step(0.16, 0.0, lee + 0.1 * (fine - 0.5)))
    c = c * (0.86 + 0.28 * fine[:, None])
    c = mix(c, rgb(*worn), 0.55 * np.maximum(step(0.065, 0.045, rim), t.edge[sel]) * step(0.35, 0.6, fine))
    groove = 0.0 if joints is None else step(0.014, 0.006, joints)
    t.col[sel] = c * (1 - 0.42 * groove * np.ones(len(p)))[:, None]
    t.rough[sel] = 0.55 + 0.3 * stain
    t.metal[sel] = (0.1 if warm else 0.35) * (1 - 0.7 * stain)  # metal takes the blue of the sky
    t.h[sel] += 0.002 * fine - 0.004 * groove
    _shaded(t, sel)


def nod_grille(t, sel, u, v, long=0.13, wide=0.19):
    """Small dark grille without a frame, let into a slab; u: metres along its slits, v: across them, both from its middle."""
    import numpy as np
    from paint_lib import line, mix, rgb, step

    w = line(v, 0.095, 0.045) * step(wide, wide - 0.006, np.abs(v)) * step(long, long - 0.006, np.abs(u))
    t.col[sel] = mix(t.col[sel], rgb(18, 18, 24), 0.9 * w)
    t.h[sel] -= 0.014 * w


def unround(t, reach=0.03):
    """Takes the baked rounding of edges out of the normal map where two parts meet: there it draws a dashed light line, and finish() a
    dark one that the buildup shows before the other part stands there."""
    from scipy.spatial import cKDTree

    import numpy as np

    c = np.flatnonzero(t.bend > 0.02)
    met = np.zeros(len(c), bool)
    for i in np.unique(t.part[c]):
        one = t.part[c] == i
        if not one.all():
            d, _ = cKDTree(t.p[c[~one]][::2]).query(t.p[c[one]], distance_upper_bound=reach, workers=8)
            met[one] = d < reach
    tan = t.tan[t.on]
    tan[c[met]] = 0, 0, 1
    t.tan[t.on] = tan
    t.edge[c[met]] = t.bend[c[met]] = 0


def crack_lines(q, lines, wide):
    """1 on broken lines through the given points, 0 beside them; q: places in the plane of the lines, metres."""
    import numpy as np
    from paint_lib import step

    out = np.zeros(len(q), np.float32)
    for line in lines:
        total = max(1, len(line) - 1)
        for i, (a, c) in enumerate(zip(line, line[1:])):
            a, c = np.array(a), np.array(c)
            k = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
            w = wide * (1 - 0.7 * (i + k) / total)
            out = np.maximum(out, step(w, 0.45 * w, np.linalg.norm(q - a - k[:, None] * (c - a), axis=1)))
    return out


def nod_lamellae(t, sel, across, along, pitch=0.085, gap=0.022, tone=0.0, seed=0, lit=1.0, wave=1.0):
    """Nod's living armour, as on Westwood's Hand: long, nearly parallel steel plates with thin sharp black gaps. Gaps end square, now and then
    one is missing (a plate of double width) or a short one stands between two others; one edge of the plates is worn light, in pieces.
    across, along: metres across the plates and along them, from any plane or round form; pitch: from gap to gap; gap: its width; tone: L up or
    down; lit: side of the light edge, 1 or -1; wave: how much they wander. Before finish(); nod_black() after it, with what this returns
    (1 in a gap). In the game with tone -23: L 14 / 22 / 32 (10th, 50th, 90th percentile), C 1 to 4."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    def field(fx, fy, octaves, k):
        return noise(np.stack([across * fx, along * fy, across * 0 + 1.7 * k], 1).astype(np.float32), 1.0, octaves, 300 + seed + k)

    def dice(*keys):
        return np.modf(np.abs(np.sin(sum(k * f for k, f in zip(keys, (12.9898, 78.233, 37.719))) + seed)) * 43758.5453)[0]

    u = (across + wave * (0.10 * (field(1.1, 0.8, 2, 1) - 0.5) + 0.03 * (field(3.0, 2.4, 2, 2) - 0.5))) / pitch
    out = np.zeros(len(u), np.float32)
    light = np.zeros(len(u), np.float32)
    for shift, key in ((0.0, 0.0), (0.5, 7.0)):  # the gaps between the plates, then the short ones within a plate
        k = np.floor(u + 0.5 + shift)
        far = (u + shift - k - 0.22 * (dice(k, key) - 0.5)) * pitch  # metres to the middle of the gap, with its sign
        long = 0.42 + 0.50 * dice(k, key + 1) if key == 0 else 0.34 + 0.2 * dice(k, key + 1)
        way = along / long + 9 * dice(k, key + 2)
        piece, inside = np.floor(way), np.modf(way - np.floor(way))[0] * long
        lot = dice(k, piece, key + 3)
        if key == 0:
            half = gap / 2 * np.select([lot < 0.20, lot > 0.80], [0.0, 1.55], 0.85 + 0.3 * dice(k, piece, 5))
            ends = 1.0
        else:
            half, ends = gap / 2 * 0.8 * (lot > 0.80), step(0.0, 0.006, inside) * step(0.62 * long, 0.62 * long - 0.006, inside)
        out = np.maximum(out, step(half + 0.004, half - 0.004, np.abs(far)) * (half > 0) * ends)
        beside = lit * far - half
        light = np.maximum(light, step(0.001, 0.005, beside) * step(0.018, 0.011, beside) * (half > 0) * ends)
    cell = np.floor(u)
    plate = np.floor(along / 0.62 + 3 * dice(cell, 11.0))
    own = dice(cell, plate, 4.0)
    m.coat(t, sel, "nod_main", tone, seed)
    m.retint(t, sel, to=(80, 1.2))
    m.darken(t, sel, 7 - 14 * own ** 1.3)
    m.darken(t, sel, 5 * (0.5 - field(26, 3.0, 3, 4)))  # brushed along
    worn = step(0.40, 0.54, field(3.0, 5.0, 3, 5)) * (0.7 + 0.6 * (field(30, 9, 2, 6) - 0.5))
    m.darken(t, sel, -13 * light * worn * (1 - out))
    t.h[sel] -= 0.007 * out
    t.rough[sel] = np.maximum(t.rough[sel], 0.60)
    return out


def calm_red(t, sel, tone, spots=(), seed=0, low=None, cloud=3.0):
    """The owner's colour as on Westwood's renders of Nod: calm and dark, a thin light on the upper edges, no scratches but for those in a few
    named places. The hue is the owner's, so every tone is neutral. spots: (x, y, z, radius) of clusters of scratches and chips; low: metres above
    what the part stands on, for dust at its foot; cloud: L of the wide soft fields."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    p, up = t.p[sel], t.n[sel, 2]
    t.metal[sel], t.rough[sel] = 0, np.clip(0.52 + 0.14 * (noise(p, 3, 3, 261 + seed) - 0.5), 0.4, 0.8)
    t.ao[sel] = np.maximum(t.ao[sel], 0.80)
    by = 2 * cloud * (noise(p, 1.6, 2, 262 + seed) - 0.5) + 5 * (noise(p, 45, 2, 268 + seed) - 0.5)
    edge = t.edge[sel] * step(0.10, 0.45, up)
    by -= 8 * step(0.20, 0.55, edge) * step(0.34, 0.56, noise(p, 4.0, 3, 269 + seed))
    near = np.zeros(len(p), np.float32)
    for cx, cy, cz, r in spots:
        near = np.maximum(near, step(1.0, 0.45, np.linalg.norm(p - np.array((cx, cy, cz), np.float32), axis=1) / r + 0.5 * (noise(p, 9, 3, 270) - 0.5)))
    if near.any():
        q = np.stack([(p[:, 0] + 0.6 * p[:, 2]) * 7, (p[:, 1] - 0.8 * p[:, 2]) * 60, p[:, 0] * 6], 1).astype(np.float32)
        cut = near * step(0.62, 0.68, noise(q, 1.0, 2, 274 + seed))
        chip = near * step(0.645, 0.675, 0.7 * noise(p, 17, 4, 275 + seed) + 0.3 * noise(p, 48, 2, 276) + 0.10 * step(0.05, 0.0, m.edge_distance(t)[sel]))
        by -= 9 * cut * (1 - chip)
    m.darken(t, sel, by)
    if near.any():
        t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -15), chip)
        t.team[sel] = 1 - step(0.75, 1.0, chip)  # ends where the chip is dark already, else a pale fringe shows
        t.rough[sel] = mix(t.rough[sel], np.float32(0.8), chip)
        t.h[sel] -= 0.002 * chip
    if low is not None:
        w = 0.40 * step(0.13, 0.0, low + 0.16 * (noise(p, 9, 4, 287) - 0.5)) * (0.4 + 0.6 * step(0.38, 0.6, noise(p, 5, 3, 288)))
        t.col[sel] = mix(t.col[sel], rgb(70, 64, 54), w)
        t.rough[sel] = mix(t.rough[sel], np.float32(0.9), w)
