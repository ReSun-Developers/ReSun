"""Nod gate, 3x1 cells, along X. After the original (NAGATE_A) and Rewire: a dark wall of steel planks between two pale concrete
wedges that rise to the ends, edged in the owner's colour, with the Brotherhood's sign in the middle of both faces. It sinks into a
slot between striped slabs. The concrete is that of nod_wall, which stands in the same row."""
import nod_wall

NAME = "nod_gate_a"
FOLDER, ART = "structures/nod", "structures/nod/nod_gate_a_art.tres"
SIZE = {"": 1024, "damaged": 1024, "barrier": 1024, "barrier_damaged": 1024}
AO_IN_COLOUR = 0.0
VARIANTS = ("", "damaged", "barrier", "barrier_damaged")
PARTS = ["pad", "lip", "slot", "rubble", "cap", "plank", "coping", "back", "team", "emblem", "torn", "steel_torn"]
LENGTH, TOP, MID, FLAT, FOOT = 2.98, 1.52, 1.13, 0.95, 0.50  # end of the gate, height there and in the middle, half the level part, foot of the wedges
CAP, EDGE, PLANK, BACK = 0.225, 0.21, 0.178, 0.12  # half the thickness of each layer; the wedges are nearly as thick as nod_wall
SEAMS = (0.95, 1.45, 1.95, 2.45, 2.75)
PAD = 0.06
SIGN_Z, SIGN = 0.494, 0.575  # height of the sign's middle and its width


def loops(depth, seconds=2.64):
    """Closed at the first frame; forwards it opens."""
    entry = ({"barrier": (None, (0, 0, 0))}, {"open": (seconds, lambda t: {"barrier": ((0, 0, -depth * t), (0, 0, 0))})}, "DOOR", False)
    return {"barrier": entry, "barrier_damaged": entry}


LOOPS = loops(TOP)  # wholly below the bottom of the slot
NEXT_ROLE = {"barrier": "GATE"}


def under(x):
    """Lower border of the pale wedge."""
    return FOOT + (LENGTH - abs(x)) * (MID - FOOT) / (LENGTH - FLAT)


def plate(b, outline, part, thick, torn="torn", seed=1, only=None):
    """Outline of (x, z), counter-clockwise from the front, through the whole gate. Between two points (x, z, 1) it is broken off: there
    the two faces differ and the break between them is uneven. only: -1 or 1, a strip 3 cm deep on that face alone."""
    import random

    rng = random.Random(seed)
    near, far = (thick, -thick) if only is None else (thick, thick - 0.03) if only > 0 else (0.03 - thick, -thick)
    n = len(outline)
    front, back, mid = [], [], []
    for q in outline:
        x, z = q[:2]
        rough = len(q) > 2
        off = [(0 if abs(x) > LENGTH - 0.01 else rng.uniform(-0.045, 0.045), rng.uniform(-0.05, 0.02)) if rough else (0, 0) for _ in range(3)]
        back.append(b.bm.verts.new((x + off[0][0], near, z + off[0][1])))
        front.append(b.bm.verts.new((x + off[1][0], far, z + off[1][1])))
        lift = rng.choice((-0.06, 0.035)) if rough and only is None else 0
        aside = rng.uniform(-0.4, 0.4) * thick * bool(lift)
        mid.append(b.bm.verts.new((x + off[2][0], (near + far) / 2 + aside, z + lift)) if rough else None)
    b.face(front, part)
    b.face(back[::-1], part)
    for i in range(n):
        j = (i + 1) % n
        if len(outline[i]) > 2 and len(outline[j]) > 2:
            b.face((front[j], front[i], mid[i], mid[j]), torn)
            b.face((mid[j], mid[i], back[i], back[j]), torn)
        else:
            corners = [front[j], front[i], back[i], back[j]]
            if len(outline[i]) > 2:
                corners.insert(2, mid[i])
            if len(outline[j]) > 2:
                corners.append(mid[j])
            b.face(corners, part)
        b._seam(front[i], front[j])
        b._seam(back[i], back[j])
        b._seam(front[i], back[i])


def level(b, outline, seed=1):
    """Coping of the level part: dark on top, with a strip of the owner's colour on both faces."""
    plate(b, outline, "coping", CAP - 0.03, "steel_torn", seed)
    for s in (-1, 1):
        plate(b, [(x, z - 0.015 * (z > MID - 0.01), *more) for x, z, *more in outline], "team", CAP - 0.004, "steel_torn", seed, s)


