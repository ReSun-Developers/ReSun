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
invalid, no trigger is armed. All errors SHALL give one diagnostic that names the first ones. Triggers
that cannot be read are no definitions, see "Triggers that cannot be read are skipped".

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

## ADDED Requirements

### Requirement: Triggers that cannot be read are skipped

A trigger that is no object, has no text as its id, or has a value of the wrong type anywhere inside
(its fields, difficulty flags, tags, cells, events, actions and their parameters) SHALL be skipped as a
whole. A number SHALL be a whole number from -1e9 to 1e9. This SHALL hold for the triggers of the map and
for those that a mission changes or adds. All skipped triggers SHALL give one diagnostic with their
number, which names the first ones, and the other triggers SHALL be armed. An action on a skipped trigger
or its tag SHALL do nothing. When waypoints, variables or triggers were skipped, a trigger that refers to
an unknown name SHALL be skipped too and SHALL NOT reject the others.

#### Scenario: Text where the events belong
- **WHEN** a map has two triggers and one of them has the `events` `"none"`
- **THEN** the other one is armed, and one diagnostic names the skipped one

#### Scenario: Number that is no number
- **WHEN** a mission gives a trigger of its map the parameter `inf` or `nan`
- **THEN** that trigger is skipped with one diagnostic, and the others are armed

#### Scenario: Waypoint that was skipped
- **WHEN** a trigger reveals the waypoint `"A"`, whose cell is the number 5
- **THEN** that trigger is skipped, and the others are armed

### Requirement: Triggers cannot hang or fill the game

Arming SHALL take time in proportion to the size of the lists. Forced triggers SHALL NOT queue more
actions than the command budget of a tick lets run. The diagnostic about a used-up budget SHALL be given
once per mission. An action on an object that is gone SHALL do nothing.

#### Scenario: Triggers force each other
- **WHEN** two triggers with 2000 actions each force each other with all of them
- **THEN** the tick ends after the command budget, and no more actions wait than a tick can run

#### Scenario: Object is gone
- **WHEN** a trigger destroys the object that sprang it, and the object was freed before the tick
- **THEN** that action does nothing, and the next actions run
