# unit-animation Specification (Delta)

## MODIFIED Requirements

### Requirement: Gameplay state selects the clip
A unit SHALL play `IDLE` while it stands and `MOVE` while it is in motion, both looping: it drives or walks, turns before or during a move, or, with a locomotor that `steps_to_turn`, turns to aim. `FIRE` SHALL play once per shot and then return to the looping clip. A unit in motion SHALL ignore `FIRE`. `DIE` SHALL play once and be final. Without a move clip the unit SHALL keep idling, and without an idle clip it SHALL show its rest pose. Animation SHALL NOT influence the simulation, and SHALL pause with it.

#### Scenario: Walk and stop
- **WHEN** a unit starts moving and later stops, for any reason
- **THEN** it shows `MOVE` and then `IDLE`

#### Scenario: Fire once
- **WHEN** a standing unit fires
- **THEN** `FIRE` plays to its end once and the unit returns to `IDLE`

#### Scenario: Model loads during a move
- **WHEN** a unit's model finishes loading while the unit is already moving
- **THEN** it shows `MOVE`

#### Scenario: Squad out of step
- **WHEN** several units start to walk on the same tick
- **THEN** they are at different points of the walk cycle

#### Scenario: Match clock restarts
- **WHEN** the match clock is reset while units exist
- **THEN** their clips continue

#### Scenario: Walker turns to aim
- **WHEN** a standing walker turns its body to a target
- **THEN** its `MOVE` clip plays during the turn, goes on from the step where it last stopped, and `FIRE` plays with the first shot after it
