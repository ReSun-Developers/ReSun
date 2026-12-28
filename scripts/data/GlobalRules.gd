class_name GlobalRules extends Resource

## Tiberian Sun movement geometry: one cell is 256 leptons, and TS advances
## `2.56 * Speed` leptons per game frame. 2.56 is the linear scale factor
## (`256/100`); TS's surrounding `min(Speed,100)` / `min(...,255)` clamp is not
## modeled because it only binds at Speed >= 99.6, far above authored TS data.
const LEPTONS_PER_CELL: float = 256.0
const TS_SPEED_FACTOR: float = 2.56

@export_group("Timebase")
## Logic frames per second the content's tick-based values (weapon
## rate_of_fire) are authored against.
@export_range(1, 240) var logic_fps: float = 30.0

## Veterancy
@export_group("Veterancy")
@export_range(0, 1_000_000) var veteran_ratio: float = 10.0
@export_range(0, 100) var veteran_cap: int = 2
@export var initial_veteran: bool = false
## Veterancy multipliers per level
@export_range(0, 100) var veteran_combat: float = 0.25
@export_range(0, 100) var veteran_speed: float = 0.30
@export_range(0, 100) var veteran_sight: float = 0.0
@export_range(0, 100) var veteran_armor: float = 0.25
@export_range(0, 100) var veteran_rof: float = 0.20

## Default current tech level for a session with no mission override.
@export_range(-1, 100) var tech_level: int = 10

## Repair and refit
@export_group("Repair and Refit")
@export_range(0, 10) var refund_percent: float = 0.5
@export var reload_rate: float = 0.5
@export_range(0, 10) var repair_percent: float = 0.2
@export var repair_rate: float = 0.016
@export_range(1, 1_000_000) var repair_step: int = 8
@export_range(0, 1000) var unit_repair_rate: float = 0.016
@export var infantry_repair_rate: float = 0.001
@export var infantry_repair_step: int = 1

## Income and production
@export_group("Income and Production")
@export_range(0, 1000) var build_speed: float = 0.4
@export var buildup_time: float = 0.06
## Seconds until a deployed structure without a BUILDUP clip is usable. With one,
## the length of the clip counts.
@export_range(0, 3600) var clipless_deploy_time: float = 0.5
## Minutes between crystal timer ticks (randomized ±60s).
@export_range(0.01, 100_000) var growth_rate: float = 5.0
## Whether resource crystals grow denser over time.
@export var resource_grows: bool = true
## Whether resources spread into adjacent cells.
@export var resource_spreads: bool = true
@export_range(0, 1_000_000_000) var starting_credits: int = 0
## Bales harvested per real second. TS authors this as 18 logic ticks per bail;
## this project uses a 2x (30 ticks/second) time base, so 30/18 = ~1.667.
@export_range(0, 1_000_000) var harvester_fill_rate: float = 2.0
@export var separate_aircraft: bool = true
@export var survivor_rate: float = 0.4
@export_range(1, 1_000_000) var survivor_divisor: int = 100
@export var placement_delay: float = 0.05
## Resource category the HUD, storage display and default economy deductions use
## (Tiberian Sun "tiberium", Red Alert 2 "ore").
@export var primary_resource_category: String = "tiberium"
## Bales deposited per second by a docking harvester while unloading.
@export_range(0, 1_000_000) var refinery_unload_rate: float = 2.0

## Transports
@export_group("Transports")
## Seconds between passenger ejects while a transport unloads (one passenger per interval).
@export_range(0, 3600) var unload_interval: float = 0.25

## Resource growth
@export_group("Resource Growth")
## Minutes between tree timer ticks (randomized ±60s).
@export_range(0.01, 100_000) var tree_growth_rate: float = 3.0
## Radius (cells) around tree where new resource crystals spawn (e.g. 3 = 7x7 area).
@export_range(0, 20) var tree_spawn_radius: int = 3
## Trees processed per tree timer tick.
@export_range(0, 100_000) var growth_batch_trees: int = 10
## Resource entities processed per resource timer tick.
@export_range(0, 100_000) var growth_batch_crystals: int = 500
## Bales of resource created when spreading to a new cell (0.01-0.5).
@export_range(0, 1_000_000) var spread_amount: float = 0.5
## Max times a single resource entity can spread before it only self-grows.
@export_range(0, 1000) var spread_max: int = 3

## Computer and movement controls
@export_group("Computer and Movement Controls")
@export var base_bias: int = 2
@export var base_defense_delay: float = 0.25
@export var close_enough: float = 2.25
@export var damage_delay: float = 1.0
@export var game_speed_bias: float = 1.0
@export var stray: float = 2.0
@export_range(0, 100_000) var flight_level: int = 600

