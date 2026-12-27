"""Nod gate, 3x1 cells, along X. After the original (NAGATE_A) and Rewire: a dark wall of planks between two pale stone
wedges that rise to the ends, edged in the owner's colour. It sinks into a slot between striped slabs."""
import gdi_gate_a as gate
import nod_wall

NAME = "nod_gate_a"
FOLDER, ART = "structures/nod", "structures/nod/nod_gate_a_art.tres"
SIZE = {"": 1024, "damaged": 1024, "barrier": 1024, "barrier_damaged": 1024}
VARIANTS = ("", "damaged", "barrier", "barrier_damaged")
PARTS = nod_wall.PARTS + ["pad", "lip", "slot", "cap", "plank", "back", "team", "emblem", "torn"]
LENGTH, TOP, MID, FLAT, FOOT = 2.95, 1.52, 1.13, 0.95, 0.50  # end of the gate, height there and in the middle, half the level part, foot of the wedges
CAP, EDGE, PLANK, BACK = 0.21, 0.195, 0.165, 0.12  # half the thickness of each layer
SEAMS = (0.95, 1.45, 1.95, 2.45, 2.75)
LOOPS = gate.loops(TOP - 0.06)
NEXT_ROLE = {"barrier": "GATE"}


def under(x):
    """Lower border of the pale wedge."""
    return FOOT + (LENGTH - abs(x)) * (MID - FOOT) / (LENGTH - FLAT)


def plate(b, outline, part, thick):
    """Outline in (x, z), counter-clockwise from the front, through the whole gate."""
    b.prism([(x, thick, z) for x, z in outline], [(x, -thick, z) for x, z in outline], part, floor=True)


def level(b, outline):
    """Coping of the level part: dark on top, with a strip of the owner's colour on both faces."""
    plate(b, outline, "plank", CAP - 0.025)
    for y0, y1 in ((-CAP, 0.03 - CAP), (CAP - 0.03, CAP)):
        b.prism([(x, y1, z - 0.012 * (z > MID - 0.01)) for x, z in outline], [(x, y0, z - 0.012 * (z > MID - 0.01)) for x, z in outline], "team", floor=True)


def barrier(b, damaged):
    b.bone = "barrier"
    top = [(FLAT, MID - 0.02), (-FLAT, MID - 0.02)]
    if damaged:
        top = [(2.0, 0.92), (1.0, 0.98), (0.66, 0.90), (0.60, MID - 0.05), (0.24, MID - 0.05), (0.16, 0.94), (0.04, MID - 0.05), (-0.66, MID - 0.05), (-0.74, 0.86), (-1.05, 0.94), (-1.5, 0.98)]
    plate(b, [(0.03 - LENGTH, 0.03), (LENGTH - 0.03, 0.03), (LENGTH - 0.03, FOOT + 0.08), *top, (0.03 - LENGTH, FOOT + 0.08)], "back", BACK)
    # Planks, one broad one in the middle.
    gap = 0.018
    for k, (x0, x1) in enumerate([(-FLAT, FLAT)] + [(s * a, s * c) for s in (-1, 1) for a, c in zip(SEAMS, SEAMS[1:])]):
        x0, x1 = min(x0, x1) + gap, max(x0, x1) - gap
        up = (lambda x: MID - 0.10) if k == 0 else (lambda x: under(x) + 0.02)
        hi = [(x1, up(x1)), (x0, up(x0))]
        if damaged and k == 0:
            hi = [(x1, 0.80), (0.80, 0.66), (0.68, 0.74), (0.62, MID - 0.10), (0.26, MID - 0.10), (0.18, 0.90), (0.10, 0.97), (0.02, MID - 0.10), (-0.64, MID - 0.10), (-0.70, 0.84), (-0.82, 0.74), (x0, 0.80)]
        if damaged and k == 1:
            hi = [(x1, 0.60), (-1.10, 0.52), (-1.25, 0.70), (x0, up(x0))]
        if damaged and k == 5:
            hi = [(x1, up(x1) - 0.12), (1.25, 0.80), (1.10, 0.90), (x0, 0.78)]
        plate(b, [(x0, 0.12), (x1, 0.12), *hi], "plank", PLANK)
    # Edging in the owner's colour: below, up the ends, along the level top.
    if damaged:
        plate(b, [(-LENGTH, 0), (-0.62, 0), (-0.70, 0.06), (-0.64, 0.13), (-LENGTH, 0.13)], "team", EDGE)
        plate(b, [(-0.38, 0), (LENGTH, 0), (LENGTH, 0.13), (-0.30, 0.13), (-0.34, 0.07)], "team", EDGE)
        level(b, [(-0.64, MID - 0.10), (0.02, MID - 0.10), (-0.04, MID - 0.05), (0.03, MID), (-0.58, MID), (-0.62, MID - 0.05)])
        level(b, [(0.26, MID - 0.10), (0.62, MID - 0.10), (0.56, MID - 0.04), (0.58, MID), (0.31, MID), (0.33, MID - 0.06)])
    else:
        plate(b, [(-LENGTH, 0), (LENGTH, 0), (LENGTH, 0.13), (-LENGTH, 0.13)], "team", EDGE)
        level(b, [(-FLAT, MID - 0.10), (FLAT, MID - 0.10), (FLAT, MID), (-FLAT, MID)])
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            plate(b, [(SEAMS[-1] + 0.02, 0.13), (LENGTH, 0.13), (LENGTH, FOOT), (SEAMS[-1] + 0.02, under(SEAMS[-1] + 0.02))], "team", EDGE)
    # Stone wedges.
    if damaged:
        plate(b, [(FLAT + 0.42, under(1.37) - 0.02), (LENGTH, FOOT), (LENGTH, 1.38), (2.84, 1.47), (2.72, 1.45), (2.60, 1.22), (2.42, 1.31), (2.22, 1.05), (2.02, 1.12), (1.72, 0.96), (1.50, 1.08)], "cap", CAP)
        plate(b, [(-LENGTH, FOOT), (-1.20, under(1.2)), (-1.26, 1.13), (-1.60, 1.22), (-1.74, 1.14), (-2.02, 1.32), (-2.16, 1.30), (-2.38, 1.45), (-2.58, 1.43), (-2.78, 1.27), (-LENGTH, 1.20)], "cap", CAP)
    else:
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                plate(b, [(FLAT, MID - 0.005), (LENGTH, FOOT), (LENGTH, TOP - 0.02), (LENGTH - 0.03, TOP), (FLAT, MID + 0.005)], "cap", CAP)
    # Emblem on both faces.
    for s in (-1, 1):
        y = s * (PLANK + 0.012)
        ring = [(-0.40 * -s, y, 0.24), (0.40 * -s, y, 0.24), (0.0, y, 0.90)]
        b.face([b.bm.verts.new(p) for p in ring], "emblem")


