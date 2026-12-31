extends Node

# The refinery takes the container off the harvester and puts it back (#583).
# Factory-spawned entities, every component ticked together, small models built here.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const REFINERY: String = "GDI_REFINERY"
const HARVESTER: String = "GDI_HARVESTER"
const DOCKED: String = "GDI_HARVESTER_DOCKED"
const CARRYALL: String = "GDI_CARRYALL"
const BODY: String = "res://__transfer_refinery__.tscn"
const CLAMP: String = "res://__transfer_clamp__.tscn"
const CLAMP_DAMAGED: String = "res://__transfer_clamp_damaged__.tscn"
const BUILDUP: String = "res://__transfer_buildup__.tscn"
const FULL_LOOK: String = "res://__transfer_harvester__.tscn"
const DOCKED_LOOK: String = "res://__transfer_harvester_docked__.tscn"
const PATHS: Array[String] = [BODY, CLAMP, CLAMP_DAMAGED, BUILDUP, FULL_LOOK, DOCKED_LOOK]
const UNLOADING: int = DockClientComponent.State.UNLOADING
const QUEUED: int = DockClientComponent.State.QUEUED
const FULL_LOAD: float = 28.0
## The rules give 2 bales a second.
const FULL_SECONDS: float = 14.0
const CLIP_SECONDS: float = 2.4
## The clamp moves this far, evenly.
const WAY: float = 2.4
## A load that sinks 0.15 m from full to empty.
const LOAD: String = "load__150"
const LOAD_WAY: float = 0.15

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _bm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _shipped: Dictionary[String, EntityData] = {}


## `without` names models that do not exist.
func _setup(without: Array[String] = [], with_buildup := false) -> void:
    _sm._pending_moves.clear()
    _sm._pending_index = 0
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    for path in PATHS:
        BatchLoader._cache[path] = _model(path in [CLAMP, CLAMP_DAMAGED, BUILDUP])
        # Baked by path, while the scene has none on disk.
        (BatchLoader._cache[path] as PackedScene).take_over_path(path)
    _set_art(HARVESTER, FULL_LOOK, [])
    _set_art(DOCKED, "" if DOCKED_LOOK in without else DOCKED_LOOK, [])
    var clips: Array[AnimClipData] = []
    if CLAMP not in without:
        clips.append(_clip(AnimClipData.Role.PRE_PRODUCTION, CLAMP))
        clips[0].damaged_model_path = CLAMP_DAMAGED
    if with_buildup:
        clips.append(_clip(AnimClipData.Role.BUILDUP, BUILDUP))
    _set_art(REFINERY, BODY, clips)


func _set_art(id: String, model_path: String, clips: Array[AnimClipData]) -> void:
    _shipped[id] = _ef.get_entity_data(id)
    var data: EntityData = _shipped[id].duplicate()
    data.art_data = data.art_data.duplicate()
    data.art_data.model_path = model_path
    # Only the small models from here: one that is not loaded holds back all of them.
    data.art_data.damaged_model_path = ""
    data.art_data.animations = clips
    _ef._entity_cache[id] = data


func _clip(role: AnimClipData.Role, path: String) -> AnimClipData:
    var clip := AnimClipData.new()
    clip.role = role
    clip.model_path = path
    clip.clip_name = "dock"
    return clip


func _teardown() -> void:
    _sm.deselect_all()
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    UnitMeshRenderer.clear_all()
    for id in _shipped:
        _ef._entity_cache[id] = _shipped[id]
    _shipped.clear()
    for path in PATHS:
        BatchLoader._cache.erase(path)
        for key: String in ModelBaker._bake_cache.keys():
            if key.begins_with(path):
                ModelBaker._bake_cache.erase(key)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


## A box, with a clip "dock" that moves it by WAY when asked for.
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
        animation.position_track_insert_key(track, CLIP_SECONDS, Vector3(WAY, 0, 0))
        var library := AnimationLibrary.new()
        library.add_animation("dock", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn(id: String, offset: Vector2i, placement: Dictionary = {}) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": 0,
        "parent": Engine.get_main_loop().root,
    }
    info.merge(placement)
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    var art := _art(entity)
    if art._eligible_for_instancing() and is_instance_valid(art._model_root):
        # Deferred in the game, and a test has no end of the frame.
        art._register_with_renderer(art._model_root)
    _sh.rebuild()
    return entity


