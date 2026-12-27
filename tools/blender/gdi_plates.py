"""Armour plates and worn paint shared by several GDI buildings (first made for the first version of the war factory)."""
import math


def quad(b, pts, part, toward):
    """Face that looks along `toward`, whatever the order of its corners."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


def raised(b, pts, toward, lift, part, cut=0.014, sink=0.012):
    """Armour plate on a surface: a flat convex outline, `lift` thick, with a chamfered rim and no back."""
    import numpy as np

    p = [np.array(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, toward) < 0:
        p, n = p[::-1], -n
    n /= np.linalg.norm(n)
    c = sum(p) / len(p)
    top = []
    for i, q in enumerate(p):
        a, d = p[i - 1] - q, p[(i + 1) % len(p)] - q
        a, d = a / np.linalg.norm(a), d / np.linalg.norm(d)
        inward = a + d
        inward = inward / max(0.2, np.linalg.norm(np.cross(a, d)))
        if np.dot(inward, c - q) < 0:
            inward = (c - q) / np.linalg.norm(c - q)
        top.append(q + inward * cut + n * lift)
    lo, hi = [b.bm.verts.new(q - n * sink) for q in p], [b.bm.verts.new(q) for q in top]
    m = len(p)
    for i in range(m):
        b.face((lo[i], lo[(i + 1) % m], hi[(i + 1) % m], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def mosaic(b, at, toward, u0, u1, v0, v1, size, seed, parts, fill=0.75, lift=(0.008, 0.024), gap=0.006):
    """Covers a rectangle of the plane at(u, v) with single plates of uneven size and thickness; `fill` is the share that
    carries one, the rest shows the wall between them."""
    import random

    rng = random.Random(seed)

    def cut(a0, a1, c0, c1):
        w, h = a1 - a0, c1 - c0
        if max(w / 1.4, h) < size * rng.uniform(0.75, 1.5):
            part, up, there = rng.choice(parts), rng.uniform(*lift), rng.random() < fill
            if there and min(w, h) > 5 * gap:
                raised(b, [at(a0 + gap, c0 + gap), at(a1 - gap, c0 + gap), at(a1 - gap, c1 - gap), at(a0 + gap, c1 - gap)], toward, up, part, min(0.010, up * 0.7), 0.004)
            return
        k = rng.uniform(0.32, 0.68)
        if w / 1.4 > h:
            cut(a0, a0 + w * k, c0, c1)
            cut(a0 + w * k, a1, c0, c1)
        else:
            cut(a0, a1, c0, c0 + h * k)
            cut(a0, a1, c0 + h * k, c1)

    cut(u0, u1, v0, v1)


def inset(outline, by):
    """The outline moved inwards, every side by the same distance, so that it stays parallel to itself."""
    out = []
    n = len(outline)
    for i, (x, y) in enumerate(outline):
        (x0, y0), (x1, y1) = outline[i - 1], outline[(i + 1) % n]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        ux, uy, vx, vy = (x - x0) / a, (y - y0) / a, (x1 - x) / c, (y1 - y) / c
        k = by / (1 + ux * vx + uy * vy)
        out.append((x - (uy + vy) * k, y + (ux + vx) * k))
    return out


def flat(t, sel):
    """Two coordinates in the plane of every texel's face, for patterns: along the ground and up (or back)."""
    import numpy as np

    p, n = t.p[sel], np.abs(t.n[sel])
    up, side = n[:, 2] > 0.80, n[:, 0] > n[:, 1]
    u = np.where(up, p[:, 0], np.where(side, p[:, 1] + 31.0, p[:, 0]))
    v = np.where(up, p[:, 1] + 57.0, p[:, 2] + np.where(side, 0.0, 19.0))
    return u, v


