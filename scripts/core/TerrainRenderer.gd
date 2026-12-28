extends Node

## Draws the terrain tiles of the map. The cells are split into square chunks with one
## MultiMesh per kind of tile, so there is no limit to the number of cells, the engine
## skips the chunks that the camera does not see, and a changed cell only rebuilds its
## chunk. The tiles are read from TerrainSystem once per frame, after all its changes.
## A large map has thousands of MultiMeshes. They are no nodes, because searches through
## the scene tree would take longer with each of them.

## Cells along one side of a chunk.
const CHUNK_SIZE: int = 16
## Kind of tile for cells without art.
const PLACEHOLDER: String = "PINK"
## Size of a transform in `MultiMesh.buffer`.
const FLOATS_PER_TILE: int = 12

var _terrain_scene: PackedScene
var _mesh_cache: Dictionary = {}
var _glb_instance: Node = null
## Chunk -> kind of tile -> its MultiMesh.
var _chunks: Dictionary[Vector2i, Dictionary] = {}
## MultiMesh -> what shows it (RenderingServer instance).
var _instances: Dictionary[MultiMesh, RID] = {}
## Chunks to build again before the next frame is drawn, as a set.
var _changed_chunks: Dictionary[Vector2i, bool] = {}
## Pin, object, type, variant and rotation of a cell -> what `_look_of` gives for it. Kept
## while chunks are built, as many cells are alike.
var _looks: Dictionary[Array, Array] = {}
## Families without art that were already reported, as a set.
var _reported: Dictionary[String, bool] = {}
var _lat_ground := LatGround.new()


func _ready() -> void:
    _terrain_scene = TerrainCatalog.load_terrain_scene()
    _extract_meshes()
    _add_placeholder_mesh()
    _reload_ground()
    TerrainSystem.cell_changed.connect(_on_cell_changed)
    TerrainSystem.land_type_changed.connect(_lat_ground.update_cell)
    TerrainSystem.cliffs_changed.connect(_lat_ground.update_cell)
    TerrainSystem.grid_initialized.connect(_lat_ground.rebuild_cells)
    TerrainCatalog.theater_changed.connect(_reload_ground)
    var extent := CellUtil.get_diamond_extent(TerrainSystem.grid_cells)
    for y in ceili(float(extent.y) / CHUNK_SIZE):
        for x in ceili(float(extent.x) / CHUNK_SIZE):
            _mark_changed(Vector2i(x, y))


func _exit_tree() -> void:
    if TerrainSystem.cell_changed.is_connected(_on_cell_changed):
        TerrainSystem.cell_changed.disconnect(_on_cell_changed)
        TerrainSystem.land_type_changed.disconnect(_lat_ground.update_cell)
        TerrainSystem.cliffs_changed.disconnect(_lat_ground.update_cell)
        TerrainSystem.grid_initialized.disconnect(_lat_ground.rebuild_cells)
        TerrainCatalog.theater_changed.disconnect(_reload_ground)
    clear_all()
    if _glb_instance:
        _glb_instance.queue_free()
        _glb_instance = null


func _extract_meshes() -> void:
    var instance := _terrain_scene.instantiate()
    _find_all_meshes(instance)
    instance.visible = false
    _glb_instance = instance


func _find_all_meshes(node: Node) -> void:
    if node is MeshInstance3D:
        var raw_name := node.name
        var clean_name := raw_name.trim_suffix("_3D")
        if not _mesh_cache.has(clean_name):
            var mesh_dupe: ArrayMesh = node.mesh.duplicate()
            var mats: Array = []
            for i in mesh_dupe.get_surface_count():
                var mat: Material = node.mesh.surface_get_material(i)
                if not mat:
                    mat = node.get_surface_override_material(i)
                if mat:
                    mat = mat.duplicate()
                    mesh_dupe.surface_set_material(i, mat)
                mats.append(mat)
            # Corner-pivot convention: the mesh origin is a footprint corner, so
            # the horizontal half-size is the pivot -> foundation-center vector.
            var aabb := mesh_dupe.get_aabb()
            _mesh_cache[clean_name] = {
                "mesh": mesh_dupe,
                "materials": mats,
                "half": Vector3(aabb.size.x * 0.5, 0.0, aabb.size.z * 0.5),
            }
    for child in node.get_children():
        _find_all_meshes(child)


func _add_placeholder_mesh() -> void:
    var box := BoxMesh.new()
    box.size = Vector3(CellUtil.CELL_SIZE, TerrainSystem.HEIGHT_STEP, CellUtil.CELL_SIZE)
    var material := StandardMaterial3D.new()
    material.albedo_color = Color(1.0, 0.0, 1.0)
    box.material = material
    _mesh_cache[PLACEHOLDER] = {"mesh": box, "materials": [], "half": Vector3.ZERO}


## Gives the ground surfaces of all tiles the look of the active theater: the blending
## LAT material, or the tiles' own materials when there is no ground texture. Water,
## cliff, shore and road surfaces always keep their own.
func _reload_ground() -> void:
    _lat_ground.reload()
    var art := TerrainCatalog.get_art("clear01")
    if art == null:
        return
    for mesh_name in _mesh_cache:
        var mesh: Mesh = _mesh_cache[mesh_name]["mesh"]
        var materials: Array = _mesh_cache[mesh_name]["materials"]
        for i in materials.size():
            var own := materials[i] as BaseMaterial3D
            if own == null or not art.ground_materials.has(own.resource_name):
                continue
            mesh.surface_set_material(
                i, _lat_ground.material_for(own) if _lat_ground.has_textures() else own
            )


