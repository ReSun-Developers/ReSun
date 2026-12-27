# production-manager Specification Delta

## MODIFIED Requirements

### Requirement: Building completion enters placement mode
When a building completes, it enters ready-to-place state. `get_ready_buildings(player_id)` returns the list of ready `EntityData`. Each ready entry SHALL track the amount already deducted for that building. `place_ready_building(player_id, entity_id)` triggers BuildingManager build mode with skip deduction. `cancel_ready_building(player_id, entity_id)` SHALL refund the tracked deducted amount for that entry. When the local player is placing that structure and no other ready entry of it is left, cancelling SHALL also end build mode, so that a click on the map neither places nor charges the cancelled structure.

#### Scenario: Building completes
- **WHEN** production reaches 100% for a building
- **THEN** building is added to `_ready_to_place` with its deducted amount recorded, `_waiting_for_placement` blocks queue

#### Scenario: Place ready building
- **WHEN** `place_ready_building()` is called
- **THEN** BuildingManager enters build mode with skip deduction flag

#### Scenario: Cancel ready building
- **WHEN** `cancel_ready_building()` is called
- **THEN** the amount recorded as deducted for that entry is refunded, and the player's waiting queues unblock

#### Scenario: Cancel the structure that is being placed
- **WHEN** the last ready entry of the structure in build mode is cancelled by its cameo
- **THEN** the price is refunded once, build mode ends and its preview is gone

#### Scenario: Cancel something else during placement
- **WHEN** another ready structure, one of several equal ready structures, a queued item or another player's entry is cancelled
- **THEN** build mode goes on

#### Scenario: Build mode exited without placing
- **WHEN** BuildingManager exits build mode without placing, emitting `build_mode_changed(false, player_id)`
- **THEN** only the exiting player's `_waiting_for_placement` queues unblock, leaving other players' queues untouched
