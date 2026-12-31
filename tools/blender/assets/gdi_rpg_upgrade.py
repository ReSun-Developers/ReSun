"""RPG Upgrade (GAROCK): a wide flat twin launcher on the ring of the GDI Component Tower.

Built anew after Westwood's trailer (a long flat box that swells to a wedge with a round hub, a slanting split, an upright rear
block with two ports one above the other, all on a dark round neck), the sidebar picture (thin red line, red lamp at the
back) and the turning sprite (measures). Seen from the front it is thick on the right-hand side, where the ports are, and
thin on the left: the roof stands three pixels of the sprite higher there. Muzzles along +Y."""
from gdi_component_tower import RING, WEAPON_PARTS, bearing, weapon_paint, weapon_seal
from kit import bevelled, prune

NAME = "gdi_rpg_upgrade"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_rpg_upgrade_art.tres"
SIZE = {"": 256, "turret": 512}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "turret")
PARTS = WEAPON_PARTS
SOCKETS = [("main", "turret", (0.0, 0.0, RING), 1.16, True, (-0.23, 0, 0.28))]
REST_YAW = {"main": 180}  # At rest the tubes face the front of the tower.
LEFT, RIGHT, STEP = 0.520, 0.445, 0.020  # the left half is thick, the right one thin; the roof steps down between them
PORTS = ((-0.225, 0.495), (-0.225, 0.300))
HUBS = ((-1, 0.255, 0.400, 0.135), (1, 0.255, 0.330, 0.108))  # side, y, z, radius


def section(y, thin, thick, low=0.150, inset=0.0, lift=0.0, lean=0.0):
    """Outline across the launcher: roof at thin on its right, at thick on its left, underside at low (right: + lift)."""
    r, w, c = RIGHT - inset, LEFT - inset, 0.030
    thin, thick, low = thin - inset, thick - inset, low + inset
    half = [(r, low + lift + c), (r - c, low + lift), (-w + 0.06, low), (-w, low + 0.06), (-w, thick - 0.105), (-w + 0.085, thick), (STEP - 0.055, thick), (STEP + 0.010, thin), (r - 0.045, thin), (r, thin - 0.045)]
    return [(x, y + lean * (z - 0.15), z) for x, z in half]


def turret(b):
    # Round neck in two steps and the yoke on it.
    b.lathe((0, 0, 0), [(0.50, 0.060, "dark"), (0.485, 0.075, "dark"), (0.43, 0.075, "dark"), (0.43, 0.135, "steel"), (0.415, 0.150, "steel"), (0, 0.150, "dark")], 28)
    b.box((0, -0.02, 0.29), (0.80, 0.30, 0.32), "dark", floor=True)
    # Rear block, then the wedge that falls towards the barrels; the split between them leans.
    k = {"lift": 0.055, "lean": 0.09}
    b.loft([section(-0.440, 0.450, 0.600, 0.190, 0.022, 0.055), section(-0.415, 0.490, 0.650, 0.165, 0.0, 0.055), section(-0.335, 0.515, 0.705, lift=0.055),
            section(-0.075, 0.500, 0.690, **k), section(-0.055, 0.500, 0.690, inset=0.018, **k)], "sand")
    b.loft([section(0.045, 0.485, 0.665, inset=0.018, **k), section(0.065, 0.485, 0.665, **k), section(0.270, 0.470, 0.645, lift=0.055), section(0.600, 0.425, 0.520, lift=0.030)], "sand")
    # Barrel box, open in front: the two tubes stand in a deep dark mouth under its roof.
    b.loft([section(0.585, 0.455, 0.545, 0.135, 0.050), section(0.625, 0.455, 0.545, 0.135, 0.050)], "dark")
    b.loft([section(0.620, 0.455, 0.545, 0.135, 0.014), section(0.635, 0.455, 0.545, 0.135), section(1.045, 0.445, 0.520, 0.135), section(1.060, 0.445, 0.520, 0.135, 0.012),
            section(1.060, 0.445, 0.520, 0.135, 0.046), section(0.760, 0.445, 0.520, 0.135, 0.058)], ["team", "team", "team", "dark", "hole"], top="hole")
    for x in (-0.23, 0.23):
        with b.at(loc=(x, 0, 0.28), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.096, 0.765, "gun"), (0.096, 1.095, "gun"), (0.103, 1.105, "gun"), (0.103, 1.150, "gun"), (0.096, 1.16, "gun"), (0.076, 1.16, "gun"),
                                (0.070, 0.98, "hole"), (0.0, 0.98, "hole")], 16)
    # Post between the tubes that carries the roof.
    b.box((0, 0.965, 0.293), (0.075, 0.15, 0.245), "team", floor=True)
    # Ports of the thick side, one above the other, in a raised plate.
    bevelled(b, [(-0.110, 0.205), (-0.085, 0.590), (-0.345, 0.590), (-0.345, 0.205)], "x", -LEFT - 0.028, -LEFT + 0.03, "sand", 0.012, 0.012)
    for y, z in PORTS:
        with b.at(loc=(-LEFT - 0.026, y, z), rot=(0, -90, 0)):
            b.lathe((0, 0, 0), [(0.092, 0.0, "steel"), (0.086, 0.024, "steel"), (0.070, 0.024, "hole"), (0.064, 0.003, "hole"), (0.0, 0.003, "hole")], 14)
    # Service hatch on the thin side.
    bevelled(b, [(-0.110, 0.240), (-0.100, 0.430), (-0.335, 0.430), (-0.335, 0.240)], "x", RIGHT - 0.02, RIGHT + 0.020, "gold", 0.012, 0.012)
    # Hub on which the box tips, both sides.
    for s, y, z, r in HUBS:
        with b.at(loc=(-LEFT + 0.01 if s < 0 else RIGHT - 0.01, y, z), rot=(0, 90 * s, 0)):
            b.lathe((0, 0, 0), [(r, 0.0, "steel"), (r, 0.030, "steel"), (r - 0.016, 0.045, "steel"), (r - 0.043, 0.045, "gold"), (r - 0.050, 0.060, "gold"), (0.0, 0.060, "gold")], 18)
    # Lamp of the sight at the back, right, in a dark hood.
    with b.at(loc=(0.225, -0.425, 0.330), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.100, 0.0, "dark"), (0.096, 0.060, "dark"), (0.077, 0.060, "dark"), (0.071, 0.030, "red"), (0.0, 0.048, "red")], 16)
    # Lid of the magazine at the back of the thick half.
    bevelled(b, [(-0.415, 0.250), (-0.035, 0.250), (-0.035, 0.560), (-0.415, 0.560)], "y", -0.462, -0.40, "gold", 0.012, 0.012)
    prune(b)


