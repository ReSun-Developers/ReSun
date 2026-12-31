extends Node

# The door of a damaged factory and the clip under it (issue #665): the damaged model takes
# over where the intact one is, and gives way to it again after a repair. Own models: a
# panel that rises, and a light behind it that moves aside. The tests look at the panel
# that can be seen, next to a second factory of the same kind that is never damaged.
# The clip of the factory at work (issue #738) swaps in the same way.

const FACTORY := "TEST_DAMAGED_DOOR_FACTORY"
const DOOR := "res://__test_damaged_door__.tscn"
const DOOR_DAMAGED := "res://__test_damaged_door_damaged__.tscn"
const UNDER := "res://__test_damaged_door_under__.tscn"
const UNDER_DAMAGED := "res://__test_damaged_door_under_damaged__.tscn"
const BUILDUP := "res://__test_damaged_door_buildup__.tscn"
const MISSING := "res://__test_damaged_door_missing__.tscn"
const WORK := "res://__test_damaged_door_work__.tscn"
const WORK_DAMAGED := "res://__test_damaged_door_work_damaged__.tscn"
const PATHS: Array[String] = [DOOR, DOOR_DAMAGED, UNDER, UNDER_DAMAGED, BUILDUP, WORK, WORK_DAMAGED]
## The door rises by this much in this time. It is far below the ground in the bind pose.
const RISE: float = 2.0
const SECONDS: float = 1.0
const BIND_Y: float = -9.0

var _nodes: Array[Node] = []
var _factory: Node3D
var _intact: Node3D
var _fog_was: bool
var _shroud_was: bool


func _setup(change := Callable()) -> void:
    _teardown()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    TerrainSystem.init_grid(64, 64)
    # The animations of the damaged models have another length: only the way counts.
    BatchLoader._cache[DOOR] = _rising_model("Door", SECONDS)
    BatchLoader._cache[DOOR_DAMAGED] = _rising_model("DoorDamaged", SECONDS * 2.5)
    BatchLoader._cache[UNDER] = _rising_model("Under", SECONDS)
    BatchLoader._cache[UNDER_DAMAGED] = _rising_model("UnderDamaged", SECONDS * 0.5)
    BatchLoader._cache[BUILDUP] = _rising_model("Buildup", SECONDS)
    var data := _factory_data()
    if change.is_valid():
        change.call(data)
    EntityFactory._entity_cache[FACTORY] = data
    _factory = _spawn(Vector2i(20, 20))
    _intact = _spawn(Vector2i(40, 40))


func _teardown() -> void:
    if _nodes.is_empty():
        return
    for node in _nodes:
        if is_instance_valid(node):
            BuildingManager.unregister_building_entity(node as Node3D)
            node.free()
    _nodes.clear()
    EntityFactory._entity_cache.erase(FACTORY)
    for path in PATHS:
        BatchLoader._cache.erase(path)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was


func _rising_model(
    part: String, length: float, clip_names: Array[String] = ["open", "salvo"]
) -> PackedScene:
    var root := Node3D.new()
    var panel := MeshInstance3D.new()
    panel.name = part
    panel.mesh = BoxMesh.new()
    panel.position.y = BIND_Y
    root.add_child(panel)
    panel.owner = root
    var library := AnimationLibrary.new()
    for clip_name in clip_names:
        var clip := Animation.new()
        clip.length = length
        var track := clip.add_track(Animation.TYPE_POSITION_3D)
        clip.track_set_path(track, NodePath(part))
        clip.position_track_insert_key(track, 0.0, Vector3.ZERO)
        clip.position_track_insert_key(track, length, Vector3(0.0, RISE, 0.0))
        library.add_animation(clip_name, clip)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _factory_data() -> EntityData:
    var data := EntityData.new()
    data.id = FACTORY
    data.entity_type = EntityData.EntityType.BUILDING
    data.foundation = Vector2i(4, 3)
    data.strength = 100
    data.factory = "VehicleType"
    data.buildable_queue = "BuildingType"
    data.exit_offset = Vector3(5, 0, 0)
    data.exit_delay = 1.5
    data.art_data = ArtData.new()
    data.art_data.id = FACTORY
    data.art_data.placeholder_size = Vector3(8, 2.5, 6)
    data.art_data.animations = [
        _clip(AnimClipData.Role.DOOR, DOOR, DOOR_DAMAGED),
        _clip(AnimClipData.Role.UNDER_DOOR, UNDER, UNDER_DAMAGED),
    ]
    return data


