"""Kodiak, 4x2 cells: GDI's command ship, landed. The bow points to +X.

Layout, height and team areas were measured on the sprite GAKODK; the forms follow the ship in Westwood's cutscenes and
trailer: a slab-sided forward hull with a blunt, bevelled nose (window slot under a brow, chin plate, cabin on the slope), two
boxy sponsons with a large and a small intake in front, a steel disc in the flank and two thrusters behind, a command tower
that rises from the deck with a window row, a sensor bar with two toothed blades, aerials, swivelling thrusters on the flanks.
The original has no buildup."""
import math

import numpy as np

from gdi_construction_yard import solid
from gdi_dropship import visible
from nod_hand_of_nod import rubble, soot, torn, wound

NAME = "gdi_kodiak"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_kodiak_art.tres"
SIZE = 2048
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "damaged")
PARTS = ["gold", "sand", "brown", "olive", "team", "trim", "steel", "dark", "duct", "glass", "hatch", "fan", "leg", "lamp", "jet", "torn", "beam", "rib", "brass"]
PLATES = ("gold", "sand", "brown", "olive", "rib")
BEVEL = 0.020
SHARP = 32

MOVE = (-0.20, -0.25, 0.0)  # from the middle of the ship to the middle of the footprint
POD_Y = 1.13
# x, half width, lower and upper edge of the dark core
POD = [(-3.02, 0.33, 0.22, 0.74), (-2.55, 0.35, 0.16, 0.82), (-1.50, 0.36, 0.13, 0.89), (0.02, 0.36, 0.12, 0.92)]
CAP = [(-0.02, 0.36, 0.13, 0.91), (0.40, 0.36, 0.13, 0.90), (0.92, 0.32, 0.16, 0.71)]
NECK = [(0.45, 0.38, 0.25, 0.88), (1.70, 0.36, 0.26, 0.86), (2.74, 0.36, 0.22, 0.88)]
STERN, DECK, ROOT = (-2.20, -0.60, 1.02), (-1.12, -0.24, 1.09), (1.25, -0.36, 0.66)
BREAK = -2.03  # where the stern of the sponson at -Y has broken off


def at(line, x):
    cols = np.array(line)
    return tuple(float(np.interp(x, cols[:, 0], cols[:, k])) for k in range(1, 4))


def pod_ring(s):
    """Section of a sponson, the armoured flank (away from the hull) towards s: a sloped shoulder, a tucked lower edge."""
    half = [(-1.0, 0.16), (-0.70, 0.0), (0.58, 0.0), (0.98, 0.24), (1.0, 0.60), (0.70, 0.94), (0.50, 1.0), (-0.74, 1.0), (-1.0, 0.86)]
    return lambda x, hw, z0, z1: [(x, s * (POD_Y + hw * u), z0 + (z1 - z0) * v) for u, v in half]


def neck_ring(x, hw, z0, z1):
    h = z1 - z0
    right = [(0.78 * hw, z0), (hw, z0 + 0.14 * h), (hw, z0 + 0.76 * h), (0.70 * hw, z1)]
    return [(x, -y, z) for y, z in right] + [(x, y, z) for y, z in right[::-1]]


def sleeve(b, section, line, x0, x1, grow, part, e=0.035, lean=0.0):
    """Armour plate round a core: stands `grow` over it, with bevelled ends that dive into the gap. lean: slope of the ends."""
    xs = [x0, x0 + e] + [r[0] for r in line if x0 + e + 0.02 < r[0] < x1 - e - 0.02] + [x1 - e, x1]
    rows = []
    for i, x in enumerate(xs):
        hw, z0, z1 = at(line, x)
        g = grow - (0.055 if i in (0, len(xs) - 1) else 0)
        ring = section(x, hw + g, z0 - g, z1 + g)
        rows.append([(px + lean * (pz - (z0 + z1) / 2), py, pz) for px, py, pz in ring])
    with solid(b):
        b.loft(rows, part, floor=False, cap=False)


def core(b, section, line, x0, x1, part="dark", floor=False, cap=False):
    xs = [x0] + [r[0] for r in line if x0 + 0.02 < r[0] < x1 - 0.02] + [x1]
    with solid(b):
        b.loft([section(x, *at(line, x)) for x in xs], part, floor=floor, cap=cap)


def slab(b, x0, x1, y0, y1, z0, z1, part, cut=0.02, slope=(0, 0)):
    """Flat plate with bevelled rim; slope moves the front and rear edge of the top inwards."""
    rows = [[(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0 + slope[0], y0, z1 - cut), (x1 - slope[1], y0, z1 - cut), (x1 - slope[1], y1, z1 - cut), (x0 + slope[0], y1, z1 - cut)],
            [(x0 + slope[0] + cut, y0 + cut, z1), (x1 - slope[1] - cut, y0 + cut, z1), (x1 - slope[1] - cut, y1 - cut, z1), (x0 + slope[0] + cut, y1 - cut, z1)]]
    with solid(b):
        b.loft(rows, part, floor=z0 < 0.01)


def wedge(b, y0, y1, line, part, e=0.03):
    """Block across the ship from its outline (x, z), with bevelled ends."""
    mx, mz = np.mean(line, axis=0)
    rows = []
    for y, k in ((y0, 1), (y0 + e, 0), (y1 - e, 0), (y1, 1)):
        rows.append([(x + (mx - x) / max(abs(mx - x) + abs(mz - z), 1e-3) * e * k, y, z + (mz - z) / max(abs(mx - x) + abs(mz - z), 1e-3) * e * k) for x, z in line])
    with solid(b):
        b.loft(rows, part)


def flank(b, s, y, x0, x1, z0, z1, part, thick=0.028):
    """Small plate on a side wall."""
    with solid(b):
        b.loft([[(x0 + e, s * (y + w), z0 + e), (x1 - e, s * (y + w), z0 + e), (x1 - e, s * (y + w), z1 - e), (x0 + e, s * (y + w), z1 - e)] for e, w in ((0, -0.02), (0, thick * 0.5), (0.016, thick))], part, floor=False)


