extends Node

# Gates (issue #571): a closed ring of walls with one gate in it, factory-spawned
# units that want to get in, and the barrier's clip. Movement runs at 60 steps per
# second and the logic clock at 30 ticks.

const GATE := "TEST_GATE"
const BODY := "res://__gate_body__.tscn"
const BARRIER := "res://__gate_barrier__.tscn"
const BARRIER_DAMAGED := "res://__gate_barrier_damaged__.tscn"
const CLIP_SECONDS: float = 2.0
const LIFT: float = 4.0
const TRAVEL: int = 20
const CLOSE_DELAY: int = 50
const AT_GATE: int = MovementController.State.AT_GATE
const DT: float = 1.0 / 60.0
const RING: Rect2i = Rect2i(37, 37, 7, 7)
const GATE_CENTRE: Vector2i = Vector2i(40, 43)
const GATE_CELLS: Array[Vector2i] = [Vector2i(39, 43), Vector2i(40, 43), Vector2i(41, 43)]
const INSIDE: Vector2i = Vector2i(40, 40)
const OUTSIDE: Vector2i = Vector2i(40, 48)
const TANK := "GDI_MAMMOTH_TANK"
const BUGGY := "NOD_ATTACK_BUGGY"
const HOVER := "GDI_HOVER_MLRS"
const SOLDIER := "GDI_LIGHT_INFANTRY"
const JUMPJET := "GDI_JUMPJET_INFANTRY"
## Start cells of a jumpjet: near enough to walk to the gate, and far enough to fly.
const JUMPJET_STARTS: Array[Vector2i] = [Vector2i(40, 48), Vector2i(40, 67)]
const DECK_HEIGHT: float = 4.0

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null
var _sm: Node = null

var _root: Node3D = null
var _movers: Array[MovementController] = []
var _steps: int = 0
## Times a unit was in a gate cell while the gate was not open.
var _walked_through_barrier: int = 0


func _setup(with_clip := false) -> void:
    _ts.init_grid(50, 50)
    _ts.clear()
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _movers.clear()
    _walked_through_barrier = 0
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    var art := ArtData.new()
    art.id = GATE
    if with_clip:
        BatchLoader._cache[BODY] = _model(false)
        BatchLoader._cache[BARRIER] = _model(true)
        BatchLoader._cache[BARRIER_DAMAGED] = _model(true)
        art.model_path = BODY
        var clip := AnimClipData.new()
        clip.role = AnimClipData.Role.GATE
        clip.model_path = BARRIER
        clip.damaged_model_path = BARRIER_DAMAGED
        clip.clip_name = "open"
        art.animations = [clip]
    var data: EntityData = _ef.get_entity_data("GDI_GATE_A").duplicate()
    data.id = GATE
    data.art_data = art
    data.strength = 100
    data.gate_travel_ticks = TRAVEL
    data.gate_close_delay_ticks = CLOSE_DELAY
    _ef._entity_cache[GATE] = data
    _sh.rebuild()


func _teardown() -> void:
    for entity in _root.get_children():
        _bm.unregister_building_entity(entity as Node3D)
    _root.free()
    _ef._entity_cache.erase(GATE)
    for path: String in [BODY, BARRIER, BARRIER_DAMAGED]:
        BatchLoader._cache.erase(path)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    _sh.rebuild()


