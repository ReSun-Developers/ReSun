"""Makes one asset from its file in assets/: tools/blender/make.py <asset> <work folder> [shape|bake|paint|export ...]

An asset file has NAME, SIZE (texture), PARTS, shape(b, variant) and paint(t, variant). Optional: VARIANTS
(names of extra models such as "turret" or "damaged"; "" is the body), GROUND (False: nothing under it),
JOINTS and CLIPS (units, see rig_lib.rig), LOOPS, lights(), charge() and buildup() (structures; with SOURCES, buildup() gives several clips
made of the parts of several models, see buildup_lib.make_clips), GRADE (hue shift in degrees,
saturation and brightness factor for the ochre paint, parts to leave out: see paint_lib.grade). GUIDE.md explains them.
Without a list of steps all of them run. Needs BLENDER in the environment.
"""
import importlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "assets"), HERE]


def oversample(size, asset):
    """Textures are painted at double size, for smooth outlines; the large ones only with DOUBLE = True. FAST=1 for tries: never."""
    return 1 if os.environ.get("FAST") else 2 if size <= 1024 or getattr(asset, "DOUBLE", False) else 1


def size_of(asset, variant):
    return asset.SIZE.get(variant, 512) if isinstance(asset.SIZE, dict) else asset.SIZE


def folder_of(work, asset, variant):
    return os.path.join(work, asset.NAME, variant or "body")


def material_of(asset, owner, variant):
    """Name of a material in the buildup clip; install.py links it to the textures of that model."""
    return f"{asset.NAME}_buildup" if owner == asset.NAME and not variant else f"{owner}_{variant}" if variant else owner


def pieces(obj, order, table):
    """Walls: cuts the mesh into its pieces and sets out every turned copy. PIECES = {b.bone: (x it was built at,
    [(degrees around Z, masks)])}; bit m of `masks` says whether it shows with the neighbours m (see walls.py)."""
    import bmesh
    import bpy
    import math
    from mathutils import Matrix

    out = []
    for i, piece in enumerate(order):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        group = bm.faces.layers.int["bone"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[group] != i], context="FACES")
        x, copies = table[piece]
        bmesh.ops.translate(bm, vec=(-x, 0, 0), verts=bm.verts)
        bm.faces.layers.int.remove(group)
        mesh = bpy.data.meshes.new(piece)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(obj.data.materials[0])
        for degrees, masks in copies:
            o = bpy.data.objects.new(f"{piece}__{masks:04x}", mesh)
            o.matrix_world = Matrix.Rotation(math.radians(degrees), 4, "Z")
            bpy.context.collection.objects.link(o)
            out.append(o)
    bpy.data.objects.remove(obj)
    return out


def tilting(obj, joint, bones, order):
    """Turrets: cuts out the parts that tilt, as an object of their own with its origin in the joint.
    TILTS = {variant: (joint, names set as b.bone)}."""
    import bmesh
    import bpy

    out, whole = [], obj.name
    obj.name = obj.data.name = "uncut"  # else the base gets ".001" behind its name
    for name, tilts, at in ((whole, False, (0, 0, 0)), ("barrel__pitch", True, joint)):
        mesh = obj.data.copy()
        mesh.name = name
        bm = bmesh.new()
        bm.from_mesh(mesh)
        group = bm.faces.layers.int["bone"]
        gone = [f for f in bm.faces if (order[f[group]] in bones) != tilts]
        if not gone or len(gone) == len(bm.faces):
            sys.exit(f"TILTS: one side of the joint is empty, parts are {order}")
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bmesh.ops.translate(bm, vec=[-v for v in at], verts=bm.verts)
        bm.faces.layers.int.remove(group)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        o.location = at
        bpy.context.collection.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(obj)
    return out