func _clip(role: AnimClipData.Role, model: String, damaged: String = "") -> AnimClipData:
    var clip := AnimClipData.new()
    clip.role = role
    clip.model_path = model
    clip.damaged_model_path = damaged
    clip.clip_name = "open"
    return clip


func _spawn(cell: Vector2i) -> Node3D:
    var entity := EntityFactory.spawn(
        FACTORY,
        {
            "world_pos": CellUtil.cell_to_world(cell),
            "player_id": 0,
            "parent": (Engine.get_main_loop() as SceneTree).root
        }
    )
    _nodes.append(entity)
    return entity


func _art(factory: Node3D) -> ArtComponent:
    return factory.get_node("ArtComponent") as ArtComponent


func _set_health(health: int) -> void:
    (_factory.get_node("HealthComponent") as HealthComponent).current_health = health


## What both factories go through: a unit appears and the door opens for it, or closes.
func _start_exit() -> void:
    for factory: Node3D in [_factory, _intact]:
        (factory.get_node("ExitComponent") as ExitComponent).unit_spawned.emit(null)
        (factory.get_node("FactoryComponent") as FactoryComponent).exit_in_progress.emit()


func _end_exit() -> void:
    for factory: Node3D in [_factory, _intact]:
        (factory.get_node("ExitComponent") as ExitComponent).exit_completed.emit()


## The suite runs in one frame, so the clips are moved by hand.
func _run(seconds: float) -> void:
    for factory: Node3D in [_factory, _intact]:
        for player: AnimationPlayer in _art(factory).find_children(
            "*", "AnimationPlayer", true, false
        ):
            # advance() also moves a player at rest, which the engine does not.
            if player.is_playing():
                player.advance(seconds)


## The part `part` that can be seen, intact or damaged, or null.
func _seen(factory: Node3D, part: String) -> MeshInstance3D:
    var seen: Array[MeshInstance3D] = []
    for panel: MeshInstance3D in _art(factory).find_children(
        part + "*", "MeshInstance3D", true, false
    ):
        if panel.is_visible_in_tree():
            seen.append(panel)
    TestHelper.assert_true(seen.size() <= 1, "never both models of %s" % part)
    return seen[0] if not seen.is_empty() else null


func _assert_height(part: String, damaged: bool, height: float, msg: String) -> void:
    var panel := _seen(_factory, part)
    TestHelper.assert_true(panel != null, "%s: %s can be seen" % [msg, part])
    if panel == null:
        return
    TestHelper.assert_eq(
        String(panel.name), part + ("Damaged" if damaged else ""), "%s: model of %s" % [msg, part]
    )
    TestHelper.assert_true(
        absf(panel.position.y - height) < 0.001,
        "%s: %s at %s, expected %s" % [msg, part, panel.position.y, height]
    )
    var twin := _seen(_intact, part)
    TestHelper.assert_eq(String(twin.name), part, "fixture: the other factory is intact")
    TestHelper.assert_true(
        absf(panel.position.y - twin.position.y) < 0.001, "%s: %s as without damage" % [msg, part]
    )


# --- Damage and repair at every point of an exit -----------------------------


func test_closed_door_swaps_at_half_health() -> void:
    _setup()
    _assert_height("Door", false, 0.0, "complete")
    _set_health(51)
    _assert_height("Door", false, 0.0, "just above half health")
    _set_health(50)
    _assert_height("Door", true, 0.0, "at half health")
    _run(SECONDS)
    _assert_height("Door", true, 0.0, "nobody comes out")
    for player: AnimationPlayer in _art(_factory).find_children(
        "*", "AnimationPlayer", true, false
    ):
        TestHelper.assert_true(not player.is_playing(), "a door at rest costs no time")
    _set_health(51)
    _assert_height("Door", false, 0.0, "repaired")
    _teardown()


