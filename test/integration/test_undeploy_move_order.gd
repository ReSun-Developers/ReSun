extends Node

# A packed-up yard drives to the place the player clicked (#562). Factory-spawned
# entities, orders through OrderSystem. The runner never reaches the end of a
# frame, so the deferred entity swap is called directly.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const YARD: String = "GDI_CONSTRUCTION_YARD"
const MCV: String = "GDI_MCV"
const TITAN: String = "GDI_TITAN"
const FRAMES: int = 1500

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _bm: Node = null
var _ef: Node = null

var _root: Node3D = null
var _saved: Dictionary = {}


func _setup() -> void:
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": _sh._building_cells.duplicate(),
    }
    _bm._buildings.clear()
    _sh._building_cells.clear()
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    for mcv in _alive(MCV):
        mcv.free()
    _root.free()
    _root = null
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    _sh._building_cells = _saved["cells"]
    CellReservation.instance.clear()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, offset: Vector2i) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": PlayerManager.get_local_player_id(),
        "parent": _root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _sh.rebuild()
    return entity


func _alive(id: String) -> Array[Node3D]:
    var found: Array[Node3D] = []
    for node in (Engine.get_main_loop() as SceneTree).get_nodes_in_group("entities"):
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == id and not node.is_queued_for_deletion():
            found.append(node as Node3D)
    return found


## Selects `units` and clicks on the ground at `offset`.
func _click_ground(units: Array[Node3D], offset: Vector2i) -> void:
    _sm.deselect_all()
    for unit in units:
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := CellUtil.cell_to_world(CENTER + offset)
    var modifiers := OrderSystem.build_modifiers_for(false, false, false, false)
    var resolution := OrderSystem.resolve(null, CENTER + offset, pos, modifiers)
    TestHelper.assert_eq(resolution.orders.size(), units.size(), "one order per selected entity")
    OrderSystem.issue(resolution.orders)


## Runs the deferred half of an accepted undeploy and returns the MCV.
func _swap(yard: Node3D) -> Node3D:
    var deploy := yard.get_node("DeployComponent") as DeployComponent
    TestHelper.assert_true(deploy.is_transitioning(), "the yard accepted the order")
    # It folds up first; the runner does not advance the match clock.
    var folding := StructureTransitionComponent.of(yard)
    while folding and folding.phase == StructureTransitionComponent.Phase.CLOSING:
        folding._on_tick(0)
        if folding._elapsed >= folding._duration:
            break
    var snap := deploy._snapshot_entity(yard)
    snap["was_selected"] = true
    var before := _alive(MCV)
    deploy._do_undeploy(yard, yard.global_position, _ef.get_entity_data(MCV), snap)
    for mcv in _alive(MCV):
        if not before.has(mcv):
            return mcv
    TestHelper.fail("no MCV took the place of the yard")
    return null


func _drive(frames: int) -> void:
    for i in frames:
        _sh._physics_process(DT)
        for id: String in [MCV, TITAN]:
            for unit in _alive(id):
                _mover(unit)._physics_process(DT)


func _mover(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


func _offset_of(unit: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(unit.global_position) - CENTER


func test_packed_up_yard_drives_to_the_clicked_cell() -> void:
    # Far away, on a corner of the old footprint, and on the cell it stands on.
    for offset: Vector2i in [Vector2i(12, 0), Vector2i(-7, 9), Vector2i(1, 1), Vector2i.ZERO]:
        _setup()
        var yard := _spawn(YARD, Vector2i.ZERO)
        _click_ground([yard], offset)
        var mcv := _swap(yard)
        TestHelper.assert_true(not yard.is_inside_tree(), "%s: the yard is gone" % offset)
        TestHelper.assert_eq(_offset_of(mcv), Vector2i.ZERO, "%s: it starts there" % offset)
        TestHelper.assert_eq(
            _sm.selected_entities,
            [mcv.get_node("SelectComponent")] as Array[SelectComponent],
            "%s: the MCV is selected" % offset
        )
        _drive(FRAMES)
        TestHelper.assert_eq(_offset_of(mcv), offset, "%s: it arrives with one order" % offset)
        TestHelper.assert_true(_mover(mcv).is_idle(), "%s: and stops" % offset)
        _teardown()


func test_packed_up_yard_without_a_target_stays() -> void:
    _setup()
    var yard := _spawn(YARD, Vector2i.ZERO)
    (yard.get_node("DeployComponent") as DeployComponent).execute_undeploy(yard)
    var mcv := _swap(yard)
    _drive(120)
    TestHelper.assert_eq(_offset_of(mcv), Vector2i.ZERO, "the MCV stays")
    TestHelper.assert_true(_mover(mcv).is_idle(), "and waits for orders")
    _teardown()


func test_unreachable_target_leaves_the_mcv_usable() -> void:
    _setup()
    var yard := _spawn(YARD, Vector2i.ZERO)
    var target := Vector2i(12, 0)
    var wall: Array[Vector2i] = []
    for dx in range(-6, 7):
        for dz in range(-6, 7):
            if maxi(absi(dx), absi(dz)) == 6:
                wall.append(CENTER + target + Vector2i(dx, dz))
    _sh.register_building_cells(wall)
    _click_ground([yard], target)
    var mcv := _swap(yard)
    _drive(FRAMES)
    TestHelper.assert_true(
        maxi(absi(_offset_of(mcv).x - 12), absi(_offset_of(mcv).y)) > 6, "it cannot get in"
    )
    _click_ground([mcv], Vector2i(-5, 3))
    _sm._process(DT)
    _drive(FRAMES)
    TestHelper.assert_eq(_offset_of(mcv), Vector2i(-5, 3), "it follows the next order")
    _teardown()


func test_group_order_with_two_yards_and_a_unit() -> void:
    _setup()
    var yards: Array[Node3D] = [_spawn(YARD, Vector2i(-4, 0)), _spawn(YARD, Vector2i(4, 0))]
    var titan := _spawn(TITAN, Vector2i(0, 3))
    _click_ground([yards[0], titan, yards[1]], Vector2i(0, 14))
    var mcvs: Array[Node3D] = [_swap(yards[0]), _swap(yards[1])]
    TestHelper.assert_eq(_sm.selected_entities.size(), 3, "all three stay selected")
    _drive(FRAMES)
    var cells: Dictionary = {}
    for unit: Node3D in [mcvs[0], mcvs[1], titan]:
        var away := _offset_of(unit) - Vector2i(0, 14)
        TestHelper.assert_true(maxi(absi(away.x), absi(away.y)) <= 3, "it arrives: %s" % away)
        cells[_offset_of(unit)] = true
    TestHelper.assert_eq(cells.size(), 3, "each on its own cell")
    _teardown()