def foot(b, x, y, s, wide=0.15, long=0.29):
    """Landing gear: a stout ram, a hinged pad."""
    b.beam((x, s * (y - 0.06), 0.26), (x, s * y, 0.06), 0.17, 0.13, "dark")
    slab(b, x - long, x + long, *sorted((s * (y - wide), s * (y + wide))), 0.0, 0.085, "leg", 0.03, (0.07, 0.07))


# ---- sponsons ------------------------------------------------------------------------------------------------

def stern(b, s):
    """Rear third: tapering armour and the two square thrusters."""
    ring = pod_ring(s)
    core(b, ring, POD, -3.02, BREAK, floor=True, cap=True)
    sleeve(b, ring, POD, -2.92, BREAK - 0.01, 0.060, "gold")
    slab(b, -2.84, -2.42, *sorted((s * (POD_Y - 0.17), s * (POD_Y + 0.10))), 0.82, 0.930, "sand", 0.03, (0.10, 0))
    rail(b, s, -2.86, BREAK - 0.04)
    for k in (-1, 1):
        y = s * (POD_Y + 0.175 * k)
        with b.at(loc=(-2.98, y, 0.475), rot=(0, -90, 0)):
            from asset_lib import rect

            b.loft([rect(0, 0, -0.08, 0.255, 0.165, 0.05), rect(0, 0, 0.14, 0.245, 0.158, 0.05), rect(0, 0, 0.30, 0.215, 0.150, 0.05), rect(0, 0, 0.30, 0.175, 0.118, 0.04), rect(0, 0, 0.21, 0.165, 0.110, 0.04)],
                   ["olive", "steel", "dark", "duct"], top="duct", floor=False)
            b.lathe((0, 0, 0.21), [(0.095, 0.0, "steel"), (0.092, 0.05, "steel"), (0.066, 0.055, "duct"), (0.045, 0.012, "jet"), (0, 0.012, "jet")], 10)


def rail(b, s, x0, x1):
    """Pale rail along the shoulder of a sponson."""
    rows = []
    for x in (x0, x1):
        hw, z0, z1 = at(POD, x)
        y, z = POD_Y + (hw + 0.06) * 0.60, z1 + 0.036
        rows.append([(x, s * (y - 0.050), z), (x, s * (y + 0.040), z - 0.055), (x, s * (y + 0.066), z - 0.030), (x, s * (y + 0.040), z + 0.024), (x, s * (y - 0.030), z + 0.040)])
    with solid(b):
        b.loft(rows, "trim")


def pod(b, s, damaged):
    ring = pod_ring(s)
    broken = damaged and s < 0
    if broken:
        # The stern lies on the ground, torn off at a joint.
        with b.at(loc=(-0.10, 0.10, -0.105), rot=(4, 0, 5)):
            stern(b, s)
        y = s * POD_Y
        for dy, z, far in ((-0.18, 0.62, 0.26), (0.14, 0.70, 0.20), (0.02, 0.36, 0.30), (0.20, 0.42, 0.16)):
            b.beam((BREAK + 0.10, y + dy, z), (BREAK - far, y + dy * 0.8, z - 0.05), 0.05, 0.05, "beam")
        core(b, ring, POD, BREAK, BREAK + 0.10, "torn", floor=True)
    else:
        stern(b, s)
    core(b, ring, POD, BREAK + 0.10 * broken, 0.02)
    # Middle: two big plates with the turbine between them, a roof plate across.
    sleeve(b, ring, POD, BREAK + 0.02, -0.66, 0.060, "gold")
    sleeve(b, ring, POD, -0.60, -0.02, 0.072, "sand")
    slab(b, -1.10, -0.76, *sorted((s * (POD_Y - 0.20), s * (POD_Y + 0.08))), 0.92, 1.000, "olive", 0.025)
    slab(b, -1.86, -1.36, *sorted((s * (POD_Y - 0.17), s * (POD_Y + 0.10))), 0.92, 1.005, "sand", 0.025)
    rail(b, s, BREAK + 0.05, -0.72)
    turbine(b, s)
    # Pipe along the flank from the intake to the joint.
    b.tube([(0.02, s * (POD_Y + 0.44), 0.36), (-0.34, s * (POD_Y + 0.44), 0.36), (-0.34, s * (POD_Y + 0.44), 0.56), (-0.66, s * (POD_Y + 0.42), 0.56)], 0.022, 6, "dark")
    flank(b, s, POD_Y + 0.415, -1.86, -1.48, 0.36, 0.62, "gold")
    # Lamp on a socket.
    b.lathe((-0.44, s * (POD_Y + 0.12), 0.975), [(0.060, 0.0, "steel"), (0.050, 0.045, "steel"), (0.036, 0.045, "lamp"), (0.030, 0.085, "lamp"), (0.0, 0.098, "lamp")], 8)
    # Bow of the sponson in the owner's colour: a tall box with a deep, grilled intake; its front leans forward at the top.
    with solid(b):
        rows = []
        for x, g in ((0.00, 0.02), (0.035, 0.085), (0.40, 0.085), (0.86, 0.080), (0.90, 0.110), (1.00, 0.105), (1.005, 0.030), (0.70, 0.005)):
            hw, z0, z1 = at(CAP, min(x, 0.92))
            lean = 0.14 * (x > 0.6)
            rows.append([(px + lean * (pz - 0.45), py, pz) for px, py, pz in ring(x, hw + g, z0 - g, z1 + g)])
        b.loft(rows, ["team"] * 3 + ["brown"] * 3 + ["duct"], floor=False, top="duct")
    for k in range(4):
        y = POD_Y - 0.165 + 0.11 * k
        b.beam((0.88, s * y, 0.20), (0.96, s * y, 0.68), 0.022, 0.05, "steel")
    slab(b, 0.12, 0.44, *sorted((s * (POD_Y - 0.17), s * (POD_Y + 0.12))), 0.96, 1.035, "team", 0.025)
    flank(b, s, POD_Y + 0.432, 0.14, 0.46, 0.60, 0.72, "dark", 0.03)
    # Smaller intake between sponson and hull, set back a little.
    with solid(b):
        rows = []
        for x, g in ((0.10, 0.0), (0.70, 0.0), (0.74, 0.030), (0.82, 0.028), (0.825, -0.035), (0.58, -0.05)):
            y0, y1, z0, z1 = 0.46 - g, 0.80, 0.24 - g, 0.84 + g - 0.12 * max(0, x - 0.3)
            rows.append([(x + 0.14 * (z - 0.45) * (x > 0.4), s * y, z) for y, z in ((y0, z0), (y1 + g * 0.3, z0), (y1 + g * 0.3, z1), (y0 + 0.05, z1), (y0, z1 - 0.06))])
        b.loft(rows, ["gold", "brown", "brown", "brown", "duct"], floor=False, top="duct")
    for k in range(2):
        b.beam((0.74, s * (0.56 + 0.10 * k), 0.26), (0.81, s * (0.56 + 0.10 * k), 0.74), 0.022, 0.05, "steel")
    foot(b, -2.12 if not broken else -1.72, POD_Y + 0.24, s)
    foot(b, -0.42, POD_Y + 0.24, s)


