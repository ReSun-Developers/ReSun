## MODIFIED Requirements

### Requirement: HarvestComponent order targeter
HarvestComponent SHALL implement `get_order_for_target()`. When target has ResourceComponent and its category is among the harvestable categories, it SHALL return an OrderResult with cursor HARVEST, priority 20, and execute callback that calls `set_target_node(target)`. When target has DockHostComponent AND the target's owner exactly matches the harvester's owner (both valid ids), it SHALL return cursor ENTER, priority 15, and execute callback that calls `set_target_refinery(target)`. When the target dock host is foreign-owned or either side has an unset owner id (`< 0` or missing `StatsComponent`), get_order_for_target() SHALL return null so downstream order generators can resolve the order. A resource of another category SHALL yield null, and so SHALL a dock host whose `DockUnloadComponent` accepts none of the harvestable categories. The type of the building SHALL NOT matter, so a captured refinery can be ordered. An empty list on either side stands for every category. Harvesters do NOT have CombatComponent — the HARVEST/ENTER priority ordering is correct for harvester-only scenarios.

#### Scenario: Harvesting tiberium
- **WHEN** a harvester with cargo space available is selected and cursor is over a ResourceComponent entity
- **THEN** cursor SHALL be HARVEST and clicking SHALL call `set_target_node(target)`

#### Scenario: Full cargo
- **WHEN** a harvester with full cargo is selected and cursor is over a ResourceComponent entity
- **THEN** cursor SHALL be HARVEST and clicking SHALL call `set_target_node(target)` — the harvester walks to the tiberium cell first (authentic Tiberian Sun behavior), then routes to a refinery to unload; any in-flight dock SHALL be cancelled before the walk so the dock seek re-engages cleanly after arrival

#### Scenario: Docking at refinery
- **WHEN** a harvester is selected and cursor is over a same-owner DockHostComponent entity
- **THEN** cursor SHALL be ENTER and clicking SHALL call `set_target_refinery(target)`

#### Scenario: Enemy refinery produces no ENTER order
- **WHEN** a harvester is ordered onto a dock host owned by another player
- **THEN** get_order_for_target() SHALL return null and no ENTER order SHALL be issued

#### Scenario: No match
- **WHEN** target has neither ResourceComponent nor DockHostComponent
- **THEN** get_order_for_target() SHALL return null

#### Scenario: Resource that the harvester does not collect
- **WHEN** a weed eater is selected and the cursor is over tiberium, or a tiberium harvester and the cursor is over veins
- **THEN** get_order_for_target() SHALL return null

#### Scenario: Dock that does not take the load
- **WHEN** a weed eater is ordered to an own refinery, or a tiberium harvester to an own Tiberium Waste Facility
- **THEN** get_order_for_target() SHALL return null

#### Scenario: Captured refinery
- **WHEN** a GDI harvester is ordered to a Nod refinery of the same owner
- **THEN** cursor SHALL be ENTER

### Requirement: Unload credits the refinery owner
When `DockUnloadComponent` converts cargo into credits, it SHALL attribute the credits to the refinery building's owner (`StatsComponent.player_id` on the unload component's parent entity). The value of each resource SHALL go to the owner's storage of that resource's category; a type without a category is a category of its own, and one that the rules do not know counts as the primary category. Booking happens in whole credits; only what is left below one credit SHALL wait for the next load. The docker entity's owner SHALL NOT be consulted. When the refinery has no valid owner id (`< 0` or missing `StatsComponent`), no credits SHALL be granted.

#### Scenario: Harvester unloads at own refinery
- **WHEN** a player 1 harvester unloads cargo at a player 1 refinery
- **THEN** the credits SHALL be added to player 1's balance

#### Scenario: Credits never follow the docker
- **WHEN** a harvester owned by any player unloads at a refinery owned by player 2 (e.g. via a future legitimate path)
- **THEN** the credits SHALL be added to player 2's balance, not the harvester owner's and not the local player's

#### Scenario: Ownerless refinery pays nothing
- **WHEN** a docked docker unloads at a refinery without a valid owner id
- **THEN** no credits SHALL be added for any player

#### Scenario: Weeds are no credits
- **WHEN** a weed eater unloads 7 bales of veins at 10 a bale
- **THEN** the owner's `"weed"` storage SHALL rise by 70 and the balance in the HUD SHALL stay the same

#### Scenario: Mixed load
- **WHEN** a harvester unloads green tiberium and veins at a dock that accepts both
- **THEN** each SHALL be added to its own category

#### Scenario: Full load of tiberium
- **WHEN** a harvester unloads 28 bales of green tiberium at 25 a bale
- **THEN** the owner SHALL have 700 credits more as soon as the harvester is empty

#### Scenario: Facility lost while a weed eater unloads
- **WHEN** the waste facility is sold or destroyed in the middle of the unloading
- **THEN** the weeds booked so far and the rest of the load SHALL add up to the whole load, and the weed eater SHALL keep the rest until there is another facility

## ADDED Requirements

### Requirement: Weed eater harvests veins for the waste facility
The Nod weed eater SHALL collect only the category `"weed"`, carry 7 bales, and unload at the Tiberium Waste Facility, which SHALL accept only `"weed"`. The dock SHALL be the middle cell of the eastern column of the 3x3 foundation; that column SHALL be a drivable pad (bib), and the truck SHALL face east there. A cell of the `VEINS` overlay SHALL hold one bale of the resource type `vein`. Veins SHALL NOT spread on their own, nor make a tiberium tree seed tiberium around them.

#### Scenario: Whole round
- **WHEN** an empty weed eater stands near tiberium, veins farther away and an own waste facility
- **THEN** it collects 7 bales of veins, unloads them on the pad and goes back to the veins, and the tiberium stays untouched

#### Scenario: Tiberium harvester
- **WHEN** a tiberium harvester looks for a field and there are only veins
- **THEN** it collects nothing

#### Scenario: Veins next to a tiberium tree
- **WHEN** the growth system processes veins next to a tiberium tree
- **THEN** no new resource appears around them
