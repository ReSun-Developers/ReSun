extends Node

# The crane of a construction yard works once for each finished building that lands on
# the map, and rests on its first frame in between (#729). The buildings are placed with a
# click in build mode, armed from the cameo. The crane is at height 3 in the first frame of
# its clip, at 10 in the last, and at 0 in the pose of its model.

const YARD := "TEST_CRANE_YARD"
const HUT := "TEST_CRANE_HUT"
const PAVE := "TEST_CRANE_PAVE"
const TOWER := "TEST_CRANE_TOWER"
const PLUG := "TEST_CRANE_PLUG"
const BODY := "res://__crane_body__.tscn"
const CRANE := "res://__crane_clip__.tscn"
const BENT := "res://__crane_bent__.tscn"
const UNFOLD := "res://__crane_unfold__.tscn"
const LIGHT := "res://__crane_light__.tscn"
const FIRST := 3.0
const LAST := 10.0
const SECONDS := 2.0
const ENEMY := 1

var _ef: Node = null
var _bm: Node = null

var _root: Node3D = null
var _camera: Camera3D = null
var _pid: int = 0
var _spot: int = 0
var _saved: Dictionary = {}

# --- Fixtures ----------------------------------------------------------------


func _scene(mesh_name: String, animated: bool, length: float = SECONDS) -> PackedScene:
    var root := Node3D.new()
    root.name = mesh_name + "Root"
    var mesh := MeshInstance3D.new()
    mesh.name = mesh_name
    mesh.mesh = BoxMesh.new()
    root.add_child(mesh)
    mesh.owner = root
    if animated:
        var animation := Animation.new()
        animation.length = length
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, NodePath(mesh_name))
        animation.position_track_insert_key(track, 0.0, Vector3(0, FIRST, 0))
        animation.position_track_insert_key(track, length, Vector3(0, LAST, 0))
        var library := AnimationLibrary.new()
        library.add_animation("produce", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


## A light that is dark in the first and last frame and brightest in the middle.
func _light_scene() -> PackedScene:
    var root := Node3D.new()
    root.name = "LampRoot"
    var light := OmniLight3D.new()
    light.name = "Lamp"
    light.light_energy = 1.0
    root.add_child(light)
    light.owner = root
    var animation := Animation.new()
    animation.length = 2.0 * SECONDS
    var track := animation.add_track(Animation.TYPE_VALUE)
    animation.track_set_path(track, "Lamp:light_energy")
    animation.track_insert_key(track, 0.0, 0.0)
    animation.track_insert_key(track, SECONDS, 4.0)
    animation.track_insert_key(track, 2.0 * SECONDS, 0.0)
    var library := AnimationLibrary.new()
    library.add_animation("glow", animation)
    var player := AnimationPlayer.new()
    player.name = "Player"
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _structure(id: String, foundation: Vector2i) -> EntityData:
    var data := EntityData.new()
    data.id = id
    data.entity_type = EntityData.EntityType.BUILDING
    data.strength = 100
    data.foundation = foundation
    data.owner = PackedStringArray(["GDI"])
    data.buildable_queue = "BuildingType"
    data.art_data = ArtData.new()
    data.art_data.id = id
    data.art_data.model_path = BODY
    _ef._entity_cache[id] = data
    return data


func _clip(role: AnimClipData.Role, path: String) -> AnimClipData:
    var clip := AnimClipData.new()
    clip.role = role
    clip.model_path = path
    clip.loop = false
    return clip


func _setup() -> void:
    _pid = PlayerManager.get_local_player_id()
    _spot = 0
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": SpatialHash.instance._building_cells.duplicate(),
        "scene": _tree().current_scene,
        "anywhere": Cheats.place_anywhere,
        "free": PlayerManager.get_player_data(_pid).free_credits,
        "ready": ProductionManager._ready_to_place.duplicate(true),
        "waiting": ProductionManager._waiting_for_placement.duplicate(),
    }
    _bm._buildings.clear()
    PrerequisiteSystem._player_buildings.clear()
    SpatialHash.instance._building_cells.clear()
    ProductionManager._ready_to_place.clear()
    ProductionManager._waiting_for_placement.clear()
    Cheats.place_anywhere = true
    TerrainSystem.init_grid(64, 64)
    TerrainSystem.clear()
    ArtComponent._clip_lengths.clear()
    BatchLoader._cache[BODY] = _scene("Body", false)
    BatchLoader._cache[CRANE] = _scene("Crane", true)
    BatchLoader._cache[UNFOLD] = _scene("Unfolding", true)

    var yard := _structure(YARD, Vector2i(3, 3))
    yard.factory = "BuildingType"
    yard.power = 100
    yard.art_data.animations = [_clip(AnimClipData.Role.PRODUCTION, CRANE)]
    _structure(HUT, Vector2i(2, 2))
    _structure(PAVE, Vector2i(2, 2)).to_land_type = "pavement"
    _structure(TOWER, Vector2i(1, 1)).upgrade_slots = 1
    _structure(PLUG, Vector2i(1, 1)).powers_up_building = TOWER

    _root = Node3D.new()
    _camera = Camera3D.new()
    _camera.name = "Camera3D"
    _root.add_child(_camera)
    _tree().root.add_child(_root)
    _tree().current_scene = _root


