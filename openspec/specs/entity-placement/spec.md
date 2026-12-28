# entity-placement Specification

## Purpose

The MapEditor's entity browser and placement tool: filter and search buildable entities by category, pick the owning player and house, preview a translucent ghost at the cursor, and stamp entities onto cells with the metadata needed to serialize them back to the map JSON.

## Requirements

### Requirement: Entity type selection
The MapEditor SHALL provide an entity browser panel listing all buildable entities from `EntityFactory.get_all_by_type()`. Entities SHALL be filterable by category (Buildings, Infantry, Vehicles, Aircraft, Naval) and searchable by name or ID.

#### Scenario: Entity list populated
- **WHEN** the MapEditor opens
- **THEN** the entity browser lists all entities with `buildable == true` from EntityFactory

#### Scenario: Category filter
- **WHEN** user selects "Buildings" category tab
- **THEN** only entities with `entity_type == BUILDING` are shown

#### Scenario: Search filter
- **WHEN** user types "barr" in search bar
- **THEN** only entities matching "barr" in name or ID are shown

#### Scenario: Toggle placement mode
- **WHEN** user clicks an entity in the list
- **THEN** placement mode activates for that entity type
- **AND** clicking the same entity again deselects it

### Requirement: Player assignment
The entity browser SHALL provide a player/owner dropdown populated from PlayerManager. Each placed entity SHALL store `player_id` in its metadata.

#### Scenario: Player dropdown populated
- **WHEN** the entity browser opens
- **THEN** the player dropdown shows all players from PlayerManager

#### Scenario: Default player
- **WHEN** no player is selected
- **THEN** defaults to Player 0

#### Scenario: Place entity with player
- **WHEN** user selects Player 1 and places an entity
- **THEN** the entity's `player_id` metadata is set to 1

### Requirement: Entity house assignment
The entity placer SHALL accept a selected house id and SHALL record it as `house_id` in a placed entity's metadata when one is selected. When no house is selected, placement SHALL keep the legacy `player_id`-only metadata unchanged.

#### Scenario: Place with a house
- **WHEN** a house is selected and an entity is placed
- **THEN** the entity's metadata includes `house_id` for that house

#### Scenario: Place without a house
- **WHEN** no house is selected and an entity is placed
- **THEN** the entity's metadata has no `house_id` and retains its `player_id`

### Requirement: Entity placement
Clicking a map cell SHALL place the selected entity at that cell through the `EntityFactory` spawn seam. Single-cell entities are centered on the cell. Multi-cell entities (buildings) use foundation-aware positioning. Editor stamps SHALL be detached so they do not register occupancy in the live world. A terrain modifier SHALL paint its foundation cells and leave no entity; the map file keeps them as land types.

#### Scenario: Place single-cell entity
- **WHEN** user clicks cell (5, 3) with an infantry entity selected
- **THEN** entity is created at cell center (5, 3)

#### Scenario: Place multi-cell building
- **WHEN** user clicks cell (5, 3) with a 2×2 building selected
- **THEN** building is positioned via `_cell_origin_world_pos()` to account for foundation footprint

#### Scenario: Editor stamp does not pollute occupancy
- **WHEN** a building is stamped onto a cell in the editor
- **THEN** no occupancy cells are registered in the live SpatialHash

#### Scenario: Cannot place on occupied cell
- **WHEN** user clicks a cell already occupied by another entity
- **THEN** placement is rejected, no entity is created

#### Scenario: Right-click cancels
- **WHEN** user right-clicks during placement mode
- **THEN** placement mode exits, no entity is placed

#### Scenario: Place pavement in the editor
- **WHEN** user clicks a cell with a terrain modifier selected
- **THEN** its foundation cells get the land type and nothing is added to the entity list

### Requirement: Preview ghost
A 50% opacity preview entity SHALL follow the cursor before placement. The preview SHALL be spawned detached and SHALL use `_set_preview_transparency()` to apply alpha to all MeshInstance3D nodes. A detached preview SHALL register no occupancy and join no gameplay groups.

#### Scenario: Preview follows cursor
- **WHEN** placement mode is active
- **THEN** a semi-transparent entity follows the mouse cursor

#### Scenario: Preview registers nothing
- **WHEN** a building preview is active
- **THEN** its footprint is not registered in SpatialHash

#### Scenario: Preview hidden during height painting
- **WHEN** the MapEditor tool is not PLACE_ENTITY
- **THEN** the preview is hidden

#### Scenario: Preview removed on exit
- **WHEN** placement mode exits
- **THEN** the preview node is removed from the scene tree

### Requirement: Data persistence
Placed entities SHALL be stored in `_painted_entities` dictionary with key format `"x,y"` (cell coordinates). Value is `{"node": Node3D, "data": Dictionary}` containing `id`, `player_id`, an optional `house_id`, and optional overrides.

#### Scenario: Entity stored on placement
- **WHEN** entity is placed at cell (15, 20)
- **THEN** `_painted_entities["15,20"]` contains the entity node and metadata

#### Scenario: Entity metadata includes player_id
- **WHEN** entity is placed for Player 1
- **THEN** metadata `data.player_id` is 1

#### Scenario: Entity metadata includes house_id
- **WHEN** entity is placed with house `Nod` selected
- **THEN** metadata `data.house_id` is `"Nod"`

### Requirement: Save includes player_id
Map save JSON SHALL include `player_id` field in each entity entry. When an entity carries a `house_id`, the saved entry SHALL include it and SHALL keep the legacy `player_id` in sync by writing the house's index when no explicit `player_id` is present. Load SHALL restore entity with correct player assignment. Existing maps without `player_id` default to Player 0.

#### Scenario: Save with player_id
- **WHEN** map is saved with entities for Player 1
- **THEN** JSON contains `"player_id": 1` in entity entries

#### Scenario: Save writes house_id and alias
- **WHEN** an entity carrying `house_id = "Nod"` and no explicit `player_id` is saved
- **THEN** the JSON entry contains `"house_id": "Nod"` and `"player_id": 1`

#### Scenario: Explicit player_id is preserved
- **WHEN** an entity carries both `house_id` and an explicit `player_id`
- **THEN** the saved `player_id` is the explicit value, not the house index

#### Scenario: Load with player_id
- **WHEN** map JSON has `"player_id": 1` on an entity
- **THEN** entity is created with `player_id == 1`

#### Scenario: Backward compatibility
- **WHEN** map JSON has no `player_id` field on an entity
- **THEN** entity defaults to `player_id == 0`

### Requirement: Occupied cell check
Placement SHALL be rejected if the target cell is already in `_painted_entities`. This prevents stacking entities on the same cell.

#### Scenario: Cell occupied
- **WHEN** `_painted_entities` has entry for cell (5, 3)
- **THEN** placing another entity at (5, 3) is rejected

#### Scenario: Cell free
- **WHEN** `_painted_entities` has no entry for cell (5, 3)
- **THEN** placing an entity at (5, 3) succeeds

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
