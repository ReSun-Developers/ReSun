extends Node

# A unit that leaves a factory is cut off where the hall and its door would hide it, and
# drawn like every other unit once it is out. Own models: a factory with a leaning door
# and a tall unit with a gun socket. The headless renderer keeps no MultiMesh contents,
# so the tests ask which points of the world the cut hides.

const FACTORY := "TEST_EXIT_FACTORY"
const UNIT := "TEST_EXIT_UNIT"
const OTHER_UNIT := "TEST_EXIT_OTHER_UNIT"
const DOOR_PATH := "res://__test_exit_door__.tscn"
const UNIT_PATH := "res://__test_exit_unit__.tscn"
const GUN_PATH := "res://__test_exit_gun__.tscn"
const UNDER_DOOR_PATH := "res://__test_exit_under_door__.tscn"
const DAMAGED_DOOR_PATH := "res://__test_exit_damaged_door__.tscn"
const PATHS: Array[String] = [DOOR_PATH, UNIT_PATH, GUN_PATH, UNDER_DOOR_PATH, DAMAGED_DOOR_PATH]
const CELL := Vector2i(50, 50)
## The door closes the hall from (-1, 1.5) at the ceiling to (0, 0) on the ground, and
## the unit stands with its middle right under the ceiling's edge.
const EDGE := Vector2(-1.0, 1.5)
const DOOR_SECONDS: float = 1.0

var _renderer: UnitMeshRenderer
var _nodes: Array[Node] = []
var _factory: Node3D
var _unit: Node3D
var _fog_was: bool
var _shroud_was: bool


func _root() -> Node:
    return (Engine.get_main_loop() as SceneTree).root


func _setup(change_factory := Callable()) -> void:
    _teardown()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    _renderer = UnitMeshRenderer
    _renderer.clear_all()
    TerrainSystem.init_grid(64, 64)
    BatchLoader._cache[DOOR_PATH] = _box_scene(Vector3(-0.5, 0.75, 0), Vector3(1, 1.5, 2), "open")
    _add_model(UNIT_PATH, _box_scene(Vector3(0, 1.0, 0), Vector3(1, 2, 2)))
    _add_model(GUN_PATH, _box_scene(Vector3(0, 0, -1), Vector3(0.2, 0.2, 2)))
    var factory := _factory_data()
    if change_factory.is_valid():
        change_factory.call(factory)
    EntityFactory._entity_cache[FACTORY] = factory
    EntityFactory._entity_cache[UNIT] = _unit_data(UNIT, UNIT_PATH)
    EntityFactory._entity_cache[OTHER_UNIT] = _unit_data(OTHER_UNIT, UNIT_PATH)
    _factory = _spawn(FACTORY, CellUtil.cell_to_world(CELL) + Vector3(1, 0, 0))


func _teardown() -> void:
    for node in _nodes:
        if is_instance_valid(node):
            node.free()
    _nodes.clear()
    for id: String in [FACTORY, UNIT, OTHER_UNIT]:
        EntityFactory._entity_cache.erase(id)
    for path in PATHS:
        BatchLoader._cache.erase(path)
        ModelBaker._bake_cache.erase(path)
    if _renderer:
        _renderer.clear_all()
        var rules := GlobalRules.get_current()
        rules.fog_of_war = _fog_was
        rules.shroud_enabled = _shroud_was
        _renderer = null


func _add_model(path: String, scene: PackedScene) -> void:
    BatchLoader._cache[path] = scene
    # The path names no file, so the baked mesh is put in the cache as well.
    var model := scene.instantiate() as Node3D
    ModelBaker._bake_cache[path] = ModelBaker.bake_merged_mesh(model, false)
    model.free()


func _box_scene(center: Vector3, size: Vector3, animation: String = "") -> PackedScene:
    var root := Node3D.new()
    var box := MeshInstance3D.new()
    var mesh := BoxMesh.new()
    mesh.size = size
    box.mesh = mesh
    box.position = center
    root.add_child(box)
    box.owner = root
    if not animation.is_empty():
        var player := AnimationPlayer.new()
        var library := AnimationLibrary.new()
        var clip := Animation.new()
        clip.length = DOOR_SECONDS
        library.add_animation(animation, clip)
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


## 4x3 cells, the last column is the bib. Units leave along +X.
func _factory_data() -> EntityData:
    var data := EntityData.new()
    data.id = FACTORY
    data.entity_type = EntityData.EntityType.BUILDING
    data.foundation = Vector2i(4, 3)
    data.bib_cells = [Vector2i(3, 0), Vector2i(3, 1), Vector2i(3, 2)]
    data.height = 2.5
    data.strength = 100
    data.factory = "VehicleType"
    data.buildable_queue = "BuildingType"
    data.spawn_offset = Vector3(-1, 0, 0)
    data.exit_offset = Vector3(5, 0, 0)
    data.exit_facing = 270
    data.exit_delay = 1.5
    data.art_data = ArtData.new()
    data.art_data.id = FACTORY
    data.art_data.placeholder_size = Vector3(8, 2.5, 6)
    var door := AnimClipData.new()
    door.role = AnimClipData.Role.DOOR
    door.model_path = DOOR_PATH
    data.art_data.animations = [door]
    return data


