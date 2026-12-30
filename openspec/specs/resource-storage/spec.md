# resource-storage Specification

## Purpose

Per-player per-category resource storage, capacity, and HUD storage display.

## Requirements

### Requirement: Per-player per-category resource storage
The system SHALL track each player's **stored** resource value per resource category (e.g. `"tiberium"`, `"weed"`) on their `PlayerData` as the single source of truth for storage. Harvest dumps and production-cancel refunds SHALL increase the category's stored value; spending SHALL decrease it (stored first). Free credits (starting credits, crate bonuses, debug money, sell refunds) SHALL be tracked separately and never count toward storage.

#### Scenario: Harvest dump stores into the tiberium category
- **WHEN** a harvester unloads at a refinery and `EconomyManager.add(player_id, 500, "harvest")` is called
- **THEN** the player's stored value for the `"tiberium"` category increases by 500

#### Scenario: Free credits do not store
- **WHEN** `EconomyManager.add(player_id, 1000, "crate", "tiberium", true)` is called
- **THEN** the player's stored tiberium value is unchanged and `get_balance(player_id, "tiberium")` returns 0

#### Scenario: Deduct draws from a specific category
- **WHEN** `EconomyManager.deduct(player_id, 300, "build", "tiberium")` is called with sufficient balance
- **THEN** the player's stored value for the `"tiberium"` category decreases by 300 (stored drained before free)

### Requirement: Displayable balance excludes hidden groups
The system SHALL expose a displayable balance — free credits plus the sum of stored values across categories flagged `display_in_hud = true` — as the value used for the HUD credit counter and build affordability. Categories flagged `display_in_hud = false` (e.g. the `"weed"` vein category) SHALL never appear in the HUD credits or build-menu prices.

#### Scenario: Hidden vein group excluded from balance
- **WHEN** a player has 500 stored in `"tiberium"` (displayable) and 100 stored in `"weed"` (not displayable) and no free credits
- **THEN** `EconomyManager.get_balance(player_id)` returns 500 and the build menu treats the player as having 500 credits

#### Scenario: Category balance still reachable directly
- **WHEN** a caller queries `EconomyManager.get_balance(player_id, "weed")`
- **THEN** it returns the hidden category's stored value (100) even though it is excluded from the displayable total

### Requirement: Per-category storage capacity
The system SHALL provide a storage capacity per resource category via `EconomyManager.get_storage_capacity(player_id, category)`. Capacity SHALL be computed per player as the sum of `EntityData.storage_capacity[category]` across that player's owned buildings (each owned building instance contributes its declared share for the category). A player with no owned buildings SHALL have capacity 0 for every category, and a category absent from every owned building's `storage_capacity` SHALL return 0. Capacity drives the storage bar denominator and the displayable fill ratio; free credits never count toward it. Enforcement of the cap on the stored value (harvester wait-at-full-storage, no deposit past capacity) is deferred.

#### Scenario: Refinery contributes its declared capacity
- **WHEN** a player owns one building whose `EntityData.storage_capacity` declares `{"tiberium": 2000}` and `EconomyManager.get_storage_capacity(player_id, "tiberium")` is called
- **THEN** it returns 2000

#### Scenario: Capacity sums across owned buildings
- **WHEN** a player owns two buildings that each declare `{"tiberium": 2000}` for the tiberium category
- **THEN** `EconomyManager.get_storage_capacity(player_id, "tiberium")` returns 4000

#### Scenario: No owned buildings means no capacity
- **WHEN** a player owns no buildings and `EconomyManager.get_storage_capacity(player_id, "tiberium")` is called
- **THEN** it returns 0

#### Scenario: Capacity is per player
- **WHEN** player A owns a storage building and player B owns none
- **THEN** `get_storage_capacity(A, "tiberium")` is greater than `get_storage_capacity(B, "tiberium")`

#### Scenario: Unknown category capacity
- **WHEN** a player's owned buildings declare no capacity for category `"weed"` and `EconomyManager.get_storage_capacity(player_id, "weed")` is called
- **THEN** it returns 0

#### Scenario: Capacity drops when a storage building is lost
- **WHEN** a player owns one building declaring `{"tiberium": 2000}` and that building is unregistered (sold, destroyed, or undeployed)
- **THEN** `EconomyManager.get_storage_capacity(player_id, "tiberium")` returns 0

### Requirement: Refinery storage pips visualization
The system SHALL draw a storage bar on selected or hovered refinery buildings. The bar SHALL be a full-width segmented bar running along the building's bottom/south edge (max Z), spanning its x-width, one cube tall with a segmented grid like the building health bar, filled in the tiberium resource color to the ratio of the building owner's **stored** tiberium value over the tiberium capacity. Free credits (starting credits, crates, sell refunds) SHALL NOT count toward the bar. The bar SHALL update as the stored balance changes.

