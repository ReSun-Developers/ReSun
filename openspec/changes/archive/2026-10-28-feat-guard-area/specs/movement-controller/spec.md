## MODIFIED Requirements

### Requirement: Named move intents

`MovementController` SHALL expose one named intent per production move shape and SHALL NOT
require callers to pass positional behaviour flags:

- `move_to(target)` — plain path move;
- `player_move(target, cost_cache, terrain, end_level)` — bounded player order with the path
  cost cache, terrain source, and destination level;
- `exit_move(target)` — move that may unblock building footprints (production exit);
- `approach(target)` — move that preserves a jumpjet's current vertical zone (combat approach);
- `board(target)` — exact-target move onto an occupied destination (transport boarding);
- `return_to(target, end_level)` — silent move back to a held position on its surface level
  (guard-area return).

One private implementation SHALL sit behind the intents, and a private re-target SHALL serve the
controller's own repair, blocked-arrival, wait-scatter, scatter, and nudge moves. The public
intents SHALL emit `movement_started`, except `return_to`, which carries no new order; the private
re-target SHALL NOT emit it. A re-target of the current move SHALL keep that move's destination
level.

A non-sharing unit ordered to the cell it already stands on SHALL settle onto the destination and
arrive; that order SHALL NOT be reported as a path failure and SHALL NOT send the unit to another
cell. A move that finds no path SHALL release the sub-slot it booked before emitting
`pathfinding_failed`.

#### Scenario: Plain move
- **WHEN** a caller invokes `move_to(target)`
- **THEN** the controller paths to `target` and emits `movement_started` once

#### Scenario: Player move is bounded
- **WHEN** `player_move` is called with an occupied destination outside the order area
- **THEN** the relocation spiral stays inside `BoundsSystem.is_in_order_area`

#### Scenario: Exit move unblocks buildings
- **WHEN** `exit_move` is called toward a cell covered by a building footprint
- **THEN** the building footprint does not block that path

#### Scenario: Approach keeps the zone
- **WHEN** `approach` is called on an airborne jumpjet
- **THEN** the jumpjet stays in its air zone for the approach

#### Scenario: Board keeps the occupied destination
- **WHEN** `board` is called toward an occupied transport cell
- **THEN** the destination is not relocated and arrival fires on the occupied cell

#### Scenario: Order to the unit's own cell arrives
- **WHEN** an idle harvester standing on a refinery's dock cell is ordered to dock there
- **THEN** `movement_started` and `arrived` are each emitted once and the unit does not leave the cell

#### Scenario: Failed move keeps no claim
- **WHEN** a sharing unit that is walled in is ordered to another cell
- **THEN** `pathfinding_failed` is emitted and no `CellReservation` claim remains on that cell

#### Scenario: Internal re-target is silent
- **WHEN** the controller re-targets itself after a blocked arrival or a nudge
- **THEN** `movement_started` is not emitted

#### Scenario: Return move is silent and keeps its level
- **WHEN** `return_to(target, 1)` is called on an idle unit standing on a bridge deck
- **THEN** the unit moves to `target` on level 1 and arrives without emitting `movement_started`
