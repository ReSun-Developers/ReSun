"""Wireframe over the original sprite, and over the same place of the model. Everything is in metres.

    trace.py grid  <id>                          enlarged sprite with the ground in metres and height rulers
    trace.py lines <id> <trace.json>             the wireframe you read from the sprite, one colour per volume
    trace.py model <id> <work folder> [<trace.json>] [body,dish,turret@x,y,z ...]   the model's edges over it, and the numbers
    trace.py at    <id> <px> <py> x=1.2          where a pixel of the native sprite lies when one coordinate is known (x, y or z)

Options: --sprite 02_damaged (default 01_intact), --out <png>, --zoom 10, --cells 2x3 (when the entity has no foundation).
Units have no building sprite: with `--view side|front|top` the same commands work on the panels of the voxel picture
(03_*_front_side_back_top.png); --metres is the whole length with barrels, --middle the Y in the middle of that length. For another
picture (walkers: sprites/parts/flat_*.png, renders) give --picture and perhaps --panel "x0,y0,x1,y1"; --metres is then its longer way.
Needs REFERENCES (folder `ts` of the reference library) and, for `model`, BLENDER.

trace.json: {"volume": [shape, ...], ...}. A shape is one of
    {"line": [[x,y,z], ...], "closed": true}
    {"box": [x0,y0,z0, x1,y1,z1]}
    {"profile": [[x,z], ...], "y": [y0,y1]}      outline in the plane of the page, drawn at both ends and joined
    {"profile": [[y,z], ...], "x": [x0,x1]}
    {"plan": [[x,y], ...], "z": [z0,z1]}
    {"round": [[radius,z], ...], "at": [x,y]}    rings of a tower, dome or pipe, joined at the sides
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
COLOURS = [(255, 60, 60), (60, 220, 255), (120, 255, 90), (255, 120, 255), (255, 200, 40), (120, 150, 255), (255, 255, 255), (255, 150, 90)]
TOWARDS = {"game": (0.612372, -0.612372, 0.5), "side": (-1, 0, 0), "front": (0, 1, 0), "top": (0, 0, 1)}


def dump(out, view, files):
    """Runs inside Blender: visible edges and all triangles of the models."""
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    points, faces, edges = [], [], []
    for item in files:
        path, _, at = item.partition("@")
        offset = Vector([float(v) for v in at.split(",")]) if at else Vector()
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is None or o.type != "MESH":
                continue
            me, base = o.data, len(points)
            points += [o.matrix_world @ v.co + offset for v in me.vertices]
            me.calc_loop_triangles()
            faces += [[base + i for i in t.vertices] for t in me.loop_triangles]
            sides = {}
            for p in me.polygons:
                for k in p.edge_keys:
                    sides.setdefault(k, []).append(p.normal)
            edges += [(base + a, base + b) for (a, b), n in sides.items() if len(n) != 2 or n[0].dot(n[1]) < math.cos(math.radians(25))]
    tree, eye = BVHTree.FromPolygons(points, faces), Vector(TOWARDS[view]).normalized()
    seen = []
    for a, b in edges:
        a, b = points[a], points[b]
        n = max(2, math.ceil((b - a).length / 0.05))
        spots = [a.lerp(b, i / n) for i in range(n + 1)]
        free = [tree.ray_cast((spots[i] + spots[i + 1]) / 2 + eye * 0.012, eye)[0] is None for i in range(n)]
        start = None
        for i, ok in enumerate(free + [False]):
            if ok and start is None:
                start = i
            elif not ok and start is not None:
                seen.append((*spots[start], *spots[i]))
                start = None
    np.savez(out, points=np.array([tuple(p) for p in points]), faces=np.array(faces), seen=np.array(seen).reshape(-1, 6))


if "--dump" in sys.argv:
    dump(*sys.argv[sys.argv.index("--dump") + 1:][:2], sys.argv[sys.argv.index("--dump") + 3:])
    sys.exit()

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


class Sheet:
    """The picture and the way from metres to its pixels."""

    def __init__(self, a):
        self.view, self.zoom = a.view or "game", a.zoom
        folder = next(iter(glob.glob(os.path.join(os.environ["REFERENCES"], "**", a.id, "in_game", "sprites"), recursive=True)), None)
        if not folder:
            sys.exit(f"no references for {a.id}")
        if self.view == "game":
            self.image = Image.open(os.path.join(folder, a.sprite + "_native.png")).convert("RGBA")
            w, d = self.cells = [int(v) for v in a.cells.split("x")] if a.cells else foundation(a.id)
            # The middle of the frame is the far corner of the footprint.
            self.mid = (self.image.width / 2 + 12 * (w - d), self.image.height / 2 + 6 * (w + d))
            self.solid = np.array(self.image)[..., 3] == 255  # the shadow is half transparent
        else:
            files = glob.glob(os.path.join(folder, "03_*_front_side_back_top.png"))
            source = a.picture or (files and files[0])
            if not source:
                sys.exit("no picture with flat views: give --picture and --panel")
            im = Image.open(source).convert("RGB")
            if a.panel:
                im = im.crop([int(v) for v in a.panel.split(",")])
            elif not a.picture:
                whole, im = im, panel(im, self.view)
            self.solid = solid(im)
            self.image = Image.fromarray(np.dstack([np.array(im), np.where(self.solid, 255, 0).astype(np.uint8)]))
            ys, xs = np.where(self.solid)
            if not a.metres:
                sys.exit("--metres is needed: length of the whole vehicle from the front of its barrel to the back")
            if a.picture:
                long = ys if self.view == "top" else xs
            else:
                long = np.where(solid(panel(whole, "top")))[0]
            self.scale = (long.max() - long.min() + 1) / a.metres
            self.mid = ((xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2 if self.view == "top" else ys.max() + 1)
            self.middle = a.middle
            self.turned = a.flip
            self.zoom = max(1, round(900 / max(self.image.size)))

    def flat(self, p):
        """Metres to pixels of the native picture."""
        x, y, z = np.asarray(p, float).T
        if self.view == "game":
            return np.stack([self.mid[0] + 12 * (x + y), self.mid[1] - 6 * (y - x) - 14.697 * z], -1)
        u, v = {"side": (self.middle - y, z), "front": (-x, z), "top": (x, y - self.middle)}[self.view]
        return np.stack([self.mid[0] + (-u if self.turned else u) * self.scale, self.mid[1] - v * self.scale], -1)

    def big(self, dim=1.0):
        back = Image.new("RGBA", self.image.size, (92, 84, 66, 255))
        back.alpha_composite(self.image)
        im = back.convert("RGB").resize([v * self.zoom for v in self.image.size], Image.Resampling.NEAREST)
        return im if dim == 1 else im.point(lambda v: int(v * dim))

    def draw(self, d, points, colour, width=2):
        d.line([tuple(p) for p in self.flat(points) * self.zoom], fill=colour, width=width)

    def crop(self):
        """Only the part with something in it."""
        ys, xs = np.where(np.array(self.image)[..., 3] > 0)
        m = 5 if self.view == "game" else 12
        lo = max(0, xs.min() - m), max(0, ys.min() - m)
        return [int(v) * self.zoom for v in (*lo, min(self.image.width, xs.max() + m), min(self.image.height, ys.max() + m))]


def panel(im, view):
    """One of the four drawings: front and side above, back and top below, all at one scale."""
    w, h = im.width // 2, im.height // 2
    x, y = {"front": (0, 0), "side": (w, 0), "top": (w, h)}[view]
    return im.crop((x + 2, y + 2, x + w - 2, y + h - 2))


def solid(im):
    data = np.array(im).astype(int)
    return np.abs(data - data[2, 2]).max(2) > 12


def foundation(name):
    for path in glob.glob(os.path.join(REPO, "games", "*", "entities", "**", name + ".tres"), recursive=True):
        if m := re.search(r"foundation = Vector2i\((\d+), (\d+)\)", open(path).read()):
            return int(m[1]), int(m[2])
    sys.exit(f"no foundation found for {name}: give --cells 2x3")


def shape_lines(s):
    if "line" in s:
        return [s["line"] + ([s["line"][0]] if s.get("closed") else [])]
    if "box" in s:
        x0, y0, z0, x1, y1, z1 = s["box"]
        s = {"plan": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "z": [z0, z1]}
    if "round" in s:
        (x, y), n = s["at"], 32
        rings = [[[x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), z] for i in range(n + 1)] for r, z in s["round"]]
        # The two sides as the game camera sees them.
        k = math.sqrt(0.5)
        return rings + [[[x + f * k * r, y + f * k * r, z] for r, z in s["round"]] for f in (1, -1)]
    if "plan" in s:
        ends = [[[x, y, z] for x, y in s["plan"]] for z in s["z"]]
    elif "y" in s:
        ends = [[[u, e, z] for u, z in s["profile"]] for e in s["y"]]
    else:
        ends = [[[e, u, z] for u, z in s["profile"]] for e in s["x"]]
    return [e + [e[0]] for e in ends] + [[a, b] for a, b in zip(*ends)]


def traced(path):
    return {k: [line for s in shapes for line in shape_lines(s)] for k, shapes in json.load(open(path)).items()}


def draw_trace(sheet, im, volumes):
    d = ImageDraw.Draw(im)
    for i, (name, lines) in enumerate(volumes.items()):
        colour = COLOURS[i % len(COLOURS)]
        for line in lines:
            sheet.draw(d, line, colour)
    return im


def legend(im, names, box):
    im = im.crop(box)
    d = ImageDraw.Draw(im)
    for i, name in enumerate(names):
        d.text((6, 6 + 13 * i), name, fill=COLOURS[i % len(COLOURS)], stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def grid(sheet):
    im = sheet.big()
    d = ImageDraw.Draw(im)
    if sheet.view != "game":
        for v in np.arange(-6, 6.01, 0.5):
            c = (255, 255, 0) if v == 0 else (150, 150, 150)
            sheet.draw(d, {"side": [[0, v, 0], [0, v, 4]], "front": [[v, 0, 0], [v, 0, 4]], "top": [[v, -6, 0], [v, 6, 0]]}[sheet.view], c, 1)
            sheet.draw(d, {"side": [[0, -6, v], [0, 6, v]], "front": [[-6, 0, v], [6, 0, v]], "top": [[-6, v, 0], [6, v, 0]]}[sheet.view], c, 1)
        return im
    w, e = sheet.cells
    for x in range(-w, w + 1):
        sheet.draw(d, [[x, -e, 0], [x, e, 0]], (255, 90, 90) if x == 0 else (120, 60, 60), 1)
    for y in range(-e, e + 1):
        sheet.draw(d, [[-w, y, 0], [w, y, 0]], (90, 255, 90) if y == 0 else (60, 110, 60), 1)
    for x, y in ((w, -e), (w, e), (-w, -e)):
        sheet.draw(d, [[x, y, 0], [x, y, 4]], (90, 170, 255), 1)
        for z in range(1, 9):
            p = sheet.flat([[x, y, z / 2]])[0] * sheet.zoom
            d.line([p[0] - 4, p[1], p[0] + 4, p[1]], fill=(90, 170, 255))
            if z % 2 == 0:
                d.text((p[0] + 6, p[1] - 6), f"{z // 2}", fill=(170, 215, 255))
    for p, text in (((w, 0, 0), "+X"), ((0, e, 0), "+Y"), ((0, -e, 0), "-Y (front of screen, left)")):
        q = sheet.flat([p])[0] * sheet.zoom
        d.text(tuple(q), text, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def model(sheet, a):
    folder = os.path.join(a.work, a.id)
    wanted = re.split(r",(?=[a-z])", a.parts) if a.parts else [
        n for n in sorted(os.listdir(folder)) if ("damaged" in n) == ("damaged" in a.sprite) and not n.startswith("turret")]
    files = []
    for part in wanted:
        name, _, at = part.partition("@")
        path = os.path.join(folder, name, "shape.blend")
        if os.path.exists(path):
            files.append(path + (f"@{at}" if at else ""))
    if not files:
        sys.exit(f"no shape.blend in {folder}")
    out = tempfile.mktemp(suffix=".npz")
    run = subprocess.run([os.environ["BLENDER"], "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", "--dump", out, sheet.view, *files],
                         capture_output=True, text=True)
    if run.returncode:
        sys.exit(run.stdout[-1500:] + run.stderr[-1500:])
    data = np.load(out)
    os.remove(out)
    flat = sheet.flat(data["points"])
    # Silhouettes at four times the size of the sprite.
    k = 4
    mask = Image.new("1", [v * k for v in sheet.image.size])
    d = ImageDraw.Draw(mask)
    for f in data["faces"]:
        if a.no_floor and data["points"][f, 2].max() < 0.12:
            continue
        d.polygon([tuple(p) for p in flat[f] * k], fill=1)
    mine = np.array(mask)
    theirs = sheet.solid.repeat(k, 0).repeat(k, 1)
    report = {"parts": [os.path.basename(os.path.dirname(f.partition("@")[0])) for f in files],
              "overlap": round(float((mine & theirs).sum() / (mine | theirs).sum()), 3)}
    for name, axis in (("left", 1), ("right", 1), ("top", 0), ("bottom", 0)):
        ends = [np.where(m.any(0 if axis else 1))[0][0 if name in ("left", "top") else -1] / k for m in (mine, theirs)]
        report[name] = round(float(ends[0] - ends[1]), 1)
    # Red: the model has something where the sprite has nothing; blue: the other way round.
    diff = np.zeros((*mine.shape, 3), np.uint8)
    diff[mine & theirs] = (95, 95, 95)
    diff[mine & ~theirs], diff[~mine & theirs] = (230, 50, 40), (60, 120, 255)
    return data["seen"].reshape(-1, 2, 3), Image.fromarray(diff).resize([v * sheet.zoom for v in sheet.image.size], Image.Resampling.NEAREST), report


def distance(sheet, line, seen):
    """How far a traced line lies from the nearest edge of the model, in pixels of the sprite."""
    ends = sheet.flat(line)
    spots = np.concatenate([a + (b - a) * np.linspace(0, 1, 12)[:, None] for a, b in zip(ends[:-1], ends[1:])])
    a, b = sheet.flat(seen[:, 0]), sheet.flat(seen[:, 1])
    way = b - a
    t = np.clip(((spots[:, None] - a) * way).sum(-1) / np.maximum((way ** 2).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(spots[:, None] - (a + way * t[..., None]), axis=-1).min(1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("grid", "lines", "model", "at"))
    p.add_argument("id")
    p.add_argument("rest", nargs="*")
    p.add_argument("--sprite", default="01_intact")
    p.add_argument("--out", default="")
    p.add_argument("--zoom", type=int, default=10)
    p.add_argument("--cells")
    p.add_argument("--view", choices=("side", "front", "top"))
    p.add_argument("--metres", type=float)
    p.add_argument("--middle", type=float, default=0.0)
    p.add_argument("--panel")
    p.add_argument("--no-floor", action="store_true", help="leave slabs under 12 cm out of the outline, when the original draws none")
    p.add_argument("--picture")
    p.add_argument("--flip", action="store_true", help="the front of the vehicle is on the other side of the picture")
    a = p.parse_intermixed_args()
    sheet = Sheet(a)
    out = a.out or os.path.abspath(f"{a.id}_{a.command}.png")
    box = sheet.crop()
    if a.command == "at":
        px, py, known = float(a.rest[0]), float(a.rest[1]), a.rest[2]
        # Two equations of the picture, one from the known coordinate.
        m = [[12, 12, 0], [6, -6, -14.697], [float(known[0] == c) for c in "xyz"]]
        x = np.linalg.solve(m, [px - sheet.mid[0], py - sheet.mid[1], float(known[2:])])
        print("x {:.2f}  y {:.2f}  z {:.2f}".format(*x))
        return
    if a.command == "grid":
        grid(sheet).crop(box).save(out)
    elif a.command == "lines":
        volumes = traced(a.rest[0])
        shown = [legend(sheet.big(), [], box), legend(draw_trace(sheet, sheet.big(0.75), volumes), volumes, box)]
        side_by_side(shown, 2).save(out)
    else:
        a.work = a.rest[0]
        a.parts = next((r for r in a.rest[1:] if not r.endswith(".json")), "")
        lines = next((r for r in a.rest[1:] if r.endswith(".json")), None)
        volumes = traced(lines) if lines else {}
        seen, diff, report = model(sheet, a)
        over, bare = sheet.big(0.75), Image.new("RGB", [v * sheet.zoom for v in sheet.image.size], (32, 32, 36))
        for im in (over, bare):
            d = ImageDraw.Draw(im)
            for s in seen:
                sheet.draw(d, s, (255, 70, 60) if im is over else (190, 190, 190), 2 if im is over else 1)
        draw_trace(sheet, bare, volumes)
        side_by_side([legend(sheet.big(), [], box), legend(over, [], box), legend(bare, volumes, box), legend(diff, [], box)], 2).save(out)
        print(json.dumps(report))
        print("overlap: shared part of both outlines; left, right, top, bottom: model minus sprite in sprite pixels (+ = right or down)")
        for name, ls in volumes.items():
            off = np.concatenate([distance(sheet, line, seen) for line in ls])
            print(f"  {name:24} traced lines to model edges: middle {np.median(off):.1f} px, 90 % within {np.percentile(off, 90):.1f} px")
    print(out)


def side_by_side(images, columns):
    w, h = images[0].size
    rows = math.ceil(len(images) / columns)
    page = Image.new("RGB", (w * columns + 8 * (columns - 1), h * rows + 8 * (rows - 1)))
    for i, im in enumerate(images):
        page.paste(im, (i % columns * (w + 8), i // columns * (h + 8)))
    return page


if __name__ == "__main__":
    main()
