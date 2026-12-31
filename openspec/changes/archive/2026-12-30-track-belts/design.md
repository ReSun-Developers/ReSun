# Design: state of moving parts

## What has to reach the shader

Per unit: the way of the left belts, the way of the right belts (#743), the load level (#742). Per vertex: whether it belongs to such a part, and how it moves. The clip for harvesting (#739) needs nothing per unit: its number goes into the clip index that is there already, which is an integer plus a phase in one float. It needs a fifth row in `pose_clips` and a place for its turns, and the fourth components of the first two texels per bone in the turn row are free.

## Per unit: the instance colour of the MultiMesh

A MultiMesh has a second set of four floats per instance, the instance colour. In Forward+ and Mobile each is stored in 32 bits, and the shader reads it as `COLOR`. `use_colors` is set only for buckets of models with moving parts, so all others keep their 64 bytes per instance; these get 80.

| Value | Use |
|---|---|
| x, y | way of the left and right belts, as a share of one repeat |
| z | load level (#742) |
| w | free |

The engine multiplies the instance colour with the vertex colour. The authoring contract has no vertex colours, and the shader does not use them.

Not chosen:

- **Packing into the custom data.** 24 bits of the first float are the owner colour, the clip start and the two rows need their precision, and a unit without clips would need another layout than one with clips.
- **A second data texture**, one row per instance. Each change uploads the whole texture, and slot compaction, region migration, fog ghosts and exit clips would have to keep a second store in step. The instance colour takes the same path as the transform.
- **A body clip posed by the load**, like `FILL` on structures. It would have to play at the same time as `move`, so it needs a second pose lookup per vertex, and the number that poses it has to reach the shader anyway.

## Per vertex: the channel CUSTOM0

`ModelBaker` writes four floats per vertex, for marked models only: the way of the UV for one repeat (x, y), room for the load (z), and the side of the belt (w). So belts keep the material of the model and merge with the hull into one draw call. The engine passes 0 for a mesh without the channel, so units with clips need no other shader. Units without clips get a variant of their own. `TeamColor.gdshader` itself stays as it is, because structures use it.

## The mark: a name

Object and bone names are the only thing that Blender's glTF export keeps without further settings; custom properties need an exporter option. The wall pieces use the same form (`arm__aaaa`). Models that are one skinned mesh name the bone.

The name says only what cannot be measured: the length of the repeat. `BeltRuns` finds the direction of each face from the shape of the belt, and the bake measures in the UVs how far one repeat is. Sides are told apart by x.

## Way of the belts

Per physics tick, from the transform of the unit before and after: the way ahead plus the turn times the distance of the belt from the middle. So speed, terrain, pushes and reversing need no code, and `MovementController` is not involved. Way to the side and a change of height count nothing, nor does a flight below a Carryall. A unit that stands costs one comparison.
