"""The shared materials of all models: one palette, one recipe per material, one set of lines, stripes and wear. TEXTURING.md has the
rules behind the numbers. An asset file chooses materials and lays out plates; it does not mix colours or write noise of its own.

Use, in this order: coat() or plates() -> hatch(), vent(), stripes() -> dirt(), chips() -> contact(). `sel` is a selection of texels
(t["part"] & ...), u and v are its coordinates in metres in the plane of the face. All strengths are steps of CIE lightness (L)."""
import numpy as np
from paint_lib import mix, noise, rgb, step

P = {name: rgb(*c) for name, c in dict(
    gdi_pale=(163, 136, 74), gdi_light=(160, 124, 50), gdi_main=(136, 104, 38), gdi_dark=(103, 81, 41), gdi_shade=(87, 67, 39),
    gdi_sand=(158, 131, 82), gdi_olive=(109, 95, 62), gdi_brown=(108, 79, 47), primer=(58, 58, 59),
    nod_panel=(110, 109, 106), nod_light=(90, 89, 88), nod_main=(78, 78, 76), nod_dark=(67, 66, 65),
    steel_light=(136, 134, 130), steel=(108, 106, 102), steel_dark=(74, 73, 70), machinery=(41, 40, 37), gap=(25, 23, 22),
    concrete_light=(146, 139, 119), concrete=(135, 129, 109), concrete_rim=(115, 106, 82),
    stain=(136, 110, 57), mud=(83, 65, 40), rust=(111, 63, 43), soot=(43, 39, 36),
    team=(149, 148, 145), warning=(187, 143, 33), rubber=(47, 43, 40), glass=(31, 39, 44), polished=(184, 182, 177)).items()}

# Mottling (+- L over about 0.6 m), grain (+- L: rolled metal and small scuffs, 1 to 4 cm; averages out when zoomed out), roughness, metallic.
KIND = dict(gdi=(3.5, 3.6, 0.36, 0), nod=(3.0, 3.0, 0.32, 0), team=(3.5, 4.2, 0.34, 0), steel=(3.5, 3.2, 0.28, 0.5), polished=(16.0, 2.0, 0.20, 0.35),
            machinery=(2.5, 3.0, 0.38, 0.4), gap=(0.0, 0.0, 0.90, 0), concrete=(6.0, 4.5, 0.92, 0), rubber=(2.0, 2.0, 0.85, 0), glass=(0.0, 0.0, 0.12, 0))
# Sheet metal: glossy where clean, dirt on it is matt; faintly dented, so that the light breaks up on every plate.
METAL = ("gdi", "nod", "team", "steel", "polished", "machinery")
DENT = 0.014  # metres
# Patches inside one plate, with hard ragged borders: L up or down, and what share of a colour of their own they take. They end at its seams.
PATCH = dict(gdi=(4.0, 0.70), nod=(4.5, 0.0), team=(8.0, 0.0), steel=(6.0, 0.0), machinery=(5.0, 0.0))
# Width in metres, darker by L (on average; a thin core is darker, the rest softer), depth in the normal map.
SEAM = dict(wall=(0.050, 9.0, 0.005), roof=(0.060, 9.0, 0.005), vehicle=(0.035, 14.0, 0.003), slab=(0.040, 7.0, 0.004))
# Share of the area that dirt covers, and how strong chips are.
WEAR = dict(clean=(0.4, 0.0), used=(1.0, 0.85), heavy=(1.6, 1.1))


def kind_of(name):
    return next((k for k in KIND if name.startswith(k)), "gdi")


def shade(c, by):
    """Lighter or darker by so many steps of L, in the same hue."""
    y = np.maximum((c**2.2) @ np.array((0.2126, 0.7152, 0.0722), np.float32), 1e-5)
    high = np.maximum(116 * np.cbrt(y), 17.0)  # L + 16
    k = np.maximum((high + by) / high, 0.12) ** 1.36
    return np.clip(c * k[:, None], 0, 1)


def darken(t, sel, by):
    t.col[sel] = shade(t.col[sel], -by)


