extends Node

# A silo shows how full the storage of its owner is (#439). Shipped silos and refineries
# with a small model built here, whose clip "fill" lifts a box evenly from 0 to 1.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const SILO: String = "GDI_SILO"
const REFINERY: String = "GDI_REFINERY"
const BODY: String = "res://__silo_body__.tscn"
const FILL: String = "res://__silo_fill__.tscn"
const FILL_DAMAGED: String = "res://__silo_fill_damaged__.tscn"
const SILO_ROOM: int = 1500
const REFINERY_ROOM: int = 2000
const CLIP_SECONDS: float = 1.0

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null
var _em: Node = null
var _pm: Node = null

var _entities: Array[Node3D] = []
var _shipped: EntityData = null
var _saved: Dictionary[int, Dictionary] = {}
var _saved_buildings: Dictionary = {}


func _setup(has_damaged := true) -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    _sh.rebuild()
    _saved_buildings = PrerequisiteSystem._player_buildings.duplicate(true)
    PrerequisiteSystem._player_buildings.clear()
    for id in 2:
        var player: PlayerData = _pm.get_player_data(id)
        _saved[id] = {"free": player.free_credits, "stored": player.stored_by_category.duplicate()}
        player.free_credits = 0
        player.stored_by_category.clear()
    for path: String in [BODY, FILL, FILL_DAMAGED]:
        BatchLoader._cache[path] = _model(path != BODY)
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.FILL
    clip.model_path = FILL
    clip.damaged_model_path = FILL_DAMAGED if has_damaged else ""
    clip.clip_name = "fill"
    _shipped = _ef.get_entity_data(SILO)
    var data: EntityData = _shipped.duplicate()
    data.art_data = data.art_data.duplicate()
    data.art_data.model_path = BODY
    # Keep both fill clips on the cached test body. The shipped damaged body
    # would defer clip creation until its GLB finishes loading.
    data.art_data.damaged_model_path = ""
    data.art_data.animations = [clip] as Array[AnimClipData]
    _ef._entity_cache[SILO] = data


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    _ef._entity_cache[SILO] = _shipped
    for path: String in [BODY, FILL, FILL_DAMAGED]:
        BatchLoader._cache.erase(path)
    for id in _saved:
        var player: PlayerData = _pm.get_player_data(id)
        player.free_credits = _saved[id]["free"]
        player.stored_by_category = _saved[id]["stored"]
    PrerequisiteSystem._player_buildings = _saved_buildings
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _model(animated: bool) -> PackedScene:
    var root := Node3D.new()
    var box := MeshInstance3D.new()
    box.name = "Box"
    box.mesh = BoxMesh.new()
    root.add_child(box)
    box.owner = root
    if animated:
        var animation := Animation.new()
        animation.length = CLIP_SECONDS
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, "Box")
        animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
        animation.position_track_insert_key(track, CLIP_SECONDS, Vector3.UP)
        var library := AnimationLibrary.new()
        library.add_animation("fill", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn(id: String, offset: Vector2i, player_id: int = 0) -> Node3D:
    var data: EntityData = _ef.get_entity_data(id)
    var info := {
        "world_pos": CellUtil.cell_origin_to_world(CENTER + offset, data.foundation),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)

    return entity


func _level_part(silo: Node3D) -> StorageLevelComponent:
    return silo.get_node("StorageLevelComponent") as StorageLevelComponent


## Frames in which the silos had something to do.
func _tick(seconds: float) -> int:
    var busy := 0
    for i in roundi(seconds / DT):
        for entity in _entities:
            if not is_instance_valid(entity):
                continue
            var part := entity.get_node_or_null("StorageLevelComponent")
            if part and part.is_processing():
                part._process(DT)
                busy += 1
            var art := entity.get_node("ArtComponent") as ArtComponent
            for record in art._clips:
                for key: String in ["player", "damaged_player"]:
                    var player: AnimationPlayer = record.get(key)
                    if player and player.is_playing():
                        player.advance(DT)
    return busy


func _record(silo: Node3D) -> Dictionary:
    return (silo.get_node("ArtComponent") as ArtComponent)._first_role(AnimClipData.Role.FILL)


func _level(silo: Node3D, damaged := false) -> float:
    var node: Node3D = _record(silo)["damaged_node" if damaged else "node"]
    return (node.get_node("Box") as Node3D).position.y


func _shows(silo: Node3D, expected: float) -> bool:
    return absf(_level(silo) - expected) < 0.002


# --- Level -------------------------------------------------------------------


func test_silo_shows_stored_share_of_the_capacity() -> void:
    _setup()
    var silo := _spawn(SILO, Vector2i.ZERO)
    TestHelper.assert_eq(_em.get_storage_capacity(0), SILO_ROOM, "fixture: one silo")
    _tick(2.0)
    TestHelper.assert_true((_record(silo)["node"] as Node3D).visible, "the contents show")
    TestHelper.assert_true(_shows(silo, 0.0), "empty")
    _em.add(0, 750, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.5), "half full: %s" % _level(silo))
    _em.add(0, 5000, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 1.0), "never above full")
    _em.deduct(0, 5750 - 375, "build")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.25), "spent: %s" % _level(silo))
    _teardown()


