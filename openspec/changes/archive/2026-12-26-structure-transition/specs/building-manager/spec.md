## MODIFIED Requirements

### Requirement: Uniform building registration

Every building that enters the world — runtime-placed, map-loaded, or deployed — SHALL be registered once into the building registry, into `PrerequisiteSystem` counts for its owner, and to its `HealthComponent.health_zero` death cleanup. The registry entry SHALL store the bib-excluded occupied cells (`FoundationComponent.occupied_cells`). Registration SHALL be scoped to the building's own owning player (read from its `StatsComponent`), never the local player, and SHALL be triggered by the spawn seam rather than by each placement caller, so map-loaded and deployed buildings register identically to runtime placements. A structure that unfolds after a deploy SHALL be added to the `PrerequisiteSystem` counts only when it is unfolded, and SHALL NOT be subtracted when it is destroyed before that.

#### Scenario: Runtime building registers
- **WHEN** a building is placed through build mode
- **THEN** it is added to the building registry, counted for its owner's prerequisites, and wired to death cleanup

#### Scenario: Map-loaded building registers
- **WHEN** a building is loaded from a map for a given owner
- **THEN** it is added to the building registry and counted for that owner's prerequisites, exactly as a runtime placement

#### Scenario: Deployed building registers
- **WHEN** a unit deploys into a building
- **THEN** the deployed building is registered once and wired to death cleanup, with no duplicate foundation registration

#### Scenario: Registry stores bib-excluded cells
- **WHEN** a building with bib cells is registered
- **THEN** its registry entry lists the foundation cells excluding the bib cells

#### Scenario: Prerequisites are owner-scoped
- **WHEN** an enemy building is registered
- **THEN** its prerequisite count is attributed to the enemy owner, not the local player

#### Scenario: Death unregisters
- **WHEN** a registered building reaches zero health
- **THEN** it is removed from the building registry and its owner's prerequisite counts

#### Scenario: Unfolding building registers
- **WHEN** a unit deploys into a building
- **THEN** the building is in the registry and wired to death cleanup at once, and counts for prerequisites when it is unfolded

### Requirement: Building sell
`sell_building(building_node)` SHALL refund, to the building's owning player, the building's cost multiplied by `refund_percent` from the active `GlobalRules` (default 0.5), credited as free credits with the active resource category; SHALL unregister the building from `PrerequisiteSystem` for that owner and remove its registry entry; SHALL deselect the building; SHALL emit `building_sold`; and SHALL free the node. Occupancy cells SHALL be unregistered by the building's world-exit lifecycle. Selling SHALL be refused unless the acting player owns the building. A building with a usable `BUILDUP` clip SHALL fold up first; without one the sale SHALL commit at once. `sell_building` SHALL return true when the sale is accepted, and all of the above except the ownership check SHALL happen when the building is folded up. `sell_building` SHALL return false while the building unfolds or folds up, and the sell cursor SHALL show it as blocked. A pre-placed building owned by a real player SHALL be sellable by that owner.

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
