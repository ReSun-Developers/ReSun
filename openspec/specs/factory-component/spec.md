# factory-component Specification

## Purpose

FactoryComponent declares which production queues a building serves, registers it in the live
factory group, orchestrates the exit of produced units (via an ExitComponent when present),
and exposes primary-building selection.

## Requirements

### Requirement: FactoryComponent declares queue types
FactoryComponent SHALL have `produces: Array[String]` field listing queue types this building handles (e.g., `["infantry"]`, `["vehicle"]`). FactoryComponent SHALL read this from EntityData.factory at configure time.

#### Scenario: Barracks produces infantry
- **WHEN** EntityData has `factory = "infantry"`
- **THEN** FactoryComponent `produces` SHALL contain `["infantry"]`

#### Scenario: War factory produces vehicles
- **WHEN** EntityData has `factory = "vehicle"`
- **THEN** FactoryComponent `produces` SHALL contain `["vehicle"]`

### Requirement: FactoryComponent registers in factories group
FactoryComponent SHALL add itself to the `"factories"` group on `_ready()`. A factory that unfolds after a deploy SHALL join when it is unfolded. ProductionManager SHALL query this group to find factories. A factory that folds up SHALL still be counted, so its queue stays, but SHALL NOT be chosen to release a unit.

#### Scenario: Factory registered in group
- **WHEN** a building with FactoryComponent enters the scene tree
- **THEN** FactoryComponent SHALL be in the `"factories"` group

#### Scenario: ProductionManager queries factories group
- **WHEN** ProductionManager needs to find a factory for queue type "infantry" and player_id 1
- **THEN** ProductionManager SHALL query `"factories"` group
- **THEN** ProductionManager SHALL filter by `produces` containing "infantry" and matching `player_id`

#### Scenario: Factory folds up
- **WHEN** a player has two matching factories and sells one that has a `BUILDUP` clip
- **THEN** a completed unit leaves from the other factory

### Requirement: FactoryComponent orchestrates exit process

FactoryComponent SHALL have `on_unit_produced(entity_data: EntityData, player_id: int)` method.
When called, FactoryComponent SHALL:

1. Create the unit via EntityFactory
2. If ExitComponent exists, set `is_busy` and call `ExitComponent.on_unit_produced(unit)`
3. Else, find the nearest cell the shared unit-exit occupancy intent
   (`SpatialHash.is_cell_free_for_unit_exit`) reports free, and spawn the unit there
4. Emit `exit_in_progress` signal

When `ExitComponent` emits `exit_completed`, FactoryComponent SHALL clear `is_busy` and emit
`became_free`. This holds for every factory with an ExitComponent, with or without an exit delay.

The nearest-free-cell search SHALL NOT use a private occupancy predicate; it SHALL share the
exit intent with `ExitComponent.on_unit_produced` and `ProductionManager`'s fallback spawner, so
all spawn paths agree on what blocks a cell. The existing fallback when no cell is free (the
building's own cell) is unchanged by this change.

#### Scenario: Unit exits via ExitComponent
- **WHEN** FactoryComponent.on_unit_produced() is called on building with ExitComponent
- **THEN** FactoryComponent SHALL create the unit
- **THEN** FactoryComponent SHALL call ExitComponent.on_unit_produced(unit)
- **THEN** FactoryComponent SHALL emit `exit_in_progress`

#### Scenario: Unit exits without ExitComponent
- **WHEN** FactoryComponent.on_unit_produced() is called on building without ExitComponent
- **THEN** FactoryComponent SHALL create the unit
- **THEN** FactoryComponent SHALL find the nearest cell the shared exit intent reports free
- **THEN** FactoryComponent SHALL spawn the unit at that cell
- **THEN** FactoryComponent SHALL emit `exit_in_progress`
- **THEN** a warning SHALL be logged

#### Scenario: No private availability predicate
- **WHEN** the FactoryComponent exit path is inspected
- **THEN** it does not define its own cell-availability predicate and delegates to the shared exit intent

### Requirement: FactoryComponent dead code removed
FactoryComponent SHALL NOT have `free_unit` field or `can_produce()` method. These are dead code.

#### Scenario: No free_unit field
- **WHEN** FactoryComponent is inspected
- **THEN** there SHALL be no `free_unit` field

#### Scenario: No can_produce method
- **WHEN** FactoryComponent is inspected
- **THEN** there SHALL be no `can_produce()` method

### Requirement: ProductionManager signals FactoryComponent
ProductionManager SHALL call `FactoryComponent.on_unit_produced()` when production completes. ProductionManager SHALL pass over busy factories, and SHALL listen to `became_free` to let the next waiting unit out.

> **Note:** This requirement describes ProductionManager's queue management behavior, not FactoryComponent's interface. It is included here for completeness but may be moved to the production-manager spec in the future.

#### Scenario: Production completes
- **WHEN** ProductionManager._complete_item() finishes for a unit
- **THEN** ProductionManager SHALL call FactoryComponent.on_unit_produced(entity_data, player_id)

#### Scenario: Factory busy, find next
- **WHEN** a unit is finished while the factory is busy
- **THEN** ProductionManager SHALL find the next free factory of the same type

#### Scenario: Factory free again
- **WHEN** ProductionManager receives `became_free` from FactoryComponent
- **THEN** the next waiting unit of that type leaves through it in the next frame

#### Scenario: Exit cell search consolidated
- **WHEN** `_find_exit_cell()` is called
- **THEN** it delegates to `CellUtil.spiral_first_free()` with max radius 6
