"""Materials of Nod, on top of materials.py: dark plates, olive dust, real black, worn team paint, hoses, flues, concrete.

Made for the Nod power plant and measured in the game; every function says what it should give there (L, C, hue). None of them knows a building:
places come in as arguments, in metres. Order: these, then materials.finish() for everything but slabs, team parts and what is black, then
nod_black() and nod_slot(). `sel` is a selection of texels, as in materials.py."""
import math


def nod_plates(t, sel, u, v, joints, levels=(), base=-6.0, tone=2.5, seed=0):
    """The dark skin of a Nod building: panels that run along the form, barely apart in tone, with few long seams. u: across the form in
    metres; joints: where a panel ends, in u; levels: (first panel, last panel, v) of the few seams across, which meet them as a T.
    In the game: L 34, C 3, hue 97 on the lit front, L 22 to 23, C 5, hue 86 on the shaded side."""
    import materials as m
    import numpy as np

    joints = np.asarray(joints, np.float32)
    panel, index = np.searchsorted(joints, u), np.flatnonzero(sel)
    near = np.min(np.abs(u[:, None] - joints), axis=1)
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


def nod_grime(t, sel, across, down, k=1.0, seed=0):
    """What lies on Nod's dark steel instead of rust: a little olive and ochre dust in the pores, long narrow streaks along the form.
    across, down: metres across the form and along it, so that streaks run towards the ground also on cones.
    In the game, on nod_plates: C 3 in the light and 5 in the shade, hue 86 to 97; more is an olive cast."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    m.retint(t, sel, to=(270, 1.5), w=0.8)  # the sun of the game adds the yellow
    q = np.stack([across, down, down * 0], 1).astype(np.float32)
    field = step(0.38, 0.62, noise(q, (1.5, 1.1, 1), 3, 200 + seed))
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
    pipes L 23, C 2, hue 99; the lightest parts, housings ("nod_panel", 18), stay at or below L 50, C 2: more reads as white."""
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


def nod_hose(t, sel, along, pitch=0.095):
    """Ribbed rubber hose, black, with a narrow worn light on the crest of its ribs; along: metres from its beginning.
    In the game: L 23, C 3, hue 86 in the light, L 13, C 4, hue 82 below, both with the lights of the ribs."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    m.coat(t, sel, "rubber", -9)
    m.retint(t, sel, to=(270, 1.0))
    rib = 0.5 + 0.5 * np.cos(along / pitch * math.tau)
    crest = step(0.86, 0.98, rib) * step(-0.1, 0.5, t.n[sel, 2]) * (0.35 + 0.65 * step(0.40, 0.60, noise(t.p[sel], 5, 3, 220)))
    t.col[sel] = mix(t.col[sel], rgb(150, 150, 152), 0.75 * crest)
    t.rough[sel] = 0.55
    t.h[sel] += 0.012 * rib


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


def nod_slab(t, sel, rim, lee, stains=1.0, seed=0):
    """Nod's concrete: smooth and nearly without colour, so that the ochre stains carry it; they lie at the rim and where water stands.
    rim: metres to the outer edge; lee: metres to the foot of what stands on it. In the game:
    L 64 to 66, C 1 to 3 (no hue); stains L 59, C 26, hue 84 on 10 to 20 % of it."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    m.coat(t, sel, "concrete", 3)
    p = t.p[sel]
    t.col[sel] = mix(t.col[sel], t.col[sel].mean(0), 0.55)
    m.darken(t, sel, 5 * (noise(p, 46, 2, 244) - 0.5) + 4 * step(0.52, 0.66, noise(p, 2.2, 5, 243)))
    m.retint(t, sel, to=(285, 2.5))
    near = np.maximum(step(0.55, 0.10, rim), 0.8 * step(0.55, 0.05, lee))
    field = noise(p, 2.6, 5, 241 + seed) + 0.16 * (near - 0.75) + 0.07 * (noise(p, 17, 4, 247) - 0.5)
    w = np.maximum(step(0.515, 0.625, field), 0.30 * step(0.45, 0.54, field)) * step(0.02, 0.4, near)  # a thin fringe ties a stain to the slab
    m.smudge(t, sel, "stain", 0.85 * stains * w * (0.6 + 0.4 * step(0.35, 0.6, noise(p, 9, 3, 245))))
    m.smudge(t, sel, "gap", 0.30 * step(0.16, 0.0, lee + 0.20 * (noise(p, 6, 4, 242) - 0.5)))
    t.h[sel] += 0.0015 * noise(p, 24, 3, 24)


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
