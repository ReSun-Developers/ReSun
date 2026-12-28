"""RPG Upgrade (GAROCK): a wide twin launcher on the ring of the GDI Component Tower.

After the turning sprite and the cameo: a block with two exhausts at the back, a gap, a wedge, and the flat box with the
muzzles in the owner's colour. The body is only the collar around the tower's rim. Muzzles along +Y."""
from gdi_component_tower import RING, WEAPON_PARTS, grooves, module, prune, solid, weapon_paint

NAME = "gdi_rpg_upgrade"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_rpg_upgrade_art.tres"
SIZE = {"": 256, "turret": 512}
VARIANTS = ("", "turret")
PARTS = WEAPON_PARTS
SOCKETS = [("main", "turret", (0.0, 0.0, RING), 1.16, True, (-0.23, 0, 0.28))]


def tunnel(b, x, z, y0, y1, r, wall, segs, part, deep=0.10):
    """Muzzle that opens towards the larger y1 (or the smaller, if y1 < y0)."""
    s = 1 if y1 > y0 else -1
    with b.at(loc=(x, y0, z), rot=(-90 * s, 0, 0)):
        d = abs(y1 - y0)
        b.lathe((0, 0, 0), [(r, 0.0, part), (r, d, part), (r - wall, d, "hole"), (r - wall, d - deep, "hole"), (0.0, d - deep, "hole")], segs)


def turret(b):
    from asset_lib import rect, rect_y

    b.lathe((0, 0, 0), [(0.42, 0.0, "dark"), (0.42, 0.05, "dark"), (0.36, 0.07, "steel"), (0.33, 0.12, "steel"), (0, 0.12, "dark")], 24)
    # Fork that carries the launcher.
    b.loft([rect(0, -0.05, 0.10, 0.26, 0.24, 0.05), rect(0, -0.05, 0.18, 0.32, 0.30, 0.05)], "dark", floor=False)
    # Rear block, wider at the top.
    b.loft([rect(0, -0.27, 0.14, 0.40, 0.150, 0.04), rect(0, -0.27, 0.20, 0.43, 0.175, 0.045), rect(0, -0.27, 0.49, 0.43, 0.175, 0.045),
            rect(0, -0.26, 0.545, 0.39, 0.135, 0.04)], "sand")
    b.box((0, -0.08, 0.33), (0.72, 0.08, 0.30), "dark")
    # Wedge between the block and the muzzle box: high at the back, with a ridge on each side.
    b.loft([rect_y(0, -0.055, 0.335, 0.455, 0.185, 0.045), rect_y(0, 0.10, 0.335, 0.470, 0.195, 0.045), rect_y(0, 0.46, 0.300, 0.440, 0.150, 0.04)], "gold")
    for x in (-0.24, 0.24):
        with solid(b):
            b.prism([(x - 0.10, -0.04, 0.50), (x + 0.10, -0.04, 0.50), (x + 0.085, 0.42, 0.43), (x - 0.085, 0.42, 0.43)],
                    [(x - 0.08, -0.02, 0.575), (x + 0.08, -0.02, 0.575), (x + 0.065, 0.36, 0.485), (x - 0.065, 0.36, 0.485)], "sand")
    b.loft([rect_y(0, 0.45, 0.295, 0.405, 0.125, 0.03), rect_y(0, 0.52, 0.295, 0.405, 0.125, 0.03)], "dark")
    # Muzzle box.
    b.loft([rect_y(0, 0.505, 0.29, 0.445, 0.140, 0.04), rect_y(0, 0.545, 0.29, 0.465, 0.155, 0.04), rect_y(0, 1.02, 0.28, 0.465, 0.150, 0.04),
            rect_y(0, 1.05, 0.28, 0.445, 0.130, 0.035)], "team")
    for x in (-0.23, 0.23):
        tunnel(b, x, 0.28, 1.03, 1.16, 0.095, 0.022, 14, "gun")
        tunnel(b, x, 0.40, -0.40, -0.475, 0.075, 0.016, 12, "dark", 0.024)
        tunnel(b, x, 0.24, -0.40, -0.475, 0.055, 0.014, 10, "dark", 0.024)
    # Side of the rear block: pivot, sight with its red eye, feed.
    for s in (-1, 1):
        with b.at(loc=(0.40 * s, 0.12, 0.29), rot=(0, 90 * s, 0)):
            b.lathe((0, 0, 0), [(0.13, 0.0, "steel"), (0.13, 0.10, "steel"), (0.10, 0.125, "steel"), (0.05, 0.125, "dark"), (0.05, 0.145, "dark"), (0, 0.145, "dark")], 14)
    b.loft([rect_y(0.485, -0.42, 0.37, 0.060, 0.075, 0.02), rect_y(0.485, -0.16, 0.37, 0.060, 0.075, 0.02), rect_y(0.485, -0.12, 0.37, 0.045, 0.058, 0.02)], "steel")
    with b.at(loc=(0.485, -0.13, 0.37), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.042, 0.0, "dark"), (0.042, 0.03, "dark"), (0.032, 0.03, "red"), (0.0, 0.042, "red")], 10)
    # The gunner's cameo shows the side with two sockets and a red panel.
    b.box((-0.455, -0.27, 0.36), (0.07, 0.20, 0.18), "dark", floor=True, taper=0.012)
    b.box((-0.494, -0.27, 0.375), (0.014, 0.10, 0.06), "red", floor=True)
    b.tube([(0.30, -0.35, 0.13), (0.42, -0.30, 0.07), (0.36, -0.10, 0.06), (0.25, 0.02, 0.12)], 0.022, 5, "gun")
    prune(b)


def shape(b, variant):
    if variant == "turret":
        turret(b)
    else:
        module(b)
        prune(b)


def paint(t, variant):
    import numpy as np
    from paint_lib import line, mix, rgb, step

    weapon_paint(t)
    x, y, z = t.p.T
    n = t.n
    if variant != "turret":
        return
    # Muzzle box: two lids on top, one outline each, and a warning stripe behind them.
    s = t["team"] & (n[:, 2] > 0.8)
    frame = np.maximum(np.abs(np.abs(x[s]) - 0.22) / 0.17, np.abs(y[s] - 0.80) / 0.155)
    grooves(t, s, step(0.90, 0.94, frame) * step(1.04, 1.0, frame), 0.6)
    s = t["gold"] & (n[:, 2] > 0.3) & (y > 0.385)
    band = step(0.395, 0.400, y[s])
    warn = np.where((((x[s] + y[s]) / 0.085) % 1 < 0.5)[:, None], rgb(226, 186, 40), rgb(24, 23, 22))
    t.col[s] = mix(t.col[s], warn, 0.92 * band)
    s = t["sand"] & (y < -0.1) & (n[:, 2] > 0.8)
    frame = np.maximum(np.abs(x[s]) / 0.30, np.abs(y[s] + 0.26) / 0.085)
    grooves(t, s, np.maximum(step(0.90, 0.95, frame) * step(1.06, 1.0, frame), line(x[s], 0.055, 0.02) * (frame < 0.8)), 0.6)
    s = t["dark"] & (z < 0.05)
    grooves(t, s, line(np.degrees(np.arctan2(y[s], x[s])), 15, 4), 0.6)
