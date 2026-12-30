## ADDED Requirements

### Requirement: Waste facility data declares weed storage
The Tiberium Waste Facility `EntityData` SHALL declare `storage_capacity` for the `"weed"` category (560: the 56 bales of the original's `WeedCapacity` at the value of `vein.tres`) and none for tiberium.

#### Scenario: Shipped facility
- **WHEN** a player owns one Tiberium Waste Facility and no other storage
- **THEN** `EconomyManager.get_storage_capacity(player_id, "weed")` returns 560 and the capacity for `"tiberium"` is 0
