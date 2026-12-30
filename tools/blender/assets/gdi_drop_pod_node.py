"""GDI Drop Pod Node (GAPLUG4 of Firestorm, sprite GAPLUG_D), a plug-in of the GDI Upgrade Center: a tower of blocks with a
console of two lit panels, a wide lamp panel above it, two lamps on its shoulders, two tanks behind and a dish at the side.

After Westwood's render (gdi_upgrade_center/renders/westwood_plugs.jpg, right) at the size of the sprite. The base game has the same
picture for its abandoned Threat Rating Node (GAPLUG1). Origin, mounting and the clip "idle" as in gdi_seeker_control.py."""
import math

from kit import FOOT, STEP, Hidden, bevelled, burst, chunks, pictures, prune, solid, turntable

NAME = "gdi_drop_pod_node"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_drop_pod_node_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["sand", "gold", "brown", "olive", "steel", "dark", "tank", "bowl", "keys", "board", "lamp", "run", "white", "torn"]
BEVEL = 0.010
SHARP = 30.0
GROUND = False
AO_IN_COLOUR, DOUBLE = 0.0, True

DECK = 0.115
BOARD = (0.0, -0.300, 0.800)  # middle of the lamp panel's face
BOARD_W, BOARD_H, LEAN = 0.42, 0.108, 12.0  # half its width and height, leaning back
SHOULDER = 1.125
RUN = [-0.300, -0.095, 0.110, 0.315]  # where the light stops on the panel
DISH = (-0.590, -0.165, 1.000)


def on_board(u, v, w=0.0):
    """Place on the lamp panel: u to the right, v up, w towards the player."""
    a = math.radians(LEAN)
    return BOARD[0] + u, BOARD[1] + v * math.sin(a) - w * math.cos(a), BOARD[2] + v * math.cos(a) + w * math.sin(a)


def console(b):
    """Slanting block with two deep slots; in each a lit panel."""
    line = [(-0.475, DECK - 0.01), (-0.475, DECK + 0.06), (-0.330, 0.600), (-0.12, 0.600), (-0.12, DECK - 0.01)]
    back = [(y + (0.055 if i < 3 else -0.012), z - (0.02 if i in (2, 3) else 0)) for i, (y, z) in enumerate(line)]
    with solid(b):
        b.loft([[(x, y, z) for y, z in back] for x in (-0.27, 0.27)], "dark")
    for x0, x1 in ((-0.315, -0.215), (-0.075, 0.075), (0.215, 0.315)):
        bevelled(b, line, "x", x0, x1, "sand", 0.018, 0.018)
    for s in (-1, 1):
        # Closed above and below the panels.
        for k0, k1 in ((0.0, 0.17), (0.86, 1.0)):
            (ya, za), (yb, zb) = line[1], line[2]
            y0, y1, z0, z1 = ya + (yb - ya) * k0, ya + (yb - ya) * k1, za + (zb - za) * k0, za + (zb - za) * k1
            with solid(b):
                b.loft([[(x, y0 + 0.012, z0), (x, y1 + 0.012, z1), (x, y1 + 0.075, z1), (x, y0 + 0.075, z0)] for x in (s * 0.145 - 0.075, s * 0.145 + 0.075)], "gold")
        (ya, za), (yb, zb) = line[1], line[2]
        pts = [(s * 0.145 + dx, ya + (yb - ya) * k + 0.046, za + (zb - za) * k) for dx, k in ((-0.050, 0.20), (0.050, 0.20), (0.050, 0.83), (-0.050, 0.83))]
        b.face([b.bm.verts.new(q) for q in pts], "keys")


def tank(b, x, broken):
    y, z = 0.300, 0.44
    line = [(0.186, 0.0, "tank"), (0.186, 0.66, "tank"), (0.176, 0.685, "tank"), (0.062, 0.755, "tank"), (0.062, 0.775, "tank")]
    first = len(b.bm.faces)
    if broken:
        b.lathe((x, y, z), [(0.186, 0.0, "tank"), (0.186, 0.28, "tank"), (0.186, 0.54, "tank")], 14)
        from mathutils import Vector

        burst(b, first, lambda c: (c - Vector((x + 0.14, y - 0.10, z + 0.45))).length < 0.17, (x, y, z + 0.30), 0.05, 0.06, 4)
        # The burnt inside: a core that faces outwards, so that no back shows through the hole.
        b.lathe((x, y, z), [(0.140, 0.0, "torn"), (0.140, 0.36, "torn"), (0.176, 0.50, "torn"), (0, 0.44, "torn")], 14)
        return
    b.lathe((x, y, z), line + [(0, 0.775, "tank")], 14)


