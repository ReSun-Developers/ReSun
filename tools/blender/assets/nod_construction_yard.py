"""Construction Yard of Nod (GACNST in Nod's colours), 3x3 cells: the building of gdi_construction_yard.py in Nod's paint.

One design for both sides in the original, whose two sprites differ only in the owner's colour. Shape, lamps, crane, fans and the clips come from GDI's yard; own are the dark steel
of hood, sheet and walls, the owner's red where the sprite has it, and the vehicle: nod_mcv.py, which livery() below paints both whole and unfolded."""
import math

import gdi_construction_yard as gdi
import gdi_mcv as mcv
import numpy as np
from gdi_construction_yard import (AO_IN_COLOUR, ARCH, BEACON, BED, BEVEL, BOOM_ROT, CHASE, CLIP_DATA, CRATE, DOUBLE, EAVE, EDGE, ENDS, FAN_X, FANS, FLICKER, FRAME, JOINT, KNEE,  # noqa: F401
                                   LAMPS, LAMPS_OUT, LOOPS, MCV, MIDDLE, NO_CLIP, PARTS, POD, POD_ROT, RIDGE, SECONDS, SHARP, SIZE, VARIANTS, WALL, Y0, Y1,
                                   buildup, lights, slope_z)

NAME = "nod_construction_yard"
FOLDER, ART = "structures/nod", "structures/nod/nod_construction_yard_art.tres"
# The light in the hall as GDI's, at half its power: on Nod's paler floor that burned a white field.
LAMPS_ON = {"hall": ("PRODUCTION", SECONDS, (-0.95, -0.30, 0.80), 4.6, (1.0, 0.97, 0.88), [(round(SECONDS * i / 20, 3), round(7.2 * (v / 44) ** 2.8, 2)) for i, v in enumerate(FLICKER)], 2.3)}
SOURCES = [({gdi.NAME: NAME, "gdi_mcv": "nod_mcv"}[name], *rest) for name, *rest in gdi.SOURCES]


def shape(b, variant):
    """GDI's yard, but the ramp ends with the lean-to that it leans on instead of standing out past its corner."""
    gdi.shape(b, variant)
    stone = b.ids.get("stone")
    ends = {v for f in b.bm.faces if f[b.part] == stone for v in f.verts if v.co.z < 0.36 and v.co.x > 2.5 and v.co.y > 2.8}
    for v in ends:
        v.co.y -= 0.175


# --- Paint. Tones are steps of L on the neutral paint below the owner's colour; the numbers were set by measuring every part in the game
# picture against the same place in the sprite.

TONE = dict(arch=41, frame=20, slope=8, skirt=4, under=2, lip=0, stack=30, bar=16)


def bay(x):
    """Metres along the arch from its left foot, for places on or near it: (x, z)."""
    pts = np.array(ARCH, np.float32)
    best, arc, run_ = np.full(len(x), 9.0), np.zeros(len(x)), 0.0
    for a, c in zip(pts, pts[1:]):
        w = np.linalg.norm(c - a)
        k = np.clip((x - a) @ (c - a) / w**2, 0, 1)
        d = np.linalg.norm(x - a - k[:, None] * (c - a), axis=1)
        arc, best = np.where(d < best, run_ + k * w, arc), np.minimum(d, best)
        run_ += w
    return arc


