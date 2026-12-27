class_name CellUtil

const CELL_SIZE: float = 2.0
const SQRT2: float = 1.41421356237
const CELL_KEY_OFFSET: int = 512
## How closely a line is looked at for the cells under it, in cells.
const LINE_STEP: float = 0.125


# Centered coordinate system: diamond center at world origin (0,0,0).
# cell_to_world returns coords centered at origin using (W+H)/2 offset.
# grid_cells defaults to TerrainSystem.grid_cells when omitted.
static func world_to_cell(world_pos: Vector3, grid_cells: Vector2i = Vector2i.ZERO) -> Vector2i:
    var gc := _resolve_grid_cells(grid_cells)
    var center: float = float(gc.x + gc.y) * 0.5
    var vx := floori(world_pos.x / CELL_SIZE + center)
    var vz := floori(world_pos.z / CELL_SIZE + center)
    return Vector2i(vx, vz)


static func cell_to_world(cell: Vector2i, grid_cells: Vector2i = Vector2i.ZERO) -> Vector3:
    var gc := _resolve_grid_cells(grid_cells)
    var center: float = float(gc.x + gc.y) * 0.5
    var cx := (cell.x + 0.5 - center) * CELL_SIZE
    var cz := (cell.y + 0.5 - center) * CELL_SIZE
    return Vector3(cx, 0.0, cz)


## World position of a vertex-grid point: same centered transform as
## cell_to_world, but at the raw vertex index (a cell's corners) instead of
## the cell center.
static func vertex_to_world(vertex: Vector2i, grid_cells: Vector2i = Vector2i.ZERO) -> Vector3:
    var gc := _resolve_grid_cells(grid_cells)
    var center: float = float(gc.x + gc.y) * 0.5
    var vx := (float(vertex.x) - center) * CELL_SIZE
    var vz := (float(vertex.y) - center) * CELL_SIZE
    return Vector3(vx, 0.0, vz)


static var _cached_grid_cells: Vector2i = Vector2i.ZERO
static var _grid_cache_valid := false


static func _resolve_grid_cells(grid_cells: Vector2i) -> Vector2i:
    if grid_cells != Vector2i.ZERO:
        return grid_cells
    if _grid_cache_valid:
        return _cached_grid_cells
    var tree: SceneTree = Engine.get_main_loop() as SceneTree
    if not tree:
        _cached_grid_cells = Vector2i(50, 50)
        _grid_cache_valid = true
        return _cached_grid_cells
    var ts: Node = tree.root.get_node_or_null("TerrainSystem")
    _cached_grid_cells = ts.grid_cells if ts else Vector2i(50, 50)
    _grid_cache_valid = true
    return _cached_grid_cells


## Invalidates the cached grid size. Called by TerrainSystem when the grid is
## (re)initialized or the terrain node enters/leaves the tree.
static func notify_grid_changed() -> void:
    _grid_cache_valid = false


static func cell_key(cell: Vector2i) -> int:
    return (cell.x + CELL_KEY_OFFSET) << 16 | (cell.y + CELL_KEY_OFFSET) & 0xFFFF


## The cell a `cell_key` was made from.
static func cell_from_key(key: int) -> Vector2i:
    return Vector2i((key >> 16) - CELL_KEY_OFFSET, (key & 0xFFFF) - CELL_KEY_OFFSET)


static func cell_key_str(cell: Vector2i) -> String:
    return str(cell.x) + "," + str(cell.y)


## Level-scoped cell identity: `cell_key(cell)` for level 0 (bit-identical), a
## distinct key for each deck level above ground. Movement/occupancy identity
## becomes `(cell, level)` without touching `cell_key`.
static func cell_level_key(cell: Vector2i, level: int) -> int:
    return cell_key(cell) | (level << 32)


## String form of `cell_level_key` ("x,y,level"), matching "x,y" at level 0.
static func cell_level_key_str(cell: Vector2i, level: int) -> String:
    return "%d,%d,%d" % [cell.x, cell.y, level]


## The cells under the straight line between two world points, in its order: one point of
## the line in each of them, the first being `from`.
static func points_in_cells(from: Vector3, to: Vector3) -> PackedVector3Array:
    var points := PackedVector3Array([from])
    var cell := world_to_cell(from)
    var steps := ceili(from.distance_to(to) / (LINE_STEP * CELL_SIZE))
    for i in range(1, steps + 1):
        var point := from.lerp(to, float(i) / steps)
        var next := world_to_cell(point)
        if next != cell:
            cell = next
            points.append(point)
    return points