func _spawn_harvester(offset: Vector2i, load_size: float = FULL_LOAD) -> Node3D:
    var entity := _spawn(HARVESTER, offset)
    _harvest(entity).set_cargo("tiberium_green", load_size)
    _harvest(entity).harvestable_types = PackedStringArray(["none"])
    return entity


func _tick(frames: int) -> void:
    for i in frames:
        _sh._physics_process(DT)
        _sm._process(DT)
        for entity in _entities:
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            for part: String in ["MovementController", "CarryallComponent"]:
                var body := entity.get_node_or_null(part)
                if body:
                    body._physics_process(DT)
            for part: String in [
                "DockHostComponent",
                "DockUnloadComponent",
                "DockClientComponent",
                "HarvestComponent",
            ]:
                var component := entity.get_node_or_null(part)
                if component and component.is_processing():
                    component._process(DT)


func _tick_until(done: Callable, max_frames: int) -> bool:
    for i in max_frames:
        if done.call():
            return true
        _tick(1)
    return done.call()


func _harvest(entity: Node3D) -> HarvestComponent:
    return entity.get_node("HarvestComponent") as HarvestComponent


func _client(entity: Node3D) -> DockClientComponent:
    return entity.get_node("DockClientComponent") as DockClientComponent


func _art(entity: Node3D) -> ArtComponent:
    return entity.get_node("ArtComponent") as ArtComponent


func _clamp(refinery: Node3D) -> Dictionary:
    return _art(refinery)._first_role(AnimClipData.Role.PRE_PRODUCTION)


## How far the clamp is, in seconds of the clip.
func _pose(refinery: Node3D, damaged := false) -> float:
    var node: Node3D = _clamp(refinery)["damaged_node" if damaged else "node"]
    return (node.get_node("Box") as Node3D).position.x / WAY * CLIP_SECONDS


func _is_at(refinery: Node3D, seconds: float) -> bool:
    return absf(_pose(refinery) - seconds) < 0.05


## The model that the harvester is drawn with.
func _look(harvester: Node3D) -> String:
    return UnitMeshRenderer._registry[harvester]["model_path"]


## A harvester that has unloaded for `seconds`.
func _unloading(refinery: Node3D, seconds: float, load_size: float = FULL_LOAD) -> Node3D:
    var harvester := _spawn_harvester(Vector2i(8, 1), load_size)
    TestHelper.assert_eq(_look(harvester), FULL_LOOK, "fixture: it starts with its container")
    _harvest(harvester).set_target_refinery(refinery)
    TestHelper.assert_true(_tick_until(_is_unloading.bind(harvester), 900), "fixture: it docks")
    _tick(roundi(seconds / DT))
    return harvester


func _is_unloading(harvester: Node3D) -> bool:
    return _client(harvester).get_state() == UNLOADING


## Either may be freed.
func _check_ended(refinery: Variant, harvester: Variant, how: String) -> void:
    if is_instance_valid(refinery):
        TestHelper.assert_true(_is_at(refinery, 0.0), "%s: the clamp is parked" % how)
    if is_instance_valid(harvester):
        TestHelper.assert_eq(_look(harvester), FULL_LOOK, "%s: the container is back" % how)


# --- The way in and out ------------------------------------------------------


