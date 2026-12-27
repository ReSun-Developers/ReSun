class_name UpgradeHostComponent extends Node

## The upgrades plugged into a structure (TS `PowersUpBuilding`), oldest first. An
## upgrade is no entity of its own: it adds its power to the host, and the first one
## with weapons arms it. So whatever happens to the host happens to its upgrades.
##
## Attached to structures with `EntityData.upgrade_slots` > 0.

signal upgrades_changed

const COMPONENT_NAME: String = "UpgradeHostComponent"

var _data: EntityData = null
var _upgrades: Array[EntityData] = []
## Slot of the upgrade whose weapons the host carries, -1 = its own.
var _armed_slot: int = -1


static func of(entity: Node) -> UpgradeHostComponent:
    if not is_instance_valid(entity):
        return null
    return entity.get_node_or_null(COMPONENT_NAME) as UpgradeHostComponent


func configure(data: EntityData) -> void:
    _data = data


## Whether `player_id` may place `upgrade` here now.
func accepts(upgrade: EntityData, player_id: int) -> bool:
    var host := get_parent()
    var stats := host.get_node_or_null("StatsComponent") as StatsComponent
    var health := host.get_node_or_null("HealthComponent") as HealthComponent
    return (
        _has_room_for(upgrade)
        and stats != null
        and stats.player_id == player_id
        and (health == null or health.current_health > 0)
        and not host.is_queued_for_deletion()
        and not StructureTransitionComponent.is_active_on(host)
    )


## Plugs `upgrade` in and repairs the host completely. Returns false when the
## upgrade belongs on another structure or every slot is taken.
func install(upgrade: EntityData) -> bool:
    if not _has_room_for(upgrade):
        return false
    _upgrades.append(upgrade)
    var health := get_parent().get_node_or_null("HealthComponent") as HealthComponent
    if health:
        health.reset_health()
    _apply()
    return true


## Takes the newest upgrade out and returns it, or null without one.
func remove_last() -> EntityData:
    if _upgrades.is_empty():
        return null
    var removed: EntityData = _upgrades.pop_back()
    _apply()
    return removed


func get_upgrades() -> Array[EntityData]:
    return _upgrades


func _has_room_for(upgrade: EntityData) -> bool:
    return (
        upgrade != null
        and upgrade.is_upgrade()
        and upgrade.powers_up_building == _data.id
        and _upgrades.size() < _data.upgrade_slots
    )


func _apply() -> void:
    var power := get_parent().get_node_or_null("PowerComponent") as PowerComponent
    if power:
        var total := _data.power
        for upgrade in _upgrades:
            total += upgrade.power
        power.power = total
    _arm()
    upgrades_changed.emit()


func _arm() -> void:
    var slot := -1
    for i in _upgrades.size():
        if not _upgrades[i].weapons.is_empty():
            slot = i
            break
    if slot == _armed_slot:
        return
    _armed_slot = slot
    EntityFactory.replace_weapons(get_parent(), _data if slot < 0 else _mounted(slot))


## The upgrade as a part of the host: its sockets are relative to the host's origin,
## and the turret turns at the host's speed (TS reads `ROT` from the host).
func _mounted(slot: int) -> EntityData:
    var mounted := _upgrades[slot].duplicate() as EntityData
    mounted.rotation_speed = _data.rotation_speed
    if mounted.art_data and _data.art_data:
        mounted.art_data = mounted.art_data.duplicate() as ArtData
        var sockets: Array[SocketData] = []
        for socket in mounted.art_data.sockets:
            var moved := socket.duplicate() as SocketData
            moved.pivot.origin += _data.art_data.upgrade_position(slot)
            sockets.append(moved)
        mounted.art_data.sockets = sockets
    return mounted