## Removes all tiles until their cells change again.
func clear_all() -> void:
    for instance: RID in _instances.values():
        RenderingServer.free_rid(instance)
    _instances.clear()
    _chunks.clear()
    _changed_chunks.clear()


## Builds the chunks whose cells have changed. Runs by itself at the end of the frame.
func draw_changes() -> void:
    _looks.clear()
    for chunk in _changed_chunks:
        _draw_chunk(chunk)
    _changed_chunks.clear()


## The tiles of one chunk as they are on the map now: kind of tile -> transforms of its
## cells in the layout of `MultiMesh.buffer`.
func chunk_tiles(chunk: Vector2i) -> Dictionary[String, PackedFloat32Array]:
    var tiles: Dictionary[String, PackedFloat32Array] = {}
    var first := chunk * CHUNK_SIZE
    for z in range(first.y, first.y + CHUNK_SIZE):
        for x in range(first.x, first.x + CHUNK_SIZE):
            var cell := Vector2i(x, z)
            var data := TerrainSystem.get_cell(cell)
            if not data.is_empty():
                _add_tile(tiles, cell, data)
    return tiles


func _add_tile(
    tiles: Dictionary[String, PackedFloat32Array], cell: Vector2i, data: Dictionary
) -> void:
    var key: Array = [
        TerrainSystem.get_pin(cell),
        data.get("object_id", ""),
        data["type"],
        data["variant"],
        data["rotation"],
    ]
    var look: Array = _looks.get(key, [])
    if look.is_empty():
        look = _look_of(cell, data)
        _looks[key] = look
    var tile: PackedFloat32Array = look[1].duplicate()
    var center := CellUtil.cell_to_world(cell)
    tile[3] += center.x
    tile[7] = data["height"] * TerrainSystem.HEIGHT_STEP
    tile[11] += center.z
    if not tiles.has(look[0]):
        tiles[look[0]] = PackedFloat32Array()
    tiles[look[0]].append_array(tile)


## Kind of tile that shows a cell, and its transform for a cell at the world origin.
func _look_of(cell: Vector2i, data: Dictionary) -> Array:
    var resolution: TerrainArtData.ArtResolution = TerrainCatalog.resolve_cell_art(data, cell)
    var mesh_name := resolution.submesh_id
    if not resolution.valid or not _mesh_cache.has(mesh_name):
        _report_missing(data.get("object_id", ""), cell)
        mesh_name = PLACEHOLDER
    # Corner-pivot tiles rotate about the foundation center: the pivot (mesh
    # origin) is a footprint corner, so offset the instance by the rotated
    # pivot -> foundation-center vector to keep the footprint centered.
    var half: Vector3 = _mesh_cache[mesh_name]["half"]
    var tile := CellUtil.tile_transform(Vector3.ZERO, data["rotation"], half)
    var floats := PackedFloat32Array()
    for row in 3:
        floats.append(tile.basis.x[row])
        floats.append(tile.basis.y[row])
        floats.append(tile.basis.z[row])
        floats.append(tile.origin[row])
    return [mesh_name, floats]


func _report_missing(family: String, cell: Vector2i) -> void:
    if _reported.has(family):
        return
    _reported[family] = true
    push_warning("TerrainRenderer: no art for family '%s', first at %s" % [family, cell])


func _draw_chunk(chunk: Vector2i) -> void:
    var tiles := chunk_tiles(chunk)
    var drawn: Dictionary = _chunks.get(chunk, {})
    for kind: String in drawn.keys():
        if not tiles.has(kind):
            RenderingServer.free_rid(_instances[drawn[kind]])
            _instances.erase(drawn[kind])
            drawn.erase(kind)
    for kind in tiles:
        if not drawn.has(kind):
            drawn[kind] = _add_multimesh(kind)
        var multimesh: MultiMesh = drawn[kind]
        multimesh.instance_count = tiles[kind].size() / FLOATS_PER_TILE
        multimesh.buffer = tiles[kind]
    _chunks[chunk] = drawn


func _add_multimesh(kind: String) -> MultiMesh:
    var multimesh := MultiMesh.new()
    multimesh.transform_format = MultiMesh.TRANSFORM_3D
    multimesh.mesh = _mesh_cache[kind]["mesh"]
    _instances[multimesh] = RenderingServer.instance_create2(
        multimesh.get_rid(), get_viewport().find_world_3d().scenario
    )
    return multimesh


func _on_cell_changed(cell_key: String, _cell_data: Dictionary) -> void:
    var parts := cell_key.split(",")
    if parts.size() == 2:
        _mark_changed(Vector2i(int(parts[0]), int(parts[1])) / CHUNK_SIZE)


func _mark_changed(chunk: Vector2i) -> void:
    if _changed_chunks.is_empty():
        draw_changes.call_deferred()
    _changed_chunks[chunk] = true
