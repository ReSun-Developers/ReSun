"""Materials of GDI, on top of materials.py: old mustard armour with chalky lights, rain and pits, light bare steel, burnt barrels, caked mud; mended plates for buildings.

Made for the Titan after Westwood's renders and measured in the game; every function says what it should give there. None of them knows a
vehicle: places come in as arguments, in metres. t is the painter, sel its texels, k a strength (1 is the normal one). at: positions for the noise,
one per texel of sel, for parts that are painted as mirror images; with their true places left and right get different marks.
Order: coats and signs, then these, then materials.finish(). After it set t.metal to about 0.3 on bare steel and on painted parts, else steel
and chips mirror the dark sky and ground."""
import math


def _at(t, sel, at):
    return t.p[sel] if at is None else at


def _plane(p, n):
    """Two coordinates in the plane of every texel's face: along the ground, and up or back."""
    import numpy as np

    n = np.abs(n)
    up, side = n[:, 2] > 0.80, n[:, 0] > n[:, 1]
    return np.where(side & ~up, p[:, 1], p[:, 0]), np.where(up, p[:, 1], p[:, 2])


def broad(t, sel, wide=0.06):
    """1 on faces at least `wide` metres across, 0 on bevels and chamfers. For tones that would draw a line along an edge there."""
    import numpy as np
    from scipy.spatial import cKDTree

    import materials as m

    # Place and direction in one space: a texel belongs to a broad face if the middle of one is near it and looks the same way.
    q = np.concatenate([t.p[sel], t.n[sel]], 1).astype(np.float32)
    core = m.edge_distance(t)[sel] > 0.48 * wide
    if not core.any():
        return np.zeros(len(q), np.float32)
    d, _ = cKDTree(q[core]).query(q, distance_upper_bound=0.9 * wide, workers=8)
    return np.isfinite(d).astype(np.float32)


def spots(t, sel, per_m2, size, seed, crowd=0.0, stretch=1.0, where=None, at=None):
    """Small ragged spots, not a paint by itself: returns the weight per texel, and how strong its spot is (0 to 1). per_m2: number per
    square metre; size: smallest and largest radius; crowd: 0 even, 1 only in clusters; stretch: how much longer than wide, upright;
    where: more or fewer of them, 0 to 1 per texel."""
    import numpy as np
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    p = _at(t, sel, at)
    rng = np.random.default_rng(seed)
    chance = (1 - crowd) + 2.2 * crowd * step(0.48, 0.66, noise(p, 3.4, 3, seed))
    if where is not None:
        chance = chance * where
    centre = p[rng.random(len(p)) < per_m2 / t.density**2 * chance]
    if not len(centre):
        return np.zeros(len(p)), np.zeros(len(p))
    radius = size[0] + (size[1] - size[0]) * rng.random(len(centre)) ** 3
    squeeze = np.array((1, 1, 1 / stretch), np.float32)
    q = p + 1.5 * size[1] * np.stack([noise(p, 0.6 / size[1], 3, seed + i) - 0.5 for i in range(1, 4)], 1).astype(np.float32)
    d, i = cKDTree(centre * squeeze).query(q * squeeze, k=4, distance_upper_bound=1.2 * size[1], workers=8)
    d = d / np.append(radius, 1.0)[i] * (0.45 + 1.1 * noise(p, 1.6 / size[1], 3, seed + 5))[:, None]
    best = np.argmin(d, axis=1)
    d, i = d[np.arange(len(d)), best], i[np.arange(len(d)), best]
    return step(1.0, 0.66, d), np.append(0.15 + 0.85 * rng.random(len(centre)) ** 1.5, 0.0)[i]


def scratches(t, sel, clusters, seed, long=0.09, wide=0.0035):
    """Clusters of three to seven thin strokes that run about the same way, not a paint by itself: returns the weight per texel."""
    import numpy as np
    from paint_lib import step
    from scipy.spatial import cKDTree

    p, n = t.p[sel], t.n[sel]
    out, rng = np.zeros(len(p), np.float32), np.random.default_rng(seed)
    tree = cKDTree(p)
    for c in rng.integers(0, len(p), clusters):
        near = np.array(tree.query_ball_point(p[c], 1.6 * long))
        near = near[n[near] @ n[c] > 0.9]
        a = np.cross(n[c], (0, 0, 1) if abs(n[c][2]) < 0.9 else (0, 1, 0))
        a = a / np.linalg.norm(a)
        u, v = (p[near] - p[c]) @ a, (p[near] - p[c]) @ np.cross(n[c], a)
        turn = rng.uniform(0, math.pi)
        for _ in range(rng.integers(3, 8)):
            w, l, (ou, ov) = turn + rng.normal(0, 0.18), long * rng.uniform(0.25, 1.0), rng.normal(0, 0.35 * long, 2)
            s, d = (u - ou) * math.cos(w) + (v - ov) * math.sin(w), np.abs((v - ov) * math.cos(w) - (u - ou) * math.sin(w))
            out[near] = np.maximum(out[near], rng.uniform(0.5, 1) * step(wide, 0.4 * wide, d) * step(l / 2, l / 5, np.abs(s)))
    return out