def paint_roof(t):
    """Old pressed sheet between the ribs, dark grey with a trace of dust; dark red below, as in the sprite."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    n, roof = t.n, t["roof"]
    outside = roof & (n[:, 2] - 0.6 * n[:, 0] > 0.05) & (np.abs(n[:, 1]) < 0.5)
    m.coat(t, roof, "team", TONE["under"])
    s = outside
    a, i = bay(np.stack([x[s], z[s]], 1)), np.floor((y[s] - LAMPS[0]) / 0.667)
    m.coat(t, s, "steel_dark", -5, 3)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 25 + 5 * ((i * 0.618) % 1 - 0.5))
    # Corrugated from the foot to the ridge; one lap joint in every bay, never at the same height.
    wave = 0.5 + 0.5 * np.cos((y[s] - LAMPS[0]) / 0.0953 * math.tau)
    m.darken(t, s, 8 * (1 - wave))
    t.h[s] += 0.010 * wave
    lap = np.array((2.45, 1.35, 2.95, 1.85, 2.60, 1.55))[np.clip(i, 0, 5).astype(int)]
    m.seam(t, s, a - lap, "roof")
    p = np.stack([y[s], a, a * 0], 1).astype(np.float32)
    side = np.abs((y[s] - LAMPS[0]) / 0.667 % 1 - 0.5) * 2
    m.smudge(t, s, "stain", 0.16 * step(0.49, 0.62, noise(p, (3.4, 1.7, 1), 5, 150)) * step(0.35, 0.6, noise(p, (11, 4, 1), 3, 154)))
    m.smudge(t, s, "gdi_olive", 0.10 * step(0.50, 0.72, noise(p, (9, 1.3, 1), 5, 151) + 0.10 * side))
    m.smudge(t, s, "soot", 0.45 * step(0.50, 0.66, noise(p, (7, 0.8, 1), 4, 152)) * step(0.1, 0.8, side))


def team(t, sel, tone, bites, seed, spots=(), low=None):
    """nod_team, but its scratches and chips stay in a few clusters: spots (x, y, z, radius), or where a broad noise is highest. Large faces are
    calm sheet in between: all of its marks on eighteen square metres would look like marble."""
    import materials as m
    import materials_nod as nod
    from paint_lib import mix, noise, step

    nod.nod_team(t, sel, tone, bites, seed, low)
    worn = t.col[sel].copy(), t.team[sel].copy(), t.rough[sel].copy()
    p = t.p[sel]
    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.team[sel] = 0, 1
    m.darken(t, sel, 6 * step(0.40, 0.62, noise(p, 1.6, 4, 260 + seed)) + 7 * (noise(p, 16, 3, 264 + seed) - 0.5) + 3)
    fringe = 0.5 * (noise(p, 5, 4, 300 + seed) - 0.5)
    if spots:
        k = np.max([step(1.0, 0.72, np.linalg.norm(p - np.float32(q[:3]), axis=1) / q[3] + fringe) for q in spots], axis=0)
    else:
        k = step(0.60, 0.66, noise(p, 1.5, 2, 310 + seed) + 0.25 * fringe)
    k = np.maximum(k, 0.12)
    t.col[sel], t.team[sel], t.rough[sel] = mix(t.col[sel], worn[0], k), 1 - k * (k > 0.2) * (1 - worn[1]), np.maximum(worn[2], 0.45)


def paint_red(t):
    """Ribs, frames, slope, fascia, stacks in the owner's colour."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    n = t.n
    rib = t["rib ridge"]
    team(t, rib & (x <= RIDGE[0]), TONE["arch"], 0.35, 1, [(-0.35, LAMPS[4], 1.56, 0.20), (-2.80, LAMPS[2], 0.45, 0.30)])
    feet = [(2.46, y, 0.10, 0.42) for y in (Y0 + 0.085, Y1 - 0.07)]
    team(t, rib & (x > RIDGE[0]), TONE["frame"], 0.8, 2, [*feet, (1.15, Y0, 1.4, 0.34)], z[rib & (x > RIDGE[0])])
    team(t, t["stack"], TONE["stack"], 0.6, 3, [(-1.13, 1.74, 1.45, 0.24)])
    s = t["stack"]
    big = np.hypot(x[s] + 1.30, y[s] - 1.85) < 0.24
    m.smudge(t, s, "soot", 0.9 * step(0.14, 0.0, np.where(big, 2.07, 1.94) - z[s] + 0.10 * (noise(t.p[s], 9, 3, 153) - 0.5)))
    s = t["slope"]
    team(t, s, TONE["slope"], 0.7, 4, [(0.72, 0.27, 1.6, 0.36), (1.25, 2.55, 1.3, 0.40), (2.30, -0.55, 0.7, 0.42)])
    s = t["slope"] & (n[:, 2] > 0.5) & (x > RIDGE[0]) & (z > EAVE[1] - 0.05)
    u, v = y[s], (x[s] - RIDGE[0]) / math.cos(math.radians(gdi.PITCH))
    # Weak pressed ribs run down the slope. Only two joints, between the fans and not at equal distances: more of them read as boards.
    crest = 0.5 + 0.5 * np.cos((u - Y0) / 0.232 * math.tau)
    m.darken(t, s, 4.5 * (1 - crest))
    t.h[s] += 0.008 * crest
    joints = np.array((0.25, 1.50))
    m.darken(t, s, 3.0 * (np.array((0.2, -0.5, 0.4))[np.searchsorted(joints, u)]))
    joint = step(0.013, 0.005, np.min(np.abs(u[:, None] - joints), axis=1))
    m.darken(t, s, 13 * joint * step(0.25, 0.45, noise(t.p[s], 2.3, 3, 157)))
    t.h[s] -= 0.006 * joint
    m.seam(t, s, v - (KNEE[0] - RIDGE[0]) / math.cos(math.radians(gdi.PITCH)), "roof")
    # Broad soft stains of soot and rain, a little of it below the fans.
    fan = np.min([np.hypot(v - (FAN_X - RIDGE[0]) / math.cos(math.radians(gdi.PITCH)), u - at) for at in FANS], axis=0)
    m.smudge(t, s, "soot", 0.22 * step(0.44, 0.34, fan + 0.12 * (noise(t.p[s], 7, 3, 155) - 0.5)))
    q = np.stack([u, v, u * 0], 1).astype(np.float32)
    m.darken(t, s, 10 * (step(0.36, 0.66, noise(q, (1.5, 0.8, 1), 3, 156)) - 0.4))
    m.darken(t, s, 6 * step(0.50, 0.70, noise(q, (3.6, 0.9, 1), 3, 158)))
    s = t["slope"] & (z < EAVE[1] - 0.05)
    m.darken(t, s, 9)