def in_blender(asset, work, step, variant):
    import asset_lib as lib
    import bpy

    folder = folder_of(work, asset, variant)
    os.makedirs(folder, exist_ok=True)
    name = f"{asset.NAME}_{variant}" if variant else asset.NAME
    size = size_of(asset, variant)
    blend = os.path.join(folder, "unwrapped.blend")
    if step == "buildup":
        import buildup_lib

        if hasattr(asset, "SOURCES"):
            sources = []
            for owner, part_of, matrix, cuts, piece in asset.SOURCES:
                other = importlib.import_module(owner)
                sources.append((material_of(asset, owner, part_of), folder_of(work, other, part_of), matrix, other.PARTS, cuts, piece))
            buildup_lib.make_clips(name, folder, sources, asset.buildup())
        else:
            buildup_lib.make(name, folder, *asset.buildup())
        return
    if step in ("lights", "charge"):
        for damaged in (False, True):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            b = lib.Builder(["light"])
            getattr(asset, step)(b, damaged)
            if not b.bm.faces:
                continue
            obj = b.finish(step)
            lib.report(obj)
            obj.data.attributes.remove(obj.data.attributes["part"])
            lib.export([obj], os.path.join(folder, f"{name}_{step}{'_damaged' * damaged}.glb"))
        return
    if step in ("shape", "bake"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        b = lib.Builder(asset.PARTS)
        asset.shape(b, variant)
        order = list(b.bones)
        obj = b.finish(name, getattr(asset, "SHARP", 38.0))
        obj["bones"] = ",".join(order)
        lib.report(obj)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "shape.blend"))  # always: trace.py compares this one with the sprite
        if step == "shape":
            return
        lib.unwrap(obj, size)
        size *= oversample(size, asset)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        lib.bake_maps(obj, size, os.path.join(folder, "maps.npz"), bevel=getattr(asset, "BEVEL", 0.008),
                      ground=getattr(asset, "GROUND", True) and variant != "turret")
    else:
        import rig_lib

        bpy.ops.wm.open_mainfile(filepath=blend)
        obj = next(o for o in bpy.data.objects if o.type == "MESH")
        obj.data.materials.clear()
        obj.data.materials.append(lib.final_material(obj.name, folder, 2.0))
        obj.data.attributes.remove(obj.data.attributes["part"])
        joints, clips = getattr(asset, "JOINTS", None) if not variant else None, getattr(asset, "CLIPS", None)
        if variant in getattr(asset, "LOOPS", {}):
            joints, clips = asset.LOOPS[variant][:2]
        objs, order = [obj], obj["bones"].split(",")
        del obj["bones"]
        if joints:
            objs.append(rig_lib.rig(obj, order, joints, clips))
        elif variant in getattr(asset, "TILTS", {}):
            objs = tilting(obj, *asset.TILTS[variant], order)
        elif hasattr(asset, "PIECES"):
            objs = pieces(obj, order, asset.PIECES)
        elif "bone" in obj.data.attributes:
            obj.data.attributes.remove(obj.data.attributes["bone"])
        lib.export(objs, os.path.join(folder, name + ".glb"), animated=bool(joints), mode="NLA_TRACKS")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "final.blend"))


def main():
    inside = "--" in sys.argv
    args = sys.argv[sys.argv.index("--") + 1:] if inside else sys.argv[1:]
    asset = importlib.import_module(args[0])
    work, steps = args[1], args[2:] or ["bake", "paint", "export"]
    if not args[2:]:
        steps += [s for s in ("lights", "charge", "buildup") if hasattr(asset, s)]
    if os.environ.get("VARIANTS"):  # only some of them, comma separated; "body" is the body
        chosen = [v.replace("body", "") for v in os.environ["VARIANTS"].split(",")]
        asset.VARIANTS = tuple(v for v in getattr(asset, "VARIANTS", ("",)) if v in chosen)
    variants = getattr(asset, "VARIANTS", ("",))
    for step in steps:
        if step == "paint":
            import paint_lib

            for variant in variants:
                t = paint_lib.Painter(folder_of(work, asset, variant), asset.PARTS)
                asset.paint(t, variant)
                if hasattr(asset, "GRADE"):
                    paint_lib.grade(t, *asset.GRADE)
                t.save(size_of(asset, variant), getattr(asset, "AO_IN_COLOUR", 0.45))
        elif inside:
            for variant in variants if step in ("shape", "bake", "export") else ("",):
                in_blender(asset, work, step, variant)
        else:
            run = subprocess.run(
                [os.environ["BLENDER"], "-b", "--factory-startup", "--python-exit-code", "1", "--python", __file__,
                 "--", args[0], work, step], capture_output=True, text=True)
            print("\n".join(x for x in run.stdout.splitlines() if x.startswith("MODEL")))
            if run.returncode:
                sys.exit(run.stdout[-1500:] + run.stderr[-3000:])


main()