func test_swap_keeps_the_door_where_it_is() -> void:
    # Name of the moment, what happens until then, height there and a quarter second on.
    var moments: Array[Array] = [
        ["opening", [_start_exit, _run.bind(0.25)], 0.5, 1.0],
        ["open", [_start_exit, _run.bind(1.5)], 2.0, 2.0],
        ["closing", [_start_exit, _run.bind(1.5), _end_exit, _run.bind(0.25)], 1.5, 1.0],
        [
            "next unit before it is closed",
            [_start_exit, _run.bind(1.5), _end_exit, _run.bind(0.75), _start_exit],
            0.5,
            1.0
        ],
        ["next unit at once", [_start_exit, _run.bind(1.5), _end_exit, _start_exit], 2.0, 2.0],
        ["closed again", [_start_exit, _run.bind(1.5), _end_exit, _run.bind(1.5)], 0.0, 0.0],
    ]
    for damaged: bool in [true, false]:
        for moment in moments:
            _setup()
            _set_health(100 if damaged else 30)
            for step: Callable in moment[1]:
                step.call()
            var msg: String = "%s, %s" % [moment[0], "damaged" if damaged else "repaired"]
            _assert_height("Door", not damaged, moment[2], msg + ", before")
            _set_health(30 if damaged else 100)
            _assert_height("Door", damaged, moment[2], msg)
            _run(0.25)
            _assert_height("Door", damaged, moment[3], msg + ", goes on")
            _teardown()


func test_door_that_is_damaged_and_repaired_again_and_again() -> void:
    _setup()
    _start_exit()
    for step in 9:
        _run(0.1)
        _set_health(30 if step % 2 == 0 else 100)
        _assert_height("Door", step % 2 == 0, RISE * 0.1 * (step + 1), "opening, %d" % step)
    _run(0.5)
    _end_exit()
    for step in 9:
        _run(0.1)
        _set_health(30 if step % 2 == 0 else 100)
        _assert_height("Door", step % 2 == 0, RISE * (0.9 - 0.1 * step), "closing, %d" % step)
    _teardown()


func test_clip_under_the_door_swaps_too() -> void:
    _setup()
    _set_health(30)
    TestHelper.assert_true(_seen(_factory, "Under") == null, "damaged, but nobody came out yet")
    _set_health(100)
    _start_exit()
    _run(0.25)
    _assert_height("Under", false, 0.5, "with the first unit")
    _set_health(30)
    _assert_height("Under", true, 0.5, "damaged")
    _run(0.25)
    _assert_height("Under", true, 1.0, "goes on")
    _set_health(100)
    _assert_height("Under", false, 1.0, "repaired")
    _run(1.0)
    _end_exit()
    _set_health(30)
    _start_exit()
    _run(0.25)
    _assert_height("Under", true, RISE, "next unit through the open door")
    _teardown()


func test_clip_under_the_door_of_a_factory_that_is_damaged_already() -> void:
    _setup()
    _set_health(30)
    _start_exit()
    _run(0.25)
    _assert_height("Under", true, 0.5, "with the first unit")
    _teardown()


## The models can arrive when the factory has stood and been shot at for a while.
func test_door_that_loads_after_the_damage_is_closed() -> void:
    _setup(
        func(_data: EntityData) -> void:
            BatchLoader._cache.erase(DOOR)
            BatchLoader._in_flight[DOOR] = true
    )
    _set_health(30)
    TestHelper.assert_true(_seen(_factory, "Door") == null, "fixture: the door is not there yet")
    BatchLoader._in_flight.erase(DOOR)
    BatchLoader._cache[DOOR] = _rising_model("Door", SECONDS)
    BatchLoader.model_loaded.emit(DOOR)
    _assert_height("Door", true, 0.0, "loaded")
    _teardown()


