## MODIFIED Requirements

### Requirement: Unit spawning on completion
When a unit completes, ProductionManager SHALL find a free factory via `_find_factories()` and call `FactoryComponent.on_unit_produced()`. The primary factory comes first; while it is busy, another free one SHALL release the unit, and the primary one stays primary. If no factory is free, the unit enters ready-to-spawn state.

Waiting units SHALL leave without a click, in the order they were finished, as soon as a matching factory of their player is free, built or switched on. ProductionManager SHALL look for one when a factory reports a change, not in every frame. A retry that finds no free factory SHALL leave the unit in its place in that order.

When the fallback spawner cannot find a free exit cell near the factory, the unit SHALL NOT spawn inside the building; it SHALL enter ready-to-spawn state with a warning.

#### Scenario: Unit spawns via factory
- **WHEN** unit completes and free factory exists
- **THEN** FactoryComponent.on_unit_produced() is called

#### Scenario: No free factory
- **WHEN** unit completes but all matching factories are busy
- **THEN** unit enters `_ready_to_spawn` list

#### Scenario: Several units wait
- **WHEN** five vehicles are finished while the war factory is busy with the first
- **THEN** they come out one after another without a click, in the order they were finished

#### Scenario: Primary factory is busy
- **WHEN** a unit completes while the primary factory is busy and another one is free
- **THEN** the unit leaves through the other one

#### Scenario: Factory is lost while units wait
- **WHEN** one of two war factories is sold, destroyed or switched off while units wait
- **THEN** the units stay ready and leave through the other one

#### Scenario: No free exit cell in fallback spawn
- **WHEN** a unit completes at a factory without FactoryComponent and no free exit cell exists within the search radius
- **THEN** the unit is NOT placed on the factory's own cell
- **THEN** a warning is logged and the unit enters `_ready_to_spawn`

#### Scenario: Ready-to-spawn retry
- **WHEN** `retry_ready_spawn()` is called
- **THEN** spawn is attempted again, and a unit that still finds no free factory keeps its place

#### Scenario: Ready-to-spawn cancel
- **WHEN** `cancel_ready_spawn()` is called
- **THEN** full cost is refunded
