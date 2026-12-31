"""SAM Upgrade (GACSAM): a tilted pod with two rows of four missiles in a fork, on the ring of the GDI Component Tower.

After the turning sprite and the cameo, with its small tracking dish. The body is only the collar around the tower's rim.
Missiles along +Y and upwards."""
import math

from gdi_component_tower import RING, WEAPON_PARTS, module, weapon_paint, weapon_seal
from kit import prune

NAME = "gdi_sam_upgrade"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_sam_upgrade_art.tres"
SIZE = {"": 512, "turret": 512}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "turret")
PARTS = WEAPON_PARTS
SOCKETS = [("main", "turret", (0.0, 0.0, RING), 0.52, True, (-0.1, 0, 0.49))]
TILT, AXLE = 24.0, (0.0, -0.02, 0.36)
RAM = 0.485  # how far the rams stand from the middle: beside the pod, where the player sees them


def turret(b):
    from asset_lib import rect, rect_y
    from mathutils import Vector

    b.lathe((0, 0, 0), [(0.46, 0.0, "dark"), (0.46, 0.05, "dark"), (0.41, 0.07, "gold"), (0.38, 0.12, "gold"), (0, 0.12, "dark")], 24)
    for s in (-1, 1):
        # Fork with its round bearings.
        with b.at(mirror=s < 0):
            b.loft([rect(0.475, -0.02, 0.03, 0.050, 0.17, 0.02), rect(0.480, -0.02, 0.20, 0.045, 0.12, 0.02), rect(0.480, -0.02, 0.36, 0.045, 0.085, 0.02)], "dark", floor=False)
            b.loft([rect(0.38, -0.02, 0.05, 0.13, 0.17, 0.02), rect(0.42, -0.02, 0.12, 0.08, 0.15, 0.02)], "dark", floor=False)
            with b.at(loc=(0.42, AXLE[1], AXLE[2]), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.0, 0.04, "dark"), (0.125, 0.04, "dark"), (0.125, 0.115, "steel"), (0.095, 0.135, "steel"), (0.045, 0.135, "dark"), (0.045, 0.155, "dark"), (0, 0.155, "dark")], 14)
        # Ram that lifts the front of the pod: a dark barrel on a bracket outside the pod, the bright rod runs up to an eye in its side.
        b.beam((0.30 * s, 0.20, 0.050), (RAM * s, 0.355, 0.050), 0.10, 0.07, "dark")
        a, c, e = (Vector((RAM * s, y, z)) for y, z in ((0.330, 0.085), (0.302, 0.270), (0.275, 0.440)))
        b.tube([a, c], 0.044, 10, "dark", cap=True)
        b.tube([c, e], 0.022, 8, "steel")
        with b.at(loc=(RAM * s, 0.330, 0.085), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.062, "steel"), (0.036, -0.062, "steel"), (0.036, 0.062, "steel"), (0.0, 0.062, "steel")], 8)
        with b.at(loc=(RAM * s, 0.275, 0.440), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.050, "steel"), (0.040, -0.050, "steel"), (0.040, 0.050, "steel"), (0.0, 0.050, "steel")], 10)
    with b.at(loc=AXLE, rot=(TILT, 0, 0)):
        # Pod: slim at the back, a frame around the mouths in front.
        b.loft([rect_y(0, -0.44, 0.02, 0.36, 0.130, 0.05), rect_y(0, -0.36, 0.02, 0.405, 0.185, 0.05), rect_y(0, 0.30, 0.02, 0.405, 0.200, 0.05)], "gold")
        b.loft([rect_y(0, 0.27, 0.02, 0.425, 0.220, 0.05), rect_y(0, 0.31, 0.02, 0.435, 0.230, 0.05), rect_y(0, 0.455, 0.02, 0.435, 0.230, 0.05),
                rect_y(0, 0.475, 0.02, 0.415, 0.210, 0.045)], "sand")
        for i in range(4):
            for z in (-0.075, 0.115):
                x = (i - 1.5) * 0.198
                with b.at(loc=(x, 0.475, z), rot=(-90, 0, 0)):
                    b.lathe((0, 0, 0), [(0.080, 0.0, "steel"), (0.080, 0.016, "steel"), (0.066, 0.016, "hole"), (0.064, 0.004, "hole"), (0.0, 0.004, "hole")], 10)
                    b.lathe((0, 0, 0), [(0.040, 0.004, "steel"), (0.036, 0.030, "red"), (0.0, 0.078, "red")], 7)
        # Lids along the top, hatch at the back, exhaust grille below it.
        for x in (-0.20, 0.20):
            b.box((x, -0.03, 0.232), (0.33, 0.50, 0.035), "sand", taper=0.018)
        b.box((0, -0.455, 0.06), (0.40, 0.05, 0.14), "dark", floor=True, taper=0.01)
        b.loft([rect_y(0, -0.47, -0.105, 0.33, 0.045, 0.01), rect_y(0, -0.34, -0.115, 0.36, 0.060, 0.01)], "steel")
        b.beam((-0.41, 0.02, 0.02), (-0.41, -0.32, 0.02), 0.05, 0.16, "team")
        b.beam((0.41, -0.32, 0.02), (0.41, 0.02, 0.02), 0.05, 0.16, "team")
        # Tracking dish on its block, at the left rear.
        b.loft([rect(-0.25, -0.30, 0.19, 0.115, 0.105, 0.03), rect(-0.25, -0.30, 0.275, 0.095, 0.085, 0.03)], "team", floor=False)
        b.tube([(-0.25, -0.30, 0.26), (-0.25, -0.30, 0.37)], 0.030, 8, "steel", cap=True)
        with b.at(loc=(-0.25, -0.285, 0.43), rot=(-62, 0, -14)):
            r = [(0.0, -0.045), (0.060, -0.035), (0.115, 0.0), (0.145, 0.045)]
            b.lathe((0, 0, 0), [(a, z, "steel") for a, z in r] + [(0.128, 0.045, "steel"), (0.055, -0.008, "steel"), (0.0, -0.018, "steel")], 14)
            b.tube([(0, 0, -0.02), (0, 0, 0.085)], 0.010, 5, "gun")
            b.lathe((0, 0, 0.085), [(0.0, -0.02, "red"), (0.020, 0.0, "red"), (0.0, 0.02, "red")], 6)
        b.tube([(0.31, -0.36, 0.20), (0.31, -0.36, 0.56)], [0.014, 0.006], 5, "gun", cap=True)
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
    from materials_gdi import grooves
    from paint_lib import line, noise, rgb, step

    weapon_paint(t)
    if variant != "turret":
        weapon_seal(t)
        return
    # Coordinates of the level pod.
    a = math.radians(-TILT)
    x, y, z = t.p.T
    dy, dz = y - AXLE[1], z - AXLE[2]
    y, z = dy * math.cos(a) - dz * math.sin(a), dy * math.sin(a) + dz * math.cos(a)
    s = t["steel"] & (y < -0.34) & (z < -0.04)
    grooves(t, s, line(x[s], 0.075, 0.035), 0.8, 0.006)
    s = t["dark"] & (y < -0.44)
    frame = np.maximum(np.abs(x[s]) / 0.15, np.abs(z[s] - 0.06) / 0.045)
    grooves(t, s, step(0.85, 0.92, frame) * step(1.1, 1.0, frame), 0.6)
    s = t["sand"] & (np.abs(y + 0.03) < 0.26) & (z > 0.24)
    grooves(t, s, line(y[s] + 0.03, 0.125, 0.012) * (np.abs(y[s] + 0.03) < 0.20), 0.5)
    s = t["gold"] & (t.p[:, 2] < 0.13)
    grooves(t, s, line(np.degrees(np.arctan2(t.p[s, 1], t.p[s, 0])), 22.5, 2.5), 0.5)
    # Smoke of the launches round the mouths.
    s = t["sand"] & (y > 0.25)
    m.smudge(t, s, "soot", 0.18 * step(0.38, 0.47, y[s] + 0.16 * (noise(t.p[s], 9, 4, 511) - 0.5)))
    weapon_seal(t)
    # The missiles sit deep in black tubes: a dull red tip each, no lamp.
    s = t["red"] & (y > 0.4)
    t.col[s], t.glow[s], t.rough[s] = rgb(74, 24, 20), 0, 0.6