func _teardown() -> void:
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    _bm.exiting_build_mode = false
    for child: Node in _bm._preview.get_children():
        child.free()
    _tree().current_scene = _saved["scene"]
    _root.free()
    for id: String in [YARD, HUT, PAVE, TOWER, PLUG]:
        _ef._entity_cache.erase(id)
    for path: String in [BODY, CRANE, BENT, UNFOLD, LIGHT]:
        BatchLoader._cache.erase(path)
        BatchLoader._in_flight.erase(path)
    ArtComponent._clip_lengths.clear()
    Cheats.place_anywhere = _saved["anywhere"]
    PlayerManager.get_player_data(_pid).free_credits = _saved["free"]
    ProductionManager._ready_to_place = _saved["ready"]
    ProductionManager._waiting_for_placement = _saved["waiting"]
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    SpatialHash.instance._building_cells = _saved["cells"]
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    TriggerEngine.reset()


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _data(id: String) -> EntityData:
    return _ef.get_entity_data(id) as EntityData


func _spawn(id: String, origin: Vector2i, player_id: int = _pid, extra: Dictionary = {}) -> Node3D:
    var placement := {
        "world_pos": CellUtil.cell_origin_to_world(origin, _data(id).foundation),
        "player_id": player_id,
        "parent": _root,
    }
    placement.merge(extra)
    return _ef.spawn(id, placement) as Node3D


func _spawn_yard(origin := Vector2i(40, 40), player_id: int = _pid) -> Node3D:
    return _spawn(YARD, origin, player_id)


## A click on the ground in build mode, with the camera straight above `origin`.
func _click(origin: Vector2i, foundation: Vector2i) -> void:
    var ground := CellUtil.cell_origin_to_world(origin, foundation)
    _camera.look_at_from_position(ground + Vector3(0, 30, 0), ground, Vector3(0, 0, -1))
    _bm._try_place_building(_camera.unproject_position(ground))


## Finishes `id` in the sidebar, picks it there and clicks a new free place.
func _place(id: String = HUT) -> void:
    ProductionManager._add_ready_to_place(_pid, _data(id), 0)
    var origin := Vector2i(50 + 3 * (_spot % 5), 50)
    _spot += 1
    ProductionManager.handle_cameo_click(_pid, _data(id), MOUSE_BUTTON_LEFT, false)
    TestHelper.assert_true(_bm.is_build_mode, "%s: picked in the sidebar" % id)
    _click(origin, _data(id).foundation)
    TestHelper.assert_true(not _bm.is_build_mode, "%s: placed" % id)
    TestHelper.assert_true(
        not ProductionManager.is_ready_to_place(_pid, _data(id).id), "%s: used up" % id
    )


func _art(entity: Node3D) -> ArtComponent:
    return entity.get_node("ArtComponent") as ArtComponent


