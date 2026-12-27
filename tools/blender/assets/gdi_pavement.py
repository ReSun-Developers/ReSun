"""Pavement, one cell: plain grey concrete without seams (the original turns the ground into a tile; the look is from its
icon and screenshots). Quarters for every combination of the two sides they touch. A cell with all neighbours is one
square, and so is one without any: the game does not register pavement as a building (blocks_cells = false), so until it
does every cell looks alone, and the squares still lie side by side without a gap."""
import math

import walls

NAME = "gdi_pavement"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_pavement_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["top", "side"]
CONNECTS = ("GDI_PAVEMENT",)
BEVEL = 0.004
THICK, BACK, SLOPE = 0.024, 0.05, 0.022  # height; how far an open edge stays inside the cell; width of its slope
APART = 4  # metres between the pieces while they are built
# Quarter: its corner, and the sides at that corner (x side, y side).
QUARTERS = {"ne": (1, 1, walls.E, walls.N), "nw": (-1, 1, walls.W, walls.N), "sw": (-1, -1, walls.W, walls.S), "se": (1, -1, walls.E, walls.S)}


def places():
    """name: (number, corner, open towards x, open towards y, masks)"""
    out = {"full": (0, None, False, False, walls.masks(lambda m: m in (0, 15)))}
    for name, (sx, sy, ex, ey) in QUARTERS.items():
        for k in range(4):
            ox, oy = bool(k & 1), bool(k & 2)
            mask = walls.masks(lambda m: m not in (0, 15) and bool(m & ex) != ox and bool(m & ey) != oy)
            out[f"{name}{k}"] = (len(out), (sx, sy), ox, oy, mask)
    return out


PLACES = places()
PIECES = {name: (APART * number, [(0, masks)]) for name, (number, *_, masks) in PLACES.items()}


def wave(u, seed):
    """Ragged edge: 0 at the corner and the middle of the cell, so that quarters and cells meet."""
    return 0.030 * math.sin(math.pi * u) * math.sin(9.7 * u + seed) - 0.012 * math.sin(math.tau * 2 * u) * math.cos(seed)


def quarter(b, sx, sy, ox, oy, seed):
    """From the middle of the cell to the corner (sx, sy)."""
    n = 5
    ex, ey = 1 - BACK * ox, 1 - BACK * oy
    edge = []  # (point, normal of the slope or None), from the x side to the y side
    round_ = 0.16 if ox and oy else 0.0
    for i in range(n + 1):
        u = i / n
        edge.append(((ex - ox * wave(u, seed), u * (ey - round_)), (1, 0) if ox else None))
    if round_:
        edge.append(((ex - round_ * 0.3, ey - round_ * 0.3), (0.7, 0.7)))
    for i in range(n, -1, -1):
        u = i / n
        edge.append(((u * (ex - round_), ey - oy * wave(u, seed + 2)), (0, 1) if oy else None))
    if not ox:
        edge = [((ex, 0), None)] + edge[n:]
    if not oy:
        edge = edge[: len(edge) - n - 1] + [((ex if not ox else edge[len(edge) - n - 2][0][0], ey), None if not ox else (1, 0)), ((0, ey), None)]
    clean = []
    for e in edge:
        if not clean or math.dist(e[0], clean[-1][0]) > 1e-6:
            clean.append(e)
        elif e[1]:
            clean[-1] = e
    turn = sx * sy
    put = lambda q, z: b.bm.verts.new((sx * q[0], sy * q[1], z))  # noqa: E731
    top = [put(q, THICK) for q, _ in clean]
    ring = [put((0, 0), THICK)] + top
    b.face(ring[::turn], "top")
    low = [put((q[0] + SLOPE * d[0], q[1] + SLOPE * d[1]), 0.0) if d else None for q, d in clean]
    for i in range(len(top) - 1):
        if low[i] and low[i + 1]:
            b.face((low[i], low[i + 1], top[i + 1], top[i])[::turn], "side")


