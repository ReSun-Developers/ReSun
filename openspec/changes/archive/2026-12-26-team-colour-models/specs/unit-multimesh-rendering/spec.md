## ADDED Requirements

### Requirement: Per-instance custom data
Every region bucket SHALL carry four floats of custom data per instance. The first SHALL hold the encoded owner colour and the other three SHALL stay free for unit animation state. Body and socket instances of a unit SHALL carry the same owner colour. Custom data SHALL stay with its unit through slot compaction, region migration, fog freezing and tombstones.

#### Scenario: Slot compaction
- **WHEN** a unit is unregistered and the last instance moves into its slot
- **THEN** the moved instance keeps its own colour

#### Scenario: Region migration
- **WHEN** a unit crosses into another region
- **THEN** its body and socket instances have its colour in the new buckets

#### Scenario: Tombstone
- **WHEN** a unit is destroyed in fog and another instance in its bucket is released
- **THEN** the tombstone keeps the destroyed unit's colour

## MODIFIED Requirements

### Requirement: Model baking with merged surfaces
The system SHALL bake each unit or socket model's GLB subnodes into a single `ArrayMesh` at first use, transforming subnode vertex positions, normals and tangents by the subnode's transform relative to the model root. Triangle surfaces that share a material and a vertex format SHALL become one surface, without losing vertices or any vertex channel. Surfaces that differ in material or vertex format, and skinned surfaces that differ in skin or skeleton, SHALL stay separate. Baked results SHALL be cached per model path.

#### Scenario: Shared material merges
- **WHEN** a model with several subnodes that use one material and the same vertex format is baked
- **THEN** the resulting `ArrayMesh` has one surface with all source vertices, normals, UVs and triangles

#### Scenario: Different materials stay separate
- **WHEN** a model whose surfaces use several materials and one vertex format is baked
- **THEN** the result has one surface per material, and each surface has its source material, or the shared team-colour material made from it

#### Scenario: Skinned and rigid surfaces stay separate
- **WHEN** a model has a surface with bone indices and weights and another without, both with the same material
- **THEN** they are separate surfaces, and the skinned one keeps its bone indices and weights

#### Scenario: Different skins stay separate
- **WHEN** two skinned surfaces use the same material but another skin or skeleton
- **THEN** they are separate surfaces, because their bone indices refer to different bones

#### Scenario: Mirrored or stretched subnode
- **WHEN** a subnode has a mirroring or non-uniform scale
- **THEN** its baked triangles still face outward and its normals are perpendicular to the baked faces

#### Scenario: Bake cache reuse
- **WHEN** a second unit with the same body or socket model is registered
- **THEN** no re-bake occurs and the cached mesh is reused