def nicks(t, sel, seed, k=1.0, at=None):
    """Bites of 1 to 3 cm at the outer edges, down to the primer and in the largest to bare steel. In the game: broken corners here and
    there, never a line along an edge."""
    from paint_lib import mix, step

    import materials as m

    w, much = spots(t, sel, 420 * k, (0.004, 0.016), seed, 0.45, 1.0, step(0.022, 0.006, m.edge_distance(t)[sel]), at)
    t.col[sel] = mix(t.col[sel], m.P["primer"], 0.75 * w)
    t.team[sel] *= 1 - 0.9 * w
    t.h[sel] -= 0.0015 * w
    m.bared(t, sel, w * (much > 0.62))


def rain_runs(t, sel, under, k, seed, long=0.20, at=None):
    """Runs of dirt, thin and broad, that start under an edge and fade out on their way down. In the game: a face that rain has washed for
    years. under: metres below that edge, per texel; long: how far most of them reach."""
    import numpy as np
    from paint_lib import mix, noise, step

    import materials as m

    u, _ = _plane(_at(t, sel, at), t.n[sel])
    q = np.stack([u, 0.10 * under, 0 * u], 1).astype(np.float32)
    reach = long * (0.35 + 1.1 * noise(q, (9, 1, 1), 2, seed + 1))
    fine, wide = step(0.52, 0.70, noise(q, (30, 6, 1), 3, seed)), step(0.46, 0.66, noise(q, (8, 3, 1), 2, seed + 2))
    w = np.minimum(1.6 * k, 0.85) * np.maximum(fine, 0.6 * wide) * step(-0.002, 0.008, under) * step(reach, 0.15 * reach, under)
    t.col[sel] = mix(t.col[sel], mix(m.P["mud"], m.P["soot"], 0.20), w * (1 - 0.35 * t.team[sel]))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.85), w)


def hull_light(t, sel, k=1.0, seed=121, at=None):
    """Old paint that the sun has worked on, over a coat: fields of 10 to 30 cm, chalky and paler on faces that look up, dull olive on
    all of them; steep faces a little and undersides clearly olive and darker, but never a rim that only leans. In the game: faces that differ from each other and are not flat inside. Openings, glass
    and bevels stay as they are; the owner's colour gets only the light and dark of it."""
    import numpy as np
    from paint_lib import mix, noise, step

    import materials as m

    p, up, big = _at(t, sel, at), t.n[sel, 2], broad(t, sel)
    paint = step(0.19, 0.27, t.col[sel].max(1))
    ours = paint * (1 - t.team[sel])
    wash = lambda name, tone: m.shade(np.broadcast_to(m.P[name], (len(p), 3)), tone)
    chalk = step(0.80, 0.92, up) * big * step(0.50, 0.62, noise(p, 5.0, 4, seed))
    dull = big * step(0.50, 0.64, noise(p, 4.2, 4, seed + 1)) * (1 - chalk) * step(-0.05, 0.2, up)
    low = step(-0.30, -0.80, up) * (0.25 + 0.75 * big) + 0.35 * step(0.30, 0.0, up) * step(-0.15, 0.0, up) * big
    t.col[sel] = mix(t.col[sel], wash("gdi_pale", 21.0), 0.42 * k * chalk * ours)
    t.col[sel] = mix(t.col[sel], wash("gdi_olive", 0.0), 0.20 * k * dull * ours)
    t.col[sel] = mix(t.col[sel], wash("gdi_olive", -8.0), 0.40 * k * low * ours)
    m.darken(t, sel, k * (7 * dull + 9 * low) * paint)
    t.rough[sel] = np.clip(t.rough[sel] + 0.12 * k * (chalk + dull), 0, 0.95)