def paint_foot(t):
    """The lean-to in the owner's colour, dark, with slots; the ramp of concrete before it, whose outer face is black."""
    import materials as m
    import materials_nod as nod
    from paint_lib import noise

    x, y, z = t.p.T
    s = t["skirt"]
    team(t, s, TONE["skirt"], 0.8, 5, [(2.6, -0.9, 0.2, 0.34), (2.6, 1.95, 0.3, 0.36)])
    s = s & (t.n[:, 0] + t.n[:, 2] > 0.5) & (np.abs(t.n[:, 1]) < 0.4)
    u, v = y[s], np.where(z[s] > 0.405, 0.5 + (2.62 - x[s]) * 1.07, z[s])
    at = np.array((-0.30, 0.62, 1.16, 1.98))
    m.darken(t, s, 5.0 * ((np.searchsorted(at, u) * 0.618) % 1 - 0.5))
    m.seam(t, s, np.min(np.abs(u[:, None] - at), axis=1))
    for a in (-0.55, 0.02, 0.89, 1.42, 2.22):
        m.hole(t, s, u, v, (a - 0.10, a + 0.10, 0.565, 0.615), frame=0)
    s = t["stone"] & (z < 0.40)
    p = t.p[s]
    nod.nod_slab(t, s, np.full(len(p), 9.0), np.full(len(p), 9.0), warm=True, stains=1.2)
    m.retint(t, s, strong=0.75)
    m.darken(t, s, 21)
    m.seam(t, s, np.min(np.abs(p[:, 1][:, None] - np.array((-0.10, 0.85, 1.80))), axis=1), "slab")
    m.smudge(t, s, "soot", 0.35 * m.step(0.5, 0.66, noise(p, (6, 2, 6), 4, 157)))
    m.darken(t, s & (t.n[:, 1] < -0.5), -16)
    return s & (t.n[:, 0] > 0.75)


def paint_hood(t):
    """Dark steel with ochre streaks from its rim, a black slot, vents below it."""
    import materials as m
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    s = t["stone"] & (z > 0.52)
    m.coat(t, s, "steel_dark", -6)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 13)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    p = np.stack([y[s], x[s] + z[s], z[s] * 0], 1).astype(np.float32)
    m.seam(t, s, np.min(np.abs(y[s][:, None] - np.array((-0.05, 1.70))), axis=1), "wall")
    m.smudge(t, s, "stain", 0.72 * step(0.48, 0.62, noise(p, (4.0, 1.4, 1), 5, 160)) * step(0.35, 0.60, noise(p, (14, 3, 1), 3, 163)))
    m.smudge(t, s, "soot", 0.45 * step(0.50, 0.70, noise(p, (13, 0.8, 1), 4, 161)))
    m.smudge(t, s, "gdi_olive", 0.40 * step(0.52, 0.74, noise(p, (18, 1.8, 1), 4, 162)))
    end = s & (t.n[:, 1] < -0.6)
    m.darken(t, end, -24)
    lower = s & (t.n[:, 0] > 0.8) & (z < 0.905) & (x > 2.04)
    m.darken(t, lower, 2)
    vent = step(0.02, 0.06, np.abs((y[lower] / 0.12) % 1 - 0.5) - 0.18) * step(0.004, -0.004, np.abs(z[lower] - 0.855) - 0.028) * (np.abs(y[lower] - MIDDLE) < 1.60)
    t.col[lower] = mix(t.col[lower], m.P["gap"], vent)
    t.h[lower] -= 0.010 * vent


def sign(t, s, right, up, width, keep):
    """The Brotherhood's sign on the texels s: its frame in the owner's colour on a black shield. right, up: metres from its middle; keep: 0 where it has worn off."""
    import materials as m
    from paint_lib import mix, nod_emblem, nod_shield, stamp

    u, v = right / width + 0.5, up / width + 0.5
    t.col[s] = mix(t.col[s], m.P["gap"], 0.95 * stamp(nod_shield(), u, v) * (0.35 + 0.65 * keep))
    mark = stamp(nod_emblem(), u, v) * keep
    t.col[s], t.team[s] = mix(t.col[s], np.float32((0.80, 0.80, 0.80)), mark), mark


