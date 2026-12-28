extends Node

# Shared by the tests of weapons that hit everybody on their way: railguns, sonic weapons.

const FROM := Vector2i(50, 50)
const TO := Vector2i(54, 50)
const HEALTH := 5000

var _ef: Node = null
var _ts: Node = null
var _sh: Node = null
var _root: Node3D = null


func _setup() -> void:
    _ts.init_grid(50, 50)
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    _drop_beams()


func _teardown() -> void:
    _drop_beams()
    _root.free()
    _sh.rebuild()


func _drop_beams() -> void:
    for beams: Variant in [FxSystem._beams, FxSystem._waves]:
        if is_instance_valid(beams):
            beams.free()


func _ticks(count: int) -> void:
    for i in count:
        MatchClock._advance_one_tick()


func _weapon(id: String) -> WeaponData:
    return load("res://games/ts/weapons/%s.tres" % id) as WeaponData


func _unit(cell: Vector2i, player: int, armor: String = "heavy", offset := Vector3.ZERO) -> Node3D:
    return _put(EntityData.EntityType.VEHICLE, cell, player, armor, offset)


func _put(
    type: int, cell: Vector2i, player: int, armor: String, offset := Vector3.ZERO, wall := false
) -> Node3D:
    var data := EntityData.new()
    data.id = "TEST_THING"
    data.entity_type = type
    data.armor = armor
    data.is_wall = wall
    var entity := Node3D.new()
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.configure(data)
    stats.player_id = player
    entity.add_child(stats)
    var health := HealthComponent.new()
    health.name = "HealthComponent"
    health.max_health = HEALTH
    health.current_health = HEALTH
    entity.add_child(health)
    entity.add_to_group("entities")
    _root.add_child(entity)
    entity.global_position = CellUtil.cell_to_world(cell) + offset
    return entity


func _shooter(weapon: WeaponData, offset := Vector3.ZERO) -> CombatComponent:
    var data := EntityData.new()
    data.id = "TEST_SHOOTER"
    data.weapons = [weapon] as Array[WeaponData]
    data.art_data = ArtData.new()
    data.art_data.primary_fire_offset = Vector3(0, 1, 0)
    var entity := _unit(FROM, 0, "heavy", offset)
    var combat := CombatComponent.new()
    combat.name = "CombatComponent"
    entity.add_child(combat)
    combat.configure(data)
    combat._resolve_siblings()
    return combat


func _fire(combat: CombatComponent, target: Node3D) -> void:
    _sh.rebuild()
    combat.set_target(target, true)
    combat._fire_channel(combat._channels[0])


func _taken(entity: Node3D) -> int:
    return HEALTH - (entity.get_node("HealthComponent") as HealthComponent).current_health
