# terrain-modifiers Specification

## Purpose
Entities that change the ground instead of standing on it, such as pavement: which cells change, what it costs, how it is previewed, and what remains.

## Requirements

### Requirement: Terrain modifier data
An entity with `EntityData.to_land_type` set SHALL be a terrain modifier (TS `ToTile`): placing it changes the land type of its `foundation` cells to that LAT. `EntityData.validate()` SHALL report a `to_land_type` that is unknown or not a LAT, and SHALL NOT ask a terrain modifier for `strength`. No code SHALL depend on the id of a terrain modifier or on the land type it names.

#### Scenario: A mod adds its own
- **WHEN** an entity names the mod's own LAT in `to_land_type`
- **THEN** it can be placed and its cells get that LAT, without a change of code

#### Scenario: Not a LAT
- **WHEN** `to_land_type` is `water` or an unknown id
- **THEN** `validate()` reports it, and the entity cannot be placed and is not charged

### Requirement: No entity remains
Placing a terrain modifier SHALL create no entity: nothing to select, sell, repair or destroy, no occupied cell, no entry in the building registry or the prerequisites, and no ground to build next to. The heights of the terrain SHALL stay as they are. A placement SHALL count as built for mission triggers.

#### Scenario: Structure on pavement
- **WHEN** a structure is built on pavement and then sold
- **THEN** the pavement is still there and can be built on again

#### Scenario: No larger build area
- **WHEN** pavement is placed at the edge of the build area
- **THEN** no structure and no further pavement can be placed farther out than before

### Requirement: Cells that a terrain modifier changes
A terrain modifier SHALL change each foundation cell that has a LAT other than its own, on flat ground and on slopes, unless a structure (also a section of a laser fence, on or off), a bib, a resource or a bridge is on it or it lies outside the play area. Units SHALL NOT block a cell. The other foundation cells SHALL keep their ground. The placement SHALL be allowed when at least one cell changes and the foundation as a whole satisfies `adjacent`; it costs the full price however many cells change. Place-anywhere mode SHALL skip only the play area and `adjacent`.

#### Scenario: Beside water
- **WHEN** a 2x2 modifier is placed with one cell on water
- **THEN** the other three cells change, the water stays, and the full price is paid once

#### Scenario: Nothing to change
- **WHEN** every foundation cell is water or already has the land type
- **THEN** the placement is refused, nothing is paid and a produced modifier stays ready

#### Scenario: Slope
- **WHEN** a modifier is placed on a slope that no structure could stand on
- **THEN** the cells change and their heights do not

### Requirement: Payment of a terrain modifier
A terrain modifier SHALL be produced, paid and cancelled like a structure. Placing it SHALL use up its ready entry, so that no refund is left. One that is not paid through production SHALL be charged when it is placed.

#### Scenario: Produced modifier
- **WHEN** a produced modifier is placed and its cameo is then right-clicked
- **THEN** its price was paid exactly once and nothing is refunded

### Requirement: Preview of a terrain modifier
In build mode the marked cells SHALL be the whole preview, without a ghost. A cell under the pointer that the player has explored SHALL be green only when a click changes it, and all SHALL be red when the position is out of reach. A cell under the shroud SHALL be shown as free, so the preview gives away no hidden structure, resource or ground.

#### Scenario: Partly blocked
- **WHEN** one of four foundation cells is water and the others are free
- **THEN** the water cell is red and the other three are green

#### Scenario: Under the shroud
- **WHEN** a structure of another player and tiberium lie under the shroud below the pointer
- **THEN** their cells are green like the others, and a click leaves them unchanged

#### Scenario: Too far from the base
- **WHEN** the foundation is farther from the base than `adjacent` allows
- **THEN** all its cells are red

### Requirement: Pavement of Tiberian Sun
`GDI_PAVEMENT` SHALL carry the original's values (`[GAPAVE]`): cost 75, tech level 6, foundation 4x4, `adjacent` 3, for GDI and Nod, with the barracks of either side as prerequisite. On pavement, ground units SHALL move as fast as on a road, no resource SHALL start to grow, and subterranean units SHALL neither dig in nor come up.

#### Scenario: Nod builds pavement
- **WHEN** a player at tech level 6 has a Hand of Nod and no GDI Barracks
- **THEN** pavement is offered
