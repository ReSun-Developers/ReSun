# map-editor-tiberium Specification Delta

## MODIFIED Requirements

### Requirement: Erase tool
The editor SHALL reduce Tiberium amount on cells via click+drag, using Strength and Radius. Strength SHALL be applied once per cell per stroke, like painting. Erase SHALL only touch harvestable resource entities and SHALL leave every other entity alone, on the map and in the saved data.

#### Scenario: Erase reduces amount
- **WHEN** Erase is active and the player clicks a cell with a pod
- **THEN** the pod's amount is reduced by `strength% * max_amount`

#### Scenario: Erase despawns at zero
- **WHEN** Erase reduces a pod's amount to ≤ 0
- **THEN** the pod entity is removed from the scene

#### Scenario: Stroke erases a cell once
- **WHEN** the player holds the button and the brush passes over the same cell several times
- **THEN** Strength is removed from that cell once, and again only with a new click

#### Scenario: Erase over a tree, building or unit
- **WHEN** the Erase brush passes over a cell that tracks a resource tree, a building or a unit
- **THEN** the entity stays on the map, in `_painted_entities` and in the saved map

### Requirement: Place Tree tool

The editor SHALL place the active game's primary resource-tree spawner entity on a single-clicked cell. The entity id SHALL be resolved from registered entity data — the first id-ordered spawner whose spawned entity is a non-spawner in the game's primary resource category with a resource type — never a fixed Tiberian Sun id. If the cell is occupied, the existing entity is replaced by the tree only after the spawner resolves. If no primary spawner exists, the tool SHALL log a warning and leave the cell unchanged.

#### Scenario: Place tree on empty cell
- **WHEN** Place Tree is active and the player clicks an empty cell
- **THEN** the game's primary resource-tree spawner entity is created at that cell's center

#### Scenario: Place tree follows the active game's data
- **WHEN** the registered primary resource-tree spawner changes (a different spawner id sorts first, or the existing spawner changes its spawned entity)
- **THEN** trees placed afterwards use the resolved spawner id, and painted resources follow the newly spawned entity, with no editor code change

#### Scenario: Place tree replaces existing entity
- **WHEN** Place Tree is active and the player clicks an occupied cell
- **THEN** the existing entity is removed and the game's primary resource-tree spawner is placed in its cell

#### Scenario: No primary tree registered
- **WHEN** the active game registers no candidate resource-tree spawner
- **THEN** the tool logs a warning and leaves any existing entity on the cell in place

#### Scenario: Delete a placed tree
- **WHEN** the player selects a tree that was just placed and deletes it
- **THEN** its model and its map entry are removed together

#### Scenario: Place tree is single-click only
- **WHEN** the player drags while Place Tree is active
- **THEN** no entities are placed (only single-click triggers)