func _unit_data(id: String, model_path: String) -> EntityData:
    var data := EntityData.new()
    data.id = id
    data.entity_type = EntityData.EntityType.VEHICLE
    data.strength = 100
    data.art_data = ArtData.new()
    data.art_data.id = id
    data.art_data.model_path = model_path
    data.art_data.placeholder_size = Vector3(1, 2, 2)
    var gun := SocketData.new()
    gun.id = "gun"
    gun.model_path = GUN_PATH
    gun.placeholder_size = Vector3(0.2, 0.2, 2)
    data.art_data.sockets = [gun]
    return data


func _spawn(id: String, at: Vector3, player_id: int = 0) -> Node3D:
    var entity := EntityFactory.spawn(
        id, {"world_pos": at, "player_id": player_id, "parent": _root()}
    )
    _nodes.append(entity)
    return entity


## Spawns a unit and hands it to the factory, as FactoryComponent does. The suite runs in
## one frame, so what the game defers to its end is called here.
func _produce(player_id: int = 0) -> void:
    _unit = _spawn(UNIT, _factory.global_position, player_id)
    (_factory.get_node("ExitComponent") as ExitComponent).on_unit_produced(_unit)
    _end_of_frame(_unit)


func _end_of_frame(unit: Node3D) -> void:
    var art := unit.get_node("ArtComponent") as ArtComponent
    art._register_with_renderer(art.get_model_root())
    if _clip(unit):
        _clip(unit)._apply()


func _step(seconds: float) -> void:
    _renderer._physics_process(0.0)
    if _clip(_unit):
        _clip(_unit)._process(seconds)


func _clip(unit: Node3D) -> ExitClip:
    var clip := unit.get_node_or_null("ExitClip") as ExitClip
    return null if clip == null or clip.is_queued_for_deletion() else clip


## Moves the unit to a distance from the factory's origin, on its way out.
func _place(unit: Node3D, x: float, z: float = 0.0) -> void:
    unit.global_position = _factory.to_global(Vector3(x, 0, z))
    _step(0.0)


## The nodes that draw the unit: one for its body and one per socket.
func _drawn_by(unit: Node3D) -> Array[GeometryInstance3D]:
    var result: Array[GeometryInstance3D] = []
    var entry: Dictionary = _renderer._registry[unit]
    for part: Dictionary in [entry] + entry["sockets"]:
        if part["slot"] >= 0:
            var key: String = part.get("model_path", part.get("key", ""))
            result.append(_renderer._buckets[part["region"]][key]["mmi"])
    return result


func _shader_of(node: GeometryInstance3D) -> Shader:
    var material := node.material_override as ShaderMaterial
    if material == null:
        var mesh: Mesh = (node as MultiMeshInstance3D).multimesh.mesh
        material = mesh.surface_get_material(0) as ShaderMaterial
    return material.shader if material else null


func _can_be_cut(node: GeometryInstance3D) -> bool:
    return _shader_of(node) in ExitClipMesh._SHADERS.values()


## Whether the cut hides a point of the factory's space, as ExitClip.gdshaderinc does.
func _hides(node: GeometryInstance3D, point: Vector3) -> bool:
    var at := _factory.to_global(point)
    var edge: Vector3 = node.get_instance_shader_parameter("exit_edge")
    var heights: Vector3 = node.get_instance_shader_parameter("exit_heights")
    var outside := at.x * edge.x + at.z * edge.y - edge.z
    if outside < 0.0:
        return at.y > heights.x
    return at.y - outside * heights.z > heights.y


func _assert_hidden(point: Vector3, expected: bool, msg: String) -> void:
    var drawn := _drawn_by(_unit)
    TestHelper.assert_eq(drawn.size(), 2, "%s: body and gun are drawn" % msg)
    for node in drawn:
        TestHelper.assert_true(_can_be_cut(node), "%s: %s can be cut" % [msg, node])
        if _can_be_cut(node):
            TestHelper.assert_eq(_hides(node, point), expected, "%s at %s" % [msg, point])


func _assert_whole(unit: Node3D, msg: String) -> void:
    var drawn := _drawn_by(unit)
    TestHelper.assert_eq(drawn.size(), 2, "%s: body and gun are drawn" % msg)
    for node in drawn:
        TestHelper.assert_true(not _can_be_cut(node), "%s: drawn with the plain material" % msg)


# --- What can be seen --------------------------------------------------------