def paint_walls(t):
    """Gable wall of ribbed steel with one bar in the owner's colour; the back wall with containers and lamps."""
    import materials as m
    import materials_nod as nod
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    n, s = t.n, t["wall"]
    m.coat(t, s, "steel_dark", 0)
    m.retint(t, s, to=(270, 1.5))
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    outer = s & (np.abs(n[:, 2]) < 0.5) & ((y < WALL + 0.12) | (y > Y1 - 0.12))
    u = np.where(np.abs(n[outer, 0]) > 0.7, y[outer], x[outer])
    wave = 0.5 + 0.5 * np.cos(u / 0.130 * math.tau)
    m.darken(t, outer, 12 * (1 - wave))
    t.h[outer] += 0.014 * wave
    p = np.stack([u, z[outer] * 0, z[outer]], 1).astype(np.float32)
    m.smudge(t, outer, "soot", 0.40 * step(0.52, 0.70, noise(p, (11, 1, 1.0), 4, 170)))
    m.smudge(t, outer, "stain", 0.25 * step(0.56, 0.74, noise(p, (17, 1, 1.4), 4, 171)))
    g = s & (n[:, 1] < -0.7) & (y < WALL + 0.05)
    u, v = x[g], z[g]
    one = np.zeros(len(g), bool)
    one[np.flatnonzero(g)[np.abs(v - 0.85) < 0.042]] = True
    nod.nod_team(t, one, TONE["bar"], 0.5, 6)
    m.seam(t, g, np.abs(v - 0.85) - 0.047, "vehicle")
    door = m.box(u, v, 0.66, 1.80, 0.0, 0.62)
    edge = step(-0.075, -0.070, door) * (v > 0.02)
    t.col[g] = mix(t.col[g], m.P["machinery"], edge)
    t.h[g] += 0.015 * edge
    # Inside of the back wall.
    s = s & (n[:, 1] < -0.7) & (y > 2.0)
    m.coat(t, s, "nod_dark", -8)
    u, v = x[s], z[s]
    for a, w, low, high, name in ((-1.75, 0.62, 0.05, 0.44, "nod_main"), (-1.10, 0.62, 0.05, 0.44, "gdi_red"), (-1.68, 0.60, 0.45, 0.84, "gdi_red"), (-1.05, 0.62, 0.45, 0.84, "nod_light")):
        m.raised(t, s, u, v, (a, a + w, low, high), 0, 0.03, 0.02, name)
        d = m.box(u, v, a + 0.04, a + w - 0.04, low + 0.04, high - 0.04)
        m.darken(t, s, 8 * step(0.0, 0.05, np.abs((u / 0.075) % 1 - 0.5) - 0.25) * (d > 0))
    m.hole(t, s, u, v, (0.25, 1.05, 0.02, 0.92), "gap", 0, 0.06)
    for a in (-1.55, -0.55, 0.40):
        lit = step(-0.004, 0.004, m.box(u, v, a, a + 0.5, 1.08, 1.13)) * (v < 1.5)
        t.col[s] = mix(t.col[s], np.array((1.0, 0.92, 0.78), np.float32), lit)
        t.glow[s] = mix(t.glow[s], np.array((0.75, 0.52, 0.26), np.float32), lit)


def paint_steel(t, vehicle):
    import materials as m
    import materials_nod as nod

    x, y, z = t.p.T
    m.coat(t, t["dark"], "gap")
    s = t["steel"] & ~vehicle
    m.coat(t, s, "steel_dark", 2)
    nod.nod_steel(t, t["frame"], "nod_panel", 8)
    # The cowls of the fans: dull dark steel, black inside.
    ring = np.min([np.hypot(np.hypot(t.p[s, 0] - FAN_X, t.p[s, 2] - slope_z(FAN_X)), t.p[s, 1] - at) for at in FANS], axis=0)
    rim = np.flatnonzero(s)[ring < 0.345]
    m.coat(t, rim, "steel_dark", -7, 2)
    m.retint(t, rim, to=(270, 1.5))
    t.metal[rim], t.rough[rim] = 0, 0.7
    t.ao[rim] = np.maximum(t.ao[rim], 0.80)
    s = t["lamp"]
    m.coat(t, s, "machinery")
    lens = s & (z > np.where(y < WALL, np.where(z < 1.2, 0, RIDGE[1] + FRAME + 0.015), 1.765))
    t.col[lens], t.glow[lens], t.rough[lens] = (0.94, 0.55, 0.16), (0.72, 0.32, 0.05), 0.35
    s = lens & (np.hypot(x - BEACON[0], y - BEACON[1]) < 0.10)  # the turning light is pale yellow, not orange like the lamps on the roof
    t.col[s], t.glow[s] = (0.96, 0.91, 0.58), (0.72, 0.66, 0.34)


