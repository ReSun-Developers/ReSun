extends Node

# The arm of a damaged service depot (issue #747): the damaged model of a SPECIAL clip takes
# over where the intact one is, and gives way to it again after a repair. Own models: a part
# that moves to another place in each clip. The tests look at the part that can be seen, next
# to a second depot that goes through the same and is never damaged.

const DEPOT := "GDI_SERVICE_DEPOT"
const ARM := "res://__test_damaged_special_arm__.tscn"
const ARM_DAMAGED := "res://__test_damaged_special_arm_damaged__.tscn"
const FAN := "res://__test_damaged_special_fan__.tscn"
const FAN_DAMAGED := "res://__test_damaged_special_fan_damaged__.tscn"
const LIGHT := "res://__test_damaged_special_light__.tscn"
const LIGHT_DAMAGED := "res://__test_damaged_special_light_damaged__.tscn"
const COVER := "res://__test_damaged_special_cover__.tscn"
const MISSING := "res://__test_damaged_special_missing__.tscn"
const PATHS: Array[String] = [ARM, ARM_DAMAGED, FAN, FAN_DAMAGED, LIGHT, LIGHT_DAMAGED, COVER]
const SPECIAL := AnimClipData.Role.SPECIAL
## Where the arm is at the beginning and at the end of each clip. Each takes a second.
const ARM_CLIPS := {"extend": [1.0, 2.0], "work": [2.0, 3.0], "retract": [2.0, 1.0]}
## No clip shows the bind pose.
const BIND_X: float = -9.0

var _depot: Node3D
var _intact: Node3D
var _fog_was: bool
var _shroud_was: bool


## `change` runs before the depots are there.
func _setup(
    damaged_arm: String = ARM_DAMAGED, more_clips: Array[AnimClipData] = [], change := Callable()
) -> void:
    _teardown()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    TerrainSystem.init_grid(64, 64)
    # The animations of the damaged models have another length: only the way counts.
    BatchLoader._cache[ARM] = _model("Arm", ARM_CLIPS, 1.0)
    BatchLoader._cache[ARM_DAMAGED] = _model("ArmDamaged", ARM_CLIPS, 2.5)
    BatchLoader._cache[FAN] = _model("Fan", {"spin": [5.0, 7.0]}, 0.5)
    BatchLoader._cache[FAN_DAMAGED] = _model("FanDamaged", {"spin": [5.0, 7.0]}, 0.75)
    BatchLoader._cache[LIGHT] = _model("Light", {"flash": [0.0, 1.0]}, 1.0)
    BatchLoader._cache[LIGHT_DAMAGED] = _model("LightDamaged", {"flash": [0.0, 1.0]}, 0.5)
    BatchLoader._cache[COVER] = _model("Cover", {"unfold": [0.0, 1.0], "sell": [0.0, 1.0]}, 1.0)
    if change.is_valid():
        change.call()
    var art := ArtData.new()
    art.is_remappable = true
    art.animations = [_clip(SPECIAL, ARM, damaged_arm, "extend")]
    art.animations.append_array(more_clips)
    _depot = _spawn(Vector2i(20, 20), art)
    _intact = _spawn(Vector2i(40, 40), art)
    _set_power(true)


func _teardown() -> void:
    if _depot == null:
        return
    for depot: Node3D in [_depot, _intact]:
        BuildingManager.unregister_building_entity(depot)
        depot.free()
    _depot = null
    _intact = null
    for path in PATHS:
        BatchLoader._cache.erase(path)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was


## A model whose `part` moves along x in every clip, from the first to the second value.
func _model(part: String, clips: Dictionary, length: float) -> PackedScene:
    var root := Node3D.new()
    var mesh := MeshInstance3D.new()
    mesh.name = part
    mesh.mesh = BoxMesh.new()
    (mesh.mesh as BoxMesh).material = TeamColor.placeholder_material()
    mesh.position.x = BIND_X
    root.add_child(mesh)
    mesh.owner = root
    var library := AnimationLibrary.new()
    for clip_name: String in clips:
        var clip := Animation.new()
        clip.length = length
        var track := clip.add_track(Animation.TYPE_POSITION_3D)
        clip.track_set_path(track, NodePath(part))
        clip.position_track_insert_key(track, 0.0, Vector3(clips[clip_name][0], 0.0, 0.0))
        clip.position_track_insert_key(track, length, Vector3(clips[clip_name][1], 0.0, 0.0))
        library.add_animation(clip_name, clip)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _clip(
    role: AnimClipData.Role, model: String, damaged: String, clip_name: String
) -> AnimClipData:
    var clip := AnimClipData.new()
    clip.role = role
    clip.model_path = model
    clip.damaged_model_path = damaged
    clip.clip_name = clip_name
    return clip