def turbine(b, s):
    """Round steel disc in the flank, on the boundary of two plates."""
    with b.at(loc=(-1.02, s * (POD_Y + 0.40), 0.50), rot=(-90 * s, 0, 0)):
        b.lathe((0, 0, 0), [(0.335, -0.06, "dark"), (0.325, 0.045, "steel"), (0.290, 0.085, "steel"), (0.276, 0.050, "duct"), (0.268, 0.050, "fan"), (0.225, 0.112, "fan"), (0.130, 0.155, "fan"), (0.0, 0.172, "fan")], 20)


def swivel(b, x, y, z, r, s):
    """Swivelling thruster: a disc on the side of the hull, a bracket round it, the nozzle pointing down."""
    with b.at(loc=(x, s * y, z), rot=(-90 * s, 0, 0)):
        b.lathe((0, 0, 0), [(r, -0.10, "steel"), (r, 0.035, "brass"), (0.84 * r, 0.065, "brass"), (0.76 * r, 0.040, "dark"), (0.68 * r, 0.040, "brass"), (0.34 * r, 0.075, "brass"), (0.0, 0.080, "brass")], 14)
    slab(b, x - 0.30 * r, x + 0.30 * r, *sorted((s * (y + 0.02), s * (y + 0.52 * r))), z - 0.95 * r, z + 0.10 * r, "steel", 0.03, (0.04, 0.04))
    b.lathe((x, s * (y + 0.10 * r), z - 1.75 * r), [(0.42 * r, 0.0, "dark"), (0.52 * r, 0.02, "steel"), (0.46 * r, 0.40 * r, "steel"), (0.36 * r, 0.95 * r, "steel")], 10)


# ---- hull ----------------------------------------------------------------------------------------------------

def body(x, wide, low, top, chamfer=0.10):
    return [(x, -wide, low + 0.12), (x, -wide * 0.8, low), (x, wide * 0.8, low), (x, wide, low + 0.12), (x, wide, top - chamfer), (x, wide - chamfer * 1.4, top), (x, chamfer * 1.4 - wide, top), (x, -wide, top - chamfer)]


def middle(b, damaged):
    """Hull between the sponsons: a dark core with machinery, thick plates on top."""
    with solid(b):
        b.loft([body(-2.72, 0.66, 0.30, 0.80), body(-2.10, 0.80, 0.18, 0.86), body(0.36, 0.80, 0.18, 0.86), body(0.74, 0.62, 0.24, 0.82)], "dark")
    # Apron before the tower, slanting up to it.
    wedge(b, -0.72, 0.72, [(-2.66, 0.80), (-2.05, 0.80), (-2.05, 1.00), (-2.12, 1.035), (-2.66, 1.06)], "brown")
    # Slats in the slot across the deck.
    for x in (-1.95, -1.84, -1.73):
        with solid(b):
            b.loft([[(x - 0.03, y, 0.79), (x + 0.03, y, 0.79), (x + 0.050, y, 0.95), (x + 0.015, y, 0.975), (x - 0.025, y, 0.95)] for y in (-0.66, 0.66)], "steel")
    # Ribbed plate, cross bar with two rams, panels beside the hatch.
    cut = 3 if damaged else 1
    xs = np.linspace(-1.62, -0.63, cut + 1)
    with solid(b):
        b.loft([[(x, -0.60, z), (x, 0.60, z), (x, 0.60, z2 - 0.03), (x, 0.565, z2), (x, -0.565, z2), (x, -0.60, z2 - 0.03)] for x, z, z2 in
                [(-1.65, 0.82, 1.03), *((x, 0.82, 1.075) for x in xs), (-0.60, 0.82, 1.03)]], "rib")
    slab(b, -0.555, -0.355, -0.76, 0.76, 0.82, 1.150, "gold", 0.045)
    for s in (-1, 1):
        slab(b, -0.60, -0.31, *sorted((s * 0.44, s * 0.74)), 0.92, 1.195, "sand", 0.035)
        slab(b, -0.30, 0.44, *sorted((s * 0.34, s * 0.74)), 0.82, 1.060, "gold", 0.030, (0, 0.06))
        b.beam((-0.62, s * 0.20, 1.105), (-1.02, s * 0.20, 1.105), 0.050, 0.050, "steel")
        # Radiators along both sides (as in the trailer), sloping towards the sponsons.
        for x0, x1 in ((-1.60, -1.13), (-1.09, -0.62)):
            with solid(b):
                b.loft([[(x, s * 0.625, 0.80), (x, s * 0.625, 1.055 - d), (x, s * 0.660, 1.060 - d), (x, s * 0.830, 0.940 - d), (x, s * 0.830, 0.80)] for x, d in ((x0, 0.03), (x0 + 0.03, 0), (x1 - 0.03, 0), (x1, 0.03))], "olive")
        for x in (-2.35, -0.02):
            if damaged and s < 0 and x < -2:
                continue
            b.beam((x, s * 0.60, 0.80), (x, s * 0.92, 0.72), 0.26, 0.16, "steel")
    slab(b, -0.29, 0.40, -0.31, 0.31, 0.82, 1.020, "steel", 0.02)
    slab(b, -0.22, 0.33, -0.25, 0.25, 1.00, 1.050, "hatch", 0.014)
    for y in (-0.14, 0.14):
        b.box((-0.245, y, 1.052), (0.05, 0.10, 0.045), "steel", taper=0.008, floor=True)
    # Shoulders of the neck.
    with solid(b):
        b.loft([[(x, -w, 0.32), (x, w, 0.32), (x, w, z - 0.10), (x, w - 0.12, z), (x, 0.12 - w, z), (x, -w, z - 0.10)] for x, w, z in ((0.40, 0.70, 0.965), (0.47, 0.73, 1.00), (0.55, 0.71, 0.995), (0.64, 0.47, 0.975), (0.98, 0.44, 0.945), (1.02, 0.41, 0.90))], "brown")