func test_free_credits_and_other_players_do_not_count() -> void:
    _setup()
    var silo := _spawn(SILO, Vector2i.ZERO)
    var other := _spawn(SILO, Vector2i(5, 0), 1)
    _em.add(0, 1000, "start", "", true)
    _em.add(1, 750, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.0), "starting credits are not Tiberium")
    TestHelper.assert_true(_shows(other, 0.5), "each owner has a level: %s" % _level(other))
    _teardown()


func test_other_storage_buildings_change_the_level_of_all_silos() -> void:
    _setup()
    var first := _spawn(SILO, Vector2i.ZERO)
    _em.add(0, 750, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(first, 0.5), "fixture: half full")
    var refinery := _spawn(REFINERY, Vector2i(6, 0))
    _tick(2.0)
    var share := 750.0 / (SILO_ROOM + REFINERY_ROOM)
    TestHelper.assert_true(_shows(first, share), "more room, lower level: %s" % _level(first))
    _bm.unregister_building_entity(refinery)
    refinery.free()
    _tick(2.0)
    TestHelper.assert_true(_shows(first, 0.5), "less room, higher level: %s" % _level(first))
    _teardown()


func test_captured_silo_shows_the_level_of_its_new_owner() -> void:
    _setup()
    var silo := _spawn(SILO, Vector2i.ZERO)
    var other := _spawn(SILO, Vector2i(5, 0), 1)
    _em.add(0, 1500, "harvest")
    _em.add(1, 375, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 1.0) and _shows(other, 0.25), "fixture: own levels")
    (silo.get_node("StatsComponent") as StatsComponent).player_id = 1
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, _level(other)), "as the others: %s" % _level(silo))
    _teardown()


func test_structure_of_a_mod_shows_its_own_resource() -> void:
    _setup()
    var data: EntityData = _ef.get_entity_data(SILO)
    data.storage_capacity = {"weed": 200}
    var tank := _spawn(SILO, Vector2i.ZERO)
    _em.add(0, 1000, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(tank, 0.0), "tiberium is not in it: %s" % _level(tank))
    _em.add(0, 50, "harvest", "weed")
    _tick(2.0)
    TestHelper.assert_true(_shows(tank, 0.25), "a quarter of the weed: %s" % _level(tank))
    _teardown()