func _spawn(cell: Vector2i, art: ArtData) -> Node3D:
    return (
        EntityFactory
        . spawn(
            DEPOT,
            {
                "world_pos": CellUtil.cell_to_world(cell),
                "player_id": 0,
                "parent": (Engine.get_main_loop() as SceneTree).root,
                "overrides": {"art_data": art},
            }
        )
    )


func _art(depot: Node3D) -> ArtComponent:
    return depot.get_node("ArtComponent") as ArtComponent


func _set_damaged(damaged: bool) -> void:
    var health := _depot.get_node("HealthComponent") as HealthComponent
    @warning_ignore("integer_division")
    var half := health.max_health / 2
    health.current_health = half if damaged else half + 1


func _set_power(online: bool) -> void:
    for depot: Node3D in [_depot, _intact]:
        var power := depot.get_node("PowerComponent") as PowerComponent
        power.set_online(online)
        TestHelper.assert_eq(power.is_online, online, "fixture: power of the depot")


## Both depots begin or end the repair of a unit.
func _set_working(working: bool) -> void:
    for depot: Node3D in [_depot, _intact]:
        (depot.get_node("DockRepairComponent") as DockRepairComponent).is_repairing = working


func _players(depot: Node3D) -> Array[Node]:
    return _art(depot).find_children("*", "AnimationPlayer", true, false)


## The suite runs in one frame, so the clips are moved by hand.
func _run(seconds: float) -> void:
    for depot: Node3D in [_depot, _intact]:
        for player: AnimationPlayer in _players(depot):
            # advance() also moves a player at rest, which the engine does not.
            if player.is_playing():
                player.advance(seconds)


## The part `part` that can be seen, intact or damaged, or null.
func _seen(depot: Node3D, part: String) -> MeshInstance3D:
    var seen: Array[MeshInstance3D] = []
    for mesh: MeshInstance3D in _art(depot).find_children(
        part + "*", "MeshInstance3D", true, false
    ):
        if mesh.is_visible_in_tree():
            seen.append(mesh)
    TestHelper.assert_true(seen.size() <= 1, "never both models of %s" % part)
    return seen[0] if not seen.is_empty() else null


func _assert_at(part: String, damaged: bool, x: float, msg: String) -> void:
    var mesh := _seen(_depot, part)
    TestHelper.assert_true(mesh != null, "%s: %s can be seen" % [msg, part])
    if mesh == null:
        return
    TestHelper.assert_eq(
        String(mesh.name), part + ("Damaged" if damaged else ""), "%s: model of %s" % [msg, part]
    )
    TestHelper.assert_true(
        absf(mesh.position.x - x) < 0.001,
        "%s: %s at %s, expected %s" % [msg, part, mesh.position.x, x]
    )
    var twin := _seen(_intact, part)
    TestHelper.assert_eq(String(twin.name), part, "fixture: the other depot is intact")
    TestHelper.assert_true(
        absf(mesh.position.x - twin.position.x) < 0.001, "%s: %s as without damage" % [msg, part]
    )


# --- Damage and repair at every point of the work ----------------------------


func test_arm_at_rest_swaps_at_half_health() -> void:
    _setup()
    _assert_at("Arm", false, 1.0, "just above half health")
    _set_damaged(true)
    _assert_at("Arm", true, 1.0, "at half health")
    _run(0.5)
    _assert_at("Arm", true, 1.0, "nothing to do")
    for player: AnimationPlayer in _players(_depot):
        TestHelper.assert_true(not player.is_playing(), "an arm at rest costs no time")
    _set_damaged(false)
    _assert_at("Arm", false, 1.0, "repaired")
    _teardown()