func test_closed_door_hides_all_in_front_and_above() -> void:
    _setup()
    _produce()
    _assert_hidden(Vector3(-0.7, 1.9, 0), true, "head before the ceiling's edge")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "head above the roof")
    _assert_hidden(Vector3(0.5, 1.0, 0), true, "gun through the door")
    _assert_hidden(Vector3(-0.9, 0.1, 0), true, "feet behind the door")
    _assert_hidden(Vector3(-1.3, 1.0, 0), false, "body in the hall, which the model covers")
    _teardown()


func test_door_uncovers_the_unit_from_below() -> void:
    _setup()
    _produce()
    _step(DOOR_SECONDS * 0.5)
    _assert_hidden(Vector3(-0.7, 0.1, 0), false, "half open: feet")
    _assert_hidden(Vector3(-0.7, 1.3, 0), true, "half open: below the ceiling")
    _step(DOOR_SECONDS * 0.6)
    _assert_hidden(Vector3(-0.7, 1.45, 0), false, "open: below the ceiling")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "open: above the roof")
    _teardown()


func test_unit_shows_what_has_passed_the_edge() -> void:
    _setup()
    _produce()
    _step(DOOR_SECONDS * 3.0)
    _place(_unit, 0.0)
    _assert_hidden(Vector3(-0.5, 1.9, 0), false, "shoulders outside")
    _assert_hidden(Vector3(-1.5, 1.9, 0), true, "back under the roof")
    _teardown()


func test_unit_is_whole_when_it_is_out() -> void:
    _setup()
    _produce()
    _step(DOOR_SECONDS * 3.0)
    _place(_unit, 1.0)
    TestHelper.assert_true(_clip(_unit) != null, "still cut on the threshold")
    _place(_unit, 5.0)
    TestHelper.assert_true(_clip(_unit) == null, "no cut at the exit cell")
    _assert_whole(_unit, "outside")
    _teardown()


func test_unit_that_leaves_through_the_side_is_whole() -> void:
    _setup()
    _produce()
    _place(_unit, -2.0, 2.5)
    TestHelper.assert_true(_clip(_unit) != null, "still inside")
    _place(_unit, -2.0, 4.0)
    TestHelper.assert_true(_clip(_unit) == null, "outside beside the factory")
    _assert_whole(_unit, "beside the factory")
    _teardown()


func test_unit_that_turns_aside_before_the_factory_is_whole() -> void:
    _setup()
    _produce()
    _step(DOOR_SECONDS * 3.0)
    _place(_unit, 1.0)
    TestHelper.assert_true(_clip(_unit) != null, "still cut on the threshold")
    _place(_unit, 1.0, 4.0)
    TestHelper.assert_true(_clip(_unit) == null, "no cut beside the bib, for as long as it stays")
    _assert_whole(_unit, "beside the bib")
    _teardown()


func test_turned_factory_and_raised_ground() -> void:
    _setup()
    _factory.rotation.y = PI / 2.0
    _factory.position.y = 3.0
    _produce()
    _assert_hidden(Vector3(-1.3, 1.0, 0), false, "body in the hall")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "head above the roof")
    _assert_hidden(Vector3(0.5, 0.5, 0), true, "gun through the door")
    _teardown()


# --- Where the ceiling ends --------------------------------------------------


func test_edge_from_the_art_wins_over_the_door() -> void:
    _setup(func(data: EntityData) -> void: data.art_data.exit_edge = Vector2(1.0, 0.8))
    _produce()
    _assert_hidden(Vector3(0.5, 0.7, 0), false, "under the authored ceiling")
    _assert_hidden(Vector3(0.5, 0.9, 0), true, "above the authored ceiling")
    _teardown()


func test_next_unit_measures_the_closed_door() -> void:
    _setup()
    _produce()
    _unit.free()
    var art := _factory.get_node("ArtComponent") as ArtComponent
    var door := art._first_role(AnimClipData.Role.DOOR)["node"] as Node3D
    (door.get_child(0) as Node3D).position.y += 1.0
    _produce()
    _assert_hidden(Vector3(-1.3, 1.4, 0), false, "under the ceiling")
    _assert_hidden(Vector3(-1.3, 1.6, 0), true, "above the ceiling, door half open")
    _teardown()


## A door that is still closing opens again from where it is.
func test_next_unit_shows_through_a_door_that_is_still_open() -> void:
    _setup()
    _produce()
    _unit.free()
    var art := _factory.get_node("ArtComponent") as ArtComponent
    var player := art._first_role(AnimClipData.Role.DOOR)["player"] as AnimationPlayer
    player.play_backwards("open")
    player.seek(DOOR_SECONDS * 0.9, true)
    _produce()
    art._set_door_open(true)
    TestHelper.assert_eq(
        player.current_animation_position, DOOR_SECONDS * 0.9, "fixture: the door goes on"
    )
    _assert_hidden(Vector3(-0.7, 1.0, 0), false, "nearly open: below the ceiling")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "above the roof")
    _step(DOOR_SECONDS * 0.05)
    TestHelper.assert_true(ExitClip.is_hiding(_unit), "bracket waits for the rest of the way")
    _teardown()