## A mesh, with a clip "open" that sinks it by LIFT when asked for.
func _model(animated: bool) -> PackedScene:
    var root := Node3D.new()
    var mesh := MeshInstance3D.new()
    mesh.name = "Bar"
    mesh.mesh = BoxMesh.new()
    root.add_child(mesh)
    mesh.owner = root
    if animated:
        var animation := Animation.new()
        animation.length = CLIP_SECONDS
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, "Bar")
        animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
        animation.position_track_insert_key(track, CLIP_SECONDS, Vector3(0, -LIFT, 0))
        var library := AnimationLibrary.new()
        library.add_animation("open", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn(id: String, cell: Vector2i, player_id: int) -> Node3D:
    var placement := {
        "world_pos": CellUtil.cell_to_world(cell), "player_id": player_id, "parent": _root
    }
    var entity := _ef.spawn(id, placement) as Node3D
    var mover := entity.get_node_or_null("MovementController") as MovementController
    if mover:
        _movers.append(mover)
    _sh.rebuild()
    return entity


## Walls all around INSIDE, and the gate in the side towards OUTSIDE.
func _spawn_ring() -> GateComponent:
    for x in range(RING.position.x, RING.end.x):
        for y in range(RING.position.y, RING.end.y):
            var cell := Vector2i(x, y)
            if RING.grow(-1).has_point(cell) or GATE_CELLS.has(cell):
                continue
            _spawn("GDI_WALL", cell, 0)
    return _spawn_gate()


func _spawn_gate(player_id: int = 0) -> GateComponent:
    return _spawn(GATE, GATE_CENTRE, player_id).get_node_or_null("GateComponent") as GateComponent


func _step(gate: Variant = null) -> void:
    _sh._physics_process(DT)
    for mover in _movers:
        mover.tick(DT)
        if is_instance_valid(gate) and GATE_CELLS.has(_cell(mover)):
            if not (gate as GateComponent).is_open():
                _walked_through_barrier += 1
    _steps += 1
    if _steps % 2 == 0:
        MatchClock._advance_one_tick()


func _step_until(done: Callable, gate: Variant = null, seconds: float = 30.0) -> bool:
    for i in int(seconds / DT):
        if done.call():
            return true
        _step(gate)
    return done.call()


func _ticks(count: int) -> void:
    for i in count:
        MatchClock._advance_one_tick()


func _cell(mover: MovementController) -> Vector2i:
    return CellUtil.world_to_cell((mover.get_parent() as Node3D).global_position)


func _order(entity: Node3D, cell: Vector2i) -> MovementController:
    var mover := entity.get_node("MovementController") as MovementController
    mover.move_to(CellUtil.cell_to_world(cell))
    return mover


func _bar_height(gate: GateComponent, damaged := false) -> float:
    var record := _gate_record(gate)
    var node: Node3D = record["damaged_node" if damaged else "node"]
    return (node.get_node("Bar") as Node3D).position.y


func _gate_record(gate: GateComponent) -> Dictionary:
    var art := gate.get_parent().get_node("ArtComponent") as ArtComponent
    return art._first_role(AnimClipData.Role.GATE)


## The clip runs on engine time; the test plays the time the ticks stand for.
func _play(gate: GateComponent, ticks: int) -> void:
    var record := _gate_record(gate)
    for i in ticks:
        for key: String in ["player", "damaged_player"]:
            var player: AnimationPlayer = record[key]
            if player.is_playing():
                player.advance(MatchClock.SECONDS_PER_TICK)
        MatchClock._advance_one_tick()


# --- Passing -----------------------------------------------------------------


func test_own_units_pass_through_the_closed_gate():
    for id: String in [TANK, BUGGY, HOVER, SOLDIER]:
        _setup()
        var gate := _spawn_ring()
        var unit := _spawn(id, OUTSIDE, 0)
        var mover := _order(unit, INSIDE)
        var waited := _step_until(func() -> bool: return mover.get_state() == AT_GATE, gate)
        TestHelper.assert_true(waited, "%s waits at the closed gate" % id)
        TestHelper.assert_eq(gate.state, GateComponent.State.OPENING, "%s makes the gate open" % id)
        _step_until(func() -> bool: return _cell(mover) == INSIDE, gate)
        TestHelper.assert_eq(_cell(mover), INSIDE, "%s is inside the walls" % id)
        TestHelper.assert_eq(_walked_through_barrier, 0, "%s waits for the open gate" % id)
        var closed := _step_until(
            func() -> bool: return gate.state == GateComponent.State.CLOSED, gate, 10.0
        )
        TestHelper.assert_true(closed, "the gate closes behind %s" % id)
        _teardown()


func test_same_structure_without_the_gate_flag_is_a_wall():
    _setup()
    (_ef.get_entity_data(GATE) as EntityData).gate = false
    _spawn_ring()
    var mover := _order(_spawn(BUGGY, OUTSIDE, 0), INSIDE)
    _step_until(func() -> bool: return mover.is_idle())
    TestHelper.assert_true(not RING.has_point(_cell(mover)), "the unit stays outside")
    _teardown()


func test_unit_without_acceleration_leaves_at_full_speed():
    _setup()
    var gate := _spawn_ring()
    var mover := _spawn(BUGGY, OUTSIDE, 0).get_node("MovementController") as MovementController
    var brakes_only := mover._locomotor_data.duplicate() as Locomotor
    brakes_only.accelerate = false
    brakes_only.decelerate = true
    mover.apply_locomotor(brakes_only)
    mover.move_to(CellUtil.cell_to_world(INSIDE))
    _step_until(func() -> bool: return mover.get_state() == AT_GATE, gate)
    TestHelper.assert_eq(mover.get_state(), AT_GATE, "the unit waits")
    _step_until(func() -> bool: return gate.is_open(), gate)
    # About 4 cells of 2 m at 6 m/s.
    _step_until(func() -> bool: return _cell(mover) == INSIDE, gate, 3.0)
    TestHelper.assert_eq(_cell(mover), INSIDE, "it does not crawl to its destination")
    _teardown()


func test_unit_of_an_ally_passes():
    _setup()
    var gate := _spawn_ring()
    PlayerManager.get_player_data(1).team_id = PlayerManager.get_player_data(0).team_id
    var mover := _order(_spawn(BUGGY, OUTSIDE, 1), INSIDE)
    _step_until(func() -> bool: return mover.is_idle(), gate)
    TestHelper.assert_eq(_cell(mover), INSIDE, "the ally is inside the walls")
    _teardown()


func test_enemy_unit_gets_no_path():
    for id: String in [BUGGY, SOLDIER]:
        _setup()
        var gate := _spawn_ring()
        var mover := _order(_spawn(id, OUTSIDE, 1), INSIDE)
        var opened := [false]
        gate.state_changed.connect(func() -> void: opened[0] = true)
        var entered := [false]
        _step_until(
            func() -> bool:
                entered[0] = entered[0] or RING.has_point(_cell(mover))
                return mover.is_idle(),
            gate
        )
        TestHelper.assert_true(not entered[0], "enemy %s stays outside" % id)
        TestHelper.assert_true(not opened[0], "the gate stays closed for enemy %s" % id)
        _teardown()


func test_unowned_unit_and_unowned_gate():
    _setup()
    var gate := _spawn_gate(0)
    TestHelper.assert_true(gate.lets_through(0), "the owner may pass")
    TestHelper.assert_true(not gate.lets_through(-1), "a unit without an owner may not")
    (gate.get_parent().get_node("StatsComponent") as StatsComponent).player_id = -1
    TestHelper.assert_true(not gate.lets_through(0), "a gate without an owner is a wall")
    _teardown()


func test_enemy_uses_the_open_gate_and_is_shut_out_by_a_closing_one():
    _setup()
    var gate := _spawn_ring()
    gate.open()
    _ticks(TRAVEL)
    TestHelper.assert_true(gate.is_open(), "the gate is open")
    var next_to_gate := Vector2i(40, 45)
    var mover := _order(_spawn(BUGGY, next_to_gate, 1), INSIDE)
    _step_until(func() -> bool: return mover.is_idle(), gate)
    TestHelper.assert_eq(_cell(mover), INSIDE, "an enemy passes a gate that stands open")
    _teardown()

    _setup()
    gate = _spawn_ring()
    gate.open()
    _ticks(TRAVEL)
    mover = _order(_spawn(BUGGY, OUTSIDE, 1), INSIDE)
    TestHelper.assert_eq(
        CellUtil.world_to_cell(mover.get_target_position()), INSIDE, "its path leads through"
    )
    _ticks(CLOSE_DELAY + TRAVEL)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSED, "the gate closed meanwhile")
    var stopped := _step_until(func() -> bool: return mover.is_idle(), gate)
    TestHelper.assert_true(stopped, "the enemy gives up")
    TestHelper.assert_true(not RING.has_point(_cell(mover)), "the enemy stays outside")
    _teardown()


