class_name LatGround extends RefCounted

## Ground look of the terrain: gives the ground surfaces of the terrain tiles a
## material that shows the LAT of every cell and blends neighbouring LATs
## (shaders/maps/LatGround.gdshader). The map is one small texture with the land
## type, layer and cliffs of each cell, so changing a cell writes one texel and touches no
## mesh. Without any ground texture the tiles keep their own materials.

const SHADER: Shader = preload("res://shaders/maps/LatGround.gdshader")
## Land types the shader can tell apart (LAT_MAX_TYPES).
const MAX_LAND_TYPES: int = 32
## Bits of a cell in the alpha of the cell texture (LAT_ON_MAP and so on).
const _ON_MAP: int = 1
const _CLIFF_EAST: int = 2
const _CLIFF_SOUTH: int = 4
const _MAPS: PackedStringArray = ["albedo", "normal", "roughness"]
## Stand-ins for a missing map: flat normal, fully rough.
const _DEFAULT_COLORS: Dictionary = {
    "albedo": Color.WHITE,
    "normal": Color(0.5, 0.5, 1.0),
    "roughness": Color.WHITE,
}

## Land type id -> index in the cell texture. 0 is the default ground.
var _index: Dictionary[String, int] = {}
## Texture layer per land type index, -1 for the tile's own art.
var _slots := PackedInt32Array()
var _joins := PackedInt32Array()
var _tile_sizes := PackedFloat32Array()
## Map name -> Texture2DArray. Empty when no LAT has a texture.
var _textures: Dictionary[String, Texture2DArray] = {}
## Bytes of the cell texture, RGBA8: see LatMask.gdshaderinc.
var _cells := PackedByteArray()
var _size := Vector2i.ZERO
var _cell_texture := ImageTexture.new()
var _upload_pending := false
## Look of an imported ground material (texture, colour, roughness) -> the material
## that replaces it. The tiles hold copies of a few imported materials.
var _materials: Dictionary[Array, ShaderMaterial] = {}


## Reads the land types and the ground textures of the active theater again.
func reload() -> void:
    _index_land_types()
    _load_textures()
    for material: ShaderMaterial in _materials.values():
        _apply_look(material)
    rebuild_cells()


## False when the theater has no ground texture at all: the tiles then keep their
## own materials.
func has_textures() -> bool:
    return not _textures.is_empty()


## The blending material for a ground material of the terrain model. Tiles with the
## same art share it.
func material_for(source: BaseMaterial3D) -> ShaderMaterial:
    var look: Array = [source.albedo_texture, source.albedo_color, source.roughness]
    if not _materials.has(look):
        var material := ShaderMaterial.new()
        material.shader = SHADER
        material.set_shader_parameter("own_albedo", source.albedo_texture)
        material.set_shader_parameter("own_color", source.albedo_color)
        material.set_shader_parameter("own_roughness", source.roughness)
        _apply_look(material)
        _apply_grid(material)
        _materials[look] = material
    return _materials[look]


## Fills the cell texture from TerrainSystem, e.g. after a map was loaded.
func rebuild_cells() -> void:
    var grid: Vector2i = TerrainSystem.grid_cells
    _size = CellUtil.get_diamond_extent(grid)
    _cells = PackedByteArray()
    _cells.resize(_size.x * _size.y * 4)
    var ground := _encode(0, 0, _ON_MAP)
    for z in _size.y:
        # The cells of row z inside the map diamond (CellUtil.is_in_diamond).
        var from := maxi(maxi(grid.x - z - 1, z - grid.x), 0)
        var to := mini(mini(grid.x + 2 * grid.y - z - 1, z + grid.x), _size.x)
        for x in range(from, to):
            _cells.encode_u32((z * _size.x + x) * 4, ground)
    for cell in TerrainSystem.get_land_cells():
        _write_cell(cell)
    for cell in TerrainSystem.get_stamped_cells():
        _write_cell(cell)
        _write_cell(cell + Vector2i.LEFT)
        _write_cell(cell + Vector2i.UP)
    _cell_texture.set_image(cell_image())
    for material: ShaderMaterial in _materials.values():
        _apply_grid(material)


## Takes over the land type, layer and cliffs of one cell. The neighbours follow by
## themselves, because the shader looks them up.
func update_cell(cell: Vector2i) -> void:
    if not _write_cell(cell) or _upload_pending:
        return
    # A brush changes many cells in one frame: upload once.
    _upload_pending = true
    _upload.call_deferred()


## The cell texture as an image (RGBA8, one texel per cell).
func cell_image() -> Image:
    return Image.create_from_data(_size.x, _size.y, false, Image.FORMAT_RGBA8, _cells)


## Index of a land type in the cell texture. Unknown ids count as default ground.
func land_index(land_type_id: String) -> int:
    return _index.get(land_type_id, 0)


## Bit b of entry a is set when the land types a and b join without an edge.
func join_masks() -> PackedInt32Array:
    return _joins


## Texture layer a land type is drawn with, -1 for the tile's own art.
func texture_slot(land_type_id: String) -> int:
    return _slots[land_index(land_type_id)]


func _upload() -> void:
    _upload_pending = false
    _cell_texture.update(cell_image())


