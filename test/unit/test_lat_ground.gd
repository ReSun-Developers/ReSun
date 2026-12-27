extends Node

# Ground textures of the LATs and which surfaces of the terrain model take them.
# Uses its own small textures, not the shipped ones.

var _ts: Node = null


func _renderer() -> Node:
    var renderer := Node.new()
    renderer.set_script(load("res://scripts/core/TerrainRenderer.gd"))
    Engine.get_main_loop().root.add_child(renderer)
    return renderer


func _free_renderer(renderer: Node) -> void:
    Engine.get_main_loop().root.remove_child(renderer)
    renderer.free()


## Materials the renderer draws a tile with: source material name -> material.
func _materials(renderer: Node, mesh_name: String) -> Dictionary:
    var result := {}
    var entry: Dictionary = renderer._mesh_cache.get(mesh_name, {})
    TestHelper.assert_true(not entry.is_empty(), "fixture: tile %s exists" % mesh_name)
    if entry.is_empty():
        return result
    var mesh: Mesh = renderer._multimesh_meshes[mesh_name].mesh
    for i in mesh.get_surface_count():
        result[entry["materials"][i].resource_name] = mesh.surface_get_material(i)
    return result


## Replaces all ground textures by the given ones for the time of `body`.
func _with_ground_art(entries: Array[GroundArtData], body: Callable) -> void:
    var shipped: Dictionary = TerrainCatalog._ground_art.duplicate()
    TerrainCatalog._ground_art.clear()
    for art in entries:
        TerrainCatalog.register_ground_art(art)
    body.call()
    TerrainCatalog._ground_art = shipped


func _art(id: String, base: String) -> GroundArtData:
    var art := GroundArtData.new()
    art.id = id
    art.texture_base = base
    return art


func test_only_ground_surfaces_take_the_lat_material():
    var renderer := _renderer()
    var flat := _materials(renderer, "clear01")
    var slope := _materials(renderer, "slope_edge")
    var corner := _materials(renderer, "slope_corner")
    TestHelper.assert_true(flat["ground_material01"] is ShaderMaterial, "flat ground blends")
    TestHelper.assert_true(slope["slope_material01"] is ShaderMaterial, "slope blends")
    TestHelper.assert_eq(
        corner["ground_material01"], flat["ground_material01"], "tiles share one ground material"
    )
    TestHelper.assert_eq(
        slope["slope_material01"].get_shader_parameter("lat_cells"),
        flat["ground_material01"].get_shader_parameter("lat_cells"),
        "slope and flat ground read the same map"
    )
    for tile: String in ["wcliff23", "shore01", "ovrps01"]:
        var materials := _materials(renderer, tile)
        TestHelper.assert_true(materials["ground_material01"] is ShaderMaterial, "%s ground" % tile)
        for id: String in materials:
            if id != "ground_material01":
                TestHelper.assert_true(materials[id] is StandardMaterial3D, "%s keeps its art" % id)
    _free_renderer(renderer)


func test_without_textures_the_ground_keeps_its_own_material():
    _with_ground_art(
        [],
        func() -> void:
            var renderer := _renderer()
            for tile: String in ["clear01", "slope_edge", "cliff01"]:
                var materials := _materials(renderer, tile)
                for id: String in materials:
                    TestHelper.assert_true(
                        materials[id] is StandardMaterial3D, "%s of %s is untouched" % [id, tile]
                    )
            _free_renderer(renderer)
    )


func test_placing_a_lat_reaches_the_renderer():
    _ts.clear()
    _ts.init_grid(8, 8)
    var renderer := _renderer()
    var cell := Vector2i(7, 7)
    var before: Color = renderer._lat_ground.cell_image().get_pixelv(cell)
    var instances: int = renderer._on_cell_changed_count
    _ts.paint_land_type([cell] as Array[Vector2i], "pavement")
    var after: Color = renderer._lat_ground.cell_image().get_pixelv(cell)
    TestHelper.assert_eq(after.r8, renderer._lat_ground.land_index("pavement"), "new land type")
    TestHelper.assert_true(after != before, "the cell changed")
    TestHelper.assert_eq(renderer._on_cell_changed_count, instances, "no tile is rebuilt")
    _ts.init_grid(10, 6)
    var image: Image = renderer._lat_ground.cell_image()
    TestHelper.assert_eq(image.get_size(), Vector2i(16, 16), "follows the size of the map")
    for x in 16:
        for y in 16:
            TestHelper.assert_eq(
                image.get_pixel(x, y).a8 == 255,
                CellUtil.is_in_diamond(Vector2i(x, y), Vector2i(10, 6)),
                "map shape at %d,%d" % [x, y]
            )
    _free_renderer(renderer)


