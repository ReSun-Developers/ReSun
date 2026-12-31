"""Copies a finished asset into the game: python3 install.py <asset> <work folder>   (then run: redot --headless --import)

The asset file needs FOLDER ("vehicles/gdi") and ART ("vehicles/gdi_wolverine_art.tres", or a tuple of files that
share the model). Everything else in the art file stays as it is. What gets written there:
CLIPS -> idle, move, fire, die. SOCKETS = [(id, variant, (x, y, z), barrel length[, yaw_free[, start of the barrel]])], in Blender
axes. The barrel starts at the pivot, or this far from it: (x, y, z), the left one of a pair.
PITCH_LIMITS = {variant: (minimum, maximum)} in degrees enables pitch about the joint in TILTS for that turret model.
LOOPS = {variant: (joints, clips[, role[, needs power]])} -> clips of a structure. lights(), charge() and buildup() as well.
charge() is the glow of a weapon that charges: CHARGE = {"seconds": 1.2, parameter of ChargeGlow.gdshader: value}, and CHARGE_DAMAGED
for what differs when damaged.
CLIP_DATA = {variant: {property: value}} -> more properties of such a clip, for example clip_name when the model has several
animations. A property that AnimClipData.gd does not have yet is left out, with a note.
PLACE = {variant: (x, y, z)} -> where a clip's model stands, in Blender axes, when it was built around the origin (one turbine, several slots).
NO_CLIP = (variants) -> their models are copied, but this art file gets no clip of them (parts of an upgrade, faces of the buildup).
WAITS_FOR = {variant: property} -> the clip looks wrong without this property, so all of it is left out until the game has it.
NEXT_ROLE = {variant: role} -> the role of the clip as soon as ArtComponent.gd handles it. Until then it has the one in LOOPS.
HIGH_QUALITY = (variants) -> their textures get the better compression (BC7) in the game. Twice the video memory of the normal one
where a texture has no alpha, so only for surfaces that show the difference, such as glossy metal.
LAMPS_ON = {name: (role, seconds, (x, y, z), reach, colour, [(second, energy)], width of the glow)} -> lights that burn while a clip of that role plays.
SOURCES -> the buildup file holds several clips; each goes to the role of its name (buildup, sell).
NO_SHADOW = (variants) -> models of light, which cast no shadow. Glass casts none either.
Every variant is copied; one without a place in the art file (the "ruined" walls, until the game has a third stage) waits there.
Without an art file only the models are copied.
A model in the game does not contain its textures, it names the WebP files next to it: every texture is stored once, and its
import settings (normal map, compression) are ours. A glow texture that is black everywhere is left out.
CONNECTS = (entity ids) -> the neighbours a wall joins. Team areas in a texture (alpha below 1) switch the owner's colour on."""
import importlib
import json
import math
import os
import re
import shutil
import struct
import sys

from PIL import Image

import glb_webp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "assets"), HERE]
GAME = os.path.join(HERE, "..", "..", "games", "ts")
MAPS = ("base", "orm", "emission", "normal")
TEXTURE = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality={sharp}
compress/normal_map={normal}
mipmaps/generate=true
detect_3d/compress_to=1
"""
# The buildup clip shows the textures of the body.
BUILDUP = """[remap]

importer="scene"
type="PackedScene"

[params]

{links}
"""
LINK = """"{name}": {{
"use_external/enabled": true,
"use_external/fallback_path": "{path}",
"use_external/path": "{path}"
}}"""
LAMP = """[gd_scene load_steps=7 format=3]

[sub_resource type="Gradient" id="fall"]
offsets = PackedFloat32Array(0, 0.35, 0.62, 1)
colors = PackedColorArray(1, 1, 1, 1, 0.8, 0.8, 0.8, 1, 0.22, 0.22, 0.22, 1, 0, 0, 0, 1)

[sub_resource type="GradientTexture2D" id="disc"]
gradient = SubResource("fall")
width = 128
height = 128
fill = 1
fill_from = Vector2(0.5, 0.5)
fill_to = Vector2(1, 0.5)

[sub_resource type="StandardMaterial3D" id="shine"]
transparency = 1
blend_mode = 1
shading_mode = 0
albedo_color = Color({r:g}, {g:g}, {b:g}, 1)
albedo_texture = SubResource("disc")
billboard_mode = 1