## Hover vehicle characteristics
@export_group("Hover Vehicle Characteristics")
@export_range(0, 100_000) var hover_height: int = 120
@export var hover_dampen: float = 0.4
@export var hover_bob: float = 0.04
@export var hover_boost: float = 1.5
@export var hover_acceleration: float = 0.02
@export var hover_brake: float = 0.03

## Production and power effects
@export_group("Production and Power Effects")
## TS rules.ini [General] MultipleFactory=.4 — speed bonus per extra factory.
@export_range(0, 1000) var multiple_factory: float = 0.4
@export var min_production_speed: float = 0.5
## TS rules.ini [General] WorstLowPowerBuildRate=.3 — production rate at full blackout.
@export_range(0, 100) var worst_low_power_build_rate_coefficient: float = 0.3
## TS rules.ini [General] BestLowPowerBuildRate=.75 — production rate just below full power.
@export_range(0, 100) var best_low_power_build_rate_coefficient: float = 0.75

## Movement coefficients
@export_group("Movement Coefficients")
## Weight threshold for breakable-surface (ice) damage, from rules.ini [General].
@export var ice_cracking_weight: float = 2.0
## Extra pathfinding cost for traversing bib cells. High enough to divert
## ordinary traffic around building pads, low enough that dockers (harvesters)
## and emergency crossers can still pass.
@export_range(0, 1_000_000) var bib_cost_penalty: float = 6.0
## Ramp constants for locomotor Accelerate/Decelerate flags (time-based, scale-free).
@export_range(0.001, 1000) var ramp_accel_time: float = 0.75
@export_range(0.001, 1000) var ramp_decel_time: float = 0.5
@export_range(0.01, 1) var ramp_crawl_fraction: float = 0.15

@export_group("Cell Occupancy")
## Max units whose Locomotor has shares_cell = true that may occupy one cell.
@export_range(1, 10) var shared_slots_per_cell: int = 3

@export_group("Land Types")
## Land type registry — maps land type id to LandType resource.
@export var land_types: Dictionary = {}

@export_group("Locomotors")
## Locomotor registry — maps locomotor id to Locomotor resource.
@export var locomotors: Dictionary = {}

@export_group("Combat Damage")
## Minimum damage after all adjustments, from rules.ini [CombatDamage] MinDamage.
@export_range(0, 1_000_000_000) var min_damage: int = 1
## Maximum damage after all adjustments, from rules.ini [CombatDamage] MaxDamage.
@export_range(0, 1_000_000_000) var max_damage: int = 1000

@export_group("Armor Types")
## Armor type registry — maps armor type id to ArmorType resource.
@export var armor_types: Dictionary = {}

@export_group("Warheads")
## Warhead registry — maps warhead id to WarheadData resource.
@export var warheads: Dictionary = {}

@export_group("Projectiles")
## Projectile registry — maps projectile id to ProjectileData resource.
@export var projectiles: Dictionary = {}
## Fallback flight speed in world units per second when neither
## ProjectileData.speed_override nor WeaponData.speed is set. 24 = the 2x TS time
## base movement also uses, keeping the default projectile faster than the
## fastest unit (Orca Fighter, Speed 20 -> 12 u/s).
@export_range(0.1, 10_000) var default_projectile_speed: float = 24.0
## Degrees per second per unit of ProjectileData.homing_turn_rate.
@export_range(0, 1_000_000) var homing_turn_per_sec_per_unit: float = 60.0

@export_group("Resource Types")
## Resource type definitions — maps resource ID to ResourceType.
## Each holds value, grow_rate, spread_amount, spread_max, color.
@export var resource_types: Dictionary = {}

@export_group("UI Presentation")
## Output that fills the sidebar power bar; everything below is relative.
@export_range(1, 1_000_000_000) var power_bar_max_output: float = 2000.0
## Power-bar fill curve exponent: (value / max_output)^exponent.
@export_range(0.01, 10) var power_bar_curve_exponent: float = 0.4

## Misc
@export_group("Misc")
@export var shroud_enabled: bool = true
@export var fog_of_war: bool = false
@export var shroud_grows: bool = false
@export_range(0.1, 100_000) var shroud_growth_interval: float = 10.0
@export var camera_range: int = 9
@export var maximum_queued_objects: int = 4


func get_armor_type(armor_type_id: String) -> ArmorType:
    return armor_types.get(armor_type_id) as ArmorType


## Returns the rules in effect, which the GameContext autoload holds, or null
## when unavailable (editor context, tests before autoloads exist).
static func get_current() -> GlobalRules:
    var main_loop := Engine.get_main_loop()
    if not main_loop:
        return null
    var root: Node = main_loop.root
    var context: Node = root.get_node_or_null("GameContext")
    return context.get("rules") as GlobalRules if context else null


