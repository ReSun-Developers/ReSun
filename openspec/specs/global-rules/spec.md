# global-rules Specification

## Purpose

GlobalRules holds per-game numeric and behavioral values, registries, and lookup helpers.
## Requirements
### Requirement: GlobalRules resource
The system SHALL provide a `GlobalRules.gd` resource class containing all default game values from rules.ini [General] section. GlobalRules SHALL be stored per game as `res://games/<id>/global_rules.tres` (for Tiberian Sun: `res://games/ts/global_rules.tres`), referenced by that game's GameDefinition. The active instance SHALL be resolved through GameContext (see game-context spec).

#### Scenario: Load global rules
- **WHEN** the game starts with the default game
- **THEN** GlobalRules is loaded from the active game's definition with default values (veteran_ratio=10.0, build_speed=0.8, refund_percent=0.5, etc.)

### Requirement: Armor type database
GlobalRules SHALL contain `armor_types: Dictionary` mapping armor type id strings to `ArmorType` resources. The dictionary SHALL be customizable — unlimited armor types can be added by registering new ArmorType `.tres` files.

#### Scenario: Default armor types
- **WHEN** GlobalRules is loaded
- **THEN** `armor_types` contains ArmorType entries for "none", "wood", "light", "heavy", and "concrete"

#### Scenario: Custom armor type
- **WHEN** a mod adds a "flak" ArmorType and registers it in `armor_types`
- **THEN** entities with `armor = "flak"` can be looked up via `get_armor_type("flak")`

#### Scenario: Armor lookup
- **WHEN** damage is dealt to an entity with `armor = "heavy"`
- **THEN** the system resolves the warhead's multiplier for "heavy" and applies it to the damage calculation (see combat-firing spec)

### Requirement: Warhead definitions
GlobalRules SHALL contain `warheads: Dictionary` mapping warhead id strings to `WarheadData` resources, and SHALL expose `get_warhead(id: String) -> WarheadData`. Warheads define per-armor damage multipliers and effects.

#### Scenario: Warhead registry lookup
- **WHEN** `get_warhead("SA")` is called on a loaded GlobalRules
- **THEN** it returns the WarheadData for the small-arms warhead

#### Scenario: Unknown warhead lookup
- **WHEN** `get_warhead("UnknownWH")` is called
- **THEN** it returns `null`

#### Scenario: Warhead damage modification
- **WHEN** a weapon with `warhead = "HE"` fires at an entity
- **THEN** the HE warhead's per-armor multiplier is applied to the base damage

### Requirement: Veterancy multipliers
GlobalRules SHALL contain veterancy bonus fractions per level (`veteran_combat`, `veteran_speed`, `veteran_sight`, `veteran_armor`, `veteran_rof`) and SHALL expose a multiplier accessor for each: `get_veteran_combat_multiplier(level)`, `get_veteran_speed_multiplier(level)`, `get_veteran_sight_multiplier(level)`, `get_veteran_armor_multiplier(level)` and `get_veteran_rof_multiplier(level)`. Each accessor SHALL return `1.0 + fraction * clamp(level, 0, veteran_cap)`, and the armor accessor SHALL negate its fraction so it reduces incoming damage. A `veteran_sight` of `0.0` SHALL resolve to a neutral `1.0` multiplier.

#### Scenario: Veteran combat bonus
- **WHEN** a unit reaches veteran status
- **THEN** its combat damage is increased by `veteran_combat` multiplier (default 0.25 = 25% bonus)

#### Scenario: Veteran sight bonus
- **WHEN** `get_veteran_sight_multiplier(1)` is called with `veteran_sight = 0.25`
- **THEN** it returns 1.25

#### Scenario: Neutral sight default
- **WHEN** `get_veteran_sight_multiplier(2)` is called with `veteran_sight = 0.0`
- **THEN** it returns 1.0

#### Scenario: Veteran ROF bonus
- **WHEN** `get_veteran_rof_multiplier(1)` is called with `veteran_rof = 0.20`
- **THEN** it returns 1.20, used as a divisor on reload delay

