## MODIFIED Requirements

### Requirement: Subterranean hybrid locomotion
MovementController SHALL give a `Subterranean` locomotor surface-first behavior: it pathfinds on the surface like Track, and digs underground to travel a straight line to the target when the surface path is empty OR the straight-line distance exceeds `subterranean_dig_distance`. It SHALL dig only when the land type of the target cell allows burrowing and, unless it is already underground, that of its own cell too; otherwise it stays on the surface. An underground unit SHALL NOT come up on ground that does not allow burrowing: below it, whether it arrives, is stopped or gets a new order, it digs on to the nearest free cell that allows it; the same holds when no way on the surface leads to such a target. The dug phase SHALL move the unit directly below intervening obstacles to the destination. A partial surface path that stops short of an otherwise valid target counts as unreachable.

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

## ADDED Requirements

### Requirement: Diving and climbing

A subterranean mover SHALL dive nose first, travel submerged, then climb nose first. Its locomotor SHALL set each transition duration in seconds, peak pitch in degrees, depth in world units, dirt effect and sound. Both the Nod Subterranean APC and Devil's Tongue SHALL use this locomotor. A transition SHALL leave the logical position on the terrain and pose the visible parts of the unit together.

#### Scenario: Crossing an obstacle
- **WHEN** a unit dives and later starts climbing
- **THEN** each transition starts one dirt effect and one spatial sound subject to visibility, and the body and its attachments tilt down on entry and up on exit
- **AND** during submerged travel neither the current model nor its shadow appears, including when a node tree draws the unit

#### Scenario: A stop or new order below ground
- **WHEN** a buried unit stops, changes its destination or finds its exit blocked during the climb
- **THEN** it respects the same restrictions on where to emerge and returns to a level surface pose only after climbing
- **AND** an active energy barrier can harm the unit when it surfaces

### Requirement: Underground interactions and detection

From the start of diving until the end of climbing the unit SHALL leave surface occupancy, targeting, collision, selection picking and vision. It SHALL neither fire nor take ordinary damage nor crush or be crushed. The owner SHALL retain control of an existing selection. The owner and players with an active deployed sensor within its sight radius SHALL see a marker at the unit’s position. Detection SHALL confer no right to target the unit.

#### Scenario: A shell passes overhead
- **WHEN** an attacker has a target lock and the target dives
- **THEN** the attacker loses the lock, a ground shot at the unit's location misses it and another unit may occupy the cell

#### Scenario: Passengers below ground
- **WHEN** a loaded APC travels below ground
- **THEN** all passengers remain aboard and unloading is unavailable until it has surfaced

#### Scenario: Detection at the edge of sensor range
- **WHEN** an enemy digger enters the deployed sensor's sight radius including its outer boundary
- **THEN** the sensor's owner sees the marker until the unit leaves range, the sensor stops operating or the unit surfaces
- **AND** a player without coverage sees no marker or fresh ghost on the underground route
