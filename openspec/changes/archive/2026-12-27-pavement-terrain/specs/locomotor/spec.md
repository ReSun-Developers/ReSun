## MODIFIED Requirements

### Requirement: Subterranean hybrid locomotion
MovementController SHALL give a `Subterranean` locomotor surface-first behavior: it pathfinds on the surface like Track, and digs underground to travel a straight line to the target when the surface path is empty OR the straight-line distance exceeds `subterranean_dig_distance`. It SHALL dig only when the land type of the target cell allows burrowing and, unless it is already underground, that of its own cell too; otherwise it stays on the surface. An underground unit SHALL NOT come up on ground that does not allow burrowing: below it, whether it arrives, is stopped or gets a new order, it digs on to the nearest free cell that allows it; the same holds when no way on the surface leads to such a target. An underground movement layer is not implemented; the dug phase SHALL move the unit directly to the target cell and re-emerge.

#### Scenario: Nearby target stays on surface
- **WHEN** a subterranean unit is ordered to a surface-reachable target within `subterranean_dig_distance`
- **THEN** it travels on the surface like a tracked unit

#### Scenario: Distant target digs
- **WHEN** a subterranean unit is ordered to a target farther than `subterranean_dig_distance`
- **THEN** it moves directly to the target (digging under intervening obstacles) and re-emerges

#### Scenario: Blocked surface target digs
- **WHEN** a subterranean unit is ordered to a target no surface path can reach
- **THEN** it digs directly to the target

#### Scenario: Pavement stops digging
- **WHEN** a subterranean unit is ordered to a distant pavement cell, or stands on pavement and is ordered to a distant clear cell
- **THEN** it travels on the surface

#### Scenario: Ground is paved while the unit is below it
- **WHEN** an underground unit arrives at, or is stopped below, a cell that has become pavement
- **THEN** it comes up on the nearest free cell beside the pavement