def paint_floor(t):
    """Grey work floor: threshold of the hall, traces of the MCV that drove up here, ochre stains at the front corner, dirt inside."""
    import materials as m
    import materials_nod as nod
    from paint_lib import noise, step

    s = t["floor"]
    p = t.p[s]
    u, v, _ = p.T
    e = np.array(EDGE, np.float32)
    rim = np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    corner = step(0.7, 2.3, u) * step(-0.8, -1.5, v)  # where the sprite has its stains
    nod.nod_slab(t, s, np.where(corner > 0.3, rim, 9.0), np.full(len(p), 9.0), warm=True, stains=1.0)
    # The floor of this yard is grey in the sprite, neither sandy nor lilac.
    m.retint(t, s, strong=0.25)
    m.smudge(t, s, "stain", 0.95 * corner * step(0.75, 0.2, rim + 0.5 * (noise(p, 2.4, 5, 176) - 0.5)) * step(0.40, 0.55, noise(p, 1.9, 3, 177)))
    m.darken(t, s, 19)
    m.darken(t, s & (t.n[:, 2] < 0.9), 8)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    band = m.box(u, v, -2.80, 0.24, -1.30, -1.12)  # right under the frame
    m.stripes(t, s, (u - v) * 0.707, step(-0.004, 0.006, band), 0.32, 0.7)
    for i, x0 in enumerate((MCV[0] - 0.67, MCV[0] + 0.67)):  # the MCV came from the south
        m.tracks(t, s, v, u - x0, 0.34 * step(-3.0, -2.75, v), 2 + i, 0.30)
    for i, (x0, k) in enumerate(((-1.95, 0.26), (-1.05, 0.26))):  # traffic of the hall
        m.tracks(t, s, v, u - x0 - 0.10 * np.sin(v * 1.3 + i), k * step(-3.0, -2.6, v), 6 + i, 0.20)
    for a, c, size in ((1.15, -2.72, 0.16), (-0.30, -1.95, 0.13), (-1.70, -0.75, 0.16)):  # oil
        d = np.hypot((u - a) * 0.8, v - c) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.55 * step(size, size * 0.4, d))
    m.darken(t, s, 9 * step(0.55, 0.70, noise(p, (1.1, 1.6, 1), 4, 178)))
    # The floor of the hall is darker than the yard, evenly from the threshold to the back: no shade of parts that come later in the buildup.
    m.darken(t, s, 13 * step(-1.16, -1.02, v + 0.10 * (noise(p, 3.0, 4, 179) - 0.5)) * step(2.45, 2.30, u))


def livery(t, q, n, on):
    """Nod's paint on the MCV: the plates, seams and hatches of gdi_mcv.py on dark steel instead of ochre, the covers of the tracks in the owner's
    colour as well as cab, nose and beam. q, n: places and normals in the vehicle's own coordinates."""
    import materials as m

    mcv.paint_vehicle(t, q, n, on)
    plain = on & (t.team < 0.5) & (t.glow.max(1) < 0.05) & (t.metal < 0.5)
    m.retint(t, plain, to=(270, 1.5))
    m.darken(t, on & t["hull hood pod glasshouse"] & plain, 3)
    lid = on & t["lid"] & (n[:, 2] > 0.2)
    m.darken(t, lid, -14)
    t.team[lid] = 1
    m.darken(t, on & t["cab hood"] & (t.team > 0.5), -20)
    # The cheeks of the tracks: the same colour, dark, above the mud.
    cheek = on & t["pod"] & (t.glow.max(1) < 0.05)
    t.team[cheek] = 1
    m.darken(t, cheek, -4)


def red_beam(t, q, n, on, ends):
    import materials as m

    mcv.paint_boom(t, q, n, on, ends)
    m.darken(t, on & t["boom"] & (t.team > 0.5), -21)


def wear(t, on, ground=0.0):
    """mcv.wear, but the owner's colour is bare in a few places only: red with pale chips along every edge looks like marble."""
    import materials as m
    from paint_lib import mix, noise, step

    red = on & (t.team > 0.5)
    was = t.col[red].copy(), t.team[red].copy()
    mcv.wear(t, on, ground)
    k = 0.10 + 0.85 * step(0.56, 0.62, noise(t.p[red], 1.9, 2, 320))
    t.col[red], t.team[red] = mix(was[0], t.col[red], k), was[1] + (t.team[red] - was[1]) * k
    # Faded and dusty in soft patches, not one even red like plastic.
    p = t.p[red]
    m.darken(t, red, 11 * (step(0.34, 0.68, noise(p, 3.2, 4, 321)) - 0.4) + 6 * (noise(p, 22, 3, 322) - 0.5))
    m.smudge(t, red, "stain", 0.22 * step(0.52, 0.72, noise(p, 5.5, 4, 323)))