func test_container_goes_in_and_comes_back_with_the_last_bale() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    TestHelper.assert_true((_clamp(refinery)["node"] as Node3D).visible, "the clamp shows")
    TestHelper.assert_true(_is_at(refinery, 0.0), "parked, without a harvester")
    var harvester := _unloading(refinery, DT)
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "the harvester gives the container away")
    TestHelper.assert_true(_pose(refinery) > 1.0 / 30.0, "the clamp has it, beyond frame one")
    TestHelper.assert_true(_is_at(refinery, 0.0), "at the start of the way")
    TestHelper.assert_true(_harvest(harvester).get_cargo() < FULL_LOAD, "it unloads meanwhile")
    _tick(roundi(1.2 / DT))
    TestHelper.assert_true(_is_at(refinery, 1.2), "half way in: %s" % _pose(refinery))
    _tick(roundi(1.5 / DT))
    TestHelper.assert_true(_is_at(refinery, CLIP_SECONDS), "inside")
    _tick(roundi(5.0 / DT))
    TestHelper.assert_true(_is_at(refinery, CLIP_SECONDS), "it stays there")
    # One second is left, so the container is one second away from the harvester.
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _harvest(harvester).get_cargo() <= 2.0, 900),
        "two bales are left"
    )
    TestHelper.assert_true(_is_at(refinery, 1.0), "on the way out: %s" % _pose(refinery))
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "not yet back on the harvester")
    while _is_unloading(harvester):
        TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "one container at any time")
        _tick(1)
    TestHelper.assert_eq(_harvest(harvester).get_cargo(), 0.0, "all is unloaded")
    _check_ended(refinery, harvester, "leaving")
    _teardown()


func test_small_load_turns_back_half_way() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var harvester := _unloading(refinery, DT, 4.0)
    var farthest := 0.0
    var last := 0.0
    while _is_unloading(harvester):
        last = _pose(refinery)
        farthest = maxf(farthest, last)
        _tick(1)
    TestHelper.assert_true(absf(farthest - 1.0) < 0.05, "1 s in, 1 s out: %s" % farthest)
    TestHelper.assert_true(last < 0.1, "it is at the harvester when that leaves: %s" % last)
    _check_ended(refinery, harvester, "leaving")
    _teardown()


func test_transfer_costs_no_time() -> void:
    for load_size: float in [2.0, 6.0, FULL_LOAD]:
        var frames: Array[int] = []
        for without: Array[String] in [[] as Array[String], [CLAMP] as Array[String]]:
            _setup(without)
            var refinery := _spawn(REFINERY, Vector2i.ZERO)
            var harvester := _unloading(refinery, 0.0, load_size)
            frames.append(0)
            while _is_unloading(harvester) and frames[-1] < 2000:
                _tick(1)
                frames[-1] += 1
            _teardown()
        TestHelper.assert_true(frames[1] >= roundi(load_size * 30) - 2, "fixture: it takes time")
        TestHelper.assert_eq(frames[0], frames[1], "%s bales: as long as without" % load_size)


# --- The load in the container -----------------------------------------------


