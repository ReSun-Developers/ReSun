"""Find inside-out faces: the game does not draw backs, the contact sheets do.

    blender -b --factory-startup --python backfaces.py -- <mesh.blend> ...

Per file, looks from ten directions and prints the share of the visible model that shows the back of
a face, with the places (metres) where it is worst. Above about 0.5 % something is wrong.
"""

import math
import sys
from collections import Counter

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

VIEWS = [(a, 30) for a in range(-45, 315, 45)] + [(-45, 80), (0, 8)]
STEPS = 260


def look(tree, centre, radius, azimuth, elevation):
    a, e = math.radians(azimuth), math.radians(elevation)
    out = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    right = Vector((-math.sin(a), math.cos(a), 0))
    up = out.cross(right)
    seen, wrong = 0, []
    for i in range(STEPS):
        for j in range(STEPS):
            x, y = (2 * i / STEPS - 1) * radius, (2 * j / STEPS - 1) * radius
            hit, normal, _, _ = tree.ray_cast(centre + right * x + up * y + out * 3 * radius, -out)
            if hit is None:
                continue
            seen += 1
            if normal.dot(out) < -1e-4:
                wrong.append(tuple(round(c, 1) + 0.0 for c in hit))
    return seen, wrong


for path in sys.argv[sys.argv.index("--") + 1 :]:
    with bpy.data.libraries.load(path) as (source, target):
        target.meshes = source.meshes
    mesh = bmesh.new()
    for data in target.meshes:
        mesh.from_mesh(data)
    points = [v.co for v in mesh.verts]
    low = Vector(min(p[k] for p in points) for k in range(3))
    high = Vector(max(p[k] for p in points) for k in range(3))
    tree = BVHTree.FromBMesh(mesh)
    seen, places, worst = 0, Counter(), 0.0
    for azimuth, elevation in VIEWS:
        count, wrong = look(tree, (low + high) / 2, (high - low).length / 2, azimuth, elevation)
        seen += count
        places.update(wrong)
        worst = max(worst, len(wrong) / max(count, 1))
    share = sum(places.values()) / max(seen, 1)
    print("BACKFACES %-58s %5.2f %% worst view %5.2f %%  %s" % ("/".join(path.split("/")[-3:-1]), share * 100, worst * 100, places.most_common(3) if worst > 0.003 else ""))