def paint_mcv(t):
    """The whole vehicle: nod_mcv.py."""
    import materials as m
    from paint_lib import noise, step

    on = np.ones(len(t.p), bool)
    livery(t, t.p, t.n, on)
    tilt = (1.8, 0, 0)
    red_beam(t, mcv.turned(t.p, mcv.JOINT, tilt), mcv.turned(t.n, 0, tilt), on, (1.15, 1.61, 2.125))
    wear(t, on)
    m.contact(t, on, 0.3)
    m.finish(t, ~t["flood tail"], 0.4)
    # The sign, on a plain plate of the hood without seams or hatches, upright when one looks along the vehicle.
    x, y, _ = t.p.T
    s = t["hood"] & (t.n[:, 2] > 0.95) & (np.abs(x - 0.32) < 0.262) & (np.abs(y - 0.16) < 0.235)
    p = t.p[s]
    m.coat(t, s, "steel_dark", -8)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 6 * (noise(p, 5, 4, 331) - 0.5) + 4 * step(0.012, 0.0, m.box(p[:, 0], p[:, 1], 0.058, 0.582, -0.075, 0.395)))
    t.metal[s], t.rough[s], t.h[s] = 0, np.maximum(t.rough[s], 0.45), np.median(t.h[s])
    sign(t, s, p[:, 0] - 0.32, p[:, 1] - 0.16, 0.40, step(0.70, 0.64, noise(p, 11, 3, 24)))


def paint_parts(t, variant):
    import materials as m
    from paint_lib import noise, step

    crate, beam = t["crate cart"], t["boom keel"]
    m.coat(t, t["steel"], "steel_dark", 0)
    m.coat(t, t["dark"], "machinery")
    s = t["blade"]
    m.coat(t, s, "steel_dark", -20)
    t.metal[s] = 0
    if variant.startswith("fans"):
        m.darken(t, t["steel"], 17)
        t.metal[:] = 0
        t.ao[:] = np.maximum(t.ao, 0.55)
    if crate.any():
        t.ao[beam] = np.maximum(t.ao[beam], 0.70)  # the sections slide out of each other
        red_beam(t, mcv.turned(t.p, JOINT, BOOM_ROT), mcv.turned(t.n, 0, BOOM_ROT), beam, ENDS)
        wear(t, beam, 0.05)
        m.contact(t, beam, 0.3)
        paint_crate(t, crate)
    rest = ~beam & ~crate
    m.retint(t, rest, to=(270, 1.5))
    m.rubbed(t, rest)
    m.smudge(t, rest, "soot", 0.40 * step(0.52, 0.70, noise(t.p[rest], 14, 4, 190)))
    m.contact(t, rest)
    m.finish(t, np.ones(len(t.p), bool), 0.4)


def paint_crate(t, both):
    """A steel box with three bands on a flat cart of dark steel."""
    import materials as m
    from paint_lib import noise, step

    s = t["crate"]
    x, y, z = t.p[s].T
    m.coat(t, s, "gdi_brown", -4)
    m.retint(t, s, strong=0.7)
    along = y - CRATE[1]
    band = np.min(np.abs(along[:, None] - np.array((-0.30, 0.0, 0.30))), axis=1)
    side = np.where(np.abs(t.n[s, 2]) > 0.5, x - CRATE[0], z - 0.185 - BED)
    m.darken(t, s, 9 * step(0.0, 0.05, np.abs((side / 0.058) % 1 - 0.5) - 0.28) * (band > 0.035))
    m.darken(t, s, 14 * step(0.030, 0.026, band))
    t.h[s] += 0.004 * step(0.030, 0.026, band)
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.72, noise(t.p[s], (9, 9, 5), 4, 191)))
    s = t["cart"]
    m.coat(t, s, "nod_light", 2)
    t.ao[s] = np.maximum(t.ao[s], 0.75)  # the crate stands on it only for a while
    deck = s & (t.n[:, 2] > 0.8)
    m.seam(t, deck, np.abs(((t.p[deck, 0] - CRATE[0]) / 0.0925) % 1 - 0.5) * 0.0925, "vehicle")
    m.rubbed(t, both)


