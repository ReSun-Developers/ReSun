"""Section of the Nod laser fence, one cell, in pieces like a wall. After the original (NAFNCE): a bed of slanted bars in
the owner's colour between two steel rails, and three beams above it, a model of their own that the game hides while the
fence is off. The bed goes on through the posts."""
import walls

NAME = "nod_laser_fence"
FOLDER, ART = "structures/nod", "structures/nod/nod_laser_fence_art.tres"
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


def paint_bed(t, damaged):
    """Rails, bed and bars; the post has the same."""
    from paint_lib import fractures, metal, mix, noise, rgb, step, team_paint

    metal(t, t["rail"], rgb(142, 143, 156), 0.9, 0.5, 0.5)
    metal(t, t["bed"], rgb(26, 22, 23), 0.4, 0.8, 0.2)
    team_paint(t, t["bar"], 0.84, 0.70)
    s = t["rail bar"]
    t.col[s] = mix(t.col[s], rgb(104, 90, 68), 0.30 * step(0.5, 0.7, noise(t.p[s], 4, 4, 42)) * (1 - 0.7 * t.team[s]))
    if damaged:
        crack = fractures(t.p * 1.4) * t["rail bar"] * step(0.42, 0.52, noise(t.p, 1.9, 2, 32))
        t.col *= 1 - 0.8 * crack[:, None]
        t.h -= 0.004 * crack


def paint(t, variant):
    from paint_lib import metal, mix, noise, rgb, step

    import numpy as np

    p = t.p
    if variant.startswith("beams"):
        # The pattern goes on over the border of the cell.
        a = np.pi * p[:, 1]
        pulse = noise(np.column_stack((np.cos(a) / np.pi, np.sin(a) / np.pi, p[:, 2])), 9, 2, 71)
        t.glow[:] = mix(rgb(255, 26, 6), rgb(255, 120, 22), step(0.40, 0.62, pulse))
        t.col[:], t.rough[:], t.ao[:] = rgb(255, 70, 30), 0.4, 1.0
        return
    paint_bed(t, variant == "damaged")
    # Light of the beams on the bed, dark while the fence is off.
    s = t["bar bed rail"]
    t.glow[s] = rgb(255, 50, 20) * (0.34 * np.exp(-((p[s, 0] / 0.34) ** 2)) * (0.35 + 0.65 * t["bar"][s]))[:, None]
    s = t["debris"]
    metal(t, s, rgb(96, 94, 100), 1.0, 0.6, 0.4)
    if variant == "damaged":
        s = t["rail bed bar debris"]
        d = np.hypot(p[s, 0], p[s, 1] - 0.15) + 0.3 * (noise(p[s], 6, 4, 33) - 0.5)
        soot = step(0.75, 0.25, d)
        t.col[s] = mix(t.col[s], rgb(20, 19, 20), 0.80 * soot)
        t.rough[s] = np.maximum(t.rough[s], 0.9 * soot)
