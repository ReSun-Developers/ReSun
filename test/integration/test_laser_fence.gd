extends Node

# The laser fence between two posts (issue #633). Posts and sections have the shipped
# data with small test models. Posts are placed like a player does it. Movement runs at
# 60 steps per second and the logic clock at 30 ticks.

const POST := "NOD_LASER_FENCE_POST"
const SECTION := "NOD_LASER_FENCE"
const PLANT := "NOD_ADVANCED_POWER_PLANT"
const WALL := "NOD_WALL"
const PAVEMENT := "GDI_PAVEMENT"
const TANK := "GDI_MAMMOTH_TANK"
const BUGGY := "NOD_ATTACK_BUGGY"
const SOLDIER := "GDI_LIGHT_INFANTRY"
const JUMPJET := "GDI_JUMPJET_INFANTRY"
const POST_MODEL := "res://__fence_post__.tscn"
const POST_BUILDUP := "res://__fence_post_buildup__.tscn"
const SECTION_MODEL := "res://__fence_section__.tscn"
const BEAMS := "res://__fence_beams__.tscn"
const MAP := "user://test_laser_fence.json"
const DT: float = 1.0 / 60.0
const WEST := Vector2i(35, 40)
## Middle of the run from WEST to EAST.
const CENTRE := Vector2i(40, 40)
const EAST := Vector2i(45, 40)
const CREDITS: int = 10000

var _bm: Node = null
var _ef: Node = null
var _sh: Node = null
var _sm: Node = null
var _ts: Node = null

var _root: Node3D = null
var _movers: Array[MovementController] = []
var _steps: int = 0
var _shipped: Dictionary[String, EntityData] = {}
var _saved_buildings: Array = []


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


# --- Fixtures ----------------------------------------------------------------


func _setup(with_plants := true) -> void:
    _ts.init_grid(50, 50)
    _ts.clear()
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _movers.clear()
    _saved_buildings = _bm._buildings.duplicate()
    _bm._buildings.clear()
    _root = Node3D.new()
    _tree().root.add_child(_root)
    _tree().current_scene = _root
    BatchLoader._cache[POST_MODEL] = _model(["mast", "arm__aaaa", "arm__cccc"])
    BatchLoader._cache[SECTION_MODEL] = _model(["bed", "bed_x__cccc", "bed_z__aaaa"])
    BatchLoader._cache[BEAMS] = _model(["beam_x__cccc", "beam_z__aaaa"])
    BatchLoader._cache[POST_BUILDUP] = _clip(2.0)
    var post := _replace(POST)
    post.adjacent = 0
    post.art_data.model_path = POST_MODEL
    var section := _replace(SECTION)
    section.art_data.model_path = SECTION_MODEL
    var beams := AnimClipData.new()
    beams.model_path = BEAMS
    beams.hidden_offline = true
    section.art_data.animations = [beams]
    for id: String in [WALL, "NOD_GATE_A"]:
        _replace(id).adjacent = 0
    for player_id in 3:
        EconomyManager.deduct(player_id, EconomyManager.get_balance(player_id), "test")
        EconomyManager.add(player_id, CREDITS, "test")
        if with_plants:
            _spawn(PLANT, Vector2i(25 + 4 * player_id, 25), player_id)
    _sh.rebuild()


## Puts a copy of the shipped entity in its place for the time of the test.
func _replace(id: String) -> EntityData:
    _shipped[id] = _ef.get_entity_data(id)
    var data: EntityData = _shipped[id].duplicate()
    data.art_data = data.art_data.duplicate()
    data.art_data.model_path = ""
    data.art_data.damaged_model_path = ""
    data.art_data.animations = []
    _ef._entity_cache[id] = data
    return data


func _teardown() -> void:
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    for section in _bm._preview.get_children():
        section.free()
    _tree().current_scene = null
    _root.free()
    TestHelper.assert_true(FenceRun._by_cell.is_empty(), "no run survives its map")
    TestHelper.assert_true(not _sh.has_energy_barriers(), "and no barrier")
    for id in _shipped:
        _ef._entity_cache[id] = _shipped[id]
    _shipped.clear()
    for path: String in [POST_MODEL, POST_BUILDUP, SECTION_MODEL, BEAMS]:
        BatchLoader._cache.erase(path)
    ArtComponent._clip_lengths.clear()
    if FileAccess.file_exists(MAP):
        DirAccess.remove_absolute(ProjectSettings.globalize_path(MAP))
    _bm._buildings.assign(_saved_buildings)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    _sh.rebuild()


