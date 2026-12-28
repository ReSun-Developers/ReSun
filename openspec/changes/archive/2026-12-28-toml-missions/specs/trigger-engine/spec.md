## MODIFIED Requirements

### Requirement: Definitions are data-driven and validated at load

`TriggerEngine` SHALL load trigger definitions from the map JSON `triggers` array and SHALL apply the
`triggers` of the mission to them by trigger id: the keys an entry names replace those of the map's
trigger, and an entry with a new id is added. Every trigger SHALL be addressed by a
stable string id, and its events and actions SHALL be addressed by stable numeric ids with fixed
parameter arity. At load the engine SHALL validate every definition and reject the mission's triggers
with a diagnostic when any of the following hold: a duplicate trigger id; an unknown event or action
numeric id; a parameter list whose length does not match the catalog arity; or a reference to an
undeclared waypoint, variable, or trigger id. Loading SHALL be all-or-nothing: if any definition is
invalid, no trigger is armed.

#### Scenario: Valid definitions load
- **WHEN** a map's `triggers` array contains only catalogued events and actions with correct arity
- **THEN** every trigger is armed and no diagnostic is produced

#### Scenario: Unknown event id rejected
- **WHEN** a trigger names an event id that is not in the catalog
- **THEN** loading is rejected with a diagnostic naming the trigger and event, and no trigger is armed

#### Scenario: Wrong arity rejected
- **WHEN** an event or action supplies fewer or more parameters than the catalog arity
- **THEN** loading is rejected with a diagnostic

#### Scenario: Unresolved reference rejected
- **WHEN** a trigger references a waypoint or variable not declared by the map
- **THEN** loading is rejected with a diagnostic

#### Scenario: Mission changes a trigger of its map
- **WHEN** a mission lists a trigger that exists in the map JSON with other actions
- **THEN** its actions replace that trigger's actions, all other triggers are unchanged, and another mission on the same map does not see the change