func test_order_to_stop_while_waiting():
    _setup()
    var gate := _spawn_ring()
    var mover := _order(_spawn(BUGGY, OUTSIDE, 0), INSIDE)
    _step_until(func() -> bool: return mover.get_state() == AT_GATE, gate)
    mover.stop()
    TestHelper.assert_true(mover.is_idle(), "the unit stops at once")
    TestHelper.assert_true(not RING.has_point(_cell(mover)), "in front of the gate")
    _teardown()


func test_order_to_stop_just_before_the_gate():
    for id: String in [TANK, BUGGY]:
        _setup()
        var gate := _spawn_ring()
        var mover := _order(_spawn(id, OUTSIDE + Vector2i(3, -2), 0), INSIDE)
        # Past the middle of the cell before the gate, which is 2.83 m away diagonally.
        var gate_position := CellUtil.cell_to_world(GATE_CENTRE)
        var next_is_gate := func() -> bool:
            return (mover.get_parent() as Node3D).position.distance_to(gate_position) < 2.7
        TestHelper.assert_true(_step_until(next_is_gate), "the gate is next for %s" % id)
        TestHelper.assert_eq(mover.get_state(), MovementController.State.MOVING, "on its way")
        TestHelper.assert_eq(gate.state, GateComponent.State.CLOSED, "it has not asked yet")
        mover.stop()
        _step_until(func() -> bool: return mover.is_idle(), null, 5.0)
        TestHelper.assert_true(mover.is_idle(), "%s stops" % id)
        TestHelper.assert_true(not GATE_CELLS.has(_cell(mover)), "%s stays outside" % id)
        TestHelper.assert_eq(gate.state, GateComponent.State.CLOSED, "the gate stays closed")
        _teardown()


