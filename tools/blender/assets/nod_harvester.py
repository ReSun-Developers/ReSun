"""Harvester of Nod: the shape of gdi_harvester.py (the original voxel models are the same) in the paint of Nod's vehicles (skin, enamel and sign of
nod_tick_tank.py): red cab, near black frames, paler ribs, the Brotherhood's sign in place of the number.
The grabber of Nod's refinery gets its container in this paint as well: grabber.load_paint() calls livery()."""
import gdi_harvester as gdi
from gdi_harvester import CLIPS, JOINTS, PARTS, shape  # noqa: F401

NAME = "nod_harvester"
FOLDER, ART = "vehicles/nod", "vehicles/nod_harvester_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = gdi.BEVEL, gdi.SHARP
WHITE = ((236, 242, 255), (222, 232, 255))


CHIPS = (  # x, y, z, radius: where the enamel is broken, and nowhere else
    (0.36, 0.99, 0.80, 0.06), (-0.43, 0.10, 0.83, 0.05), (0.32, 0.84, 0.92, 0.04),
    (0.33, -1.46, 0.52, 0.09), (0.31, -1.46, 0.93, 0.05), (-0.32, -1.46, 0.74, 0.07), (-0.17, -1.46, 0.45, 0.05))


def chips(t, sel):
    """Short dark chips on a few edges, as large as those of tank.enamel(), which would put them on all."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p, d = t.p[sel], m.edge_distance(t)[sel]
    near = np.max([step(r, 0.6 * r, np.linalg.norm(p - np.array(q, np.float32), axis=1)) for *q, r in CHIPS], axis=0)
    w = near * step(0.0095, 0.0065, d + 0.026 * (noise(p, 30, 3, 433) - 0.44))
    t.col[sel] = mix(t.col[sel], m.P["primer"], step(0.0, 0.45, w))
    t.team[sel] = 1 - step(0.50, 0.90, w)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), w)


def livery(t, more=lambda t: None):
    """In the axes of the harvester. more: what the docked harvester has besides, painted before finish()."""
    import materials as m
    import materials_nod as nod
    import nod_tick_tank as tank
    import numpy as np
    from paint_lib import step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, steep, top = np.abs(x), np.abs(n[:, 0]) > 0.7, n[:, 2] > 0.8
    m.edge_distance(t)
    red = t["team"] & ((z > 0.478) & (n[:, 2] > -0.6) | (y < -0.5))  # not the underside of the nose: a red dotted line below the windscreen
    # Dark steel in a few calm tones: cab sill, frames, side beams, paler ribs, rail and brackets.
    tank.skin(t, t["team"] & ~red, "machinery", 0, 21)
    s = t["frame"]
    ribs = s & (y > gdi.RIBS[0]) & (y < gdi.RIBS[1])
    tank.skin(t, s, "nod_main", 9, 22, wear=0.6, rust=0.2)
    tank.skin(t, ribs, "nod_dark", 12, 23, wear=0.6, rust=0.15)
    tank.skin(t, ribs & (z > 0.842) & (ax < 0.428) & ~(steep & (z < 0.907)), "nod_light", 12, 24, wear=0.6, rust=0.10)
    f = s & ~ribs & steep
    m.seam(t, f, np.where(y[f] > -0.5, np.abs(z[f] - 0.520), 9), "vehicle")
    s = t["steel"]
    tank.skin(t, s, "nod_light", 6, 25, wear=0.6, rust=0.2)
    f = s & (n[:, 2] > 0.7) & (z > 0.94) & (y > 0.3)
    m.hatch(t, f, x[f], y[f], (-0.150, 0.150, 0.380, 0.690), 4, 0.03, seams="flap")
    s = t["tank"]
    tank.skin(t, s, "machinery", -7, 26, wear=0.2, rust=0.25)
    gdi.sight_glasses(t)
    s = t["rust"]
    tank.skin(t, s, "machinery", 2, 27, rust=0.9)
    f = s & (ax < 0.2) & (z > 0.80)
    groove = step(0.13, 0.30, np.abs((y[f] / 0.036) % 1 - 0.5))
    m.darken(t, f, 15 * groove - 4)
    t.h[f] -= 0.007 * groove
    tank.skin(t, t["dark"], "machinery", -4, 28, wear=0.4)
    s = t["ochre"]
    tank.skin(t, s, "nod_main", 8, 29, rust=0.4)
    f = s & steep
    m.hatch(t, f, y[f], z[f], (-0.145, -0.015, 0.232, 0.338), 3, 0.02, seams="flap")
    # Cutter and wheels.
    tank.skin(t, t["fork"], "steel", -8, 30, rust=0.3)
    tank.skin(t, t["roller"], "machinery", -7, 31, wear=0.3)
    t.ao[t["roller"]] = np.maximum(t.ao[t["roller"]], 0.7)
    s = t["belt"]
    m.coat(t, s, "rubber", -4)
    cleat = step(0.12, 0.22, np.abs(((z[s] - y[s]) * 0.7 / 0.055) % 1 - 0.5))
    m.darken(t, s, 14 * cleat - 6)
    t.h[s] -= 0.008 * cleat
    gdi.paint_wheels(t, lambda sel: tank.skin(t, sel, "steel_dark", -8, 32, rust=0.3))
    gdi.paint_face(t, WHITE)
    tank.skin(t, t["face"] & ~(n[:, 1] > 0.9) & (z > 0.50), "nod_dark", 2, 33)
    more(t)
    # With the baked shadow lifted: finish() inks the corners where it is deep, and between ribs and frames that ink came out as jagged lines.
    baked, quiet = t.ao, ~red & (t.glow.max(1) < 0.01)
    t.ao = 0.55 + 0.45 * baked
    m.contact(t, quiet, 0.3)
    m.finish(t, quiet, 0.4)
    t.ao = baked
    # The owner's colour: calm enamel on the cab and on the two columns at the back.
    tank.enamel(t, red, 12, 6, chips=0)  # no cuts: one of them was a bright red dotted line above the headlamp
    chips(t, red)
    shoulder = red & (y > 0) & (np.abs(n[:, 2]) > 0.3) & (np.abs(n[:, 2]) < 0.93)
    t.rough[shoulder] = np.minimum(t.rough[shoulder] + 0.12, 0.85)
    f = red & steep & (y > 0.0)
    gdi.joint(t, red, t["face"] | t["team"] & ~red)
    flat = t.h.copy()
    gdi.flank_marks(t, f)
    vent = f & (y > 0.08) & (y < 0.30) & (z > 0.495) & (z < 0.592)
    t.h[vent], t.rough[vent] = flat[vent], 0.85  # the slopes of the slots shone white on the enamel
    gdi.glass(t, f, gdi.cab_window(t, f))
    f = red & (n[:, 2] > 0.35) & (y > 0.05) & (y < 0.80)
    m.seam(t, f, np.where(ax[f] > 0.235, np.abs(y[f] - 0.315), 9), "vehicle")
    # Black slots: hatch, back door.
    f = t["steel"] & top & (z > 0.94) & (y > 0.3)
    nod.nod_slot(t, f, ((y[f] / 0.036) % 1 - 0.5) * 0.036, np.minimum(0.090 - ax[f], 0.046 - np.abs(y[f] - 0.455)), 0.011, 0.008)
    f = t["steel"] & (n[:, 1] < -0.8) & (y < -1.42)
    nod.nod_slot(t, f, ((z[f] / 0.040) % 1 - 0.5) * 0.040, np.minimum(0.095 - ax[f], 0.060 - np.abs(z[f] - 0.750)), 0.012, 0.008)
    # The sign, once on each side: on the back frame, where the grabber's hooks do not hide it.
    f = t["frame"] & (y < gdi.RIBS[0]) & steep
    tank.sign(t, f, (y[f] + 1.295) * np.sign(x[f]), z[f] - 0.655, 0.175, worn=0.4, tone=165)
    clean = [v[red].copy() for v in (t.col, t.team, t.rough, t.metal, t.h)]
    gdi.soiled(t, 0.75, 0.22)
    for v, was in zip((t.col, t.team, t.rough, t.metal, t.h), clean):
        v[red] = was  # mud on the enamel turned pink
    gdi.worked(t, 0.9)
    gdi.exhaust_mouths(t)


def paint(t, variant):
    livery(t)