func _crane(entity: Node3D) -> Node3D:
    return entity.find_child("Crane", true, false) as Node3D


func _player(entity: Node3D) -> AnimationPlayer:
    return _crane(entity).get_parent().find_children("*", "AnimationPlayer", true, false)[0]


func _works(entity: Node3D) -> bool:
    return _player(entity).is_playing()


func _height(entity: Node3D) -> float:
    return snappedf(_crane(entity).position.y, 0.01)


func _assert_rests(entity: Node3D, when: String) -> void:
    TestHelper.assert_true(not _works(entity), "%s: the crane stands still" % when)
    TestHelper.assert_true(_crane(entity).is_visible_in_tree(), "%s: it is there" % when)
    TestHelper.assert_eq(_height(entity), FIRST, "%s: on its first frame" % when)


# --- The clip ----------------------------------------------------------------


func test_crane_works_once_for_each_placed_building() -> void:
    _setup()
    var yard := _spawn_yard()
    _assert_rests(yard, "before the first building")
    for i in 2:
        _place()
        TestHelper.assert_true(_works(yard), "building %d: the crane works" % i)
        TestHelper.assert_true(_crane(yard).is_visible_in_tree(), "building %d: in view" % i)
        _player(yard).advance(SECONDS / 2.0)
        TestHelper.assert_eq(_height(yard), 6.5, "building %d: forward, half way" % i)
        _player(yard).advance(SECONDS)
        _assert_rests(yard, "after building %d" % i)
    _teardown()


func test_next_building_does_not_disturb_a_working_crane() -> void:
    _setup()
    var yard := _spawn_yard()
    _place()
    _player(yard).advance(SECONDS / 2.0)
    _place()
    _player(yard).advance(0.0)
    TestHelper.assert_eq(_height(yard), 6.5, "the crane goes on from where it is")
    _player(yard).advance(SECONDS / 2.0 + 0.1)
    _assert_rests(yard, "at the end of the first run")
    _teardown()


## A crane and a light that takes twice as long. The light is a scene without any mesh.
func test_crane_and_light_start_together_and_end_on_their_own() -> void:
    _setup()
    BatchLoader._cache[LIGHT] = _light_scene()
    _data(YARD).art_data.is_remappable = true
    _data(YARD).art_data.animations.append(_clip(AnimClipData.Role.PRODUCTION, LIGHT))
    var yard := _spawn_yard()
    var light := yard.find_child("Lamp", true, false) as OmniLight3D
    var light_player := light.get_parent().get_node("Player") as AnimationPlayer
    for i in 2:
        var when := "building %d" % i
        _assert_rests(yard, when)
        TestHelper.assert_true(not light_player.is_playing(), "%s: the light rests" % when)
        TestHelper.assert_eq(light.light_energy, 0.0, "%s: and is dark" % when)
        _place()
        TestHelper.assert_eq(
            [_works(yard), light_player.is_playing()], [true, true], "%s: both start" % when
        )
        _player(yard).advance(SECONDS + 0.1)
        light_player.advance(SECONDS)
        _assert_rests(yard, "%s, the crane is done" % when)
        TestHelper.assert_true(light_player.is_playing(), "%s: the light goes on" % when)
        TestHelper.assert_eq(light.light_energy, 4.0, "%s: at its brightest" % when)
        _place()
        TestHelper.assert_true(not _works(yard), "%s: no crane without its light" % when)
        light_player.advance(SECONDS + 0.1)

    # Without a mesh, the other states of the yard must work as well.
    _place()
    var power := yard.get_node("PowerComponent") as PowerComponent
    power.set_online(false)
    TestHelper.assert_true(not light_player.is_playing(), "a blackout stops the light")
    power.set_online(true)
    TestHelper.assert_true(light_player.is_playing(), "until the power is back")
    var health := yard.get_node("HealthComponent") as HealthComponent
    health.take_damage(int(health.max_health * 0.7))
    _art(yard).refresh_team_color()
    TestHelper.assert_true(light_player.is_playing(), "damage does not stop it")
    _teardown()