def hull_wear(t, sel, seed, low, k=1.0, at=None):
    """What years of use leave inside the faces of the paint: pits and scuffs in clusters, soft rain streaks, fine scratches. In the game:
    dark specks of 1 to 4 cm and dull lanes on the yellow. low: 0 to 1 per texel, where more of them sit."""
    import numpy as np
    from paint_lib import mix, noise, step

    import materials as m

    p = _at(t, sel, at)
    more = 0.45 + 0.55 * low
    w, much = spots(t, sel, 1500, (0.004, 0.015), seed, 0.72, 2.1, more, at)
    c = mix(m.shade(t.col[sel], -22.0), m.P["gdi_brown"] * 0.62, 0.50 + 0.35 * much)
    t.col[sel] = mix(t.col[sel], c, k * w * (0.25 + 0.52 * much))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.75), w * much)
    t.h[sel] -= 0.0022 * w * much
    # Scuffs: larger, only a little duller than the paint.
    w, much = spots(t, sel, 230, (0.011, 0.034), seed + 10, 0.70, 2.2, more, at)
    grain = step(0.35, 0.65, noise(p, (70, 70, 22), 3, seed + 11))
    m.darken(t, sel, k * w * (0.4 + 0.6 * grain) * np.where(much > 0.78, -7, 6 + 14 * much))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.7), 0.7 * w * much)
    # Rain has drawn the dirt down in long, soft streaks.
    u, v = _plane(p, t.n[sel])
    q = np.stack([u, v, 0 * u], 1).astype(np.float32)
    m.darken(t, sel, 20 * k * step(0.50, 0.72, noise(q, (17, 2.6, 1), 3, seed + 15)) * step(0.36, 0.58, noise(p, 3.0, 2, seed + 16)) * (0.5 + 0.5 * low))
    s = scratches(t, sel, int(20 * sel.sum() / t.density**2) + 1, seed + 20)
    m.darken(t, sel, -13 * k * s)
    t.h[sel] -= 0.0006 * s


def bare_steel(t, sel, seed, down=None, streak=1.0, dark=1.0, at=None):
    """Bare steel in use, over a coat of "steel": light, with streaks that run down, broad dark lanes, pits, bright scratches and a little
    dust. In the game: the light grey joints between the yellow plates, from nearly black to nearly white. down: metres along the
    streaks, per texel, if not the height; streak: strength of the streaks; dark: strength of the broad lanes. As full metal it would
    only mirror the dark sky: set t.metal to about 0.3 after materials.finish()."""
    import numpy as np
    from paint_lib import mix, noise, step

    import materials as m

    p = _at(t, sel, at)
    u, _ = _plane(p, t.n[sel])
    q = np.stack([u, 0 * u, p[:, 2] if down is None else down], 1).astype(np.float32)
    m.darken(t, sel, streak * (50 * (noise(q, (24, 1, 1.6), 3, seed) - 0.5) + 16 * (noise(p, 9, 3, seed + 1) - 0.5)))
    m.darken(t, sel, streak * 14 * step(0.56, 0.68, noise(q, (13, 1, 1.2), 3, seed + 3)))
    lane = step(0.50, 0.62, 0.75 * noise(q, (8, 1, 1.0), 3, seed + 4) + 0.25 * noise(p, 20, 3, seed + 10))
    m.darken(t, sel, 24 * dark * lane)
    w, much = spots(t, sel, 650, (0.004, 0.014), seed + 2, 0.80, 1.8, None, at)
    m.darken(t, sel, (8 + 22 * streak) * w * (0.2 + 0.8 * much))
    t.h[sel] -= 0.0025 * w * much
    dust = step(0.58, 0.74, noise(q, (22, 1, 1.6), 3, seed + 5)) * step(0.45, 0.62, noise(p, 3.5, 2, seed + 6))
    t.col[sel] = mix(t.col[sel], m.P["gdi_olive"], 0.30 * dust)
    t.rough[sel] = np.clip(mix(t.rough[sel] + 0.10 + 0.10 * lane, np.float32(0.85), dust), 0.2, 0.9)
    s = scratches(t, sel, int(26 * sel.sum() / t.density**2) + 2, seed + 7, 0.10, 0.004)
    t.col[sel] = mix(t.col[sel], m.P["steel_light"], 0.5 * s)


def burnt_barrel(t, sel, along, seed=57, k=1.0):
    """Gun barrel of dark, burnt steel: brown clouds, faint bands across, darker towards the muzzle. In the game: nearly black brown with a
    soft gleam. along: 0 at the breech to 1 at the muzzle, per texel."""
    import numpy as np
    from paint_lib import mix, noise, step

    import materials as m

    p = t.p[sel]
    m.coat(t, sel, "steel_dark", -14)
    t.col[sel] = mix(t.col[sel], m.P["gdi_brown"] * 0.7, 0.40 * k * (0.4 + noise(p, (3, 5, 3), 3, seed + 1)))
    q = np.stack([0.15 * p[:, 0], 1.6 * along, 0.15 * p[:, 2]], 1).astype(np.float32)
    m.darken(t, sel, k * (13 * step(0.35, 1.0, along) + 6 * (noise(q, 11, 3, seed) - 0.5) + 6 * (noise(p, (9, 4, 9), 3, seed + 2) - 0.5)))


