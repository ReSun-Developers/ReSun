extends Node

# What a match leaves in the autoloads must not reach the map editor or the next match, and
# what the editor sets must not reach a match (#708).

const MAIN_SCENE: PackedScene = preload("res://scenes/MainScene.tscn")
const MAP_EDITOR_SCENE: PackedScene = preload("res://scenes/editor/MapEditor.tscn")
const PATH := "user://test_match_leftovers.json"
const REFINERY := {"id": "GDI_REFINERY", "cell": "18,18", "player_id": 0}
const TANK := {"id": "GDI_TITAN", "player_id": 0}

var _gc: Node = null
var _ts: Node = null

var _scene: Node = null


func _root() -> Window:
    return (Engine.get_main_loop() as SceneTree).root


func _notification(what: int) -> void:
    if what == NOTIFICATION_PREDELETE:
        _start_afresh()
        TerrainCatalog._theaters.erase("test_cold")
        TerrainCatalog.set_active_theater("")
        if FileAccess.file_exists(PATH):
            DirAccess.remove_absolute(PATH)


## The state of the terrain and its bounds after the start of the game.
func _start_afresh() -> void:
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    BoundsSystem.apply_saved_bounds({})
    BoundsSystem.show_bounds = false


func _write_map(size: Vector2i, extra: Dictionary = {}, build: Callable = Callable()) -> void:
    _start_afresh()
    _ts.init_grid(size.x, size.y)
    if build.is_valid():
        build.call()
    _ts.export_to_json(PATH, extra)
    _start_afresh()


## Starts a match on the written map, in place of the running one. Returns its map.
func _start_match() -> Node:
    if _scene == null:
        _gc.select_game("ts")
        _scene = MAIN_SCENE.instantiate()
        _root().add_child(_scene)
    var mission := Mission.new()
    mission.map_path = PATH
    mission.show_briefing = false
    _gc.current_mission = mission
    _gc.mission_started.emit(mission)
    return _scene.get_node("Gameplay/World/MissionMap")


func _leave_match() -> void:
    SelectionManager.deselect_all()
    _root().remove_child(_scene)
    _scene.free()
    _scene = null
    _gc.current_mission = null
    BoundsSystem.camera_pivot = null
    _root().get_tree().paused = false


## Opens and closes the map editor. Returns what it shows of the ground, by cell, and the edges
## of the visible area.
func _opened_editor() -> Dictionary:
    var editor := MAP_EDITOR_SCENE.instantiate()
    _root().add_child(editor)
    var renderer := editor.get_node("TerrainRenderer")
    renderer.draw_changes()
    var shown := {
        "cells": _ts.get_all_cells().duplicate(true),
        "tiles": DrawnTiles.by_cell(renderer),
        "land": {},
        "cliffs": _ts.get_stamped_cells(),
        "tags": _ts.get_all_cell_tags().duplicate(),
        "insets":
        [
            BoundsSystem.left_inset,
            BoundsSystem.right_inset,
            BoundsSystem.top_inset,
            BoundsSystem.bottom_inset
        ],
    }
    for cell: Vector2i in _ts.get_land_cells():
        shown["land"][cell] = [_ts.get_painted_land_type(cell), _ts.get_land_layer(cell)]
    _root().remove_child(editor)
    editor.free()
    return shown


func _select_cold_theater() -> void:
    var theater := TheaterData.new()
    theater.id = "test_cold"
    TerrainCatalog.register_theater(theater)
    TerrainCatalog.set_active_theater(theater.id)


func _build_hills() -> void:
    _ts.raise_cell(Vector2i(50, 40))
    _ts.raise_cell(Vector2i(50, 40))
    TestHelper.assert_true(
        _ts.stamp_terrain_object_by_id("cliff01_n", Vector2i(50, 56)), "the map has a cliff"
    )
    _ts.paint_land_type([Vector2i(46, 50)] as Array[Vector2i], "sand")
    _ts.set_cell_tag(Vector2i(53, 53), "02A74D10")


func test_the_editor_opens_empty_after_a_match() -> void:
    _start_afresh()
    var fresh := _opened_editor()
    TestHelper.assert_eq(fresh["cells"].size(), 5000, "50 x 50 cells")
    TestHelper.assert_eq(fresh["tiles"].size(), 5000, "all of them are drawn")
    for map: Array in [
        ["larger", Vector2i(60, 80), {}, Callable()],
        ["smaller", Vector2i(24, 20), {}, Callable()],
        ["hilly", Vector2i(50, 50), {}, _build_hills],
        ["closely bounded", Vector2i(50, 50), {"visible_bounds": [10, 11, 12, 13]}, Callable()],
    ]:
        _write_map(map[1], map[2], map[3])
        _start_match()
        TestHelper.assert_eq(_ts.grid_cells, map[1], "%s: the match runs on its map" % map[0])
        TestHelper.assert_eq(_ts.get_all_cells().size(), 2 * map[1].x * map[1].y, "cells")
        _leave_match()
        var shown := _opened_editor()
        for part: String in fresh:
            TestHelper.assert_true(
                shown[part] == fresh[part], "after a match on a %s map: other %s" % [map[0], part]
            )


