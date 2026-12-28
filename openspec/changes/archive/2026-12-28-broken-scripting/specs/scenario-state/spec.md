## MODIFIED Requirements

### Requirement: Waypoint registry

`ScenarioState` SHALL store named waypoints mapping a waypoint id to a grid cell. It SHALL expose
`set_waypoint(id, cell)`, `get_waypoint(id) -> Variant` (a cell or null when unset), and
`has_waypoint(id)`. Waypoints SHALL be loadable in bulk from the map JSON `waypoints` object, whose
values are `"x,y"` strings with whole numbers from -1e9 to 1e9. Entries with any other value SHALL be
discarded without aborting the load, with one diagnostic for all of them that names the first ones.

#### Scenario: Set and read a waypoint
- **WHEN** waypoint `"A"` is set to cell `(70, 51)`
- **THEN** `get_waypoint("A")` is `(70, 51)` and `has_waypoint("A")` is true

#### Scenario: Unknown waypoint
- **WHEN** `get_waypoint` is called for an unset id
- **THEN** it returns null and `has_waypoint` is false

#### Scenario: Malformed entry discarded
- **WHEN** waypoints are loaded from a map whose `waypoints` contains a non-`"x,y"` value
- **THEN** that entry is discarded with a diagnostic and the remaining entries load