def caked_mud(t, sel, share, seed=80, groups=None, closed=None, dust=0.28, at=None):
    """Mud of the field on paint or steel, in three tones: lumps of dark, wet earth with crumbs around them, dry ochre dust as a ragged
    ring round every lump and in fields of its own, the paint between. Lumps stand out 1 to 2 cm in the normal map and carry light and
    dark of their own. In the game: L about 25, 45 and that of the paint; darker than the ground, so that it does not vanish in it.
    share: 0 to 1 per texel, how much of the surface the lumps cover there; dust: the same for the dust, where the share is 0.35 or more.
    groups: masks over sel that each get exactly their share, so that both legs or all wheels come out alike; closed: 0 to 1 per texel,
    mud in any case (soles, joints)."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = _at(t, sel, at)
    share = np.broadcast_to(share, len(p))
    closed = np.zeros(len(p)) if closed is None else closed
    groups = [np.ones(len(p), bool)] if groups is None else groups

    def rank(f):
        """The place of every texel in its group by the field f, 0 to 1."""
        out = np.zeros(len(p))
        for one in groups:
            i = np.flatnonzero(one)
            out[i[np.argsort(f[i])]] = np.linspace(0, 1, len(i))
        return out

    q = p + 0.05 * np.stack([noise(p, 11, 3, seed + 20 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    crumb, lump = noise(p, 48, 3, seed + 10), noise(p, 24, 4, seed + 6)
    field = rank(0.32 * noise(q, (6.5, 6.5, 5.0), 5, seed + 7) + 0.46 * noise(q, (17, 17, 14), 4, seed + 8) + 0.22 * crumb)
    cake = np.maximum(step(1 - share - 0.010, 1 - share + 0.012, field), closed)
    wet = np.maximum(step(1 - share + 0.05, 1 - 0.45 * share, field) * (share > 0.02), 0.7 * closed)
    # Dust: next to the lumps first, and where a second field wants it.
    near = np.where(cake > 0.5, -1.0, field - (1 - share)) + 0.75 * (noise(p, 9, 4, seed + 1) - 0.5) + 0.35 * (crumb - 0.5)
    want = dust * step(0.0, 0.35, share)
    dry = step(1 - want - 0.05, 1 - want + 0.05, rank(near)) * (1 - cake)
    tint = np.broadcast_to(rgb(128, 106, 66), (len(p), 3)) * (0.78 + 0.44 * noise(p, 34, 4, seed + 4))[:, None]
    t.col[sel] = mix(t.col[sel], tint, 0.86 * dry)
    # Crumbs of the mud on dust and paint.
    w, much = spots(t, sel, 900, (0.004, 0.013), seed + 30, 0.30, 1.0, step(1 - share - 0.45, 1 - share, field) * step(0.0, 0.2, share), at)
    cake = np.maximum(cake, w * step(0.15, 0.4, much))
    earth = mix(rgb(31, 20, 9), rgb(92, 62, 30), step(0.34, 0.64, 0.6 * lump + 0.4 * crumb))
    earth = mix(earth, tint * 0.80, 0.75 * step(0.56, 0.68, 0.55 * lump + 0.45 * crumb) * (1 - 0.6 * wet)) * (1 - 0.22 * wet)[:, None]
    t.col[sel] = mix(t.col[sel], earth, 0.96 * cake)
    t.rough[sel] = mix(mix(t.rough[sel], np.float32(0.92), dry), 0.94 - 0.16 * wet, cake)
    t.metal[sel] *= (1 - cake) * (1 - dry)
    t.team[sel] *= (1 - 0.95 * cake) * (1 - 0.8 * dry)
    t.h[sel] += cake * (0.002 + 0.014 * lump + 0.006 * crumb) + 0.0015 * dry * crumb


def black_openings(t, sel):
    """Slots, muzzles and glass that light never reaches: everything in sel that is dark already becomes black and dull. In the game: holes
    instead of grey patches."""
    gap = sel & ((t.col * 255).max(1) < 40)
    t.col[gap] *= 0.45
    t.rough[gap] = 0.95


# --- Buildings: mended plates, framed bays, holes. Made for the barracks. ---
# Mended plates as in Westwood's renders. Use them only on buildings whose render shows them (barracks and the like), only on their dull
# parts, never on the owner's colour, the construction yard or the war factory: otherwise all of GDI becomes one quilt.
# kind: (material, L up or down, hue and strength).
#   In the game, L C h      cream      sand       ochre      khaki      drab       dirty
#   flat roof               70 24 87   64 28 86   55 35 83   51 23 88   47 20 87   40 19 84
#   wall that leans to the
#   sun, tone=(-10, 0)      49 21 84   47 23 84   44 22 84   34 15 82   36 13 84   not used   (pale ones set 2 to 5 L darker in the layout)
MENDED = {"cream": ("gdi_sand", 16, (90, 15)), "sand": ("gdi_sand", 6, (88, 19)), "ochre": ("gdi_light", 0, (83, 26)), "khaki": ("gdi_main", 1, (88, 14)), "drab": ("gdi_olive", -2, (88, 12)),
          "dirty": ("gdi_dark", -4, (84, 12))}
PALE = ("cream", "sand", "ochre")  # the kinds that are set into the dull ones


def only(t, sel, inside):
    """Selection within a selection: inside has one value for every texel of sel."""
    import numpy as np

    out = np.zeros(len(t.p), bool)
    out[np.flatnonzero(sel)[inside]] = True
    return out


def patchwork(t, sel, u, v, layout, seed=0, tone=(0, 0), dirt=1.0, joint=0.010, grain="u"):
    """Plates of very different brightness and size: [(u0, u1, v0, v1, kind of MENDED[, L up or down])]. A later one lies over the earlier
    ones: begin with a few large dull ones, set the pale kinds into them in groups and leave long quiet areas.

    Sizes: one big plate of 0.09 to 0.11 m2 on a roof of 1.6 m, two or three strips of 0.03 x 0.25 to 0.35 m along eaves or joints,
    few middle ones. The 90 % area must be at least 5 times the 10 % area and at most half of the plates nearly square (sides below
    1.5 to 1), or it looks like a mosaic: with six or more pale plates the function checks this and prints a warning.

    u, v and the layout in metres. The plates are rectangles along u and v: for round or slanted walls give unrolled coordinates.
    grain: "u" or "v", the way the sheet was rolled. tone: L up or down for the dull and for the pale kinds: (0, 0) on flat roofs,
    (-10, 0) on walls that lean to the sun, or these get as light as the roofs. dirt: 0 to 1.5. joint: half its width, 0.008 to 0.014.
    Every side has a joint of its own: one open (L 32 in the game), the others half filled or painted over, only along a part.
    In the game, L at 10 / 50 / 90 %: four roofs 36 / 50 / 68, sunlit walls with their fields 30 / 41 / 57 (Westwood 36 / 55 / 75 and 40 / 61 / 82)."""
    import materials as m
    import numpy as np
    from paint_lib import mix as blend, noise, step

    rng = np.random.default_rng(seed)
    p, index = t.p[sel], np.flatnonzero(sel)
    if not len(index):
        return
    owner = np.full(len(u), -1)
    for i, (u0, u1, v0, v1, *_) in enumerate(layout):
        owner[(u >= u0) & (u < u1) & (v >= v0) & (v < v1)] = i
    sides = np.array([(min(q[1], u.max()) - max(q[0], u.min()), min(q[3], v.max()) - max(q[2], v.min())) for q in layout if q[4] in PALE])
    if len(sides) > 5 and (sides > 0).all():
        few, many = np.percentile(sides.prod(1), (10, 90))
        square = (sides.max(1) < 1.5 * sides.min(1)).mean()
        if round(many / few, 1) < 5 or square > 0.5:
            print(f"WARNING patchwork, seed {seed}: 90 % area {many / few:.1f} times the 10 % area (at least 5), {100 * square:.0f} % nearly square (at most 50)")
    dark, soft, lift = (np.zeros(len(u), np.float32) for _ in range(3))
    fine, broad = noise(p, 26, 4, 201 + seed), noise(p, 7, 4, 202 + seed)
    along_, across = (u, v) if grain == "u" else (v, u)
    rolled = noise(np.stack([along_ * 7, across * 45, u * 0 + 0.37 * seed], 1).astype(np.float32), 1, 3, 203)
    for i, (u0, u1, v0, v1, kind, *more) in enumerate(layout):
        mine = owner == i
        name, up, to = MENDED[kind]
        one = np.zeros(len(sel), bool)
        one[index[mine]] = True
        if not mine.any():
            continue
        m.coat(t, one, name, tone[kind in PALE] + up + (more[0] if more else 0.0) + rng.uniform(-2, 2), 1 + 17 * seed + i)
        m.retint(t, one, to=to, w=0.85)
        lift[mine] = rng.uniform(0, 0.004)
        # Stains: from one corner of the plate, in spots, and along the grain of the sheet.
        corner = np.hypot(u[mine] - rng.choice((u0, u1)), (v[mine] - rng.choice((v0, v1))) * 1.4)
        reach = min(u1 - u0, v1 - v0, 0.35) * rng.uniform(0.5, 1.3)
        w = 0.65 * step(1.0, 0.1, corner / reach + 1.6 * (broad[mine] - 0.5)) + 0.45 * step(0.56, 0.68, 0.5 * broad[mine] + 0.5 * fine[mine])
        w = w + 0.08 * step(0.50, 0.70, rolled[mine])  # more of it looks like wood
        m.smudge(t, one, "mud", (dirt * rng.uniform(0.4, 1.0) * np.clip(w, 0, 0.8)).astype(np.float32))
        # Joints: drawn on the plate and on what lies below it, not on what lies above. One open joint at most, or it gets an outline.
        forces = rng.permutation((0.2, 0.45, 0.75, 1.0))
        for k, (force, (off, along, a0, a1)) in enumerate(zip(forces, ((u - u0, v, v0, v1), (u - u1, v, v0, v1), (v - v0, u, u0, u1), (v - v1, u, u0, u1)))):
            near = (np.abs(off) < 0.06) & (along > a0 - 0.004) & (along < a1 + 0.004) & (owner <= i)
            if not near.any():
                continue
            share = rng.uniform(0.38, 0.54)
            q = np.stack([along[near] * 5 + 17 * rng.random(), off[near] * 0, off[near] * 0], 1).astype(np.float32)
            here = 0.15 + 0.85 * step(share, share + 0.10, noise(q, 1, 3, 204 + 31 * seed + 4 * i + k))
            wide = joint * (0.55 + 0.65 * force) * (0.7 + 0.6 * fine[near])
            d = np.abs(off[near])
            dark[near] = np.maximum(dark[near], force * here * step(wide, wide * 0.45, d))
            soft[near] = np.maximum(soft[near], force * here * step(0.055, 0.0, d + 0.09 * (broad[near] - 0.40)))
    t.h[sel] += lift - 0.005 * dark
    m.smudge(t, sel, "gdi_shade", 0.60 * dirt * soft)  # soot would look blue beside the yellow
    t.col[sel] = blend(t.col[sel], m.P["gap"], 0.88 * dark)


def framed_bay(t, wall, field, wu, wv, fu, fv, rect, light="sand", tone=0.0, wide=0.030, round_=0.050, seed=0, upper=None):
    """Worn frame of a sunken field whose edges are mesh: a band in a paler paint on the wall round it, worn through in places, and in the
    corners of the field a filling with an inner radius. The field gets dirt in the lower corners and under the upper edge.

        s, field = t["wall"] & ..., t["bay"] & ...
        rect = (0.30, 0.55, 0.10, 0.34)  # metres along and up the wall
        patchwork(t, s, *metres(s), WALL, tone=(-10, 0))
        patchwork(t, field, *metres(field), FIELD, tone=(-11, -1))
        framed_bay(t, s, field, *metres(s), *metres(field), rect, "sand", tone=-2, seed=4)

    wall, field: selections (field with its narrow sides); wu, wv, fu, fv: their coordinates in metres; light: kind of MENDED for the
    frame; tone: its L up or down. round_: the inner radius; 0 leaves the corners as they are, for a field that gets the owner's
    colour later, which would cover the filling and leave only its bump. upper: L up or down of the narrow side that looks down, painted like
    the frame; None leaves it dark. If the game camera sees that side as a sliver, it breaks into a row of dark dots, and paint is not
    enough, as it lies in full shade (tried with +14): undercut it by 4 degrees in the mesh, as panelled() of the barracks does.
    In the game, on a wall that leans to the sun: frame L 58, where it is worn through 28; dull plates in the field 36, pale ones 48."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    name, up, to = MENDED[light]
    p = t.p[wall]
    out = -m.box(wu, wv, *rect)
    q = np.stack([wu * 3.1 + 9 * seed, wv * 3.1, wu * 0], 1).astype(np.float32)
    there = step(0.40, 0.52, noise(q, 1, 2, 221)) * step(0.66, 0.60, noise(p, 15, 4, 222))
    one = only(t, wall, (out > -0.02) & (out < wide) & (there > 0.5))
    m.coat(t, one, name, up + tone, seed)
    m.retint(t, one, to=to, w=0.85)
    t.h[wall] += 0.006 * step(wide + 0.006, wide - 0.006, out)
    m.darken(t, wall, 9 * step(0.012, 0.004, np.abs(out - wide)) * step(0.46, 0.58, noise(p, 4.0, 3, 223 + seed)))
    # Rounded corners.
    a = np.minimum(fu - rect[0], rect[1] - fu)
    c = np.minimum(fv - rect[2], rect[3] - fv)
    over = np.where((a < round_) & (c < round_), np.hypot(round_ - a, round_ - c) - round_, -1.0)
    fill = only(t, field, over > 0)
    m.coat(t, fill, name, up + tone - 2, seed)
    m.retint(t, fill, to=to, w=0.85)
    d = np.where(over > -0.5, -over, np.minimum(a, c))
    p = t.p[field]
    rag = noise(p, 9, 4, 224 + seed) - 0.5
    low = step(0.11, 0.0, c + 0.6 * np.maximum(a - 0.05, 0) + 0.20 * rag) * (fv < (rect[2] + rect[3]) / 2)
    m.smudge(t, field, "gdi_shade", np.clip(0.55 * low + 0.25 * step(0.030, 0.0, d + 0.06 * rag), 0, 0.7).astype(np.float32) * (over <= 0))
    m.darken(t, field, 12 * step(0.011, 0.003, np.abs(over)) * (over > -0.5))
    t.h[field] += 0.012 * step(-0.006, 0.006, over) * (round_ > 0)
    if upper is not None:
        rim = field & (t.n[:, 2] < -0.3)
        m.coat(t, rim, name, up + tone + upper, seed)
        m.retint(t, rim, to=to, w=0.85)
        t.ao[rim], t.bend[rim] = 1, 0


