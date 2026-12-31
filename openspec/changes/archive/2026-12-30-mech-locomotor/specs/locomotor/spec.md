# locomotor Specification (Delta)

## ADDED Requirements

### Requirement: Mech locomotion
A unit whose locomotor has `steps_to_turn` SHALL walk in straight legs from waypoint to waypoint. It SHALL cover the same distance in every tick of a leg from the first one on, without easing at the ends of the path, and SHALL stop on its target at once. The tick that reaches a corner or the target SHALL cover only what is left. At a waypoint where the path changes direction by more than `rotation_angle_threshold` it SHALL stop, turn on the spot at its rotation speed, and walk on. A waypoint on a straight line SHALL NOT slow it down. The slowdown behind other units and the wait for a taken cell SHALL apply as for every ground unit. Other units SHALL NOT push it off its leg.

While such a unit turns on the spot without a move, to aim its body, it SHALL count as in motion until it is aligned, its target is gone, or a carryall has lifted it. A correction within `rotation_angle_threshold` SHALL NOT count. While its target moves around it, the unit SHALL stay in motion without a break, as long as the direction to the target changes by more than 10 degrees per second and has changed by more than the threshold in total. A turret that turns alone SHALL NOT count. Units of all other locomotors SHALL NOT count as in motion while they only aim.

The Tiberian Sun `Mech` locomotor SHALL be used by the Titan, the Wolverine and the Mammoth Mk. II. It SHALL set `steps_to_turn` and `stand_upright`, SHALL NOT set `accelerate` or `decelerate`, and SHALL pass the same land types as `Track`, all at a speed of `1.0` and without slope factors. Whether a unit crushes others is up to its `EntityData.crusher`.

#### Scenario: One speed
- **WHEN** a walker is sent along a straight line over many cells
- **THEN** it covers its full distance per tick from the first tick on, and only the last tick is shorter

#### Scenario: Corner
- **WHEN** the path of a walker goes on in another direction
- **THEN** the walker stops at the corner, turns on the spot, and walks on at full speed, and it is in motion all the time

#### Scenario: Walkers pass close to each other
- **WHEN** the ways of two walkers cross and both are there at the same time
- **THEN** each one stays on the line of its leg and faces along it

#### Scenario: Turn to aim
- **WHEN** an idle walker turns its body to a target behind it
- **THEN** it is in motion from the first tick of the turn until it is aligned, and its first shot falls after that

#### Scenario: Small corrections
- **WHEN** the direction to the target trembles or jumps by a few degrees
- **THEN** the walker follows it without being in motion

#### Scenario: Target moves around the walker
- **WHEN** a target circles a walker steadily
- **THEN** the walker is in motion once, without a break, until the target stops

#### Scenario: Tracked unit aims
- **WHEN** a tracked unit without a turret turns to a target
- **THEN** it is not in motion

#### Scenario: Terrain
- **WHEN** a walker crosses rough ground, a tiberium field, a road or a slope
- **THEN** it keeps its speed and stays upright

## MODIFIED Requirements

### Requirement: Locomotor resource class

The system SHALL provide a `Locomotor.gd` resource class defining a movement type. Properties SHALL include `id: String`, `terrain_speeds: Dictionary` (land type id → speed multiplier float, where `0.0` or an absent key = impassable, `1.0` = full speed, `1.2` = speed bonus), `climb_tolerance: int` (height levels a unit can ascend/descend in one cell transition), `crushes: PackedStringArray` (documentation of crushable categories), `zones: PackedStringArray` (movement-zone domain classes compatible with this locomotor; default `[]`), behavior flags `is_hover`, `is_fly`, `is_jumpjet`, `is_subterranean`, `shares_cell`, `stand_upright`, `instant_turn`, `organic_path`, `steps_to_turn: bool`, `accelerate: bool`, `decelerate: bool`, plus hybrid thresholds `jumpjet_fly_distance: float` and `subterranean_dig_distance: float` (0 = use the alternate mode only when the primary path is impossible). Amphibious and ship passability SHALL be driven by `terrain_speeds` water entries, not by dedicated flags. `shares_cell`, `accelerate`, and `decelerate` SHALL default `false`. `stand_upright`, `instant_turn`, and `organic_path` SHALL default `false` and SHALL encode infantry-style movement feel: upright facing, instant rotation, and organic path smoothing/easing respectively. `steps_to_turn` SHALL default `false` and SHALL select mech locomotion. `zones` SHALL default to an empty array, which accepts no non-empty movement zone.

#### Scenario: Create foot locomotor
- **WHEN** a Locomotor resource is created with `id = "Foot"`, `terrain_speeds = {"clear": 1.0, "rough": 0.89, "road": 1.11, "water": 0.0}`, `climb_tolerance = 1`
- **THEN** the resource defines a ground-walking locomotor that cannot enter water