func test_the_lines_of_the_editor_are_not_in_a_match() -> void:
    _write_map(Vector2i(24, 20))
    var editor := MAP_EDITOR_SCENE.instantiate()
    _root().add_child(editor)
    TestHelper.assert_true(BoundsSystem.show_bounds, "the editor shows the edges of the map")
    _root().remove_child(editor)
    editor.free()
    _start_match()
    for lines: String in ["MapSize", "VisibleBounds"]:
        TestHelper.assert_true(not BoundsSystem.get_node(lines).visible, "%s is hidden" % lines)
    _leave_match()


## The cell where the refinery of a new match puts its harvester.
func _harvester_cell(map: Node) -> Vector2i:
    for node in map.find_children("FreeUnitComponent", "", true, false):
        node._spawn_free_unit()
    var harvesters := map.find_children("HarvestComponent", "", true, false)
    TestHelper.assert_eq(harvesters.size(), 1, "the refinery comes with its harvester")
    if harvesters.is_empty():
        return Vector2i.ZERO
    return CellUtil.world_to_cell((harvesters[0].get_parent() as Node3D).global_position)


func test_units_of_the_last_match_take_no_room() -> void:
    _write_map(Vector2i(24, 20), {"entities": [REFINERY]})
    var free_cell := _harvester_cell(_start_match())
    _leave_match()
    SpatialHash.instance.rebuild()

    var tank := TANK.merged({"cell": CellUtil.cell_key_str(free_cell)})
    _write_map(Vector2i(24, 20), {"entities": [tank]})
    _start_match()
    SpatialHash.instance.rebuild()
    TestHelper.assert_eq(
        SpatialHash.instance.get_entries(free_cell).size(), 1, "a tank stands there"
    )
    _write_map(Vector2i(24, 20), {"entities": [REFINERY]})
    TestHelper.assert_eq(_harvester_cell(_start_match()), free_cell, "the same cell is free")
    _leave_match()


func test_cells_reserved_in_the_last_match_are_free() -> void:
    _write_map(Vector2i(24, 20), {"entities": [TANK.merged({"cell": "20,20"})]})
    var target := Vector2i(24, 22)
    var map := _start_match()
    var tank := map.find_children("MovementController", "", true, false)[0].get_parent()
    SelectionManager.selected_entities.append(tank.get_node("SelectComponent"))
    SelectionManager.request_move(CellUtil.cell_to_world(target))
    TestHelper.assert_true(SpatialHash.instance.is_cell_reserved(target), "the tank goes there")
    _start_match()
    for cell: Vector2i in [target, Vector2i(20, 20)]:
        TestHelper.assert_true(
            SpatialHash.instance.reserve_cell(cell), "a unit of the new match gets %s" % cell
        )
        SpatialHash.instance.release_cell(cell)
    _leave_match()


## The triggers of a map run on a clock that goes on without it.
func test_triggers_end_with_their_match() -> void:
    var triggers: Array[Dictionary] = []
    for seconds in [1, 2]:
        var look := {"id": 48, "params": ["corner"]}
        var show := {"id": 11, "params": ["after %d s" % seconds]}
        var time := {"id": 13, "params": [seconds]}
        triggers.append(
            {"id": str(seconds), "tags": [{}], "events": [time], "actions": [look, show]}
        )
    _write_map(Vector2i(24, 20), {"triggers": triggers, "waypoints": {"corner": "22,10"}})
    var texts: Array[String] = []
    var sink := func(text: String) -> void: texts.append(text)
    TriggerEngine.text_requested.connect(sink)
    _start_match()
    for i in 40:
        MatchClock._advance_one_tick()
    TestHelper.assert_eq(texts, ["after 1 s"] as Array[String], "it runs in its match")
    _leave_match()

    var editor := MAP_EDITOR_SCENE.instantiate()
    _root().add_child(editor)
    var view := BoundsSystem.camera_pivot.global_position
    for i in 40:
        MatchClock._advance_one_tick()
    TriggerEngine.text_requested.disconnect(sink)
    TestHelper.assert_eq(BoundsSystem.camera_pivot.global_position, view, "the camera stays")
    TestHelper.assert_eq(texts, ["after 1 s"] as Array[String], "it does not run in the editor")
    _root().remove_child(editor)
    editor.free()


func test_a_map_without_a_theater_gets_the_usual_one() -> void:
    _write_map(Vector2i(24, 20))
    _start_match()
    TerrainCatalog.set_active_theater("")
    var usual := TerrainCatalog.get_active_theater_id()
    _select_cold_theater()
    TestHelper.assert_eq(TerrainCatalog.get_active_theater_id(), "test_cold", "the last map's")
    _start_match()
    TestHelper.assert_eq(TerrainCatalog.get_active_theater_id(), usual, "in a match")
    _select_cold_theater()
    _leave_match()

    var editor := MAP_EDITOR_SCENE.instantiate()
    _root().add_child(editor)
    TestHelper.assert_eq(TerrainCatalog.get_active_theater_id(), usual, "when the editor opens")
    _select_cold_theater()
    editor._apply_new_map(30, 30, 0, 2)
    TestHelper.assert_eq(TerrainCatalog.get_active_theater_id(), usual, "on a new map")
    _root().remove_child(editor)
    editor.free()
