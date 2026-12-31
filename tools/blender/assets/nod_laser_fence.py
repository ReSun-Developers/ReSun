"""Section of the Nod laser fence, one cell, in pieces like a wall. After the original (NAFNCE): a bed of slanted bars in
the owner's colour between two steel rails, and three beams above it, a model of their own that the game hides while the
fence is off. The bed goes on through the posts."""
import walls

NAME = "nod_laser_fence"
FOLDER, ART = "structures/nod", "structures/nod/nod_laser_fence_art.tres"
AO_IN_COLOUR = 0.0
SIZE = {"": 512, "damaged": 512, "beams": 128, "beams_damaged": 128}
VARIANTS = ("", "damaged", "beams", "beams_damaged")
PARTS = ["rail", "bed", "bar", "beam", "debris"]
CONNECTS = ("NOD_LASER_FENCE", "NOD_LASER_FENCE_POST")
BEAMS = (0.37, 0.72, 1.07)
# A section is part of a run between two posts, so it is joined at both ends along Y or at both ends along X.
RUN = [(0, walls.masks(lambda m: m & walls.N)), (90, walls.masks(lambda m: m & walls.E))]
PIECES = {"bed": (0, RUN), "beams": (0, RUN)}
# The beams do not move.
LOOPS = {"beams": (None, None, "ACTIVE"), "beams_damaged": (None, None, "ACTIVE")}
CLIP_DATA = {"beams": {"hidden_offline": True}}
WAITS_FOR = {"beams": "hidden_offline"}  # the same change makes the game show only the beams along the run
NO_SHADOW = ("beams", "beams_damaged")


def rail(b, side, y0, y1, ragged=(0.0, 0.0)):
    """Steel rail beside the bed, along Y. ragged: how far its outer edge ends before the inner one."""
    section = ((0.35, 0.0), (0.60, 0.0), (0.595, 0.045), (0.555, 0.08), (0.39, 0.08), (0.35, 0.05))
    rows = [[(side * x, y - s * cut * (x > 0.5), z) for x, z in section] for y, cut, s in ((y0, ragged[0], -1), (y1, ragged[1], 1))]
    # The outline runs counter-clockwise seen from +Y, the end the rail grows to.
    b.loft([r[::-1] if side > 0 else r for r in rows], "rail")


def bars(b, y0, y1, skip=()):
    """Bed with bars that lie across it at a slant."""
    b.face([b.bm.verts.new(p) for p in ((-0.36, y0, 0.012), (0.36, y0, 0.012), (0.36, y1, 0.012), (-0.36, y1, 0.012))], "bed")
    # Seven to a cell, evenly on into the next one.
    lean = 0.062
    for i in range(7):
        y = (i - 3) * 2.0 / 7
        if i in skip:
            continue
        lo = [(-0.355, y - 0.080 - lean, 0.012), (0.355, y - 0.080 + lean, 0.012), (0.355, y + 0.080 + lean, 0.012), (-0.355, y + 0.080 - lean, 0.012)]
        hi = [(-0.355, y - 0.055 - lean, 0.055), (0.355, y - 0.055 + lean, 0.055), (0.355, y + 0.055 + lean, 0.055), (-0.355, y + 0.055 - lean, 0.055)]
        b.prism(lo, hi, "bar")


def beam(b, z, y0, y1, r=0.028):
    b.tube([(0, y0, z), (0, y1, z)], r, 6, "beam")


def shape(b, variant):
    if variant.startswith("beams"):
        b.bone = "beams"
        for z in BEAMS[:2]:
            beam(b, z, -1.0, 1.0)
        for y0, y1 in ((-1.0, -0.42), (-0.30, -0.16), (0.30, 0.42), (0.55, 1.0)) if variant == "beams_damaged" else ():
            b.tube([(0, y0, BEAMS[2]), (0, y1, BEAMS[2])], 0.028, 6, "beam", cap=True)
        if variant == "beams":
            beam(b, BEAMS[2], -1.0, 1.0)
        return
    b.bone = "bed"
    if variant == "damaged":
        rail(b, -1, -1.0, -0.12, (0, 0.14))
        rail(b, -1, 0.24, 1.0, (0.10, 0))
        rail(b, 1, -1.0, 0.30, (0, -0.10))
        rail(b, 1, 0.52, 1.0, (0.08, 0))
        bars(b, -1.0, 1.0, skip=(3, 5))
        for x, y, s, yaw in ((0.46, 0.41, 0.13, 25), (-0.50, 0.05, 0.15, 50), (-0.78, 0.20, 0.10, 10), (0.76, 0.28, 0.11, 70), (0.15, 0.05, 0.12, 35), (-0.12, 0.60, 0.10, 65)):
            b.box((x, y, s * 0.30), (s, s * 0.8, s * 0.6), "debris", yaw=yaw, taper=s * 0.15)
    else:
        for s in (-1, 1):
            rail(b, s, -1.0, 1.0)
        bars(b, -1.0, 1.0)


def along(p, arms=False):
    """Places for the noise on the rails: they close after one cell, so that the concrete goes on over its border, in the next section as in
    the post. arms: p lies on the four arms of the post."""
    import numpy as np

    x, y, z = p.T
    if arms:
        x, y = np.where(np.abs(x) > np.abs(y), y, x), np.maximum(np.abs(x), np.abs(y))
    a = np.pi * y
    return np.stack([np.cos(a) / np.pi, np.sin(a) / np.pi * np.sign(x), np.abs(x) + 0.7 * z], 1).astype(np.float32)