def barrier(b, damaged):
    b.bone = "barrier"
    top = [(FLAT, MID - 0.02), (-FLAT, MID - 0.02)]
    if damaged:
        top = [(2.0, 0.86, 1), (1.2, 0.78, 1), (0.66, 0.86, 1), (0.60, MID - 0.05, 1), (0.24, MID - 0.05, 1), (0.16, 0.90, 1), (0.04, MID - 0.05, 1), (-0.66, MID - 0.05, 1), (-0.74, 0.80, 1), (-1.05, 0.70, 1), (-1.6, 0.92, 1)]
    plate(b, [(0.03 - LENGTH, 0.03), (LENGTH - 0.03, 0.03), (LENGTH - 0.03, FOOT + 0.08), *top, (0.03 - LENGTH, FOOT + 0.08)], "back", BACK, "steel_torn", 2)
    # Planks, one broad one in the middle.
    gap = 0.015
    for k, (x0, x1) in enumerate([(-FLAT, FLAT)] + [(s * a, s * c) for s in (-1, 1) for a, c in zip(SEAMS, SEAMS[1:])]):
        x0, x1 = min(x0, x1) + gap, max(x0, x1) - gap
        up = (lambda x: MID - 0.09) if k == 0 else (lambda x: under(x) + 0.02)
        hi = [(x1, up(x1)), (x0, up(x0))]
        if damaged and k == 0:
            hi = [(x1, 0.74, 1), (0.80, 0.60, 1), (0.70, 0.71, 1), (0.60, MID - 0.10, 1), (0.26, MID - 0.10, 1), (0.18, 0.93, 1), (0.10, 0.99, 1), (0.02, MID - 0.10, 1), (-0.64, MID - 0.10, 1), (-0.68, 0.86, 1), (-0.80, 0.70, 1), (x0, 0.76, 1)]
        if damaged and k == 1:
            hi = [(x1, 0.58, 1), (-1.10, 0.46, 1), (-1.25, 0.66, 1), (-1.36, 0.70, 1), (x0, up(x0), 1)]
        if damaged and k == 5:
            hi = [(x1, up(x1) - 0.12, 1), (1.27, 0.76, 1), (1.12, 0.87, 1), (x0, 0.72, 1)]
        plate(b, [(x0, 0.11), (x1, 0.11), *hi], "plank", PLANK, "steel_torn", 10 + k)
    # Edging in the owner's colour: below, up the ends, along the level top.
    if damaged:
        plate(b, [(-LENGTH, 0), (-0.62, 0, 1), (-0.70, 0.06, 1), (-0.64, 0.13, 1), (-LENGTH, 0.13)], "team", EDGE, "steel_torn", 3)
        plate(b, [(-0.38, 0, 1), (LENGTH, 0), (LENGTH, 0.13), (-0.30, 0.13, 1), (-0.36, 0.07, 1)], "team", EDGE, "steel_torn", 4)
        level(b, [(-0.63, MID - 0.10), (0.03, MID - 0.10, 1), (-0.05, MID - 0.05, 1), (0.02, MID, 1), (-0.57, MID, 1), (-0.63, MID - 0.05, 1)], 5)
        level(b, [(0.25, MID - 0.10, 1), (0.62, MID - 0.10, 1), (0.55, MID - 0.04, 1), (0.59, MID, 1), (0.30, MID, 1), (0.34, MID - 0.06, 1)], 6)
    else:
        plate(b, [(-LENGTH, 0), (LENGTH, 0), (LENGTH, 0.13), (-LENGTH, 0.13)], "team", EDGE)
        end = FLAT + 0.04  # under the wedges, so that nothing shows in the joint
        level(b, [(-end, MID - 0.10), (end, MID - 0.10), (end, MID), (-end, MID)])
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            plate(b, [(SEAMS[-1] + 0.02, 0.13), (LENGTH, 0.13), (LENGTH, FOOT), (SEAMS[-1] + 0.02, under(SEAMS[-1] + 0.02))], "team", EDGE)
    # Concrete wedges.
    if damaged:
        plate(b, [(1.40, under(1.40) - 0.02, 1), (LENGTH, FOOT), (LENGTH, 1.36, 1), (2.84, 1.45, 1), (2.70, 1.43, 1), (2.60, 1.16, 1), (2.42, 1.27, 1), (2.22, 1.00, 1), (2.02, 1.09, 1), (1.72, 0.93, 1), (1.52, 1.05, 1)], "cap", CAP, "torn", 7)
        plate(b, [(-LENGTH, FOOT), (-1.20, under(1.2), 1), (-1.27, 1.10, 1), (-1.60, 1.20, 1), (-1.76, 1.08, 1), (-2.02, 1.30, 1), (-2.16, 1.28, 1), (-2.36, 1.42, 1), (-2.56, 1.40, 1), (-2.76, 1.20, 1), (-LENGTH, 1.14, 1)], "cap", CAP, "torn", 8)
    else:
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                plate(b, [(FLAT - 0.012, MID), (LENGTH, FOOT), (LENGTH, TOP - 0.02), (LENGTH - 0.03, TOP)], "cap", CAP)
    # The plate with the sign, on both faces.
    for s in (-1, 1):
        y = s * (PLANK + 0.012)
        b.face([b.bm.verts.new(p) for p in ((0.41 * s, y, 0.23), (-0.41 * s, y, 0.23), (0.0, y, 0.92))], "emblem")