#### Scenario: Create fly locomotor
- **WHEN** a Locomotor resource is created with `id = "Fly"`, `terrain_speeds = {}`, `climb_tolerance = 99`, `is_fly = true`
- **THEN** the resource defines an air-only locomotor that ignores terrain and height

#### Scenario: Create ship locomotor
- **WHEN** a Locomotor resource is created with `id = "Ship"`, `terrain_speeds = {"water": 1.0}`
- **THEN** the resource defines a water-only naval locomotor for which all land surfaces are impassable

#### Scenario: Foot shares cells
- **WHEN** a Locomotor with `id = "Foot"` is loaded
- **THEN** `shares_cell`, `stand_upright`, `instant_turn`, and `organic_path` are `true`

#### Scenario: Non-sharing vehicle defaults to false
- **WHEN** a Locomotor resource is created without `shares_cell`
- **THEN** `shares_cell`, `accelerate`, and `decelerate` default to `false` and the unit never books sub-slots or counts toward cell capacity

#### Scenario: Zones default to empty
- **WHEN** a Locomotor resource is created without `zones`
- **THEN** `zones` is an empty array and the locomotor accepts no non-empty movement zone

### Requirement: Locomotor registry in GlobalRules
GlobalRules SHALL contain a `locomotors: Dictionary` mapping locomotor id strings to `Locomotor` resources, SHALL expose `get_locomotor(id: String) -> Locomotor`, and SHALL support user-defined types. The SHALL-supported set covers TS plus naval and future-proofed types: `Foot`, `Track`, `Wheel`, `Mech`, `Hover`, `Amphibious`, `Fly` (Winged), `Jumpjet`, `Subterranean`, and `Ship`. A submarine SHALL be expressed as a `Ship` entity with stealth (`cloakable`), not as a distinct locomotor.

#### Scenario: Default locomotor set
- **WHEN** GlobalRules is loaded
- **THEN** `locomotors` contains Foot, Track, Wheel, Mech, Hover, Amphibious, Fly, Jumpjet, Subterranean, and Ship

#### Scenario: Unknown locomotor lookup
- **WHEN** `get_locomotor("unknown")` is called for an id not in the registry
- **THEN** it returns `null`

#### Scenario: Submarine is a ship with stealth
- **WHEN** a naval unit intended as a submarine is defined
- **THEN** it uses `locomotor = "Ship"` and enables `cloakable` rather than a dedicated Submarine locomotor

### Requirement: Resource terrain speed per ground locomotor
Every ground `Locomotor` SHALL declare a `"resource"` entry in `terrain_speeds` using the TS tiberium percentages: `Foot` and `Jumpjet` at `0.9`, `Track` and `Subterranean` at `0.7`, `Wheel` and `Amphibious` at `0.5`. `Hover` and `Mech` SHALL declare `"resource": 1.0`. `Ship` SHALL declare no `"resource"` entry (impassable, TS Float = 0%). `Fly` SHALL declare none (airborne). The existing `is_passable` and `get_speed_multiplier` methods SHALL consume these entries unchanged. The `resource` entry SHALL drive both pathing cost (via the pathfinder's per-locomotor multiplier) and movement speed (via `MovementController`).

#### Scenario: Wheeled unit slows in a crystal field
- **WHEN** a wheeled unit (`resource = 0.5`) enters a resource-occupied cell
- **THEN** its terrain speed multiplier is `0.5`

#### Scenario: Hover is unaffected by crystal fields
- **WHEN** a hover unit (`resource = 1.0`) enters a resource-occupied cell
- **THEN** its terrain speed multiplier is `1.0`

#### Scenario: Ship cannot cross crystal fields
- **WHEN** `is_passable("resource")` is called on a Ship locomotor
- **THEN** it returns `false`

#### Scenario: Validation accepts the resource key
- **WHEN** `GlobalRules.validate_locomotor_keys()` runs after the `resource` land type is registered
- **THEN** it returns no errors for the `resource` terrain speed keys

### Requirement: Locomotor drives MovementController behavior
MovementController SHALL derive occupancy participation and infantry-style movement feel from the unit's resolved Locomotor and SHALL NOT read `EntityData.EntityType` for movement decisions. `shares_cell` SHALL gate sub-slot booking, exact sub-slot landing, repulsion bypass between sharers, and non-sharer blocking of sharer cells. `stand_upright` SHALL gate the facing normal (`Vector3.UP` vs terrain normal), `instant_turn` SHALL gate the direct IDLE→MOVING transition (skipping ROTATING), `organic_path` SHALL gate path smoothing and spline-end easing, and `steps_to_turn` SHALL gate mech locomotion.

#### Scenario: Foot infantry behaves unchanged
- **WHEN** an infantry unit resolves `locomotor = "Foot"`
- **THEN** it shares cells, stands upright, turns instantly, and walks organic paths

#### Scenario: Non-infantry shares a cell
- **WHEN** an entity whose locomotor has `shares_cell = true` targets a cell containing another `shares_cell = true` unit below capacity
- **THEN** it books a free sub-slot and counts toward the cell's capacity