## The clamp turns the container over and lifts it out of nothing. The crystals are a node
## or a bone in it, and the clip may move them too.
func _use_container(has_bones: bool, is_keyed: bool) -> void:
    for path: String in [CLAMP, CLAMP_DAMAGED]:
        var root := Node3D.new()
        var box := Node3D.new()
        box.name = "Box"
        root.add_child(box)
        box.owner = root
        var load_path := "Box/" + LOAD
        var rest := Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3(0.0, 0.7, 0.1))
        if has_bones:
            var skeleton := Skeleton3D.new()
            skeleton.name = "Rig"
            box.add_child(skeleton)
            skeleton.owner = root
            skeleton.add_bone("container")
            skeleton.set_bone_rest(0, Transform3D(Basis(Vector3.UP, 1.0), Vector3.ZERO))
            skeleton.add_bone(LOAD)
            skeleton.set_bone_parent(1, 0)
            skeleton.set_bone_rest(1, skeleton.get_bone_rest(0).affine_inverse() * rest)
            skeleton.reset_bone_poses()
            rest = skeleton.get_bone_rest(1)
            load_path = "Box/Rig:" + LOAD
        else:
            var crystals := Node3D.new()
            crystals.name = LOAD
            crystals.transform = rest
            box.add_child(crystals)
            crystals.owner = root
        var animation := Animation.new()
        animation.length = CLIP_SECONDS
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, "Box")
        animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
        animation.position_track_insert_key(track, CLIP_SECONDS, Vector3(WAY, 0, 0))
        track = animation.add_track(Animation.TYPE_ROTATION_3D)
        animation.track_set_path(track, "Box")
        animation.rotation_track_insert_key(track, 0.0, Quaternion.IDENTITY)
        animation.rotation_track_insert_key(track, CLIP_SECONDS, Quaternion(Vector3.BACK, 1.5))
        if is_keyed:
            track = animation.add_track(Animation.TYPE_POSITION_3D)
            animation.track_set_path(track, load_path)
            for key in [0.0, CLIP_SECONDS]:
                animation.position_track_insert_key(track, key, rest.origin)
        var library := AnimationLibrary.new()
        library.add_animation("dock", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
        var scene := PackedScene.new()
        scene.pack(root)
        root.free()
        BatchLoader._cache[path] = scene


## How far the crystals are below their full height, in the axes of the container.
func _sunk(refinery: Node3D, damaged: bool) -> float:
    var node: Node3D = _clamp(refinery)["damaged_node" if damaged else "node"]
    var place := Vector3.ZERO
    if node.has_node("Box/Rig"):
        place = (node.get_node("Box/Rig") as Skeleton3D).get_bone_global_pose(1).origin
    else:
        place = (node.get_node("Box/" + LOAD) as Node3D).position
    TestHelper.assert_true(
        place.distance_to(Vector3(0.0, place.y, 0.1)) < 0.0001, "straight down: %s" % place
    )
    return 0.7 - place.y


func _level(harvester: Node3D) -> float:
    return UnitMeshRenderer._registry[harvester]["part_state"].b


func test_load_sinks_in_the_container_and_does_not_jump() -> void:
    for has_bones: bool in [false, true]:
        for is_keyed: bool in [false, true]:
            _setup()
            _use_container(has_bones, is_keyed)
            var refinery := _spawn(REFINERY, Vector2i.ZERO)
            var harvester := _unloading(refinery, 0.0)
            TestHelper.assert_true(_level(harvester) > 0.99, "it comes full")
            var last := 0.0
            var worst := 0.0
            var largest_step := 0.0
            var ticks := 0
            while _is_unloading(harvester):
                _tick(1)
                if _look(harvester) != DOCKED_LOOK:
                    continue
                var expected := (1.0 - _harvest(harvester).get_cargo() / FULL_LOAD) * LOAD_WAY
                for damaged: bool in [false, true]:
                    worst = maxf(worst, absf(_sunk(refinery, damaged) - expected))
                worst = maxf(worst, absf((1.0 - _level(harvester)) * LOAD_WAY - expected))
                largest_step = maxf(largest_step, absf(expected - last))
                last = _sunk(refinery, false)
                ticks += 1
            var label := "bones %s, keys %s" % [has_bones, is_keyed]
            TestHelper.assert_true(ticks > 800, "%s: it takes 14 s (%d)" % [label, ticks])
            TestHelper.assert_true(worst < 0.0002, "%s: as low as the cargo (%f)" % [label, worst])
            TestHelper.assert_true(largest_step < 0.0005, "%s: no jump" % label)
            TestHelper.assert_true(last > LOAD_WAY - 0.0005, "%s: empty at the end" % label)
            TestHelper.assert_eq(_level(harvester), 0.0, "%s: like the harvester" % label)
            # The next one brings a small load.
            _unloading(refinery, DT, 4.0)
            var sunk := _sunk(refinery, false)
            TestHelper.assert_true(
                absf(sunk - LOAD_WAY * 24.0 / 28.0) < 0.001, "%s: 4 bales (%f)" % [label, sunk]
            )
            _teardown()


# --- What can end it ---------------------------------------------------------


func _end_early(how: String, refinery: Node3D, harvester: Node3D) -> void:
    match how:
        "new order":
            _harvest(harvester).cancel_harvest(true)
        "harvester destroyed":
            harvester.free()
        "refinery destroyed":
            (refinery.get_node("HealthComponent") as HealthComponent).kill()
            refinery.free()
        "evicted":
            var host := refinery.get_node("DockHostComponent") as DockHostComponent
            host.leave_dock(host.current_docker)


func test_every_early_end_gives_the_container_back() -> void:
    for how: String in ["new order", "harvester destroyed", "refinery destroyed", "evicted"]:
        for seconds: float in [1.0, 5.0]:
            _setup()
            var refinery := _spawn(REFINERY, Vector2i.ZERO)
            var harvester := _unloading(refinery, seconds)
            TestHelper.assert_true(_pose(refinery) > 0.9, "%s: fixture: it is lifted" % how)
            TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "%s: fixture: docked" % how)
            _end_early(how, refinery, harvester)
            _check_ended(refinery, harvester, how)
            # An evicted harvester that still has a load comes back at once.
            if how != "evicted":
                _tick(5)
                _check_ended(refinery, harvester, how + ", later")
            _teardown()