#### Scenario: Level clamped to cap
- **WHEN** `get_veteran_combat_multiplier(9)` is called with `veteran_cap = 2`
- **THEN** it treats the level as 2

### Requirement: Production constants
GlobalRules SHALL contain production constants (multiple factory bonus, min production speed, max queued objects).

#### Scenario: Multiple factory bonus
- **WHEN** a player has 2 war factories
- **THEN** production speed is multiplied by `multiple_factory` coefficient (default 0.5 per extra factory)

### Requirement: Starting credits constant
GlobalRules SHALL contain `starting_credits: int` for the default credit balance at game start.

#### Scenario: Skirmish starting credits
- **WHEN** GlobalRules is loaded with `starting_credits = 0`
- **THEN** players start with 0 credits (skirmish default)

#### Scenario: Campaign starting credits
- **WHEN** a mission overrides `starting_credits = 2000`
- **THEN** the player starts that mission with 2000 credits

### Requirement: Resource type registry
GlobalRules SHALL contain `resource_types: Dictionary` mapping resource type IDs to ResourceType resources. This replaces the legacy `tiberium_value` field.

#### Scenario: Default resource types
- **WHEN** GlobalRules is loaded
- **THEN** `resource_types` contains entries for "tiberium", "tiberium_green", "tiberium_blue", "tiberium_red", and "vein"

#### Scenario: Get resource type by ID
- **WHEN** `GlobalRules.get_resource_type("tiberium_green")` is called
- **THEN** it returns the ResourceType for tiberium_green

#### Scenario: Get resource category
- **WHEN** `GlobalRules.get_resource_category("tiberium_green")` is called
- **THEN** it returns "tiberium" (the parent category)

#### Scenario: Get sub-types
- **WHEN** `GlobalRules.get_subtypes("tiberium")` is called
- **THEN** it returns an array of IDs for all resource types where `category == "tiberium"` or `parent_type == "tiberium"`

### Requirement: Harvester fill rate constant
GlobalRules SHALL contain `harvester_fill_rate: float` defining resource units collected per second from a node.

#### Scenario: Default fill rate
- **WHEN** GlobalRules is loaded with `harvester_fill_rate = 2.0`
- **THEN** a harvester collects 2 resource units per second from a node

### Requirement: Resource growth constants
GlobalRules SHALL contain resource growth configuration fields for the ResourceGrowthSystem autoload.

#### Scenario: Tree growth rate
- **WHEN** GlobalRules is loaded with `tree_growth_rate = 3.0`
- **THEN** the tree timer fires every 3 minutes to spawn/grow resources around trees

#### Scenario: Tree spawn radius
- **WHEN** GlobalRules is loaded with `tree_spawn_radius = 3`
- **THEN** trees spawn new resources in a circular area of radius 3 cells (7x7) around themselves

#### Scenario: Resource growth rate
- **WHEN** GlobalRules is loaded with `growth_rate = 5.0`
- **THEN** the resource timer fires every 5 minutes for resource self-growth

#### Scenario: Growth batch sizes
- **WHEN** GlobalRules is loaded with `growth_batch_trees = 10` and `growth_batch_crystals = 500`
- **THEN** only 10 trees and 500 resource entities are processed per timer tick, preventing frame spikes

#### Scenario: Spread configuration
- **WHEN** GlobalRules is loaded with `spread_amount = 0.5`, `spread_max = 3`
- **THEN** resources spread with 0.5 bales, max 3 spreads per entity

### Requirement: Minimum and maximum damage clamps
GlobalRules SHALL contain `min_damage: int = 1` and `max_damage: int = 1000` (from rules.ini [CombatDamage]). Final applied damage SHALL be clamped into `[min_damage, max_damage]` before application. A warhead that deals 0% against the target's armor SHALL bypass the minimum-damage floor and deal 0.

#### Scenario: Minimum damage floor
- **WHEN** a warhead's armor multiplier would reduce damage below `min_damage`
- **THEN** the applied damage SHALL be clamped to `min_damage` (1)

