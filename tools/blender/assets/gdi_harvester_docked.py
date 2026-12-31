"""Harvester at the refinery, for both sides: the crane has taken the container off (original voxel model HORV).

What is left is the cab, a bulkhead behind it and the bare bed with rails and locks. All other shapes, the paint and
the wheels come from gdi_harvester.py, so that the two models can take each other's place. The rails and locks stay where they are: the container of the
refineries (grabber.py) comes down between them."""
import math

import gdi_harvester as harvester

NAME = "gdi_harvester_docked"
FOLDER = "vehicles/gdi"
ART = "vehicles/gdi_harvester_docked_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = harvester.BEVEL, harvester.SHARP
PARTS = harvester.PARTS + ["deck", "hose"]


def bed(b):
    ring = harvester.ring
    # Bulkhead with cut corners, a wide post in the middle and an upper lip.
    full = [(0.36, 0.365), (0.465, 0.44), (0.465, 0.835), (0.315, 0.995)]
    slim = [(0.33, 0.395), (0.430, 0.46), (0.430, 0.815), (0.295, 0.960)]
    b.loft([ring(-0.235, slim), ring(-0.215, full), ring(-0.090, full), ring(-0.065, slim)], "frame")
    b.prism([(-0.105, -0.285, 0.49), (0.105, -0.285, 0.49), (0.105, -0.23, 0.49), (-0.105, -0.23, 0.49)],
            [(-0.080, -0.262, 0.90), (0.080, -0.262, 0.90), (0.080, -0.22, 0.93), (-0.080, -0.22, 0.93)], "dark")
    # Bed, its lip at the back and the edge rails.
    b.loft([ring(-1.36, [(0.40, 0.375), (0.40, 0.470)]), ring(-0.20, [(0.40, 0.375), (0.40, 0.470)])], "deck")
    b.prism([(-0.40, -1.505, 0.385), (0.40, -1.505, 0.385), (0.43, -1.36, 0.375), (-0.43, -1.36, 0.375)],
            [(-0.40, -1.505, 0.425), (0.40, -1.505, 0.425), (0.43, -1.36, 0.495), (-0.43, -1.36, 0.495)], "steel", floor=True)
    b.box((0, -0.80, 0.482), (0.80, 0.075, 0.035), "steel", taper=0.008)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([[(0.560, -1.500, 0.395), (0.42, -1.500, 0.395), (0.42, -1.500, 0.440), (0.560, -1.500, 0.440)],
                    [(0.505, -1.360, 0.385), (0.38, -1.360, 0.385), (0.38, -1.360, 0.510), (0.480, -1.360, 0.510)],
                    [(0.505, -0.060, 0.385), (0.38, -0.060, 0.385), (0.38, -0.060, 0.510), (0.480, -0.060, 0.510)]], "steel")
            # Rails the container slides on, and its locks.
            b.beam((0.205, -1.36, 0.492), (0.205, -0.24, 0.492), 0.060, 0.050, "steel")
            for y in (-1.225, -0.345):
                b.loft([[(0.315 + x * k, y + v * k, z) for x, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((0.050, 0.465), (0.050, 0.505), (0.030, 0.540))],
                       "ochre", floor=False)
                b.lathe((0.315, y, 0.538), [(0.020, 0, "dark"), (0.016, 0.040, "dark"), (0, 0.046, "dark")], 6)
            # Couplings on the bulkhead and their hoses.
            b.tube([(0.265, -0.225, 0.720), (0.265, -0.265, 0.720)], 0.056, 8, "ochre", cap=True)
            b.tube([(0.265, -0.255, 0.720), (0.268, -0.300, 0.690), (0.262, -0.300, 0.540), (0.262, -0.270, 0.470)], 0.030, 6, "hose")
            b.box((0.330, -1.512, 0.402), (0.11, 0.030, 0.040), "tail", floor=True)
    b.box((0, -1.40, 0.345), (0.66, 0.10, 0.07), "dark", floor=True)


def shape(b, variant):
    from kit import prune

    b.bone = "body"
    harvester.chassis(b)
    harvester.cab(b)
    bed(b)
    harvester.fork(b)
    harvester.wheels(b)
    prune(b, keep=harvester.MOVING, turns=24, ups=(4, 14, 30, 60))


JOINTS = {name: joint for name, joint in harvester.JOINTS.items() if name != harvester.LOAD_BONE}  # that went with the container


def idle(t):
    """Engine running, fork resting in the middle of the angles it has in the other model's clip."""
    a = math.tau * t
    return {"body": ((0, 0, 0.003 * math.sin(8 * a)), (0, 0.25 * math.sin(6 * a), 0)), "fork": ((0, 0, 0), (1.2, 0, 0))}


CLIPS = {"idle": (4.0, idle)}


def paint_bed(t, tone=6.0):
    """The bare bed: worn sheet, bright lanes where the container slides, a tread between the rails, hoses, locks."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    s = t["deck"]
    m.coat(t, s, "steel_dark", tone)
    f = s & (n[:, 2] > 0.8)
    lane = step(0.075, 0.035, np.abs(ax[f] - 0.270)) * step(0.50, 0.62, noise(p[f], (14, 3.0, 14), 3, 81))
    m.darken(t, f, -6 * lane)
    ribs = step(0.14, 0.26, np.abs((y[f] / 0.045) % 1 - 0.5)) * step(0.158, 0.150, ax[f])
    m.darken(t, f, 13 * ribs)
    t.h[f] -= 0.004 * ribs
    m.seam(t, f, np.abs(y[f] + 0.800) - 0.048, "flap")
    m.coat(t, t["hose"], "rubber", 2)


def spilt(t):
    """What fell out of the container: a heap below the bulkhead, one at the lip, single crystals along the rails."""
    s = t["deck"] & (t.n[:, 2] > 0.5)
    harvester.film(t, s | t["steel"] & (t.p[:, 1] < -0.25) & (t.p[:, 2] > 0.45), 0.45, 750)
    single = [(x, y, 0.47, 0.03, 1) for x, y in ((0.155, -0.62), (-0.26, -0.55), (0.262, -0.98), (-0.150, -0.93), (0.150, -1.16))]
    harvester.splinters(t, s, [(0.05, -0.36, 0.47, 0.10, 14), (-0.10, -1.29, 0.47, 0.09, 12), *single], 750)


def paint(t, variant):
    harvester.paint(t, variant, paint_bed, "steel fork rim face")
    spilt(t)
