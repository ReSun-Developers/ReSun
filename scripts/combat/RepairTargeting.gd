class_name RepairTargeting extends RefCounted

## Who a repair weapon (negative damage) may be used on: a damaged friend on the
## ground, of the kind the repairer mends. Infantry heals infantry, everything
## else repairs vehicles and aircraft. The kind decides and not the armour,
## because infantry in light armour is still no vehicle.


static func can_repair(repairer: Node3D, target: Node3D) -> bool:
    if not is_instance_valid(repairer) or not is_instance_valid(target) or target == repairer:
        return false
    if not target.is_inside_tree():
        return false
    var health := target.get_node_or_null("HealthComponent") as HealthComponent
    if health == null or health.current_health <= 0 or health.is_full_health():
        return false
    var own := repairer.get_node_or_null("StatsComponent") as StatsComponent
    var other := target.get_node_or_null("StatsComponent") as StatsComponent
    if own == null or other == null or own.player_id < 0 or other.player_id < 0:
        return false
    if PlayerManager.is_enemy(own.player_id, other.player_id):
        return false
    if other.is_infantry() != own.is_infantry():
        return false
    if not (other.is_infantry() or other.is_vehicle() or other.is_aircraft()):
        return false
    var mc := target.get_node_or_null("MovementController") as MovementController
    return mc == null or not mc.is_flying_mover()
