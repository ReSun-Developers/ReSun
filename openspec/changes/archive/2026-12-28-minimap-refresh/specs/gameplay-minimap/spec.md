## MODIFIED Requirements

### Requirement: Overlay and fog bake at low frequency

The minimap SHALL refresh its entities, overlay objects, and fog state at a fixed low frequency, reusing the terrain bake as the base layer. On each refresh the minimap SHALL compose, for every in-diamond cell, the terrain color multiplied by the local player's fog factor from `ShroudSystem`: shroud cells SHALL be black, explored-but-not-visible cells SHALL be dimmed, and visible cells SHALL be shown at full terrain brightness. Entities in the `entities` group and resource/overlay objects carrying a `ResourceComponent` SHALL be drawn as dots colored by their minimap color: `ArtData.minimap_color` for entities with art, falling back to the resource type's color for resource overlays that carry no art (tiberium crystals). Each dot SHALL be sized by the entity's footprint: an entity with a `FoundationComponent` SHALL cover one texel per foundation cell, and all other entities SHALL cover a single texel. An entity or overlay object SHALL be omitted when its cell is shrouded, dimmed when its cell is in fog, and drawn at full color when its cell is visible. The refresh SHALL honor the `shroud_enabled` and `fog_of_war` rules toggles consistently with the world fog rendering. A refresh SHALL compute the ground color only of cells whose shroud state or land type changed since the last one; all cells SHALL be computed only when the terrain is baked, a toggle is switched, or the local player's team changes. A newly baked terrain SHALL be shown under the player's shroud and fog from its first frame.

#### Scenario: Shrouded cells are black

- **WHEN** a cell has never been explored by the local player
- **THEN** its minimap texel is black on the next refresh

#### Scenario: Explored cells are dimmed, visible cells are bright

- **WHEN** a cell has been explored but is not currently visible, and an adjacent cell is currently visible
- **THEN** the explored cell is dimmed and the visible cell is drawn at full terrain brightness

#### Scenario: Entities are fog-gated

- **WHEN** an entity's cell is shrouded for the local player
- **THEN** the entity is not drawn on the minimap; when its cell is in fog it is drawn dimmed, and when visible it is drawn at full color

#### Scenario: Overlay objects are included

- **WHEN** a resource or overlay object with a `ResourceComponent` is revealed to the local player
- **THEN** it is drawn on the minimap using its minimap color (`ArtData.minimap_color`, or the resource type color when the overlay carries no art)

#### Scenario: Footprint sizes the dot

- **WHEN** a building with a multi-cell foundation is revealed to the local player
- **THEN** its minimap dot covers one texel per foundation cell, while a unit covers a single texel

#### Scenario: Fog toggles are honored

- **WHEN** `shroud_enabled` is false, or `fog_of_war` is false
- **THEN** the minimap's fog composition matches the world fog rendering for those toggle states

#### Scenario: Unchanged cells are left alone

- **WHEN** a unit reveals a few cells and the minimap refreshes
- **THEN** the ground color of only these cells is computed, whatever the size of the map

#### Scenario: Changes since the last shroud tick are shown

- **WHEN** a cell is revealed and the minimap refreshes before the next resolve tick of `ShroudSystem`
- **THEN** the cell is shown as visible with that refresh

#### Scenario: New map starts under its shroud

- **WHEN** a new terrain grid has been baked and radar is available
- **THEN** cells the player has not explored are black before the first periodic refresh
