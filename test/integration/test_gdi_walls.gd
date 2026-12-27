extends Node

# The concrete GDI wall and the sandbags are two structures (#637). Sandbags are
# not for sale, but switching on `buildable` is all it takes. The entity data is
# the shipped one with an empty look, so no model matters.

const SIDEBAR_SCRIPT: GDScript = preload("res://scripts/ui/Sidebar.gd")
const BROWSER_SCRIPT: GDScript = preload("res://scripts/editor/EntityBrowser.gd")

const SANDBAGS: String = "GDI_SANDBAGS"
const WALL: String = "GDI_WALL"
const NOD_WALL: String = "NOD_WALL"
const MAP_PATH: String = "user://test_gdi_walls.json"
const CENTER: Vector2i = Vector2i(60, 60)
## RULES.INI: [GASAND] Cost=, Adjacent=.
const SANDBAGS_COST: int = 25
const SANDBAGS_REACH: int = 4
## Yard and barracks of each side.
const BASES: Dictionary = {
    "GDI": ["GDI_CONSTRUCTION_YARD", "GDI_BARRACKS"],
    "Nod": ["NOD_CONSTRUCTION_YARD", "NOD_HAND_OF_NOD"],
}

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _em: Node = null
var _ef: Node = null

var _root: Node3D = null
var _pid: int = 0
var _saved: Dictionary = {}


func _setup() -> void:
    _pid = PlayerManager.get_local_player_id()
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": _sh._building_cells.duplicate(),
        "scene": _tree().current_scene,
        "tech": PlayerManager.get_player_data(_pid).tech_level,
        "data": {},
    }
    PlayerManager.get_player_data(_pid).tech_level = 10
    for id: String in [SANDBAGS, WALL] + BASES["GDI"] + BASES["Nod"]:
        var data := _ef.get_entity_data(id) as EntityData
        TestHelper.assert_true(data != null, "%s exists" % id)
        _saved["data"][id] = data
        var plain := data.duplicate() as EntityData
        plain.art_data = ArtData.new()
        plain.art_data.id = id
        _ef._entity_cache[id] = plain
    _bm._buildings.clear()
    PrerequisiteSystem._player_buildings.clear()
    _sh._building_cells.clear()
    _ts.init_grid(60, 60)
    _ts.clear()
    _root = Node3D.new()
    _tree().root.add_child(_root)
    _tree().current_scene = _root
    _sh.rebuild()


func _teardown() -> void:
    var key: String = ProductionManager.get_queue_key(_pid, "BuildingType")
    ProductionManager._ready_to_place.erase(_pid)
    ProductionManager._queues.erase(key)
    ProductionManager._active_index.erase(key)
    ProductionManager._waiting_for_placement.erase(key)
    _tree().current_scene = _saved["scene"]
    _root.free()
    _root = null
    for id: String in _saved["data"]:
        _ef._entity_cache[id] = _saved["data"][id]
    PlayerManager.get_player_data(_pid).tech_level = _saved["tech"]
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    _sh._building_cells = _saved["cells"]
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _spawn(id: String, origin: Vector2i) -> Node3D:
    var data := _ef.get_entity_data(id) as EntityData
    var world_pos := CellUtil.cell_origin_to_world(origin, data.foundation)
    return _ef.spawn(id, {"world_pos": world_pos, "player_id": _pid, "parent": _root}) as Node3D


## The yard's west edge is at CENTER, the barracks stand far behind it.
func _build_base(side: String) -> void:
    _spawn(BASES[side][0], CENTER)
    _spawn(BASES[side][1], CENTER + Vector2i(12, 0))
    _sh.rebuild()


func _in_sidebar(id: String) -> bool:
    var sidebar := SIDEBAR_SCRIPT.new() as Control
    var tabs: Array[Dictionary] = [{"entity_types": [EntityData.EntityType.BUILDING]}]
    sidebar._tabs = tabs
    sidebar._current_tab = 0
    sidebar.set("_tab_types", [])
    var listed: Array[EntityData] = sidebar._get_current_entities()
    sidebar.free()
    return listed.any(func(data: EntityData) -> bool: return data.id == id)


