## MODIFIED Requirements

### Requirement: Placement validation

`can_place(building_type, origin_cell)` SHALL check every foundation cell for map bounds and play-area bounds, SHALL delegate cell availability and terrain height variation to `FoundationComponent.footprint_buildable(building_type.foundation, origin_cell)`, and SHALL enforce the adjacency requirement `building_type.adjacent`. The adjacency requirement SHALL measure the number of empty cells between the new footprint and existing friendly footprints (Chebyshev, nearest cells): a building with `adjacent = N > 0` SHALL be placeable when and only when some friendly occupied cell lies within Chebyshev distance `N + 1` of some footprint cell (gap `<= N`). This diverges from Tiberian Sun, where `Adjacent = 0` means must-touch and negative values disable placement — in this remake `adjacent <= 0` SHALL mean no requirement (relied on by construction yard placement). Under debug place-anywhere mode only the map-bounds check applies.

For an upgrade, `can_place` SHALL instead be true only when `origin_cell` is in the footprint of a structure that takes it (see `building-upgrades`), with or without the place-anywhere mode. While an upgrade is being placed, the pointer SHALL pick the structure it is on before the ground behind it, only the footprints of fitting hosts SHALL be marked, and the preview SHALL stand in the slot the upgrade would get.

#### Scenario: Valid placement
- **WHEN** all foundation cells are free, in bounds, height variation is within limit, and any adjacency requirement is satisfied
- **THEN** `can_place()` returns true

#### Scenario: Cell occupied by building
- **WHEN** any foundation cell overlaps an existing building's footprint
- **THEN** `can_place()` returns false

#### Scenario: Cell has resource
- **WHEN** any foundation cell contains a resource entity
- **THEN** `can_place()` returns false

#### Scenario: Height variation too steep
- **WHEN** max height - min height across foundation cells exceeds `TerrainSystem.HEIGHT_STEP`
- **THEN** `can_place()` returns false

#### Scenario: Adjacency gap exceeds requirement
- **WHEN** `building_type.adjacent = N > 0` and no friendly building has an occupied cell within Chebyshev distance `N + 1` of any footprint cell (every friendly footprint is more than `N` empty cells away)
- **THEN** `can_place()` returns false

#### Scenario: Adjacency gap within requirement
- **WHEN** `building_type.adjacent = N > 0` and a friendly building has an occupied cell at Chebyshev distance `d` from some footprint cell with `d - 1 <= N` (touching, `d = 1`, always qualifies)
- **THEN** the adjacency check passes

#### Scenario: Adjacent = 2 boundary
- **WHEN** `building_type.adjacent = 2` and the nearest friendly occupied cell is exactly 3 cells (2-cell gap) from the nearest footprint cell
- **THEN** the adjacency check passes
- **WHEN** the nearest friendly occupied cell is exactly 4 cells (3-cell gap) away
- **THEN** the adjacency check fails

#### Scenario: No adjacency requirement
- **WHEN** `building_type.adjacent <= 0`
- **THEN** the adjacency check always passes

#### Scenario: Debug place-anywhere mode
- **WHEN** `Cheats.place_anywhere == true`
- **THEN** only bounds check is enforced, cell/height/adjacency checks are skipped

#### Scenario: Upgrade in place-anywhere mode
- **WHEN** `Cheats.place_anywhere == true` and an upgrade is placed on free ground
- **THEN** `can_place()` returns false

### Requirement: Building sell
`sell_building(building_node)` SHALL refund, to the building's owning player, the building's cost multiplied by `refund_percent` from the active `GlobalRules` (default 0.5), credited as free credits with the active resource category; SHALL unregister the building from `PrerequisiteSystem` for that owner and remove its registry entry; SHALL deselect the building; SHALL emit `building_sold`; and SHALL free the node. Occupancy cells SHALL be unregistered by the building's world-exit lifecycle. Selling SHALL be refused unless the acting player owns the building. A building with a usable `BUILDUP` clip SHALL fold up first; without one the sale SHALL commit at once. `sell_building` SHALL return true when the sale is accepted, and all of the above except the ownership check SHALL happen when the building is folded up. `sell_building` SHALL return false while the building unfolds or folds up, and the sell cursor SHALL show it as blocked. While the building has upgrades, a sale SHALL instead take out the newest one, refund its cost multiplied by `refund_percent`, and leave the building in place. A pre-placed building owned by a real player SHALL be sellable by that owner.

#### Scenario: Sell building
- **WHEN** `sell_building(building)` is called by its owner on a placed building whose cost is 100, with active rules `refund_percent = 0.5`
- **THEN** 50 credits are added to the owning player's free credits
- **AND** building is removed from game

#### Scenario: Sell building honors tuned refund_percent
- **WHEN** `sell_building(building)` is called by its owner on a placed building whose cost is 100, with active rules `refund_percent = 0.25`
- **THEN** 25 credits are added to the owning player's free credits

#### Scenario: Sell pre-placed building to its owner
- **WHEN** `sell_building(building)` is called on a map-loaded building owned by the acting player, player 2
- **THEN** the refund is credited to player 2, and the building is unregistered from player 2's prerequisites

#### Scenario: Enemy building is not sellable
- **WHEN** the sell order is issued against a building owned by another player
- **THEN** the sale is refused and no credits are exchanged

#### Scenario: Sell building not found
- **WHEN** `sell_building(node)` is called on a node not in the buildings list
- **THEN** returns false

#### Scenario: Building with a BUILDUP clip
- **WHEN** a building with a `BUILDUP` clip and cost 100 is sold
- **THEN** the balance is unchanged while it folds up, and 50 credits are added once when it is folded up

#### Scenario: Second sale
- **WHEN** `sell_building` is called again while the building folds up
- **THEN** it returns false and the refund is paid once

#### Scenario: Sale during the placement buildup
- **WHEN** a building is sold while its placement buildup plays
- **THEN** the sale is accepted, and commits after the full length of the clip

#### Scenario: Building with upgrades
- **WHEN** a power plant with two turbines is sold three times
- **THEN** the first two sales each refund one turbine, and the third sells the plant
