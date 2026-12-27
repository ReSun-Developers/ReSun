extends Node

# A group order is carried out 8 units per frame. Units that die or board a transport
# before their turn must not stop the rest (#557).

const CENTER: Vector2i = Vector2i(60, 60)
const TANK: String = "GDI_WOLVERINE"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const GROUP: int = 20
const BATCH: int = 8
const FRAMES: int = 4

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _ef: Node = null

var _group: Array[Node3D] = []
var _orders: Dictionary = {}
var _shroud: bool = false
var _fog: bool = false


func _setup(id: String) -> void:
    var rules := GlobalRules.get_current()
    _shroud = rules.shroud_enabled
    _fog = rules.fog_of_war
    rules.shroud_enabled = false
    rules.fog_of_war = false
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sm.deselect_all()
    _orders.clear()
    var local_id: int = PlayerManager.get_local_player_id()
    for i in GROUP:
        var cell := CENTER + Vector2i(2 * (i % 5) - 4, 2 * floori(i / 5.0) - 4)
        var info := {
            "world_pos": CellUtil.cell_to_world(cell),
            "player_id": local_id,
            "parent": Engine.get_main_loop().root,
        }
        var unit := _ef.spawn(id, info) as Node3D
        _group.append(unit)
        _orders[i] = 0
        (unit.get_node("MovementController") as MovementController).movement_started.connect(
            func() -> void: _orders[i] += 1
        )
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    _sm._pending_moves.clear()
    _sm._pending_index = 0
    for unit in _group:
        if is_instance_valid(unit):
            unit.free()
    _group.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()
    var rules := GlobalRules.get_current()
    rules.shroud_enabled = _shroud
    rules.fog_of_war = _fog


## Orders the group, drains one frame, loses the units in `lost`, drains the rest.
## Returns the units that did not get exactly one order.
func _units_without_order(lost: Array, boards: bool = false) -> Array[int]:
    var selected: int = _sm.selected_entities.size()
    _sm.request_move(CellUtil.cell_to_world(CENTER + Vector2i(14, 0)))
    _sm._process(0.016)
    var moved := _orders.values().count(1)
    TestHelper.assert_eq([selected, moved], [GROUP, BATCH], "fixture: selected, first batch")
    for i: int in lost:
        if boards:
            _group[i].get_parent().remove_child(_group[i])
        else:
            _group[i].free()
    for i in FRAMES:
        _sm._process(0.016)
    var missing: Array[int] = []
    for i in GROUP:
        if _orders[i] != 1:
            missing.append(i)
    return missing


func test_freed_unit_does_not_block_the_rest() -> void:
    for id: String in [TANK, SOLDIER]:
        for lost: Array in [[], [BATCH], [12], [GROUP - 1], [9, 10, 11], range(BATCH, GROUP)]:
            _setup(id)
            var missing := _units_without_order(lost)
            var drained: bool = _sm._pending_index >= _sm._pending_moves.size()
            _teardown()
            var label := "%s, lost %s" % [id, lost]
            TestHelper.assert_eq(missing, Array(lost, TYPE_INT, "", null), "no order: " + label)
            TestHelper.assert_true(drained, "the queue is done: " + label)


func test_unit_that_boarded_gets_no_order() -> void:
    _setup(SOLDIER)
    var missing := _units_without_order([10], true)
    var idle := (_group[10].get_node("MovementController") as MovementController).is_idle()
    _teardown()
    TestHelper.assert_eq(missing, Array([10], TYPE_INT, "", null), "everyone else gets the order")
    TestHelper.assert_true(idle, "the passenger stays idle")


func test_next_order_reaches_everyone_after_a_loss() -> void:
    _setup(TANK)
    _units_without_order([12])
    for i in GROUP:
        _orders[i] = 0
    _sm.request_move(CellUtil.cell_to_world(CENTER + Vector2i(-14, 0)))
    for i in FRAMES:
        _sm._process(0.016)
    var reached := _orders.values().count(1)
    _teardown()
    TestHelper.assert_eq(reached, GROUP - 1, "the survivors follow the next order")
