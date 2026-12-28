## ADDED Requirements

### Requirement: Maps are data
A map SHALL never cause a resource outside the game (`res://`) to be loaded, because a resource can hold a script that runs when it is loaded. A text from a map JSON SHALL only select something the game has registered, by its id. It SHALL NOT be used as a path or as part of a path of a resource, and where it is shown it SHALL NOT be read as markup. A resource file beside a map SHALL be loaded only when the map itself is in `res://` after its path has been simplified. The engine SHALL NOT ask the resource loader about a file beside any other map either: it reads a `.remap` file there, which can hold a script too.

#### Scenario: Texts that look like paths
- **WHEN** the ids, houses, theater, pins, land types, tags and trigger parameters of a map hold the path of a resource with a script
- **THEN** the map loads, the unknown ids are skipped or fall back as usual, and the script does not run

#### Scenario: Path that climbs out of the game
- **WHEN** the path of a map is `res://../maps/a.json`
- **THEN** the map counts as one from outside the game

#### Scenario: Remap file beside a foreign map
- **WHEN** a `<map>_triggers.tres.remap` with a script lies beside a map outside `res://`
- **THEN** the mission starts and the script does not run

#### Scenario: Text of a map in the debug menu
- **WHEN** an entity whose `resource_type_id` is an image tag with a path is inspected
- **THEN** the tag is shown as it is written and nothing is loaded
