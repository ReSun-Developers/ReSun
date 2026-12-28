# factory-exit-clip Specification

## Purpose
Hides the parts of a new unit that would show through the roof and the door of its factory, until the unit has come out.

## Requirements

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

### Requirement: The cut ends with the exit

The system SHALL draw the unit as a whole again when it is 2.5 world units past the edge of the ceiling, when it is beside or behind the foundation, when a Carryall has lifted it, or when the factory is destroyed, sold or undeployed. A unit that is a ghost in the fog SHALL keep the cut it was last seen with until it is visible again.

#### Scenario: At the exit cell
- **WHEN** the unit stands on the exit cell
- **THEN** it is drawn together with the other units of its kind

#### Scenario: Lifted off the bib
- **WHEN** a Carryall picks the unit up before it is out
- **THEN** the unit is drawn as a whole at once, wherever it is flown

#### Scenario: Factory is lost
- **WHEN** the factory is destroyed or starts to fold up while a unit is inside
- **THEN** the unit is drawn as a whole at once

### Requirement: Where the ceiling ends

The edge of the ceiling SHALL be `ArtData.exit_edge` when its height is above zero: x = distance from the entity's origin in the direction of the exit, y = height. Otherwise it SHALL be the upper back edge of the bounds of the closed DOOR model. Without such a model it SHALL be the front of the solid foundation cells at the height of the entity.

#### Scenario: Leaning door
- **WHEN** the model of the closed door reaches from the ceiling at x = -1 and y = 1.5 to the ground at x = 0
- **THEN** the ceiling ends at (-1, 1.5)

#### Scenario: Authored edge
- **WHEN** the art sets `exit_edge` to (1, 0.8)
- **THEN** the ceiling ends there, whatever the door looks like

### Requirement: Bracket of a hidden unit

The selection overlay SHALL NOT draw the bracket, health bar and pips of a unit before the door is open and the unit's origin has passed the edge of the ceiling. The unit can be selected and ordered all the time.

#### Scenario: Selected inside
- **WHEN** the player selects a unit while the door is closed
- **THEN** the unit is selected, and its bracket appears when it comes out

### Requirement: Other units are not affected

Units that are not leaving a factory SHALL keep the shader without the cut and their shared MultiMesh buckets.

#### Scenario: Unit of the same kind
- **WHEN** a unit leaves a factory and another one of the same kind stands nearby
- **THEN** the material and the bucket of the other one do not change