def tower(b):
    """Command tower: rises from the deck in one long slope to a row of windows, flat roof, overhanging stern."""
    with solid(b):
        # From the keel of the overhang to the roof, narrower at the top.
        rows = []
        for y, k in ((-0.64, 0), (-0.50, 1), (0.50, 1), (0.64, 0)):
            line = [(-3.02, 0.94), (-2.30, 0.94), (-2.10, 0.99), (-2.48, 1.155), (-2.66, 1.335), (-2.74, 1.360), (-3.24, 1.330), (-3.36, 1.190)]
            low = [(-3.02, 0.94), (-2.30, 0.94), (-2.10, 0.99), (-2.46, 1.105), (-2.60, 1.135), (-2.70, 1.145), (-3.20, 1.140), (-3.32, 1.120)]
            rows.append([(x, y, z) for x, z in (line if k else low)])
        b.loft(rows, "gold")
    # Windows in the steep band, two more in each cheek; seam blocks at the foot of the slope.
    for y in (-0.38, -0.19, 0.0, 0.19, 0.38):
        with solid(b):
            b.loft([[(-2.495 - 0.18 * v + d * 0.045, y - w, 1.170 + 0.18 * v + d * 0.045), (-2.495 - 0.18 * v + d * 0.045, y + w, 1.170 + 0.18 * v + d * 0.045), (-2.495 - 0.18 * u + d * 0.045, y + w, 1.170 + 0.18 * u + d * 0.045), (-2.495 - 0.18 * u + d * 0.045, y - w, 1.170 + 0.18 * u + d * 0.045)]
                    for v, u, w, d in ((0.20, 0.72, 0.080, -0.3), (0.20, 0.72, 0.080, 0.25))], "glass", floor=False)
    b.beam((-2.475, -0.50, 1.180), (-2.475, 0.50, 1.180), 0.045, 0.045, "trim")
    slab(b, -2.42, -2.20, -0.20, 0.20, 0.98, 1.080, "sand", 0.02, (0, 0.10))
    slab(b, -3.16, -2.96, -0.34, 0.34, 1.32, 1.385, "olive", 0.02)
    wedge(b, -0.46, 0.46, [(-3.00, 0.60), (-2.62, 0.60), (-2.30, 0.96), (-3.00, 0.96)], "brown")
    for s in (-1, 1):
        b.beam((-3.20, s * 0.44, 1.06), (-3.02, s * 0.44, 0.66), 0.10, 0.10, "dark")
        # Engines at the stern of the tower.
        with b.at(loc=(-3.28, s * 0.26, 1.225), rot=(0, -90, 0)):
            b.lathe((0, 0, 0), [(0.080, -0.04, "steel"), (0.085, 0.09, "steel"), (0.060, 0.09, "duct"), (0.050, 0.03, "duct"), (0, 0.03, "duct")], 10)
    # Sensor bar: a drum on a foot, two toothed blades; the long one reaches out over the sponson at +Y.
    with b.at(loc=(-2.84, 0.20, 1.395), rot=(0, 0, -32)):
        b.box((0, 0, -0.045), (0.16, 0.16, 0.05), "dark", taper=0.02)
        with b.at(rot=(-88, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.20, "dark"), (0.055, -0.20, "brown"), (0.075, -0.15, "gold"), (0.075, -0.03, "brown"), (0.083, 0.0, "gold"), (0.075, 0.03, "gold"), (0.075, 0.15, "brown"), (0.055, 0.20, "dark"), (0, 0.20, "dark")], 10)
        for s, long in ((1, 1.00), (-1, 0.62)):
            rows = [[(x, s * y, 0.02 * y * s + z) for x, z in ((-w, -0.014), (0.8 * w, -0.014), (0.8 * w, h), (-w, h))]
                    for y, w, h in ((0.18, 0.050, 0.034), (0.18 + 0.16 * long, 0.140, 0.040), (0.18 + 0.74 * long, 0.125, 0.034), (0.18 + long, 0.050, 0.014))]
            with solid(b):
                b.loft(rows, "dark")
            for k in range(4):
                y = 0.18 + long * (0.22 + 0.17 * k)
                b.box((-0.02, s * y, 0.024 + 0.02 * y * s), (0.30 - 0.02 * k, 0.040, 0.045), "dark")
    for x, y in ((-3.08, 0.02), (-3.08, 0.30)):
        b.tube([(x, y, 1.31), (x - 0.08, y, 1.60)], [0.013, 0.006], 5, "dark")


# ---- neck and prow -------------------------------------------------------------------------------------------

