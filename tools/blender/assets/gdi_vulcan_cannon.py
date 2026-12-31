"""Vulcan Cannon (GAVULC): two long rotary guns between round-backed yellow housings, on the ring of the GDI Component Tower.

After the Reborn tower that the owner put into the reference folder (long six-barrel guns with one thick ring near the
muzzle, round yellow housings, flat grey bows as handles, a lamp beside each gun, hazard ring below), after Westwood's
trailer (three humps, a gun between each two) and the turning sprite (steel breeches with a round dark port, bright pods at
the sides, measures). The body is only the collar around the tower's rim. Guns along +Y."""
import math

from gdi_component_tower import RING, WEAPON_PARTS, module, weapon_paint, weapon_seal
from kit import bevelled, prune

NAME = "gdi_vulcan_cannon"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_vulcan_cannon_art.tres"
SIZE = {"": 512, "turret": 1024}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "turret")
PARTS = [*WEAPON_PARTS, "lamp", "hazard"]
GUN_X, GUN_Z = 0.205, 0.275
SOCKETS = [("main", "turret", (0.0, 0.0, RING), 1.12, True, (-0.205, 0, 0.275))]
# Housings from the side, y and z: a round back that falls to the guns.
HUMP = [(0.46, 0.13), (0.455, 0.215), (0.38, 0.345), (0.24, 0.475), (0.08, 0.565), (-0.08, 0.615), (-0.24, 0.625), (-0.36, 0.585), (-0.435, 0.49), (-0.47, 0.34), (-0.47, 0.13)]
SPINE = [(0.40, 0.13), (0.385, 0.215), (0.28, 0.345), (0.10, 0.500), (-0.04, 0.580), (-0.20, 0.605), (-0.36, 0.590), (-0.44, 0.50), (-0.46, 0.34), (-0.46, 0.13)]
SLOPE = [(0.30, 0.40), (-0.06, 0.555)]  # the breech cover's front, from the barrels up to its top


def gun(b, x):
    from asset_lib import rect_y

    # Breech: an eight-sided steel body, its cover rises towards the back between the fins.
    c = 0.045
    b.loft([rect_y(x, -0.40, 0.30, 0.125, 0.125, c), rect_y(x, -0.36, 0.33, 0.150, 0.175, c), rect_y(x, -0.12, 0.35, 0.150, 0.205, c),
            [(p, y, z) for p, y, z in rect_y(x, 0.30, 0.270, 0.150, 0.130, c)]], "steel")
    # Round port in the slope, where the empty cases leave.
    (y0, z0), (y1, z1) = SLOPE
    with b.at(loc=(x, 0.10, 0.472), rot=(-math.degrees(math.atan2(z1 - z0, y0 - y1)), 0, 0)):
        b.lathe((0, 0, 0), [(0.094, -0.02, "steel"), (0.088, 0.030, "steel"), (0.066, 0.030, "hole"), (0.060, 0.004, "hole"), (0.0, 0.004, "hole")], 14)
    with b.at(loc=(x, 0, GUN_Z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, 0.28, "dark"), (0.146, 0.28, "dark"), (0.146, 0.36, "dark"), (0.132, 0.37, "steel"), (0.132, 0.450, "steel"), (0.108, 0.480, "steel"), (0.0, 0.480, "gun")], 16)
        # A narrow spacer half way and the thick ring near the muzzle, out of which the six barrels look.
        for y, w, r, e in ((0.665, 0.045, 0.114, 0.008), (0.880, 0.145, 0.142, 0.022)):
            b.lathe((0, 0, 0), [(0.0, y, "steel"), (r - e, y, "steel"), (r, y + e, "steel"), (r, y + w - e, "steel"), (r - e, y + w, "steel"), (0.0, y + w, "steel")], 18)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        px, pz = x + 0.082 * math.cos(a), GUN_Z + 0.082 * math.sin(a)
        with b.at(loc=(px, 0, pz), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.036, 0.47, "gun"), (0.036, 1.12, "gun"), (0.022, 1.12, "hole"), (0.0, 1.10, "hole")], 7)


