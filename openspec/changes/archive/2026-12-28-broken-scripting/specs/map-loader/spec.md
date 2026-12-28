## MODIFIED Requirements

### Requirement: Map JSON carries optional scripting keys

The map JSON SHALL carry the optional top-level keys `"triggers"` (trigger definitions), `"waypoints"`
(named waypoint id to `"x,y"` cell), and `"variables"` (declared global and per-house local variable
names). All three SHALL be optional: a map lacking any of them SHALL load without error. Exporting a
map that defines a non-empty value for any of them SHALL write it back, so an import-then-save
round-trip preserves scripting data. The loaded values SHALL be surfaced to the trigger engine when a
mission starts. A key, or a list of variable names, that has the wrong type SHALL count as missing, and a variable
name that is no text SHALL be skipped, each with one message for the list. The map editor SHALL save all
of it unchanged.

#### Scenario: Round-trip scripting keys
- **WHEN** a map with `"triggers"`, `"waypoints"`, and `"variables"` is loaded and exported
- **THEN** all three keys are present in the exported JSON with the same content

#### Scenario: Absent keys load clean
- **WHEN** a map without any of the three keys is loaded
- **THEN** it loads with no scripting data and no error

#### Scenario: Waypoints are surfaced to the engine
- **WHEN** a mission map declares `"waypoints"`
- **THEN** the named waypoints are available to the trigger engine for the running mission

#### Scenario: Wrong type
- **WHEN** a mission starts on a map whose `"variables"` is a list and whose `"triggers"` are valid
- **THEN** there is one message, and the triggers that need no variable are armed

#### Scenario: Wrong type in the map editor
- **WHEN** a map with the number 5 as `"waypoints"` is loaded in the map editor and saved
- **THEN** the saved map has the number 5 there