# --- One unit after the other ------------------------------------------------


func _add_under_door(data: EntityData) -> void:
    BatchLoader._cache[UNDER_DOOR_PATH] = _box_scene(Vector3.ZERO, Vector3.ONE, "light")
    var under := AnimClipData.new()
    under.role = AnimClipData.Role.UNDER_DOOR
    under.model_path = UNDER_DOOR_PATH
    data.art_data.animations.append(under)


## Produces a unit the way ProductionManager does, with all signals of the exit.
func _produce_from_queue() -> void:
    var exit := _factory.get_node("ExitComponent") as ExitComponent
    var spawned: Array[Node3D] = []
    exit.unit_spawned.connect(func(unit: Node3D) -> void: spawned.append(unit), CONNECT_ONE_SHOT)
    (_factory.get_node("FactoryComponent") as FactoryComponent).on_unit_produced(
        EntityFactory.get_entity_data(UNIT), 0
    )
    TestHelper.assert_eq(spawned.size(), 1, "fixture: the factory gave out a unit")
    _unit = spawned[0]
    _nodes.append(_unit)
    _end_of_frame(_unit)


func _complete_exit() -> void:
    var done: Array[bool] = []
    var exit := _factory.get_node("ExitComponent") as ExitComponent
    exit.exit_completed.connect(func() -> void: done.append(true), CONNECT_ONE_SHOT)
    exit._finish_exit(_unit)
    TestHelper.assert_eq(done.size(), 1, "fixture: the exit is complete")


func _player(role: AnimClipData.Role) -> AnimationPlayer:
    var art := _factory.get_node("ArtComponent") as ArtComponent
    return art._first_role(role)["player"] as AnimationPlayer


## Lets the clips of the factory run on.
func _run_clips(seconds: float) -> void:
    for role: AnimClipData.Role in [AnimClipData.Role.DOOR, AnimClipData.Role.UNDER_DOOR]:
        if not (_factory.get_node("ArtComponent") as ArtComponent)._first_role(role).is_empty():
            _player(role).advance(seconds)


func _assert_clips_at(seconds: float, msg: String) -> void:
    for role: AnimClipData.Role in [AnimClipData.Role.DOOR, AnimClipData.Role.UNDER_DOOR]:
        TestHelper.assert_true(
            is_equal_approx(_player(role).current_animation_position, seconds),
            (
                "%s: %s at %s, expected %s"
                % [
                    msg,
                    AnimClipData.Role.find_key(role),
                    _player(role).current_animation_position,
                    seconds
                ]
            )
        )


func test_door_stays_open_when_the_next_unit_follows_at_once() -> void:
    _setup(_add_under_door)
    _produce_from_queue()
    _assert_clips_at(0.0, "first unit, door closed")
    _run_clips(DOOR_SECONDS * 0.5)
    _assert_clips_at(DOOR_SECONDS * 0.5, "first unit, door half open")
    _run_clips(DOOR_SECONDS)
    _assert_clips_at(DOOR_SECONDS, "first unit, door open")
    for follower in 2:
        _complete_exit()
        _produce_from_queue()
        _assert_clips_at(DOOR_SECONDS, "next unit in the same frame")
        _assert_hidden(Vector3(-0.7, 1.45, 0), false, "in the open doorway")
        _assert_hidden(Vector3(-1.3, 1.9, 0), true, "above the roof")
        for tick in 4:
            _run_clips(DOOR_SECONDS * 0.3)
            _assert_clips_at(DOOR_SECONDS, "next unit, tick %d" % tick)
    _complete_exit()
    _run_clips(DOOR_SECONDS * 0.5)
    TestHelper.assert_eq(
        _player(AnimClipData.Role.DOOR).current_animation_position,
        DOOR_SECONDS * 0.5,
        "closes behind the last unit"
    )
    _run_clips(DOOR_SECONDS)
    _produce_from_queue()
    _assert_clips_at(0.0, "a later unit finds the door closed")
    _assert_hidden(Vector3(-0.7, 1.0, 0), true, "behind the closed door")
    _run_clips(DOOR_SECONDS * 0.5)
    _assert_clips_at(DOOR_SECONDS * 0.5, "and the door opens for it")
    _teardown()