def ragged_holes(t, sel, u, v, at, seed=0, run=1.0):
    """Small black holes with a torn, dirty edge: at = [(u, v, size)], size 0.03 to 0.07 across, two or three on a wall. run: strength of
    the dark streak towards smaller v, that is downwards on a wall; 0 on roofs, where nothing runs.
    In the game: L 16 to 24, on roofs and on walls."""
    import materials as m
    import numpy as np
    from paint_lib import mix as blend, noise, step

    q = np.stack([u, v, u * 0 + seed], 1).astype(np.float32)
    a, c = u + 0.045 * (noise(q, 22, 3, 231) - 0.5), v + 0.045 * (noise(q, 22, 3, 232) - 0.5)
    dirt, open_ = np.zeros(len(u), np.float32), np.zeros(len(u), np.float32)  # the strongest hole counts: near ones do not add up
    for i, (x, y, size) in enumerate(at):
        d = np.hypot(a - x, (c - y) * (0.8 + 0.5 * (i % 2))) - size / 2 + size * 1.3 * (noise(q, 38, 2, 233 + i) - 0.5)
        streak = step(size * 0.5, size * 0.1, np.abs(a - x)) * step(y - min(3.2 * size, 0.10), y - size * 0.3, v) * (v < y)
        dirt = np.maximum(dirt, np.maximum(0.55 * step(size * 0.9, 0.0, d), 0.50 * run * streak))
        open_ = np.maximum(open_, step(0.003, -0.003, d))
        t.h[sel] -= 0.012 * step(0.006, -0.008, d)
    m.smudge(t, sel, "gdi_shade", dirt.astype(np.float32))  # soot would look blue beside the yellow
    t.col[sel] = blend(t.col[sel], 0.4 * m.P["gap"], open_)
    t.rough[sel] = blend(t.rough[sel], np.float32(0.9), open_)
    t.ao[sel] = np.minimum(t.ao[sel], 1 - 0.9 * open_)