def pad(b, damaged):
    """Two flat slabs with the slot between them."""
    b.bone = "pad"
    for s in (-1, 1):
        rings = []
        for z, end, cut, outer, inner in ((0.0, 3.0, 0.10, 0.82, 0.32), (PAD - 0.015, 3.0, 0.10, 0.82, 0.33), (PAD, 2.985, 0.10, 0.805, 0.35)):
            ring = [(-end + cut, -outer), (end - cut, -outer), (end, -outer + cut), (end, -inner), (-end, -inner), (-end, -outer + cut)]
            rings.append([(-x * s, y * -s, z) if s > 0 else (x, y, z) for x, y in ring])
        rows = [[b.bm.verts.new(p) for p in ring] for ring in rings]
        for k in range(2):
            for i in range(6):
                j = (i + 1) % 6
                b.face((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]), "lip" if i == 3 else "pad")  # the side towards the slot is steel
            b._seam(rows[k][3], rows[k + 1][3])
            b._seam(rows[k][4], rows[k + 1][4])
        b.face(rows[2], "pad")
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.97, s * 2.988))  # short of the end of the wall
        b.slab([(-0.34, 0.0), (0.34, 0.0), (0.34, 0.05), (-0.34, 0.05)], "x", x0, x1, "lip")
    b.face([b.bm.verts.new(p) for p in ((-2.98, -0.33, 0.012), (2.98, -0.33, 0.012), (2.98, 0.33, 0.012), (-2.98, 0.33, 0.012))], "slot")
    if damaged:
        import random

        import walls

        rng = random.Random(5)
        for x, y, size in ((-2.35, -0.60, 0.19), (-2.15, -0.70, 0.09), (-1.55, -0.52, 0.14), (0.72, -0.55, 0.17), (1.05, -0.69, 0.12), (1.22, -0.55, 0.08), (0.95, 0.58, 0.16), (-1.75, 0.60, 0.14), (-1.55, 0.70, 0.08)):
            points = [(x + size * u * rng.uniform(0.35, 0.6), y + size * v * rng.uniform(0.3, 0.55), PAD - 0.01 + size * w * rng.uniform(0.35, 0.8)) for u in (-1, 1) for v in (-1, 1) for w in (0, 1)]
            walls.solid(b, points, "rubble")


def shape(b, variant):
    if variant.startswith("barrier"):
        barrier(b, variant.endswith("damaged"))
    else:
        pad(b, variant == "damaged")


def sign(t, s, right, up, width):
    """The Brotherhood's sign from paint_lib on the texels s: a black shield, on it frame and tail in the owner's colour. right, up: metres
    from its middle, as the onlooker sees them; width: metres across the frame."""
    from paint_lib import mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    import numpy as np

    n = int(np.clip(width * t.density, 48, 512))
    mark, shield = (m(n * 8).reshape(n, 8, n, 8).mean((1, 3)) for m in (nod_emblem, nod_shield))
    u, v, p = right / width, up / width, t.p[s]
    shield = stamp(shield, u / 1.09 + 0.5, v / 1.09 + 0.5)
    mark = stamp(mark, u + 0.5, v + 0.5) * (1 - 0.3 * step(0.66, 0.74, noise(p, 34, 3, 55)))
    t.col[s] = mix(mix(t.col[s], rgb(20, 19, 20), 0.96 * shield), rgb(244, 242, 240), mark)
    t.team[s] = np.maximum(t.team[s] * (1 - shield), step(0.0, 0.35, mark))  # else thin lines turn pink
    t.ao[s] = np.maximum(t.ao[s], 0.9 * mark)
    t.rough[s] = mix(t.rough[s], np.float32(0.6), shield)
    t.h[s] += 0.003 * mark