## Converts a Tiberian Sun `Speed` value (leptons per game frame) to world units
## per second for MovementController. TS advances `2.56 * Speed` leptons per
## frame with 256 leptons per cell; the project runs its logic at `logic_fps`
## (30 = the established 2x TS time base), so this equals `0.6 * Speed` by
## default. Sole authority for the conversion — movement code must not duplicate
## the constant.
func speed_to_units_per_second(speed: float) -> float:
    return speed * TS_SPEED_FACTOR * logic_fps * CellUtil.CELL_SIZE / LEPTONS_PER_CELL


func get_armor_ids() -> Array[String]:
    var result: Array[String] = []
    for key in armor_types:
        result.append(String(key))
    return result


func get_warhead(warhead_id: String) -> WarheadData:
    return warheads.get(warhead_id) as WarheadData


func get_projectile(projectile_id: String) -> ProjectileData:
    return projectiles.get(projectile_id) as ProjectileData


## Shared damage math for both dispatch paths (direct hitscan fallback and
## projectile payloads): warhead armor multiplier for the victim's armor type,
## clamped to [min_damage, max_damage]; a zero multiplier means no damage.
## Returns base_damage unchanged when no rules are active. Single source of
## truth so the two paths cannot drift.
static func compute_warhead_damage(base_damage: int, warhead_id: String, armor_id: String) -> int:
    var rules := get_current()
    if not rules:
        return base_damage
    var mult := rules.get_warhead_armor_multiplier(warhead_id, armor_id)
    if mult > 0.0:
        return clampi(roundi(base_damage * mult), rules.min_damage, rules.max_damage)
    return 0


func get_land_type(land_type_id: String) -> LandType:
    return land_types.get(land_type_id) as LandType


func get_locomotor(locomotor_id: String) -> Locomotor:
    return locomotors.get(locomotor_id) as Locomotor


## Validates every registered Locomotor's terrain speed keys against the land
## type registry. Returns errors for unknown land type references.
func validate_locomotor_keys() -> PackedStringArray:
    var errors: PackedStringArray = []
    for key in locomotors:
        var lm := locomotors[key] as Locomotor
        if lm:
            for land_id in lm.terrain_speeds:
                if not land_types.has(land_id):
                    errors.append("Locomotor %s: unknown land type %s" % [lm.id, land_id])
    return errors


## Validates every registered warhead's armor multiplier keys against the armor
## type registry. Returns errors for missing and unknown armor entries.
func validate_warhead_armor_keys() -> PackedStringArray:
    var errors: PackedStringArray = []
    var armor_ids := get_armor_ids()
    for warhead in warheads.values():
        var wh := warhead as WarheadData
        if wh:
            errors.append_array(wh.validate_against_armor(armor_ids))
    return errors


## Validates the cell-occupancy configuration. Returns errors when the shared
## per-cell slot count is below the minimum of 1.
func validate_cell_occupancy() -> PackedStringArray:
    var errors: PackedStringArray = []
    if shared_slots_per_cell < 1:
        errors.append("shared_slots_per_cell must be >= 1, got %d" % shared_slots_per_cell)
    return errors


func _veteran_multiplier(base: float, level: int) -> float:
    return 1.0 + base * float(clampi(level, 0, veteran_cap))


## Combat damage multiplier for a veteran level (level clamped to veteran_cap).
func get_veteran_combat_multiplier(level: int) -> float:
    return _veteran_multiplier(veteran_combat, level)


## Speed multiplier for a veteran level (level clamped to veteran_cap).
func get_veteran_speed_multiplier(level: int) -> float:
    return _veteran_multiplier(veteran_speed, level)


## Armor (incoming damage) multiplier for a veteran level (level clamped to veteran_cap).
func get_veteran_armor_multiplier(level: int) -> float:
    return _veteran_multiplier(-veteran_armor, level)


## Sight range multiplier for a veteran level (level clamped to veteran_cap).
func get_veteran_sight_multiplier(level: int) -> float:
    return _veteran_multiplier(veteran_sight, level)


## Weapon reload multiplier for a veteran level (level clamped to veteran_cap).
## Used as a divisor on the reload delay.
func get_veteran_rof_multiplier(level: int) -> float:
    return _veteran_multiplier(veteran_rof, level)


## Returns the damage multiplier a warhead applies against a given armor type,
## defaulting to 1.0 (full damage) for unknown warheads or armor types.
func get_warhead_armor_multiplier(warhead_id: String, armor_type: String) -> float:
    var warhead := get_warhead(warhead_id)
    if not warhead:
        return 1.0
    return warhead.get_armor_multiplier(armor_type)


func get_resource_type(id: String) -> ResourceType:
    return resource_types.get(id) as ResourceType


func get_resource_category(resource_id: String) -> String:
    var rt := get_resource_type(resource_id)
    if rt and not rt.category.is_empty():
        return rt.category
    return resource_id


func get_subtypes(category_id: String) -> Array[String]:
    var result: Array[String] = []
    for id in resource_types:
        var rt: ResourceType = resource_types[id]
        if rt.category == category_id or rt.parent_type == category_id:
            result.append(id)
    return result
