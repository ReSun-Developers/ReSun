"""Harvester at the refinery, for both sides: the crane has taken the container off (original voxel model HORV).

What is left is the cab, a bulkhead behind it and the bare bed with rails and locks. All other shapes, the paint and
the wheels come from gdi_harvester.py, so that the two models can take each other's place."""
import math

import gdi_harvester as harvester

NAME = "gdi_harvester_docked"
FOLDER = "vehicles/gdi"
ART = ("vehicles/gdi_harvester_docked_art.tres", "vehicles/nod_harvester_docked_art.tres")
SIZE = 1024
GRADE = (5, 0.85, 1.06, "tyre rust")  # see paint_lib.grade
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
            b.tube([(0.265, -0.225, 0.720), (0.265, -0.262, 0.720)], 0.048, 8, "ochre", cap=True)
            b.tube([(0.265, -0.255, 0.720), (0.268, -0.315, 0.690), (0.262, -0.315, 0.540), (0.262, -0.290, 0.480)], 0.020, 5, "hose")
            b.tube([(0.385, -0.215, 0.60), (0.385, -0.255, 0.60), (0.385, -0.275, 0.49)], 0.013, 4, "hose")
            b.box((0.330, -1.512, 0.402), (0.11, 0.030, 0.040), "tail", floor=True)
    b.box((0, -1.40, 0.345), (0.66, 0.10, 0.07), "dark", floor=True)


def shape(b, variant):
    b.bone = "body"
    harvester.chassis(b)
    harvester.cab(b)
    bed(b)
    harvester.fork(b)
    harvester.wheels(b)


JOINTS = harvester.JOINTS


def idle(t):
    """Engine running, fork resting."""
    a = math.tau * t
    return {"body": ((0, 0, 0.003 * math.sin(8 * a)), (0, 0.25 * math.sin(6 * a), 0))}


CLIPS = {"idle": (4.0, idle)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, step

    import numpy as np

    harvester.paint(t, variant)
    x, y, z = t.p.T
    metal(t, t["hose"], rgb(40, 40, 42), 0.4, 0.8, 0.1)
    s = t["deck"]
    metal(t, s, rgb(112, 113, 114), 0.9, 0.6, 0.45)
    # Worn walkway between the rails: tread plate, paler where the container slides.
    up = s & (t.n[:, 2] > 0.8)
    q = t.p[up]
    t.col[up] *= (0.86 + 0.34 * step(0.40, 0.70, noise(q, (12, 1.6, 12), 3, 81)))[:, None]
    ribs = line(y[up], 0.040, 0.014) * step(0.160, 0.150, np.abs(x[up]))
    t.col[up] *= 1 - 0.42 * ribs[:, None]
    t.h[up] += 0.004 * ribs
    # Spilled crystals.
    spill = step(0.62, 0.80, noise(q, 24, 4, 82)) * step(0.48, 0.62, noise(q, 4, 3, 83))
    t.col[up] = mix(t.col[up], rgb(84, 170, 62), 0.6 * spill)
