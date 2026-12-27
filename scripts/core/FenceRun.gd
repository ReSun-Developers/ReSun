class_name FenceRun extends RefCounted

## The sections of a laser fence between two posts: all of them or none. They are on while
## both posts work. Posts side by side have a run without sections.

## CellUtil.cell_key -> the run with a section on that cell.
static var _by_cell: Dictionary[int, FenceRun] = {}

## Direction from the first post to the second, one of WallConnections.SIDES.
var side: Vector2i = Vector2i.ZERO
var cells: Array[Vector2i] = []
var sections: Array[Node3D] = []

var _first: FencePostComponent = null
var _second: FencePostComponent = null


static func at(cell: Vector2i) -> FenceRun:
    return _by_cell.get(CellUtil.cell_key(cell))


## The runs that a post of type `post_data` would have at `cell`, not built yet.
static func find(post_data: EntityData, cell: Vector2i, player_id: int) -> Array[FenceRun]:
    var found: Array[FenceRun] = []
    for direction in WallConnections.SIDES:
        var run := FenceRun.new()
        run.side = direction
        for distance in range(1, post_data.fence_range + 1):
            var next := cell + direction * distance
            if SpatialHash.instance.is_cell_free_for_fence(next):
                run.cells.append(next)
                continue
            run._second = _post_at(next, post_data.id, player_id)
            if run._second:
                found.append(run)
            break
    return found


## Bits of the sides, as WallConnections uses them.
static func mask_of(sides: Array[Vector2i]) -> int:
    var mask := 0
    for direction in sides:
        mask |= 1 << WallConnections.SIDES.find(direction)
    return mask


## True when the player can place `data` on this cell although a section is there: a post
## splits the run, and a gate replaces it.
static func gives_way_to(data: EntityData, cell: Vector2i, player_id: int) -> bool:
    var run := at(cell)
    if run == null or run._first.player_id() != player_id:
        return false
    if not data.gate and data.id != run._first.data.id:
        return false
    return SpatialHash.instance.get_cell_occupancy(cell).units.is_empty()


## Removes the runs that a structure is placed on.
static func clear_way(placed_on: Array[Vector2i]) -> void:
    for cell in placed_on:
        var run := at(cell)
        if run:
            run.remove(false)


static func burn_resources(burnt: Array[Vector2i]) -> void:
    if burnt.is_empty():
        return
    for node in SpatialHash.instance.get_tree().get_nodes_in_group("resources"):
        var resource := node as Node3D
        if resource and CellUtil.world_to_cell(resource.global_position) in burnt:
            var health := resource.get_node_or_null("HealthComponent") as HealthComponent
            if health:
                health.kill()


static func _post_at(cell: Vector2i, post_id: String, player_id: int) -> FencePostComponent:
    var entity: Variant = SpatialHash.instance.get_building_cells().get(CellUtil.cell_key(cell))
    var post := FencePostComponent.of(entity) if is_instance_valid(entity) else null
    if post == null or post.data.id != post_id or post.player_id() != player_id:
        return null
    var health := (entity as Node).get_node_or_null("HealthComponent") as HealthComponent
    var is_lost := (entity as Node).is_queued_for_deletion()
    return null if is_lost or (health and health.current_health <= 0) else post


## Position of a section on `cell`.
static func section_position(cell: Vector2i) -> Vector3:
    var position := CellUtil.cell_to_world(cell)
    position.y = TerrainSystem.get_cell_max_height(cell)
    return position


## Sides a section of this run joins: along the run only.
func section_mask() -> int:
    return mask_of([side, -side])


func build(first: FencePostComponent) -> void:
    _first = first
    first.runs[side] = self
    _second.runs[-side] = self
    for cell in cells:
        var section := (
            (
                EntityFactory
                . spawn(
                    first.data.fence_section,
                    {
                        "world_pos": section_position(cell),
                        "player_id": first.player_id(),
                        "parent": first.get_parent().get_parent(),
                    }
                )
            )
            as Node3D
        )
        if section == null:
            continue
        sections.append(section)
        _by_cell[CellUtil.cell_key(cell)] = self
        var art := section.get_node_or_null("ArtComponent") as ArtComponent
        if art:
            art.join_sides(section_mask())
    _second.show_runs()
    refresh()


func refresh() -> void:
    var on := _first.is_working() and _second.is_working()
    for section in sections:
        EnergyBarrierComponent.of(section).set_on(on)


## Takes the run off both posts and the map. The sections free their cells at once.
func remove(destroyed: bool) -> void:
    _first.runs.erase(side)
    _second.runs.erase(-side)
    for cell in cells:
        _by_cell.erase(CellUtil.cell_key(cell))
    for section in sections:
        # The whole map may be going away, and the sections before the post.
        if not is_instance_valid(section) or not section.is_inside_tree():
            continue
        EnergyBarrierComponent.of(section).withdraw()
        if destroyed:
            var data := EntityFactory.get_entity_data(_first.data.fence_section)
            AudioManager.play_random(data.sound_die.split(",", false), section.global_position)
        GhostDepot.capture_entity(section)
        section.queue_free()
    sections.clear()
    for post: FencePostComponent in [_first, _second]:
        if post.is_inside_tree():
            post.show_runs()
