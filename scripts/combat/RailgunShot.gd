class_name RailgunShot extends RefCounted

## The shot of a railgun: a straight line from the muzzle to the target that hits
## everybody on it once, friend and foe, but not the shooter. It ends at the target.

## How far beside the line the middle of a unit may be (TS `RailgunDamageRadius`, 128
## leptons). A structure is hit wherever the line crosses its cells.
const HALF_WIDTH: float = 0.5 * CellUtil.CELL_SIZE
## Ground that rises less than this above the line does not stop it.
const GROUND_TOLERANCE: float = 0.5 * TerrainSystem.HEIGHT_STEP


## Damages everybody on the line and returns its end. `target` may be null for a shot at
## the ground point `ground_pos`. Rising ground stops the shot; it does no damage then, also
## not to those before it, as in the original.
static func fire(
    weapon: WeaponData,
    shooter: Node3D,
    base_damage: int,
    target: Node3D,
    ground_pos: Vector3,
    from: Vector3
) -> Vector3:
    var to := WeaponDetonation.body_middle(target) if target else ground_pos
    var end := _end_of_line(from, to)
    if end != to:
        return end
    var victims: Array[Node3D] = []
    # The cell of the muzzle is left out.
    for point in CellUtil.points_in_cells(from, to).slice(1):
        for node in _in_cell(point, shooter):
            if not victims.has(node) and _is_on_line(node, from, to):
                victims.append(node)
    if target and not victims.has(target):
        victims.append(target)
    for victim in victims:
        # An earlier victim may have taken this one with it.
        if is_instance_valid(victim):
            WeaponDetonation.strike(weapon, shooter, base_damage, victim)
    return to


static func _in_cell(point: Vector3, shooter: Node3D) -> Array[Node3D]:
    if SpatialHash.instance == null:
        return []
    return SpatialHash.instance.get_cell_victims(CellUtil.world_to_cell(point), point.y, shooter)


## Where the line meets rising ground, or `to`.
static func _end_of_line(from: Vector3, to: Vector3) -> Vector3:
    var start_cell := CellUtil.world_to_cell(from)
    var steps := ceili(from.distance_to(to) / (CellUtil.LINE_STEP * CellUtil.CELL_SIZE))
    for i in range(1, steps):
        var point := from.lerp(to, float(i) / steps)
        var ground: float = TerrainSystem.get_height_at_world_smooth(point)
        if ground > point.y + GROUND_TOLERANCE and CellUtil.world_to_cell(point) != start_cell:
            return point
    return to


static func _is_on_line(node: Node3D, from: Vector3, to: Vector3) -> bool:
    var stats := node.get_node_or_null("StatsComponent") as StatsComponent
    if stats and stats.is_structure():
        return not stats.is_wall
    var line := Vector2(to.x - from.x, to.z - from.z).normalized()
    var beside := Vector2(node.global_position.x - from.x, node.global_position.z - from.z)
    return absf(line.cross(beside)) < HALF_WIDTH
