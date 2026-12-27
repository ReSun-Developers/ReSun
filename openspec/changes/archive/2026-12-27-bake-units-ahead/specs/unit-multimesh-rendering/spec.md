## MODIFIED Requirements

### Requirement: Model baking with merged surfaces
The system SHALL bake each unit or socket model's GLB subnodes into a single `ArrayMesh` at the latest when it is first used, transforming subnode vertex positions, normals and tangents by the subnode's transform relative to the model root. Triangle surfaces that share a material and a vertex format SHALL become one surface, without losing vertices or any vertex channel. Surfaces that differ in material or vertex format, and skinned surfaces that differ in skin or skeleton, SHALL stay separate. In a model baked with body clips, all bone indices SHALL refer to one palette, so surfaces of different skins, and rigid ones, merge there too. Baked results SHALL be cached per model path and set of body clips.

#### Scenario: Shared material merges
- **WHEN** a model with several subnodes that use one material and the same vertex format is baked
- **THEN** the resulting `ArrayMesh` has one surface with all source vertices, normals, UVs and triangles

#### Scenario: Different materials stay separate
- **WHEN** a model whose surfaces use several materials and one vertex format is baked
- **THEN** the result has one surface per material, and each surface has its source material, or the shared team-colour material made from it

#### Scenario: Skinned and rigid surfaces stay separate
- **WHEN** a model baked without body clips has a surface with bone indices and weights and another without, both with the same material
- **THEN** they are separate surfaces, and the skinned one keeps its bone indices and weights

#### Scenario: Different skins stay separate
- **WHEN** two skinned surfaces of a model baked without body clips use the same material but another skin or skeleton
- **THEN** they are separate surfaces, because their bone indices refer to different bones

#### Scenario: Mirrored or stretched subnode
- **WHEN** a subnode has a mirroring or non-uniform scale
- **THEN** its baked triangles still face outward and its normals are perpendicular to the baked faces

#### Scenario: Bake cache reuse
- **WHEN** a second unit with the same body or socket model is registered
- **THEN** no re-bake occurs and the cached mesh is reused

## ADDED Requirements

### Requirement: Unit models are baked ahead of time
When `BatchLoader` has loaded a model that a unit of the active game shows as its body or socket, the system SHALL bake it before the first unit of that type appears, with the unit's body clips. Transforming, clip sampling, LOD generation and merging SHALL run on a worker thread. The steps that need the main thread SHALL run for at most one model per frame. A bake made ahead SHALL have the same content as one made at first use.

#### Scenario: First unit of a preloaded type
- **WHEN** a unit's model was loaded for the sidebar and its first unit appears later
- **THEN** the baked model is already in the cache and the unit uses it

#### Scenario: Several types at once
- **WHEN** several unit types unlock together and their models are loaded
- **THEN** their bakes are completed in separate frames

#### Scenario: Unit before its turn
- **WHEN** a unit appears while its model waits for its bake, or while the worker thread is baking it
- **THEN** the model is baked at once, the unit is drawn in the same frame, and the bake made ahead does not replace the mesh in use

#### Scenario: Model of a structure
- **WHEN** a loaded model belongs only to structures
- **THEN** it is not baked