def paint_barrier(t, damaged, shaded):
    """shaded: the face towards the player lies away from the sun (nod_gate_b); the sprite is painted lighter there, so the paint is too."""
    from materials_nod import calm_red, nod_grime, nod_plates, nod_steel, unround
    from paint_lib import fractures, noise, step

    import materials as m
    import numpy as np

    unround(t)
    p, n = t.p, t.n
    x, y, z = p.T
    q = (p + np.array((40.0, 0, 0), np.float32)).astype(np.float32)
    calm = step(LENGTH, LENGTH - 0.25, np.abs(x))
    s = t["plank"]
    seams = sorted([-a for a in SEAMS] + list(SEAMS))
    joints = [a for a in seams if abs(a) < 2.7]
    near = nod_plates(t, s, x[s], z[s], joints, (), -10.0, 2.0, 5)
    m.darken(t, s, 11 * step(0.026, 0.012, near))
    nod_grime(t, s, x[s], z[s], 0.9, 6)
    m.darken(t, s, 7 * step(0.55, 0.15, t.ao[s]))
    s = t["coping"]
    nod_steel(t, s, "machinery", -4.0)
    s = t["back"]
    m.coat(t, s, "machinery", -10)
    m.darken(t, s, 10 * step(0.9, 0.3, t.ao[s]))
    s = t["team"]
    # The band at the foot stands in the slot and gets the least light: there the colour is lightest. The owner's colour has to carry the gate.
    low, end = step(0.20, 0.12, z[s]), np.abs(n[s, 0]) > 0.6
    tone = np.where(end, 22.0 if shaded else 19.0, (31.0 if shaded else 16.0) + (3.0 if shaded else 13.0) * low)
    calm_red(t, s, 0.0, ((-2.2, -EDGE, 0.08, 0.22), (1.3, -EDGE, 0.10, 0.25), (0.4, -CAP, 1.08, 0.14), (-1.5, EDGE, 0.10, 0.25), (LENGTH, 0.0, 0.3, 0.16)), 3, 0.0)
    m.darken(t, s, -tone * step(0.9, 1.0, t.team[s]) + 7 * step(0.42, 0.66, noise(p[s], 3.2, 3, 71)))
    t.ao[s] = 1.0
    s = t["emblem"]
    calm_red(t, s, 24.0 if shaded else 6.0, (), 4, None, 1.5)
    sign(t, s, np.where(y[s] < 0, x[s], -x[s]), z[s] - SIGN_Z, SIGN)
    s = t["cap"]
    flank = 67.0 if shaded else 50.0
    nod_wall.cast(t, s, q[s], np.where(n[s, 2] > 0.6, 43.0 if shaded else 38.0, np.where(np.abs(n[s, 0]) > 0.6, 49.0, flank)), calm[s], 7)
    crown = np.interp(np.abs(x), (FLAT, LENGTH), (MID, TOP))
    nod_wall.rim(t, s, q[s], (0.10 - (crown - z) + 0.07 * (noise(q, (5, 5, 0.6), 3, 72) - 0.5))[s], np.where(np.abs(n[s, 1]) > 0.6, flank + 8, 57.0), (0.75 * step(0.95, 0.8, np.abs(n[:, 2])))[s])
    m.darken(t, s, 6 * step(0.10, 0.0, z[s] - np.interp(np.abs(x[s]), (FLAT, LENGTH), (MID, FOOT))) * step(0.3, 0.6, noise(q[s], 5, 3, 73)))
    s = t["torn"]
    if s.any():
        nod_wall.broken(t, s, q[s], 40.0)
    s = t["steel_torn"]
    if s.any():
        m.coat(t, s, "machinery", -6)
        by = 30 * (noise(p[s], 17, 4, 74) - 0.5)
        m.darken(t, s, by)
        t.rough[s], t.metal[s] = 0.85, 0
        t.h[s] += 0.012 * noise(p[s], 14, 3, 75)
    s = t["plank cap team back"]
    m.smudge(t, s, "mud", np.where(t["team"][s], 0.14, 0.42) * step(0.34, 0.02, z[s] + 0.22 * (noise(p[s], 6, 4, 42) - 0.5)) * step(0.36, 0.6, noise(p[s], 2.0, 2, 76)))
    if damaged:
        s = t["cap plank coping team"]
        crack = fractures(p * (0.7, 1, 1)) * np.where(t["cap"], step(0.36, 0.50, noise(p, 2.1, 2, 32)), step(0.50, 0.62, noise(p, 1.9, 2, 32)))
        m.darken(t, s, (np.where(t["cap"], 19, 12) * crack)[s])
        t.h -= 0.006 * crack
        soot = np.zeros(len(p), np.float32)
        for cx, cz, r in ((-1.12, 0.74, 0.46), (0.86, 0.72, 0.42), (1.55, 0.92, 0.36), (0.16, 1.0, 0.18), (-0.5, 0.08, 0.22), (2.6, 1.2, 0.2)):
            soot = np.maximum(soot, step(r, r * 0.25, np.hypot(x - cx, z - cz) + 0.75 * r * (noise(p, 5, 4, 33) - 0.5)))
        m.smudge(t, np.ones(len(p), bool), "gap", 0.72 * soot)
        t.team *= 1 - 0.6 * soot