# --- Early GDI: roof of the upgrade center and the three plug-ins on it. ---
def grooves(t, sel, mask, amount=0.6, depth=0.004):
    """Fine lines pressed into a surface; mask: 0 to 1 per texel; a negative amount gives light ribs."""
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def quiet(t, sel, ao=1.0):
    """For faces that lie bare during the buildup: no shade of the parts that come later, and no ink or dirt from it. Before the paint."""
    import numpy as np

    t.ao[sel] = np.maximum(t.ao[sel], ao)
    t.bend[sel] = 0


def pitted(t, sel, seed, k=1.0):
    """GDI's early paint from Westwood's render of the first radar: ochre, full of dark pits and pale specks, in places worn down to a dull
    grey olive with a ragged border. In the game: a rough yellow-brown roof, livelier than plain plates but without any drawn detail.
    Over a coat; k: strength."""
    import materials as m
    from paint_lib import noise, step

    if not sel.any():
        return
    p = t.p[sel]
    m.smudge(t, sel, "gdi_olive", 0.62 * k * step(0.50, 0.60, noise(p, 3.4, 5, seed)))
    m.smudge(t, sel, "steel_dark", 0.42 * k * step(0.58, 0.66, noise(p, 5.2, 5, seed + 1)))
    m.smudge(t, sel, "gdi_pale", 0.55 * k * step(0.56, 0.66, noise(p, 7.5, 4, seed + 2)))
    for name, count, size, much in (("gdi_shade", 260, (0.008, 0.026), 0.80), ("gdi_pale", 170, (0.008, 0.022), 0.75)):
        w, strong = spots(t, sel, count, size, seed + 3 + len(name), 0.45)
        m.smudge(t, sel, name, much * k * w * (0.35 + 0.65 * strong))