func test_pavement_and_upgrades_come_from_the_yard_too() -> void:
    _setup()
    var yard := _spawn_yard()
    _place(PAVE)
    TestHelper.assert_true(_works(yard), "for pavement")
    _player(yard).advance(SECONDS + 0.1)
    _spawn(TOWER, Vector2i(46, 46))
    ProductionManager._add_ready_to_place(_pid, _data(PLUG), 0)
    TestHelper.assert_true(_bm.place_building(_data(PLUG), Vector2i(46, 46)), "plugged in")
    TestHelper.assert_true(_works(yard), "for an upgrade")
    _teardown()


# --- Which yard --------------------------------------------------------------


func test_only_the_primary_yard_of_the_owner_works() -> void:
    _setup()
    var enemy := _spawn_yard(Vector2i(30, 30), ENEMY)
    var first := _spawn_yard(Vector2i(40, 40))
    var second := _spawn_yard(Vector2i(40, 45))
    _place()
    TestHelper.assert_eq(
        [_works(enemy), _works(first), _works(second)], [false, true, false], "no primary: one"
    )
    _player(first).advance(SECONDS + 0.1)
    (second.get_node("FactoryComponent") as FactoryComponent).set_primary()
    _place()
    TestHelper.assert_eq(
        [_works(enemy), _works(first), _works(second)], [false, false, true], "the primary one"
    )
    _teardown()


func test_lost_yard_does_not_stop_the_placement() -> void:
    _setup()
    var enemy := _spawn_yard(Vector2i(30, 30), ENEMY)
    var yard := _spawn_yard()
    ProductionManager._add_ready_to_place(_pid, _data(HUT), 0)
    var health := yard.get_node("HealthComponent") as HealthComponent
    health.take_damage(health.max_health * 10)
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the yard is destroyed")
    yard.free()
    ProductionManager.handle_cameo_click(_pid, _data(HUT), MOUSE_BUTTON_LEFT, false)
    _click(Vector2i(50, 50), Vector2i(2, 2))
    TestHelper.assert_true(
        _bm.get_building_at_cell(Vector2i(50, 50)) != null, "the finished building lands"
    )
    TestHelper.assert_true(not _works(enemy), "nobody else's yard works for it")
    _teardown()


# --- What does not count -----------------------------------------------------


func test_only_a_finished_building_that_lands_counts() -> void:
    _setup()
    var yard := _spawn_yard()
    Cheats.place_anywhere = false
    ProductionManager._add_ready_to_place(_pid, _data(HUT), 0)
    ProductionManager.handle_cameo_click(_pid, _data(HUT), MOUSE_BUTTON_LEFT, false)
    _click(Vector2i(40, 40), Vector2i(2, 2))
    TestHelper.assert_true(_bm.is_build_mode, "a click on the yard is refused")
    _assert_rests(yard, "refused")
    _click(Vector2i(44, 40), Vector2i(2, 2))
    TestHelper.assert_true(not _bm.is_build_mode, "a click beside it is not")
    TestHelper.assert_true(_works(yard), "and the crane works")
    _player(yard).advance(SECONDS + 0.1)
    ProductionManager._add_ready_to_place(_pid, _data(HUT), 0)
    ProductionManager.handle_cameo_click(_pid, _data(HUT), MOUSE_BUTTON_LEFT, false)
    ProductionManager.handle_cameo_click(_pid, _data(HUT), MOUSE_BUTTON_RIGHT, false)
    TestHelper.assert_true(not _bm.is_build_mode, "cancelled")
    _assert_rests(yard, "cancelled")

    Cheats.place_anywhere = true
    _spawn(HUT, Vector2i(50, 50))
    _assert_rests(yard, "a building of the map or of a trigger")
    _spawn(YARD, Vector2i(50, 56), _pid, {"opening": true})
    _assert_rests(yard, "an MCV that deploys")
    PlayerManager.get_player_data(_pid).free_credits = 1000
    TestHelper.assert_true(_bm.place_building(_data(HUT), Vector2i(56, 50)), "the debug ghost")
    _assert_rests(yard, "a building that no yard made")
    _place()
    TestHelper.assert_true(_works(yard), "a finished one counts")
    _teardown()


