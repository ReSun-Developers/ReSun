## MODIFIED Requirements

### Requirement: Building sell
`sell_building(building_node)` SHALL refund, to the building's owning player, the building's cost multiplied by `refund_percent` from the active `GlobalRules` (default 0.5), credited as free credits with the active resource category; SHALL unregister the building from `PrerequisiteSystem` for that owner and remove its registry entry; SHALL deselect the building; SHALL emit `building_sold`; and SHALL free the node. Occupancy cells SHALL be unregistered by the building's world-exit lifecycle. Selling SHALL be refused unless the acting player owns the building. A building with a usable `SELL` or `BUILDUP` clip SHALL fold up first (see `deploy-undeploy`); without one the sale SHALL commit at once. `sell_building` SHALL return true when the sale is accepted, and all of the above except the ownership check SHALL happen when the building is folded up. `sell_building` SHALL return false while the building unfolds or folds up, and the sell cursor SHALL show it as blocked. While the building has upgrades, a sale SHALL instead take out the newest one, refund its cost multiplied by `refund_percent`, and leave the building in place. A pre-placed building owned by a real player SHALL be sellable by that owner.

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

#### Scenario: Building with a SELL clip
- **WHEN** a building with a 3 s `SELL` clip and cost 100 is sold
- **THEN** the balance is unchanged for 90 ticks, and 50 credits are added once at the end
