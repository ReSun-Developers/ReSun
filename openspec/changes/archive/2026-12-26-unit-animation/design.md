# Design

## Context

Target scale is thousands of units (#486). Units are MultiMesh instances in region buckets, with team colour in custom data (#539) and merged surfaces with LODs (#540). Gameplay removes a dead unit at once, and that must not change.

## Decisions

### D1: Bone poses in a texture, sampled in the vertex shader

Every skin bind and every rigid mesh node is one bone of a per-model palette. The texture has one row per sampled pose and three texels per bone (the rows of a 3x4 matrix, `RGBAH`). Linear filtering blends two rows in one fetch. Skinned infantry, node-animated walkers and rotors all take this path.

Bone indices and weights are ordinary vertex attributes. They pass through surface merging and LODs, and they work in a MultiMesh without a `Skeleton3D`. Because all indices point into the same palette, surfaces of different skins can merge once posed.

Rejected:
- Vertex animation texture: equal GPU cost in the prototype, but 20 to 64 times the memory, before the tangents that normal maps need. It also ties data to the vertex order.
- One MultiMesh per rigid part: several instances and transform writes per unit per frame, and no skinning.
- `Skeleton3D` per unit: MultiMesh supports no per-instance skeleton, so every unit would be a draw call and an `AnimationPlayer`.

A pose matrix is `pose(t) * bake_transform^-1`, so the baked vertices are the same as for a static unit and row 0 is the rest pose.

### D2: Sample rate per clip

Rows are sampled at 30 Hz, doubling up to 240 Hz until no bone turns more than 0.35 rad between rows. Interpolating matrices linearly shrinks a part by `1 - cos(turn / 2)`, 1.5% at that limit. Walk cycles stay at 30 Hz; a rotor at 5 turns per second gets 120 Hz.

### D3: Playback state is three floats

`y` is the start tick, `z` the clip index plus a phase fraction, `w` the row to blend from. The shader derives the pose from these and one global uniform with the current time, so a playing clip costs no script time. Custom data is written only when the clip changes. Freezing sets the start to a tick that is never reached and `w` to the row shown.

The time is the renderer's own tick count, not `MatchClock.frame`: the frame count restarts with a match, and units that exist by then would jump. It advances with the logic clock, so pausing pauses animation.

The global uniform is written once per frame, and only after an animated unit has registered.

### D4: From gameplay to clip

| Clip | Starts on | Ends |
|---|---|---|
| idle | registration, stopping | next clip |
| move | `MovementController.motion_changed(true)` | next clip |
| fire | `CombatComponent.weapon_fired`, while standing | plays once, then idle or move |
| die | `HealthComponent.health_zero` | plays once, corpse |

`motion_changed` is new. `movement_started` skips moves the controller issues itself, and nothing reported every way of stopping.

A moving unit ignores fire: a full-body clip would freeze its legs. Upper-body layering needs a second clip per instance and no free custom data is left.

The phase is a hash of the instance id. It uses no random generator, so simulation results do not depend on it. Nothing in the simulation reads animation state.

### D5: Corpses are renderer records

When a unit that plays `die` unregisters, its slot stays as a tombstone-like record for the clip's length plus 90 ticks. The entity is already gone. At most 128 corpses exist, and one is dropped if a living unit needs its slot. Units that die unseen, in the air, or without a `die` clip leave none.

### D6: LODs with bent joints

`ImporterMesh.generate_lods` works on the bind pose, where a straight limb needs no vertices at its joint, and it welds vertices at the same place without comparing bones. Measured on a tube bent by 90 degrees, with levels the generator reports as at most 0.0004 units off:

| | without stress pose | limit |
|---|---|---|
| two rigid halves | 0.145 to 0.707 off | 0.07 |
| smooth joint | 0.425 to 0.707 off | 0.07 |

The generator takes one transform per bone, meant for a skin's pose. `PoseBaker.stress_pose()` builds one in which every joint has its largest bend from any clip, by walking a tree over the bones that touch. Errors then hold for bent models, and the existing 0.07 limit applies.

Rejected: comparing every LOD with every sampled pose, which is slow in script; keeping only full detail for animated models.

### D7: One shader body

`TeamColor.gdshaderinc` holds the material. `TeamColor.gdshader` includes it as is, and `AnimatedTeamColor.gdshader` defines `POSE_ANIMATION` first. Static units therefore run the same shader as before. Animated units need this shader even without a team mask, so their materials are always converted.

## Measurements

RTX 3090 at 1.8 GHz, 1920x1080 window, vsync and MSAA off, orthographic size 50, one 4096 shadow split. `UnitMeshRenderer` with prototype models, viewport GPU timer, median of 400 frames, middle of three interleaved runs. A quarter of the units walks, a quarter fires, a quarter lies dead.

| Units | static | animated |
|---|---|---|
| 1,000 infantry (868 triangles) | 0.498 ms | 0.507 ms |
| 2,000 infantry | 0.656 ms | 0.696 ms |
| 1,000 walkers (1,696 triangles) | 0.729 ms | 0.836 ms |
| 2,000 walkers | 0.966 ms | 1.139 ms |

Largest distance between a vertex read back from the GPU and the engine's own playback, 16 random times per clip: infantry 3.4 mm, walker 2.5 mm, tip of a 2 m rotor blade at 5 turns per second 17 mm.

Pose textures: infantry 49 KB, walker 35 KB. Baking takes 13 to 33 ms per type, against 5 to 9 ms static.

## Risks / Trade-offs

- [Baking stalls a frame] once per animated type, when its model is first used.
- [A turret does not follow an animated hull] The authoring rules ask for a still mount, or a gun modelled into the body.
- [A clip change during a blend drops the unfinished blend] A small pop, at most four ticks long.
- [Feet slide] Step length is not matched to terrain or veterancy speed.
- [Node-tree fallback, placement preview and asset browser show the rest pose].
- [Compatibility renderer] It stores custom data as 16-bit floats, so animation, like team colour, needs Forward+ or Mobile.
- [GTX 1060] Not measured.

## Sources

- NVIDIA, GPU Gems 3, chapter 2, "Animated Crowd Rendering": https://developer.nvidia.com/gpugems/gpugems3/part-i-geometry/chapter-2-animated-crowd-rendering
- Redot docs, MultiMesh and custom data: https://github.com/redot-engine/redot-docs/blob/master/tutorials/performance/using_multimesh.rst
- Redot docs, mesh LOD: https://docs.redotengine.org/en/26.2/Tutorials/3d/mesh_lod
- Redot source, bone attribute and custom data formats: https://raw.githubusercontent.com/redot-engine/redot-engine/master/servers/rendering/renderer_rd/storage_rd/mesh_storage.cpp
- Redot 26.2 source, `ImporterMesh::generate_lods`: https://raw.githubusercontent.com/Redot-Engine/redot-engine/redot-26.2-stable/scene/resources/3d/importer_mesh.cpp