func _write_cell(cell: Vector2i) -> bool:
    if not CellUtil.is_in_diamond(cell, TerrainSystem.grid_cells):
        return false
    if cell.x >= _size.x or cell.y >= _size.y:
        return false
    var index := land_index(TerrainSystem.get_painted_land_type(cell))
    var layer := TerrainSystem.get_land_layer(cell)
    var bits := _ON_MAP
    if TerrainSystem.has_cliff_towards(cell, Vector2i.RIGHT):
        bits |= _CLIFF_EAST
    if TerrainSystem.has_cliff_towards(cell, Vector2i.DOWN):
        bits |= _CLIFF_SOUTH
    _cells.encode_u32((cell.y * _size.x + cell.x) * 4, _encode(index, layer, bits))
    return true


static func _encode(index: int, layer: int, bits: int) -> int:
    return index | layer << 8 | bits << 24


## Numbers the land types from the lowest priority to the highest, so that the
## higher one lies on top where two cells have the same layer.
func _index_land_types() -> void:
    _index.clear()
    _joins.resize(MAX_LAND_TYPES)
    _joins.fill(0)
    var rules := GlobalRules.get_current()
    if rules == null:
        return
    var ids: Array = rules.land_types.keys()
    ids.sort_custom(
        func(a: String, b: String) -> bool:
            if (a == TerrainSystem.DEFAULT_LAND_TYPE) != (b == TerrainSystem.DEFAULT_LAND_TYPE):
                return a == TerrainSystem.DEFAULT_LAND_TYPE
            var priority_a := rules.get_land_type(a).lat_priority
            var priority_b := rules.get_land_type(b).lat_priority
            return priority_a < priority_b if priority_a != priority_b else a < b
    )
    if ids.size() > MAX_LAND_TYPES:
        push_warning(
            "LatGround: %d land types, the ground can show %d" % [ids.size(), MAX_LAND_TYPES]
        )
        ids.resize(MAX_LAND_TYPES)
    for i in ids.size():
        _index[ids[i]] = i
    for id: String in ids:
        for other in rules.get_land_type(id).joins:
            if not _index.has(other):
                push_warning("LatGround: land type '%s' joins unknown '%s'" % [id, other])
                continue
            _joins[_index[id]] |= 1 << _index[other]
            _joins[_index[other]] |= 1 << _index[id]


## Builds the texture arrays from the ground textures of the active theater. A land
## type without a texture shows the default ground's.
func _load_textures() -> void:
    _textures.clear()
    _slots.resize(MAX_LAND_TYPES)
    _slots.fill(-1)
    _tile_sizes.resize(MAX_LAND_TYPES)
    _tile_sizes.fill(1.0)
    var theater_id := TerrainCatalog.get_active_theater_id()
    var layers: Dictionary[String, Array] = {"albedo": [], "normal": [], "roughness": []}
    for id in _index:
        var art := TerrainCatalog.get_ground_art(id)
        var albedo := _load_image(art, "albedo", theater_id)
        if albedo == null:
            continue
        var slot := layers["albedo"].size()
        _slots[_index[id]] = slot
        _tile_sizes[slot] = art.tile_size
        layers["albedo"].append(albedo)
        layers["normal"].append(_load_image(art, "normal", theater_id))
        layers["roughness"].append(_load_image(art, "roughness", theater_id))
    if layers["albedo"].is_empty():
        return
    for i in MAX_LAND_TYPES:
        if _slots[i] < 0:
            _slots[i] = _slots[0]
    for map in _MAPS:
        _textures[map] = _make_array(layers[map], _DEFAULT_COLORS[map])


static func _load_image(art: GroundArtData, map: String, theater_id: String) -> Image:
    var path := art.texture_path(map, theater_id) if art != null else ""
    if path.is_empty():
        return null
    var texture := load(path) as Texture2D
    return texture.get_image() if texture != null else null


## All layers of an array need one size and format. Images that agree are used as
## imported (also VRAM-compressed); otherwise all are brought to the largest size.
static func _make_array(images: Array, missing: Color) -> Texture2DArray:
    var size := Vector2i.ONE
    var first: Image = images[0]
    var same := first != null and first.has_mipmaps()
    for image: Image in images:
        if image == null:
            same = false
            continue
        size = size.max(image.get_size())
        same = (
            same
            and image.get_format() == first.get_format()
            and image.get_size() == first.get_size()
            and image.has_mipmaps()
        )
    var layers: Array[Image] = []
    for image: Image in images:
        if image == null:
            image = Image.create_empty(size.x, size.y, false, Image.FORMAT_RGB8)
            image.fill(missing)
        if not same:
            if image.is_compressed():
                image.decompress()
            image.clear_mipmaps()
            image.convert(Image.FORMAT_RGB8)
            if image.get_size() != size:
                image.resize(size.x, size.y, Image.INTERPOLATE_LANCZOS)
            image.generate_mipmaps()
        layers.append(image)
    var array := Texture2DArray.new()
    array.create_from_images(layers)
    return array


func _apply_look(material: ShaderMaterial) -> void:
    material.set_shader_parameter("lat_slots", _slots)
    material.set_shader_parameter("lat_joins", _joins)
    material.set_shader_parameter("lat_tile_size", _tile_sizes)
    var theater := TerrainCatalog.get_active_theater()
    material.set_shader_parameter("slope_shading", theater.slope_shading if theater else 0.0)
    for map in _textures:
        material.set_shader_parameter("lat_" + map, _textures[map])


func _apply_grid(material: ShaderMaterial) -> void:
    var grid: Vector2i = TerrainSystem.grid_cells
    material.set_shader_parameter("lat_cells", _cell_texture)
    material.set_shader_parameter("cell_size", CellUtil.CELL_SIZE)
    material.set_shader_parameter("grid_center", (grid.x + grid.y) * 0.5)