[sub_resource type="QuadMesh" id="quad"]
material = SubResource("shine")
size = Vector2({width:g}, {width:g})

[sub_resource type="Animation" id="burn"]
resource_name = "burn"
length = {seconds}
tracks/0/type = "value"
tracks/0/imported = false
tracks/0/enabled = true
tracks/0/path = NodePath("light:light_energy")
tracks/0/interp = 1
tracks/0/loop_wrap = false
tracks/0/keys = {{
"times": PackedFloat32Array({times}),
"transitions": PackedFloat32Array({ones}),
"update": 0,
"values": [{values}]
}}
tracks/1/type = "value"
tracks/1/imported = false
tracks/1/enabled = true
tracks/1/path = NodePath("glow:transparency")
tracks/1/interp = 1
tracks/1/loop_wrap = false
tracks/1/keys = {{
"times": PackedFloat32Array({times}),
"transitions": PackedFloat32Array({ones}),
"update": 0,
"values": [{clear}]
}}

[sub_resource type="AnimationLibrary" id="library"]
_data = {{
&"burn": SubResource("burn")
}}

[node name="{name}" type="Node3D"]

[node name="light" type="OmniLight3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x:g}, {z:g}, {y:g})
light_color = Color({r:g}, {g:g}, {b:g}, 1)
light_energy = 0.0
omni_range = {reach:g}
shadow_enabled = true

[node name="glow" type="MeshInstance3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x:g}, {z:g}, {y:g})
transparency = 1.0
cast_shadow = 0
mesh = SubResource("quad")

[node name="AnimationPlayer" type="AnimationPlayer" parent="."]
libraries = {{
&"": SubResource("library")
}}
"""
# A see-through model (glass) casts no shadow: the engine would draw the shadow of a solid one.
# Without the naming version the engine takes an old one, which renames the node and misses it.
CLEAR = """[remap]

importer="scene"
type="PackedScene"

[params]

_subresources={}
gltf/naming_version=2
"""
MATERIAL = """[gd_resource type="StandardMaterial3D" load_steps={steps} format=3]

[ext_resource type="Texture2D" path="{path}_base.webp" id="1_base"]
[ext_resource type="Texture2D" path="{path}_orm.webp" id="2_orm"]
{glow_file}[ext_resource type="Texture2D" path="{path}_normal.webp" id="4_normal"]

[resource]
resource_name = "{name}"
albedo_texture = ExtResource("1_base")
metallic = 1.0
metallic_texture = ExtResource("2_orm")
metallic_texture_channel = 2
roughness_texture = ExtResource("2_orm")
roughness_texture_channel = 1
{glow}normal_enabled = true
normal_texture = ExtResource("4_normal")
ao_enabled = true
ao_texture = ExtResource("2_orm")
"""
GLOW_FILE = '[ext_resource type="Texture2D" path="{path}_emission.webp" id="3_emission"]\n'
GLOW = 'emission_enabled = true\nemission_energy_multiplier = 2.0\nemission_texture = ExtResource("3_emission")\n'
LIGHTS = """[gd_scene load_steps=6 format=3]

[ext_resource type="PackedScene" path="{path}.glb" id="1_glb"]
[ext_resource type="Shader" path="res://shaders/entities/{shader}.gdshader" id="2_shader"]

[sub_resource type="ShaderMaterial" id="{material}"]
shader = ExtResource("2_shader")
{params}
[sub_resource type="Animation" id="{clip}"]
resource_name = "{clip}"
length = {seconds}
loop_mode = {loop}
tracks/0/type = "value"
tracks/0/imported = false
tracks/0/enabled = true
tracks/0/path = NodePath("{node}:instance_shader_parameters/{value}")
tracks/0/interp = 1
tracks/0/loop_wrap = false
tracks/0/keys = {{
"times": PackedFloat32Array(0, {seconds}),
"transitions": PackedFloat32Array(1, 1),
"update": 0,
"values": [0.0, 1.0]
}}

[sub_resource type="AnimationLibrary" id="library"]
_data = {{
&"{clip}": SubResource("{clip}")
}}

[node name="{name}" instance=ExtResource("1_glb")]

[node name="{node}" parent="." index="0"]
material_override = SubResource("{material}")
cast_shadow = 0
instance_shader_parameters/{value} = 0.0

[node name="AnimationPlayer" type="AnimationPlayer" parent="." index="1"]
libraries = {{
&"": SubResource("library")
}}
"""


def clip_script():
    return open(os.path.join(HERE, "..", "..", "scripts", "data", "AnimClipData.gd")).read()


def shows_role(name):
    with open(os.path.join(HERE, "..", "..", "scripts", "components", "ArtComponent.gd")) as f:
        return re.search(rf"AnimClipData\.Role\.{name}\b", f.read()) is not None


def has_property(name):
    return re.search(rf"@export var {name}\b", clip_script()) is not None


def role_names():
    text = clip_script()
    return [re.sub(r"\W.*", "", x.strip()) for x in re.sub(r"#.*", "", re.search(r"enum Role \{(.*?)\}", text, re.S)[1]).split(",")]


def role_number(name):
    return role_names().index(name)


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def has_team_area(png):
    return Image.open(png).getchannel("A").histogram()[:230] != [0] * 230


def is_black(png):
    return max(high for _, high in Image.open(png).convert("RGB").getextrema()) == 0


def read_glb(path):
    """Description and binary part of a model."""
    with open(path, "rb") as f:
        raw = f.read()
    size = struct.unpack("<I", raw[12:16])[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]


def without_textures(path, glow=True):
    """The model file with links to the WebP files next to it, <model>_<kind>.webp, instead of its own copies of them."""
    data, binary = read_glb(path)
    model = os.path.basename(path)[:-4]
    if not glow:
        for m in data.get("materials", []):
            for key in ("emissiveTexture", "emissiveFactor"):
                m.pop(key, None)
            m.get("extensions", {}).pop("KHR_materials_emissive_strength", None)
        used = [i for i, x in enumerate(data["textures"]) if data["images"][x["source"]]["name"] != "emission"]
        links = [t for m in data["materials"] for t in (m.get("normalTexture"), m.get("occlusionTexture"), *m.get("pbrMetallicRoughness", {}).values())
                 if isinstance(t, dict)]
        for link in links:
            link["index"] = used.index(link["index"])
        data["textures"] = [data["textures"][i] for i in used]
    # Only the parts of the file that are still in use, moved together.
    drop = set()
    for image in data.get("images", []):
        if "bufferView" in image:
            drop.add(image.pop("bufferView"))
        image["uri"] = f"{model}_{image['name']}.png"
    if not glow:
        kept = [i for i, x in enumerate(data["images"]) if x["name"] != "emission"]
        for x in data["textures"]:
            x["source"] = kept.index(x["source"])
        data["images"] = [data["images"][i] for i in kept]
    views, moved, out = [], {}, bytearray()
    for i, view in enumerate(data["bufferViews"]):
        if i not in drop:
            start = view.get("byteOffset", 0)
            moved[i] = len(views)
            views.append({**view, "byteOffset": len(out)})
            out += binary[start:start + view["byteLength"]]
            out += bytes(-len(out) % 4)
    for accessor in data["accessors"]:
        if "bufferView" in accessor:
            accessor["bufferView"] = moved[accessor["bufferView"]]
    data["bufferViews"], data["buffers"] = views, [{"byteLength": len(out)}]
    data = glb_webp.link(data)
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    return struct.pack("<5I", 0x46546C67, 2, 28 + len(text) + len(out), len(text), 0x4E4F534A) + text + struct.pack("<2I", len(out), 0x4E4942) + bytes(out)


def no_shadow(path, nodes):
    """Writes into the import settings of a model that these nodes cast no shadow."""
    old = open(path).read() if os.path.exists(path) else CLEAR
    entries = ",\n".join(f'"PATH:{x}": {{\n"mesh_instance/cast_shadow": 0\n}}' for x in nodes)
    new = re.sub(r"_subresources=.*?(?=\ngltf/)", lambda _: f'_subresources={{\n"nodes": {{\n{entries}\n}}\n}}', old, count=1, flags=re.S)
    if new != old:
        write(path, new)


def shadowless_paths(glb, whole_model):
    """The importer places skinned meshes under the exported rig's Skeleton3D."""
    data = read_glb(glb)[0]
    blended = {i for i, m in enumerate(data.get("materials", [])) if m.get("alphaMode") == "BLEND"}
    meshes = {i for i, m in enumerate(data["meshes"]) if whole_model or any(p.get("material") in blended for p in m["primitives"])}
    return [("rig/Skeleton3D/" if "skin" in n else "") + n["name"]
            for n in data["nodes"] if n.get("mesh") in meshes]


class Art:
    """Sub-resources and arrays of the art file."""

    def __init__(self):
        self.subs, self.clips, self.sockets, self.lines = [], [], [], []

    def clip(self, name, role, *lines):
        # Role 0 is the default, which the editor would leave out.
        number = role_number(role)
        head = [f'[sub_resource type="Resource" id="{name}"]', 'script = ExtResource("2_clip")']
        self.subs.append("\n".join(head + [f"role = {number}"] * bool(number) + list(lines)))
        self.clips.append(name)

    def socket(self, name, model, at, barrel, yaw_free=True, muzzle=None, *, pitch=None, rest_yaw=0):
        x, y, z = at
        angle = math.radians(rest_yaw)
        c, s = round(math.cos(angle), 10), round(math.sin(angle), 10)
        lines = [f'[sub_resource type="Resource" id="socket_{name}"]', 'script = ExtResource("3_socket")', f'id = "{name}"',
                 f"pivot = Transform3D({c:g}, 0, {s:g}, 0, 1, 0, {0.0 - s:g}, 0, {c:g}, {x:g}, {z:g}, {0.0 - y:g})"]
        lines += ["yaw_free = false"] * (not yaw_free) + [f"barrel_length = {barrel:g}"]
        if muzzle:
            lines.append(f"muzzle_offset = Vector3({muzzle[0]:g}, {muzzle[2]:g}, {0.0 - muzzle[1]:g})")
        if pitch is not None:
            (x, y, z), minimum, maximum = pitch
            lines += ["pitch_free = true", f"pitch_pivot = Vector3({x:g}, {z:g}, {0.0 - y:g})",
                      f"min_pitch = {minimum}", f"max_pitch = {maximum}"]
        lines += [f'model_path = "{model}"'] * bool(model)
        self.subs.append("\n".join(lines))
        self.sockets.append(f"socket_{name}")

    def save(self, path, body, damaged, team):
        if not os.path.exists(path):
            print("no art file yet, only models:", path)
            return
        old = open(path).read()
        keep = [x for x in old[old.index("[resource]"):].splitlines()[1:]
                if x and not re.match(r"(model_path|damaged_model_path|animations|script|sockets|connects_to) =", x)]
        at = 1 + next(i for i, x in enumerate(keep) if x.startswith("id ="))
        keep[at:at] = [f'model_path = "{body}"'] + [f'damaged_model_path = "{damaged}"'] * bool(damaged) + self.lines
        if team and "is_remappable = true" not in keep:
            keep.insert(at + 1, "is_remappable = true")
        scripts = ['[ext_resource type="Script" path="res://scripts/data/ArtData.gd" id="1_script"]']
        for items, name, kind, key in ((self.clips, "animations", "AnimClipData", "2_clip"), (self.sockets, "sockets", "SocketData", "3_socket")):
            if items:
                scripts.append(f'[ext_resource type="Script" path="res://scripts/data/{kind}.gd" id="{key}"]')
                keep.append(f'{name} = Array[ExtResource("{key}")]([{", ".join(f"""SubResource("{x}")""" for x in items)}])')
        write(path, "\n\n".join([
            f'[gd_resource type="Resource" script_class="ArtData" load_steps={1 + len(scripts) + len(self.subs)} format=3]',
            "\n".join(scripts), *self.subs, '[resource]\nscript = ExtResource("1_script")\n' + "\n".join(keep)]) + "\n")


def main():
    asset, work = importlib.import_module(sys.argv[1]), sys.argv[2]
    name = asset.NAME
    models = os.path.join(GAME, "assets", "models", asset.FOLDER)
    there = f"res://games/ts/assets/models/{asset.FOLDER}/"
    os.makedirs(models, exist_ok=True)
    body = os.path.join(work, name, "body")
    loops, where, glows, art = getattr(asset, "LOOPS", {}), {}, {}, Art()
    for variant in getattr(asset, "VARIANTS", ("",)):
        model = f"{name}_{variant}" if variant else name
        folder = os.path.join(work, name, variant or "body")
        source = os.path.join(folder, model + ".glb")
        glows[variant] = not is_black(os.path.join(folder, "emission.png"))
        with open(os.path.join(models, model + ".glb"), "wb") as f:
            f.write(without_textures(source, glows[variant]))
        where[variant] = f"{there}{model}.glb"
        clear = shadowless_paths(source, variant in getattr(asset, "NO_SHADOW", ()))
        if clear:
            no_shadow(os.path.join(models, model + ".glb.import"), clear)
        for kind in MAPS:
            png = os.path.join(models, f"{model}_{kind}.png")
            webp = png[:-4] + ".webp"
            unused = kind == "emission" and not glows[variant]
            for old in (png, png + ".import", *((webp, webp + ".import") if unused else ())):
                if os.path.exists(old):
                    os.remove(old)
            if unused:
                continue
            glb_webp.save(os.path.join(folder, kind + ".png"), webp, 92)
            sharp = "true" if variant in getattr(asset, "HIGH_QUALITY", ()) else "false"
            settings = webp + ".import"
            if os.path.exists(settings):
                old = open(settings).read()
                new = re.sub(r"(?<=compress/high_quality=)\w+", sharp, old)
                if new != old:
                    write(settings, new)
            else:
                write(settings, TEXTURE.format(normal=int(kind == "normal"), sharp=sharp))
    for clip in getattr(asset, "CLIPS", {}):
        art.clip(clip, clip.upper())
    for variant, (_, _, *more) in loops.items():
        if variant.endswith("_damaged") or variant in getattr(asset, "NO_CLIP", ()):
            continue
        needed = getattr(asset, "WAITS_FOR", {}).get(variant)
        if needed and not has_property(needed):
            print(f"clip left out until AnimClipData.gd has {needed}:", variant)
            continue
        lines = [f'model_path = "{where[variant]}"']
        if variant + "_damaged" in where:
            lines.append(f'damaged_model_path = "{where[variant + "_damaged"]}"')
        if variant in getattr(asset, "PLACE", {}):
            x, y, z = asset.PLACE[variant]
            lines.append(f"offset = Vector3({x:g}, {z:g}, {0.0 - y:g})")
        if more[1:] and not more[1]:
            lines.append("requires_power = false")
        for key, value in getattr(asset, "CLIP_DATA", {}).get(variant, {}).items():
            if has_property(key):
                lines.append(f"{key} = {json.dumps(value)}")
            else:
                print("left out, AnimClipData.gd does not have it:", variant, key)
        role, later = more[0] if more else "ACTIVE", getattr(asset, "NEXT_ROLE", {}).get(variant)
        if later and shows_role(later):
            role = later
        elif later:
            print(f"role {role} until ArtComponent.gd shows {later}:", variant)
        art.clip(variant, role, *lines)
    for node, role, shader, material, clip, value, more in (
            ("lights", "ACTIVE", "ChaseLights", "chase", "climb", "cycle", ()),
            ("charge", "CHARGE", "ChargeGlow", "glow", "charge", "charge", ('clip_name = "charge"', "loop = false"))):
        if not hasattr(asset, node):
            continue
        lines, settings = [], {"lights": "CHASE", "charge": "CHARGE"}[node]
        for key, suffix in (("model_path", f"_{node}"), ("damaged_model_path", f"_{node}_damaged")):
            glb = os.path.join(body, name + suffix + ".glb")
            if os.path.exists(glb):
                shutil.copy(glb, models)
                set_up = dict(getattr(asset, settings, {}))
                if suffix.endswith("_damaged"):
                    set_up.update(getattr(asset, settings + "_DAMAGED", {}))
                seconds = set_up.pop("seconds", 2.4)
                params = "".join(f"shader_parameter/{k} = " + (f"Color({v[0]:g}, {v[1]:g}, {v[2]:g}, 1)" if isinstance(v, tuple) else str(float(v))) + "\n"
                                 for k, v in set_up.items())
                write(os.path.join(models, name + suffix + ".tscn"),
                      LIGHTS.format(path=there + name + suffix, params=params, seconds=seconds, name=name + suffix, shader=shader, material=material, clip=clip,
                                    node=node, value=value, loop=int(node == "lights")))
                lines.append(f'{key} = "{there}{name}{suffix}.tscn"')
        art.clip(node, role, *lines, *more)
    for lamp, (role, seconds, (x, y, z), reach, (r, g, b), keys, width) in getattr(asset, "LAMPS_ON", {}).items():
        most = max(v for _, v in keys)
        write(os.path.join(models, f"{name}_{lamp}.tscn"), LAMP.format(
            name=f"{name}_{lamp}", seconds=seconds, x=x, y=0.0 - y, z=z, reach=reach, r=r, g=g, b=b, ones=", ".join("1" for _ in keys),
            times=", ".join(f"{at:g}" for at, _ in keys), values=", ".join(str(float(v)) for _, v in keys), clear=", ".join(str(1.0 - v / most) for _, v in keys), width=width))
        art.clip(lamp, role, f'model_path = "{there}{name}_{lamp}.tscn"', "loop = false", "requires_power = false")
    if hasattr(asset, "buildup"):
        glb = f"{name}_buildup.glb"
        shutil.copy(os.path.join(body, glb), models)
        links = []
        for owner, variant, *_ in getattr(asset, "SOURCES", [(name, "")]):
            other = importlib.import_module(owner)
            model = f"{owner}_{variant}" if variant else owner
            at = f"res://games/ts/assets/models/{other.FOLDER}/{model}"
            glow = os.path.exists(os.path.join(GAME, "assets", "models", other.FOLDER, f"{model}_emission.webp"))
            write(os.path.join(GAME, "assets", "models", other.FOLDER, f"{model}_material.tres"), MATERIAL.format(
                path=at, name=model, steps=4 + glow, glow_file=GLOW_FILE.format(path=at) if glow else "", glow=GLOW if glow else ""))
            links.append(LINK.format(name=f"{name}_buildup" if model == name else model, path=f"{at}_material.tres"))
        links = '_subresources={\n"materials": {\n' + ",\n".join(links) + "\n}\n}"
        settings = os.path.join(models, glb + ".import")
        if os.path.exists(settings):
            old = open(settings).read()
            new = re.sub(r"_subresources=.*?(?=\ngltf/|\Z)", lambda _: links, old, count=1, flags=re.S)
            if new != old:
                write(settings, new)
        else:
            write(settings, BUILDUP.format(links=links))
        if not hasattr(asset, "SOURCES"):
            art.clip("buildup", "BUILDUP", f'model_path = "{there}{glb}"', "loop = false")
        else:
            for clip in asset.buildup():
                if clip.upper() in role_names():
                    art.clip(clip, clip.upper(), f'model_path = "{there}{glb}"', f'clip_name = "{clip}"', "loop = false")
                else:
                    print("clip left out until AnimClipData.gd has the role:", clip)
    if hasattr(asset, "CONNECTS"):
        art.lines.append("connects_to = PackedStringArray(" + ", ".join(f'"{x}"' for x in asset.CONNECTS) + ")")
    limits = getattr(asset, "PITCH_LIMITS", {})
    for name_, variant, at, barrel, *free in getattr(asset, "SOCKETS", ()):
        pitch = (asset.TILTS[variant][0], *limits[variant]) if variant in limits else None
        rest_yaw = getattr(asset, "REST_YAW", {}).get(name_, 0)
        art.socket(name_, where.get(variant), at, barrel, *free, pitch=pitch, rest_yaw=rest_yaw)
    team = any(has_team_area(os.path.join(work, name, v or "body", "base.png")) for v in where)
    for path in (asset.ART,) if isinstance(asset.ART, str) else asset.ART:
        art.save(os.path.join(GAME, "art", path), where[""], where.get("damaged"), team)
    print("installed", name, "in", asset.FOLDER)


if __name__ == "__main__":
    main()