#### Scenario: Maximum damage cap
- **WHEN** a warhead's armor multiplier would push damage above `max_damage`
- **THEN** the applied damage SHALL be clamped to `max_damage` (1000)

#### Scenario: Zero-multiplier bypasses the floor
- **WHEN** a warhead's armor multiplier for the target's armor is 0.0
- **THEN** the applied damage SHALL be 0, ignoring `min_damage`

### Requirement: Warhead armor multiplier lookup
GlobalRules SHALL expose a helper that resolves a warhead's damage multiplier for a given armor type, defaulting to 1.0 (full damage) when the warhead or armor type is unknown.

#### Scenario: Multiplier for known armor
- **WHEN** querying the SA warhead's multiplier for armor "concrete"
- **THEN** it returns 0.10 (10%)

#### Scenario: Overkill warhead
- **WHEN** querying the Fire warhead's multiplier for armor "none"
- **THEN** it returns 6.0 (600%), allowing multipliers above 1.0

#### Scenario: Zero-damage armor pairing
- **WHEN** querying a warhead whose multiplier for a given armor is 0.0
- **THEN** it returns 0.0 and the entity takes no damage from that warhead against that armor

#### Scenario: Unknown armor defaults to full damage
- **WHEN** querying any warhead's multiplier for an armor id not in the registry
- **THEN** it returns 1.0

### Requirement: Veterancy damage reduction
StatsComponent SHALL contain `veteran_level: int = 0`. Incoming damage SHALL be reduced by the veteran armor multiplier for the entity's level (`veteran_armor` from GlobalRules, e.g. 0.25 = 25% reduction at level 1).

#### Scenario: Veteran reduces incoming damage
- **WHEN** a level-1 unit with `armor = "none"` and `veteran_armor = 0.25` takes 100 base damage
- **THEN** the applied damage SHALL be reduced by 25% (75) before the minimum-damage floor

#### Scenario: Rookie takes full damage
- **WHEN** a level-0 unit takes damage
- **THEN** no veteran armor reduction is applied

### Requirement: Veterancy speed and combat bonuses
MovementController SHALL scale `move_speed` by the veteran speed multiplier for the entity's level (`veteran_speed`). CombatComponent SHALL expose `get_effective_damage(weapon)` scaling weapon damage by the veteran combat multiplier (`veteran_combat`), clamped to the veteran cap.

#### Scenario: Veteran moves faster
- **WHEN** a level-1 unit with `veteran_speed = 0.30` and base speed 10 moves
- **THEN** its effective speed SHALL be 13 (10 × 1.30)

#### Scenario: Veteran combat bonus available
- **WHEN** `get_effective_damage()` is called for a level-1 unit with `veteran_combat = 0.25` and a 20-damage weapon
- **THEN** it returns 25 (20 × 1.25)

### Requirement: Movement slope coefficients
MovementController SHALL read `tracked_uphill`, `tracked_downhill`, `wheeled_uphill`, `wheeled_downhill` from GlobalRules and apply the coefficient for the unit's locomotor type and terrain slope direction while moving over graded terrain.

#### Scenario: Tracked uphill
- **WHEN** a tracked vehicle moves uphill over a slope
- **THEN** its speed is multiplied by `tracked_uphill` (0.5)

#### Scenario: Wheeled downhill
- **WHEN** a wheeled vehicle moves downhill over a slope
- **THEN** its speed is multiplied by `wheeled_downhill` (1.2)

#### Scenario: Flat terrain unchanged
- **WHEN** a vehicle moves over flat terrain
- **THEN** no slope coefficient is applied

### Requirement: Production constants consumption
ProductionManager SHALL read `build_speed` and `multiple_factory` from GlobalRules for build-time and multiple-factory bonuses. `EntityData.get_build_time()` SHALL accept an optional `build_speed` parameter, keeping a constant fallback for callers that pass none.

#### Scenario: Build speed applied
- **WHEN** production computes build time using `build_speed = 0.8`
- **THEN** the build time reflects the GlobalRules value rather than a hardcoded constant

#### Scenario: Multiple factory bonus
- **WHEN** a player owns 2+ factories of the same type
- **THEN** production speed is multiplied by `multiple_factory` (default 0.5 per extra factory)