func _owner_of(entity: Node3D) -> int:
    return (entity.get_node("StatsComponent") as StatsComponent).player_id


func _load_map(entries: Array) -> Array[Dictionary]:
    var file := FileAccess.open(MAP_PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify({"version": 4, "grid_cells": [60, 60], "entities": entries}))
    file.close()
    var loaded := MapLoader.load_map_into(MAP_PATH, _root)
    DirAccess.remove_absolute(MAP_PATH)
    return loaded


func test_both_concrete_walls_match_the_original() -> void:
    var legacy: Dictionary = {WALL: "GAWALL", NOD_WALL: "NAWALL"}
    for id: String in legacy:
        var wall := _ef.get_entity_data(id) as EntityData
        TestHelper.assert_eq(wall.legacy_id, legacy[id], "%s: legacy id" % id)
        TestHelper.assert_eq(wall.strength, 150, "%s: Strength=150" % id)
        TestHelper.assert_eq(wall.armor, "concrete", "%s: Armor=concrete" % id)
        TestHelper.assert_eq(wall.cost, 50, "%s: Cost=50" % id)
        TestHelper.assert_eq(wall.tech_level, 6, "%s: TechLevel=6" % id)
        var overlay := _ef.get_entity_data(id + "_OVERLAY") as EntityData
        TestHelper.assert_eq(overlay.legacy_id, wall.legacy_id, "%s: the same wall" % overlay.id)
        TestHelper.assert_eq(overlay.armor, wall.armor, "%s: armour" % overlay.id)
        TestHelper.assert_eq(overlay.strength, wall.strength, "%s: strength" % overlay.id)
    TestHelper.assert_eq(
        _ef.get_entity_data(WALL).display_name, "Concrete Wall", "not called sandbags"
    )


func test_sandbags_match_the_original() -> void:
    var bags := _ef.get_entity_data(SANDBAGS) as EntityData
    TestHelper.assert_true(bags != null, "sandbags exist")
    if bags == null:
        return
    TestHelper.assert_eq(bags.legacy_id, "GASAND", "legacy id")
    TestHelper.assert_eq(bags.strength, 250, "Strength=250")
    TestHelper.assert_eq(bags.armor, "light", "Armor=light")
    TestHelper.assert_eq(bags.cost, SANDBAGS_COST, "Cost=25")
    TestHelper.assert_eq(bags.sight, 0, "Sight=0")
    TestHelper.assert_true(bags.crushable, "Crushable=yes")
    TestHelper.assert_eq(bags.adjacent, SANDBAGS_REACH, "Adjacent=4")
    TestHelper.assert_eq(bags.owner, PackedStringArray(["GDI", "Nod"]), "Owner=GDI,NOD")
    TestHelper.assert_true(bags.validate().is_empty(), "valid: %s" % [bags.validate()])


func test_sandbags_are_not_for_sale() -> void:
    for side: String in BASES:
        _setup()
        _build_base(side)
        TestHelper.assert_true(
            _in_sidebar(WALL if side == "GDI" else NOD_WALL), "%s can build its wall" % side
        )
        TestHelper.assert_true(not _in_sidebar(SANDBAGS), "%s is not offered sandbags" % side)
        var bags := _ef.get_entity_data(SANDBAGS) as EntityData
        TestHelper.assert_true(
            not ProductionManager.start_production(_pid, bags), "%s cannot order them" % side
        )
        _teardown()


