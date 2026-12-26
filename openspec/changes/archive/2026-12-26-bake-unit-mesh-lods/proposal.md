# Proposal

## Why

`ModelBaker` rebuilds unit meshes without LODs, so every unit draws at full detail at every zoom level (#540). Source meshes that share a material stay separate surfaces, and each surface is a draw call per bucket, in the colour pass and again in the shadow pass. `ArtComponent._collect_sockets` also bakes the turret model again for every unit that registers.

## What Changes

- Baked meshes get LODs, generated at bake time with the engine's own generator (`ImporterMesh.generate_lods`).
- The LOD chain stops at one pixel of error at the widest zoom, because the shadow pass always uses the coarsest LOD.
- Source surfaces with the same material and vertex format become one surface.
- Socket models are baked through the per-path cache.
- Mirrored and non-uniformly scaled subnodes keep correct winding, normals and tangents. Until now a mirrored part rendered inside out.
- Surfaces with float custom channels (a third UV set in a glTF) are baked. Until now they were dropped with an engine error.

## Capabilities

### Modified Capabilities

- `unit-multimesh-rendering`: "Model baking" is replaced by "Model baking with merged surfaces", which merges by material and covers sockets, mirroring and skinning channels. The new requirement "Baked mesh LODs" covers LODs.

## Impact

- `scripts/core/ModelBaker.gd`, one call in `scripts/components/ArtComponent.gd`, tests.
- Baking one model takes about 1.5 to 4 ms instead of 0.3 to 0.6 ms, once per model path.
- Out of scope (#486): the project-wide LOD pixel threshold, visibility ranges, cloud shadows, FX lights, occlusion.