def paint_pad(t, damaged):
    from materials_nod import crack_lines, nod_black, nod_slab, nod_steel
    from paint_lib import mix, noise, step

    import materials as m
    import numpy as np

    p = t.p
    x, y, z = p.T
    s = t["pad"]
    rim = np.minimum(3.0 - np.abs(x[s]), 0.82 - np.abs(y[s]))
    nod_slab(t, s, rim, np.full(int(s.sum()), 9.0), None, 0.8, True)
    m.darken(t, s, 14)
    # Worn stripes that point outwards from the middle; the paint has come off in flakes and under the tracks.
    across = x[s] + np.sign(x[s]) * np.abs(y[s])
    into = 0.150 - np.abs((across / 0.60) % 1 - 0.5) * 0.60 + 0.012 * (noise(p[s], 14, 4, 61) - 0.5)
    stripe = step(-0.005, 0.005, into)
    off = 0.6 * noise(p[s], 9, 4, 62) + 0.4 * noise(p[s], 32, 3, 63) + 0.10 * step(0.05, 0.0, np.minimum(np.abs(into), rim))
    kept = step(0.60, 0.565, off)
    black = (1 - stripe) * kept
    pale = stripe * kept
    c = m.shade(np.broadcast_to(m.P["machinery"], (int(s.sum()), 3)), -10 + 10 * (noise(p[s], 24, 3, 64) - 0.5))
    t.col[s] = mix(t.col[s], c, 0.90 * black)
    c = m.shade(np.broadcast_to(m.P["concrete_light"], (int(s.sum()), 3)), -5 + 10 * (noise(p[s], 26, 3, 65) - 0.5))
    t.col[s] = mix(t.col[s], c, 0.88 * pale)
    t.h[s] += 0.0012 * kept
    lane = step(0.55, 0.30, np.abs(np.abs(x[s]) - 0.85) + 0.3 * (noise(p[s], 3, 3, 66) - 0.5))
    m.smudge(t, s, "mud", 0.36 * lane + 0.40 * step(0.52, 0.70, noise(p[s], 2.6, 4, 67)) + 0.35 * step(0.12, 0.0, rim) * step(0.4, 0.6, noise(p[s], 5, 3, 68)))
    t.metal[s] = 0
    t.rough[s] = 0.88
    nod_steel(t, t["lip"], "machinery", 0.0)
    nod_black(t, t["slot"])
    s = t["rubble"]
    if s.any():
        q = (p[s] + np.array((40.0, 0, 0), np.float32)).astype(np.float32)
        nod_wall.broken(t, s, q, 33.0)
    if damaged:
        s = t["pad"]
        rng, lines = np.random.default_rng(4), []
        for cx, cy in ((-2.3, -0.5), (-1.1, -0.6), (0.8, -0.5), (1.9, -0.62), (0.9, 0.6), (-1.7, 0.55), (2.4, 0.6)):
            for a in rng.uniform(0, 6.28, 3):
                line = [(cx, cy)]
                for _ in range(4):
                    a += rng.uniform(-0.6, 0.6)
                    line.append((line[-1][0] + 0.15 * np.cos(a), line[-1][1] + 0.12 * np.sin(a)))
                lines.append(line)
        crack = crack_lines(p[s][:, :2] + 0.02 * (noise(p[s], 12, 3, 69) - 0.5)[:, None], lines, 0.014)
        m.darken(t, s, 22 * crack)
        t.h[s] -= 0.006 * crack
        soot = np.zeros(int(s.sum()), np.float32)
        for cx, cy, r in ((-1.1, -0.6, 0.45), (0.85, -0.45, 0.5), (0.9, 0.6, 0.4)):
            soot = np.maximum(soot, step(r, 0.2 * r, np.hypot(x[s] - cx, y[s] - cy) + 0.8 * r * (noise(p[s], 5, 4, 70) - 0.5)))
        m.smudge(t, s, "gap", 0.6 * soot)


def paint(t, variant, shaded=False):
    if variant.startswith("barrier"):
        paint_barrier(t, variant.endswith("damaged"), shaded)
    else:
        paint_pad(t, variant.endswith("damaged"))
