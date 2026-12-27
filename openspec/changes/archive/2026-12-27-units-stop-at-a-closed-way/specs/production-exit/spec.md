## ADDED Requirements

### Requirement: Exit ends when the unit loses its way
When the order of a produced unit ends without an arrival after the unit has left the building, on the way to the exit cell or to the rally point, ExitComponent SHALL emit `exit_completed`, so that the factory can produce again. A unit that is still inside the building SHALL keep the exit busy.

#### Scenario: Way to the rally point is closed
- **WHEN** a building closes the only way to the rally point while a new vehicle is on it
- **THEN** the vehicle stops and `exit_completed` is emitted once