func test_door_that_is_partly_closed_reopens_from_there() -> void:
    _setup(_add_under_door)
    _produce_from_queue()
    _run_clips(DOOR_SECONDS * 1.1)
    _complete_exit()
    _run_clips(DOOR_SECONDS * 0.25)
    _produce_from_queue()
    var door := _player(AnimClipData.Role.DOOR)
    var under := _player(AnimClipData.Role.UNDER_DOOR)
    TestHelper.assert_eq(door.current_animation_position, DOOR_SECONDS * 0.75, "door goes on")
    TestHelper.assert_eq(under.current_animation_position, DOOR_SECONDS, "no jump under it")
    _assert_hidden(Vector3(-0.7, 0.9, 0), false, "below the edge of the door")
    _assert_hidden(Vector3(-0.7, 1.4, 0), true, "behind the door")
    _run_clips(DOOR_SECONDS * 0.125)
    TestHelper.assert_eq(door.current_animation_position, DOOR_SECONDS * 0.875, "door opens")
    _teardown()


func test_faster_door_uncovers_the_next_unit_as_far_as_it_is_open() -> void:
    _setup(
        func(data: EntityData) -> void:
            (data.art_data.animations[0] as AnimClipData).speed_scale = 2.0
    )
    _produce_from_queue()
    _run_clips(DOOR_SECONDS)
    _complete_exit()
    _run_clips(DOOR_SECONDS * 0.375)
    _produce_from_queue()
    var door := _player(AnimClipData.Role.DOOR)
    TestHelper.assert_eq(door.current_animation_position, DOOR_SECONDS * 0.25, "fixture: a quarter")
    _assert_hidden(Vector3(-0.7, 0.1, 0), false, "feet, below the edge of the door")
    _assert_hidden(Vector3(-0.7, 0.4, 0), true, "behind the door")
    _teardown()


## Without a delay the factory is not busy, so units can overlap in the open doorway.
func test_door_that_has_come_to_rest_open_stays_open() -> void:
    _setup(
        func(data: EntityData) -> void:
            _add_under_door(data)
            data.exit_delay = 0.0
    )
    _produce_from_queue()
    _run_clips(DOOR_SECONDS * 1.1)
    TestHelper.assert_true(
        not _player(AnimClipData.Role.DOOR).is_playing(), "fixture: the door stands open"
    )
    _produce_from_queue()
    _assert_clips_at(DOOR_SECONDS, "second unit")
    _assert_hidden(Vector3(-0.7, 1.45, 0), false, "in the open doorway")
    _teardown()


func test_closed_door_stays_closed_when_an_exit_completes() -> void:
    _setup()
    var door := _player(AnimClipData.Role.DOOR)
    TestHelper.assert_eq(door.current_animation_position, 0.0, "fixture: closed")
    (_factory.get_node("ExitComponent") as ExitComponent).exit_completed.emit()
    TestHelper.assert_eq(door.current_animation_position, 0.0, "still closed")
    door.advance(DOOR_SECONDS * 0.1)
    TestHelper.assert_eq(door.current_animation_position, 0.0, "and on the next tick")
    _teardown()


func test_damage_during_an_exit_keeps_the_door_where_it_is() -> void:
    _setup(_add_under_door)
    _produce_from_queue()
    _run_clips(DOOR_SECONDS * 0.5)
    var art := _factory.get_node("ArtComponent") as ArtComponent
    var health := _factory.get_node("HealthComponent") as HealthComponent
    health.current_health = 40
    TestHelper.assert_true(art._is_damaged, "fixture: damaged")
    _assert_clips_at(DOOR_SECONDS * 0.5, "damaged half way")
    _run_clips(DOOR_SECONDS)
    _complete_exit()
    _produce_from_queue()
    _assert_clips_at(DOOR_SECONDS, "next unit of a damaged factory")
    health.current_health = 100
    TestHelper.assert_true(not art._is_damaged, "fixture: repaired")
    _assert_clips_at(DOOR_SECONDS, "repaired")
    _teardown()


## The cut follows the intact door. A bent one with another animation changes nothing.
func test_damaged_door_uncovers_the_unit_like_the_intact_one() -> void:
    var seen: Array[Array] = []
    for health: int in [100, 40]:
        _setup(
            func(data: EntityData) -> void:
                BatchLoader._cache[DAMAGED_DOOR_PATH] = _box_scene(
                    Vector3(-0.3, 0.6, 0), Vector3(1.6, 1.2, 2), "bent"
                )
                data.art_data.animations[0].damaged_model_path = DAMAGED_DOOR_PATH
        )
        (_factory.get_node("HealthComponent") as HealthComponent).current_health = health
        var door: Dictionary = (_factory.get_node("ArtComponent") as ArtComponent)._first_role(
            AnimClipData.Role.DOOR
        )
        TestHelper.assert_eq(
            (door["damaged_node"] as Node3D).visible, health == 40, "fixture: door on display"
        )
        var cuts: Array[Vector3] = []
        _produce_from_queue()
        for tick in 6:
            for name: String in ["exit_edge", "exit_heights"]:
                cuts.append(_drawn_by(_unit)[0].get_instance_shader_parameter(name))
            _run_clips(DOOR_SECONDS * 0.25)
            _step(DOOR_SECONDS * 0.25)
        _complete_exit()
        _run_clips(DOOR_SECONDS * 0.25)
        _produce_from_queue()
        cuts.append(_drawn_by(_unit)[0].get_instance_shader_parameter("exit_heights"))
        seen.append(cuts)
        _teardown()
    TestHelper.assert_true(seen[0][1] != seen[0][3], "fixture: the door uncovers the unit")
    TestHelper.assert_eq(seen[1], seen[0], "the same cut all the way")