#### Scenario: Refinery shows storage bar on selection
- **WHEN** a building with `EntityData.refinery = true` is selected and its owner has 500 of 2000 tiberium stored
- **THEN** a full-width bar appears along the building's bottom/south edge, drawn to 25% fill in the tiberium color

#### Scenario: Storage bar reflects stored balance change
- **WHEN** the same selected refinery's owner harvests 500 more tiberium (stored now 1000)
- **THEN** the bar fill increases to 50%

#### Scenario: Free credits do not fill the storage bar
- **WHEN** the selected refinery's owner has 1000 free credits and 0 stored tiberium
- **THEN** the bar fill is 0% (free credits do not count toward storage)

#### Scenario: Non-refinery buildings show no storage bar
- **WHEN** a selected building does not have `EntityData.refinery = true`
- **THEN** no storage bar is drawn for it

#### Scenario: No bar when capacity is unavailable
- **WHEN** a selected refinery has an owner with `player_id < 0` (map editor) or the tiberium capacity is 0
- **THEN** no storage bar is drawn and no division-by-zero occurs

### Requirement: Refinery data declares storage capability
The GDI and Nod refinery `EntityData` resources SHALL set `refinery = true` and declare `storage_capacity` for the tiberium category (2000).

#### Scenario: GDI refinery declares capability
- **WHEN** the `gdi_refinery.tres` entity data is loaded
- **THEN** `refinery` is `true` and `storage_capacity["tiberium"]` is 2000

#### Scenario: Nod refinery declares capability
- **WHEN** the `nod_refinery.tres` entity data is loaded
- **THEN** `refinery` is `true` and `storage_capacity["tiberium"]` is 2000

### Requirement: Storage HUD uses the active primary category
The selected-entity storage display and the default economy category SHALL use `GlobalRules.primary_resource_category`, not the `"tiberium"` literal. `EconomyManager` SHALL resolve its default category from the active rules, falling back to the last-known category when no rules are active.

#### Scenario: TS primary category
- **WHEN** the active rules set `primary_resource_category = "tiberium"`
- **THEN** the storage bar reads the player's `"tiberium"` balance

#### Scenario: RA2 primary category
- **WHEN** the active rules set `primary_resource_category = "ore"`
- **THEN** the storage bar reads the player's `"ore"` balance and credit updates for `"ore"` refresh it

#### Scenario: Debug credit grant
- **WHEN** the debug menu grants credits
- **THEN** the balance is tagged with the active primary category

### Requirement: Silos show the fill level
A structure whose art has a `FILL` clip SHALL show the fill level of its owner's storage: stored value divided by capacity, from 0 to 1, in the first category of its own `EntityData.storage_capacity`, or in the primary category without one. Free credits SHALL NOT count, and without any capacity the level SHALL be 0. All such structures of a player SHALL show the same level. The level SHALL follow deposits, spending, storage buildings that come or go, and a change of the owner, and SHALL move there at a speed of 1 second from empty to full. A structure SHALL show the present level at once when it appears. While the level does not change, it SHALL cause no work per frame.

#### Scenario: Deposit
- **WHEN** a player whose only storage is one silo has 750 stored
- **THEN** the silo shows half of its clip

#### Scenario: More room
- **WHEN** the player builds a refinery
- **THEN** the level of every silo falls, because the same amount fills less of the capacity

#### Scenario: Other owner
- **WHEN** a silo gets another owner
- **THEN** it shows the level of that player

#### Scenario: Nothing changes
- **WHEN** the level has been reached
- **THEN** the silo does nothing until the next change

### Requirement: Silo data declares storage capability
The GDI and Nod silo `EntityData` resources SHALL declare `storage_capacity` for the tiberium category (1500).

#### Scenario: Shipped silos
- **WHEN** the silo entity data is loaded
- **THEN** `storage_capacity["tiberium"]` is 1500

### Requirement: Waste facility data declares weed storage
The Tiberium Waste Facility `EntityData` SHALL declare `storage_capacity` for the `"weed"` category (560: the 56 bales of the original's `WeedCapacity` at the value of `vein.tres`) and none for tiberium.

#### Scenario: Shipped facility
- **WHEN** a player owns one Tiberium Waste Facility and no other storage
- **THEN** `EconomyManager.get_storage_capacity(player_id, "weed")` returns 560 and the capacity for `"tiberium"` is 0