def neck(b, damaged):
    """Forward hull: two long slabs with a joint, window row above, thrusters on the flanks."""
    core(b, neck_ring, NECK, 0.45, 2.74)
    sleeve(b, neck_ring, NECK, 0.90, 1.78, 0.066, "gold")
    sleeve(b, neck_ring, NECK, 1.82, 2.62, 0.066, "sand")
    slab(b, 1.00, 1.68, -0.17, 0.17, 0.90, 0.975, "brown", 0.02, (0.04, 0.04))
    slab(b, 1.94, 2.50, -0.17, 0.17, 0.90, 0.972, "gold", 0.02, (0.04, 0.04))
    for s in (-1, 1):
        swivel(b, 1.36, 0.440, 0.445, 0.230, s)
        # Loading grille, hatch, bumps over the lettering.
        flank(b, s, 0.424, 2.06, 2.40, 0.300, 0.470, "brown", 0.024)
        if not (damaged and s < 0):
            flank(b, s, 0.424, 0.98, 1.12, 0.50, 0.68, "gold", 0.024)
        # Landing lights below, ram and pad.
        for x in (2.18, 2.50):
            b.box((x, s * 0.375, 0.215), (0.10, 0.10, 0.085), "steel", taper=0.008, floor=True)
            b.box((x, s * 0.428, 0.215), (0.056, 0.02, 0.050), "lamp", floor=True)
        b.beam((1.74, s * 0.24, 0.30), (1.80, s * 0.44, 0.06), 0.13, 0.11, "dark")
        slab(b, 1.58, 2.02, *sorted((s * 0.34, s * 0.58)), 0.0, 0.080, "leg", 0.03, (0.06, 0.06))
        b.beam((3.50, s * 0.22, 0.24), (3.56, s * 0.32, 0.05), 0.14, 0.12, "dark")
        slab(b, 3.34, 3.80, *sorted((s * 0.20, s * 0.44)), 0.0, 0.070, "leg", 0.03, (0.06, 0.06))
        # Pipes behind the thruster of the nose, gun ball below.
        for z in (0.285, 0.330):
            b.tube([(2.60, s * 0.445, z), (3.00, s * 0.500, z)], 0.017, 5, "steel")


def prow(b):
    """Blunt, bevelled nose in the owner's colour: long sloping hood with the cabin on it, brow, window slot, chin."""
    core(b, neck_ring, [(2.60, 0.40, 0.20, 0.90), (3.40, 0.40, 0.18, 0.88)], 2.60, 3.40)

    def section(x, hw, z0, z1, rake=0.0, low=0.05, high=0.13):
        """Slab sides, cut upper edges."""
        right = [(hw - 0.05, z0), (hw, z0 + low), (hw, max(z1 - high, z0 + low + 0.02)), (hw - 0.11, z1)]
        return [(x + rake * (z - z0), -y, z) for y, z in right] + [(x + rake * (z - z0), y, z) for y, z in right[::-1]]

    # Collar, then the head with one joint.
    with solid(b):
        b.loft([section(2.66, 0.42, 0.20, 0.93), section(2.70, 0.475, 0.160, 0.985), section(2.98, 0.480, 0.155, 1.000), section(3.00, 0.45, 0.18, 0.97)], "team", floor=False, cap=False)
    with solid(b):
        b.loft([section(3.01, 0.45, 0.18, 0.965), section(3.04, 0.485, 0.150, 0.995), section(3.22, 0.485, 0.150, 0.975), section(3.66, 0.480, 0.150, 0.800), section(3.70, 0.450, 0.170, 0.760)], "team", floor=False, cap=True)
    # Brow, slot with the windows, chin leaning back below.
    with solid(b):
        b.loft([section(3.64, 0.480, 0.560, 0.806, 0, 0.04), section(3.90, 0.475, 0.550, 0.715, 0, 0.03, 0.08), section(4.08, 0.455, 0.545, 0.635, 0, 0.02, 0.05), section(4.10, 0.435, 0.555, 0.610, 0, 0.01, 0.03)], "team")
    with solid(b):
        b.loft([section(3.64, 0.445, 0.42, 0.60, 0, 0.02, 0.04), section(3.98, 0.425, 0.42, 0.59, 0, 0.02, 0.04)], "glass")
    with solid(b):
        b.loft([section(3.66, 0.480, 0.140, 0.475, 0, 0.05, 0.03), section(3.86, 0.478, 0.140, 0.472, 0.28, 0.04, 0.03), section(3.96, 0.460, 0.155, 0.460, 0.32, 0.04, 0.03)], "team")
    with solid(b):  # panel in the chin
        b.loft([[(x + 0.32 * (z - 0.155), y, z) for y, z in ((-w, 0.190 + e), (w, 0.190 + e), (w, 0.410 - e), (-w, 0.410 - e))] for x, w, e in ((3.94, 0.37, 0), (3.980, 0.37, 0), (3.994, 0.355, 0.014))], "team", floor=False)
    for y in (-0.30, -0.10, 0.10, 0.30):
        b.box((3.995, y, 0.510), (0.03, 0.035, 0.080), "steel")
    # Cabin: a low, bevelled house on the slope with four windows.
    with solid(b):
        b.loft([[(x0, -w, z0), (x0, w, z0), (x1, w, z1), (x1, -w, z1)] for x0, x1, w, z0, z1 in ((3.02, 3.66, 0.30, 0.960, 0.780), (3.06, 3.60, 0.285, 1.010, 0.845), (3.12, 3.44, 0.21, 1.055, 0.965))], "team", floor=False)
    for y in (-0.165, -0.055, 0.055, 0.165):
        b.beam((3.590, y * 1.12, 0.862), (3.475, y, 0.948), 0.088, 0.030, "glass")
    for s in (-1, 1):
        # Paired tubes on the brow, slot in the cheek, round thruster and lamps under the nose.
        b.beam((3.92, s * 0.30, 0.712), (4.06, s * 0.30, 0.655), 0.075, 0.035, "steel")
        b.box((3.97, s * 0.36, 0.170), (0.06, 0.09, 0.060), "lamp", floor=True)
        flank(b, s, 0.482, 3.14, 3.58, 0.375, 0.440, "dark", 0.022)
        flank(b, s, 0.482, 3.10, 3.28, 0.52, 0.68, "team", 0.024)
        swivel(b, 3.13, 0.490, 0.300, 0.150, s)


def split_core(b):
    """Cuts the dark cores at the joints of the armour, so that the hidden lengths between them can go."""
    import bmesh

    part = b.bm.faces.layers.int["part"]
    for x in (-2.96, -2.86, BREAK - 0.08, BREAK + 0.08, -0.72, -0.54, -0.07, 0.10, 0.84, 0.97, 1.72, 1.88, 2.56, 2.75, 2.95, 3.07):
        faces = [f for f in b.bm.faces if f[part] == b.ids["dark"] and f.calc_area() > 0.02]
        geom = list({*faces, *(e for f in faces for e in f.edges), *(v for f in faces for v in f.verts)})
        bmesh.ops.bisect_plane(b.bm, geom=geom, dist=1e-4, plane_co=(x + MOVE[0], 0, 0), plane_no=(1, 0, 0))


