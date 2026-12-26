# Tasks

## 1. Tests that fail on main

- [x] 1.1 LODs, merging, winding, normals, tangents, bones, custom channels and the LOD limit in `test_model_baker.gd`
- [x] 1.2 One bake for several units with the same socket model in `test_unit_mesh_renderer.gd`

## 2. Implementation

- [x] 2.1 Rework `ModelBaker` (collect, generate LODs, group, append)
- [x] 2.2 Use `ModelBaker.bake_model` for sockets in `ArtComponent`

## 3. Verification

- [x] 3.1 Windowed before/after measurement of triangles, surfaces, draw calls and GPU time
- [x] 3.2 Shadow LOD check with and without the limit
- [x] 3.3 LOD generation in a release export
- [x] 3.4 Full test suite, gdlint, gdformat, tab check