func test_damaged_door_with_an_animation_of_another_name() -> void:
    _setup(
        func(_data: EntityData) -> void:
            BatchLoader._cache[DOOR_DAMAGED] = _rising_model("DoorDamaged", SECONDS, ["bent"])
    )
    _start_exit()
    _run(0.25)
    _set_health(30)
    _assert_height("Door", true, 0.5, "damaged")
    _run(0.25)
    _assert_height("Door", true, 1.0, "goes on")
    _teardown()


func test_door_with_a_speed_of_its_own() -> void:
    _setup(func(data: EntityData) -> void: data.art_data.animations[0].speed_scale = 0.5)
    _start_exit()
    _run(0.5)
    _set_health(30)
    _assert_height("Door", true, 0.5, "damaged")
    _run(0.5)
    _assert_height("Door", true, 1.0, "at the same speed")
    _teardown()


# --- Without damaged art -----------------------------------------------------


func test_intact_door_stays_without_a_damaged_model() -> void:
    for path: String in ["", MISSING]:
        _setup(
            func(data: EntityData) -> void:
                for clip in data.art_data.animations:
                    clip.damaged_model_path = path
        )
        _start_exit()
        _run(0.25)
        _set_health(30)
        TestHelper.assert_true(_art(_factory)._is_damaged, "fixture: the factory is damaged")
        for part: String in ["Door", "Under"]:
            _assert_height(part, false, 0.5, "damaged model '%s'" % path)
        _run(0.25)
        _assert_height("Door", false, 1.0, "goes on, damaged model '%s'" % path)
        _teardown()


# --- Together with power and buildup -----------------------------------------


func test_blackout_stops_the_damaged_door() -> void:
    _setup()
    _start_exit()
    _run(0.25)
    for factory: Node3D in [_factory, _intact]:
        _art(factory)._on_power_state_changed(false)
    _run(0.25)
    _assert_height("Door", false, 0.5, "stopped")
    _set_health(30)
    _run(0.25)
    _assert_height("Door", true, 0.5, "damaged in the dark")
    for factory: Node3D in [_factory, _intact]:
        _art(factory)._on_power_state_changed(true)
    _end_exit()
    _run(0.125)
    _assert_height("Door", true, 0.25, "closes with power")
    _teardown()


## A factory works during a blackout as well, only slower, and its door opens for the units.
func test_door_that_opens_during_a_blackout_does_not_stop_at_a_swap() -> void:
    for path: String in [DOOR_DAMAGED, ""]:
        _setup(
            func(data: EntityData) -> void: data.art_data.animations[0].damaged_model_path = path
        )
        var has_damaged := not path.is_empty()
        for factory: Node3D in [_factory, _intact]:
            _art(factory)._on_power_state_changed(false)
        _start_exit()
        _run(0.25)
        _assert_height("Door", false, 0.5, "opens in the dark")
        _set_health(30)
        _run(0.25)
        _assert_height("Door", has_damaged, 1.0, "damaged, model '%s'" % path)
        _set_health(100)
        _run(0.25)
        _assert_height("Door", false, 1.5, "repaired, model '%s'" % path)
        _teardown()


func test_door_that_opens_during_a_blackout_does_not_stop_after_the_buildup() -> void:
    _setup(
        func(data: EntityData) -> void:
            data.art_data.animations.append(_clip(AnimClipData.Role.BUILDUP, BUILDUP))
    )
    _art(_factory)._on_power_state_changed(false)
    _art(_factory).play_buildup()
    TestHelper.assert_true(_art(_factory).is_building_up(), "fixture: the buildup plays")
    _start_exit()
    _run(0.25)
    _art(_factory)._finish_buildup()
    _run(0.25)
    for part: String in ["Door", "Under"]:
        _assert_height(part, false, 1.0, "goes on")
    _teardown()


