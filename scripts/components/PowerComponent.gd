# ponytail: thin data wrapper, grows when power grid connections are implemented
class_name PowerComponent extends Node

## Emitted when the structure stops or starts to work, for whichever reason.
signal power_state_changed(is_online: bool)
## Emitted when the output or drain changes, e.g. by a building upgrade.
signal power_changed
## Emitted when the owner switches the structure off or on, also when a low-power grid
## keeps it offline either way.
signal switched

## Every switched-off structure's PowerComponent, for the icon above it.
const SWITCHED_OFF_GROUP: StringName = &"switched_off"

@export var power: int = 0:
    set(value):
        if value == power:
            return
        power = value
        power_changed.emit()
## Data flag: this structure requires power to function (shuts down in low power).
@export var powered: bool = false

## Runtime state: true unless the owner's grid is in deficit or the owner switched the
## structure off. Deliberately not `is_powered`: that name means the data flag.
var is_online: bool = true
## True from when the owner switches the structure off until it is switched on again.
var is_switched_off: bool = false

var _is_supplied: bool = true


func configure(data: EntityData) -> void:
    power = data.power
    powered = data.powered


func is_powered() -> bool:
    return powered


func get_power_output() -> int:
    return power


## What the structure adds to its owner's grid now: nothing while switched off.
func get_grid_power() -> int:
    return 0 if is_switched_off else power


static func is_switched_off_on(entity: Node) -> bool:
    var component := entity.get_node_or_null("PowerComponent") as PowerComponent
    return component != null and component.is_switched_off


## Called by PowerGrid when the owning player's grid crosses the low-power
## boundary. Emits only on an actual state change.
func set_online(online: bool) -> void:
    _is_supplied = online
    _update_online()


func set_switched_off(off: bool) -> void:
    if off == is_switched_off:
        return
    is_switched_off = off
    if off:
        add_to_group(SWITCHED_OFF_GROUP)
    else:
        remove_from_group(SWITCHED_OFF_GROUP)
    # The grid answers first: a structure whose own drain causes low power must not
    # start to work in between.
    switched.emit()
    _update_online()


func _update_online() -> void:
    var online := _is_supplied and not is_switched_off
    if is_online == online:
        return
    is_online = online
    power_state_changed.emit(is_online)