def coat(t, sel, name, tone=0.0, seed=0):
    """Base coat of one material: colour, change of tone, patches, roughness, metallic, team mask. tone: L up or down; seed: one per
    plate, so that the patches of neighbours do not continue."""
    if not sel.any():
        return
    p, kind = t.p[sel], kind_of(name)
    mottle, grain, rough, metallic = KIND[kind]
    n = np.abs(t.n[sel])
    # Rolled sheet: the grain is drawn out along the plate, on walls and roofs alike.
    long = np.where((n[:, 0] > n[:, 1])[:, None], p[:, (1, 2, 0)], p[:, (0, 2, 1)]) + np.where((n[:, 2] > 0.8)[:, None], p[:, (0, 1, 2)] * (0, 1, 0), 0)
    sheet = 0.6 * (noise(long.astype(np.float32), (7, 55, 7), 3, 12 + seed) - 0.5) + 0.4 * (noise(p, 60, 2, 14) - 0.5)
    if kind == "concrete":
        sheet = noise(p, 38, 3, 12) - 0.5
    by = tone + (noise(p, 1.7, 3, 11) - 0.5) * 4 * mottle + 4 * grain * sheet
    c = np.broadcast_to(P[name], (len(p), 3))
    if kind in PATCH:
        patch, own = PATCH[kind]
        q = p + 0.09 * np.stack([noise(p, 6, 4, 40 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
        rag = 0.13 * (noise(p, 19, 4, 43) - 0.5)
        field = lambda f, k, at: step(at, at + 0.018, noise(q, f, 3, k + 5 * seed) + rag)  # noqa: E731
        pale, dull, third = field(1.9, 44, 0.545), field(1.7, 45, 0.565), field(2.4, 46, 0.600)
        by = by + patch * (pale - dull)
        if own:
            for w, other in ((pale, "gdi_sand"), (dull, "gdi_olive"), (third, "gdi_brown")):
                c = mix(c, shade(np.broadcast_to(P[other], (len(p), 3)), 0.5 * tone), own * w)
    t.col[sel] = shade(c, by)
    t.rough[sel] = np.clip(rough + 0.16 * (noise(p, 2.3, 3, 13) - 0.5) + 0.35 * sheet, 0.05, 1) if kind != "glass" else rough
    t.metal[sel] = metallic
    t.team[sel] = float(kind == "team")
    t.h[sel] += 0.0010 * sheet * (grain > 0)
    if kind in METAL:
        t.rough[sel] = np.clip(t.rough[sel] + 0.30 * (noise(p, 6.5, 3, 69) - 0.5), 0.16, 0.7)
        t.h[sel] += DENT * noise(p, 3.2, 2, 70)


def flat(t, sel):
    """Two coordinates in the plane of every texel's face: along the ground, and up or back."""
    p, n = t.p[sel], np.abs(t.n[sel])
    up, side = n[:, 2] > 0.80, n[:, 0] > n[:, 1]
    return np.where(side & ~up, p[:, 1], p[:, 0]), np.where(up, p[:, 1], p[:, 2])


def box(u, v, u0, u1, v0, v1, cut=0.0):
    """Distance to the border of a rectangle, positive inside; cut takes off its corners."""
    a, c = np.minimum(u - u0, u1 - u), np.minimum(v - v0, v1 - v)
    return np.minimum(np.minimum(a, c), (a + c - cut) * 0.707) if cut else np.minimum(a, c)


def seam(t, sel, d, kind="wall"):
    """Joint between two plates; d is the distance to it: a thin dark core in a soft shadow, so that it is crisp close up and wide
    enough to survive at the normal zoom."""
    width, by, deep = SEAM[kind]
    d = np.abs(d)
    darken(t, sel, by * (0.6 * step(width * 0.75, width * 0.25, d) + 2.0 * step(width * 0.30, width * 0.16, d)))
    t.h[sel] -= deep * step(width * 0.45, width * 0.15, d)


def plates(t, sel, u, v, layout, seams="wall"):
    """Plates that follow the structure: [(u0, u1, v0, v1, material[, L up or down])]. Sizes differ, joints meet as a T. Outer borders
    lie far outside of the face, so that no seam runs along its edge. Texels in no plate stay as they are."""
    near, index = np.full(len(u), 9.0, np.float32), np.flatnonzero(sel)
    under = near.copy()
    for i, (u0, u1, v0, v1, name, *tone) in enumerate(layout):
        m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
        one = np.zeros(len(sel), bool)
        one[index[m]] = True
        coat(t, one, name, tone[0] if tone else 0.0, i + 1)
        near[m] = np.minimum(near[m], box(u, v, u0, u1, v0, v1)[m])
        under[m] = v1 - v[m]
    settled(t, sel, near)
    if seams != "roof":
        runs(t, sel, u, v, under)
    seam(t, sel, near, seams)


def runs(t, sel, u, v, under, k=0.62):
    """Short streaks that start under a seam or an edge and fade out; under: metres below it. For walls only."""
    q = np.stack([u, v * 0, under * 0.5], 1).astype(np.float32)
    lane = noise(q, (6.5, 1, 1.0), 3, 30)
    long = 0.18 + 0.45 * noise(q, (3.1, 1, 0.01), 2, 31)
    smudge(t, sel, "mud", k * step(0.50, 0.60, lane) * step(long, long * 0.25, under) * step(-0.005, 0.01, under))


def settled(t, sel, near, k=0.65):
    """Dirt that has settled along seams: ragged, up to 0.3 m wide, along about half of them. near: distance to the seam."""
    p = t.p[sel]
    w = step(0.30, 0.0, near + 0.34 * (noise(p, 5.0, 4, 26) - 0.36)) * step(0.42, 0.62, noise(p, 1.3, 2, 27))
    smudge(t, sel, "mud", k * w)


def raised(t, sel, u, v, rect, tone=5.0, lift=0.012, cut=0.05, name=None):
    """A plate that lies on the surface: the light on its edges comes from the normal map, only its seam is painted."""
    d = box(u, v, *rect, cut)
    inside = step(-0.004, 0.004, d)
    if name:
        one = np.zeros(len(sel), bool)
        one[np.flatnonzero(sel)[inside > 0.5]] = True
        coat(t, one, name, tone)
    else:
        darken(t, sel, -tone * inside)
    darken(t, sel, 10 * step(-0.045, -0.008, d) * (1 - inside))
    t.h[sel] += lift * step(-0.010, 0.014, d)


def hatch(t, sel, u, v, rect, tone=4.0, cut=0.04):
    """Closed flap in a plate: a seam all round, with its own tone."""
    d = box(u, v, *rect, cut)
    darken(t, sel, -tone * step(0.0, 0.01, d))
    seam(t, sel, d, "wall")


def hole(t, sel, u, v, rect, name="gap", cut=0.0, frame=0.05, frame_tone=-7.0, deep=0.03):
    """Opening or window with a frame in a darker tone of the paint round it."""
    d = box(u, v, *rect, cut)
    if frame:
        darken(t, sel, -frame_tone * step(-frame - 0.004, -frame + 0.004, d))
        t.h[sel] += 0.008 * step(-frame - 0.008, -frame + 0.008, d)
    inside = step(-0.004, 0.004, d)
    t.col[sel] = mix(t.col[sel], P[name], inside)
    t.team[sel] *= 1 - inside
    t.metal[sel] *= 1 - inside
    t.rough[sel] = mix(t.rough[sel], np.float32(KIND[kind_of(name)][2]), inside)
    t.h[sel] -= deep * step(-0.008, 0.010, d)
    return inside


def vent(t, sel, u, v, rect, slot=0.05, bar=0.04):
    """Grille of lying slots in a frame."""
    count = max(3, round((rect[3] - rect[2] + bar) / (slot + bar)))
    pitch = (rect[3] - rect[2] + bar) / count
    darken(t, sel, 7 * step(-0.050, -0.042, box(u, v, *rect)))
    for i in range(count):
        z0 = rect[2] + i * pitch
        hole(t, sel, u, v, (rect[0], rect[1], z0, z0 + pitch - bar), frame=0, deep=0.02)


def stripes(t, sel, along, inside, period=0.55, wear=0.0):
    """Black and yellow, equally wide; along: coordinate across the stripes; inside: weight per texel; wear: 0 to 1."""
    p = t.p[sel]
    yellow = step(-0.02, 0.02, np.abs((along / period) % 1 - 0.5) - 0.25)
    c = mix(np.broadcast_to(P["gap"], (len(p), 3)), P["warning"], yellow)
    c = shade(c, (noise(p, 1.7, 3, 11) - 0.5) * 12)
    c = shade(c, (noise(p, 40, 3, 60) - 0.5) * 22)
    gone = wear * np.maximum(step(0.54, 0.60, noise(p, 2.6, 5, 15)), step(0.58, 0.64, noise(p, (9, 9, 9), 5, 61)))
    k = inside * (1 - gone)
    t.col[sel] = mix(t.col[sel], c, k)
    t.team[sel] *= 1 - k


def smudge(t, sel, name, weight):
    """Dirt over everything; at half strength over team colour, which keeps its mask."""
    t.col[sel] = mix(t.col[sel], P[name], weight * (1 - 0.5 * t.team[sel]))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.88), weight)


def foot(t, sel, ground=0.0, high=0.50, name="mud", wear="used", k=0.78):
    """Stains that climb from the ground with a ragged border; places without any stay between them."""
    p = t.p[sel]
    reach = high * WEAR[wear][0] * step(0.36, 0.62, noise(p * np.array((1, 1, 0.25), np.float32), 1.5, 2, 16))
    climb = p[:, 2] - ground + 0.30 * (noise(p, 4.5, 3, 17) - 0.5)
    smudge(t, sel, name, k * step(1.0, 0.15, climb / np.maximum(reach, 0.02)) * (reach > 0.02))


def spill(t, sel, u, v, at, name="soot", k=0.45):
    """Streaks that start at (u, v), straight down: at = [(u, v, length, width)]."""
    for a, c, long, wide in at:
        wave = 0.035 * (noise(np.stack([v * 0 + a, v, v * 0], 1).astype(np.float32), 4, 2, 18) - 0.5)
        w = step(wide * 0.55, wide * 0.15, np.abs(u - a - wave)) * step(c - long, c - long * 0.15, v) * step(c + 0.015, c, v)
        smudge(t, sel, name, k * w)


def edge_distance(t):
    """Metres from every texel to the nearest outer edge."""
    if not hasattr(t, "_edge_distance"):
        from scipy.spatial import cKDTree

        d, _ = cKDTree(t.p[t.edge > 0.45][::3]).query(t.p, distance_upper_bound=0.12, workers=8)
        t._edge_distance = np.minimum(d, 0.12).astype(np.float32)
    return t._edge_distance


def chips(t, sel, wear="used", under="steel_dark"):
    """Outer edges: the paint is rubbed pale in places, and in fewer places gone, with bites of 3 to 8 cm into the face."""
    amount = WEAR[wear][1]
    if not amount or not sel.any():
        return
    p, d = t.p[sel], edge_distance(t)[sel]
    place = step(0.40, 0.58, noise(p, 1.5, 3, 19))
    rag = noise(p, 13, 4, 20)
    rubbed = step(0.055, 0.015, d + 0.07 * (rag - 0.5)) * step(0.30, 0.50, noise(p, 2.2, 2, 32))
    darken(t, sel, -7.0 * amount * rubbed)
    bite = 0.085 * amount * place * (rag - 0.30) / 0.4
    bare = step(0.0, 0.008, bite - d)
    t.col[sel] = mix(t.col[sel], P[under], 0.9 * bare)
    t.team[sel] *= 1 - bare
    t.metal[sel] = np.where(bare > 0.5, 0.0, t.metal[sel])
    t.h[sel] -= 0.002 * bare


def grime(t, sel, k=0.68):
    """Dirt where volumes meet: climbs out of corners and from under edges, with a ragged border."""
    p = t.p[sel]
    w = step(0.86, 0.45, t.ao[sel] + 0.55 * (noise(p, 4.0, 4, 28) - 0.5)) * step(0.36, 0.60, noise(p, 1.5, 2, 29))
    smudge(t, sel, "mud", k * w)


def flakes(t, sel, wear="used", near=None, k=1.0):
    """k: 1 for GDI paint, about 0.6 for team paint, 0.4 for Nod plating. Paint that has flaked down to the primer: ragged, drawn out, in clusters. They sit at edges, corners and seams (near: distance to
    the next seam); on the open face only where a cluster runs out."""
    amount = WEAR[wear][1] * k
    if not amount or not sel.any():
        return
    p = t.p[sel]
    close = edge_distance(t)[sel] if near is None else np.minimum(edge_distance(t)[sel], near)
    u, v = flat(t, sel)
    q = np.stack([u, v, p.sum(1) * 0.0], 1).astype(np.float32) + 0.04 * np.stack([noise(p, 7, 3, 50 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    crowd = step(0.46, 0.66, noise(p, 1.4, 3, 53))
    f = 0.72 * noise(q, (9, 19, 1), 5, 54) + 0.28 * noise(q, (34, 52, 1), 2, 55) + 0.115 * crowd + 0.07 * step(0.10, 0.0, close)
    f = f - 0.09 * (1 - amount)
    bare = step(0.655, 0.672, f)
    rim = np.clip(step(0.630, 0.650, f) - bare, 0, 1)
    c = mix(P["primer"], shade(np.broadcast_to(P["primer"], (len(p), 3)), -14.0), step(0.70, 0.78, f))
    t.col[sel] = mix(mix(t.col[sel], shade(t.col[sel], 7.0), rim), c, 0.92 * bare)
    t.team[sel] *= 1 - 0.95 * bare
    t.rough[sel] = mix(t.rough[sel], np.float32(0.30), bare)
    t.metal[sel] = mix(t.metal[sel], np.float32(0.6), bare)
    t.h[sel] -= 0.0025 * bare


def weathered(t, sel, k=0.34):
    """Dust and rain on team paint: broad, soft fields that dull the colour without hiding whose it is."""
    p = t.p[sel]
    w = step(0.40, 0.68, noise(p * np.array((1, 1, 0.45), np.float32), 2.6, 5, 66))
    smudge(t, sel, "mud", 2 * k * w)
    darken(t, sel, 5.0 * step(0.54, 0.60, noise(p, (24, 24, 9), 3, 67)) * step(0.42, 0.62, noise(p, 1.6, 2, 68)))


def rubbed(t, sel, k=0.75):
    """Dark frames and machinery: bare grey metal where hands, wind and vehicles pass, at the edges and in brushed strokes."""
    p, d = t.p[sel], edge_distance(t)[sel]
    w = step(0.05, 0.0, d + 0.06 * (noise(p, 12, 4, 56) - 0.5)) * step(0.36, 0.58, noise(p, 2.4, 3, 57))
    w = np.maximum(w, 0.45 * step(0.56, 0.72, noise(p, (26, 26, 5), 4, 58)) * step(0.42, 0.60, noise(p, 1.6, 2, 59)))
    t.col[sel] = mix(t.col[sel], P["steel"], k * w)
    t.rough[sel] -= 0.12 * w


def contact(t, sel, most=0.25):
    """Dirt in creases, the only shadow in the colour; everything else is the occlusion map's work."""
    t.col[sel] *= 1 - most * step(0.55, 0.20, t.ao[sel])[:, None]


def concrete(t, sel, rim=None, stains=1.0):
    """The one concrete. rim: distance to the outer edge of a slab; ochre stains lie along it."""
    coat(t, sel, "concrete")
    p = t.p[sel]
    t.col[sel] = mix(t.col[sel], P["concrete_light"], 0.5 * step(0.52, 0.70, noise(p, 0.9, 3, 21)))
    if rim is not None:
        w = step(0.60, 0.05, rim + 0.9 * (noise(p, 2.0, 5, 22) - 0.5)) * step(0.30, 0.50, noise(p, 0.8, 2, 23))
        t.col[sel] = mix(t.col[sel], P["stain"], 0.62 * stains * w)
    # Speckled like cast concrete: short pale and cool flecks, finer than any stain.
    fleck = noise(p, (21, 26, 21), 3, 65)
    t.col[sel] = shade(t.col[sel], 7 * step(0.56, 0.68, fleck) - 7 * step(0.42, 0.30, fleck))
    # Weathered: darker, washed-out fields with ragged borders, and small pits.
    darken(t, sel, 5.0 * step(0.46, 0.64, noise(p, 1.2, 5, 62)) + 12.0 * step(0.70, 0.76, noise(p, 19, 3, 63)) * step(0.45, 0.60, noise(p, 1.1, 2, 64)))
    t.h[sel] += 0.002 * noise(p, 20, 3, 24)


def tracks(t, sel, along, across, k, seed=0, wide=0.25):
    """Print of one track on a slab: sharp rows of cleats, worn away in places, on a smear of rubber. Metres; k: strength."""
    p = t.p[sel]
    q = np.stack([along, across, along * 0], 1).astype(np.float32)
    belt = step(wide / 2 + 0.01, wide / 2 - 0.01, np.abs(across)) * k
    kept = step(0.40, 0.54, noise(q, (1.6, 9.0, 1), 4, 80 + seed))
    cleat = step(-0.02, 0.05, np.abs((along / 0.085) % 1 - 0.5) - 0.24)
    smear = step(0.42, 0.62, noise(q, (0.8, 22, 1), 3, 81 + seed)) * step(wide * 0.75, wide * 0.4, np.abs(across)) * k
    smudge(t, sel, "gap", 0.80 * belt * kept * cleat * step(0.22, 0.40, noise(p, 24, 2, 82)))
    smudge(t, sel, "soot", 0.34 * smear)


def wounds(t, sel, d):
    """Round a hole in the damaged version. d: distance to the torn material."""
    p = t.p[sel]
    d = d + 0.10 * (noise(p, 9, 3, 25) - 0.5)
    smudge(t, sel, "soot", 0.80 * step(0.34, 0.06, d))
    bare = step(0.022, 0.012, d)
    t.col[sel] = mix(t.col[sel], P["steel"], bare)
    t.team[sel] *= 1 - bare


def cracks(t, sel, mask):
    """Breaks (paint_lib.fractures); the paint beside them keeps its colour, also the team's."""
    t.col[sel] = shade(t.col[sel], -26 * mask)
    t.h[sel] -= 0.006 * mask