def shape(b, variant):
    damaged = variant == "damaged"
    with b.at(loc=MOVE):
        middle(b, damaged)
        for s in (-1, 1):
            pod(b, s, damaged)
        tower(b)
        neck(b, damaged)
        prow(b)
        if damaged:
            wound(b, STERN, 0.38, 0.20, PLATES, seed=4, away=(0.1, 0.2, -1), cuts=3, facing=True)
            wound(b, DECK, 0.42, 0.16, PLATES, seed=9, away=(0, 0, -1), cuts=3, facing=True)
            wound(b, ROOT, 0.40, 0.20, PLATES, seed=5, away=(0.1, 1, 0.25), squash=(1.25, 1, 1), cuts=3, facing=True)
            wound(b, (-1.75, -1.46, 0.66), 0.34, 0.16, PLATES, seed=7, away=(0, 0.9, -0.4), cuts=3, facing=True)
            for p, q in (((0.98, -0.30, 0.78), (1.50, -0.33, 0.50)), ((-1.42, -0.42, 1.04), (-0.94, -0.10, 1.06)), ((-2.50, -0.70, 0.98), (-2.10, -0.52, 1.02))):
                b.beam(p, q, 0.045, 0.055, "beam")
    if damaged:
        rubble(b, ((0.62, -1.25, 0.17, "brown"), (0.95, -0.98, 0.11, "gold"), (1.30, -1.30, 0.13, "gold"), (1.75, -1.10, 0.09, "brown"), (0.85, -1.62, 0.09, "steel"), (-2.10, -2.08, 0.17, "gold"), (-2.62, -2.12, 0.10, "steel"), (-1.72, -2.10, 0.10, "brown")), seed=8)
    split_core(b)
    visible(b, 3)


# Twelve frames at 900 / 350 ticks: strobes that flash white and fade blue.
CHASE = {"seconds": 2.06, "steps": 12, "row_delay": 0, "energy": 3.0, "warm": (0.75, 0.80, 1.0), "flash": (0.95, 0.97, 1.0),
         "pale": (0.70, 0.75, 1.0), "flare": (0.40, 0.45, 1.0), "deep": (0.12, 0.12, 0.6)}


def lights(b, damaged):
    with_x, with_y, _ = MOVE
    for s in (1,) if damaged else (-1, 1):
        x, y, z = with_x - 0.44, with_y + s * (POD_Y + 0.12), 1.07
        b.glow((x, y, z + 0.005), (0, 0, 1), 0.34, 0.34, 0, up=(0, 1, 0))
        b.glow((x + 0.03, y - 0.03, z - 0.01), (1, -1, 0.4), 0.34, 0.34, 0)
    if not damaged:
        for s in (-1, 1):
            for x in (2.18, 2.50):
                b.glow((with_x + x, with_y + s * 0.440, 0.215), (0, s, 0), 0.17, 0.17, 0)


# ---- paint ---------------------------------------------------------------------------------------------------

def finer(t):
    """The same painter with softened rims and four points per texel. The step tool smooths textures up to 1024 only; without this every seam,
    chip and rim of a 2048 texture is cut hard at the texels and looks like a saw wherever it crosses them at an angle."""
    import copy

    from scipy import ndimage

    # The baked rims are three texels wide; along a border that crosses the texels at an angle they come out in steps.
    weight = np.maximum(ndimage.gaussian_filter(t.on.astype(np.float32), 1.3, truncate=2.4), 1e-4)

    def even(v):
        return ndimage.gaussian_filter(v * t.on, 1.3, truncate=2.4) / weight

    t.tan = np.dstack([np.where(t.on, even(t.tan[..., i]), t.tan[..., i]) for i in range(3)])
    for name in ("edge", "ao"):
        full = np.zeros(t.on.shape, np.float32)
        full[t.on] = getattr(t, name)
        setattr(t, name, even(full)[t.on].astype(np.float32))

    k, size = len(t.p), t.size
    index = np.full((size + 2, size + 2), -1, np.int32)
    index[1:-1, 1:-1][t.on] = np.arange(k, dtype=np.int32)
    rows, cols = np.nonzero(t.on)
    slopes = []
    for dr, dc in ((0, 1), (1, 0)):
        after, before = index[rows + 1 + dr, cols + 1 + dc], index[rows + 1 - dr, cols + 1 - dc]
        me = np.arange(k, dtype=np.int32)
        after, before = (np.where((i >= 0) & (np.einsum("ij,ij->i", t.n[i], t.n) > 0.99) & (t.part[i] == t.part), i, me) for i in (after, before))
        weight = 1 / np.maximum((after != me).astype(np.float32) + (before != me), 1)
        slopes.append((after, before, weight))

    def spread(v):
        flat = v if v.ndim > 1 else v[:, None]
        (a, b), out = [(flat[i] - flat[j]) * w[:, None] for i, j, w in slopes], []
        for x, y in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)):
            out.append(flat + a * x + b * y)
        return np.concatenate(out).reshape((4 * k,) + v.shape[1:]).astype(np.float32)

    f = copy.copy(t)
    f.p, f.ao, f.edge = spread(t.p), spread(t.ao).clip(0, 1), spread(t.edge).clip(0, 1)
    f.n, f.part = np.tile(t.n, (4, 1)), np.tile(t.part, 4)
    for name in ("col", "rough", "metal", "team", "glow", "h"):
        v = getattr(t, name)
        setattr(f, name, np.tile(v, (4,) + (1,) * (v.ndim - 1)))
    return f


def paint(t, variant):
    f = finer(t)
    colours(f, variant)
    for name in ("col", "rough", "metal", "team", "glow", "h"):
        v = getattr(f, name)
        setattr(t, name, v.reshape((4, -1) + v.shape[1:]).mean(0))


