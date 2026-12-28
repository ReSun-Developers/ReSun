# factory-exit-clip Specification

## MODIFIED Requirements

### Requirement: The factory hides a unit that leaves it

While a unit leaves a factory with a door, the system SHALL NOT draw the parts of it that are behind the edge of the hall's ceiling and above that ceiling, nor the parts before the edge that the door still covers as seen by the camera. The door SHALL uncover the unit from below in the time of its DOOR clip, or in `exit_delay` seconds without one. When the door is still closing after the unit before, it SHALL go on from where the door is. Position and time SHALL be those of the intact door, also while its damaged model is shown. Parts that have passed the edge SHALL be drawn once the door has opened past them. This SHALL apply to the body, its sockets, its shadow and to a unit that is drawn as a placeholder. It SHALL be visual only. A factory without a DOOR clip, `exit_delay` and `ArtData.exit_edge` SHALL NOT cut its units.

#### Scenario: Closed door
- **WHEN** a unit that is higher than the hall has just been placed in it
- **THEN** nothing of it is drawn above the ceiling or in front of the door

#### Scenario: On its way out
- **WHEN** the door is open and half of the unit has passed the edge of the ceiling
- **THEN** that half is drawn in full height, and the other half only up to the ceiling

#### Scenario: Barracks
- **WHEN** a building without a door produces a soldier
- **THEN** the soldier is drawn like any other unit

#### Scenario: Damaged factory
- **WHEN** a unit leaves a factory that shows its damaged door
- **THEN** it is cut off exactly as in an intact factory
