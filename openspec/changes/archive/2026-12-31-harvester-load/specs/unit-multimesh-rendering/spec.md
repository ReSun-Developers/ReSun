## MODIFIED Requirements

### Requirement: Per-instance custom data
Every region bucket SHALL carry four floats of custom data per instance. The first SHALL hold the encoded owner colour and the other three the unit's animation state, which is 0 for units without body clips and which sockets ignore. Changing the owner SHALL NOT disturb the animation, and changing the clip SHALL NOT disturb the owner colour. Body and socket instances of a unit SHALL carry the same owner colour. Buckets of models with moving parts SHALL also carry the instance colour, which holds how far the belts have moved and how full the load is; other buckets SHALL NOT. Custom data and instance colour SHALL stay with their unit through slot compaction, region migration, fog freezing and tombstones.

#### Scenario: Slot compaction
- **WHEN** a unit is unregistered and the last instance moves into its slot
- **THEN** the moved instance keeps its own colour and clip, and its belts stay as they are

#### Scenario: Region migration
- **WHEN** a unit crosses into another region
- **THEN** its body and socket instances have its colour in the new buckets, and the body continues its clip

#### Scenario: Tombstone
- **WHEN** a unit is destroyed in fog and another instance in its bucket is released
- **THEN** the tombstone keeps the destroyed unit's colour
