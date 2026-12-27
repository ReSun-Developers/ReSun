## REMOVED Requirements

### Requirement: Exit ends when the unit loses its way
**Reason**: The exit no longer lasts until the unit arrives, so it does not matter whether it does.
**Migration**: See "Exit ends when the unit has left the building".

## ADDED Requirements

### Requirement: Exit ends when the unit has left the building
ExitComponent SHALL emit `exit_completed` once for each unit, as soon as the unit is outside the building's footprint, bib included, or rests on the bib. It SHALL also emit it when the unit can no longer leave by itself: destroyed, freed, loaded or carried by an aircraft, also while the exit delay runs. The way from there to the rally point SHALL NOT keep the exit busy. A unit at rest in the solid part of the building SHALL keep the exit busy and SHALL be sent out again.

A unit that gets another move order before it has left SHALL follow that order and SHALL NOT go to the rally point. An order for which there is no way yet, because the unit is still in the solid part of the building, SHALL be carried out when the unit is out.

#### Scenario: Far rally point
- **WHEN** a new vehicle has left the war factory and drives to a far rally point
- **THEN** `exit_completed` has been emitted, and is not emitted again when it arrives or loses its way

#### Scenario: Unit is destroyed on its way out
- **WHEN** a new vehicle is destroyed behind the closed door or on its way out
- **THEN** `exit_completed` is emitted

#### Scenario: Unit stops inside
- **WHEN** a new vehicle comes to a halt in the hall
- **THEN** the exit stays busy, and the vehicle is sent out again

#### Scenario: Another order on the way out
- **WHEN** the player sends a new vehicle elsewhere while it drives out
- **THEN** it goes there and stays there

#### Scenario: Another order while the door opens
- **WHEN** the player sends a new vehicle elsewhere while it still stands in the hall
- **THEN** it waits for the door, drives out and goes there instead of to the rally point