func _model(parts: Array[String]) -> PackedScene:
    var root := Node3D.new()
    for part in parts:
        var mesh := MeshInstance3D.new()
        mesh.name = part
        mesh.mesh = BoxMesh.new()
        root.add_child(mesh)
        mesh.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _clip(seconds: float) -> PackedScene:
    var root := Node3D.new()
    var animation := Animation.new()
    animation.length = seconds
    var library := AnimationLibrary.new()
    library.add_animation("buildup", animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn(id: String, cell: Vector2i, player_id: int = 0) -> Node3D:
    var foundation: Vector2i = _ef.get_entity_data(id).foundation
    var placement := {
        "world_pos": CellUtil.cell_origin_to_world(cell, foundation),
        "player_id": player_id,
        "parent": _root,
    }
    var entity := _ef.spawn(id, placement) as Node3D
    var mover := entity.get_node_or_null("MovementController") as MovementController
    if mover:
        _movers.append(mover)
    _sh.rebuild()
    return entity


## Places a structure like the player does; null when it is refused.
func _place(id: String, cell: Vector2i, player_id: int = 0) -> Node3D:
    PlayerManager._local_player_id = player_id
    var is_placed: bool = _bm.place_building(_ef.get_entity_data(id), cell)
    PlayerManager._local_player_id = 0
    return _bm.get_building_at_cell(cell) if is_placed else null


## A finished post.
func _post(cell: Vector2i, player_id: int = 0) -> Node3D:
    var post := _place(POST, cell, player_id)
    TestHelper.assert_true(post != null, "a post is placed on %s" % cell)
    _ticks(60)
    return post


func _ticks(count: int) -> void:
    for i in count:
        MatchClock._advance_one_tick()


func _step() -> void:
    _sh._physics_process(DT)
    for mover in _movers:
        if is_instance_valid(mover) and not mover.get_parent().is_queued_for_deletion():
            mover.tick(DT)
    _steps += 1
    if _steps % 2 == 0:
        MatchClock._advance_one_tick()


func _step_until(done: Callable, seconds: float = 20.0) -> bool:
    for i in int(seconds / DT):
        if done.call():
            return true
        _step()
    return done.call()


func _order(unit: Node3D, cell: Vector2i) -> MovementController:
    var mover := unit.get_node("MovementController") as MovementController
    mover.move_to(CellUtil.cell_to_world(cell))
    return mover


func _cell(node: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(node.global_position)


func _is_dead(unit: Node3D) -> bool:
    return (unit.get_node("HealthComponent") as HealthComponent).current_health <= 0


func _kill(entity: Node3D) -> void:
    (entity.get_node("HealthComponent") as HealthComponent).kill()


## Sections on the map, without those that leave at the end of the frame.
func _sections() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for entity in _root.get_children():
        if EnergyBarrierComponent.of(entity) and not entity.is_queued_for_deletion():
            cells.append(_cell(entity as Node3D))
    cells.sort()
    return cells


func _section(cell: Vector2i) -> Node3D:
    var barrier: EnergyBarrierComponent = _sh.get_energy_barrier(cell)
    return barrier.get_parent() as Node3D if barrier else null


func _is_on(cell: Vector2i) -> bool:
    var barrier: EnergyBarrierComponent = _sh.get_energy_barrier(cell)
    return barrier != null and barrier.is_on


## Cells between two cells of a line.
func _between(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    var cell := from + (to - from).sign()
    while cell != to:
        cells.append(cell)
        cell += (to - from).sign()
    cells.sort()
    return cells


func _set_online(post: Node3D, online: bool) -> void:
    (post.get_node("PowerComponent") as PowerComponent).set_online(online)


# --- A run appears -----------------------------------------------------------


func test_posts_in_range_get_all_sections_between_them() -> void:
    for direction in WallConnections.SIDES:
        for distance: int in [2, 10]:
            _setup()
            var end := CENTRE + direction * distance
            _post(CENTRE)
            TestHelper.assert_eq(_sections(), [], "one post has no fence")
            _post(end)
            TestHelper.assert_eq(_sections().size(), distance - 1, "sections for %d" % distance)
            TestHelper.assert_eq(_sections(), _between(CENTRE, end), "all of them between")
            _teardown()
    _setup()
    _post(CENTRE)
    _post(CENTRE + Vector2i(11, 0))
    _post(CENTRE + Vector2i(3, 2))
    TestHelper.assert_eq(_sections(), [], "too far, and not in line")
    _teardown()


func test_posts_of_two_players_do_not_connect() -> void:
    _setup()
    PlayerManager.get_player_data(1).team_id = PlayerManager.get_player_data(0).team_id
    TestHelper.assert_true(not PlayerManager.is_enemy(0, 1), "player 1 is an ally")
    TestHelper.assert_true(PlayerManager.is_enemy(0, 2), "player 2 is an enemy")
    _post(CENTRE)
    _post(CENTRE + Vector2i(4, 0), 1)
    _post(CENTRE + Vector2i(0, 4), 2)
    TestHelper.assert_eq(_sections(), [], "neither with an ally nor with an enemy")
    _post(CENTRE + Vector2i(-4, 0))
    TestHelper.assert_eq(_sections().size(), 3, "but with an own post")
    _teardown()


func test_a_blocked_cell_prevents_the_whole_run() -> void:
    for obstacle: String in [WALL, "TREE_05", "TIBERIUM_TREE", "TALL_ROCK_01", "BRIDGE", "slope"]:
        _setup()
        var node: Node3D = null
        if obstacle == "slope":
            _ts.set_cell_type(CENTRE, "slope")
        else:
            node = _spawn(obstacle, CENTRE)
        var west := _post(WEST)
        _post(EAST)
        TestHelper.assert_eq(_sections(), [], "%s in the way" % obstacle)
        if node:
            node.free()
        else:
            _ts.set_cell_type(CENTRE, "clear")
        _ticks(5)
        TestHelper.assert_eq(_sections(), [], "it does not come by itself without %s" % obstacle)
        FencePostComponent.of(west).connect_runs()
        TestHelper.assert_eq(_sections().size(), 9, "only %s was in the way" % obstacle)
        _teardown()


func test_a_post_does_not_connect_through_another_run() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    _post(CENTRE + Vector2i(1, 3))
    _post(CENTRE + Vector2i(1, -3))
    TestHelper.assert_eq(_sections(), _between(WEST, EAST), "only the crossing run")
    _teardown()


func test_the_run_burns_tiberium_away() -> void:
    _setup()
    var under := _spawn("TIBERIUM_RIPARIUS", CENTRE)
    var beside := _spawn("TIBERIUM_RIPARIUS", CENTRE + Vector2i(0, 1))
    _sh.register_resource_cell(CENTRE)
    _post(WEST)
    TestHelper.assert_true(not _is_dead(under), "one post burns nothing")
    _post(EAST)
    TestHelper.assert_eq(_sections().size(), 9, "tiberium does not prevent the run")
    TestHelper.assert_true(_is_dead(under), "it is gone")
    TestHelper.assert_true(not _is_dead(beside), "that beside the run is not")
    _teardown()


func test_only_the_posts_cost_money() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    TestHelper.assert_eq(EconomyManager.get_balance(0), CREDITS - 2 * 200, "two posts paid")
    TestHelper.assert_eq(PowerGrid.get_drain(0), 2 * 25, "and only they need power")
    _teardown()


# --- A run disappears --------------------------------------------------------


func test_destroyed_post_takes_its_runs_along() -> void:
    _setup()
    var outer: Array[Node3D] = []
    for side in WallConnections.SIDES:
        outer.append(_post(CENTRE + side * 6))
    TestHelper.assert_eq(_sections(), [], "the outer posts are not in line")
    var middle := _post(CENTRE)
    TestHelper.assert_eq(_sections().size(), 20, "runs on all four sides")
    var cell := CENTRE + Vector2i(2, 0)
    TestHelper.assert_true(_is_on(cell), "they are on")
    _kill(middle)
    TestHelper.assert_eq(_sections(), [], "all sections go with it")
    TestHelper.assert_true(not _sh.get_blocked_cells().has(CellUtil.cell_key(cell)), "at once")
    TestHelper.assert_true(_sh.is_cell_free_for_build(cell), "the ground can be built on")
    for post in outer:
        TestHelper.assert_true(not _is_dead(post), "the others stay")
    middle.free()
    _ticks(60)
    TestHelper.assert_eq(_sections(), [], "and do not connect with each other")
    _teardown()


func test_sold_post() -> void:
    for folds_up: bool in [false, true]:
        _setup()
        if folds_up:
            var clip := AnimClipData.new()
            clip.role = AnimClipData.Role.BUILDUP
            clip.model_path = POST_BUILDUP
            clip.loop = false
            var art: ArtData = _ef.get_entity_data(POST).art_data
            art.animations = [clip]
        var west := _post(WEST)
        var east := _post(EAST)
        TestHelper.assert_true(_is_on(CENTRE), "the fence is on")
        TestHelper.assert_true(not _bm.sell_building(_section(CENTRE)), "no sale of a section")
        TestHelper.assert_true(_bm.sell_building(west), "but of a post")
        if folds_up:
            TestHelper.assert_eq(_sections().size(), 9, "the sections stay during the sale")
            TestHelper.assert_true(not _is_on(CENTRE), "and are off")
            _ticks(61)
        TestHelper.assert_true(west.is_queued_for_deletion(), "the post is sold")
        west.free()
        TestHelper.assert_eq(_sections(), [], "the sections are gone")
        TestHelper.assert_true(not east.is_queued_for_deletion(), "the other post is not")
        TestHelper.assert_eq(EconomyManager.get_balance(0), CREDITS - 300, "half of one post")
        _teardown()


func test_post_that_changes_its_owner() -> void:
    _setup()
    var middle := _post(CENTRE)
    _post(EAST)
    _post(WEST, 1)
    TestHelper.assert_eq(_sections(), _between(CENTRE, EAST), "with the first owner's post")
    (middle.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(_sections(), _between(WEST, CENTRE), "with the new owner's post")
    var section := _section(WEST + Vector2i(1, 0))
    TestHelper.assert_eq((section.get_node("StatsComponent") as StatsComponent).player_id, 1, "his")
    TestHelper.assert_true(_is_on(WEST + Vector2i(1, 0)), "it is on")
    _teardown()


func test_destroyed_post_that_changes_its_owner_does_not_connect() -> void:
    _setup()
    var west := _post(WEST)
    _post(EAST, 1)
    _kill(west)
    (west.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_true(west.is_inside_tree(), "it is still there in this frame")
    TestHelper.assert_eq(_sections(), [], "a lost post gets no run")
    _teardown()


func test_post_that_overloads_its_new_owner_never_flashes_up() -> void:
    _setup()
    _spawn("NOD_TECH_CENTER", Vector2i(30, 50), 1)
    _spawn("NOD_RADAR", Vector2i(35, 50), 1)
    _spawn("NOD_HELIPAD", Vector2i(40, 50), 1)
    var middle := _post(CENTRE)
    _post(WEST, 1)
    var tank := _spawn(TANK, CENTRE + Vector2i(-2, 0))
    TestHelper.assert_true(not PowerGrid.is_low_power(1), "the new owner uses 195 of 200")
    (middle.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_true(PowerGrid.is_low_power(1), "this post is too much")
    TestHelper.assert_eq(_sections(), _between(WEST, CENTRE), "the posts connect")
    TestHelper.assert_true(not _is_on(CENTRE + Vector2i(-2, 0)), "the fence is off")
    TestHelper.assert_true(not _is_dead(tank), "and was not on for a moment")
    _teardown()


# --- On and off --------------------------------------------------------------


func test_new_post_works_once_it_is_finished() -> void:
    _setup()
    _post(WEST)
    var tank := _spawn(TANK, CENTRE)
    _place(POST, EAST)
    TestHelper.assert_eq(_sections().size(), 9, "the sections are there at once")
    TestHelper.assert_true(not _is_on(CENTRE), "and off")
    TestHelper.assert_true(not _is_dead(tank), "the unit has time to leave")
    _ticks(60)
    TestHelper.assert_true(_is_on(CENTRE), "on when the post is finished")
    TestHelper.assert_true(_is_dead(tank), "too late for the unit")
    _teardown()


func test_post_that_takes_the_last_power_never_flashes_up() -> void:
    _setup(false)
    _spawn(PLANT, Vector2i(25, 25))
    _spawn("NOD_TECH_CENTER", Vector2i(30, 25))
    _spawn("NOD_RADAR", Vector2i(35, 25))
    _post(WEST)
    TestHelper.assert_true(not PowerGrid.is_low_power(0), "175 of 200 are used")
    _spawn("NOD_HELIPAD", Vector2i(30, 50))
    TestHelper.assert_true(not PowerGrid.is_low_power(0), "195 of 200 are used")
    var tank := _spawn(TANK, CENTRE)
    _post(EAST)
    TestHelper.assert_true(PowerGrid.is_low_power(0), "the second post is too much")
    TestHelper.assert_true(not _is_dead(tank), "the unit in the fence lives")
    TestHelper.assert_true(not _is_on(CENTRE), "because it never was on")
    _teardown()


func test_low_power_switches_the_fence_off_and_on() -> void:
    _setup(false)
    var plant := _spawn(PLANT, Vector2i(25, 25))
    _post(WEST)
    _post(EAST)
    TestHelper.assert_true(_is_on(CENTRE), "on")
    plant.free()
    TestHelper.assert_eq(_sections().size(), 9, "without power the sections stay")
    TestHelper.assert_true(not _is_on(CENTRE), "but they are off")
    TestHelper.assert_true(not _sh.is_cell_free_for_build(CENTRE), "nothing can be built there")

    var buggy := _spawn(BUGGY, CENTRE + Vector2i(0, 4))
    var mover := _order(buggy, CENTRE + Vector2i(0, -4))
    var crossed := {}
    _step_until(
        func() -> bool:
            crossed[_cell(buggy)] = true
            return mover.is_idle()
    )
    TestHelper.assert_true(crossed.has(CENTRE), "a unit walks straight through")
    TestHelper.assert_true(not _is_dead(buggy), "unharmed")

    var on_run := CENTRE + Vector2i(1, 0)
    var units: Array[Node3D] = [
        _spawn(TANK, CENTRE, 0), _spawn(BUGGY, on_run, 1), _spawn(SOLDIER, on_run, 0)
    ]
    var beside := _spawn(TANK, CENTRE + Vector2i(0, 1), 1)
    _spawn(PLANT, Vector2i(25, 25))
    TestHelper.assert_true(_is_on(CENTRE), "power is back")
    for unit in units:
        TestHelper.assert_true(_is_dead(unit), "%s in the fence dies, own or not" % unit.name)
    TestHelper.assert_true(not _is_dead(beside), "the one beside it lives")
    _teardown()


func test_both_posts_have_to_work() -> void:
    _setup()
    var west := _post(WEST)
    var east := _post(EAST)
    for post: Node3D in [west, east]:
        TestHelper.assert_true(_is_on(CENTRE), "on")
        _set_online(post, false)
        TestHelper.assert_true(not _is_on(CENTRE), "off when one is offline")
        _set_online(post, true)
    _set_online(west, false)
    _set_online(east, false)
    _set_online(west, true)
    TestHelper.assert_true(not _is_on(CENTRE), "one that is back is not enough")
    _set_online(east, true)
    TestHelper.assert_true(_is_on(CENTRE), "both are")
    _teardown()


func test_one_post_switches_only_its_own_runs() -> void:
    _setup()
    _spawn(PLANT, Vector2i(25, 29))
    var middle := _post(CENTRE)
    var runs: Array[Vector2i] = []
    var outer_runs: Array[Vector2i] = []
    for direction in WallConnections.SIDES:
        _post(CENTRE + direction * 3)
        _post(CENTRE + direction * 6)
        runs.append(CENTRE + direction)
        runs.append(CENTRE + direction * 2)
        outer_runs.append(CENTRE + direction * 4)
        outer_runs.append(CENTRE + direction * 5)
    for online: bool in [true, false, true]:
        _set_online(middle, online)
        TestHelper.assert_eq(_sections().size(), 16, "the sections stay")
        for cell in runs:
            TestHelper.assert_eq(_is_on(cell), online, "%s follows the post" % cell)
        for cell in outer_runs:
            TestHelper.assert_true(_is_on(cell), "%s is a run of two others" % cell)
    _teardown()


## Clicks a structure in power mode. Returns the cursor over it.
func _switch(structure: Node3D) -> int:
    ShroudSystem.explore_area(0, _cell(structure), 5)
    OrderSystem.set_generator(PowerOrderGenerator.new())
    var resolution := OrderSystem.resolve(
        structure, _cell(structure), structure.global_position, {}
    )
    OrderSystem.issue(resolution.orders)
    OrderSystem.cancel()
    return resolution.cursor


func test_power_mode_switches_a_post_with_all_its_runs() -> void:
    _setup(false)
    var plant := _spawn(PLANT, Vector2i(25, 25))
    var middle := _post(CENTRE)
    _post(CENTRE + Vector2i(5, 0))
    _post(CENTRE + Vector2i(0, 5))
    var runs := _between(CENTRE, CENTRE + Vector2i(5, 0))
    runs.append_array(_between(CENTRE, CENTRE + Vector2i(0, 5)))
    TestHelper.assert_eq(runs.size(), 8, "fixture: two runs of four")
    var expect_all := func(is_on: bool, when: String) -> void:
        for cell in runs:
            TestHelper.assert_true(_section(cell) != null, "%s stays, %s" % [cell, when])
            TestHelper.assert_eq(_is_on(cell), is_on, "%s %s" % [cell, when])
    expect_all.call(true, "before the switch")
    var drain := PowerGrid.get_drain(0)

    TestHelper.assert_eq(
        _switch(_section(runs[0])), CursorState.Type.POWER_BLOCKED, "a section has no switch"
    )
    expect_all.call(true, "after a click on a section")
    TestHelper.assert_eq(_switch(middle), CursorState.Type.POWER, "a post has one")
    expect_all.call(false, "after the switch")
    TestHelper.assert_eq(PowerGrid.get_drain(0), drain - 25, "it drains nothing")
    var buggy := _spawn(BUGGY, runs[0])

    # Low power that ends does not switch it on.
    var supply := plant.get_node("PowerComponent") as PowerComponent
    var output := supply.power
    supply.power = 10
    TestHelper.assert_true(PowerGrid.is_low_power(0), "fixture: low power")
    supply.power = output
    TestHelper.assert_true(not PowerGrid.is_low_power(0), "fixture: power is back")
    expect_all.call(false, "after a blackout")

    # Switched on without power it waits, and never flashes up.
    supply.power = 10
    _switch(middle)
    expect_all.call(false, "switched on in a blackout")
    TestHelper.assert_true(not _is_dead(buggy), "the unit in the fence lives")
    supply.power = output
    expect_all.call(true, "when power is back")
    TestHelper.assert_true(_is_dead(buggy), "the unit in the fence dies")
    _teardown()


func test_run_to_a_switched_off_post_starts_off() -> void:
    _setup()
    var west := _post(WEST)
    _switch(west)
    _post(EAST)
    TestHelper.assert_eq(_sections().size(), 9, "the run is there")
    TestHelper.assert_true(not _is_on(CENTRE), "but off")
    _switch(west)
    for cell in _between(WEST, EAST):
        TestHelper.assert_true(_is_on(cell), "%s is on with both posts" % cell)
    _teardown()


func test_post_that_goes_on_destroys_the_units_in_its_runs() -> void:
    _setup()
    var middle := _post(CENTRE)
    _post(CENTRE + Vector2i(5, 0))
    _post(CENTRE + Vector2i(0, 5))
    _set_online(middle, false)
    var inside: Array[Node3D] = []
    var beside: Array[Node3D] = []
    for player_id: int in [0, 1]:
        var cell := CENTRE + Vector2i(1 + player_id, 0)
        inside.append(_spawn(BUGGY, cell, player_id))
        inside.append(_spawn(SOLDIER, CENTRE + Vector2i(0, 1 + player_id), player_id))
        beside.append(_spawn(BUGGY, cell - Vector2i(0, 1), player_id))
        beside.append(_spawn(SOLDIER, CENTRE + Vector2i(-1, 1 + player_id), player_id))
    for unit in inside + beside:
        TestHelper.assert_true(not _is_dead(unit), "all live while the post is off")
    _set_online(middle, true)
    for unit in inside:
        TestHelper.assert_true(_is_dead(unit), "%s in a fence cell dies" % unit.name)
    for unit in beside:
        TestHelper.assert_true(not _is_dead(unit), "%s beside it lives" % unit.name)
    _teardown()


func test_what_flies_or_digs_survives() -> void:
    _setup()
    var west := _post(WEST)
    _post(EAST)
    _set_online(west, false)
    var orca := _spawn("GDI_ORCA_FIGHTER", CENTRE)
    var jumpjet := _spawn(JUMPJET, CENTRE + Vector2i(1, 0))
    var walker := _spawn(JUMPJET, CENTRE + Vector2i(2, 0))
    var digger := _spawn("NOD_SUBTERRANEAN_APC", CENTRE + Vector2i(3, 0))
    var parked := _spawn("NOD_SUBTERRANEAN_APC", CENTRE + Vector2i(-1, 0))
    var jumpjet_mover := jumpjet.get_node("MovementController") as MovementController
    jumpjet_mover._vertical_state = MovementController.VerticalState.AIR
    var digger_mover := digger.get_node("MovementController") as MovementController
    digger_mover._hybrid_active = true
    digger_mover._state = MovementController.State.MOVING
    TestHelper.assert_true(digger_mover.is_underground(), "one is below the ground")
    _set_online(west, true)
    TestHelper.assert_true(_is_on(CENTRE), "the fence is on")
    TestHelper.assert_true(not _is_dead(orca), "aircraft")
    TestHelper.assert_true(not _is_dead(jumpjet), "jumpjet in the air")
    TestHelper.assert_true(not _is_dead(digger), "unit below the ground")
    TestHelper.assert_true(_is_dead(walker), "a jumpjet on the ground dies")
    TestHelper.assert_true(_is_dead(parked), "and so does a parked digger")
    jumpjet_mover._vertical_state = MovementController.VerticalState.DESCENDING
    for i in 300:
        jumpjet_mover._update_vertical(DT)
    TestHelper.assert_true(_is_dead(jumpjet), "one that lands in the fence dies")
    _teardown()


func test_digger_that_comes_up_in_the_fence_dies() -> void:
    for way: String in ["passes", "stops", "gets a near order"]:
        _setup()
        _post(WEST)
        _post(EAST)
        var digger := _spawn("NOD_SUBTERRANEAN_APC", CENTRE + Vector2i(0, 12))
        var mover := _order(digger, CENTRE + Vector2i(0, -12))
        var is_below := _step_until(func() -> bool: return _cell(digger) == CENTRE)
        TestHelper.assert_true(is_below and mover.is_underground(), "it is below the fence")
        TestHelper.assert_true(not _is_dead(digger), "and lives")
        match way:
            "stops":
                # While it turns below the ground, a stop brings it up where it is.
                _order(digger, CENTRE + Vector2i(0, 24))
                mover.stop()
            "gets a near order":
                _order(digger, CENTRE + Vector2i(1, -4))
        if way != "passes":
            TestHelper.assert_true(mover.is_underground(), "the climb takes time")
            _step_until(func() -> bool: return not mover.is_underground())
        TestHelper.assert_eq(mover.is_underground(), way == "passes", "%s: is it below" % way)
        TestHelper.assert_eq(_is_dead(digger), way != "passes", "%s: is it dead" % way)
        _teardown()


func test_passengers_get_out_beside_the_fence() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    var apc := _spawn("GDI_AMPHIBIOUS_APC", CENTRE + Vector2i(0, 1))
    var transport := apc.get_node("TransportComponent") as TransportComponent
    var soldiers: Array[Node3D] = []
    for i in 5:
        soldiers.append(_spawn(SOLDIER, CENTRE + Vector2i(i, 4)))
        TestHelper.assert_true(transport.board(soldiers[i]), "soldier %d gets in" % i)
    while not transport.passenger_nodes.is_empty():
        transport._eject_next()
        _sh.rebuild()
    for soldier in soldiers:
        TestHelper.assert_true(_cell(soldier).y > CENTRE.y, "on this side: %s" % _cell(soldier))
        TestHelper.assert_true(not _is_dead(soldier), "and alive")
    _teardown()


# --- Paths -------------------------------------------------------------------


## A closed ring of walls around CENTRE with a fence of three sections in its south side.
func _spawn_ring() -> Node3D:
    var ring := Rect2i(CENTRE - Vector2i(3, 3), Vector2i(7, 7))
    for x in range(ring.position.x, ring.end.x):
        for y in range(ring.position.y, ring.end.y):
            var cell := Vector2i(x, y)
            var is_fence := y == ring.end.y - 1 and absi(x - CENTRE.x) <= 2
            if not ring.grow(-1).has_point(cell) and not is_fence:
                _spawn(WALL, cell)
    _post(CENTRE + Vector2i(-2, 3))
    return _post(CENTRE + Vector2i(2, 3))


func test_way_through_the_line() -> void:
    for id: String in [BUGGY, SOLDIER]:
        _setup()
        var post := _spawn_ring()
        TestHelper.assert_eq(_sections().size(), 3, "three sections close the ring")
        var outside := CENTRE + Vector2i(0, 7)
        var unit := _spawn(id, outside)
        var mover := _order(unit, CENTRE)
        _step_until(func() -> bool: return mover.is_idle())
        TestHelper.assert_true(_cell(unit).y > CENTRE.y + 3, "%s of the owner stays outside" % id)
        TestHelper.assert_true(not _is_dead(unit), "and alive")
        _set_online(post, false)
        _order(unit, CENTRE)
        var arrived := _step_until(func() -> bool: return _cell(unit) == CENTRE)
        TestHelper.assert_true(arrived, "%s gets in while the fence is off" % id)
        _teardown()


func test_fence_that_comes_on_while_a_unit_approaches() -> void:
    for id: String in [BUGGY, SOLDIER]:
        _setup()
        var post := _spawn_ring()
        _set_online(post, false)
        var unit := _spawn(id, CENTRE + Vector2i(0, 8))
        var mover := _order(unit, CENTRE)
        var is_near := func() -> bool: return _cell(unit).y <= CENTRE.y + 5
        TestHelper.assert_true(_step_until(is_near), "%s is on its way" % id)
        _set_online(post, true)
        TestHelper.assert_true(
            _sh.get_blocked_cells().has(CellUtil.cell_key(CENTRE + Vector2i(0, 3))),
            "the pathfinder knows in the same frame"
        )
        var entered := [false]
        _step_until(
            func() -> bool:
                entered[0] = entered[0] or _cell(unit).y <= CENTRE.y + 3
                return mover.is_idle()
        )
        TestHelper.assert_true(not entered[0], "%s stops before the fence" % id)
        TestHelper.assert_true(not _is_dead(unit), "%s lives" % id)
        _teardown()


## Drives until the unit is idle. Returns the cells of the line from WEST to EAST, and of
## its extension, on which it was.
func _cross(unit: Node3D, target: Vector2i) -> Array[Vector2i]:
    var crossed: Array[Vector2i] = []
    var mover := _order(unit, target)
    _step_until(
        func() -> bool:
            var cell := _cell(unit)
            if cell.y == CENTRE.y and cell not in crossed:
                crossed.append(cell)
            return mover.is_idle()
    )
    return crossed


func test_path_leads_around_the_fence_only_while_it_is_on() -> void:
    var fence := _between(WEST, EAST)
    for id: String in [BUGGY, SOLDIER]:
        for online: bool in [true, false]:
            _setup()
            var west := _post(WEST)
            _post(EAST)
            _set_online(west, online)
            var target := CENTRE + Vector2i(0, -3)
            var unit := _spawn(id, CENTRE + Vector2i(0, 3))
            var crossed := _cross(unit, target)
            var through := crossed.filter(func(cell: Vector2i) -> bool: return cell in fence)
            TestHelper.assert_eq(_cell(unit), target, "%s arrives" % id)
            TestHelper.assert_true(not _is_dead(unit), "%s lives" % id)
            TestHelper.assert_true(not crossed.is_empty(), "%s passes the line" % id)
            TestHelper.assert_eq(through.is_empty(), online, "%s, fence on: %s" % [id, online])
            _teardown()


func test_unit_on_its_way_finds_the_detour_when_the_fence_comes_on() -> void:
    var fence := _between(WEST, EAST)
    for id: String in [BUGGY, SOLDIER]:
        for distance: int in [1, 2, 4]:
            _setup()
            var west := _post(WEST)
            _post(EAST)
            _set_online(west, false)
            var target := CENTRE + Vector2i(0, -4)
            var unit := _spawn(id, CENTRE + Vector2i(0, 6))
            _order(unit, target)
            var is_near := func() -> bool: return _cell(unit).y <= CENTRE.y + distance
            TestHelper.assert_true(_step_until(is_near), "%s is on its way" % id)
            TestHelper.assert_true(_cell(unit).x in range(WEST.x + 1, EAST.x), "to the fence")
            _set_online(west, true)
            var entered := []
            var is_there := func() -> bool:
                if _cell(unit) in fence:
                    entered.append(_cell(unit))
                return _cell(unit) == target
            TestHelper.assert_true(_step_until(is_there), "%s arrives from %d" % [id, distance])
            TestHelper.assert_eq(entered, [], "%s takes the way around" % id)
            TestHelper.assert_true(not _is_dead(unit), "%s lives" % id)
            _teardown()


# --- Structures on a run -----------------------------------------------------


func test_post_placed_on_a_run_splits_it() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    var middle := _place(POST, CENTRE)
    TestHelper.assert_true(middle != null, "a post can be placed on a section")
    TestHelper.assert_eq(_sections().size(), 8, "one section less")
    TestHelper.assert_true(not _sections().has(CENTRE), "the one below the post")
    TestHelper.assert_true(not _is_on(CENTRE - Vector2i(1, 0)), "both halves are off")
    TestHelper.assert_true(not _is_on(CENTRE + Vector2i(1, 0)), "until it is finished")
    _ticks(60)
    TestHelper.assert_true(_is_on(CENTRE - Vector2i(1, 0)), "then on")
    TestHelper.assert_true(_is_on(CENTRE + Vector2i(1, 0)), "then on")
    _kill(middle)
    middle.free()
    TestHelper.assert_eq(_sections(), [], "without it both halves are gone")
    TestHelper.assert_true(_sh.is_cell_free_for_build(CENTRE), "and nothing is left behind")
    _teardown()


func test_gate_placed_on_a_run_removes_it() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    TestHelper.assert_true(_place("NOD_GATE_A", CENTRE) != null, "a gate can be placed there")
    TestHelper.assert_eq(_sections(), [], "the whole run is gone")
    _teardown()


func test_what_cannot_be_placed_on_a_run() -> void:
    _setup()
    var west := _post(WEST)
    _post(EAST)
    for state: String in ["on", "off"]:
        _set_online(west, state == "on")
        TestHelper.assert_true(_place(WALL, CENTRE) == null, "a wall, fence %s" % state)
        TestHelper.assert_true(_place(POST, CENTRE, 1) == null, "an enemy post, %s" % state)
        TestHelper.assert_true(_place("NOD_GATE_A", CENTRE, 1) == null, "an enemy gate")
    TestHelper.assert_eq(_sections().size(), 9, "the run is untouched")
    var tank := _spawn(TANK, CENTRE)
    TestHelper.assert_true(_place(POST, CENTRE) == null, "nor anything on a unit")
    tank.free()
    _sh.rebuild()
    TestHelper.assert_true(_place(POST, CENTRE) != null, "without the unit a post can")
    _teardown()


func test_vehicle_that_deploys_while_a_run_appears() -> void:
    for has_fence: bool in [false, true]:
        _setup()
        _replace("NOD_DEPLOYED_TICK_TANK")
        _post(WEST)
        var tank := _spawn("NOD_TICK_TANK", CENTRE)
        var deploy := tank.get_node("DeployComponent") as DeployComponent
        tank.rotation.y = deg_to_rad(deploy.deploy_rotation) + PI * 0.5
        TestHelper.assert_true(deploy.execute_deploy(tank), "the vehicle turns to deploy")
        if has_fence:
            _place(POST, EAST)
            TestHelper.assert_eq(_sections().size(), 9, "the run appears")
        for i in 600:
            if deploy._state != DeployComponent.DeployState.ROTATING_DEPLOY:
                break
            deploy._process(DT)
        var expected := DeployComponent.DeployState.TRANSFORMING
        if has_fence:
            expected = DeployComponent.DeployState.IDLE
        TestHelper.assert_eq(deploy._state, expected, "deploys, with fence: %s" % has_fence)
        TestHelper.assert_true(not _is_dead(tank), "the fence is off, so the vehicle lives")
        _teardown()


func test_sections_do_not_extend_the_base() -> void:
    _setup()
    _post(WEST)
    _post(EAST)
    var wall: EntityData = _ef.get_entity_data(WALL)
    wall.adjacent = 1
    TestHelper.assert_true(_bm.can_place(wall, WEST + Vector2i(0, 2)), "near a post")
    TestHelper.assert_true(not _bm.can_place(wall, CENTRE + Vector2i(0, 2)), "not near a section")
    _teardown()


# --- Shots -------------------------------------------------------------------


## "FlatMissile" is guided but not high. All shipped guided ones are both.
func _projectile(id: String) -> ProjectileData:
    if id != "FlatMissile":
        return GlobalRules.get_current().get_projectile(id)
    var missile: ProjectileData = _projectile("HeatSeeker").duplicate()
    missile.is_high_arc = false
    return missile


## Fires over the fence and returns the health the target has lost, and where it went off.
func _shoot(
    projectile: String,
    shooter_player: int,
    height: float = 0.5,
    distance: int = 3,
    barrel: float = 0.0
) -> Dictionary:
    var shooter := _spawn(TANK, CENTRE + Vector2i(0, distance), shooter_player)
    var target := _spawn(TANK, CENTRE + Vector2i(0, -3), 2)
    var weapon := WeaponData.new()
    weapon.id = "TEST_WEAPON"
    weapon.damage = 50
    weapon.attack_range = 12.0
    weapon.speed = 30.0
    weapon.warhead = "AP"
    var shot := (load("res://scenes/components/Projectile.tscn") as PackedScene).instantiate()
    shot.setup(_projectile(projectile), weapon, shooter, target)
    shot.set_spawn_origin(shooter.global_position + Vector3(0, height, -barrel))
    var hit: Array[Vector3] = []
    shot.impacted.connect(func(position: Vector3) -> void: hit.append(position))
    _root.add_child(shot)
    for i in 200:
        if shot.is_queued_for_deletion():
            break
        shot._physics_process(DT)
    var health := target.get_node("HealthComponent") as HealthComponent
    var damage := health.max_health - health.current_health
    for node: Node in [shot, shooter, target]:
        node.free()
    _sh.rebuild()
    return {"damage": damage, "cell": CellUtil.world_to_cell(hit[0]) if hit else Vector2i.ZERO}


func test_which_shots_a_fence_stops() -> void:
    _setup()
    PlayerManager.get_player_data(1).team_id = PlayerManager.get_player_data(0).team_id
    var west := _post(WEST)
    _post(EAST)
    PlayerManager.get_player_data(2).team_id = 99
    # The target belongs to player 2, so give the enemy shooter another team than both.
    PlayerManager.get_player_data(3).team_id = 98
    for shell: String in ["Cannon", "Cannon2"]:
        var stopped := _shoot(shell, 3)
        TestHelper.assert_eq(stopped["damage"], 0, "%s does not get through" % shell)
        TestHelper.assert_eq(stopped["cell"], CENTRE, "it explodes at the fence")
        TestHelper.assert_true(_shoot(shell, 0)["damage"] > 0, "the owner's %s passes" % shell)
        TestHelper.assert_true(_shoot(shell, 1)["damage"] > 0, "an ally's %s passes" % shell)
        TestHelper.assert_true(_shoot(shell, 3, 4.0)["damage"] > 0, "a high %s passes" % shell)
    for id: String in ["HeatSeeker", "FlatMissile", "Lobbed", "LLine", "Invisible"]:
        TestHelper.assert_true(_shoot(id, 3)["damage"] > 0, "%s passes" % id)
    _set_online(west, false)
    TestHelper.assert_true(_shoot("Cannon", 3)["damage"] > 0, "a shell passes a fence that is off")
    _teardown()


func test_fence_stops_a_shot_whose_muzzle_reaches_over_it() -> void:
    _setup()
    var west := _post(WEST)
    _post(EAST)
    PlayerManager.get_player_data(2).team_id = 99
    PlayerManager.get_player_data(3).team_id = 98
    var stopped := _shoot("Cannon", 3, 0.5, 1, 2.5 * CellUtil.CELL_SIZE)
    TestHelper.assert_eq(stopped["damage"], 0, "the shot does not start behind the fence")
    TestHelper.assert_eq(stopped["cell"], CENTRE, "it explodes at the fence")
    TestHelper.assert_true(
        _shoot("Cannon", 0, 0.5, 1, 2.5 * CellUtil.CELL_SIZE)["damage"] > 0, "the owner's passes"
    )
    _set_online(west, false)
    TestHelper.assert_true(
        _shoot("Cannon", 3, 0.5, 1, 2.5 * CellUtil.CELL_SIZE)["damage"] > 0, "so does any when off"
    )
    _teardown()


func test_a_section_cannot_be_a_target() -> void:
    _setup()
    _post(CENTRE + Vector2i(-2, 0), 1)
    _post(CENTRE + Vector2i(2, 0), 1)
    var section := _section(CENTRE)
    for component: String in ["HealthComponent", "HitboxComponent", "SelectComponent"]:
        TestHelper.assert_true(not section.has_node(component), "no %s" % component)
    TestHelper.assert_true(not section.is_in_group("selectable"), "not selectable")
    TestHelper.assert_true(not _bm.repair_building(section), "not repairable")
    var tank := _spawn(TANK, CENTRE + Vector2i(0, 1), 0)
    var guard := tank.get_node("GuardComponent") as GuardComponent
    guard._resolve_siblings()
    ShroudSystem.register_revealer(0, CENTRE, 8, 0.0, true)
    ShroudSystem.resolve_dirty()
    var target := guard._find_nearest_target()
    TestHelper.assert_true(FencePostComponent.of(target) != null, "a guard shoots at the post")
    var weapon := WeaponData.new()
    weapon.damage = 1000
    weapon.warhead = "AP"
    var impact := WeaponDetonation.detonate(weapon, tank, -1, null, section.global_position)
    TestHelper.assert_eq(impact.damage, 0, "a shot at the ground below it does no damage")
    TestHelper.assert_eq(_sections().size(), 3, "the fence stands")
    _teardown()


# --- On pavement -------------------------------------------------------------


## Pavement (#585) without the need for a base beside it.
func _pavement() -> EntityData:
    if _shipped.has(PAVEMENT):
        return _ef.get_entity_data(PAVEMENT)
    var pavement := _replace(PAVEMENT)
    pavement.adjacent = 0
    pavement.foundation = Vector2i(4, 4)
    return pavement


func _paved(cells: Array[Vector2i]) -> Array[Vector2i]:
    return cells.filter(
        func(cell: Vector2i) -> bool: return _ts.get_painted_land_type(cell) == "pavement"
    )


func test_fence_and_wall_on_pavement() -> void:
    _setup()
    for x in [WEST.x, WEST.x + 4, WEST.x + 8]:
        var origin := Vector2i(x, WEST.y - 1)
        TestHelper.assert_true(_bm.place_building(_pavement(), origin), "paved from %s" % origin)
    var run := _between(WEST, EAST)
    var line: Array[Vector2i] = [WEST, EAST]
    line.append_array(run)
    TestHelper.assert_eq(_paved(line).size(), 11, "fixture: the whole line")
    _post(WEST)
    _bm.enter_build_mode(_ef.get_entity_data(POST))
    _bm._update_preview_mesh(_bm.can_place(_ef.get_entity_data(POST), EAST), EAST)
    TestHelper.assert_eq(_highlighted(EAST), run, "the cells of the run are green")
    TestHelper.assert_eq(
        _bm._grid_overlay.compute_cell_colors()[EAST],
        PlacementGridOverlay.GREEN_COLOR,
        "and so is the one of the post"
    )
    TestHelper.assert_eq(_previewed(), run, "with a ghost on each")
    _bm.exit_build_mode()
    var east := _post(EAST)
    TestHelper.assert_eq(_sections(), run, "the fence stands on pavement")
    TestHelper.assert_true(_is_on(CENTRE), "and is on")
    TestHelper.assert_true(_place(WALL, CENTRE + Vector2i(0, 1)) != null, "a wall beside it")
    _kill(east)
    TestHelper.assert_eq(_sections(), [], "fixture: the fence is gone")
    TestHelper.assert_eq(_paved(line).size(), 11, "the pavement stays")
    _teardown()


func test_pavement_leaves_out_the_cells_of_a_fence() -> void:
    for state: String in ["on", "off"]:
        _setup()
        ShroudSystem.explore_all(0)
        var west := _post(WEST)
        _post(EAST)
        _set_online(west, state == "on")
        TestHelper.assert_eq(_is_on(CENTRE), state == "on", "fixture: %s" % state)
        var pavement := _pavement()
        var origin := CENTRE - Vector2i(2, 1)
        var cells := FoundationComponent.footprint_cells(pavement.foundation, origin)
        var fenced: Array[Vector2i] = cells.filter(
            func(cell: Vector2i) -> bool: return cell.y == CENTRE.y
        )
        # Coming from a post, whose ghosts and green cells must not stay behind.
        _bm.enter_build_mode(_ef.get_entity_data(POST))
        _bm._update_preview_mesh(true, WEST + Vector2i(0, 5))
        TestHelper.assert_eq(_previewed().size(), 4, "fixture: ghosts of a run")
        _bm.enter_build_mode(pavement)
        _bm._update_preview_mesh(_bm.can_place(pavement, origin), origin)
        TestHelper.assert_eq(_previewed(), [], "no ghost, %s" % state)
        var free := cells.filter(func(cell: Vector2i) -> bool: return cell not in fenced)
        free.sort()
        TestHelper.assert_eq(_highlighted(origin - Vector2i.ONE), free, "green, %s" % state)
        var colors: Dictionary = _bm._grid_overlay.compute_cell_colors()
        for cell in fenced:
            TestHelper.assert_eq(colors[cell], PlacementGridOverlay.RED_COLOR, "red: %s" % cell)
        TestHelper.assert_true(_bm.place_building(pavement, origin), "placed, %s" % state)
        TestHelper.assert_eq(_paved(cells).size(), 12, "three rows of four, %s" % state)
        TestHelper.assert_eq(_paved(fenced), [], "the row of the fence stays, %s" % state)
        TestHelper.assert_eq(_sections().size(), 9, "and so does the fence")
        _kill(west)
        TestHelper.assert_true(_bm.place_building(pavement, origin), "without the fence")
        TestHelper.assert_eq(_paved(cells).size(), 16, "the last row is paved too")
        _teardown()


# --- Preview, looks, maps, data ----------------------------------------------


func _previewed() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for node in _bm._preview.get_children():
        if node.is_queued_for_deletion() or not node.has_node("EnergyBarrierComponent"):
            continue
        cells.append(_cell(node as Node3D))
    cells.sort()
    return cells


## Green cells of the preview, without the one of the post.
func _highlighted(cursor: Vector2i) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    var colors: Dictionary = _bm._grid_overlay.compute_cell_colors()
    for cell: Vector2i in colors:
        if colors[cell] == PlacementGridOverlay.GREEN_COLOR and cell != cursor:
            cells.append(cell)
    cells.sort()
    return cells


func test_cells_of_the_runs_are_highlighted() -> void:
    _setup()
    _post(CENTRE)
    _post(CENTRE + Vector2i(9, 9))
    var post: EntityData = _ef.get_entity_data(POST)
    # Only white cells near the cursor are drawn, but the whole run.
    post.adjacent = 1
    var corner := CENTRE + Vector2i(9, 0)
    var expected := _between(CENTRE, corner) + _between(corner, corner + Vector2i(0, 9))
    expected.sort()
    _bm.enter_build_mode(post)
    _bm._update_preview_mesh(true, corner)
    TestHelper.assert_eq(expected.size(), 16, "two runs")
    TestHelper.assert_eq(_highlighted(corner), expected, "every cell of both is green")
    TestHelper.assert_eq(_previewed(), expected, "and has its ghost")
    var near := CENTRE + Vector2i(0, 3)
    _bm._update_preview_mesh(true, near)
    TestHelper.assert_eq(_highlighted(near), _between(CENTRE, near), "it follows")
    _bm._update_preview_mesh(true, CENTRE + Vector2i(1, 1))
    TestHelper.assert_eq(_highlighted(CENTRE + Vector2i(1, 1)), [], "no run, no green cell")
    _bm._update_preview_mesh(true, near)
    _bm._update_preview_mesh(false, near)
    TestHelper.assert_eq(_highlighted(near), [], "nothing where no post can stand")
    _bm._update_preview_mesh(true, near)
    TestHelper.assert_eq(_highlighted(near).size(), 2, "back again")
    _bm.enter_build_mode(_ef.get_entity_data(WALL))
    _bm._update_preview_mesh(true, near)
    TestHelper.assert_eq(_highlighted(near), [], "another structure has none")
    _teardown()


func test_preview_shows_the_runs() -> void:
    _setup()
    _post(WEST)
    _bm.enter_build_mode(_ef.get_entity_data(POST))
    _bm._update_preview_mesh(true, CENTRE)
    TestHelper.assert_eq(_previewed(), _between(WEST, CENTRE), "the run to the west")
    _bm._update_preview_mesh(true, WEST + Vector2i(0, 3))
    TestHelper.assert_eq(_previewed(), _between(WEST, WEST + Vector2i(0, 3)), "it follows")
    _bm._update_preview_mesh(false, WEST + Vector2i(0, 3))
    TestHelper.assert_eq(_previewed(), [], "nothing where no post can stand")
    _bm._update_preview_mesh(true, CENTRE)
    TestHelper.assert_eq(_sections(), [], "a preview is no fence")
    TestHelper.assert_true(
        _sh.is_cell_free_for_build(CENTRE - Vector2i(1, 0)), "and blocks nothing"
    )
    _bm.enter_build_mode(_ef.get_entity_data(WALL))
    TestHelper.assert_eq(_previewed(), [], "another structure has none")
    _teardown()


func _visible_parts(entity: Node3D) -> Array[String]:
    var parts: Array[String] = []
    for mesh in entity.get_node("ArtComponent").find_children("*", "MeshInstance3D", true, false):
        if (mesh as MeshInstance3D).is_visible_in_tree():
            parts.append(String(mesh.name))
    parts.sort()
    return parts


func test_looks_of_the_fence() -> void:
    _setup()
    var west := _post(WEST)
    _post(EAST)
    var north := _post(WEST + Vector2i(0, -4))
    # Beside the first run. Its posts stand next to sections of that run.
    _post(CENTRE + Vector2i(0, 1))
    var near := CENTRE + Vector2i(0, 1)
    var arms := _visible_parts(west)
    TestHelper.assert_eq(arms, ["arm__aaaa", "arm__cccc", "mast"], "arms to both runs")
    TestHelper.assert_eq(_visible_parts(north), ["mast"], "none to the east or north")
    TestHelper.assert_eq(
        _visible_parts(_bm.get_building_at_cell(near)), ["mast"], "none to a run beside it"
    )
    TestHelper.assert_eq(
        _visible_parts(_section(CENTRE)), ["beam_x__cccc", "bed", "bed_x__cccc"], "on, west to east"
    )
    TestHelper.assert_eq(
        _visible_parts(_section(WEST + Vector2i(0, -2))),
        ["beam_z__aaaa", "bed", "bed_z__aaaa"],
        "on, north to south"
    )
    _set_online(west, false)
    TestHelper.assert_eq(_visible_parts(_section(CENTRE)), ["bed", "bed_x__cccc"], "off: no beams")
    _kill(north)
    TestHelper.assert_eq(_visible_parts(west), ["arm__cccc", "mast"], "one run less")
    _teardown()


func test_model_that_loads_after_the_run_appears() -> void:
    _setup()
    var model: PackedScene = BatchLoader._cache[SECTION_MODEL]
    BatchLoader._cache.erase(SECTION_MODEL)
    BatchLoader._in_flight[SECTION_MODEL] = true
    _post(WEST)
    _post(EAST)
    BatchLoader._in_flight.erase(SECTION_MODEL)
    BatchLoader._cache[SECTION_MODEL] = model
    var section := _section(CENTRE)
    var art := section.get_node("ArtComponent") as ArtComponent
    TestHelper.assert_eq(_visible_parts(section).has("bed"), false, "not loaded yet")
    art._on_batch_model_loaded(SECTION_MODEL)
    TestHelper.assert_eq(
        _visible_parts(section), ["beam_x__cccc", "bed", "bed_x__cccc"], "body and beams fit"
    )
    _teardown()


func test_run_that_appears_or_goes_under_fog() -> void:
    var rules := GlobalRules.get_current()
    var saved := [rules.fog_of_war, rules.shroud_enabled]
    rules.fog_of_war = true
    rules.shroud_enabled = true
    _setup()
    var look := func() -> int:
        var key: int = ShroudSystem.register_revealer(0, CENTRE, 8, 0.0, true)
        ShroudSystem.resolve_dirty()
        return key
    var look_away := func(key: int) -> void:
        ShroudSystem.unregister_revealer(0, key)
        ShroudSystem.resolve_dirty()
    look_away.call(look.call())
    var depot := GhostDepot.get_instance()
    var west := _spawn(POST, CENTRE + Vector2i(-2, 0), 1)
    _spawn(POST, CENTRE + Vector2i(2, 0), 1)
    FencePostComponent.of(west).connect_runs()
    for cell in _sections():
        var section := _section(cell)
        TestHelper.assert_true(depot.has_ghost(section), "built under fog")
        var body := (section.get_node("ArtComponent") as ArtComponent).get_model_root()
        TestHelper.assert_true((body.get_node("bed_x__cccc") as Node3D).visible, "along the run")
        TestHelper.assert_true(not (body.get_node("bed_z__aaaa") as Node3D).visible, "only")
    TestHelper.assert_eq(_sections().size(), 3, "three sections")
    look_away.call(look.call())
    var seen := _section(CENTRE)
    _kill(west)
    TestHelper.assert_eq(_sections(), [], "the run is gone")
    var ghost_body := (seen.get_node("ArtComponent") as ArtComponent).get_model_root()
    seen.free()
    TestHelper.assert_true(is_instance_valid(ghost_body), "the player still sees it")
    TestHelper.assert_true(ghost_body.is_visible_in_tree(), "the player still sees it")
    var key: int = look.call()
    var is_gone := not is_instance_valid(ghost_body) or ghost_body.is_queued_for_deletion()
    TestHelper.assert_true(is_gone, "until they look again")
    look_away.call(key)
    _teardown()
    depot.release_all()
    for ghost in depot.get_children():
        ghost.free()
    rules.fog_of_war = saved[0]
    rules.shroud_enabled = saved[1]


func test_map_with_posts() -> void:
    for has_wall: bool in [false, true]:
        _setup()
        var entries: Array[Dictionary] = [
            {"id": POST, "cell": "%d,%d" % [WEST.x, WEST.y], "player_id": 0},
            {"id": SECTION, "cell": "%d,%d" % [CENTRE.x, CENTRE.y], "player_id": 0},
            {"id": POST, "cell": "%d,%d" % [EAST.x, EAST.y], "player_id": 0},
            {"id": "TIBERIUM_RIPARIUS", "cell": "%d,%d" % [CENTRE.x + 1, CENTRE.y]},
        ]
        if has_wall:
            entries.append({"id": WALL, "cell": "%d,%d" % [CENTRE.x, CENTRE.y], "player_id": 0})
        var file := FileAccess.open(MAP, FileAccess.WRITE)
        file.store_string(JSON.stringify({"grid": [50, 50], "entities": entries}))
        file.close()
        _root.set_meta("is_map_editor", true)
        var loaded := MapLoader.load_map_into(MAP, _root)
        _root.remove_meta("is_map_editor")
        TestHelper.assert_eq(loaded.size(), 4 if has_wall else 3, "a map has no sections")
        if has_wall:
            TestHelper.assert_eq(_sections(), [], "a wall that loads last is in the way")
        else:
            TestHelper.assert_eq(_sections(), _between(WEST, EAST), "the posts connect")
            TestHelper.assert_true(_is_on(CENTRE), "the fence is on")
            TestHelper.assert_true(_is_dead(loaded[2]["node"]), "tiberium is burnt")
        _teardown()


func test_shipped_data() -> void:
    var post: EntityData = _ef.get_entity_data(POST)
    TestHelper.assert_eq([post.cost, post.strength, post.armor], [200, 300, "concrete"], "post")
    TestHelper.assert_eq([post.power, post.powered, post.tech_level], [-25, true, 8], "its needs")
    TestHelper.assert_eq([post.adjacent, post.sight], [3, 4], "how far it reaches and sees")
    TestHelper.assert_true(post.toggle_power, "its owner may switch it off")
    TestHelper.assert_eq(Array(post.prerequisite), [PLANT], "the Advanced Power Plant")
    TestHelper.assert_eq([post.fence_section, post.fence_range], [SECTION, 10], "its fence")
    TestHelper.assert_true(post.buildable and not post.capturable, "built, not captured")
    TestHelper.assert_true(
        _ef.get_all_by_type(EntityData.EntityType.BUILDING).has(post), "in the build menu"
    )
    var section: EntityData = _ef.get_entity_data(SECTION)
    TestHelper.assert_eq([section.cost, section.strength], [0, 800], "section")
    TestHelper.assert_eq([section.armor, section.power], ["concrete", 0], "section")
    TestHelper.assert_true(not section.buildable and section.is_fence_section(), "never by hand")
    TestHelper.assert_eq(post.validate(), PackedStringArray(), "valid")
    TestHelper.assert_eq(section.validate(), PackedStringArray(), "valid")