func test_way_past_the_corner_of_a_closed_gate():
    # The leg from (41, 44) to (42, 43) touches the corner of the gate cell (41, 43).
    var from := Vector2i(39, 46)
    var to := Vector2i(44, 41)
    for player_id: int in [0, 1]:
        for slot in CellSubPositions.get_slot_count():
            _setup()
            var gate := _spawn_gate()
            var opened := [false]
            gate.state_changed.connect(func() -> void: opened[0] = true)
            var unit := _spawn(SOLDIER, from, player_id)
            var mover := unit.get_node("MovementController") as MovementController
            mover._assigned_slot = slot
            _order(unit, to)
            _step_until(func() -> bool: return mover.is_idle(), null, 15.0)
            var who := "player %d, slot %d" % [player_id, slot]
            TestHelper.assert_eq(_cell(mover), to, "%s gets by" % who)
            TestHelper.assert_true(not opened[0], "%s does not open the gate" % who)
            _teardown()


func test_infantry_group_does_not_settle_in_the_gate():
    _setup()
    var gate := _spawn_gate()
    var before_gate := GATE_CENTRE + Vector2i(0, 1)
    for i in CellSubPositions.get_slot_count():
        var standing := _spawn(SOLDIER, before_gate, 0)
        (standing.get_node("MovementController") as MovementController).place_at_sub_slot(
            before_gate
        )
    var unit := _spawn(SOLDIER, OUTSIDE, 0)
    var mover := unit.get_node("MovementController") as MovementController
    _sm.selected_entities.clear()
    _sm.selected_entities.append(unit.get_node("SelectComponent"))
    _sm.request_move(CellUtil.cell_to_world(before_gate))
    _sm._process(DT)
    _sm.selected_entities.clear()
    TestHelper.assert_true(mover.is_moving(), "the unit has an order")
    _step_until(func() -> bool: return mover.is_idle(), gate)
    TestHelper.assert_true(_cell(mover) != before_gate, "the ordered cell is full")
    TestHelper.assert_true(not GATE_CELLS.has(_cell(mover)), "it does not wait in the gate")
    _teardown()


func test_attacker_does_not_stop_in_the_gate():
    _setup()
    var mover := _spawn(BUGGY, OUTSIDE, 0).get_node("MovementController") as MovementController
    TestHelper.assert_eq(mover.find_nearest_free_cell(GATE_CENTRE), GATE_CENTRE, "a free cell")
    _spawn_gate()
    var cell := mover.find_nearest_free_cell(GATE_CENTRE)
    TestHelper.assert_true(not GATE_CELLS.has(cell), "another cell than the gate")
    TestHelper.assert_true(cell != OUTSIDE, "near the gate")
    _teardown()