def shape(b, variant):
    if variant == "turret":
        turret(b)
    else:
        bearing(b, 0.50, 0.060, 28)


def paint(t, variant):
    import materials as m
    import numpy as np
    from materials_gdi import grooves
    from paint_lib import line, mix, noise, rgb, step

    weapon_paint(t)
    x, y, z = t.p.T
    n = t.n
    if variant != "turret":
        weapon_seal(t)
        return
    # Roofs: one pressed field on the thick half and one on the thin half; along the sides one seam.
    def field(sel, x0, y0, half_x, half_y, strength):
        frame = np.maximum(np.abs(x[sel] - x0) - half_x, np.abs(y[sel] - y0) - half_y)
        grooves(t, sel, step(-0.012, -0.004, frame) * step(0.012, 0.004, frame), strength)

    roof = (n[:, 2] > 0.6) & (z > 0.36)
    field(t["team"] & roof & (x < 0), -0.245, 0.84, 0.140, 0.155, 0.55)
    field(t["team"] & roof & (x > 0), 0.225, 0.84, 0.135, 0.155, 0.55)
    field(t["sand"] & roof & (x < 0) & (y > 0), -0.245, 0.330, 0.140, 0.135, 0.50)
    s = t["sand"] & (x > STEP) & (y > 0) & (np.abs(n[:, 1]) < 0.8)
    grooves(t, s, line(y[s] - 0.275, 9, 0.014), 0.5)
    s = t["sand"] & (y < 0) & (np.abs(n[:, 1]) < 0.8)
    grooves(t, s, line(x[s] + 0.245, 9, 0.014) * (np.abs(n[s, 0]) < 0.5), 0.5)
    s = t["team"] & (np.abs(n[:, 0]) > 0.8) & (np.abs(x) > 0.3)
    grooves(t, s, line(z[s] - 0.345, 9, 0.014) * (np.abs(y[s] - 0.84) < 0.16), 0.55)
    # The dark red line round the wedge just behind the box: old signal paint, half worn off.
    s = t["sand"] & (y > 0.40) & (n[:, 2] > -0.5)
    band = step(0.532, 0.538, y[s]) * step(0.572, 0.566, y[s]) * step(0.36, 0.46, noise(t.p[s], 11, 4, 501))
    t.col[s] = mix(t.col[s], rgb(98, 32, 24), 0.85 * band)
    s = t["dark"] & (z < 0.07)
    grooves(t, s, line(np.degrees(np.arctan2(y[s], x[s])), 30, 4), 0.6)
    # Smoke of the rockets round the mouth, and of the ports.
    s = t["team"]
    m.smudge(t, s, "soot", 0.45 * step(0.17, 0.02, 1.06 - y[s] + 0.12 * (noise(t.p[s], 8, 4, 502) - 0.5)))
    s = t["sand steel"] & (x < -0.4) & (y < 0)
    d = np.min([np.hypot(y[s] - a, z[s] - c) for a, c in PORTS], 0)
    m.smudge(t, s, "soot", 0.5 * step(0.17, 0.06, d + 0.10 * (noise(t.p[s], 9, 4, 503) - 0.5)))
    weapon_seal(t)
    m.darken(t, t["sand"], 11)  # in the sprite the body is clearly darker than the yellow box
    m.darken(t, t["team"], -4)
    s = t["red"]  # a dull lamp, as in the sprite
    t.col[s], t.glow[s] = rgb(140, 30, 24), rgb(66, 10, 6)
