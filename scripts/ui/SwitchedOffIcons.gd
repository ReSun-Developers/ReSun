class_name SwitchedOffIcons extends Node2D

## Blinking icon over each structure that the local player has switched off (TS
## `POWEROFF.SHP`). Nobody else gets one, as in the original: they see only that the
## structure is dark and still.

const ICON: Texture2D = preload("res://assets/cursors/placeholders/zap-off.svg")
const ICON_COLOR := Color(1.0, 0.8, 0.2)
const BACKGROUND_COLOR := Color(0.0, 0.0, 0.0, 0.6)
## Icon size in pixels at the default camera zoom, and the smallest one.
const ICON_PX := 40.0
const MIN_ICON_PX := 20.0
const BLINK_SECONDS := 1.0

var _blink_time: float = 0.0


func _process(delta: float) -> void:
    _blink_time = fmod(_blink_time + delta, BLINK_SECONDS)
    queue_redraw()


## The structures that get an icon.
static func get_marked(tree: SceneTree) -> Array[Node3D]:
    var marked: Array[Node3D] = []
    for power in tree.get_nodes_in_group(PowerComponent.SWITCHED_OFF_GROUP):
        var structure := power.get_parent() as Node3D
        if structure == null or StructureTransitionComponent.is_active_on(structure):
            continue
        if PlayerManager.is_entity_local(structure, PlayerManager.get_local_player_id()):
            marked.append(structure)
    return marked


func _draw() -> void:
    var camera := get_viewport().get_camera_3d()
    if camera == null:
        return
    var zoom := SelectionOverlay.REFERENCE_CAMERA_SIZE / camera.size
    var size := maxf(ICON_PX * zoom, MIN_ICON_PX)
    var color := ICON_COLOR
    color.a = 1.0 if _blink_time < BLINK_SECONDS * 0.6 else 0.35
    for structure in get_marked(get_tree()):
        if camera.is_position_behind(structure.global_position):
            continue
        var center := camera.unproject_position(structure.global_position)
        draw_circle(center, size * 0.7, BACKGROUND_COLOR)
        draw_texture_rect(
            ICON, Rect2(center - Vector2.ONE * size * 0.5, Vector2.ONE * size), false, color
        )