def patches(u, v, size, seed):
    """Cuts the plane into rectangles of uneven sizes, each at a place of its own (no crossing lines). Returns a random
    number per rectangle and the distance to its border."""
    import numpy as np

    rng = np.random.default_rng(seed)
    tone, near = np.zeros(len(u), np.float32), np.full(len(u), 9.0, np.float32)

    def cut(idx, u0, u1, v0, v1):
        if not len(idx):
            return
        w, h = u1 - u0, v1 - v0
        if max(w / 1.5, h) < size * rng.uniform(0.7, 1.6):
            tone[idx] = rng.random()
            near[idx] = np.minimum(np.minimum(u[idx] - u0, u1 - u[idx]), np.minimum(v[idx] - v0, v1 - v[idx]))
            return
        k = rng.uniform(0.30, 0.70)
        if w / 1.5 > h:
            m = u0 + w * k
            low = u[idx] < m
            cut(idx[low], u0, m, v0, v1)
            cut(idx[~low], m, u1, v0, v1)
        else:
            m = v0 + h * k
            low = v[idx] < m
            cut(idx[low], u0, u1, v0, m)
            cut(idx[~low], u0, u1, m, v1)

    # Every kind of face has a region of its own, far from the others.
    for a in np.unique(np.round(v / 19.0)):
        for c in np.unique(np.round(u / 31.0)):
            idx = np.flatnonzero((np.round(v / 19.0) == a) & (np.round(u / 31.0) == c))
            if len(idx):
                cut(idx, u[idx].min(), u[idx].max(), v[idx].min(), v[idx].max())
    return tone, near


SAND = ((184, 157, 106), (202, 164, 96), (152, 137, 104), (170, 142, 90), (216, 183, 122), (126, 112, 84))
GOLD = ((196, 146, 62), (182, 138, 66), (208, 164, 86), (164, 126, 66))
BROWN = ((130, 109, 74), (150, 122, 78), (104, 92, 72), (166, 135, 82), (116, 91, 60), (140, 125, 96))


def worn(t, sel, tones, size=0.42, seed=1, dirt=1.0, team=False):
    """GDI building plates after Westwood's renders: every plate has a tone of its own, dark smears and runs lie over them,
    grime sits in the corners, the edges are chipped. tones: colours, or shades of the owner's colour with team."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, n = t.p[sel], t.n[sel]
    wall = 1 - np.abs(n[:, 2]) ** 2
    pick, near = patches(*flat(t, sel), size, seed)
    k = (pick * len(tones)).astype(int).clip(0, len(tones) - 1)
    table = np.array([rgb(s * 255, s * 255, s * 255) if team else rgb(*s) for s in tones], np.float32)
    c = table[k]
    big, mid, fine = noise(p, 2.4, 4, 21), noise(p, 10, 3, 22), noise(p, 40, 3, 23)
    c = c * (0.80 + 0.36 * big + 0.10 * (fine - 0.5))[:, None]
    dark = rgb(70, 70, 70) if team else rgb(56, 51, 47)
    # Borders of the plates: a thin shadow that comes and goes.
    c = c * (1 - 0.45 * step(0.016, 0.004, near) * step(0.35, 0.6, mid))[:, None]
    # Runs from above, smears of soot and bare primer.
    run = noise(p, (15, 15, 1.7), 4, 24)
    c = mix(c, dark, 0.60 * dirt * wall * step(0.52, 0.74, run))
    smear = noise(p, (5, 5, 11), 4, 25) * 0.6 + 0.4 * noise(p, (3, 16, 7), 3, 26)
    c = mix(c, dark * 1.15, 0.62 * dirt * step(0.565, 0.66, smear))
    c = mix(c, c * 0.34, 0.75 * step(0.62, 0.15, t.ao[sel]))
    # Worn edges and chips.
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.55 + 0.05, 1), 0.70 * edge * step(0.34, 0.60, mid))
    chip = step(0.76, 0.82, fine * 0.55 + 0.45 * edge) * step(0.40, 0.55, mid)
    c = mix(c, rgb(84, 80, 76), 0.8 * chip)
    t.col[sel] = c
    t.rough[sel] = 0.70 + 0.22 * (big - 0.5) + 0.12 * step(0.565, 0.66, smear)
    t.metal[sel] = 0.5 * chip
    t.h[sel] += 0.0010 * mid - 0.0025 * step(0.012, 0.004, near) - 0.0012 * chip
    if team:
        t.team[sel] = 1 - 0.9 * chip


def yard(t, sel, light=1.0):
    """Pale worn concrete with yellow-brown stains."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    big, fine = noise(p, 1.1, 5, 9), noise(p, 26, 3, 10)
    c = mix(rgb(124, 124, 112), rgb(172, 171, 154), step(0.25, 0.75, big)) * light
    c = mix(c, rgb(150, 122, 74), 0.50 * step(0.56, 0.74, noise(p, 1.9, 5, 11)))
    c = mix(c, rgb(84, 82, 76), 0.35 * step(0.60, 0.72, noise(p, 4.5, 4, 12)))
    c = mix(c, rgb(58, 54, 48), 0.6 * step(0.55, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.84 + 0.32 * fine[:, None])
    t.rough[sel] = 0.93
    t.h[sel] += 0.003 * fine
