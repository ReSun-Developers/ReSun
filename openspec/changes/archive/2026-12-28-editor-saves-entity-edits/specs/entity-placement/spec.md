## ADDED Requirements

### Requirement: Editing a placed entity
The properties panel of the map editor SHALL show the facing, player and current health that the map holds for the selected entity, and SHALL write a change of them into the entity's map data, so that it survives saving and loading. An angle or owner without an entry in the list SHALL show as empty. The R key SHALL turn every selected entity by 45 degrees, and that SHALL be saved too. Structures and overlay (resources, walls, bridges, tracks) are aligned to the grid: they SHALL NOT turn, and the panel SHALL NOT offer a facing for them. Keys SHALL NOT act on the selection while somebody types into a text field. The panel SHALL NOT offer values as editable that a map cannot hold.

#### Scenario: Facing
- **WHEN** a unit is turned in the panel or with R, and the map is saved and loaded again
- **THEN** the unit has the new facing and the panel shows it

#### Scenario: A field of units and crystals
- **WHEN** units, a resource and a bridge are selected together and R is pressed
- **THEN** only the units turn

#### Scenario: Player of an entity with a house
- **WHEN** an entity with `house_id = "GDI"` gets Player 1 in the panel, and house 1 is Nod
- **THEN** the map holds `player_id = 1` and `house_id = "Nod"`

#### Scenario: Player without a house
- **WHEN** an entity with a `house_id` gets a player whose index is no house
- **THEN** the map holds the new `player_id` and no `house_id`

#### Scenario: Current health
- **WHEN** the health of an entity is set to 10 in the panel, and the map is saved and loaded again
- **THEN** the entity has 10 of its full health

#### Scenario: Typed health without Enter
- **WHEN** a number is typed into the health field and the map is saved without pressing Enter
- **THEN** the saved map has this number

#### Scenario: Values of the type
- **WHEN** a structure with power, cost and tech level is selected
- **THEN** the panel shows these values and its maximum health, and none of them can be edited

#### Scenario: Typing with a selection
- **WHEN** the user types "r" into the search bar while a unit is selected and the pointer is over the map
- **THEN** the unit keeps its facing

### Requirement: Editor minimap shows entities
The minimap of the map editor SHALL show one dot per placed entity, in the color of its owner when its art takes the owner's color and in the color of its art otherwise. An entity whose art has no minimap color SHALL have no dot.

#### Scenario: Entities of two players
- **WHEN** a map has entities of two players
- **THEN** each has a dot in the color of its player

#### Scenario: Entity with a house only
- **WHEN** a map gives an entity a `house_id` and no `player_id`
- **THEN** its dot has the color of the player that the panel shows
