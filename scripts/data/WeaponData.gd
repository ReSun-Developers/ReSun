class_name WeaponData extends Resource

## Identity
@export_group("Identity")
@export var id: String = ""
## Display name for UI (e.g., "Minigun", "90mm Cannon").
@export var display_name: String = ""

## Damage
@export_group("Damage")
## Negative damage makes this a repair weapon: a hit adds that much health.
@export var damage: int = 0
## Rate of fire — TS ROF= rearm-delay frames (logic 30 fps); seconds_between_shots = ROF / 30.
@export_range(0, 1_000_000) var rate_of_fire: float = 1.0
## Maximum engagement range in cells.
@export_range(0.1, 100) var attack_range: float = 1.0
## Minimum range — unit cannot fire closer than this (e.g., artillery).
@export_range(0, 100) var minimum_range: float = 0.0

## Warhead ID reference (e.g., "SA", "HE", "AP").
@export var warhead: String = "HE"
## Projectile ID reference (e.g., "Invisible", "Cannon", "AAHeatSeeker2").
@export var projectile: String = ""
## Projectile flight speed in world units per second (0 = use GlobalRules default).
@export_range(0, 10_000) var speed: float = 0.0

## Targeting flags
## ponytail: anti_air / anti_ground are data-only today — CombatComponent has a
## TODO to check them when choosing targets. JumpCannon sets both true so jumpjets
## can engage ground and air; enforcement is a future targeting pass.
@export_group("Targeting Flags")
@export var anti_air: bool = false
@export var anti_ground: bool = true

## Firing Behavior
@export_group("Firing Behavior")
## Burst count — number of shots per attack cycle (e.g., Burst=2 fires two rounds then pauses).
@export_range(0, 100) var burst: int = 1
## Lobber — projectile arcs upward then drops (artillery-style trajectory).
@export var is_lobber: bool = false
## Charges — weapon must charge before every shot (e.g., Obelisk of Light).
@export var requires_charge: bool = false
## Logic ticks from the start of the charge to the shot. Comes on top of `rate_of_fire`.
@export_range(0, 100_000) var charge_ticks: int = 0
## Splash radius in cells (0 = no splash damage).
@export_range(0, 100) var splash_radius: float = 0.0
## Ammo count (-1 = unlimited).
@export_range(-1, 1_000_000_000) var ammo: int = -1
## Animation name played when this weapon fires (e.g., "GUNFIRE", "MGUN-N").
@export var fire_animation: String = ""
## Sound report(s) played when firing — comma-separated IDs (e.g., "INFGUN3,GOSTGUN1").
@export var sound_report: String = ""
## Sound(s) played when the weapon starts to charge — comma-separated IDs.
@export var charge_sound: String = ""
## Damage along the way of the shot. A railgun does it once to everybody on the line, and
## its `damage` is not used. Sonic and flame weapons do it again and again.
@export_range(0, 1_000_000_000) var ambient_damage: int = 0

## Visual effects
@export_group("Visual Effects")
## One-shot effect played at the muzzle on each shot. Null = no effect.
@export var muzzle_fx: FxData = null

## Laser beam
@export_group("Laser")
## A shot draws a beam from the muzzle to the point of impact.
@export var is_laser: bool = false
## Thick beam (e.g., Obelisk of Light).
@export var is_big_laser: bool = false
## Colour of the thin core.
@export var laser_inner_color: Color = Color.BLACK
## Colour of the glow around it. Black = the colour of the core.
@export var laser_outer_color: Color = Color.BLACK
## Flicker of the outer colour: largest random change of each part, in every tick.
@export var laser_outer_spread: Color = Color.BLACK
## Logic ticks until the beam has faded out.
@export_range(0, 3000) var laser_duration: int = 10

## Railgun
@export_group("Railgun")
## A shot has no projectile: it hits everybody on the line to the target at once.
@export var is_railgun: bool = false
## Colour of the straight core.
@export var rail_core_color: Color = Color.WHITE
## Colours of the spiral around it, when it is new and when it is old.
@export var rail_spiral_color: Color = Color.WHITE
@export var rail_spiral_fade_color: Color = Color.GRAY
## Radius of the new spiral, in world units.
@export_range(0, 10) var rail_spiral_radius: float = 0.1
## Radians the spiral turns per world unit.
@export_range(0, 1000) var rail_spiral_turn: float = 4.0
## Logic ticks until the spiral is gone. The weapon cannot fire again before that.
@export_range(0, 3000) var rail_ticks: int = 80

## Special weapon types
@export_group("Special Weapon Types")
## Fires a continuous sonic wave (area damage in a line).
@export var is_sonic: bool = false
## Speed boost applied to the unit while this weapon is active.
@export_range(0, 1000) var turbo_boost: float = 0.0
## Attached particle system that plays while the weapon fires (e.g., flame trail).
@export var attached_particle_system: String = ""
## A shot is a stream of flames that do the `ambient_damage` in the cells they fly through.
@export var use_fire_particles: bool = false
## Uses spark-colored particles for muzzle/trail effects.
@export var use_spark_particles: bool = false
## Whether the projectile renders as a bright/glowing effect.
@export var bright: bool = false


func is_repair() -> bool:
    return damage < 0


func validate() -> PackedStringArray:
    var errors: PackedStringArray = []
    if id.is_empty():
        errors.append("WeaponData: id is empty")
    if attack_range <= 0.0:
        errors.append("%s: range must be > 0" % id)
    for field: String in [
        "minimum_range",
        "rate_of_fire",
        "speed",
        "burst",
        "splash_radius",
        "ambient_damage",
        "charge_ticks",
        "laser_duration",
        "rail_ticks",
    ]:
        if get(field) < 0:
            errors.append("%s: %s must be >= 0" % [id, field])
    return errors
