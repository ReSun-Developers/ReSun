## ADDED Requirements

### Requirement: Production ends with its match
When a match replaces another one, ProductionManager SHALL drop all production of the old match before that match's World root leaves the scene tree: queues, structures waiting for placement, units waiting for a factory, and the blocks and caches that belong to them. It SHALL refund nothing, SHALL emit `production_cancelled` once for each queue that had something, and SHALL end build mode.

#### Scenario: Structure waits for placement
- **WHEN** a match starts while a finished structure of the old match waits to be placed
- **THEN** the structure can be neither placed nor cancelled, and the player has the starting credits of the new match

#### Scenario: Queue was blocked by a finished structure
- **WHEN** the player orders a structure in the new match
- **THEN** it is built, whatever waited for placement in the old match

#### Scenario: Orders are running
- **WHEN** a match starts while units of the old match are in training or wait for the exit
- **THEN** they are gone and no credits are paid back

#### Scenario: Structure is being placed
- **WHEN** a match starts while build mode is on
- **THEN** build mode has ended and its preview is gone