func test_land_types_without_a_texture_show_the_default_ground():
    _with_ground_art(
        [
            TerrainCatalog.get_ground_art("clear"),
            TerrainCatalog.get_ground_art("sand"),
            _art("mold", "res://no/such/texture"),
        ],
        func() -> void:
            var ground := LatGround.new()
            ground.reload()
            TestHelper.assert_true(ground.has_textures(), "fixture: textures loaded")
            var clear_slot := ground.texture_slot("clear")
            TestHelper.assert_true(clear_slot >= 0, "clear has its own")
            TestHelper.assert_true(ground.texture_slot("sand") != clear_slot, "sand has its own")
            for id: String in ["water", "cliff", "mold", "pavement"]:
                TestHelper.assert_eq(ground.texture_slot(id), clear_slot, "%s shows clear" % id)
    )
    _with_ground_art(
        [TerrainCatalog.get_ground_art("sand")],
        func() -> void:
            var ground := LatGround.new()
            ground.reload()
            TestHelper.assert_true(ground.texture_slot("sand") >= 0, "sand has a texture")
            TestHelper.assert_eq(ground.texture_slot("clear"), -1, "clear shows the tile's art")
    )


func test_theater_can_replace_a_texture():
    var art := _art("sand", "res://games/ts/assets/textures/ground/sand")
    var default_path := art.texture_path("albedo", "temperate")
    TestHelper.assert_true(ResourceLoader.exists(default_path), "fixture: default exists")
    art.theater_overrides = {"snow": "res://games/ts/assets/textures/ground/clear"}
    TestHelper.assert_true(
        art.texture_path("albedo", "snow").ends_with("/clear_albedo.png"), "override in snow"
    )
    TestHelper.assert_eq(art.texture_path("albedo", "temperate"), default_path, "only in snow")
    TestHelper.assert_eq(art.texture_path("height", "snow"), "", "a missing map is no path")


func test_textures_of_different_size_and_format_fit_together():
    var small := Image.create_empty(8, 8, false, Image.FORMAT_RGBA8)
    var large := Image.create_empty(32, 16, false, Image.FORMAT_L8)
    var array := LatGround._make_array([small, null, large], Color.RED)
    TestHelper.assert_eq(array.get_layers(), 3, "one layer each, also for the missing map")
    TestHelper.assert_eq(
        Vector2i(array.get_width(), array.get_height()), Vector2i(32, 16), "the largest size"
    )
    TestHelper.assert_true(array.has_mipmaps(), "mipmaps for the distance")


func test_every_lat_of_the_game_has_a_ground_texture():
    var rules := GlobalRules.get_current()
    var lats := 0
    for id: String in rules.land_types:
        if not rules.get_land_type(id).is_lat:
            continue
        lats += 1
        var art := TerrainCatalog.get_ground_art(id)
        TestHelper.assert_true(art != null, "%s has a ground art entry" % id)
        if art != null:
            for map: String in ["albedo", "normal", "roughness"]:
                TestHelper.assert_true(
                    not art.texture_path(map, "temperate").is_empty(), "%s %s" % [id, map]
                )
    TestHelper.assert_eq(lats, 7, "clear, rough, sand, pavement, green, crystal, mold")


func test_change_of_theater_is_reported_once():
    var snow := TheaterData.new()
    snow.id = "test_snow"
    TerrainCatalog.register_theater(snow)
    var before := TerrainCatalog.get_active_theater_id()
    var seen: Array[String] = []
    var listener := func() -> void: seen.append(TerrainCatalog.get_active_theater_id())
    TerrainCatalog.theater_changed.connect(listener)
    TerrainCatalog.set_active_theater("test_snow")
    TerrainCatalog.set_active_theater("test_snow")
    TestHelper.assert_eq(seen, ["test_snow"] as Array[String], "one report for one change")
    TerrainCatalog.theater_changed.disconnect(listener)
    TerrainCatalog.set_active_theater(before)
    TerrainCatalog._theaters.erase("test_snow")