def paint(t, variant):
    import materials as m
    import materials_nod as nod

    if variant in ("fans", "fans_damaged", "crane"):
        return paint_parts(t, variant)
    if variant == "ribs":  # in the shade, dull
        nod.nod_team(t, t["rib"], TONE["arch"] - 14, 0.3, 1)
        m.grime(t, t["rib"])
        t.rough[:] = np.maximum(t.rough, 0.65)
        return
    x, y, z = t.p.T
    # The hall is open and has lamps of its own: not as black inside as the baked shadow has it.
    inside = t["roof wall floor"] & (y > WALL - 0.4) & (y < Y1 - 0.12) & (x < 2.3) & ((z < 0.1) | (t.n[:, 1] < -0.7) | (t.n[:, 2] < 0) | (t.n[:, 0] > 0.3))
    t.ao[inside] = np.maximum(t.ao[inside], np.where(t["floor"][inside] & ((x[inside] < -1.9) | (y[inside] > 2.2)), 0.70, 0.55))
    s = t["floor"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)  # nor black fields where vehicle and walls will stand
    s = t["roof"] & (t.n[:, 2] < 0) & inside
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    s = t["roof"] & (t.n[:, 2] > 0.3) & (np.hypot(x + 1.5, y - 1.83) < 0.75)
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    # What lies open during the buildup before its cover comes: the slope under fans and hood, the floor under the ramp, the roof of the cab.
    if not variant:
        bare = t["slope"] & (t.n[:, 2] > 0.5) & (((np.abs(y - MIDDLE) < 1.85) & (x > 1.30)) | (np.min([np.hypot(x - FAN_X, y - at) for at in FANS], axis=0) < 0.40))
        t.ao[bare] = np.maximum(t.ao[bare], 0.9)
        bare = t["floor"] & (x > 2.35) & (y > -1.45) | t["skirt"]
        t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    t.ao[t["lip"]] = np.maximum(t.ao[t["lip"]], 0.65)
    bare = t["cab hull glasshouse glass"] & (t.n[:, 2] > 0.3) & (y > MCV[1] - 0.9)
    t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    # Everything that belongs to the MCV, in its own coordinates.
    q, qn = mcv.turned(t.p, MCV, (0, 0, 180)), mcv.turned(t.n, 0, (0, 0, 180))
    across = t["lid pod track"] & (x < 1.55)
    q[across], qn[across] = mcv.turned(t.p[across], POD, POD_ROT), mcv.turned(t.n[across], 0, POD_ROT)
    vehicle = t["hull cab lid pod track belly belt roller glasshouse glass flood boom keel"]
    for part in (paint_roof, paint_red, paint_hood, paint_walls, paint_floor):
        part(t)
    ramp_out = paint_foot(t)
    nod.nod_team(t, t["lip"], TONE["lip"], 0.3, 7)
    paint_steel(t, vehicle)
    livery(t, q, qn, vehicle)
    m.coat(t, t["keel"], "machinery")
    wear(t, vehicle, 0.05)

    red = t["rib ridge slope stack skirt lip"]
    hood = t["stone"] & (z > 0.52)
    sheet = t["roof wall"] | hood
    m.rubbed(t, t["steel frame"] & ~vehicle)
    m.flakes(t, hood & (t.n[:, 2] > 0.3), k=0.35)
    m.foot(t, t["wall"], 0.05)
    m.grime(t, sheet)
    m.contact(t, ~vehicle & ~t["lamp"])
    m.contact(t, vehicle, 0.3)
    m.finish(t, sheet | t["steel frame dark"] & ~vehicle)
    m.finish(t, vehicle & ~t["flood tail"], 0.4)
    # Black: slot of the hood, outer face of the ramp. Soft shade on the sheet beside the frames.
    s = hood & (x > 1.78) & (x < 2.05) & (z > 0.89) & (z < 1.20) & ((t.n[:, 0] < 0.9) | (x < 1.9)) & (np.abs(y - MIDDLE) < 1.64)
    nod.nod_black(t, s, 0.9)
    s = t["dark"] & (z > 0.9) & (x > RIDGE[0]) & (np.min([np.abs(y - at) for at in FANS], axis=0) < 0.34)
    nod.nod_black(t, s, 1.0)
    nod.nod_black(t, ramp_out, 0.85)
    s = t["slope"] & (t.n[:, 2] > 0.5) & (x > RIDGE[0])
    gap = np.minimum(np.abs(y[s] - (Y0 + 0.17)), np.abs(y[s] - (LAMPS[-1] - 0.085)))
    m.darken(t, s, 9 * m.step(0.11, 0.0, gap))
    # The cut-off edges of frame and ribs face the sun and would shine as a drawn line.
    s = t["rib"] & (np.abs(t.n[:, 1]) > 0.25) & (np.abs(t.n[:, 1]) < 0.9)
    m.darken(t, s, np.where(x[s] > RIDGE[0], 9, 11))
    t.rough[s] = 0.85
    # Light of the lamps in the hall on the containers and the floor in front of them.
    s = inside & (t.n[:, 1] < -0.7) & (y > 2.0) & (t.glow.max(1) < 0.1)
    t.glow[s] = 0.42 * t.col[s] * m.step(1.5, 0.3, z[s])[:, None]
    s = inside & t["floor"]
    t.glow[s] = 0.10 * t.col[s] * m.step(0.0, 2.0, y[s])[:, None]
    if variant == "damaged":
        paint_damage(t, red)


