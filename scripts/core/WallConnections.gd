class_name WallConnections extends RefCounted

## Joins walls to what stands beside them (ArtData.connects_to). Keeps the structures
## on the map by cell and updates only the walls next to a cell that changes.
## SpatialHash cannot serve here: it knows neither walls that are overlays nor the
## structures in the map editor, which are detached.

## Sides in the order of the bits of a mask: north, east, south, west.
const SIDES: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]


class Placed:
    var art: ArtComponent
    var foundation: Vector2i


## CellUtil.cell_key -> the structures on that cell (Array[Placed]). Several can share
## one: a tower that a map puts on a wall, or two maps while the editor swaps them.
static var _cells: Dictionary[int, Array] = {}


## Follows an entity from the moment it enters the tree. A detached one (a placement
## preview) joins its neighbours, but they do not join it.
static func track(art: ArtComponent, data: EntityData) -> void:
    if _takes_part(data):
        art.tree_entered.connect(_on_entered.bind(art, data))


static func _on_entered(art: ArtComponent, data: EntityData) -> void:
    # Fog may have made it a ghost already, before it had any shape.
    art.refresh_connections(true)
    var entity := art.get_parent() as Node3D
    if not entity.has_meta(EntityFactory.DETACHED_META):
        place(entity, data)


## Puts a structure on the map until it leaves the tree. The map editor calls this for
## its structures; all others get here by themselves.
static func place(entity: Node3D, data: EntityData) -> void:
    var art := entity.get_node_or_null("ArtComponent") as ArtComponent
    if art == null or not art.is_inside_tree() or not _takes_part(data):
        return
    var placed := Placed.new()
    placed.art = art
    placed.foundation = data.foundation
    var origin := CellUtil.world_to_cell_origin(entity.global_position, data.foundation)
    var cells := FoundationComponent.footprint_cells(data.foundation, origin)
    for cell in cells:
        _cells.get_or_add(CellUtil.cell_key(cell), []).append(placed)
    art.tree_exiting.connect(_remove.bind(placed, cells), CONNECT_ONE_SHOT)
    _refresh_around(cells)


static func _remove(placed: Placed, cells: Array[Vector2i]) -> void:
    for cell in cells:
        var key := CellUtil.cell_key(cell)
        _cells[key].erase(placed)
        if _cells[key].is_empty():
            _cells.erase(key)
    _refresh_around(cells)


## Updates an entity that has moved: a placement preview.
static func refresh(entity: Node3D) -> void:
    var art := entity.get_node_or_null("ArtComponent") as ArtComponent
    if art:
        art.refresh_connections()


## Shows the pieces of `body` that fit the neighbours of `cell`, or the sides in
## `joined_sides` when that is not negative.
static func show_pieces(body: Node3D, art: ArtData, cell: Vector2i, joined_sides: int = -1) -> void:
    var mask := joined_sides if joined_sides >= 0 else _mask_at(cell, art)
    for piece: Node3D in body.find_children("*__????", "Node3D", true, false):
        var fitting := String(piece.name).right(4)
        if fitting.is_valid_hex_number():
            piece.visible = (fitting.hex_to_int() >> mask) & 1 == 1


## Walls and what they can join, not what leaves its cells free (pavement, invisible
## lights).
static func _takes_part(data: EntityData) -> bool:
    if data.art_data == null or not data.blocks_cells:
        return false
    var is_structure := data.entity_type == EntityData.EntityType.BUILDING
    return is_structure or not data.art_data.connects_to.is_empty()


static func _refresh_around(cells: Array[Vector2i]) -> void:
    var done: Array[Placed] = []
    for cell in cells:
        for side in SIDES:
            for placed: Placed in _cells.get(CellUtil.cell_key(cell + side), []):
                if placed not in done:
                    done.append(placed)
                    placed.art.refresh_connections()


static func _mask_at(cell: Vector2i, art: ArtData) -> int:
    var mask := 0
    for i in SIDES.size():
        for placed: Placed in _cells.get(CellUtil.cell_key(cell + SIDES[i]), []):
            if (
                art.connects_to.has(placed.art.art_data.id)
                and _joins_on(placed.foundation, SIDES[i])
            ):
                mask |= 1 << i
    return mask


## A long structure, such as a gate, joins walls at its two ends only.
static func _joins_on(foundation: Vector2i, side: Vector2i) -> bool:
    return foundation.x == foundation.y or (foundation.x > foundation.y) == (side.x != 0)