func test_idle_unit_in_the_gate_blocks_its_cell():
    _setup()
    _spawn_gate()
    var free: Dictionary = _sh.get_blocked_cells()
    _sh.unblock_gates_for(free, 0)
    var key := CellUtil.cell_key(GATE_CELLS[0])
    TestHelper.assert_true(not free.has(key), "an empty gate cell is free for the owner")
    _spawn(TANK, GATE_CELLS[0], 0)
    var taken: Dictionary = _sh.get_blocked_cells()
    _sh.unblock_gates_for(taken, 0)
    TestHelper.assert_true(taken.has(key), "the cell of an idle tank is not")
    TestHelper.assert_true(
        not taken.has(CellUtil.cell_key(GATE_CELLS[2])), "the cell beside it still is"
    )
    _teardown()


func test_unit_does_not_settle_in_the_gate():
    _setup()
    var gate := _spawn_gate()
    var before_gate := GATE_CENTRE + Vector2i(0, 1)
    _spawn(TANK, before_gate, 0)
    var mover := _order(_spawn(BUGGY, OUTSIDE, 0), before_gate)
    var arrived := _step_until(func() -> bool: return mover.is_idle(), gate)
    TestHelper.assert_true(arrived, "the unit finds another cell")
    TestHelper.assert_true(_cell(mover) != before_gate, "the ordered cell is taken")
    TestHelper.assert_true(not GATE_CELLS.has(_cell(mover)), "it does not wait in the gate")
    _teardown()


func _has_landed(mover: MovementController) -> bool:
    return mover.is_idle() and mover._vertical_state == MovementController.VerticalState.GROUND


func test_jumpjet_does_not_land_in_a_gate():
    for start in JUMPJET_STARTS:
        for gate_owner: int in [-1, 0, 1]:
            for is_open: bool in [false, true]:
                if gate_owner < 0 and is_open:
                    continue
                _setup()
                _ef._entity_cache[GATE].gate_close_delay_ticks = 100000
                var mover := _spawn(JUMPJET, start, 0).get_node("MovementController")
                if gate_owner >= 0:
                    var gate := _spawn_gate(gate_owner)
                    if is_open:
                        gate.open()
                        _ticks(TRAVEL)
                    TestHelper.assert_eq(gate.is_open(), is_open, "fixture: state of the gate")
                _order(mover.get_parent(), GATE_CENTRE)
                var flies: bool = mover._hybrid_active
                var landed := _step_until(func() -> bool: return _has_landed(mover))
                var cell := _cell(mover)
                _teardown()
                var label := "from %s, owner %d, open %s" % [start, gate_owner, is_open]
                TestHelper.assert_eq(flies, start == JUMPJET_STARTS[1], "fixture: flies, " + label)
                TestHelper.assert_true(landed, "it lands, " + label)
                if gate_owner < 0:
                    TestHelper.assert_eq(
                        cell, GATE_CENTRE, "without a gate it lands there, " + label
                    )
                    continue
                TestHelper.assert_true(not GATE_CELLS.has(cell), "not in the gate, " + label)
                TestHelper.assert_eq(absi(cell.y - GATE_CENTRE.y), 1, "right beside it, " + label)


func test_jumpjet_sent_to_a_taken_cell_does_not_land_in_the_gate():
    for start in JUMPJET_STARTS:
        _setup()
        _spawn_gate()
        var before_gate := GATE_CENTRE + Vector2i(0, 1)
        # Everything around the taken cell but the gate is taken as well.
        for x in range(-1, 2):
            for y in range(0, 2):
                _spawn(TANK, before_gate + Vector2i(x, y), 0)
        var mover := _order(_spawn(JUMPJET, start, 0), before_gate)
        var landed := _step_until(func() -> bool: return _has_landed(mover))
        var cell := _cell(mover)
        _teardown()
        TestHelper.assert_true(landed, "it lands, from %s" % start)
        TestHelper.assert_true(not GATE_CELLS.has(cell), "not in the gate, from %s" % start)