def paint_damage(t, red):
    """Soot and bare steel round the breaks, cracks around them, dead lamps."""
    from scipy.spatial import cKDTree

    import materials as m
    import materials_nod as nod
    from paint_lib import fractures, mix, noise, step

    x, y, z = t.p.T
    s = t["torn"]
    # Burnt dark steel; only in short places bare, and then dull.
    m.coat(t, s, "machinery", -9)
    m.smudge(t, s, "rust", 0.30 * step(0.52, 0.66, noise(t.p[s], 3.5, 4, 9)))
    t.col[s] = mix(t.col[s], np.float32((0.33, 0.315, 0.295)), 0.8 * step(0.58, 0.66, noise(t.p[s], 5.5, 3, 12)))
    t.metal[s], t.rough[s] = 0, 0.8
    # What one sees through the holes is black: the back of the hall, the room below the slope, the edge of the wall in its corner.
    s = t["floor wall roof"] & (y < Y1 - 0.12) & (x < 2.3) & (t.glow.max(1) < 0.1) & ((t["roof"] & (t.n[:, 2] < 0)) | ~t["roof"]) & (y > 0.7) & ((z < 0.1) | (t.n[:, 1] < -0.7) | t["roof"])
    k = step(0.7, 1.2, y[s])
    nod.nod_black(t, s, k)
    t.glow[s] *= (1 - k)[:, None]
    nod.nod_black(t, t["dark"] & (z > 0.5) & (x > RIDGE[0]), 1.0)
    s = t["wall"] & (t.n[:, 2] > 0.3) & (y > 2.6) & (x > RIDGE[0])
    m.darken(t, s, 26)
    t.metal[s], t.ao[s] = 0, 0.4
    for i in LAMPS_OUT:
        s = t["lamp"] & (np.abs(y - LAMPS[i]) < 0.12) & (z > 1.5)
        t.glow[s] = 0
        t.col[s] = m.P["machinery"]
    s = t["steel"] & (z > 1.2) & (x > 0.5) & (y > 0.3)  # two fans are burnt out
    m.smudge(t, s, "soot", 0.55 * step(0.36, 0.60, noise(t.p[s], 5, 4, 11)))
    hood, ramp = t["stone"] & (z > 0.52), t["stone"] & (z < 0.40)
    whole = t["roof rib slope lip wall stack skirt"] | hood
    d, _ = cKDTree(t.p[t["torn"]][::7]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.045)  # without its line of bare steel
    near = np.zeros(len(t.p), np.float32)
    near[whole] = step(0.52, 0.12, d) * t["roof slope"][whole]
    s = t["floor"]
    near[s] = 0.9 * step(1.5, 0.5, np.hypot(x[s] - 2.6, y[s] + 1.0))
    s = ramp
    near[s] = 0.8 * step(1.2, 0.4, np.abs(y[s] + 0.3))
    mask = fractures(t.p * 0.66) * step(0.42, 0.60, near + 0.42 * (noise(t.p, 1.6, 2, 32) - 0.25))
    m.cracks(t, slice(None), mask * ~t["lamp torn blade glass"])
    # Three breaks of their own run out into the hood: (y, metres across it from its back edge over the top and down the front).
    s = np.flatnonzero(hood & (y > 0.6) & (y < 2.5))
    p = np.stack([y[s], np.where(t.n[s, 0] > 0.8, 0.72 + 1.24 - z[s], x[s] - 1.43)], 1)
    p += 0.05 * np.stack([noise(t.p[s], 7, 3, 330 + i) - 0.5 for i in range(2)], 1)
    off = np.full(len(s), 9.0)
    for line in (((1.78, 0.30), (1.98, 0.24), (2.10, 0.33), (2.34, 0.27)), ((1.80, 0.66), (1.93, 0.78), (2.02, 0.98)), ((1.28, 0.42), (1.08, 0.50), (0.98, 0.45), (0.80, 0.53))):
        long, gone = sum(math.dist(a, c) for a, c in zip(line, line[1:])), 0.0
        for a, c in zip(np.array(line), np.array(line)[1:]):
            w = np.linalg.norm(c - a)
            k = np.clip((p - a) @ (c - a) / w**2, 0, 1)
            wide = 0.013 * (1 - 0.8 * (gone + k * w) / long)
            off = np.minimum(off, np.linalg.norm(p - a - k[:, None] * (c - a), axis=1) / wide)
            gone += w
    m.cracks(t, s, step(1.3, 0.7, off))
