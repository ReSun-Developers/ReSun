extends Node

var editor: Node3D = null

var _paint_strength: float = 50.0
var _paint_radius: int = 1
var _is_painting: bool = false
## Cells already painted or erased in the current stroke. Mouse motion repeats the
## brush many times per cell; Strength must still be applied only once.
var _stroke_cells: Dictionary = {}


func handle_input(event: InputEvent) -> void:
    if editor._active_tool in [editor.Tool.PAINT_RESOURCE, editor.Tool.ERASE]:
        if event is InputEventMouseButton:
            if event.button_index == MOUSE_BUTTON_LEFT:
                _is_painting = event.pressed
                _stroke_cells.clear()
                if _is_painting and editor._hovered_cell.x >= 0:
                    _apply_brush(editor._hovered_cell)
        elif event is InputEventMouseMotion and _is_painting:
            # A release over the UI is not passed on; without this the brush would go
            # on with no button held.
            _is_painting = event.button_mask & MOUSE_BUTTON_MASK_LEFT != 0
            if _is_painting and editor._hovered_cell.x >= 0:
                _apply_brush(editor._hovered_cell)


func set_strength(value: float) -> void:
    _paint_strength = value


func set_radius(value: float) -> void:
    _paint_radius = ceili(value)


func _apply_brush(center: Vector2i) -> void:
    var extent := _paint_radius - 1
    var resource_data: EntityData = null
    if editor._active_tool == editor.Tool.PAINT_RESOURCE:
        resource_data = EntityFactory.get_primary_resource_entity()
        if not resource_data:
            push_warning("ResourcePainter: no primary resource entity for the active game")
            # End the stroke so dragging on does not repeat the warning.
            _is_painting = false
            return
    for dx in range(-extent, extent + 1):
        for dz in range(-extent, extent + 1):
            var cell := center + Vector2i(dx, dz)
            if _stroke_cells.has(cell):
                continue
            _stroke_cells[cell] = true
            var key := str(cell.x) + "," + str(cell.y)
            if editor._active_tool == editor.Tool.PAINT_RESOURCE:
                _paint_resource_cell(cell, key, resource_data)
            elif editor._active_tool == editor.Tool.ERASE:
                _erase_resource_cell(cell, key)


func _paint_resource_cell(cell: Vector2i, key: String, resource_data: EntityData = null) -> void:
    if resource_data == null:
        resource_data = EntityFactory.get_primary_resource_entity()
    if not resource_data:
        push_warning("ResourcePainter: no primary resource entity for the active game")
        return
    if editor._painted_entities.has(key):
        var entry: Dictionary = editor._painted_entities[key]
        var node := entry.get("node") as Node3D
        if is_instance_valid(node):
            var res_comp := node.get_node_or_null("ResourceComponent") as ResourceComponent
            var hp := node.get_node_or_null("HealthComponent") as HealthComponent
            if res_comp and hp:
                res_comp.add_bales(_paint_strength / 100.0 * res_comp.get_bale_capacity())
                entry["data"]["current_health"] = hp.current_health
            return

    var health_val := roundi(_paint_strength / 100.0 * float(resource_data.strength))
    if health_val <= 0:
        return
    # Only the current health is partial: a lowered `strength` would lower the
    # maximum too and turn any amount into a full crystal.
    var overrides: Dictionary = {"spawn_health": health_val}
    var world_pos: Vector3 = editor._cell_world_pos(cell)
    var entity := (
        EntityFactory.spawn(
            resource_data.id,
            {"overrides": overrides, "world_pos": world_pos, "detached": true, "parent": editor}
        )
        as Node3D
    )
    if not entity:
        return
    var data: Dictionary = {"id": resource_data.id, "current_health": health_val}
    editor._painted_entities[key] = {"node": entity, "data": data}


func _erase_resource_cell(_cell: Vector2i, key: String) -> void:
    if not editor._painted_entities.has(key):
        return
    var entry: Dictionary = editor._painted_entities[key]
    var node := entry.get("node") as Node3D
    if not is_instance_valid(node):
        editor._painted_entities.erase(key)
        return
    var res_comp := node.get_node_or_null("ResourceComponent") as ResourceComponent
    var hp := node.get_node_or_null("HealthComponent") as HealthComponent
    # Not a resource crystal: trees, buildings and units are deleted by selection.
    if not res_comp or not hp:
        return
    var bales_to_remove: float = _paint_strength / 100.0 * res_comp.get_bale_capacity()
    res_comp.collect(bales_to_remove)
    entry["data"]["current_health"] = hp.current_health
    if hp.current_health <= 0 or res_comp.get_amount() <= 0.0:
        node.queue_free()
        editor._painted_entities.erase(key)