## A bridge piece without a model, as SpatialHash reads it.
class Deck:
    extends Node3D

    func get_bridge_cell_data() -> Dictionary:
        return {"surface_height": DECK_HEIGHT, "is_end": false, "piece_id": "deck", "level": 1}


func test_jumpjet_lands_on_a_bridge_above_a_gate():
    for start in JUMPJET_STARTS:
        for has_gate: bool in [false, true]:
            _setup()
            for y in range(-3, 4):
                var deck := Deck.new()
                deck.add_to_group("bridge")
                _root.add_child(deck)
                deck.global_position = CellUtil.cell_to_world(GATE_CENTRE + Vector2i(0, y))
            if has_gate:
                _spawn_gate()
            var unit := _spawn(JUMPJET, start, 0)
            var mover := unit.get_node("MovementController") as MovementController
            mover.player_move(CellUtil.cell_to_world(GATE_CENTRE), null, _ts, 1)
            var landed := _step_until(func() -> bool: return _has_landed(mover))
            var cell := _cell(mover)
            var height := unit.global_position.y
            _teardown()
            var label := "from %s, gate %s" % [start, has_gate]
            TestHelper.assert_true(landed, "it lands, " + label)
            TestHelper.assert_eq(cell, GATE_CENTRE, "where it was sent, " + label)
            TestHelper.assert_eq(height, DECK_HEIGHT, "on the bridge, " + label)


func test_gate_built_below_a_jumpjet_that_is_about_to_land():
    for gate_owner: int in [0, 1]:
        _setup()
        var mover := _order(_spawn(JUMPJET, JUMPJET_STARTS[1], 0), GATE_CENTRE)
        var above := func() -> bool:
            return mover.is_airborne_jumpjet() and _cell(mover) == GATE_CENTRE + Vector2i(0, 1)
        TestHelper.assert_true(_step_until(above), "fixture: it is in the air before the gate")
        _spawn_gate(gate_owner)
        var landed := _step_until(func() -> bool: return _has_landed(mover))
        var cell := _cell(mover)
        _teardown()
        TestHelper.assert_true(landed, "it lands, gate of player %d" % gate_owner)
        TestHelper.assert_true(not GATE_CELLS.has(cell), "not in it, player %d" % gate_owner)


func test_nothing_is_built_in_an_open_gate():
    _setup()
    var free := GATE_CENTRE + Vector2i(0, 3)
    var gate := _spawn_gate()
    gate.open()
    _ticks(TRAVEL)
    TestHelper.assert_true(_sh.is_cell_free_for_build(free), "a free cell can be built on")
    for cell in GATE_CELLS:
        TestHelper.assert_true(not _sh.is_cell_free_for_build(cell), "a gate cell cannot")
        TestHelper.assert_true(not _sh.is_cell_free_for_unit_exit(cell), "no unit spawns there")
    _teardown()


# --- Timing ------------------------------------------------------------------


func test_gate_times():
    _setup()
    var gate := _spawn_gate()
    _ticks(5)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSED, "closed at first")
    gate.open()
    _ticks(TRAVEL - 1)
    TestHelper.assert_true(not gate.is_open(), "still opening one tick before")
    _ticks(1)
    TestHelper.assert_true(gate.is_open(), "open after the travel time")
    # The delay counts from the start of the opening.
    _ticks(CLOSE_DELAY - TRAVEL - 1)
    TestHelper.assert_true(gate.is_open(), "still open one tick before the delay ends")
    _ticks(1)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "closes after the delay")
    _ticks(TRAVEL - 1)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "needs the travel time")
    _ticks(1)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSED, "closed")
    _teardown()


func test_closing_gate_turns_back():
    _setup()
    var gate := _spawn_gate()
    gate.open()
    _ticks(CLOSE_DELAY)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "the gate closes")
    _ticks(5)
    gate.open()
    TestHelper.assert_eq(gate.state, GateComponent.State.OPENING, "it opens again")
    _ticks(4)
    TestHelper.assert_true(not gate.is_open(), "it was 5 ticks away from open")
    _ticks(1)
    TestHelper.assert_true(gate.is_open(), "it opens from where it was")
    _teardown()


