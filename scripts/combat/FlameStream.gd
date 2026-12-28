class_name FlameStream extends Node

## The shot of a flame weapon: for one second flames leave the nozzle, one after the other,
## and fly towards the target and some way beyond it. Each does the ambient damage again and
## again to everybody in the cell it is in, friend and foe, but not to the shooter. A flame
## in the air flies on whatever happens to the shooter or the target.


## One flame on its way.
class Flame:
    var position: Vector3
    var step: Vector3
    var ticks: int = 0
    ## Ticks from one of its stages to the next.
    var stage_ticks: int


## For so many logic ticks flames leave the nozzle, one every `SPAWN_TICKS`.
const TICKS: int = 30
const SPAWN_TICKS: int = 4
## World units per tick (28 leptons).
const SPEED: float = 28.0 / 128.0
## Stages of a flame. It does damage in the first ones, every `DAMAGE_TICKS`.
const STAGES: int = 19
const HOT_STAGES: int = 14
const DAMAGE_TICKS: int = 3
## The aim sways this far to both sides of the target, less when it is close.
const SWAY: float = 48.0 / 128.0
const CLOSE_SWAY: float = 16.0 / 128.0
const CLOSE_RANGE: float = 200.0 / 128.0
const SWAY_TURN: float = 0.125
## Half the width of the fire where it goes out.
const HALF_WIDTH: float = 0.6

var _weapon: WeaponData = null
var _shooter: Node3D = null
var _target: Node3D = null
var _aim: Vector3
var _muzzle: Callable
var _flames: Array[Flame] = []
var _ticks: int = 0
var _spawning: bool = true
var _from: Vector3
var _strip: BeamRenderer.Beam = null


## Starts the stream of `shooter`. `target` may be null for a shot at the ground point
## `ground_pos`. `muzzle` returns the transform of the nozzle at any time.
static func fire(
    weapon: WeaponData, shooter: Node3D, target: Node3D, ground_pos: Vector3, muzzle: Callable
) -> FlameStream:
    var stream := FlameStream.new()
    stream._weapon = weapon
    stream._shooter = shooter
    stream._target = target
    stream._aim = ground_pos
    stream._muzzle = muzzle
    stream._from = muzzle.call().origin
    World.spawn_container(World.Bucket.EFFECTS, shooter.get_parent()).add_child(stream)
    return stream


func _enter_tree() -> void:
    MatchClock.tick.connect(_on_tick)


func _exit_tree() -> void:
    if MatchClock.tick.is_connected(_on_tick):
        MatchClock.tick.disconnect(_on_tick)
    _drop_strip()


func _on_tick(frame: int) -> void:
    _spawning = _spawning and _ticks < TICKS and _can_go_on()
    if _spawning and _ticks % SPAWN_TICKS == 0:
        _spawn(frame)
    _ticks += 1
    for i in range(_flames.size() - 1, -1, -1):
        if not _advance(_flames[i]):
            _flames.remove_at(i)
    if _flames.is_empty() and not _spawning:
        MatchClock.tick.disconnect(_on_tick)
        _drop_strip()
        queue_free()
        return
    _show()


## The stream ends with the shooter, and when it drives away. It does not need its target.
func _can_go_on() -> bool:
    if not HealthComponent.is_alive(_shooter) or CombatComponent.is_out_of_play(_shooter):
        return false
    var mover := _shooter.get_node_or_null("MovementController") as MovementController
    return mover == null or not mover.is_moving()


func _spawn(frame: int) -> void:
    # Aboard a transport it has no place, and below a carryall the fire would follow it up.
    if is_instance_valid(_target) and not CombatComponent.is_out_of_play(_target):
        _aim = WeaponDetonation.body_middle(_target)
    _from = _muzzle.call().origin
    var way := _aim - _from
    var side := way.cross(Vector3.UP).normalized()
    var sway := _sway(way.length()) * sin(frame * SWAY_TURN)
    var direction := (way + side * sway).normalized()
    var flame := Flame.new()
    flame.position = _from
    flame.step = direction * SPEED
    # A flame is in its last stages when it is past the target. Every other one is slower
    # to burn out.
    flame.stage_ticks = _stage_ticks(way.length()) + (_ticks / SPAWN_TICKS) % 2
    _flames.append(flame)


static func _sway(distance: float) -> float:
    return CLOSE_SWAY if distance < CLOSE_RANGE else SWAY


static func _stage_ticks(distance: float) -> int:
    return floori(distance / SPEED / 15.0) + 1


## Moves a flame by one tick. False when it has burnt out or hit the ground.
func _advance(flame: Flame) -> bool:
    flame.position += flame.step
    flame.ticks += 1
    var stage := 1 + flame.ticks / flame.stage_ticks
    if stage > STAGES:
        return false
    var ground: float = TerrainSystem.get_height_at_world_smooth(flame.position)
    if ground > flame.position.y + RailgunShot.GROUND_TOLERANCE:
        return false
    if stage <= HOT_STAGES and flame.ticks % DAMAGE_TICKS == 0:
        _damage(flame.position)
    return true


func _damage(position: Vector3) -> void:
    if SpatialHash.instance == null:
        return
    # A freed node cannot be passed on. Without a shooter there is nobody to credit.
    var shooter: Node3D = _shooter if is_instance_valid(_shooter) else null
    var cell := CellUtil.world_to_cell(position)
    for victim in SpatialHash.instance.get_cell_victims(cell, position.y, shooter):
        # An earlier victim may have taken this one with it.
        if not is_instance_valid(victim):
            continue
        var stats := victim.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.is_wall and victim != _target:
            continue
        WeaponDetonation.scorch(_weapon, shooter, victim)


## Draws the fire from the nozzle, or from the last flame after it, to the first flame.
func _show() -> void:
    var way := _aim - _from
    # So far a flame gets that does not hit the ground.
    var reach := (_stage_ticks(way.length()) + 1) * STAGES * SPEED
    var head := 0.0
    var tail := 0.0 if _spawning else INF
    for flame in _flames:
        var distance := flame.position.distance_to(_from)
        head = maxf(head, distance)
        tail = minf(tail, distance)
    var to := _from + way.normalized() * reach
    if _strip == null:
        _strip = FxSystem.start_fire(_from, to, HALF_WIDTH)
        if _strip == null:
            return
    _strip.from = _from
    _strip.to = to
    _strip.head = head / reach
    _strip.tail = minf(tail / reach, _strip.head)
    _strip.sway = _sway(way.length()) / maxf(way.length(), SPEED)


func _drop_strip() -> void:
    if _strip:
        _strip.lasting = false
        # The renderer uses the record again for another beam.
        _strip = null