func test_switching_on_buildable_is_enough_to_build_sandbags() -> void:
    for side: String in BASES:
        _setup()
        var bags := _ef.get_entity_data(SANDBAGS) as EntityData
        bags.buildable = true
        PlayerManager.get_player_data(_pid).tech_level = 1
        TestHelper.assert_true(not _in_sidebar(SANDBAGS), "%s: not without a base" % side)
        _build_base(side)
        TestHelper.assert_true(_in_sidebar(SANDBAGS), "%s: in the sidebar" % side)
        _em.add(_pid, 1000, "test")
        var balance: int = _em.get_balance(_pid)
        TestHelper.assert_true(ProductionManager.start_production(_pid, bags), "order accepted")
        ProductionManager._process(0.01)
        TestHelper.assert_true(
            not ProductionManager.is_ready_to_place(_pid, SANDBAGS), "building takes time"
        )
        for i in 600:
            if ProductionManager.is_ready_to_place(_pid, SANDBAGS):
                break
            ProductionManager._process(0.1)
        TestHelper.assert_true(
            ProductionManager.is_ready_to_place(_pid, SANDBAGS), "%s: ready to place" % side
        )
        var near := CENTER - Vector2i(SANDBAGS_REACH + 1, 0)
        TestHelper.assert_true(
            not _bm.place_building(bags, near + Vector2i.LEFT), "too far from the yard"
        )
        TestHelper.assert_true(_bm.place_building(bags, near), "%s: placed" % side)
        var placed := _bm.get_building_at_cell(near) as Node3D
        TestHelper.assert_true(placed != null, "they stand in the cell")
        if placed:
            TestHelper.assert_eq(_owner_of(placed), _pid, "they belong to the player")
        TestHelper.assert_true(not _bm.can_place(bags, near), "the cell is taken")
        TestHelper.assert_eq(_em.get_balance(_pid), balance - SANDBAGS_COST, "paid once")
        _teardown()


func test_map_editor_lists_sandbags_and_wall() -> void:
    var browser := BROWSER_SCRIPT.new() as PanelContainer
    browser._setup_ui()
    browser._populate_entities()
    var ids: Array = browser._filtered_entities.map(func(d: EntityData) -> String: return d.id)
    browser.free()
    TestHelper.assert_true(SANDBAGS in ids, "sandbags can be placed in the editor")
    TestHelper.assert_true(WALL in ids, "the concrete wall too")


func test_neutral_sandbags_on_a_map_belong_to_nobody() -> void:
    _setup()
    var beside := CENTER + Vector2i(1, 0)
    var cell := "%d,%d" % [CENTER.x, CENTER.y]
    var loaded := _load_map([{"id": SANDBAGS, "cell": cell, "house_id": "Neutral"}])
    _sh.rebuild()
    TestHelper.assert_eq(loaded.size(), 1, "the map has sandbags")
    if loaded.size() == 1:
        var node := loaded[0]["node"] as Node3D
        TestHelper.assert_eq(_owner_of(node), -1, "no player owns them")
        TestHelper.assert_eq(node.get_meta("house_id"), "Neutral", "they are neutral")
    var wall := _ef.get_entity_data(WALL) as EntityData
    TestHelper.assert_true(not _sh.is_cell_free_for_build(CENTER), "they block the cell")
    TestHelper.assert_true(not _bm.can_place(wall, beside), "neutral ones give no build radius")
    _spawn(BASES["GDI"][0], CENTER + Vector2i(4, 0))
    _sh.rebuild()
    TestHelper.assert_true(_bm.can_place(wall, beside), "the cell itself is good to build on")
    _teardown()


func test_map_that_names_the_gdi_wall_still_gets_a_wall() -> void:
    _setup()
    var cell := "%d,%d" % [CENTER.x, CENTER.y]
    var loaded := _load_map([{"id": WALL, "cell": cell, "player_id": _pid}])
    TestHelper.assert_eq(loaded.size(), 1, "the wall loads")
    if loaded.size() == 1:
        var node := loaded[0]["node"] as Node3D
        TestHelper.assert_eq(_owner_of(node), _pid, "with its owner")
        var stats := node.get_node("StatsComponent") as StatsComponent
        TestHelper.assert_eq(stats.id, WALL, "as the concrete wall")
    _teardown()