func test_swap_keeps_the_arm_where_it_is() -> void:
    var begin := _set_working.bind(true)
    var end := _set_working.bind(false)
    # Name of the moment, what happens until then, place there and a quarter second on.
    var moments: Array[Array] = [
        ["extending", [begin, _run.bind(0.25)], 1.25, 1.5],
        ["extended", [begin, _run.bind(1.0)], 2.0, 2.25],
        ["working", [begin, _run.bind(1.0), _run.bind(0.25)], 2.25, 2.5],
        ["next round", [begin, _run.bind(1.0), _run.bind(0.75), _run.bind(0.5)], 2.25, 2.5],
        ["retracting", [begin, _run.bind(1.0), _run.bind(0.5), end, _run.bind(0.25)], 1.75, 1.5],
        [
            "end of the work while it extends",
            [begin, _run.bind(0.5), end, _run.bind(0.5), _run.bind(0.25)],
            1.75,
            1.5
        ],
        [
            "at rest again",
            [begin, _run.bind(1.0), _run.bind(0.5), end, _run.bind(1.0), _run.bind(0.25)],
            1.0,
            1.0
        ],
    ]
    for damaged: bool in [true, false]:
        for moment in moments:
            _setup()
            _set_damaged(not damaged)
            for step: Callable in moment[1]:
                step.call()
            var msg: String = "%s, %s" % [moment[0], "damaged" if damaged else "repaired"]
            _assert_at("Arm", not damaged, moment[2], msg + ", before")
            _set_damaged(damaged)
            _assert_at("Arm", damaged, moment[2], msg)
            _run(0.25)
            _assert_at("Arm", damaged, moment[3], msg + ", goes on")
            _teardown()


## Frames of the engine, not moved by hand. The next clip starts in the frame in which the
## last one ends, where the damaged model must not get a frame more than the intact one.
func test_damaged_arm_is_never_a_frame_ahead() -> void:
    var delta := (Engine.get_main_loop() as SceneTree).root.get_process_delta_time()
    TestHelper.assert_true(delta > 0.0, "fixture: a frame takes time")
    _setup()
    # About ten frames for each clip, whatever a frame takes. Never a whole number: where a
    # frame ends together with a round of "work", rounding decides whether a model shows the
    # end of that round or the beginning of the next one, which are the same moment.
    for depot: Node3D in [_depot, _intact]:
        for record in _art(depot)._clips:
            record["player"].speed_scale = 1.0 / (10.3 * delta)
    _set_damaged(true)
    _set_working(true)
    var reached: Array[float] = []
    for frame in 50:
        if frame == 27:
            _set_working(false)
        for depot: Node3D in [_depot, _intact]:
            # As the engine does it: only those that were at work when the frame began.
            var at_work := _players(depot).filter(
                func(player: Node) -> bool: return player.is_processing_internal()
            )
            for player: AnimationPlayer in at_work:
                if player.is_processing_internal():
                    player.notification(Node.NOTIFICATION_INTERNAL_PROCESS)
        var x := _seen(_intact, "Arm").position.x
        reached.append(x)
        _assert_at("Arm", true, x, "frame %d" % frame)
    TestHelper.assert_true(reached.max() > 2.5, "fixture: it worked")
    TestHelper.assert_eq(reached[-1], 1.0, "fixture: it is folded in again")
    _teardown()


func test_arm_reports_the_end_of_a_clip_once() -> void:
    _setup()
    var finished: Array[String] = []
    _art(_depot).clip_finished.connect(
        func(_role: AnimClipData.Role, clip_name: String) -> void: finished.append(clip_name)
    )
    _set_working(true)
    _run(0.5)
    _set_damaged(true)
    _run(0.75)
    TestHelper.assert_eq(finished, ["extend"] as Array[String], "extended")
    _set_working(false)
    _run(0.5)
    _set_damaged(false)
    _run(0.75)
    TestHelper.assert_eq(finished, ["extend", "retract"] as Array[String], "folded in")
    _teardown()


# --- Power, buildup, sale and owner ------------------------------------------


func test_blackout_stops_the_damaged_arm() -> void:
    # What happens before the blackout, place there and a quarter second after it.
    var moments: Array[Array] = [
        [[_run.bind(0.25)], 1.25, 1.5],
        [[_run.bind(1.0), _run.bind(0.25)], 2.25, 2.5],
        [[_run.bind(1.0), _set_working.bind(false), _run.bind(0.25)], 1.75, 1.5],
    ]
    for moment in moments:
        _setup()
        _set_working(true)
        for step: Callable in moment[0]:
            step.call()
        _set_power(false)
        _run(0.25)
        _assert_at("Arm", false, moment[1], "stopped")
        _set_damaged(true)
        _run(0.25)
        _assert_at("Arm", true, moment[1], "damaged in the dark")
        _set_power(true)
        _assert_at("Arm", true, moment[1], "power is back")
        _run(0.25)
        _assert_at("Arm", true, moment[2], "goes on")
        _set_damaged(false)
        _assert_at("Arm", false, moment[2], "repaired")
        _teardown()