func test_buildup_hides_the_damaged_door() -> void:
    _setup(
        func(data: EntityData) -> void:
            data.art_data.animations.append(_clip(AnimClipData.Role.BUILDUP, BUILDUP))
    )
    _start_exit()
    _run(0.25)
    for factory: Node3D in [_factory, _intact]:
        _art(factory).play_buildup()
    TestHelper.assert_true(_art(_factory).is_building_up(), "fixture: the buildup plays")
    _set_health(30)
    _end_exit()
    _start_exit()
    for part: String in ["Door", "Under"]:
        TestHelper.assert_true(_seen(_factory, part) == null, "%s hidden" % part)
    for factory: Node3D in [_factory, _intact]:
        _art(factory)._finish_buildup()
    for part: String in ["Door", "Under"]:
        _assert_height(part, true, 0.5, "structure is complete")
    _art(_factory).play_buildup()
    for part: String in ["Door", "Under"]:
        TestHelper.assert_true(_seen(_factory, part) == null, "damaged %s hidden" % part)
    _teardown()


# --- Doors that a structure opens by name ------------------------------------


func test_door_played_by_name_swaps_too() -> void:
    _setup()
    var finished: Array[String] = []
    _art(_factory).clip_finished.connect(
        func(_role: AnimClipData.Role, clip_name: String) -> void: finished.append(clip_name)
    )
    for factory: Node3D in [_factory, _intact]:
        TestHelper.assert_true(
            _art(factory).play_clip(AnimClipData.Role.DOOR, "salvo"), "fixture: the lid opens"
        )
    _run(0.25)
    _set_health(30)
    _assert_height("Door", true, 0.5, "damaged")
    _run(0.5)
    _assert_height("Door", true, 1.5, "goes on")
    TestHelper.assert_eq(finished, [] as Array[String], "not open yet")
    _run(0.5)
    _assert_height("Door", true, RISE, "open")
    TestHelper.assert_eq(finished, ["salvo"] as Array[String], "reported once")
    for factory: Node3D in [_factory, _intact]:
        _art(factory).rest_clip(AnimClipData.Role.DOOR)
    _assert_height("Door", true, 0.0, "at rest")
    _set_health(100)
    _assert_height("Door", false, 0.0, "repaired")
    _teardown()


# --- The clip of a factory at work -------------------------------------------


func _setup_work(
    damaged_model: String = WORK_DAMAGED, more_clips: Array[AnimClipData] = []
) -> void:
    _setup(
        func(data: EntityData) -> void:
            BatchLoader._cache[WORK] = _rising_model("Work", SECONDS)
            BatchLoader._cache[WORK_DAMAGED] = _rising_model("WorkDamaged", SECONDS * 2.5)
            data.art_data.animations = [_clip(AnimClipData.Role.PRODUCTION, WORK, damaged_model)]
            data.art_data.animations.append_array(more_clips)
    )


func _assert_no_work(msg: String) -> void:
    for factory: Node3D in [_factory, _intact]:
        TestHelper.assert_true(_seen(factory, "Work") == null, "%s: nothing to see" % msg)
        for player: AnimationPlayer in _art(factory).find_children(
            "*", "AnimationPlayer", true, false
        ):
            TestHelper.assert_true(not player.is_playing(), "%s: nothing moves" % msg)


func test_work_swaps_at_every_point_of_an_exit() -> void:
    for damaged: bool in [true, false]:
        _setup_work()
        var msg := "damaged" if damaged else "repaired"
        for exit in 2:
            _set_health(100 if damaged else 30)
            _assert_no_work("%s, before exit %d" % [msg, exit])
            _start_exit()
            _run(0.25)
            _assert_height("Work", not damaged, 0.5, msg + ", before")
            _set_health(30 if damaged else 100)
            _assert_height("Work", damaged, 0.5, msg)
            _run(0.25)
            _assert_height("Work", damaged, 1.0, msg + ", goes on")
            # The exit takes longer than the clip, which holds its last frame.
            _run(1.0)
            _assert_height("Work", damaged, RISE, msg + ", at its end")
            _set_health(100 if damaged else 30)
            _assert_height("Work", not damaged, RISE, msg + ", back again at its end")
            _end_exit()
            _assert_no_work("%s, after exit %d" % [msg, exit])
        _teardown()


