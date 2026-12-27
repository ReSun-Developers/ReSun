class_name PowerOrderGenerator extends OrderGenerator

## Power mode: a click switches one of the player's own structures off, or on again.


func resolve(
    target: Node3D,
    _target_cell: Vector2i,
    _target_pos: Vector3,
    _modifiers: Dictionary,
) -> OrderResolution:
    if not BuildingManager.can_switch_power(target) or _is_building_up(target):
        return OrderResolution.new(CursorState.Type.POWER_BLOCKED, [])
    var building := target
    # Decided now and not when the order runs: the player answers to what is on screen.
    var on := PowerComponent.is_switched_off_on(building)
    var result := OrderResult.new(
        CursorState.Type.POWER,
        20,
        building,
        Vector3.ZERO,
        false,
        func() -> void: _switch(building, on),
        "",
    )
    return OrderResolution.new(CursorState.Type.POWER, [result])


func cancel() -> void:
    pass


## A placed structure works at once, but the player does not see it yet. Only the mode asks
## this: BuildingManager must not decide by an animation, which may differ between machines.
func _is_building_up(building: Node3D) -> bool:
    var art := building.get_node_or_null("ArtComponent") as ArtComponent
    return art != null and art.is_building_up()


func _switch(building: Node3D, on: bool) -> void:
    if is_instance_valid(building):
        BuildingManager.switch_power(building, on)