def shape(b, variant):
    for i, (name, (number, corner, ox, oy, _)) in enumerate(PLACES.items()):
        b.bone = name
        with b.at(loc=(APART * number, 0, 0)):
            if corner is None:
                low, top = ([b.bm.verts.new((x, y, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (0.0, THICK))
                b.face(top, "top")
                for j in range(4):
                    b.face((low[j], low[j - 3], top[j - 3], top[j]), "side")
            else:
                quarter(b, *corner, ox, oy, 1.0 + 1.7 * i)


def tiling(size=512, low=1.5, high=60.0, slope=1.0, seed=1):
    """Smooth noise in 0..1 that repeats after one cell; low and high in waves per cell."""
    import numpy as np

    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(size) * size
    k = np.hypot(*np.meshgrid(f, f))
    a = np.where((k >= low) & (k <= high), 1 / np.maximum(k, 1) ** slope, 0)
    v = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * a).real
    return np.clip(0.5 + v / v.std() / 5, 0, 1).astype(np.float32)


def look_up(image, x, y):
    from scipy import ndimage

    n = image.shape[0]
    return ndimage.map_coordinates(image, [(y + 1) / 2 * n, (x + 1) / 2 * n], order=1, mode="grid-wrap")


def cracks(x, y, count, width, seed):
    """Borders between random cells, repeating after 2 metres."""
    import numpy as np
    from scipy.spatial import cKDTree

    pts = np.random.default_rng(seed).uniform(-1, 1, (count, 2))
    pts = np.concatenate([pts + (2 * i, 2 * j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    d, near = cKDTree(pts).query(np.stack([x, y], 1), k=2, workers=8)
    away = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(pts[near[:, 1]] - pts[near[:, 0]], axis=1))
    return np.clip(1.6 - away / width, 0, 1)


def paint(t, variant):
    from paint_lib import mix, rgb, step

    import numpy as np

    y, z = t.p[:, 1], t.p[:, 2]
    x = t.p[:, 0] - APART * np.round(t.p[:, 0] / APART)
    big, mid, fine = (look_up(tiling(**k), x, y) for k in (dict(low=3, high=16, slope=1.3, seed=3), dict(low=6, high=40, slope=1.2, seed=4), dict(low=30, high=200, slope=0.3, seed=5)))
    c = mix(rgb(124, 123, 119), rgb(134, 133, 128), big)
    c = mix(c, rgb(120, 110, 90), 0.16 * step(0.55, 0.85, mid))
    # Small pits and pale grains.
    c = mix(c, rgb(74, 73, 70), 0.60 * step(0.84, 0.92, fine))
    c = mix(c, rgb(176, 175, 168), 0.35 * step(0.17, 0.10, fine))
    t.col[:] = c * (0.82 + 0.36 * fine)[:, None]
    t.rough[:] = 0.92
    t.h[:] = 0.0015 * fine + 0.0015 * mid
    t.ao[:] = 1.0
    warp = 0.035 * (np.stack([look_up(tiling(low=3, high=20, slope=1.2, seed=s), x, y) for s in (7, 8)]) - 0.5)
    if variant == "damaged":
        crack = np.maximum(cracks(x + warp[0], y + warp[1], 7, 0.012, 12), cracks(x + warp[0], y + warp[1], 26, 0.006, 13) * step(0.45, 0.6, big))
        hole = np.zeros(len(x), np.float32)
        for hx, hy, r in ((0.30, -0.35, 0.34), (-0.50, 0.42, 0.22), (-0.30, -0.60, 0.15)):
            hole = np.maximum(hole, step(r, r * 0.75, np.hypot((x - hx) * 1.25, y - hy) + 1.1 * r * (big - 0.5) + 0.25 * r * (mid - 0.5)))
        t.col[:] = mix(t.col, rgb(84, 70, 52) * (0.7 + 0.6 * fine)[:, None], 0.92 * hole)
        t.col *= 1 - 0.75 * (crack * (1 - hole))[:, None]
        t.h -= 0.004 * crack + 0.008 * hole
    # Earth on the worn slopes.
    s = t["side"]
    t.col[s] = mix(t.col[s] * 0.92, rgb(118, 100, 74), 0.45 * step(THICK, 0.0, z[s]))