def flaked(t, sel, name="gdi_main", tone=0.0, seed=1, worn=1.0):
    """The paint of the round mounts in Westwood's render: ochre that has come off in ragged patches, which begin at edges and seams, 10 to
    14 L darker than the paint, with a thin dark lower edge; over it pits as in pitted(). In the game: a warm body with a few dull
    islands. worn: share of the patches."""
    import materials as m
    from paint_lib import noise, step

    if not sel.any():
        return
    m.coat(t, sel, name, tone, seed)
    p = t.p[sel]
    near = 0.075 * step(0.10, 0.0, m.edge_distance(t)[sel])
    field = lambda q: 0.70 * noise(q, 5.2, 4, 500 + seed) + 0.30 * noise(q, 17, 4, 510 + seed) + near  # noqa: E731
    line = 0.645 - 0.040 * worn
    bare = step(line - 0.003, line + 0.004, field(p))
    lower = bare * (1 - step(line - 0.003, line + 0.004, field(p - (0, 0, 0.012))))
    m.darken(t, sel, 11 * bare + 13 * lower)
    m.retint(t, sel, strong=0.55, w=bare)
    t.h[sel] -= 0.0025 * bare
    t.rough[sel] += 0.12 * bare
    pitted(t, sel, 540 + seed, 0.55)
    hull_wear(t, sel, 530 + seed, bare * 0.4 + 0.3, 0.6)