## The same clip on a war factory: hidden at rest, and it runs with the units only.
func test_other_factories_go_on_hiding_the_clip() -> void:
    _setup()
    var yard_data := _data(YARD)
    yard_data.factory = "VehicleType"
    var factory := _spawn(YARD, Vector2i(40, 40))
    TestHelper.assert_true(not _crane(factory).is_visible_in_tree(), "hidden at rest")
    _place()
    TestHelper.assert_true(not _works(factory), "a building is none of its business")
    TestHelper.assert_true(not _crane(factory).is_visible_in_tree(), "and it stays hidden")
    (factory.get_node("FactoryComponent") as FactoryComponent).exit_in_progress.emit()
    TestHelper.assert_true(_works(factory), "it plays while a unit leaves")
    TestHelper.assert_true(_crane(factory).is_visible_in_tree(), "in view")
    _player(factory).advance(SECONDS + 0.1)
    TestHelper.assert_true(_crane(factory).is_visible_in_tree(), "until the unit is out")
    _art(factory)._on_exit_completed()
    TestHelper.assert_true(not _crane(factory).is_visible_in_tree(), "and goes with it")
    _teardown()


# --- States of the yard ------------------------------------------------------


func test_crane_pauses_during_a_blackout() -> void:
    _setup()
    var yard := _spawn_yard()
    var power := yard.get_node("PowerComponent") as PowerComponent
    _place()
    _player(yard).advance(SECONDS / 2.0)
    power.set_online(false)
    TestHelper.assert_true(not _works(yard), "the crane stops")
    TestHelper.assert_true(_crane(yard).is_visible_in_tree(), "but stays")
    TestHelper.assert_eq(_height(yard), 6.5, "where it is")
    power.set_online(true)
    _player(yard).advance(0.0)
    TestHelper.assert_eq(_height(yard), 6.5, "it goes on from there")
    _player(yard).advance(SECONDS)
    _assert_rests(yard, "after the blackout")

    power.set_online(false)
    _assert_rests(yard, "a blackout at rest")
    _place()
    _assert_rests(yard, "a building placed in the dark")
    power.set_online(true)
    TestHelper.assert_true(_works(yard), "it catches up when the power is back")
    _teardown()


func test_crane_without_need_of_power_works_in_a_blackout() -> void:
    _setup()
    _data(YARD).art_data.animations[0].requires_power = false
    var yard := _spawn_yard()
    (yard.get_node("PowerComponent") as PowerComponent).set_online(false)
    _place()
    TestHelper.assert_true(_works(yard), "the crane works")
    _teardown()


func test_damage_does_not_disturb_the_crane() -> void:
    _setup()
    var yard := _spawn_yard()
    var health := yard.get_node("HealthComponent") as HealthComponent
    _place()
    _player(yard).advance(SECONDS / 2.0)
    health.take_damage(int(health.max_health * 0.7))
    _player(yard).advance(0.0)
    TestHelper.assert_true(health.get_health_ratio() < 0.5, "badly damaged")
    TestHelper.assert_true(_works(yard) and _crane(yard).is_visible_in_tree(), "it goes on")
    TestHelper.assert_eq(_height(yard), 6.5, "from where it is")
    _player(yard).advance(SECONDS)
    _assert_rests(yard, "damaged")
    _teardown()


