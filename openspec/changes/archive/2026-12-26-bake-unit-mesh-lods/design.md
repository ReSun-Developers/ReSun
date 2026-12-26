# Design

## Context

Engine facts, checked in the Redot 26.2 source (commit `4f5b14aba`) and with measurements in a window:

- `RenderForwardClustered::_fill_render_list` sets the LOD distance to 1.0 for an orthographic camera. The LOD then depends only on camera size, viewport width and LOD error: a LOD is used when `error <= size * aspect / viewport_width` (at the default threshold of 1 pixel). The docs' "closest point of the AABB" rule applies to perspective cameras only, so the 32-unit bucket `custom_aabb` does not affect the colour pass. All instances of a bucket share one LOD, which is right here because they all have the same scale on screen.
- `_render_shadow_append` builds its own scene data and does not copy `cam_orthogonal`. The directional shadow pass therefore uses the distance from the camera to the bucket AABB. The game camera sits 300 units away, so shadows take the coarsest LOD at every zoom level.
- The `PRIMITIVES_IN_FRAME` counter does not multiply by the instance count when a MultiMesh surface has LODs, but does when it has none. Triangle numbers must be read with one instance.
- The scale of single MultiMesh instances is ignored for LOD selection. Unit models have an identity root (`nodes/apply_root_scale`), so mesh units are world units.

## Decisions

### D1: Generate LODs at bake time

`ImporterMesh` is a normal runtime class, and the meshoptimizer module is part of release templates (`modules/meshoptimizer/config.py`). A Linux release export of a small test project gave the same LODs as the editor binary.

Rejected: carrying over the imported LODs. `RenderingServer.mesh_get_surface` does return them, as raw 16 or 32-bit index bytes, but this reads GPU buffers back, needs manual decoding and error rescaling, and gives nothing for meshes imported without LODs. It is the same generator with the same settings, so the result is not better.

### D2: Generate per source surface, then combine

LODs are generated before merging. For each error level of any part, the merged LOD uses every part's coarsest level within that error. This is what the engine would choose if the parts were separate surfaces.

Rejected: decimating the merged surface as a whole. The generator roughly doubles the triangle count between levels, so an 824-triangle infantry model got no LOD below size 37 at 720p. Combined levels give 592 triangles at size 20.

Levels that save less than 10% are skipped. That also keeps the count well below the engine's 8-bit LOD index.

### D3: Limit the coarsest LOD to 0.07 units

0.07 is one pixel at camera size 50 on 1280x720 (50 * 16 / 9 / 1280). The colour pass never asks for more. Without the limit the shadow pass drew 216 of 2,240 triangles for the test tank and 120 of 824 for the infantry model, at every zoom. With it, shadows use the same mesh the colour pass uses at size 50.

Rejected: `lod_bias` on the bucket. It would also turn off LODs in the colour pass. A minimum triangle ratio says nothing about how far the silhouette moves.

If #486 raises the pixel threshold, this limit must grow with it, or colour LODs stop at the current level.

### D4: Merge key

Material (by identity), present vertex channels, custom channel formats, the 8-weight flag. A skinned surface therefore never merges with a rigid one, and bones and weights pass through. Only triangle lists merge; other primitives keep their own surface. Materials that are equal but separate resources do not merge, which is why the current buggy stays at 10 surfaces.

Vertex order is the source surfaces in depth-first scene order, each in its own order. LODs only add index buffers.

### D5: Transform rules

Normals use the cofactor matrix (inverse transpose up to length, no division, safe for zero scale). When the determinant is negative, the index list is reversed to restore the winding and the tangent sign flips.

## Risks / Trade-offs

- [Baking is slower] About 3 ms more per model, once. 30 unit types add about 0.1 s in total.
- [LOD changes are visible as a pop on zoom] The error is at most one pixel at the moment of the change.
- [Surfaces with different skins but the same material merge] Bone indices then refer to different skins. No skinned unit exists yet; #542 must decide how to handle it.