func test_level_without_any_storage_or_owner_is_empty() -> void:
    _setup()
    _em.add(0, 750, "harvest")
    var silo := _spawn(SILO, Vector2i.ZERO)
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.5), "fixture: half full")
    # The only storage is lost, as for a silo that burns down while it is still in view.
    _bm.unregister_building_entity(silo)
    TestHelper.assert_eq(_em.get_storage_capacity(0), 0, "fixture: no storage")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.0), "no storage: %s" % _level(silo))
    var unowned := _spawn(SILO, Vector2i(5, 0), -1)
    _tick(2.0)
    TestHelper.assert_true(_shows(unowned, 0.0), "nobody's silo: %s" % _level(unowned))
    _teardown()


# --- Movement ----------------------------------------------------------------


func test_change_is_smooth_and_then_costs_nothing() -> void:
    _setup()
    var silo := _spawn(SILO, Vector2i.ZERO)
    _tick(0.1)
    _em.add(0, 1500, "crate")
    var last := 0.0
    for i in 50:
        _tick(DT)
        TestHelper.assert_true(_level(silo) > last, "it rises")
        TestHelper.assert_true(_level(silo) - last < 0.05, "without a jump")
        last = _level(silo)
    _tick(1.0)
    TestHelper.assert_true(_shows(silo, 1.0), "it arrives")
    TestHelper.assert_eq(_tick(1.0), 0, "and has nothing to do")
    _teardown()


func test_first_look_is_the_present_level() -> void:
    _setup()
    _em.add(0, 750, "harvest")
    var silo := _spawn(SILO, Vector2i.ZERO)
    _tick(DT)
    TestHelper.assert_true(_shows(silo, 0.5), "at once: %s" % _level(silo))
    _teardown()


# --- Damage, power, missing models -------------------------------------------


func test_damaged_silo_keeps_its_level() -> void:
    for has_damaged: bool in [true, false]:
        _setup(has_damaged)
        var silo := _spawn(SILO, Vector2i.ZERO)
        _em.add(0, 750, "harvest")
        _tick(2.0)
        var health := silo.get_node("HealthComponent") as HealthComponent
        health.take_damage(health.max_health * 6 / 10)
        var intact: Node3D = _record(silo)["node"]
        TestHelper.assert_eq(intact.visible, not has_damaged, "swapped only if there is one")
        TestHelper.assert_true(absf(_level(silo, has_damaged) - 0.5) < 0.002, "same level")
        _em.add(0, 375, "harvest")
        _tick(2.0)
        TestHelper.assert_true(absf(_level(silo, has_damaged) - 0.75) < 0.002, "it still rises")
        health.heal(health.max_health)
        TestHelper.assert_true(intact.visible and _shows(silo, 0.75), "repaired: the same")
        _teardown()


func test_blackout_does_not_matter_and_nobody_plays_the_clip() -> void:
    _setup()
    var silo := _spawn(SILO, Vector2i.ZERO)
    var art := silo.get_node("ArtComponent") as ArtComponent
    art._on_power_state_changed(false)
    _em.add(0, 750, "harvest")
    _tick(2.0)
    TestHelper.assert_true(_shows(silo, 0.5), "it fills without power: %s" % _level(silo))
    art._on_power_state_changed(true)
    TestHelper.assert_true(not art.play_clip(AnimClipData.Role.FILL, "fill", true), "not played")
    _tick(0.7)
    TestHelper.assert_true(_shows(silo, 0.5), "it stays: %s" % _level(silo))
    _teardown()


func test_shipped_silos_have_room_for_tiberium() -> void:
    # Storage=60 of the original, 25 credits each. A refinery has Storage=80.
    for id: String in ["GDI_SILO", "NOD_SILO"]:
        var data: EntityData = _ef.get_entity_data(id)
        TestHelper.assert_eq(data.storage_capacity.get("tiberium", 0), 1500, id)


func test_silo_without_the_clip_needs_no_component() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    TestHelper.assert_eq(refinery.get_node_or_null("StorageLevelComponent"), null, "none")
    TestHelper.assert_true(
        _spawn(SILO, Vector2i(6, 0)).has_node("StorageLevelComponent"), "one with the clip"
    )
    _teardown()