def bow(b, path, wide, thick):
    """A flat strap bent over the housing: path of (x, z) at the middle of the strap, wide along y."""
    rings = []
    for i, (x, z) in enumerate(path):
        (x0, z0), (x1, z1) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / d * thick / 2, (x1 - x0) / d * thick / 2
        ring = [(x + nx, -0.215 - wide / 2, z + nz), (x - nx, -0.215 - wide / 2, z - nz), (x - nx, -0.215 + wide / 2, z - nz), (x + nx, -0.215 + wide / 2, z + nz)]
        rings.append(ring)
    b.loft(rings, "steel")


def turret(b):
    from asset_lib import rect

    # Turntable with the hazard ring, and the stepped base plate on it.
    b.lathe((0, 0, 0), [(0.555, 0.0, "dark"), (0.555, 0.022, "hazard"), (0.545, 0.085, "hazard"), (0.525, 0.095, "dark"), (0, 0.095, "dark")], 32)
    b.loft([rect(0, -0.02, 0.090, 0.46, 0.45, 0.17), rect(0, -0.02, 0.150, 0.46, 0.45, 0.17)], "dark")
    # Housings: a broad round-backed one outside each gun, a lower spine between them.
    bevelled(b, SPINE, "x", -0.052, 0.052, "gold", 0.020, 0.020)
    for s in (-1, 1):
        x0, x1 = sorted((0.362 * s, 0.508 * s))
        bevelled(b, HUMP, "x", x0, x1, "sand", 0.034, 0.030)
        gun(b, GUN_X * s)
        # Pod with the ammunition low on the side, wider at the foot, in the owner's colour.
        ring = lambda z, out, y0, y1, c: [(0.48 * s, y0, z), (out * s, y0 + c, z), (out * s, y1 - c, z), (0.48 * s, y1, z)][::s]
        b.loft([ring(0.085, 0.625, -0.395, 0.195, 0.05), ring(0.115, 0.645, -0.405, 0.205, 0.05), ring(0.330, 0.600, -0.345, 0.095, 0.05), ring(0.365, 0.565, -0.320, 0.060, 0.04)], "team")
        # Handle: a flat grey bow from the pod over the housing to the breech.
        bow(b, [(0.560 * s, 0.33), (0.572 * s, 0.50), (0.560 * s, 0.62), (0.505 * s, 0.705), (0.420 * s, 0.735), (0.335 * s, 0.705), (0.290 * s, 0.62), (0.275 * s, 0.48)][::s], 0.085, 0.030)
        # Lamp beside the gun, on the front slope of the housing.
        with b.at(loc=(0.435 * s, 0.20, 0.548), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.045, "dark"), (0.040, -0.045, "dark"), (0.070, 0.010, "dark"), (0.070, 0.060, "dark"), (0.056, 0.060, "dark"), (0.052, 0.042, "lamp"), (0.0, 0.054, "lamp")], 14)
        b.box((0.435 * s, 0.195, 0.475), (0.050, 0.055, 0.09), "dark")
    # Back wall between the housings with a plate, and the radio with its two whips.
    b.loft([rect(0, -0.425, 0.10, 0.375, 0.045), rect(0, -0.425, 0.455, 0.375, 0.045), rect(0, -0.415, 0.475, 0.370, 0.030)], "gold")
    bevelled(b, [(-0.150, 0.125), (0.150, 0.125), (0.150, 0.440), (-0.150, 0.440)], "y", -0.500, -0.46, "sand", 0.012, 0.012)
    b.loft([rect(0.300, -0.500, 0.125, 0.095, 0.050, 0.02), rect(0.300, -0.500, 0.415, 0.095, 0.050, 0.02), rect(0.300, -0.500, 0.430, 0.080, 0.035, 0.02)], "dark")
    for x, z in ((0.255, 0.92), (0.345, 0.84)):
        b.lathe((x, -0.500, 0), [(0.018, 0.42, "gun"), (0.016, 0.50, "gun"), (0.011, 0.51, "gun"), (0.006, z, "gun"), (0, z, "gun")], 5)
    prune(b)


def shape(b, variant):
    if variant == "turret":
        turret(b)
    else:
        module(b)
        prune(b)