def plugin_paint(t):
    """Coats of the parts that the plug-ins of the upgrade center share: "sand", "gold", "brown", "olive", "steel", "dark", "torn"."""
    import materials as m
    from paint_lib import noise, step

    flaked(t, t["sand"], "gdi_light", 2, 3)
    flaked(t, t["gold"], "gdi_light", -3, 5, 1.2)
    flaked(t, t["brown"], "gdi_main", -3, 7, 0.3)
    s = t["olive"]
    if s.any():
        m.coat(t, s, "gdi_olive", 7)
        m.retint(t, s, to=(101, 13))
        m.smudge(t, s, "gdi_shade", 0.42 * step(0.50, 0.66, noise(t.p[s], 5, 4, 540)))
        pitted(t, s, 545, 0.35)
        hull_wear(t, s, 541, 0 * t.p[s, 0] + 0.3, 0.6)
    m.coat(t, t["steel"], "steel_dark", -4)
    m.coat(t, t["dark"], "machinery", -8)
    s = t["torn"]
    m.coat(t, s, "machinery", -2)
    m.smudge(t, s, "rust", 0.5 * step(0.50, 0.64, noise(t.p[s], 9, 4, 9)))


def plugin_seal(t, bright, damaged=False):
    """Last steps on everything but glass, lamps and mirrors (bright), at the scale of a small plug-in: nicks, dirt at the foot as on the
    hall of the upgrade center, ink, soot round breaks."""
    import materials as m
    import numpy as np
    from scipy.spatial import cKDTree

    s = ~bright & ~t["torn"]
    nicks(t, s & t["sand gold brown olive"], 550)
    m.foot(t, s & t["sand gold brown olive"], 0.05, 0.30, k=0.5)
    m.grime(t, s & t["sand gold brown olive"], 0.45)
    m.contact(t, s, 0.40)
    m.finish(t, s, 0.4)
    m.darken(t, s, -10)  # small deep parts: ink and shade alone leave them darker than the sprites
    t.metal[s] = np.minimum(t.metal[s], 0.3)
    if damaged:
        d, _ = cKDTree(t.p[t["torn"]][::5]).query(t.p[s], distance_upper_bound=0.5, workers=8)
        m.wounds(t, s, np.minimum(d, 9) * 2.2 + 0.045)