def paint_bed(t, damaged, arms=False):
    """Rails of Nod's pale concrete, a black bed and bars in the owner's colour; the post has the same."""
    from materials_nod import calm_red, nod_slab
    from paint_lib import fractures, mix, noise, rgb, step

    import materials as m
    import numpy as np

    p, s = t.p, t["rail"]
    q = along(p, arms)
    r, far = np.hypot(p[:, 0], p[:, 1]), np.maximum(np.abs(p[:, 0]), np.abs(p[:, 1]))
    # The bed goes on over the edge of the cell: no worn edge and no rounding there, which draw a pale line across the rails; none on the bars.
    flat = ((far > 0.955) & t["rail"]) | t["bar"]
    t.edge[flat] = t.bend[flat] = 0
    tan = t.tan[t.on]
    tan[(far > 0.955) & t["rail"]] = 0, 0, 1
    t.tan[t.on] = tan
    if arms:
        # The slab in the middle has no direction. What stands on it leaves no dark places, which the buildup would show on the bare slab.
        q = np.where((far < 0.607)[:, None], p, q).astype(np.float32)
        posts = np.min([np.hypot(p[:, 0] - a, p[:, 1] - c) for a, c in ((0.84, 0), (0, 0.84), (-0.84, 0), (0, -0.84))], 0) < 0.24
        t.ao[(t["rail"] & (r < 0.66)) | (t["bar bed rail"] & (posts | (far < 0.66)))] = 1.0
    t.p = q
    n = int(s.sum())
    nod_slab(t, s, np.full(n, 9.0), np.full(n, 9.0), None, 0.7)
    t.p = p
    out = np.maximum(np.abs(p[s, 0]), np.abs(p[s, 1]))
    if arms:  # where the fences cross, the concrete is stained ochre, as in the original
        stain = step(0.94, 0.72, out) * step(0.62, 0.68, r[s]) * step(0.40, 0.60, noise(p[s], 3.4, 4, 81))
        t.col[s] = mix(t.col[s], rgb(150, 124, 66), 0.72 * stain)
    m.darken(t, s, 5 * step(0.04, 0.0, p[s, 2]) + 7 * step(0.55, 0.72, noise(q[s], 11, 4, 82)))
    m.smudge(t, s, "mud", 0.40 * step(0.075, 0.0, p[s, 2]) * step(0.40, 0.62, noise(q[s], 7, 3, 83)))
    s = t["bed"]
    m.coat(t, s, "gap")
    m.smudge(t, s, "mud", 0.30 * step(0.45, 0.70, noise(p[s], 5, 4, 84)))
    t.rough[s], t.metal[s] = 0.9, 0
    s = t["bar"]
    calm_red(t, s, 0.0, (), 6, None, 2.0)
    slope = step(0.85, 0.6, np.abs(t.n[s, 2]))
    m.darken(t, s, 16 * step(0.052, 0.012, p[s, 2]) + 10 * slope)
    t.rough[s] = np.maximum(t.rough[s], 0.62 + 0.23 * slope)
    m.smudge(t, s, "mud", 0.22 * step(0.5, 0.7, noise(p[s], 4, 4, 42)))
    if damaged:
        crack = fractures(p * 1.4) * t["rail bar"] * step(0.44, 0.56, noise(p, 1.9, 2, 32))
        m.darken(t, np.ones(len(p), bool), 20 * crack)
        t.h -= 0.005 * crack


def rubble(t, s):
    """Broken concrete of the rails."""
    from paint_lib import noise, rgb

    import materials as m
    import numpy as np

    p = t.p[s]
    t.col[s] = np.broadcast_to(rgb(118, 116, 124), (len(p), 3))
    m.darken(t, s, 26 * (noise(p, 14, 4, 87) - 0.5) + 14 * (noise(p, 40, 2, 88) - 0.5) + 8 * (1 - t.ao[s]))
    t.rough[s], t.metal[s] = 0.95, 0
    t.h[s] += 0.010 * noise(p, 16, 3, 89)


def paint(t, variant):
    from paint_lib import mix, noise, rgb, step

    import materials as m
    import numpy as np

    p = t.p
    if variant.startswith("beams"):
        # The pattern goes on over the border of the cell.
        a = np.pi * p[:, 1]
        pulse = noise(np.column_stack((np.cos(a) / np.pi, np.sin(a) / np.pi, p[:, 2])), 9, 2, 71)
        t.glow[:] = mix(rgb(255, 22, 5), rgb(255, 98, 16), step(0.42, 0.62, pulse))
        t.col[:], t.rough[:], t.ao[:] = rgb(255, 60, 26), 0.4, 1.0
        return
    paint_bed(t, variant == "damaged")
    s = t["debris"]
    if s.any():
        rubble(t, s)
    if variant == "damaged":
        s = t["rail bed bar debris"]
        d = np.hypot(p[s, 0], p[s, 1] - 0.15) + 0.5 * (noise(p[s], 5, 4, 33) - 0.5)
        m.smudge(t, s, "gap", 0.75 * step(0.80, 0.15, d) * step(1.0, 0.85, np.abs(p[s, 1])))
    # Light of the beams on the bed, dark while the fence is off.
    s = t["bar bed rail"]
    t.glow[s] = rgb(255, 44, 16) * (0.17 * np.exp(-((p[s, 0] / 0.30) ** 2)) * (0.30 + 0.70 * t["bar"][s]))[:, None]