func test_sold_refinery_gives_the_container_back_before_it_folds_up() -> void:
    _setup([], true)
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var harvester := _unloading(refinery, 1.0)
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "fixture: docked")
    _bm.sell_building(refinery)
    TestHelper.assert_true(
        StructureTransitionComponent.is_active_on(refinery), "fixture: it folds up"
    )
    _check_ended(refinery, harvester, "sold")
    TestHelper.assert_true(not (_clamp(refinery)["node"] as Node3D).visible, "no clamp any more")
    _teardown()


func test_carryall_gets_no_harvester_without_container() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var harvester := _unloading(refinery, 1.0, 6.0)
    var carryall := _spawn(CARRYALL, Vector2i(4, -2))
    var component := carryall.get_node("CarryallComponent") as CarryallComponent
    TestHelper.assert_true(not component.can_pick_up(harvester), "not while it unloads")
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "which is when it has no container")
    while _is_unloading(harvester):
        _tick(1)
    _tick(60)
    TestHelper.assert_true(component.can_pick_up(harvester), "afterwards it may")
    _check_ended(refinery, harvester, "unloaded")
    _teardown()


func test_next_in_the_queue_keeps_its_container_until_its_turn() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var first := _unloading(refinery, 1.0)
    var second := _spawn_harvester(Vector2i(8, 4))
    _harvest(second).set_target_refinery(refinery)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _client(second).get_state() == QUEUED, 60), "it waits"
    )
    _tick(60)
    TestHelper.assert_eq(_look(first), DOCKED_LOOK, "the first is served")
    TestHelper.assert_eq(_look(second), FULL_LOOK, "the second has its container")
    TestHelper.assert_true(
        _tick_until(_is_unloading.bind(second), 2400), "the second gets the dock"
    )
    TestHelper.assert_eq(_look(first), FULL_LOOK, "the first has left with its container")
    _tick(roundi(1.0 / DT))
    TestHelper.assert_eq(_look(second), DOCKED_LOOK, "now the second is served")
    TestHelper.assert_true(_is_at(refinery, 1.0), "from the start: %s" % _pose(refinery))
    _teardown()


# --- What must not end it ----------------------------------------------------


## A tank two cells from the dock that is boxed in makes its idle neighbours step aside.
func test_boxed_in_unit_does_not_push_the_harvester_off_the_dock() -> void:
    for unloads: bool in [true, false]:
        _setup()
        MovementController._scattered_this_frame.clear()
        var refinery := _spawn(REFINERY, Vector2i.ZERO)
        var harvester := _unloading(refinery, 1.0)
        if not unloads:
            _harvest(harvester).cancel_harvest(true)
        var dock := CellUtil.world_to_cell(harvester.global_position)
        var tank: Node3D = null
        for dx in range(-1, 2):
            for dz in range(-3, 0):
                var cell := dock + Vector2i(dx, dz)
                if not _sh.is_cell_blocked(cell):
                    var spawned := _spawn("GDI_TITAN", cell - CENTER)
                    tank = spawned if cell == dock + Vector2i(0, -2) else tank
        (tank.get_node("MovementController") as MovementController)._scatter_blockers()
        _tick(120)
        var stays := CellUtil.world_to_cell(harvester.global_position) == dock
        TestHelper.assert_eq(stays, unloads, "unloading %s: it stays" % unloads)
        TestHelper.assert_eq(_look(harvester) == DOCKED_LOOK, unloads, "its look fits")
        _teardown()


func test_blackout_and_new_owner_change_nothing() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var harvester := _unloading(refinery, 1.0)
    _art(refinery)._on_power_state_changed(false)
    (refinery.get_node("StatsComponent") as StatsComponent).player_id = 1
    _tick(roundi(0.5 / DT))
    TestHelper.assert_true(_is_unloading(harvester), "it goes on unloading")
    TestHelper.assert_true(_is_at(refinery, 1.5), "so the clamp goes on: %s" % _pose(refinery))
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "with the container")
    _teardown()