func test_gate_does_not_close_on_a_unit():
    for cell in GATE_CELLS:
        _setup()
        var gate := _spawn_gate()
        gate.open()
        _ticks(TRAVEL)
        # An enemy counts as well: a gate never closes on anything.
        var unit := _spawn(BUGGY, cell, 1)
        _ticks(CLOSE_DELAY * 4)
        TestHelper.assert_true(gate.is_open(), "open while a unit stands in %s" % cell)
        unit.position = CellUtil.cell_to_world(OUTSIDE)
        _sh.rebuild()
        _ticks(CLOSE_DELAY - 1)
        TestHelper.assert_true(gate.is_open(), "the delay starts when the unit leaves")
        _ticks(1)
        TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "then it closes")
        _teardown()


func test_unit_that_enters_as_the_gate_closes():
    _setup()
    var gate := _spawn_gate()
    gate.open()
    _ticks(CLOSE_DELAY - 1)
    TestHelper.assert_true(gate.is_open(), "open for one more tick")
    var unit := _spawn(BUGGY, OUTSIDE, 0)
    # The spatial hash learns of the move only after the gate's last open tick.
    unit.position = CellUtil.cell_to_world(GATE_CENTRE)
    _ticks(1)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "the gate starts to close")
    _sh.rebuild()
    _ticks(TRAVEL + CLOSE_DELAY)
    TestHelper.assert_true(gate.is_open(), "it opens again and stays open")
    _teardown()


# --- Removal -----------------------------------------------------------------


func _check_removed(gate: GateComponent, remove: Callable, how: String) -> void:
    var entity := gate.get_parent() as Node3D
    var mover := _order(_spawn(BUGGY, OUTSIDE, 0), INSIDE)
    _step_until(func() -> bool: return gate.is_open(), gate)
    TestHelper.assert_true(gate.is_open(), "%s: the gate is open" % how)
    TestHelper.assert_true(not _sh.is_cell_free_for_build(GATE_CELLS[0]), "%s: taken" % how)
    remove.call()
    TestHelper.assert_true(entity.is_queued_for_deletion(), "%s: the gate goes" % how)
    entity.free()
    _sh.rebuild()
    for cell in GATE_CELLS:
        TestHelper.assert_true(_sh.is_cell_free_for_build(cell), "%s: %s is free" % [how, cell])
        TestHelper.assert_true(_sh.get_gate(cell) == null, "%s: no gate in %s" % [how, cell])
        TestHelper.assert_true(not _sh.is_cell_reserved(cell), "%s: %s reserved" % [how, cell])
    TestHelper.assert_true(not _sh.has_gates(), "%s: no gate is left" % how)
    _step_until(func() -> bool: return mover.is_idle())
    TestHelper.assert_eq(_cell(mover), INSIDE, "%s: the waiting unit goes on" % how)


func test_sold_while_open():
    _setup()
    var gate := _spawn_ring()
    _check_removed(gate, func() -> void: _bm.sell_building(gate.get_parent()), "sold")
    _teardown()


func test_destroyed_while_open():
    _setup()
    var gate := _spawn_ring()
    var health := gate.get_parent().get_node("HealthComponent") as HealthComponent
    _check_removed(gate, func() -> void: health.kill(), "destroyed")
    _teardown()


# --- Barrier clip ------------------------------------------------------------


func test_barrier_follows_the_gate():
    _setup(true)
    var gate := _spawn_gate()
    TestHelper.assert_true((_gate_record(gate)["node"] as Node3D).visible, "the barrier shows")
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), 0.0), "closed: first frame")
    gate.open()
    _play(gate, TRAVEL / 2)
    TestHelper.assert_true(absf(_bar_height(gate) + LIFT / 2) < 0.01, "half way down")
    _play(gate, TRAVEL / 2)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "open: last frame")
    _play(gate, 5)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "and it stays there")
    _play(gate, CLOSE_DELAY - TRAVEL - 5 + TRAVEL / 4)
    TestHelper.assert_eq(gate.state, GateComponent.State.CLOSING, "the gate closes")
    TestHelper.assert_true(absf(_bar_height(gate) + LIFT * 0.75) < 0.01, "a quarter up")
    _play(gate, TRAVEL)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), 0.0), "closed again")
    _teardown()