func test_crane_hides_while_the_yard_unfolds_and_folds_up() -> void:
    _setup()
    _data(YARD).art_data.animations.append(_clip(AnimClipData.Role.BUILDUP, UNFOLD))
    var other := _spawn_yard(Vector2i(40, 46))
    var yard := _spawn_yard()
    (yard.get_node("FactoryComponent") as FactoryComponent).set_primary()
    _art(yard).play_buildup()
    TestHelper.assert_true(not _crane(yard).is_visible_in_tree(), "no crane in the buildup")
    var unfolding := yard.find_child("Unfolding", true, false).get_parent()
    var buildup: AnimationPlayer = unfolding.find_children("*", "AnimationPlayer", true, false)[0]
    buildup.advance(SECONDS + 0.1)
    _assert_rests(yard, "complete")

    _place()
    _player(yard).advance(SECONDS / 2.0)
    TestHelper.assert_true(_bm.sell_building(yard), "sold")
    TestHelper.assert_true(not _crane(yard).is_visible_in_tree(), "it folds up without a crane")
    _player(yard).advance(SECONDS)
    TestHelper.assert_true(not _crane(yard).is_visible_in_tree(), "also when its clip ends")
    _assert_rests(other, "the second yard so far")
    _place()
    TestHelper.assert_true(_works(other), "which takes over")
    TestHelper.assert_true(not _works(yard), "from the one that goes")
    _teardown()


## A yard placed with build mode counts as a factory while its buildup still plays.
func test_crane_stays_at_rest_while_a_placed_yard_unfolds() -> void:
    _setup()
    _data(YARD).art_data.animations.append(_clip(AnimClipData.Role.BUILDUP, UNFOLD))
    var yard := _spawn_yard()
    _art(yard).play_buildup()
    var unfolding := yard.find_child("Unfolding", true, false).get_parent()
    var buildup: AnimationPlayer = unfolding.find_children("*", "AnimationPlayer", true, false)[0]
    buildup.advance(SECONDS / 2.0)
    TestHelper.assert_true(_art(yard).is_building_up(), "the yard still unfolds")
    _place()
    TestHelper.assert_true(not _crane(yard).is_visible_in_tree(), "no crane in the buildup")
    buildup.advance(SECONDS)
    _assert_rests(yard, "complete")
    _place()
    TestHelper.assert_true(_works(yard), "the next building moves it")
    _teardown()


func test_crane_that_loads_late() -> void:
    _setup()
    var crane: PackedScene = BatchLoader._cache[CRANE]
    BatchLoader._cache.erase(CRANE)
    BatchLoader._in_flight[CRANE] = true
    var yard := _spawn_yard()
    TestHelper.assert_true(_crane(yard) == null, "not loaded yet")
    _place()
    BatchLoader._in_flight.erase(CRANE)
    BatchLoader._cache[CRANE] = crane
    _art(yard)._on_batch_model_loaded(CRANE)
    _assert_rests(yard, "loaded after the placement")
    _place()
    TestHelper.assert_true(_works(yard), "the next building moves it")
    _teardown()


func test_yard_without_a_crane() -> void:
    _setup()
    _data(YARD).art_data.animations = [] as Array[AnimClipData]
    var yard := _spawn_yard()
    _place()
    TestHelper.assert_true(yard.find_child("Body", true, false).is_visible_in_tree(), "unchanged")
    _teardown()


# --- A yard with a damaged crane ---------------------------------------------


## The clip of the damaged crane takes twice as long: only the share of the way counts.
func _setup_bent_crane() -> void:
    _setup()
    BatchLoader._cache[BENT] = _scene("Bent", true, 2.0 * SECONDS)
    _data(YARD).art_data.animations[0].damaged_model_path = BENT


func _set_health(yard: Node3D, health: int) -> void:
    (yard.get_node("HealthComponent") as HealthComponent).current_health = health


func _run_cranes(yard: Node3D, seconds: float) -> void:
    for player: AnimationPlayer in yard.find_children("*", "AnimationPlayer", true, false):
        if player.is_playing():
            player.advance(seconds)


## The cranes that can be seen, with their height.
func _cranes(yard: Node3D) -> Dictionary:
    var seen := {}
    for crane_name: String in ["Crane", "Bent"]:
        var crane := yard.find_child(crane_name, true, false) as Node3D
        if crane and crane.is_visible_in_tree():
            seen[crane_name] = snappedf(crane.position.y, 0.01)
    return seen