def colours(t, variant):
    from gdi_dropship import darken, emblem, outline, print_on, runs, soot as smoke, warning, weathered
    from paint_lib import armour, fractures, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    p, n = t.p, t.n
    x, y, z = (p - np.array(MOVE, np.float32)).T
    ay, side = np.abs(y), np.sign(y)
    for part, colour in (("gold", (156, 122, 62)), ("sand", (168, 134, 74)), ("brown", (104, 84, 50)), ("olive", (118, 100, 58)), ("rib", (140, 110, 56))):
        weathered(t, t[part], colour, axis=0, scale=0.85, amount=0.8 if part == "sand" else 1.0)
    weathered(t, t["team"], axis=0, scale=0.85)
    armour(t, t["trim"], rgb(158, 144, 112), 0.5, 0.45, 0.8)
    armour(t, t["steel"], rgb(98, 95, 88), 0.6, 0.45, 0.8)
    armour(t, t["hatch"], rgb(62, 63, 66), 0.5, 0.45, 0.8)
    armour(t, t["leg"], rgb(112, 108, 102), 0.7, 0.6, 0.8)
    metal(t, t["dark"], rgb(38, 35, 31), 0.6, 0.65, 0.4)
    metal(t, t["duct"], rgb(20, 20, 21), 0.3, 0.75, 0.3)
    metal(t, t["fan"], rgb(206, 210, 214), 0.15, 0.24, 0.55)
    metal(t, t["brass"], rgb(204, 164, 88), 0.5, 0.32, 0.45)
    metal(t, t["beam"], rgb(100, 82, 64), 1.0, 0.6, 0.45)
    # The polished disc: a rim, eight petals, a cap; stains in the joints.
    s = t["fan"]
    u, v = x[s] + 1.02, z[s] - 0.50
    d, a = np.hypot(u, v), np.arctan2(v, u)
    joint = np.maximum(step(0.008, 0.003, np.abs(d - 0.105)), step(0.007, 0.002, np.abs(((a * 8 / math.tau) % 1) - 0.5) * math.tau / 8 * d) * (d > 0.105))
    darken(t, s, joint, 0.50, 0.003)
    t.col[s] *= (0.80 + 0.20 * step(0.27, 0.20, d) - 0.22 * step(0.52, 0.70, noise(p[s], (8, 8, 2.0), 3, 95)))[:, None]
    # Damp and shade towards the belly, softly; steel gets its share of the rain.
    s = t["team gold sand brown"]
    t.col[s] *= (1 - 0.38 * step(0.46, 0.18, z[s] + 0.10 * (noise(p[s], 4, 3, 92) - 0.5)))[:, None]
    s = t["trim steel hatch leg"]
    t.col[s] *= (1 - 0.40 * step(0.47, 0.66, runs(p[s], n[s], 8, 90, 0)))[:, None]
    # Windows: pale panes, some lit.
    dead = variant == "damaged"
    s = t["glass"]
    t.col[s], t.rough[s], t.metal[s] = mix(rgb(20, 28, 36), rgb(62, 80, 94), noise(p[s], 7, 2, 3)), 0.12, 0.0
    slot = (x[s] > 3.7) & (z[s] < 0.6)
    t.col[s] = np.where(slot[:, None], rgb(16, 18, 20) * np.ones((s.sum(), 1)), t.col[s])
    t.rough[s] = np.where(slot, 0.5, t.rough[s])
    pane = np.where(x[s] < 0, np.floor((y[s] + 0.095) / 0.19), np.floor(y[s] / 0.11) + 9)
    lit = ((pane * 7 + 3) % 5 < 2) & ~slot | slot & (np.abs(z[s] - 0.512) < 0.020) & (ay[s] < 0.28) & (n[s, 0] > 0.6)
    t.glow[s] = rgb(255, 190, 105) * (0.16 * lit * (not dead))[:, None]
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(225, 230, 245), rgb(150, 160, 215), 0.3
    s = t["jet"]
    t.col[s], t.glow[s], t.rough[s] = rgb(150, 165, 185), rgb(150, 185, 230) * 0.55 * (~(dead & (y[s] < 0)))[:, None], 0.3
    # Ribs and seams.
    s = t["rib"] & (n[:, 2] > 0.7)
    darken(t, s, line(x[s], 0.082, 0.022) * (ay[s] < 0.52) * (np.abs(ay[s] - 0.0) > 0.03), 0.62, 0.010)
    s = t["olive"] & (n[:, 2] > 0.3) & (ay > 0.62) & (ay < 0.84) & (x > -1.62) & (x < -0.6)
    darken(t, s, line(x[s], 0.045, 0.018), 0.72, 0.012)
    s = t["gold"] & (n[:, 2] > 0.7) & (x > -0.30) & (x < 0.44) & (ay < 0.75)
    darken(t, s, outline(x[s], ay[s], 0.04, 0.54, 0.27, 0.125, 0.02, 0.010), 0.6)
    s = t["hatch"]
    darken(t, s, np.maximum(step(0.011, 0.006, np.abs(y[s])), line(x[s], 0.105, 0.016) * (np.abs(ay[s] - 0.125) < 0.075)), 0.6, 0.006)
    s = t["steel"] & (n[:, 2] > 0.7) & (x > -0.30) & (x < 0.41) & (ay < 0.31)
    warning(t, s, x[s] + y[s], (x[s] > 0.335) | (ay[s] > 0.262), 0.12)
    s = t["brown sand"] & (n[:, 2] > 0.7) & (x < -2.0) & (ay < 0.6)
    darken(t, s, np.maximum(outline(x[s], y[s], -2.98, 0, 0.13, 0.26, 0.02, 0.010), outline(x[s], ay[s], -2.26, 0.36, 0.10, 0.24, 0.02, 0.010)), 0.6)
    # Emblem on the big stern plates, name on the neck, number on the flank and on the tower's roof.
    s = t["gold brown sand olive"] & (np.abs(n[:, 1]) > 0.5) & (ay > POD_Y + 0.25) & (x < -2.0)
    emblem(t, s, -side[s] * (x[s] + 2.62) / 0.36 + 0.5, (z[s] - 0.455) / 0.36 + 0.5)
    s = t["sand"] & (np.abs(n[:, 1]) > 0.6) & (x > 1.8) & (x < 2.65) & (ay > 0.38)
    u = -side[s] * (x[s] - 2.13)
    print_on(t, s, stamp(text_mask("KODIAK"), u / 0.46 + 0.5, (z[s] - 0.530) / 0.105), (38, 30, 22), 0.85)
    print_on(t, s, stamp(text_mask("3A"), -side[s] * (x[s] - 2.485) / 0.15 + 0.5, (z[s] - 0.530) / 0.105), (38, 30, 22), 0.85)
    darken(t, s, step(0.010, 0.005, np.abs(x[s] - 2.395)) * (z[s] > 0.48), 0.6, 0.004)
    # Triangular windows along the forward hull, ladder ticks beside its joints.
    s = t["gold"] & (np.abs(n[:, 1]) > 0.6) & (x > 0.85) & (x < 1.80) & (ay > 0.38)
    for c in (1.02, 1.29, 1.56):
        w = np.abs(x[s] - c) + 0.9 * (0.735 - z[s])
        hole = step(0.080, 0.072, w) * (z[s] < 0.735) * (z[s] > 0.660)
        t.col[s] = mix(t.col[s], rgb(150, 160, 160), hole)
        darken(t, s, step(0.012, 0.0, np.abs(w - 0.085)) * (z[s] < 0.745) * (z[s] > 0.650), 0.7)
    s = t["gold sand"] & (np.abs(n[:, 1]) > 0.6) & (x > 0.9) & (x < 2.65) & (ay > 0.38)
    darken(t, s, line(z[s], 0.052, 0.018) * (np.abs(x[s] - 1.735) < 0.018), 0.7, 0.005)
    s = t["brown"] & (np.abs(n[:, 1]) > 0.8) & (x > 2.05) & (x < 2.42) & (ay > 0.43)
    darken(t, s, line(x[s], 0.034, 0.014), 0.55, 0.008)
    s = t["gold"] & (np.abs(n[:, 1]) > 0.6) & (x > -1.98) & (x < -1.40) & (ay > 1.3)
    print_on(t, s, stamp(text_mask("01"), -side[s] * (x[s] + 1.67) / 0.24 + 0.5, (z[s] - 0.395) / 0.190), (38, 32, 26))
    # Name over the tower's slope, as in the cutscene seen from above; seams of its plates.
    s = t["gold"] & (n[:, 2] > 0.5) & (x < -2.05) & (x > -2.50) & (ay < 0.60)
    emblem(t, s, (y[s] + 0.36) / 0.20 + 0.5, (-x[s] - 2.32) / 0.20 + 0.5)
    print_on(t, s, stamp(text_mask("GDI"), (y[s] - 0.38) / 0.26 + 0.5, (-x[s] - 2.24) / 0.15), (38, 30, 22), 0.85)
    s = t["gold"] & (n[:, 2] > 0.8) & (x < -2.7) & (ay < 0.55)
    darken(t, s, outline(x[s], y[s], -2.98, 0, 0.22, 0.44, 0.03, 0.011), 0.55)
    # Plate joints of the long flanks: upright only, each where a real plate ends.
    s = t["gold sand"] & (ay > 0.75) & (x < 0) & ((n[:, 2] > 0.3) | (np.abs(n[:, 1]) > 0.5))
    darken(t, s, step(0.011, 0.006, np.abs(x[s] + 1.40)) + step(0.011, 0.006, np.abs(x[s] + 2.62)), 0.55, 0.005)
    # Seams on the owner's colour.
    s = t["team"] & (x > 2.68) & (x < 2.99) & (np.abs(n[:, 1]) > 0.6)
    darken(t, s, line(z[s], 0.052, 0.018) * (np.abs(x[s] - 2.945) < 0.018), 0.6, 0.005)
    s = t["team"] & (n[:, 2] > 0.8) & (x > -0.1) & (x < 1.0) & (z > 1.0)
    darken(t, s, line(x[s], 0.060, 0.022) * (np.abs(x[s] - 0.28) < 0.12), 0.6, 0.006)
    # Soot at the intakes, at the swivelling thrusters and along the window slot.
    s = t["team brown gold steel"] & (x > 0.5) & (x < 1.3) & (ay > 0.46)
    smoke(t, s, step(0.72, 1.02, x[s] - 0.14 * (z[s] - 0.45) + 0.18 * (ay[s] < 0.80)), 0.65)
    s = t["gold sand team steel brown"] & (ay > 0.36) & (x > 0.95) & (x < 3.5)
    for cx, cz, cr in ((1.36, 0.445, 0.230), (3.13, 0.300, 0.150)):
        d = np.hypot(x[s] - cx, 0.7 * (z[s] - cz)) / cr
        smoke(t, s, step(1.75, 1.0, d) * step(cz + cr, cz - 0.5 * cr, z[s]), 0.60)
    s = t["team"] & (x > 3.5)
    smoke(t, s, step(0.10, 0.02, np.abs(z[s] - 0.515) - 0.02), 0.45)
    # Scorched sterns, dust at the bottom, oil on the deck.
    s = t["gold brown sand olive steel"] & (x < -2.5) & (ay > 0.75)
    t.col[s] = mix(t.col[s], rgb(34, 29, 26), 0.75 * step(-2.70, -3.15, x[s] + 0.35 * (noise(p[s], 6, 3, 14) - 0.5)))
    s = t["gold brown sand olive team steel dark leg"]
    dust = step(0.30, 0.02, z[s] + 0.25 * (noise(p[s], 5, 4, 71) - 0.5))
    t.col[s] = mix(t.col[s], rgb(104, 84, 58), 0.50 * dust * (1 - 0.6 * np.clip(t.team[s], 0, 1)))
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.8, 1.0, 1.0) + (0.3, 0, 0)) * t["gold brown sand olive rib team hatch trim"] * step(0.48, 0.56, noise(p, 1.1, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack
        for c, r in ((STERN, 0.75), (DECK, 0.60), (ROOT, 0.70), ((-1.85, -1.40, 0.70), 0.80), ((0.05, 0.05, 1.05), 0.30)):
            soot(t, np.array(c) + MOVE, r)