## The door goes on from where the blackout has stopped it.
func test_unit_shows_through_a_door_that_a_blackout_has_stopped() -> void:
    _setup()
    _produce_from_queue()
    _run_clips(DOOR_SECONDS * 0.75)
    var art := _factory.get_node("ArtComponent") as ArtComponent
    art._on_power_state_changed(false)
    var door := _player(AnimClipData.Role.DOOR)
    TestHelper.assert_true(not door.is_playing(), "fixture: stopped")
    _complete_exit()
    art._on_power_state_changed(false)
    _produce_from_queue()
    TestHelper.assert_eq(door.current_animation_position, DOOR_SECONDS * 0.75, "goes on")
    _assert_hidden(Vector3(-0.7, 0.9, 0), false, "below the edge of the door")
    _teardown()


func test_factory_without_a_door_model_uses_its_solid_cells() -> void:
    _setup(func(data: EntityData) -> void: data.art_data.animations = [] as Array[AnimClipData])
    _produce()
    # The three solid columns end at x = 2, and the entity is 2.5 high.
    _assert_hidden(Vector3(1.9, 2.4, 0), false, "inside")
    _assert_hidden(Vector3(1.9, 2.6, 0), true, "above the roof")
    _assert_hidden(Vector3(2.1, 1.0, 0), true, "in front of the closed factory")
    _teardown()


func test_factory_that_never_closes_does_not_cut() -> void:
    _setup(
        func(data: EntityData) -> void:
            data.art_data.animations = [] as Array[AnimClipData]
            data.exit_delay = 0.0
    )
    _produce()
    TestHelper.assert_true(_clip(_unit) == null, "no cut without a door")
    _assert_whole(_unit, "barracks")
    _teardown()


# --- Ends early --------------------------------------------------------------


func test_factory_that_is_gone_does_not_cut() -> void:
    for how: String in ["destroyed", "dying", "folding up"]:
        _setup()
        _produce()
        _step(0.1)
        TestHelper.assert_true(_clip(_unit) != null, "%s: cut before" % how)
        match how:
            "destroyed":
                _factory.free()
            "dying":
                _factory.queue_free()
            "folding up":
                var transition := StructureTransitionComponent.new()
                transition.name = StructureTransitionComponent.COMPONENT_NAME
                _factory.add_child(transition)
                _step(0.1)
                TestHelper.assert_true(_clip(_unit) != null, "complete factory: still cut")
                transition.phase = StructureTransitionComponent.Phase.CLOSING
        _step(0.1)
        TestHelper.assert_true(_clip(_unit) == null, "%s: no cut" % how)
        _assert_whole(_unit, how)
        if is_instance_valid(_factory):
            _factory.free()
        _teardown()


func test_unit_that_dies_inside_leaves_nothing() -> void:
    _setup()
    _produce()
    _step(0.1)
    _unit.free()
    TestHelper.assert_true(_renderer._buckets.is_empty(), "every instance is given back")
    TestHelper.assert_true(ExitClip._active.is_empty(), "no unit is remembered")
    _teardown()


# --- Other units, fog, colour, placeholder -----------------------------------


func test_other_units_keep_their_material() -> void:
    _setup()
    var before := _spawn(OTHER_UNIT, _factory.to_global(Vector3(9, 0, 2)))
    _end_of_frame(before)
    _produce()
    var after := _spawn(OTHER_UNIT, _factory.to_global(Vector3(9, 0, -2)))
    _end_of_frame(after)
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "head above the roof")
    _assert_whole(before, "there before")
    _assert_whole(after, "came later")
    _step(DOOR_SECONDS)
    _place(_unit, 5.0)
    TestHelper.assert_eq(
        _drawn_by(_unit)[0], _drawn_by(before)[0], "drawn together with its kind when out"
    )
    _teardown()


func test_owner_change_inside_is_kept() -> void:
    _setup()
    _produce()
    _renderer.set_team_color(_unit, 1234.0)
    _place(_unit, 5.0)
    var entry: Dictionary = _renderer._registry[_unit]
    var bucket: Dictionary = _renderer._buckets[entry["region"]][entry["model_path"]]
    TestHelper.assert_eq(bucket["custom"][entry["slot"]].r, 1234.0, "colour after the exit")
    _teardown()