### Requirement: Repair step consumption
BuildingManager SHALL heal `repair_step` hit points per repair action from GlobalRules instead of a hardcoded literal.

#### Scenario: Repair uses rules value
- **WHEN** a damaged building is repaired
- **THEN** it heals `GlobalRules.repair_step` (default 8) hit points per tick

### Requirement: Fog of war configuration
`GlobalRules` SHALL contain a `fog_of_war: bool` (default `false`) that gates fog-gated interaction filtering, a `shroud_grows: bool` (default `false`) that enables shroud growth, and a `shroud_growth_interval: float` (default `10.0`) holding the gameplay seconds between each one-cell shroud growth step. These SHALL be exported on the resource and editable in the active game's `global_rules.tres` (`games/ts/global_rules.tres` for Tiberian Sun).

#### Scenario: Defaults disabled
- **WHEN** GlobalRules loads with defaults
- **THEN** `fog_of_war` is false, `shroud_grows` is false, and `shroud_growth_interval` is `10.0`

#### Scenario: Overridable in resource
- **WHEN** a map or mod sets `shroud_growth_interval` to a different value in the active game's `global_rules.tres`
- **THEN** ShroudSystem uses that interval for growth ticks

### Requirement: Low power build rate coefficients
GlobalRules SHALL contain `worst_low_power_build_rate_coefficient: float` (default 0.3) and `best_low_power_build_rate_coefficient: float` (default 0.75) under the "Production and Power Effects" export group, from rules.ini [General] `WorstLowPowerBuildRate`/`BestLowPowerBuildRate`. These SHALL be editable in the active game's `global_rules.tres` (`games/ts/global_rules.tres` for Tiberian Sun).

#### Scenario: Defaults match rules.ini
- **WHEN** GlobalRules loads with defaults
- **THEN** `worst_low_power_build_rate_coefficient` is 0.3 and `best_low_power_build_rate_coefficient` is 0.75

#### Scenario: Overridable in resource
- **WHEN** a mod sets `worst_low_power_build_rate_coefficient = 0.5` in the active game's `global_rules.tres`
- **THEN** the power grid's build-rate interpolation uses 0.5 as the worst bound

### Requirement: Power bar presentation constants
GlobalRules SHALL contain `power_bar_max_output: float` (full-bar output scale) and `power_bar_curve_exponent: float` (fill curve exponent). The sidebar power bar SHALL derive its fill fractions from these fields rather than compile-time constants.

#### Scenario: Default power bar scale
- **WHEN** GlobalRules is loaded with `power_bar_max_output = 2000.0` and `power_bar_curve_exponent = 0.4`
- **THEN** an output of 2000 fills the power bar and the fill fraction is `(value/2000)^0.4`

#### Scenario: Overridden power bar scale
- **WHEN** a game sets `power_bar_max_output = 1000.0`
- **THEN** an output of 1000 fills the bar

### Requirement: Weapon logic FPS constant
GlobalRules SHALL contain `logic_fps: float` (the logic frame rate weapon `rate_of_fire` values are authored against). The combat component SHALL convert `rate_of_fire` ticks to seconds using `logic_fps`.

#### Scenario: Default logic FPS
- **WHEN** GlobalRules is loaded with `logic_fps = 30.0` and a weapon has `rate_of_fire = 30`
- **THEN** the weapon's cooldown is 1.0 second

### Requirement: Refinery unload rate constant
GlobalRules SHALL contain `refinery_unload_rate: float` (bales deposited per second while unloading). Dock unload SHALL use this value unless the component overrides it.

#### Scenario: Default unload rate
- **WHEN** GlobalRules is loaded with `refinery_unload_rate = 2.0`
- **THEN** a docking harvester deposits 2 bales per second

### Requirement: Clipless deploy time constant
GlobalRules SHALL contain `clipless_deploy_time: float`, the seconds until a deployed structure without a usable `BUILDUP` clip is usable. The default SHALL be 0.5.