func test_damaged_crane_rests_and_works_once() -> void:
    _setup_bent_crane()
    var yard := _spawn_yard()
    TestHelper.assert_eq(_cranes(yard), {"Crane": FIRST}, "complete")
    _set_health(yard, 50)
    TestHelper.assert_eq(_cranes(yard), {"Bent": FIRST}, "at half health")
    for i in 2:
        _place()
        _run_cranes(yard, SECONDS / 2.0)
        TestHelper.assert_eq(_cranes(yard), {"Bent": 6.5}, "building %d: half way" % i)
        _run_cranes(yard, SECONDS)
        _run_cranes(yard, SECONDS)
        TestHelper.assert_eq(_cranes(yard), {"Bent": FIRST}, "building %d: at rest again" % i)
    _set_health(yard, 51)
    TestHelper.assert_eq(_cranes(yard), {"Crane": FIRST}, "repaired")
    _teardown()


func test_working_crane_goes_on_when_the_yard_is_damaged_or_repaired() -> void:
    _setup_bent_crane()
    var yard := _spawn_yard()
    _place()
    _run_cranes(yard, SECONDS / 2.0)
    _set_health(yard, 30)
    TestHelper.assert_eq(_cranes(yard), {"Bent": 6.5}, "damaged half way")
    _run_cranes(yard, SECONDS / 4.0)
    TestHelper.assert_eq(_cranes(yard), {"Bent": 8.25}, "it goes on")
    _set_health(yard, 100)
    TestHelper.assert_eq(_cranes(yard), {"Crane": 8.25}, "repaired")
    var power := yard.get_node("PowerComponent") as PowerComponent
    power.set_online(false)
    _set_health(yard, 30)
    _run_cranes(yard, SECONDS)
    TestHelper.assert_eq(_cranes(yard), {"Bent": 8.25}, "damaged in a blackout")
    power.set_online(true)
    _run_cranes(yard, SECONDS / 8.0)
    TestHelper.assert_eq(_cranes(yard), {"Bent": 9.13}, "it goes on with power")
    _run_cranes(yard, SECONDS)
    TestHelper.assert_eq(_cranes(yard), {"Bent": FIRST}, "and ends once")
    _teardown()


func test_damaged_crane_hides_while_the_yard_unfolds_and_folds_up() -> void:
    _setup_bent_crane()
    _data(YARD).art_data.animations.append(_clip(AnimClipData.Role.BUILDUP, UNFOLD))
    var yard := _spawn_yard()
    _art(yard).play_buildup()
    _set_health(yard, 30)
    TestHelper.assert_eq(_cranes(yard), {}, "no crane in the buildup")
    _run_cranes(yard, SECONDS + 0.1)
    TestHelper.assert_eq(_cranes(yard), {"Bent": FIRST}, "complete")
    _place()
    _run_cranes(yard, SECONDS / 2.0)
    TestHelper.assert_true(_bm.sell_building(yard), "sold")
    TestHelper.assert_eq(_cranes(yard), {}, "it folds up without a crane")
    _set_health(yard, 100)
    _run_cranes(yard, SECONDS)
    TestHelper.assert_eq(_cranes(yard), {}, "also when it is repaired and its clip ends")
    _teardown()


func test_damaged_crane_that_loads_late() -> void:
    _setup_bent_crane()
    var bent: PackedScene = BatchLoader._cache[BENT]
    BatchLoader._cache.erase(BENT)
    BatchLoader._in_flight[BENT] = true
    var yard := _spawn_yard()
    _set_health(yard, 30)
    TestHelper.assert_eq(_cranes(yard), {}, "the yard waits for all of its models")
    BatchLoader._in_flight.erase(BENT)
    BatchLoader._cache[BENT] = bent
    _art(yard)._on_batch_model_loaded(BENT)
    TestHelper.assert_eq(_cranes(yard), {"Bent": FIRST}, "loaded")
    _place()
    _run_cranes(yard, SECONDS / 2.0)
    TestHelper.assert_eq(_cranes(yard), {"Bent": 6.5}, "it works")
    _teardown()
