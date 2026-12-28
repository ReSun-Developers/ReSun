"""Vulcan Cannon (GAVULC): two rotary guns between four humped ribs, on the ring of the GDI Component Tower.

After the turning sprite and the cameo. The body is only the collar around the tower's rim. Guns along +Y."""
import math

from gdi_component_tower import RING, WEAPON_PARTS, grooves, module, prune, solid, weapon_paint

NAME = "gdi_vulcan_cannon"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_vulcan_cannon_art.tres"
SIZE = {"": 256, "turret": 512}
VARIANTS = ("", "turret")
PARTS = WEAPON_PARTS
GUN_X, GUN_Z = 0.205, 0.275
SOCKETS = [("main", "turret", (0.0, 0.0, RING), 1.12, True, (-0.205, 0, 0.275))]


def hump(b, x, half, outline, part, top=None):
    """Rib that runs from front to back, its upper edges bevelled."""
    c = min(0.022, half * 0.4)
    middle = (sum(y for y, _ in outline) / len(outline), 0.22)

    def ring(at, k):
        return [(at, middle[0] + (y - middle[0]) * k, middle[1] + (z - middle[1]) * (k if z > 0.12 else 1)) for y, z in outline]

    with solid(b):
        b.loft([ring(x - half, 0.93), ring(x - half + c, 1.0), ring(x + half - c, 1.0), ring(x + half, 0.93)], part)


def gun(b, x):
    z = GUN_Z
    with b.at(loc=(x, 0, z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.40, "dark"), (0.095, -0.40, "dark"), (0.105, -0.36, "dark"), (0.105, 0.14, "steel"), (0.128, 0.16, "steel"),
                            (0.128, 0.30, "steel"), (0.108, 0.33, "dark"), (0.108, 0.40, "gun"), (0.0, 0.40, "gun")], 12)
        # Clamps that hold the barrels together.
        for y, r in ((0.66, 0.104), (0.985, 0.110)):
            b.lathe((0, 0, 0), [(0.0, y, "dark"), (r, y, "dark"), (r, y + 0.055, "dark"), (0.0, y + 0.055, "dark")], 12)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        px, pz = x + 0.068 * math.cos(a), z + 0.068 * math.sin(a)
        b.tube([(px, 0.40, pz), (px, 1.12, pz)], 0.027, 6, "gun")
        with b.at(loc=(px, 0, pz), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.027, 1.12, "gun"), (0.015, 1.12, "hole"), (0.0, 1.105, "hole")], 6)


def turret(b):
    from asset_lib import rect

    b.lathe((0, 0, 0), [(0.505, 0.0, "dark"), (0.505, 0.045, "dark"), (0.485, 0.06, "gold"), (0.470, 0.105, "gold"), (0.43, 0.115, "dark"), (0, 0.115, "dark")], 28)
    # Cradle with the feed between the ribs.
    b.loft([rect(0, -0.10, 0.10, 0.36, 0.34, 0.03), rect(0, -0.10, 0.34, 0.36, 0.34, 0.03), rect(0, -0.13, 0.42, 0.34, 0.26, 0.03)], "dark", floor=False)
    outer = [(-0.46, 0.10), (0.17, 0.10), (0.27, 0.19), (0.23, 0.36), (0.09, 0.50), (-0.13, 0.545), (-0.36, 0.47), (-0.48, 0.30)]
    inner = [(-0.42, 0.10), (0.19, 0.10), (0.31, 0.24), (0.27, 0.42), (0.11, 0.57), (-0.11, 0.62), (-0.33, 0.55), (-0.45, 0.36)]
    for s in (-1, 1):
        hump(b, 0.375 * s, 0.050, outer, "sand")
        hump(b, 0.050 * s, 0.040, inner, "sand")
        gun(b, GUN_X * s)
        # Cover over the breech, with a sight on it.
        b.loft([rect(GUN_X * s, -0.15, 0.40, 0.098, 0.24, 0.02), rect(GUN_X * s, -0.15, 0.475, 0.098, 0.22, 0.02), rect(GUN_X * s, -0.17, 0.51, 0.075, 0.15, 0.02)],
               "steel", floor=False)
        b.box((GUN_X * s, 0.055, 0.475), (0.075, 0.10, 0.09), "gun", floor=True, taper=0.01)
        # Ammunition drum in the owner's colour at each side.
        with b.at(loc=(0.425 * s, -0.10, 0.27), rot=(0, 90 * s, 0)):
            b.lathe((0, 0, 0), [(0.225, 0.0, "gold"), (0.235, 0.04, "team"), (0.225, 0.115, "team"), (0.165, 0.185, "team"), (0.075, 0.20, "steel"),
                                (0.060, 0.225, "steel"), (0.0, 0.225, "steel")], 16)
        b.tube([(0.47 * s, 0.05, 0.33), (0.46 * s, 0.20, 0.30), (0.33 * s, 0.30, 0.27)], 0.034, 6, "gun")
    b.beam((0, -0.47, 0.18), (0, -0.40, 0.44), 0.40, 0.05, "gold")
    prune(b)


def shape(b, variant):
    if variant == "turret":
        turret(b)
    else:
        module(b)
        prune(b)


def paint(t, variant):
    import numpy as np
    from paint_lib import line, mix, rgb, stamp, text_mask

    weapon_paint(t)
    x, y, z = t.p.T
    if variant != "turret":
        return
    s = t["dark"] & (z > 0.13) & (y < 0.35)
    grooves(t, s, line(y[s], 0.055, 0.018), 0.6)
    s = t["steel"] & (y > 0.15) & (np.abs(x) < 0.35)
    grooves(t, s, line(np.degrees(np.arctan2(z[s] - GUN_Z, np.abs(x[s]) - GUN_X)), 30, 9), 0.6)
    s = t["team"]
    grooves(t, s, line(np.hypot(z[s] - 0.27, y[s] + 0.10) - 0.195, 9, 0.014), 0.5, 0.003)
    # Number on the plate at the back.
    s = t["gold"] & (z > 0.13) & (t.n[:, 1] < -0.8)
    mark = stamp(text_mask("01"), (x[s] + 0.10) / 0.20, (z[s] - 0.235) / 0.15)
    t.col[s] = mix(t.col[s], rgb(44, 38, 28), 0.85 * mark)
    s = t["steel"] & (z > 0.505) & (y < 0)
    grooves(t, s, line(y[s], 0.05, 0.02), 0.6)
    s = t["gold"] & (z < 0.12)
    grooves(t, s, line(np.degrees(np.arctan2(y[s], x[s])), 22.5, 2.5), 0.5)