func test_barrier_ignores_a_blackout():
    _setup(true)
    var gate := _spawn_gate()
    var art := gate.get_parent().get_node("ArtComponent") as ArtComponent
    gate.open()
    _play(gate, TRAVEL / 2)
    art._on_power_state_changed(false)
    _play(gate, TRAVEL / 2)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "it opens all the way")
    _teardown()


func test_barrier_of_a_model_that_loads_late():
    _setup(true)
    var gate := _spawn_gate()
    gate.open()
    _ticks(TRAVEL)
    var art := gate.get_parent().get_node("ArtComponent") as ArtComponent
    for record in art._clips:
        (record["node"] as Node).free()
        (record["damaged_node"] as Node).free()
    art._clips.clear()
    art._clips_built = false
    art._build_clips()
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "it stands open at once")
    _teardown()


func test_barrier_changes_to_its_damaged_model():
    for open: bool in [false, true]:
        _setup(true)
        var gate := _spawn_gate()
        if open:
            gate.open()
            _play(gate, TRAVEL)
        var health := gate.get_parent().get_node("HealthComponent") as HealthComponent
        var record := _gate_record(gate)
        var intact: Node3D = record["node"]
        var damaged: Node3D = record["damaged_node"]
        health.take_damage(49)
        TestHelper.assert_true(intact.visible and not damaged.visible, "intact above half")
        health.take_damage(1)
        TestHelper.assert_eq(health.current_health, 50, "exactly half health")
        TestHelper.assert_true(damaged.visible and not intact.visible, "damaged at half")
        TestHelper.assert_true(
            is_equal_approx(_bar_height(gate, true), -LIFT if open else 0.0),
            "the damaged barrier has the pose, open = %s" % open
        )
        health.heal(20)
        TestHelper.assert_true(intact.visible and not damaged.visible, "intact again")
        _teardown()


func test_barrier_is_not_played_by_name():
    _setup(true)
    var gate := _spawn_gate()
    var art := gate.get_parent().get_node("ArtComponent") as ArtComponent
    var health := gate.get_parent().get_node("HealthComponent") as HealthComponent
    gate.open()
    _play(gate, TRAVEL)
    var plays := art.play_clip(AnimClipData.Role.GATE, "open", true)
    TestHelper.assert_true(not plays, "the gate alone moves its barrier")
    _play(gate, 5)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "it stays open")
    art.rest_clip(AnimClipData.Role.GATE)
    TestHelper.assert_true(is_equal_approx(_bar_height(gate), -LIFT), "at rest as well")
    health.take_damage(50)
    art.rest_clip(AnimClipData.Role.GATE)
    TestHelper.assert_true(
        (_gate_record(gate)["damaged_node"] as Node3D).visible, "the damaged barrier shows"
    )
    TestHelper.assert_true(is_equal_approx(_bar_height(gate, true), -LIFT), "and is open too")
    _teardown()


# --- Data --------------------------------------------------------------------


func test_shipped_gates():
    for id: String in ["GDI_GATE_A", "GDI_GATE_B", "NOD_GATE_A", "NOD_GATE_B"]:
        var data: EntityData = _ef.get_entity_data(id)
        TestHelper.assert_true(data.gate, "%s is a gate" % id)
        # rules.ini: DeployTime=.044 and GateCloseDelay=.2 minutes of 900 frames.
        TestHelper.assert_eq(data.gate_travel_ticks, 40, "%s travel time" % id)
        TestHelper.assert_eq(data.gate_close_delay_ticks, 180, "%s close delay" % id)
    _setup()
    TestHelper.assert_true(
        _spawn("GDI_WALL", INSIDE, 0).get_node_or_null("GateComponent") == null, "a wall is none"
    )
    TestHelper.assert_true(not _sh.has_gates(), "no gate is known")
    _teardown()