func test_damaged_clamp_takes_over_the_pose() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    var health := refinery.get_node("HealthComponent") as HealthComponent
    _unloading(refinery, 1.0)
    var intact: Node3D = _clamp(refinery)["node"]
    var damaged: Node3D = _clamp(refinery)["damaged_node"]
    TestHelper.assert_true(intact.visible and not damaged.visible, "intact")
    health.take_damage(health.max_health * 6 / 10)
    TestHelper.assert_true(damaged.visible and not intact.visible, "the damaged one shows")
    TestHelper.assert_true(absf(_pose(refinery, true) - 1.0) < 0.05, "at the same place")
    _tick(roundi(0.5 / DT))
    TestHelper.assert_true(absf(_pose(refinery, true) - 1.5) < 0.05, "and it moves on")
    health.heal(health.max_health)
    TestHelper.assert_true(intact.visible and not damaged.visible, "repaired")
    TestHelper.assert_true(_is_at(refinery, 1.5), "still at the same place")
    _teardown()


func test_only_the_unload_moves_the_clamp() -> void:
    _setup()
    var refinery := _spawn(REFINERY, Vector2i.ZERO)
    _unloading(refinery, 1.0)
    var art := _art(refinery)
    TestHelper.assert_true(
        not art.play_clip(AnimClipData.Role.PRE_PRODUCTION, "dock", true), "not played by name"
    )
    art.rest_clip(AnimClipData.Role.PRE_PRODUCTION)
    TestHelper.assert_true(_is_at(refinery, 1.0), "nor sent back: %s" % _pose(refinery))
    _teardown()


# --- Missing models and buildup ----------------------------------------------


func test_without_both_models_the_harvester_just_unloads() -> void:
    for missing: String in [CLAMP, DOCKED_LOOK]:
        _setup([missing])
        var refinery := _spawn(REFINERY, Vector2i.ZERO)
        var harvester := _unloading(refinery, 3.0)
        TestHelper.assert_true(
            _harvest(harvester).get_cargo() < FULL_LOAD - 5.0, "it unloads without %s" % missing
        )
        TestHelper.assert_eq(_look(harvester), FULL_LOOK, "it keeps its container")
        if missing != CLAMP:
            TestHelper.assert_true(_is_at(refinery, 0.0), "the clamp fetches no second one")
        _teardown()


func test_transfer_starts_when_the_buildup_ends() -> void:
    _setup([], true)
    var refinery := _spawn(REFINERY, Vector2i.ZERO, {"buildup": true})
    var art := _art(refinery)
    if art._cover.is_empty():
        art._buildup_requested = true
        art._maybe_start_buildup()
    TestHelper.assert_true(not art._cover.is_empty(), "fixture: the buildup plays")
    TestHelper.assert_true(not (_clamp(refinery)["node"] as Node3D).visible, "no clamp yet")
    var harvester := _unloading(refinery, 1.0)
    TestHelper.assert_eq(_look(harvester), FULL_LOOK, "it unloads with its container on")
    art._finish_buildup()
    TestHelper.assert_true((_clamp(refinery)["node"] as Node3D).visible, "the clamp appears")
    _tick(roundi(1.0 / DT))
    TestHelper.assert_eq(_look(harvester), DOCKED_LOOK, "then the container is taken")
    TestHelper.assert_true(_is_at(refinery, 1.0), "from the start: %s" % _pose(refinery))
    _teardown()


# --- Data --------------------------------------------------------------------


func test_shipped_harvesters_have_a_look_without_container() -> void:
    for id: String in ["GDI_HARVESTER", "NOD_HARVESTER"]:
        var data: EntityData = _ef.get_entity_data(id)
        var docked: EntityData = _ef.get_entity_data(data.unloading_class)
        TestHelper.assert_true(docked != null and docked.id != id, "%s has another look" % id)
        TestHelper.assert_true(docked != null and docked.art_data != null, "%s: with art" % id)
        TestHelper.assert_true(not docked.buildable, "%s: that nobody can build" % id)