static func heuristic(a: Vector2i, b: Vector2i) -> float:
    var dx: float = abs(float(a.x - b.x))
    var dy: float = abs(float(a.y - b.y))
    return max(dx, dy) + (SQRT2 - 1.0) * min(dx, dy)


static func cell_origin_to_world(
    origin: Vector2i, footprint: Vector2i, grid_cells: Vector2i = Vector2i.ZERO
) -> Vector3:
    var gc: Vector2i = _resolve_grid_cells(grid_cells)
    var center: float = float(gc.x + gc.y) * 0.5
    var cx: float = (origin.x + footprint.x * 0.5 - center) * CELL_SIZE
    var cz: float = (origin.y + footprint.y * 0.5 - center) * CELL_SIZE
    return Vector3(cx, 0.0, cz)


static func world_to_cell_origin(
    world_pos: Vector3, footprint: Vector2i, grid_cells: Vector2i = Vector2i.ZERO
) -> Vector2i:
    var gc: Vector2i = _resolve_grid_cells(grid_cells)
    var center: float = float(gc.x + gc.y) * 0.5
    return Vector2i(
        roundi(world_pos.x / CELL_SIZE + center - footprint.x * 0.5),
        roundi(world_pos.z / CELL_SIZE + center - footprint.y * 0.5)
    )


static func get_max_height(origin: Vector2i, footprint: Vector2i, get_height: Callable) -> float:
    var max_h := 0.0
    for dx in footprint.x:
        for dz in footprint.y:
            var cell := origin + Vector2i(dx, dz)
            var h: float = get_height.call(cell)
            max_h = maxf(max_h, h)
    return max_h


## Transform for a corner-pivot tile: positions the mesh so its footprint is
## centered on `center` and rotation happens about that center, not the mesh's
## corner pivot. `half` is the pivot -> foundation-center vector (the horizontal
## half-size of the tile's AABB). Corner-pivot tiles place the mesh origin at a
## footprint corner, so the instance origin must be offset by the *rotated*
## half-size to keep the footprint anchored on `center`.
static func tile_transform(center: Vector3, rotation_deg: float, half: Vector3) -> Transform3D:
    var basis := Basis(Vector3.UP, deg_to_rad(rotation_deg))
    return Transform3D(basis, center - basis * half)


static func spiral_first_free(center: Vector2i, max_radius: int, is_occupied: Callable) -> Vector2i:
    if not is_occupied.call(center):
        return center
    for radius in range(1, max_radius + 1):
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if abs(dx) != radius and abs(dz) != radius:
                    continue
                var cell := center + Vector2i(dx, dz)
                if not is_occupied.call(cell):
                    return cell
    return center


## Like `spiral_first_free`, but of the free cells in the innermost ring that has one it
## takes the nearest to `from`.
static func spiral_nearest_free(
    center: Vector2i, max_radius: int, is_occupied: Callable, from: Vector2i
) -> Vector2i:
    var first := spiral_first_free(center, max_radius, is_occupied)
    var ring := maxi(absi(first.x - center.x), absi(first.y - center.y))
    var best := first
    for dx in range(-ring, ring + 1):
        for dz in range(-ring, ring + 1):
            if absi(dx) != ring and absi(dz) != ring:
                continue
            var cell := center + Vector2i(dx, dz)
            if (
                (cell - from).length_squared() < (best - from).length_squared()
                and not is_occupied.call(cell)
            ):
                best = cell
    return best


static func is_in_diamond(cell: Vector2i, grid_cells: Vector2i) -> bool:
    var w: int = grid_cells.x
    var h: int = grid_cells.y
    if w <= 0 or h <= 0:
        return false
    var sum: int = cell.x + cell.y + 1
    var difference: int = cell.x - cell.y
    return sum >= w and sum < w + 2 * h and difference >= -w and difference < w


static func get_diamond_extent(grid_cells: Vector2i) -> Vector2i:
    var extent: int = maxi(grid_cells.x + grid_cells.y, 1)
    return Vector2i(extent, extent)