func test_clip_that_starts_in_a_blackout_waits_on_its_first_frame() -> void:
    for damaged_model: String in [LIGHT_DAMAGED, ""]:
        var light := _clip(AnimClipData.Role.PRODUCTION, LIGHT, damaged_model, "flash")
        _setup(ARM_DAMAGED, [light])
        _set_power(false)
        _set_working(true)
        _run(0.25)
        _assert_at("Light", false, 0.0, "light, model '%s'" % damaged_model)
        _assert_at("Arm", false, 1.0, "arm")
        _set_damaged(true)
        _assert_at("Light", not damaged_model.is_empty(), 0.0, "damaged light")
        _assert_at("Arm", true, 1.0, "damaged arm")
        _set_power(true)
        _run(0.25)
        _assert_at("Light", not damaged_model.is_empty(), 0.25, "the light goes on")
        _assert_at("Arm", true, 1.25, "the arm goes on")
        _teardown()


func test_work_that_ends_in_a_blackout() -> void:
    for damaged: bool in [true, false]:
        _setup()
        _set_damaged(damaged)
        _set_working(true)
        _run(1.0)
        _run(0.75)
        _assert_at("Arm", damaged, 2.75, "it works")
        _set_power(false)
        _set_working(false)
        _assert_at("Arm", damaged, 2.0, "ready to fold in")
        _set_damaged(not damaged)
        _assert_at("Arm", not damaged, 2.0, "at the same place after the swap")
        _set_power(true)
        _run(0.25)
        _assert_at("Arm", not damaged, 1.75, "folds in")
        _teardown()


func test_buildup_hides_the_damaged_arm() -> void:
    _setup(ARM_DAMAGED, [_clip(AnimClipData.Role.BUILDUP, COVER, "", "unfold")])
    for depot: Node3D in [_depot, _intact]:
        _art(depot).play_buildup()
    _set_working(true)
    _run(0.25)
    TestHelper.assert_true(_art(_depot).is_building_up(), "fixture: the buildup plays")
    TestHelper.assert_true(_seen(_depot, "Arm") == null, "the intact arm is hidden")
    _set_damaged(true)
    TestHelper.assert_true(_seen(_depot, "Arm") == null, "the damaged one as well")
    _run(0.25)
    for depot: Node3D in [_depot, _intact]:
        _art(depot)._finish_buildup()
    _assert_at("Arm", true, 1.5, "structure is complete")
    _run(0.25)
    _assert_at("Arm", true, 1.75, "goes on")
    _teardown()


func test_sale_hides_the_damaged_arm() -> void:
    for role: AnimClipData.Role in [AnimClipData.Role.SELL, AnimClipData.Role.BUILDUP]:
        var is_sell := role == AnimClipData.Role.SELL
        _setup(ARM_DAMAGED, [_clip(role, COVER, "", "sell" if is_sell else "unfold")])
        _set_working(true)
        _run(0.25)
        _set_damaged(true)
        _assert_at("Arm", true, 1.25, "before the sale")
        StructureTransitionComponent.fold_up(_depot, func() -> void: pass, true)
        TestHelper.assert_true(_seen(_depot, "Cover") != null, "fixture: the sale is shown")
        TestHelper.assert_true(_seen(_depot, "Arm") == null, "the damaged arm is hidden")
        _set_working(false)
        _set_damaged(false)
        _set_damaged(true)
        TestHelper.assert_true(_seen(_depot, "Arm") == null, "whatever happens")
        _teardown()


func test_new_owner_gets_the_damaged_arm_as_it_is() -> void:
    _setup()
    TestHelper.assert_true(
        TeamColor.for_player(0) != TeamColor.for_player(1), "fixture: two colours"
    )
    _set_working(true)
    _run(0.25)
    _set_damaged(true)
    for owner_id: int in [0, 1]:
        for depot: Node3D in [_depot, _intact]:
            (depot.get_node("StatsComponent") as StatsComponent).player_id = owner_id
        _set_power(true)
        _assert_at("Arm", true, 1.25, "owner %d" % owner_id)
        TestHelper.assert_eq(
            _seen(_depot, "Arm").get_instance_shader_parameter("team_color"),
            TeamColor.for_player(owner_id),
            "colour of owner %d" % owner_id
        )
    _run(0.25)
    _assert_at("Arm", true, 1.5, "goes on")
    _teardown()


