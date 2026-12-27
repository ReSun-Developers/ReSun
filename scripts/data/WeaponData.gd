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
@export var rate_of_fire: float = 1.0
## Maximum engagement range in cells.
@export var attack_range: float = 1.0
## Minimum range — unit cannot fire closer than this (e.g., artillery).
@export var minimum_range: float = 0.0

## Warhead ID reference (e.g., "SA", "HE", "AP").
@export var warhead: String = "HE"
## Projectile ID reference (e.g., "Invisible", "Cannon", "AAHeatSeeker2").
@export var projectile: String = ""
## Projectile flight speed in world units per second (0 = use GlobalRules default).
@export var speed: float = 0.0

## Fire position offset (Front-Length-Height) in voxels relative to the unit.
@export var fire_offset: Vector3 = Vector3.ZERO
## Barrel length in voxels — affects muzzle flash position and line-of-sight origin.
@export var barrel_length: float = 0.0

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
@export var burst: int = 1
## Lobber — projectile arcs upward then drops (artillery-style trajectory).
@export var is_lobber: bool = false
## Charges — weapon must charge before every shot (e.g., Obelisk of Light).
@export var requires_charge: bool = false
## Logic ticks from the start of the charge to the shot. Comes on top of `rate_of_fire`.
@export var charge_ticks: int = 0
## Is laser — renders as a continuous laser beam instead of projectile.
@export var is_laser: bool = false
## Splash radius in cells (0 = no splash damage).
@export var splash_radius: float = 0.0
## Ammo count (-1 = unlimited).
@export var ammo: int = -1
## Animation name played when this weapon fires (e.g., "GUNFIRE", "MGUN-N").
@export var fire_animation: String = ""
## Sound report(s) played when firing — comma-separated IDs (e.g., "INFGUN3,GOSTGUN1").
@export var sound_report: String = ""
## Sound(s) played when the weapon starts to charge — comma-separated IDs.
@export var charge_sound: String = ""
## Ambient damage per tick — used for continuous-damage weapons (e.g., sonic, flame).
## Separate from per-shot damage; applied while the weapon is active.
@export var ambient_damage: int = 0

## Visual effects
@export_group("Visual Effects")
## One-shot effect played at the muzzle on each shot. Null = no effect.
@export var muzzle_fx: FxData = null

## Special weapon types
@export_group("Special Weapon Types")
## Fires a hitscan railgun beam (instant hit, no projectile travel).
@export var is_railgun: bool = false
## Fires a continuous sonic wave (area damage in a line).
@export var is_sonic: bool = false
## Speed boost applied to the unit while this weapon is active.
@export var turbo_boost: float = 0.0
## Attached particle system that plays while the weapon fires (e.g., flame trail).
@export var attached_particle_system: String = ""
## Uses fire-colored particles for muzzle/trail effects.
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
    ]:
        if get(field) < 0:
            errors.append("%s: %s must be >= 0" % [id, field])
    return errors