## Frames of the engine, not moved by hand: play() and seek() differ in the first one.
func test_damaged_clips_are_never_a_frame_ahead() -> void:
    var delta := (Engine.get_main_loop() as SceneTree).root.get_process_delta_time()
    TestHelper.assert_true(delta > 0.0, "fixture: a frame takes time")
    _setup_work(WORK_DAMAGED, [_clip(AnimClipData.Role.DOOR, DOOR, DOOR_DAMAGED)])
    # Slow enough for a few frames of any length.
    for factory: Node3D in [_factory, _intact]:
        for record in _art(factory)._clips:
            record["entry"].speed_scale = 0.05 / delta
            record["player"].speed_scale = 0.05 / delta
    _set_health(30)
    _start_exit()
    for frame in 4:
        for factory: Node3D in [_factory, _intact]:
            for player: AnimationPlayer in _art(factory).find_children(
                "*", "AnimationPlayer", true, false
            ):
                player.notification(Node.NOTIFICATION_INTERNAL_PROCESS)
        for part: String in ["Work", "Door"]:
            var intact_height := _seen(_intact, part).position.y
            _assert_height(part, true, intact_height, "frame %d" % frame)
    TestHelper.assert_true(_seen(_factory, "Work").position.y > 0.2, "fixture: it moved")
    _teardown()


func test_work_without_a_damaged_model_stays() -> void:
    for path: String in ["", MISSING]:
        _setup_work(path)
        _start_exit()
        _run(0.25)
        _set_health(30)
        _assert_height("Work", false, 0.5, "damaged model '%s'" % path)
        _run(0.25)
        _assert_height("Work", false, 1.0, "goes on, damaged model '%s'" % path)
        _end_exit()
        _assert_no_work("damaged model '%s'" % path)
        _teardown()


func test_buildup_hides_the_damaged_work() -> void:
    _setup_work(WORK_DAMAGED, [_clip(AnimClipData.Role.BUILDUP, BUILDUP)])
    _start_exit()
    _run(0.25)
    for factory: Node3D in [_factory, _intact]:
        _art(factory).play_buildup()
    TestHelper.assert_true(_art(_factory).is_building_up(), "fixture: the buildup plays")
    _set_health(30)
    TestHelper.assert_true(_seen(_factory, "Work") == null, "hidden")
    for factory: Node3D in [_factory, _intact]:
        _art(factory)._finish_buildup()
    _assert_height("Work", true, 0.5, "structure is complete")
    _teardown()


func test_blackout_stops_the_damaged_work() -> void:
    _setup_work()
    _start_exit()
    _run(0.25)
    for factory: Node3D in [_factory, _intact]:
        _art(factory)._on_power_state_changed(false)
    _set_health(30)
    _run(0.25)
    _assert_height("Work", true, 0.5, "stopped")
    _end_exit()
    _assert_no_work("in the dark")
    _teardown()


func test_work_starts_anew_after_a_blackout_cut_it_short() -> void:
    _setup_work("")
    _start_exit()
    _run(0.25)
    for is_online: bool in [false, true]:
        for factory: Node3D in [_factory, _intact]:
            _art(factory)._on_power_state_changed(is_online)
        _run(0.25)
        _assert_height("Work", false, 0.5, "stopped, power %s" % is_online)
    _end_exit()
    _assert_no_work("the unit is out")
    _start_exit()
    _run(0.25)
    _assert_height("Work", false, 0.5, "next unit")
    _teardown()


func test_work_that_ends_behind_the_buildup_holds_its_last_frame() -> void:
    _setup_work("", [_clip(AnimClipData.Role.BUILDUP, BUILDUP)])
    _start_exit()
    _run(0.25)
    for factory: Node3D in [_factory, _intact]:
        _art(factory).play_buildup()
    TestHelper.assert_true(_seen(_factory, "Work") == null, "fixture: the buildup hides it")
    _run(SECONDS)
    _assert_height("Work", false, RISE, "structure is complete, the unit still leaves")
    _end_exit()
    _assert_no_work("the unit is out")
    _teardown()
