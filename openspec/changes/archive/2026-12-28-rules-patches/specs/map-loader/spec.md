## ADDED Requirements

### Requirement: MapEditor switches what can be built on a map

The map editor SHALL show for the selected entity type whether it can be built on the open map, and SHALL let the user change that. The change SHALL be saved in the `rules` of the map as `buildable` of the type, and only while it differs from the game. Other changes in `rules` SHALL stay.

#### Scenario: Allow sandbags
- **WHEN** the user selects the sandbags, switches them on and saves the map
- **THEN** the map has `buildable: true` for `GDI_SANDBAGS`, and after loading it the switch is on

#### Scenario: Switch back
- **WHEN** the user switches the sandbags off again and saves
- **THEN** the map no longer names `buildable` for them

#### Scenario: Another map
- **WHEN** a map without changes is opened afterwards
- **THEN** the switch shows the value of the game