def shape(b, variant):
    if variant.startswith("barrier"):
        barrier(b, variant.endswith("damaged"))
    else:
        gate.pad(b, variant == "damaged", thick=0.06, part="pad")


def paint(t, variant):
    from nod_tick_tank import sign
    from paint_lib import fractures, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    damaged = variant.endswith("damaged")
    p, n = t.p, t.n
    x, y, z = p.T
    nod_wall.paint(t, "")
    # Slabs with worn stripes, pointing outwards from the middle.
    s = t["pad"]
    across = x[s] + np.sign(x[s]) * np.abs(y[s])
    worn = 0.05 * (noise(p[s], 6, 3, 61) - 0.5)
    tan = step(-0.012, 0.012, 0.15 - np.abs(((across + worn) / 0.60) % 1 - 0.5) * 0.60)
    tan *= 1 - 0.75 * step(0.55, 0.66, noise(p[s], 5.5, 4, 62))
    c = mix(rgb(50, 47, 37), rgb(74, 70, 54), noise(p[s], 4, 4, 63))
    c = mix(c, rgb(176, 168, 128), 0.92 * tan)
    c = mix(c, rgb(96, 74, 46), 0.55 * step(0.50, 0.72, noise(p[s], 3.2, 4, 64)))
    t.col[s] = c * (0.84 + 0.30 * noise(p[s], 34, 3, 6))[:, None]
    t.rough[s], t.metal[s] = 0.88, 0.0
    metal(t, t["lip"], rgb(112, 92, 56), 0.8, 0.6, 0.4)
    s = t["slot"]
    t.col[s], t.rough[s] = rgb(18, 17, 16), 0.95
    s = t["cap"]
    c = mix(rgb(112, 112, 112), rgb(150, 150, 149), noise(p[s], 2.6, 5, 5))
    c = mix(c, rgb(186, 185, 182), 0.45 * t.edge[s])
    t.col[s] = c * (0.84 + 0.30 * noise(p[s], 34, 3, 6))[:, None]
    s = t["plank"]
    c = mix(rgb(58, 58, 60), rgb(80, 80, 81), noise(p[s], (6, 6, 1.6), 4, 65))
    c = mix(c, rgb(130, 128, 124), 0.40 * t.edge[s])
    t.col[s] = c * (0.86 + 0.26 * noise(p[s], 34, 3, 6))[:, None]
    t.rough[s], t.metal[s] = 0.7, 0.3
    # Rain has washed grime down over stone and planks.
    s = t["cap plank"]
    t.col[s] *= (1 - 0.38 * step(0.50, 0.74, noise(p[s], (6.5, 6.5, 0.8), 4, 67)))[:, None]
    s = t["back torn"]
    t.col[s], t.rough[s] = rgb(26, 26, 28) * (0.6 + 0.8 * noise(p[s], 12, 3, 66))[:, None], 0.9
    team_paint(t, t["team"], 0.86, 0.68)
    # Emblem: a triangular plate of the owner's colour, as in the original, just as large as the Brotherhood's sign needs.
    team_paint(t, t["emblem"], 0.86, 0.72)
    s = t["emblem"]
    sign(t, s, np.where(y[s] < 0, x[s], -x[s]), z[s] - 0.494, 0.555)
    low = t["team plank cap"]
    dust = step(0.30, 0.02, z[low] + 0.2 * (noise(p[low], 7, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(104, 90, 68), 0.35 * dust * (1 - 0.7 * t.team[low]))
    if damaged:
        crack = fractures(p * (0.62, 1, 1)) * np.maximum(step(0.42, 0.52, noise(p, 1.9, 2, 32)), t["cap"]) * ~t["slot lip"]
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack
    if damaged and variant != "damaged":
        soot = np.zeros(len(p), np.float32)
        for cx, cz, r in ((-1.15, 0.72, 0.42), (0.52, 0.72, 0.46), (1.35, 0.88, 0.36), (0.22, 0.45, 0.22)):
            d = np.hypot(x - cx, z - cz) + 0.5 * r * (noise(p, 6, 4, 33) - 0.5)
            soot = np.maximum(soot, step(r, r * 0.35, d))
        t.col[:] = mix(t.col, rgb(20, 19, 19), 0.85 * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