# --- Models ------------------------------------------------------------------


func test_two_special_clips_do_not_disturb_each_other() -> void:
    _setup(ARM_DAMAGED, [_clip(SPECIAL, FAN, FAN_DAMAGED, "spin")])
    _assert_at("Fan", false, 5.0, "at rest")
    _set_working(true)
    _run(0.25)
    _set_damaged(true)
    _assert_at("Arm", true, 1.25, "the arm extends")
    _assert_at("Fan", true, 5.0, "the fan rests")
    for depot: Node3D in [_depot, _intact]:
        TestHelper.assert_true(_art(depot).play_clip(SPECIAL, "spin", true), "fixture: it spins")
    _run(0.125)
    _assert_at("Arm", true, 1.375, "goes on")
    _assert_at("Fan", true, 5.5, "spins")
    _set_damaged(false)
    _run(0.5)
    _assert_at("Arm", false, 1.875, "repaired")
    _assert_at("Fan", false, 5.5, "repaired, one round later")
    _teardown()


func test_arm_without_a_damaged_model_stays() -> void:
    for path: String in ["", MISSING]:
        _setup(path)
        _set_damaged(true)
        TestHelper.assert_true(_art(_depot)._is_damaged, "fixture: the depot is damaged")
        _assert_at("Arm", false, 1.0, "at rest, model '%s'" % path)
        _set_working(true)
        _run(0.25)
        _assert_at("Arm", false, 1.25, "extends, model '%s'" % path)
        _run(0.75)
        _run(0.25)
        _assert_at("Arm", false, 2.25, "works, model '%s'" % path)
        _teardown()


## An animation that only the intact model has: the damaged one holds its pose and does not
## go on with the one before.
func test_damaged_arm_without_one_of_the_animations() -> void:
    _setup(
        ARM_DAMAGED,
        [],
        func() -> void:
            var clips := ARM_CLIPS.duplicate()
            clips.erase("retract")
            BatchLoader._cache[ARM_DAMAGED] = _model("ArmDamaged", clips, 2.5)
    )
    _set_damaged(true)
    _set_working(true)
    _run(1.0)
    _run(0.25)
    _assert_at("Arm", true, 2.25, "it works")
    _set_working(false)
    for step in 3:
        TestHelper.assert_eq(_seen(_depot, "Arm").position.x, 2.25, "it holds, step %d" % step)
        _run(0.25)
    _run(0.25)
    _assert_at("Arm", true, 1.0, "at rest again")
    _teardown()


## The same for the animation of the rest pose. The first one that the damaged model has
## instead is "retract", which would fold the arm in while the depot extends it.
func test_damaged_arm_without_the_animation_of_the_rest_pose() -> void:
    _setup(
        ARM_DAMAGED,
        [],
        func() -> void:
            var clips := ARM_CLIPS.duplicate()
            clips.erase("extend")
            BatchLoader._cache[ARM_DAMAGED] = _model("ArmDamaged", clips, 2.5)
    )
    _set_damaged(true)
    TestHelper.assert_eq(_seen(_depot, "Arm").position.x, BIND_X, "at rest as it is modelled")
    _set_working(true)
    for step in 3:
        _run(0.25)
        TestHelper.assert_eq(_seen(_depot, "Arm").position.x, BIND_X, "it holds, step %d" % step)
    _run(0.25)
    _run(0.25)
    _assert_at("Arm", true, 2.25, "it works")
    _set_working(false)
    _run(0.25)
    _assert_at("Arm", true, 1.75, "it folds in")
    _teardown()


## The models can arrive when the depot has stood and been shot at for a while.
func test_arm_that_loads_after_the_damage() -> void:
    _setup(
        ARM_DAMAGED,
        [],
        func() -> void:
            BatchLoader._cache.erase(ARM_DAMAGED)
            BatchLoader._in_flight[ARM_DAMAGED] = true
    )
    _set_damaged(true)
    var early := _seen(_depot, "Arm")
    BatchLoader._in_flight.erase(ARM_DAMAGED)
    BatchLoader._cache[ARM_DAMAGED] = _model("ArmDamaged", ARM_CLIPS, 2.5)
    BatchLoader.model_loaded.emit(ARM_DAMAGED)
    TestHelper.assert_true(early == null, "nothing to see before both models are there")
    _assert_at("Arm", true, 1.0, "loaded")
    _set_working(true)
    _run(0.25)
    _assert_at("Arm", true, 1.25, "extends")
    _teardown()
