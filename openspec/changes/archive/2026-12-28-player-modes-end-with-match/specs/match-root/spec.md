## ADDED Requirements

### Requirement: What the player was about to do ends with the match

Starting a match SHALL end, before the previous World root leaves the scene tree, every mode in
which the previous match waited for the player: the sell, repair and power mode, a free-placement
session with its preview, the selection and the hover target. The HUD of the new match SHALL show
none of them as on. (Build mode ends with the production, see production-manager.)

#### Scenario: Sell mode is on
- **WHEN** a match starts while sell mode is on, and the player clicks an own structure of it
- **THEN** the structure is selected and not sold

#### Scenario: An entity is being placed
- **WHEN** a match starts while a free-placement session is on
- **THEN** the session has ended, its preview is gone, and clicks on the map work as usual

#### Scenario: Units are selected
- **WHEN** a match starts while units of the old match are selected
- **THEN** nothing is selected, and a unit of the new match that is added is selected alone