func test_cut_stays_with_a_unit_that_crosses_a_region() -> void:
    _setup()
    _produce()
    _step(DOOR_SECONDS * 3.0)
    var region: Vector2i = _renderer._registry[_unit]["region"]
    # The unit stays in the hall; the factory moves along with it.
    var border := (region.x + 1) * UnitMeshRenderer.REGION_SIZE
    _unit.global_position.x = border + 0.5
    var clip := _clip(_unit)
    clip._frame.origin.x = border + 1.5
    _factory.global_position.x = border + 1.5
    _step(0.0)
    TestHelper.assert_true(_renderer._registry[_unit]["region"] != region, "region has changed")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "head above the roof")
    _teardown()


func test_ghost_in_the_fog_keeps_its_cut() -> void:
    _setup()
    _produce(1)
    _step(0.1)
    TestHelper.assert_true(
        PlayerManager.is_enemy(PlayerManager.get_local_player_id(), 1), "fixture: an enemy unit"
    )
    var entry: Dictionary = _renderer._registry[_unit]
    entry["fogged"] = true
    var seen: Vector3 = _drawn_by(_unit)[0].get_instance_shader_parameter("exit_heights")
    _unit.global_position = _factory.to_global(Vector3(5, 0, 0))
    _clip(_unit)._process(1.0)
    TestHelper.assert_true(_clip(_unit) != null, "waits for the ghost")
    _assert_hidden(Vector3(-1.3, 1.9, 0), true, "ghost above the roof")
    TestHelper.assert_eq(
        _drawn_by(_unit)[0].get_instance_shader_parameter("exit_heights"), seen, "as last seen"
    )
    entry["fogged"] = false
    _clip(_unit)._process(0.1)
    TestHelper.assert_true(_clip(_unit) == null, "in sight again and out")
    _assert_whole(_unit, "in sight again")
    _teardown()


func test_placeholder_ghost_keeps_its_cut() -> void:
    _setup()
    (EntityFactory._entity_cache[UNIT] as EntityData).art_data.model_path = ""
    _produce(1)
    _step(0.1)
    var box := (_unit.get_node("ArtComponent") as ArtComponent).get_model_root() as MeshInstance3D
    var entry: Dictionary = _renderer._registry[_unit]
    entry["fogged"] = true
    var seen: Vector3 = box.get_instance_shader_parameter("exit_heights")
    _clip(_unit)._process(0.5)
    TestHelper.assert_eq(
        box.get_instance_shader_parameter("exit_heights"), seen, "door opens unseen"
    )
    _unit.global_position = _factory.to_global(Vector3(5, 0, 0))
    _clip(_unit)._process(1.0)
    TestHelper.assert_true(_clip(_unit) != null, "waits for the ghost")
    TestHelper.assert_true(box.material_override == null, "the ghost is still cut")
    entry["fogged"] = false
    _clip(_unit)._process(0.1)
    TestHelper.assert_true(_clip(_unit) == null, "in sight again and out")
    TestHelper.assert_true(box.material_override is StandardMaterial3D, "own material again")
    _teardown()


func test_placeholder_unit_is_cut_and_restored() -> void:
    _setup()
    (EntityFactory._entity_cache[UNIT] as EntityData).art_data.model_path = ""
    _produce()
    var box := (_unit.get_node("ArtComponent") as ArtComponent).get_model_root() as MeshInstance3D
    TestHelper.assert_true(box != null and box.is_visible_in_tree(), "drawn as a box")
    var cut := box.get_active_material(0) as ShaderMaterial
    TestHelper.assert_true(
        cut != null and cut.shader in ExitClipMesh._SHADERS.values(), "the box can be cut"
    )
    TestHelper.assert_true(_hides(box, Vector3(-1.3, 1.9, 0)), "box above the roof")
    TestHelper.assert_true(not _hides(box, Vector3(-1.3, 1.0, 0)), "box in the hall")
    _place(_unit, 5.0)
    TestHelper.assert_true(box.material_override is StandardMaterial3D, "own material again")
    TestHelper.assert_true(box.get_surface_override_material(0) == null, "nothing left of the cut")
    _teardown()


# --- Materials ---------------------------------------------------------------


func test_cut_materials_look_like_their_originals() -> void:
    var shiny := StandardMaterial3D.new()
    shiny.albedo_color = Color.RED
    shiny.metallic = 0.75
    var cut := ExitClipMesh.material_for(shiny) as ShaderMaterial
    TestHelper.assert_eq(cut.get_shader_parameter("base_color"), Color.RED, "colour")
    TestHelper.assert_eq(cut.get_shader_parameter("metallic"), 0.75, "metallic")
    var animated := TeamColor.animated_material(shiny)
    TestHelper.assert_eq(
        (ExitClipMesh.material_for(animated) as ShaderMaterial).shader,
        ExitClipMesh._SHADERS[TeamColor.ANIMATED_SHADER],
        "a walker keeps its animation"
    )
    TestHelper.assert_eq(animated.shader, TeamColor.ANIMATED_SHADER, "the original stays")
    var foreign := ShaderMaterial.new()
    TestHelper.assert_eq(ExitClipMesh.material_for(foreign), foreign, "foreign shaders stay")