#### Scenario: Default clipless deploy time
- **WHEN** GlobalRules is loaded with `clipless_deploy_time = 0.5`
- **THEN** a deployed structure without a clip is usable after 15 logic ticks

### Requirement: Homing turn conversion constant
GlobalRules SHALL contain `homing_turn_per_sec_per_unit: float` converting a projectile's homing turn-rate value into degrees per second. The projectile controller SHALL use it instead of a hardcoded factor.

#### Scenario: Default homing conversion
- **WHEN** GlobalRules is loaded with `homing_turn_per_sec_per_unit = 60.0` and a projectile has `homing_turn_rate = 1`
- **THEN** the projectile turns at 60 degrees per second

### Requirement: Primary resource category
GlobalRules SHALL contain `primary_resource_category: String` naming the resource category the HUD, storage display and default economy deductions use (Tiberian Sun: `"tiberium"`). Game code SHALL read the active rules' value instead of the `"tiberium"` literal.

#### Scenario: Default primary category
- **WHEN** GlobalRules is loaded with `primary_resource_category = "tiberium"`
- **THEN** HUD storage and default deductions use `"tiberium"`

#### Scenario: Overridden primary category
- **WHEN** a game sets `primary_resource_category = "ore"`
- **THEN** HUD storage and default deductions use `"ore"`

### Requirement: Inert Tiberian Sun mechanic flags resolved
GlobalRules SHALL NOT expose flags that imply an unimplemented mechanic with no consumer. `visceroids`, `meteorites`, `weed_capacity` and `crew_escape` SHALL be removed from GlobalRules; if re-introduced they SHALL be declared as explicit off-by-default features of the owning game rather than inert numeric fields.

#### Scenario: No inert flags remain
- **WHEN** GlobalRules is loaded
- **THEN** it has no `visceroids`, `meteorites`, `weed_capacity` or `crew_escape` property

#### Scenario: Future mechanic is opt-in
- **WHEN** a game wants visceroids later
- **THEN** it declares a `visceroids` feature toggle and implements the consumer, rather than relying on a dormant rules field

### Requirement: Default tech level constant
GlobalRules SHALL contain `tech_level: int` (default `10`) as the fallback current tech level for a session that provides no mission override.

#### Scenario: Fallback level used
- **WHEN** a session starts with no mission tech-level override
- **THEN** the resolved player tech level is the `GlobalRules.tech_level` value

#### Scenario: Custom default
- **WHEN** GlobalRules is loaded with `tech_level = 5`
- **THEN** players in an override-free session start at tech level 5

### Requirement: Movement speed conversion from TS leptons

GlobalRules SHALL own the single conversion from TS `Speed` (leptons per game frame) to world units per second, derived from `logic_fps` and `CellUtil.CELL_SIZE`, using 256 leptons per cell and the linear scale factor 2.56 (`256/100`):

`speed_to_units_per_second(speed) = speed * 2.56 * logic_fps * CELL_SIZE / 256`

At the default `logic_fps = 30` and `CELL_SIZE = 2`, this SHALL equal `0.6 * speed`. This helper SHALL be the sole authority for the conversion; movement code SHALL NOT duplicate the constant. The project's existing 2× time base — `build_speed = 0.4` (half TS's `.8`), `harvester_fill_rate = 30/18` (vs TS `15/18`), and the 30 fps ROF base — SHALL be the reason `logic_fps` is 30 rather than TS's 15. TS's `min(Speed,100)` / `min(...,255)` clamp SHALL NOT be modeled: it only binds at Speed ≥ 99.6, far above authored TS data.

#### Scenario: Default conversion at 30 Hz

- **WHEN** `logic_fps = 30.0` and `speed_to_units_per_second(5.0)` is called
- **THEN** it returns `3.0` world units per second

#### Scenario: Conversion scales with the logic rate

- **WHEN** `logic_fps` is `15.0` and `speed_to_units_per_second(5.0)` is called
- **THEN** it returns `1.5` world units per second

#### Scenario: Immobile speed

- **WHEN** `speed_to_units_per_second(0.0)` is called
- **THEN** it returns `0.0`

