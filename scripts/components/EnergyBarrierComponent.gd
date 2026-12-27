class_name EnergyBarrierComponent extends Node

## One cell of a fence or wall made of energy, which something else switches on and
## off. On, it is solid for every ground unit, also for those of its owner, and destroys
## those that are in its cell at that moment. Off, everybody walks through. Nothing can
## be built in its cell in either state.

signal state_changed(is_on: bool)

const COMPONENT_NAME: String = "EnergyBarrierComponent"
## Shots that fly higher than this above the ground pass over it.
const SHOT_HEIGHT: float = 0.6 * CellUtil.CELL_SIZE

var is_on: bool = false

var _cell: Vector2i = Vector2i.ZERO
var _registered: bool = false


static func of(entity: Node) -> EnergyBarrierComponent:
    if not is_instance_valid(entity):
        return null
    return entity.get_node_or_null(COMPONENT_NAME) as EnergyBarrierComponent


func _ready() -> void:
    if Engine.is_editor_hint():
        return
    var entity := get_parent() as Node3D
    if entity == null or entity.has_meta(EntityFactory.DETACHED_META) or not SpatialHash.instance:
        return
    _cell = CellUtil.world_to_cell(entity.global_position)
    SpatialHash.instance.register_energy_barrier(_cell, self)
    _registered = true


func _exit_tree() -> void:
    withdraw()


## Gives the cell back at once, for a structure that is about to be freed.
func withdraw() -> void:
    set_on(false)
    if _registered and SpatialHash.instance:
        SpatialHash.instance.unregister_energy_barrier(_cell, self)
    _registered = false


func set_on(on: bool) -> void:
    if on == is_on or not _registered:
        return
    is_on = on
    if on:
        SpatialHash.instance.register_building_cells([_cell], get_parent() as Node3D)
        _destroy_occupants()
    elif SpatialHash.instance:
        SpatialHash.instance.unregister_building_cells([_cell])
    state_changed.emit(is_on)


## Destroys a unit that got into the cell. Units above and below the ground are not in it.
func touch(unit: Node3D) -> void:
    var mover := unit.get_node_or_null("MovementController") as MovementController
    if not is_on or mover == null or mover.get_surface_level() > 0:
        return
    if mover.is_flying_mover() or mover.is_underground():
        return
    var health := unit.get_node_or_null("HealthComponent") as HealthComponent
    if health and CellUtil.world_to_cell(unit.global_position) == _cell:
        health.kill()


## Whether a projectile at `position` ends here. Guided ones and those with a high arc,
## which the flight does not show, pass, and so does everything from the owner's side.
func stops_shot(projectile: ProjectileData, shooter_id: int, position: Vector3) -> bool:
    if not is_on or projectile.is_guided:
        return false
    if projectile.is_high_arc or projectile.is_very_high_arc:
        return false
    var entity := get_parent() as Node3D
    if position.y - entity.global_position.y >= SHOT_HEIGHT:
        return false
    var stats := entity.get_node_or_null("StatsComponent") as StatsComponent
    var owner_id := stats.player_id if stats else -1
    if shooter_id < 0 or owner_id < 0:
        return true
    return PlayerManager.is_enemy(owner_id, shooter_id)


## The spatial hash is one step behind, so a unit can be listed in a cell beside this one.
func _destroy_occupants() -> void:
    for x in range(-1, 2):
        for y in range(-1, 2):
            for entry in SpatialHash.instance.get_entries(_cell + Vector2i(x, y)):
                if entry["mc"] != null and is_instance_valid(entry["node"]):
                    touch(entry["node"])