def shape(b, variant):
    from asset_lib import rect

    damaged = variant == "damaged"
    b.bone = "base"
    turntable(b, [(FOOT, 0.0, "dark"), (FOOT, 0.050, "steel"), (0.610, 0.058, "steel"), (0.610, DECK - 0.018, "steel"), (0.592, DECK, "steel")])
    # Long low block with a lip above and below.
    for z0, z1, dx, part in ((DECK - 0.01, DECK + 0.075, 0.500, "gold"), (DECK + 0.07, 0.405, 0.475, "brown"), (0.400, 0.475, 0.500, "gold")):
        b.loft([rect(0, 0.045, z, h, 0.185 + (h - 0.475), 0.02) for z, h in ((z0, dx), (z1 - 0.012, dx), (z1, dx - 0.012))], part, floor=False)
    console(b)
    # The tower narrows upwards; buttresses at both sides.
    b.loft([rect(0, 0.10, 0.47, 0.400, 0.220, 0.03), rect(0, 0.10, 0.98, 0.330, 0.170, 0.03)], "brown", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            for y0, y1 in ((-0.075, 0.045), (0.125, 0.245)):
                bevelled(b, [(0.30, 0.46), (0.485, 0.46), (0.470, 0.60), (0.375, 0.985), (0.30, 0.985)], "y", y0, y1, "gold", 0.015, 0.015)
            hurt = damaged and s > 0
            if not hurt:
                bevelled(b, [(-0.130, 0.80), (0.190, 0.80), (0.190, SHOULDER - 0.05), (0.150, SHOULDER), (-0.095, SHOULDER), (-0.130, SHOULDER - 0.035)], "x", 0.115, 0.360, "sand", 0.022, 0.020)
                b.box((0.2375, -0.055, SHOULDER + 0.012), (0.185, 0.088, 0.034), "dark", taper=0.008)
                b.box((0.2375, -0.055, SHOULDER + 0.020), (0.130, 0.042, 0.044), "white", taper=0.010)
            else:
                bevelled(b, [(-0.130, 0.80), (0.190, 0.80), (0.190, 0.99), (0.080, 0.93), (-0.130, 0.90)], "x", 0.115, 0.360, "torn", 0.010, 0.006)
    b.box((0, 0.03, 0.985), (0.24, 0.26, 0.10), "gold", taper=0.015)
    # The lamp panel: frame, face and the fittings on its top.
    a = BOARD_W + 0.030
    cut = 0.20 if damaged else a
    with solid(b):
        b.loft([[on_board(u, v, w) for u, v in ((-a + d, -BOARD_H - 0.03 + d), (cut - d, -BOARD_H - 0.03 + d), (cut - d + (0.07 if damaged else 0), BOARD_H + 0.03 - d), (-a + d, BOARD_H + 0.03 - d))]
                for w, d in ((-0.17, 0.0), (-0.012, 0.0), (0.004, 0.012))], "steel")
    if damaged:
        b.face([b.bm.verts.new(on_board(*q)) for q in ((-BOARD_W, -BOARD_H, 0.0065), (0.165, -BOARD_H, 0.0065), (0.225, BOARD_H, 0.0065), (-BOARD_W, BOARD_H, 0.0065))], "board")
        for q0, q1 in (((0.15, 0.03, -0.08), (0.40, -0.03, -0.05)), ((0.15, -0.06, -0.06), (0.33, -0.12, -0.02))):
            b.beam(on_board(*q0), on_board(*q1), 0.030, 0.030, "steel")
    else:
        b.face([b.bm.verts.new(on_board(*q)) for q in ((-BOARD_W, -BOARD_H, 0.0065), (BOARD_W, -BOARD_H, 0.0065), (BOARD_W, BOARD_H, 0.0065), (-BOARD_W, BOARD_H, 0.0065))], "board")
    for u in (-0.29, 0.29) if not damaged else (-0.29,):
        x, y, z = on_board(u, BOARD_H + 0.055, -0.085)
        b.box((x, y, z), (0.235, 0.105, 0.065), "dark", taper=0.02)
    # Tanks and the pipe between them.
    tank(b, -0.192, False)
    tank(b, 0.192, damaged)
    z = 0.44 + 0.755
    pipe = [(-0.192, 0.30, z), (-0.192, 0.30, z + 0.085), (-0.135, 0.30, z + 0.140), (0.135, 0.30, z + 0.140), (0.192, 0.30, z + 0.085), (0.192, 0.30, z)]
    if damaged:
        pipe = pipe[:3] + [(-0.02, 0.29, z + 0.140)]
    b.tube(pipe, 0.047, 6, "steel", cap=damaged)
    # Dish on an arm at the left; the damaged one has broken off.
    x, y, h = DISH
    b.box((x + 0.135, 0.0, h - 0.10), (0.20, 0.11, 0.10), "steel", floor=True, taper=0.01)
    if damaged:
        b.tube([(x + 0.06, 0.0, h - 0.08), (x + 0.01, -0.03, h - 0.04)], 0.032, 6, "torn", cap=True)
    else:
        b.tube([(x + 0.07, 0.0, h - 0.08), (x, y + 0.10, h - 0.01)], 0.038, 6, "steel")
        with b.at(loc=(x, y + 0.075, h), rot=(76, 0, 12), scale=1.2):
            b.lathe((0, 0, 0), [(0.0, -0.030, "steel"), (0.080, -0.020, "bowl"), (0.180, 0.030, "bowl"), (0.222, 0.082, "bowl"), (0.205, 0.090, "bowl"), (0.110, 0.028, "bowl"), (0, 0.006, "bowl")], 14)
            b.tube([(0, 0, 0.0), (0, 0, 0.135)], [0.030, 0.026], 6, "dark", cap=True)
    if damaged:
        with b.at(loc=(-0.40, -0.35, DECK + 0.035), rot=(14, -16, 40)):
            b.lathe((0, 0, 0), [(0.0, -0.030, "steel"), (0.080, -0.020, "bowl"), (0.165, 0.030, "bowl"), (0.150, 0.040, "bowl"), (0.09, 0.014, "bowl"), (0, 0.006, "bowl")], 10)
        chunks(b, [(0.42, -0.30, DECK, 0.12, 30, "sand"), (0.52, -0.16, DECK, 0.07, 70, "gold"), (0.34, -0.42, DECK, 0.07, 10, "steel"), (0.30, 0.02, 0.98, 0.09, 40, "torn")])
    # Lights in front of the dark ones: the bones make them small and hide them.
    b.bone = "run"
    q = [on_board(u, v, 0.022) for u, v in ((-0.082, -BOARD_H + 0.006), (0.082, -BOARD_H + 0.006), (0.082, BOARD_H - 0.006), (-0.082, BOARD_H - 0.006))]
    b.face([b.bm.verts.new(v) for v in q], "run")
    for side, x in (("left", -0.2375), ("right", 0.2375)):
        if damaged and x > 0:
            continue
        b.bone = side
        b.box((x, -0.055, SHOULDER + 0.022), (0.138, 0.050, 0.050), "lamp", taper=0.010)
    prune(b, ("run", "lamp", "white", "board"))


# 14 pictures: the light stops at four places, two pictures each, the second one weaker; the lamp on the right shoulder flashes at the
# beginning, the left one when the light has passed.
PLACE = [0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 0, 0, 0, 0]
WIDE = [1.0, 0.62, 1.0, 0.62, 1.0, 0.62, 1.0, 0.62, 0.25, 0.001, 0.001, 0.001, 0.001, 0.001]
RIGHT = [1.0, 1.0, 0.85, 0.45, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001]
LEFT = [0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 1.0, 1.0, 0.9, 0.45, 0.001, 0.001, 0.001]


def idle(t):
    f = min(int((t % 1.0) * 14 + 1e-6), 13)
    wide, r, l_ = WIDE[f], pictures(t, RIGHT), pictures(t, LEFT)
    return {"run": ((RUN[PLACE[f]], 0, 0), (0, 0, 0), (wide, 1, 1 if wide > 0.01 else 0.001)),
            "right": ((0, 0, 0), (0, 0, 0), (r, r, r)), "left": ((0, 0, 0), (0, 0, 0), (l_, l_, l_))}


def idle_damaged(t):
    """The panel's right half is dead or gone, and with it two stops of the light and the lamp on that side."""
    pose, f = idle(t), min(int((t % 1.0) * 14 + 1e-6), 13)
    del pose["right"]
    if PLACE[f] >= 2:
        pose["run"] = ((RUN[1], 0, 0), (0, 0, 0), (0.001, 1, 0.001))
    return pose


JOINTS = {"base": (None, (0, 0, 0)), "run": (None, on_board(0, 0, 0.010)), "left": (None, (-0.2375, -0.055, SHOULDER + 0.005)), "right": (None, (0.2375, -0.055, SHOULDER + 0.005))}
CLIPS = {"idle": (14 * STEP, idle)}
LOOPS = Hidden(damaged=({k: v for k, v in JOINTS.items() if k != "right"}, {"idle": (14 * STEP, idle_damaged)}))


def paint(t, variant):
    import numpy as np
    from paint_lib import metal, mix, noise, rgb, step

    import materials as m
    import materials_gdi as g

    p, n = t.p, t.n
    x, y, z = p.T
    g.plugin_paint(t)
    m.retint(t, t["sand gold"], strong=0.84)
    # Dark mottled deck.
    s = t["steel"] & (z < DECK + 0.005) & (np.hypot(x, y) < 0.62)
    m.coat(t, s, "steel_dark", -14)
    m.smudge(t, s, "gap", 0.70 * step(0.48, 0.60, noise(p[s], 5, 4, 12)))
    # Low block: lines along it, the brown between the lips in the shade.
    s = t["brown"] & (z < 0.41)
    t.col[s] *= 0.82
    # Tanks: dull blue steel with bands.
    s = t["tank"]
    m.coat(t, s, "machinery", 12)
    m.retint(t, s, to=(101, 6))
    m.smudge(t, s, "soot", 0.5 * step(0.50, 0.64, noise(p[s], (9, 9, 4), 4, 13)))
    g.grooves(t, s, np.maximum(step(0.012, 0.005, np.abs(z[s] - 0.86)), step(0.012, 0.005, np.abs(z[s] - 1.10))), 0.6, 0.005)
    s = t["bowl"]
    metal(t, s, rgb(104, 86, 52), 1.2, 0.7, 0.25)
    t.col[s] = mix(t.col[s], rgb(66, 54, 40), 0.7 * step(0.48, 0.66, noise(p[s], (11, 11, 6), 4, 14)))
    s2 = s & (n[:, 1] < -0.2)
    t.col[s2] *= (0.75 + 0.5 * step(0.05, 0.20, np.hypot(x[s2] - DISH[0], z[s2] - DISH[2])))[:, None]
    g.plugin_seal(t, t["keys board lamp run white"], variant == "damaged")
    m.darken(t, ~t["keys board lamp run white torn"], -8)  # small deep parts: the creases would leave it darker than the sprite
    # Lamp panel: 20 x 5 small lamps, about half of them lit.
    s = t["board"]
    a = math.radians(LEAN)
    u, v = x[s] - BOARD[0], (z[s] - BOARD[2]) / math.cos(a)
    cu, cv = (u + BOARD_W) / (2 * BOARD_W) * 18, (v + BOARD_H) / (2 * BOARD_H) * 5
    d = np.hypot((cu % 1 - 0.5) * 2 * BOARD_W / 18, (cv % 1 - 0.5) * 2 * BOARD_H / 5)
    lit = np.random.default_rng(4).random((18, 5))[np.clip(cu, 0, 17).astype(int), np.clip(cv, 0, 4).astype(int)]
    dead = np.zeros(len(u)) if variant != "damaged" else step(-0.12, 0.06, u)
    dot = step(0.0090, 0.0055, d)
    k = np.where(lit > 0.42, 1.0, 0.22) * (1 - 0.9 * dead)
    t.col[s] = mix(rgb(30, 30, 32), rgb(150, 126, 48) * (0.25 + 0.75 * k)[:, None], dot)
    t.glow[s] = rgb(58, 46, 10) * (dot * k)[:, None]
    t.rough[s], t.metal[s] = 0.5, 0.2
    # The running light takes the owner's colour, as in the original: bright cells behind a dark raster.
    s = t["run"]
    u = x[s] - BOARD[0]
    cell = np.minimum(np.abs((u / 0.0467) % 1 - 0.5), np.abs((((z[s] - BOARD[2]) / math.cos(a) + BOARD_H) / (2 * BOARD_H) * 5) % 1 - 0.5))
    c = 0.45 + 0.30 * step(0.02, 0.14, cell)
    t.col[s] = np.repeat(c[:, None], 3, 1)
    t.team[s], t.rough[s] = 1.0, 0.4
    t.glow[s] = 0.24 * c[:, None]
    # Lit panels: small keys, white and blue, a few red.
    s = t["keys"]
    side = np.where(x[s] > 0, 0.145, -0.145)
    cu, cv = (x[s] - side + 0.05) / 0.10 * 3, (z[s] - 0.23) / 0.34 * 10
    pick = np.random.default_rng(11).random((8, 14))[np.clip(cu + (x[s] > 0) * 4, 0, 7).astype(int), np.clip(cv, 0, 13).astype(int)]
    key = step(0.42, 0.34, np.abs(cu % 1 - 0.5)) * step(0.42, 0.32, np.abs(cv % 1 - 0.5))
    c = np.where((pick < 0.09)[:, None], rgb(226, 60, 50), np.where((pick < 0.6)[:, None], rgb(150, 190, 236), rgb(222, 230, 242)))
    on = 1.0 if variant != "damaged" else np.where(x[s] > 0, 0.0, 1.0)
    t.col[s] = mix(rgb(30, 34, 46), c * (0.35 + 0.65 * np.broadcast_to(on, key.shape))[:, None], key)
    t.glow[s] = c * (0.62 * key * on)[:, None]
    t.rough[s] = 0.4
    s = t["white"]
    t.col[s], t.glow[s], t.rough[s] = rgb(150, 148, 134), rgb(26, 26, 22), 0.4
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(250, 250, 246), rgb(244, 246, 250), 0.3