func test_unit_with_two_materials_is_cut_as_a_whole() -> void:
    _setup()
    var mesh := ModelBaker._bake_cache[UNIT_PATH]["mesh"] as ArrayMesh
    var red := StandardMaterial3D.new()
    red.albedo_color = Color.RED
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0))
    mesh.surface_set_material(1, red)
    _produce()
    var node := _drawn_by(_unit)[0] as MultiMeshInstance3D
    TestHelper.assert_eq(node.multimesh.mesh.get_surface_count(), 2, "both surfaces")
    TestHelper.assert_true(node.material_override == null, "each with its own material")
    for surface in 2:
        var cut := node.multimesh.mesh.surface_get_material(surface) as ShaderMaterial
        TestHelper.assert_true(
            cut != null and cut.shader in ExitClipMesh._SHADERS.values(), "surface can be cut"
        )
    TestHelper.assert_eq(mesh.surface_get_material(1), red, "the model itself does not change")
    _place(_unit, 5.0)
    node = _drawn_by(_unit)[0] as MultiMeshInstance3D
    TestHelper.assert_eq(node.multimesh.mesh, mesh, "its own mesh again")
    _teardown()


func test_unit_that_got_another_model_keeps_it() -> void:
    _setup()
    _produce()
    var entry: Dictionary = _renderer._registry[_unit]
    var other: ArrayMesh = ModelBaker._bake_cache[GUN_PATH]["mesh"]
    _renderer._move_to_bucket(entry, "other", other)
    _place(_unit, 5.0)
    TestHelper.assert_eq(entry["mesh"], other, "the new model stays")
    _assert_whole(_unit, "new model")
    _teardown()


# --- Selection ---------------------------------------------------------------


func test_bracket_waits_until_the_unit_comes_out() -> void:
    _setup()
    _produce()
    var select := _unit.get_node("SelectComponent") as SelectComponent
    var camera := Camera3D.new()
    _root().add_child(camera)
    _nodes.append(camera)
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.size = 20.0
    var target := _factory.global_position
    camera.look_at_from_position(target + Vector3(20, 16, 20), target)
    camera.make_current()
    SelectionManager.deselect_all()
    SelectionManager.add_entity(select)
    TestHelper.assert_true(select.is_selected, "the unit can be selected inside")
    SelectionOverlay._collect_entities()
    TestHelper.assert_eq(SelectionOverlay._entities.size(), 0, "closed door: no bracket")
    _step(DOOR_SECONDS * 1.1)
    _place(_unit, -0.5)
    SelectionOverlay._collect_entities()
    TestHelper.assert_eq(SelectionOverlay._entities.size(), 1, "on its way out: bracket")
    SelectionManager.deselect_all()
    _teardown()


## With the game camera the cut runs along the view, so a gun low in front of the door is
## uncovered by the time the door's edge has passed it on the screen.
func test_cut_follows_the_camera() -> void:
    _setup()
    var camera := Camera3D.new()
    _root().add_child(camera)
    _nodes.append(camera)
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    var target := _factory.global_position
    camera.look_at_from_position(target + Vector3(20, 16.33, 20), target)
    camera.make_current()
    _produce()
    # A drop of 0.8165 per unit of way: 30 degrees down, 45 degrees across.
    _assert_hidden(Vector3(0.5, 0.6, 0), true, "closed: gun")
    _step(DOOR_SECONDS)
    # Both points are on one line of sight, just below the ceiling's edge.
    _assert_hidden(Vector3(-1.0, 1.4, 0), false, "open: at the edge")
    _assert_hidden(Vector3(0.0, 1.4 + 0.8165, 0), false, "open: before the edge")
    _assert_hidden(Vector3(-1.0, 1.6, 0), true, "open: over the edge")
    _assert_hidden(Vector3(0.0, 1.6 + 0.8165, 0), true, "open: over the edge, further out")
    _teardown()


# --- Shipped data ------------------------------------------------------------


func test_shipped_war_factories_cut_their_units() -> void:
    for id: String in ["GDI_WAR_FACTORY", "NOD_WAR_FACTORY"]:
        _setup()
        _factory = _spawn(id, CellUtil.cell_to_world(Vector2i(70, 50)) + Vector3(1, 0, 0))
        _produce()
        TestHelper.assert_true(_clip(_unit) != null, "%s cuts its units" % id)
        _place(_unit, EntityFactory.get_entity_data(id).exit_offset.x)
        TestHelper.assert_true(_clip(_unit) == null, "%s: whole at the exit" % id)
        _teardown()
