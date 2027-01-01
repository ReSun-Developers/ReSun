# Model authoring contract

Use the [Blender guide](../tools/blender/GUIDE.md) for the authoring workflow,
[Modelling](../tools/blender/MODELLING.md) for geometry decisions and
[Texturing](../tools/blender/TEXTURING.md) for surface treatment and master maps.
Apply the sections below for the features present on the asset.

What a unit or structure GLB must look like for the engine to render it, tint it with the owner's
colour, and instance it. Checked with Blender 5.2.1 and Redot 26.2.

## Geometry

| Rule | Value |
|---|---|
| Scale | 1 Blender metre = 1 world unit. One map cell is 2.0 × 2.0 units, so a 3×2 structure fills 6 × 4 m. |
| Up | Blender +Z (keep the exporter's **+Y Up** on). |
| Front | Blender **+Y**. Export turns it into -Z, the engine's forward. A model facing Blender's Front view (-Y) drives backwards. |
| Pivot | World origin at ground centre: centre of the footprint, Z = 0 where it touches the ground. |
| Transforms | Apply rotation and scale before export. |
| Meshes | One mesh object, one material slot. Parts that must be separate objects (moving parts of a unit, for example) share that one material. |
| UVs | One UV map. No mapping nodes, no vertex colours. |

Unit parts become one draw call only if they share one material resource and have the same vertex data (UV
maps, tangents, skin). Every other material is another draw call for each unit type and map region. In a
structure each mesh object is drawn separately.

LODs of a unit are generated from its mesh when the model is first used in a match, not at import. That
takes about 2 ms per 1,000 triangles (4.5 ms for a 2,240-triangle test tank), and a LOD may differ from the
full mesh by at most one pixel at the widest zoom. So LODs do not rescue a mesh that is too dense: keep a
unit near the recommended triangle count for its class, and do not author LODs yourself.

### Triangle counts

These are recommendations, not limits. A model may go over when the shape needs it.

| Class | Recommended, up to | Time to optimize, from |
|---|---|---|
| Infantry | 1,000 | 2,000 |
| Vehicle or aircraft, turret included | 2,500 | 5,000 |
| Small structure or defence, turret included | 4,000 | 8,000 |
| Large structure | 8,000 | 16,000 |

The last column is twice the recommendation. It is a reminder to optimize the model, not a cap: nothing
rejects a model above it. Count the triangles of the exported GLB. A damaged body counts on its own.

A damaged structure body (`ArtData.damaged_model_path`) is a complete second GLB. All rules here apply to
it too, team mask included.

A turret that yaws is its own GLB:

- Its origin is the yaw axis at the turret ring, and its barrel points to Blender +Y.
- Set the GLB path in `SocketData.model_path`, and the mounting point on the body in `SocketData.pivot`.
- The pivot is in engine axes: Blender `(x, y, z)` becomes `(x, z, -y)`.
- On a structure the same turret also stands on the damaged body, so keep the mounting point there.
  Emission and lights in the turret follow the power of the structure like those of the body.

### Tilting barrels

The barrel of a turret can tilt up and down to its target. The turret stays one GLB with one material, on structures
and on units alike.

In the model:

- Everything that tilts is an object of its own, and its name starts with `barrel__`: use `barrel__pitch`. All other
  objects only turn. What is parented to a marked object tilts with it. There may be several (`barrel__pitch.001`);
  they all tilt together. It must be an object, not a bone of a skinned mesh.
- Model the barrel level, pointing to Blender +Y, also when it should rest at an angle.
- Put the origin of the marked object on the joint. The axis runs through it along Blender X.
- Both parts are rigid. So close the joint for the whole range, for example with a round mantlet, and look at the
  model at both limits.
- A model without a marked object tilts as a whole. So does the placeholder box.

In the `SocketData`, in engine axes like the pivot:

| Field | Value |
|---|---|
| `pitch_free` | `true`. Without it the marks mean nothing and the turret is one piece. |
| `pitch_pivot` | The joint, measured from the socket's `pivot`: the origin of the marked object. A test compares the two. |
| `min_pitch`, `max_pitch` | Limits in degrees between -90 and 90. 0 is level, up is positive. |
| `rest_pitch` | Pitch without a target, within the limits. |

`barrel_length` and `muzzle_offset` are those of the level barrel, see below. The engine tilts the muzzle about the joint
and aims the line of the barrel, also when it passes above or below the joint. The barrel moves at the
`rotation_speed` of the entity. Targets outside the limits are still fired at, from the limit.

The Nod Laser Turret as an example. Its socket is 1.24 m above the ground, the joint at 0.93 m, and the barrel ends
1.42 m in front of the axis:

```
pivot = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1.24, 0)
barrel_length = 1.42
pitch_free = true
pitch_pivot = Vector3(0, -0.31, 0)
min_pitch = -15.0
max_pitch = 50.0
```

### Muzzles

Shots, muzzle flashes and beams start at the muzzle, a point in the art data. The model needs no node for it: the
game logic uses the point, and it must not depend on whether a model is loaded. Measure the middle of the
barrel's end in the model and give it in engine axes, Blender `(x, y, z)` becoming `(x, z, -y)`.

| Weapon | Fields |
|---|---|
| on a socket | `SocketData.barrel_length` is the distance from the pivot to the end of the barrel, straight ahead. `muzzle_offset` is how far the barrel is to the right (x) and above (y) the pivot. |
| in the body | `ArtData.primary_fire_offset` for the first weapon, `secondary_fire_offset` for the others, from the unit's origin to the end of the barrel. Leave `primary_barrel_length` at 0. |

- A weapon with `WeaponData.burst` above 1 fires every second shot from the other side (-x). So give one barrel of a
  pair, with x not 0, and place the pair symmetrically.
- Two weapons on one turret with different muzzles need two sockets with the same pivot and one
  `EntityData.weapon_mount_groups` entry each. The socket without a model still turns.
- Until a model is measured, the values are those of the original `ART.INI`: `PrimaryFireFLH=F,L,H` becomes
  `Vector3(-L, H, -F) / 128`.

A building upgrade (tower weapon, power turbine or Upgrade Center module) is its own GLB with its own art data:

- Its origin is put at the slot of the host: `power_up1_loc` to `power_up3_loc` in the host's art, in
  engine axes and world units from the centre of the host's footprint. The first upgrade gets the first
  slot.
- A weapon's art has its turret as a socket. The pivot is relative to the origin of the upgrade.
- For the damaged version, set `damaged_model_path` on the upgrade's **ArtData**. Both models use the same
  mounting point. The damaged version appears at half health or below, even if the host has only one model.
- An `IDLE` clip without a clip-level `model_path` loops the animation inside the visible GLB. Use the same
  animation name in both models. It pauses when the host loses power and resumes when power returns.
- Upgrade Center modules use a single `idle` animation and have no buildup. The Drop Pod Node shares
  the GDI art directory, but its entity belongs to the Firestorm layer under `games/fs/entities/`.

## Unit animation

A unit's body can be animated with a skeleton, by animating objects, or both. The engine samples the
animations when the model is first used and plays them on the GPU, so thousands of units can move. This
section is for units only; structure clips are separate GLBs.

| Clip | Plays | Notes |
|---|---|---|
| `idle` | looping, while the unit stands | |
| `move` | looping, while it moves or turns | Units with the `Mech` locomotor also play it when only the body turns to aim. For all others that is `idle`. |
| `fire` | once per shot | Only while standing. Keep it shorter than the weapon's reload time. |
| `taking_off` | sampled by height above the surface | Aircraft only. The first pose matches parked `idle` and the last matches cruising `move`. Descent retraces the same poses. |
| `die` | once | Must end on the ground. The body then lies there for 3 seconds. Aircraft that die in the air do not play it. |

All clips are optional. Without `move` the unit keeps idling, and without `die` it disappears at once.

In Blender:

- Make one NLA track per clip and name the **track** `idle`, `move`, `fire`, `taking_off` or `die`. If several objects
  move, give each of them a track with the same name; the exporter joins them into one clip.
- In the exporter choose **Animation → Animation mode → NLA Tracks**.
- Under **Animation → Rest & Ranges** tick **Set All glTF Animation Starting at 0**. Without it the frames
  before a strip become part of the clip: one still frame per loop for a strip that starts at frame 1, many
  more if the strips follow each other.
- A looping clip ends on the pose it starts with. The last key is part of the loop, so do not leave it out.
- A turning part (wheel, rotor, drill, barrel) must complete whole turns in a loop or shot, with linear
  interpolation, and turn less than 180 degrees per frame. Give it one bone or object of its own, with the
  origin on the axle.
- The engine recognises such a part and keeps its size and angle when the clip changes. A wheel that turns
  only in `move` stops where it is, so do not count on its angle in `idle`. Only the turning counts, not the
  angle at which a clip starts. A part that turns in several clips needs its keys in each of them.
- Do not animate track belts, name them: see [Track belts](#track-belts). Links that are animated one by one are
  no turning parts, because they turn at the ends of the belt only. They go back to their `idle` pose.
- A part that a clip hides by scaling it to 0, such as a muzzle flash, needs its normal size in the scene when
  you export. The engine takes its shape from there.
- At most 4 bones per vertex; the engine keeps the 4 strongest. For machines, give each part one bone, or
  make it its own object.
- Only position, rotation and scale are read. Shape keys and material animation are ignored.
- Keep the hull still where a turret is mounted. The turret does not follow the hull's animation. Or model
  the gun into the body.
- Walk in place. The engine moves the unit; it does not adapt the length of a step to its speed.

In the unit's `ArtData`, add an `AnimClipData` for each body clip. Choose `IDLE`, `MOVE`, `FIRE`,
`TAKING_OFF` or `DIE` as appropriate and leave `model_path` empty. Set `clip_name` when the animation
name differs from its role. Use `speed_scale` for timed clips. On `TAKING_OFF`, height determines the pose
and `speed_scale` has no effect. Test a short climb followed by descent before cruise altitude. The moving
parts should reverse from their current angle without a jump.

Animated units always use the team-colour shader, also without a mask, so their material must be opaque and
follow the rules below. Each clip change blends over about 0.13 seconds.

### Track belts

The engine moves the texture along a belt as far as the unit really drives, on each side for itself. The belt is part of
the model like any other: same mesh or an object of its own, same material, no clip needed.

- **Name:** the object or the bone of the belt is called `belt__` and the length of one repeat of its texture in whole
  millimetres: `belt__150` repeats every 0.15 m. All belts of a model have the same repeat. What Blender adds to the
  second one (`belt__150.001`) does not matter. An object without a mark that is parented to a marked bone is a belt too.
  One object or bone may hold both sides: left is x < 0, right is x > 0.
- **Only the belt** may be in it: a band round the wheels, open at the sides. Wheels, pods, mudguards and plates that
  close its sides belong to other parts.
- **One connected band per belt.** Its edges may have a thickness. Links or lugs that are boxes of their own do not work,
  because the engine takes each one for a small belt and its sides run the wrong way.
- **UVs:** unfold the belt with one texel density, best as one straight strip. It may lie in any direction. Nothing else
  has to be set, because the engine finds out in which direction the belt runs.
- **Texture:** after one repeat it must look the same again, in colour, normals and all other channels. So paint no mud,
  light or wear into it that differs from repeat to repeat, or it jumps back with every repeat. The length of
  the belt should be a whole number of repeats.
- **Ends of the strip:** the texture slides by up to one repeat. Where the strip is cut, let its pattern go on for one
  repeat beyond the end, on both ends, and put the cut where nobody sees it, under the vehicle.
- **Length of the repeat:** at least 0.04 m per point of `EntityData.speed`, for example 0.28 m at speed 7. In one frame
  at 60 frames a second a new unit drives 0.01 m per point, a veteran of the highest rank 0.016 m, and a little more
  downhill or on the outside of a curve. From half a repeat per frame on, the belt seems to flicker or to run backward,
  like the wheels of a coach in a film. If the links are shorter than that, make some of them look different, such as
  every fourth one, and count the whole group as one repeat.
- Only the picture moves, not the shape. Keep lugs that stand out of the band low, or paint them.

### Load of a harvester

The tiberium behind the windows of a harvester can show how full it is: the engine lets it sink as the hold gets empty.

- **Name:** the object or the bone of the crystals is called `load__` and the way from full to empty in whole
  millimetres: `load__150` sinks by 0.15 m. What Blender adds (`load__150.001`) does not matter. Whatever is parented to
  a marked object or bone belongs to that load and needs no mark; a second mark there has no effect. Several parts
  side by side may have the mark, each with its own way.
- **Model it full.** The way goes straight down in the model, whatever way the bone points. At its end, with an empty
  hold, the crystals must be out of sight: below the sill of the windows and inside the hull, not under the vehicle.
- Behind the crystals the container needs a back wall and a floor, because an empty one shows them.
- Only the crystals may be in the part. Window frames belong to the body. Leave the windows open: a glass pane
  would hide the crystals, because every material of a model with a load is drawn opaque.
- Crystals of about 0.1 m and more are easy to tell at normal zoom. So is a way of a tenth of the vehicle's height.
- They keep the colour that they are painted in. It does not follow the kind of tiberium.
- The container in a [refinery's clip](#refineries) needs the same part with the same way.

## Buildup and sell clips

Both are optional entries in **Animations** of the structure's `ArtData`. While one plays, it replaces the
whole structure, so its model needs every part.

| Role | Shows | Plays |
| --- | --- | --- |
| `BUILDUP` | packed to complete | Forward when placed or deployed, backward when undeployed. Also backward when sold, without a `SELL` clip. |
| `SELL` | complete to gone | Forward when sold. An undeploy never uses it. |

- Match the last frame of `BUILDUP` and the first frame of `SELL` to the **assembled** building,
  including visible socket models and the initial pose of separate moving parts. Keep the same pivots,
  scale, materials and team areas. An animated dish must line up with the start of its active loop.
- Compare consecutive frames either side of the swap in Redot. Scrub the entire clip in both directions
  with backface culling on. Check the first exposed base, the undersides of moving pieces and the roof
  over an open door. Keep surfaces that become visible during the transition.
- The [Nod SAM](../tools/blender/assets/nod_sam.py) includes the
  launcher in the buildup through `SOURCES` so it rises into its resting position before the swap.
- The sale lasts as long as its clip, divided by `speed_scale`. The refund is paid at the end.
- One GLB can hold both animations. Point `model_path` of both entries at it and set `clip_name` to the
  name of each animation. An empty `clip_name` plays the first animation of the file, which may be the
  wrong one.
- Damaged models are not used for these roles.

## Buildup shading

In the structure's `ArtData`, select the `BUILDUP` or `SELL` entry in **Animations**. Assign **New BuildupShading**
to **Buildup Shading**. Clear the field to turn the effect off for this clip. Other roles ignore it.

The default grain stays fixed on the moving parts. Surface detail appears while the structure is grey.
Colour then fades in linearly from halfway through the clip to 90% complete. Undeploying runs the same
effect backwards, and so does selling, with or without a `SELL` clip: the structure starts in full colour
and ends grey. For a `SELL` clip the fractions below count from the end of the clip.

| Setting | Default | Effect |
| --- | --- | --- |
| `noise_strength` | 0.28 | Set to 0 for smooth grey. |
| `grain_size` | 2.0 | Double the value to double the grain width in texture space. |
| `color_start` | 0.5 | Fraction of the clip where colour starts to appear. |
| `color_end` | 0.9 | Fraction where full colour returns. Set both fractions equal for an instant change. |

Use opaque materials following the [material contract](#material). The effect leaves transparent
surfaces, custom shaders and whole-mesh material overrides alone. Each enabled clip instance gets
a separate material per source material and shares the original textures.

## Factory doors

The door of a factory is a GLB of its own with the role `DOOR`. Its rest pose is the closed door, from the
ground up to the edge of the hall's ceiling, because the engine measures it: units that are higher than the
door are cut off at the upper back edge of its bounds while they leave. If the ceiling ends somewhere else,
set `exit_edge` in the factory's `ArtData`: the distance from the origin towards the exit, and the height. The
door should start slowly and be open at the end of the clip, which must not take longer than `exit_delay`.

`damaged_model_path` is the door shown at half health. It is optional: without it the intact door stays. It needs
an animation that opens it, best a copy of the intact one under the same name. The two swap at any moment, also
half open, so both must cover the same opening and stand at the same height at every point of the clip. If the
lengths differ, the engine fits the damaged one to the intact one. Units are cut off as the intact door says, so a
dent must not leave a hole or lift the lower edge.

What one sees behind the open door can be a GLB with the role `UNDER_DOOR`. It appears with the first unit and
plays its clip once with each. `damaged_model_path` works as for the door. In the original the picture under the
door has a damaged version in every war factory, the door itself only in Nod's.

Other structures can have a `DOOR` as well, such as the lids of the missile silo. The same rules apply, except that
nothing is cut off.

## Gates

The barrier of a gate is a GLB of its own, with one clip that starts closed and ends open. The posts are the
body. In the gate's `ArtData`, add one `AnimClipData` to `animations`: `role = GATE`, `model_path`, and
`clip_name` (`"open"`). `damaged_model_path` is the barrier shown at half health; it needs the same clip.
The engine fits the clip to the gate's travel time, so its length does not matter.

## Refineries

A refinery can take the container off a harvester. That takes two GLBs besides the bodies:

- The clamp with the container, one clip. It starts with the clamp parked and the container scaled to almost 0,
  and ends with the container inside. By the second frame the container has its full size and stands exactly
  where the harvester has it. The harvester faces away from the refinery on the dock cell
  (`EntityData.dock_position` and `dock_rotation`). In the refinery's `ArtData`, add one `AnimClipData`:
  `role = PRE_PRODUCTION`, `model_path`, `clip_name` (`"dock"`) and `loop = false`. `damaged_model_path` is the
  model at half health; it needs the same clip.
  If the harvester has a [load](#load-of-a-harvester), the container has the same part under the same name, modelled
  full, as a bone or an object of its own. The damaged model needs it as well. It must sit in the container as it
  sits in the harvester. Do not animate the crystals themselves; the engine lets them sink in the axes of the
  container. It takes from the rest pose which way is down, so the container must stand upright there, as on the
  harvester: the rest pose of the bones, or for objects the frame on which you export.
  The clamp is always visible, parked when nobody unloads. The role `SPECIAL` does not work here.
- The harvester without its container and without a load, as the model of an entity of its own that is not buildable. The
  harvester's `EntityData.unloading_class` names it.

The clip plays at its own speed on the way in, holds its last frame, and plays backward. The unloading does not
wait: with a small load the clip turns back before its end. Without one of the two models, the harvester keeps
its container and unloads as before.

## Silos

The contents of a silo are a GLB of their own, with one clip from empty to full. The level is the share of the
clip's length, so the contents must rise evenly over the whole clip. In the silo's `ArtData`, add one
`AnimClipData`: `role = FILL`, `model_path`, `clip_name` (`"fill"`) and `loop = false`. `damaged_model_path` is
optional and needs the same clip. Transparent glass is another GLB with the role `ACTIVE`; it needs no clip.

The structure's `EntityData.storage_capacity` says how much it adds to the owner's storage, and its first category
is the one on display. Any structure with a `FILL` clip works this way, not only a silo.

## Construction yard crane

The crane is a GLB of its own, with one clip for one job: from rest, through the work, back to rest. The first
and the last frame should show the same pose, or the crane jumps at the end. Leave the crane out of the body
and out of its damaged model.

In the yard's `ArtData`, add one `AnimClipData`: `role = PRODUCTION`, `model_path`, `clip_name` (such as
`"produce"`) and `loop = false`. The crane is always visible, at rest on the first frame. It plays the clip once
when its owner places a finished building from the sidebar. `speed_scale` sets the pace. `damaged_model_path`
is the crane shown at half health. It is optional: without it the same crane stands on the damaged body. It needs
the same clip and the same rest pose, because the two swap at any moment, also while the crane works. The `BUILDUP`
clip replaces the whole structure while it plays, so it needs a crane of its own, which ends in the rest pose.

A yard can have several `PRODUCTION` entries, such as a light in the hall next to the crane. They start together,
each with its own length, and the next building only starts them when all are at rest. A light needs no mesh: a
`.tscn` with a `Node3D` as root, an `OmniLight3D` and an `AnimationPlayer` for its `light_energy` will do. Give it
energy 0 in the first and last frame. The engine caps its range at 8 world units. A glow on a mesh next to it must
be invisible in both frames as well, because the scene stays in view at rest.

On other factories a `PRODUCTION` clip is hidden, except while a unit leaves, and on a service depot, except while
it repairs. There `damaged_model_path` matters when the clip covers a part of the body that is broken in the damaged
one: a floor light without it closes the hole in the floor of a damaged depot for as long as it repairs.

## Service depot arm

A part that is always there and has several animations is one GLB with the role `SPECIAL`, such as the hood, drum
and arm of a service depot. Leave it out of the body and out of its damaged model. The depot plays `extend` once,
`work` in a loop and `retract` once. `extend` has to end in the first frame of `work`, and `retract` in the first
frame of `extend`, which is the rest pose.

In the structure's `ArtData`, add one `AnimClipData`: `role = SPECIAL`, `model_path`, `clip_name` (`"extend"`, the
animation of the rest pose) and `loop = false`. `damaged_model_path` is the part shown at half health. It is optional:
without it the same part stands on the damaged body. It needs every animation of the intact one, under the same names
and with the same poses, because the two swap at any moment. If a length differs, the engine fits the damaged one to
the intact one. Without one of the animations it stands still for that long. A structure can have several `SPECIAL`
entries. Each one plays only the animations that it has.

## Charging weapons

The glow of a weapon that charges, such as the crystal of the Obelisk, is a scene of its own: a thin shell just
outside the glowing part of the body, with one clip. It shows only while the weapon charges and vanishes with
the shot. The body holds the look at rest, and the first frame of the clip must match it, so nothing jumps.

In the original's 12 frames (`NAOBEL_B`) every pixel of the crystal gets brighter by one step per frame, within the
owner's colour. The tip and the lit side come first, and the maximum is reached at the very end. There is no white
core and no pause before the shot, and the struts and the collar around the crystal do not light up.

In the structure's `ArtData`, add one `AnimClipData`: `role = CHARGE`, `model_path`, `clip_name` (`"charge"`) and
`loop = false`. `damaged_model_path` works as above. The engine fits the clip to `WeaponData.charge_ticks`, 36 ticks
or 1.2 seconds for the Obelisk.

glTF cannot animate materials. So `model_path` may also name a `.tscn` that wraps the GLB and has an
`AnimationPlayer` for a shader parameter. The GLB inside must have no animation then, because the first
`AnimationPlayer` of the scene is used.

## Material

One opaque Principled BSDF per model, with **Backface Culling** on (Blender exports the material as
double sided otherwise, and the engine draws front faces only).

| Texture | Channels | Blender colour space | Connect to |
|---|---|---|---|
| Base colour | RGB = colour, A = team mask (below) | sRGB | Base Color. Leave the image's Alpha output and the shader's Alpha input unconnected. |
| Normal | OpenGL (+Y) tangent space | Non-Color | Normal Map node → Normal |
| ORM | R = occlusion, G = roughness, B = metallic | Non-Color | Separate Color → G to Roughness, B to Metallic, R to `Occlusion` in a node group named `glTF Material Output` |
| Emission (optional) | RGB | sRGB | Emission Color, with Emission Strength set |

Occlusion is only read from the same image as roughness and metallic.

Use emission for windows, screens and lamps. It is not tinted, and it goes dark when a structure loses
power. Real lights are objects in the structure's GLB. [`model-lights.md`](model-lights.md) covers
lights, lamps that stay on, and the damaged body. A lamp that stays on is a separate object that shares the
model's material.

## Team mask

The mask is the alpha channel of the base colour texture, stored as

    alpha = 1 - 0.5 * mask

| Alpha (8-bit) | Meaning |
|---|---|
| 255 | no team colour (also what a texture without alpha gives) |
| 128 | full team colour |
| below 128 | treated as full team colour, but do not use it |

Alpha must not go near 0. Redot's texture importer replaces the colour of texels with alpha below 20
by a neighbour's colour (`process/fix_alpha_border`, on by default), which bleeds the hull colour
into the team areas.

The engine multiplies: `colour = base * owner colour` where the mask is full. So:

- Paint team areas in a light neutral grey (about 230). White shows the exact owner colour.
- Paint seams, grime and wear as darker values. They stay visible in every owner colour.
- For chipped paint, set the mask to 0 there and paint bare metal.
- Do not fade the mask out over light paint: the paint shows through as white. Darken the paint instead.
- Put a dark seam a few texels wide where a team area ends. Texture filtering otherwise leaves a thin
  light line between light paint and a darker hull.

Packing the mask in Blender's Python, with `rgb` and `mask` as numpy arrays in 0..1:

```python
pixels = numpy.dstack([rgb, 1.0 - 0.5 * mask]).astype(numpy.float32)
image = bpy.data.images.new("tank_base", width, height, alpha=True)
image.alpha_mode = 'CHANNEL_PACKED'
image.pixels.foreach_set(pixels.ravel())   # first row is the bottom of the image
image.filepath_raw = path
image.file_format = 'PNG'
image.save()
```

Load the saved PNG into the material. The exporter then copies the file byte for byte.

## Walls and fences

A wall or fence takes one cell and joins what stands on its four sides. Its GLB contains all pieces for all
shapes, in place, and the engine shows those that fit. `ArtData.connects_to` lists the art ids it joins.

- Each piece is a mesh object whose name ends in `__` and four hex digits, such as `arm__aaaa`. Objects with
  other names always show.
- The digits say for which neighbours the piece shows. Add up the neighbours: north (Blender +Y) 1, east (+X) 2,
  south 4, west 8. That gives a number m from 0 to 15, and bit m of the digits is on if the piece shows.
- So an arm to the north is `aaaa`, to the east `cccc`, to the south `f0f0` and to the west `ff00`. `0001` shows
  without neighbours, `1000` only with south and west, `ffff` always.
- Copies of a piece can share their mesh. All pieces share one material.
- The damaged body needs the same shapes. Its pieces may be different ones.
- A gate is joined at its two ends only and needs no pieces, nor does a tower.

### Laser fence

The fence is off when a post has no power or is not finished, and "off" must be visible. It takes two GLBs for
the section:

- The body is the look when off: rail, bed or emitters, without beams.
- The beams are a GLB of their own. In the section's `ArtData`, add one `AnimClipData` to `animations`:
  `role = ACTIVE`, `model_path`, and `hidden_offline = true`. It may have an animation, but does not need one.
- Both need pieces for a run from north to south (`aaaa` or `f0f0`) and from west to east (`cccc` or `ff00`).
  A section has only these two shapes. Emissive surfaces of the body are dark while the fence is off.

The post is a wall model with one arm per side. An arm shows only where a run starts. Things that glow go in the
body, where they are dark without power, or in an `ACTIVE` clip. A `BUILDUP` clip is optional; the fence stays
off for as long as it plays.

## Export and import

Keep the editable Blender files, source PNGs and working renders outside the game repository.
See [Masters and runtime textures](../tools/blender/TEXTURING.md#masters-and-runtime-textures)
for source sizes and the [integration steps](../tools/blender/GUIDE.md#integration-and-review) for commands.

1. For a generated model, use `make.py` and `install.py`. The installer writes GLBs and linked WebPs
   under `games/ts/assets/models/<folder>/` and updates the art resources. Check all variants, including
   damaged bodies and any separate moving parts. The [GDI Radar repaint](../tools/blender/GUIDE.md#repainting-the-accepted-gdi-radar)
   uses its own texture-only procedure.
2. For a manual export, use **File → Export → glTF 2.0** in Blender with format GLB. Keep PNGs
   as lossless intermediate textures to preserve alpha. Follow the [light settings](model-lights.md)
   when needed. Choose the [glb_webp.py](../tools/blender/glb_webp.py) mode that matches the export.
   - With external PNGs, use `--image input.png output.webp` for each map and then
     `--links input.glb output.glb` to rewrite the model's PNG references. The second command
     only changes links. Keep matching filenames and check that each referenced WebP exists.
   - With embedded PNGs, `glb_webp.py input.glb output.glb` converts them to embedded WebPs.
     For the linked layout used by the roster, use the installer or an export with external images.
3. Run `redot --headless --import` at the project root. For 3D texture imports, verify
   `compress/mode=2`, `mipmaps/generate=true` and, for normals, `compress/normal_map=1`.
   Inspect the base colour for block artefacts and the team mask for bleeding at game zoom.
   [Sidebar icons](../tools/blender/GUIDE.md#sidebar-icons) use separate UI import settings.
4. Verify `ArtData.model_path`, any damage, socket and clip paths, and `is_remappable` for models
   with a team mask. Check two owner colours and the damaged state where applicable.
5. Commit the recipe and changed GLBs, WebPs, associated `.import` files, materials, scenes and art
   or entity resources together. Check that the game can load them without the external Blender directory.

## What the engine does with it

`TeamColor.shared_material()` turns the imported material into one shared `ShaderMaterial` per model.
It does so only for an opaque material whose base colour texture has alpha below 255 somewhere;
anything else renders as imported. The converted material supports only what this contract allows. If the
GLB uses something else (double sided, vertex colours, a UV transform, occlusion outside the ORM texture,
unlit), the log names what is lost.

Units get the owner colour from MultiMesh custom data and everything else from an instance shader uniform.
The per-instance layout is documented in `shaders/entities/TeamColor.gdshaderinc`.

Every node-tree mesh with this material takes 16 of the 65,536 entries in the engine's instance
uniform buffer, hidden or not, so 4,096 such meshes can exist at once: structures (a damaged body counts
separately once it was shown) and their turrets, clips, placeholders,
and units that did not get an instance. Instanced units take none, because their hidden tree stays
untinted; each of their MultiMesh buckets takes one. Meshes beyond the limit log an error, show no team
colour, and may ignore a blackout. This is one more reason for one mesh per model. The limit is the
project setting `rendering/limits/global_shader_variables/buffer_size`.

After an owner change, `ArtComponent.refresh_team_color()` updates the entity. Setting
`StatsComponent.player_id` already triggers it.