def paint(t, variant):
    import materials as m
    import numpy as np
    from materials_gdi import burnt_barrel, grooves
    from paint_lib import line, mix, rgb, stamp, step, text_mask

    weapon_paint(t)
    x, y, z = t.p.T
    n = t.n
    if variant != "turret":
        weapon_seal(t)
        return
    turn = np.degrees(np.arctan2(z - GUN_Z, np.abs(x) - GUN_X))
    s = t["gun"] & (y > 0.34)
    burnt_barrel(t, s, step(0.50, 1.12, y[s]), 57, 0.9)
    # The bands stay lighter than the barrels, darker towards the muzzle.
    s = t["steel"] & (y > 0.55)
    m.smudge(t, s, "soot", 0.30 * step(0.6, 1.0, y[s]))
    s = t["steel"] & (y > 0.36) & (y < 0.55)
    grooves(t, s, line(turn[s], 60, 10), 0.6)
    # Breech: the cover's seam and a hinge line across.
    s = t["steel"] & (y < 0.32) & (z > 0.40) & (np.hypot(np.abs(x) - GUN_X, y - 0.10) > 0.10)
    grooves(t, s, np.maximum(line(y[s] + 0.115, 9, 0.014), line(np.abs(np.abs(x[s]) - GUN_X) - 0.095, 9, 0.010) * (y[s] < -0.12)), 0.6)
    m.smudge(t, s, "soot", 0.35 * step(0.18, 0.09, np.hypot(np.abs(x[s]) - GUN_X, y[s] - 0.10)))
    # Hatch pressed into the outer side of each housing, in front of the pod; seam between the housing's shells.
    s = t["sand"] & (np.abs(n[:, 0]) > 0.8) & (np.abs(x) > 0.45)
    frame = np.maximum(np.abs(y[s] - 0.305) - 0.075, np.abs(z[s] - 0.215) - 0.065)
    grooves(t, s, step(-0.012, -0.004, frame) * step(0.012, 0.004, frame), 0.55)
    s = t["sand"] & (np.abs(n[:, 0]) < 0.6) & (y > -0.44) & (np.abs(x) > 0.3)
    grooves(t, s, line(y[s] - 0.060, 9, 0.014), 0.5)
    # Slits in the spine, number on the plate at the back.
    s = t["gold"] & (np.abs(x) < 0.05) & (n[:, 2] > 0.4) & (y > -0.05) & (y < 0.20)
    t.col[s] = mix(t.col[s], m.P["gap"], 0.8 * step(0.030, 0.026, np.abs(x[s])) * step(0.014, 0.010, np.abs((y[s] % 0.055) - 0.0275)))
    s = t["sand"] & (n[:, 1] < -0.8) & (np.abs(x) < 0.15)
    mark = stamp(text_mask("01"), (x[s] + 0.10) / 0.20, (z[s] - 0.20) / 0.15)
    t.col[s] = mix(t.col[s], m.P["machinery"], 0.80 * mark)
    # Grille of the radio.
    s = t["dark"] & (n[:, 1] < -0.8) & (np.abs(x - 0.300) < 0.095) & (y < -0.5)
    t.col[s] = mix(t.col[s], m.P["gap"], 0.8 * (np.abs(x[s] - 0.300) < 0.050) * step(0.012, 0.008, np.abs(((z[s] - 0.20) % 0.045) - 0.0225)) * (np.abs(z[s] - 0.29) < 0.09))
    # Hazard ring: twelve slanting pairs all the way round, so that it closes without a seam.
    s = t["hazard"]
    m.coat(t, s, "machinery", 0)
    turn_z = np.arctan2(y[s], x[s]) / math.tau * 14
    m.stripes(t, s, turn_z + z[s] / 0.17, np.ones(s.sum()), period=1.0, wear=0.35)
    # Smoke of the guns on what stands beside the breech.
    s = t["sand gold"] & (y > 0.10)
    m.smudge(t, s, "soot", 0.30 * step(0.20, 0.44, y[s]))
    m.smudge(t, t["hazard"], "mud", 0.25)
    weapon_seal(t)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(236, 226, 190), rgb(120, 112, 84), 0.3
