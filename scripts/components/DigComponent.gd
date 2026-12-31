class_name DigComponent extends Node

## Removes surface interactions for a dig, keeping orders and the owner's selection.
const DIGGING: StringName = &"digging_units"
const SENSORS: StringName = &"deployed_sensors"

var _left_groups: Array[StringName] = []
var _hit_layer: int
var _pick_layer: int
var _vision_active: bool
@onready var _unit: Node3D = get_parent() as Node3D
@onready var _mover: MovementController = _unit.get_node("MovementController")


func _ready() -> void:
    _mover.dig_phase_changed.connect(_phase_changed)
    _mover.digging_started.connect(_play_dirt)


static func is_digging(unit: Node) -> bool:
    return is_instance_valid(unit) and unit.is_in_group(DIGGING)


static func show_marker(unit: Node3D) -> bool:
    if not is_digging(unit) or not unit.is_inside_tree():
        return false
    var local: int = PlayerManager.get_local_player_id()
    if PlayerManager.is_entity_local(unit, local):
        return true
    var cell: Vector2i = CellUtil.world_to_cell(unit.global_position)
    for sensor: Node in unit.get_tree().get_nodes_in_group(SENSORS):
        var stats: StatsComponent = sensor.get_node("StatsComponent")
        if stats.player_id != local or sensor.is_queued_for_deletion():
            continue
        if (
            StructureTransitionComponent.is_active_on(sensor)
            or not HealthComponent.is_alive(sensor)
        ):
            continue
        var power: PowerComponent = sensor.get_node_or_null("PowerComponent")
        if power and not power.is_online:
            continue
        var center: Vector2i = CellUtil.world_to_cell((sensor as Node3D).global_position)
        if cell.distance_squared_to(center) <= stats.sight * stats.sight:
            return true
    return false


func _phase_changed(phase: MovementController.DigPhase) -> void:
    var below: bool = phase != MovementController.DigPhase.SURFACE
    if below == is_digging(_unit):
        return
    var vision: VisionComponent = _unit.get_node_or_null("VisionComponent")
    var select: SelectComponent = _unit.get_node_or_null("SelectComponent")
    var box: Area3D = _unit.get_node_or_null("HitboxComponent")
    if below:
        _unit.add_to_group(DIGGING)
        for group: StringName in CarryallComponent.PLAY_GROUPS:
            if _unit.is_in_group(group):
                _left_groups.append(group)
                _unit.remove_from_group(group)
        if box:
            _hit_layer = box.collision_layer
            box.collision_layer = 0
        if select:
            _pick_layer = select.collision_layer
            select.collision_layer = 0
        if vision:
            _vision_active = vision.is_physics_processing()
            vision.suspend()
            vision.set_physics_process(false)
        if select and SelectionManager.hovered_entity == select:
            SelectionManager.clear_hover_preview()
        if (
            select
            and select.is_selected
            and not PlayerManager.is_entity_local(_unit, PlayerManager.get_local_player_id())
        ):
            SelectionManager.remove_entity(select)
    else:
        _unit.remove_from_group(DIGGING)
        for group: StringName in _left_groups:
            _unit.add_to_group(group)
        _left_groups.clear()
        if box:
            box.collision_layer = _hit_layer
        if select:
            select.collision_layer = _pick_layer
        if vision:
            vision.set_physics_process(_vision_active)
    SpatialHash.instance.rebuild()


func _play_dirt(_climbing: bool) -> void:
    var data: Locomotor = _mover.get_locomotor_data()
    var pos: Vector3 = _unit.global_position
    if data.dig_fx:
        FxSystem.play(data.dig_fx, Transform3D(Basis.IDENTITY, pos))
    if data.dig_sound.is_empty():
        return
    if (
        not ShroudSystem.is_grid_ready()
        or ShroudSystem.is_cell_visible_to_local(CellUtil.world_to_cell(pos))
    ):
        AudioManager.play_sound(data.dig_sound, pos)
