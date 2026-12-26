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
