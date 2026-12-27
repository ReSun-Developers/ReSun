extends Node

# A ready structure that is cancelled while the player is placing it (#611).
# Placement mode belongs to the ready entry: without the entry a click on the
# map must neither place the structure nor charge for it.

const PLACED_ID: String = "test_cancel_placed"
const OTHER_ID: String = "test_cancel_other"
const QUEUE: String = "BuildingType"
const COST: int = 300

var _bm: Node = null
var _em: Node = null
var _pm: Node = null

var _scene: Node3D = null
var _saved_scene: Node = null
var _saved_buildings: Array = []
var _placed: EntityData = null
var _other: EntityData = null
var _origin := Vector2i(-1, -1)


func _setup() -> void:
    _saved_scene = _tree().current_scene
    _saved_buildings = _bm._buildings.duplicate()
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    Cheats.place_anywhere = true
    Cheats.no_cost = false
    TerrainSystem.init_grid(64, 64)
    _placed = _make_building(PLACED_ID)
    _other = _make_building(OTHER_ID)
    _em.add(_pid(), 10 * COST, "test")
    _mount_camera()


func _teardown() -> void:
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    ProductionManager._ready_to_place.erase(_pid())
    ProductionManager._queues.erase(_queue_key())
    ProductionManager._active_index.erase(_queue_key())
    ProductionManager._waiting_for_placement.erase(_queue_key())
    # Free now: the suite runs in one frame, and left-over collision shapes would
    # leak into later suites.
    for child in _bm._preview.get_children():
        child.free()
    _bm._buildings.assign(_saved_buildings)
    _bm.exiting_build_mode = false
    _tree().current_scene = _saved_scene
    _scene.free()
    SpatialHash.instance._building_cells.clear()
    EntityFactory._entity_cache.erase(PLACED_ID)
    EntityFactory._entity_cache.erase(OTHER_ID)


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _pid() -> int:
    return _pm.get_local_player_id()


func _queue_key() -> String:
    return ProductionManager.get_queue_key(_pid(), QUEUE)


func _make_building(id: String) -> EntityData:
    var data := EntityData.new()
    data.id = id
    data.entity_type = EntityData.EntityType.BUILDING
    data.foundation = Vector2i(2, 2)
    data.strength = 100
    data.cost = COST
    data.buildable = true
    data.buildable_queue = QUEUE
    EntityFactory._entity_cache[id] = data
    return data


## Straight down on the middle of the map, so that a click there is a valid spot.
func _mount_camera() -> void:
    var gc: Vector2i = TerrainSystem.grid_cells
    _origin = gc / 2
    var ground := CellUtil.cell_to_world(_origin + Vector2i.ONE, gc)
    _scene = Node3D.new()
    var cam := Camera3D.new()
    cam.name = "Camera3D"
    _scene.add_child(cam)
    _tree().root.add_child(_scene)
    cam.look_at_from_position(ground + Vector3(0, 30, 0), ground, Vector3(0, 0, -1))
    _tree().current_scene = _scene


func _click_map() -> void:
    var cam := _scene.get_node("Camera3D") as Camera3D
    var ground := CellUtil.cell_to_world(_origin + Vector2i.ONE, TerrainSystem.grid_cells)
    _bm._try_place_building(cam.unproject_position(ground))


func _click_cameo(data: EntityData, button: MouseButton) -> void:
    ProductionManager.handle_cameo_click(_pid(), data, button, false)


func _start_placing() -> void:
    ProductionManager._add_ready_to_place(_pid(), _placed, COST)
    _click_cameo(_placed, MOUSE_BUTTON_LEFT)
    TestHelper.assert_true(
        _bm.is_build_mode and _bm.current_building_type == _placed,
        "setup: the cameo arms placement of the ready structure"
    )


func _building_count() -> int:
    return (_bm.get_all_buildings() as Array).size()


func test_ready_structure_is_placed_and_not_charged_again() -> void:
    _setup()
    _start_placing()
    var balance: int = _em.get_balance(_pid())
    var before := _building_count()
    _click_map()
    TestHelper.assert_eq(_building_count(), before + 1, "the click places the ready structure")
    TestHelper.assert_eq(_em.get_balance(_pid()), balance, "a paid structure is not charged again")
    TestHelper.assert_true(not _bm.is_build_mode, "placing ends the mode")
    _teardown()


func test_cancel_by_cameo_ends_placement() -> void:
    _setup()
    _start_placing()
    var balance: int = _em.get_balance(_pid())
    var before := _building_count()
    _click_cameo(_placed, MOUSE_BUTTON_RIGHT)
    TestHelper.assert_eq(_em.get_balance(_pid()), balance + COST, "the price comes back")
    TestHelper.assert_true(not _bm.is_build_mode, "cancelling ends placement mode")
    TestHelper.assert_true(not _bm._preview.visible, "the preview is gone")
    _click_map()
    TestHelper.assert_eq(_building_count(), before, "a click on the map places nothing")
    TestHelper.assert_eq(_em.get_balance(_pid()), balance + COST, "and costs nothing")
    _teardown()


func test_cancelling_another_ready_structure_keeps_placement() -> void:
    _setup()
    ProductionManager._add_ready_to_place(_pid(), _other, COST)
    _start_placing()
    _click_cameo(_other, MOUSE_BUTTON_RIGHT)
    TestHelper.assert_true(
        not ProductionManager.is_ready_to_place(_pid(), OTHER_ID), "the other one is cancelled"
    )
    TestHelper.assert_true(
        _bm.is_build_mode and _bm.current_building_type == _placed, "placement goes on"
    )
    _teardown()


func test_cancelling_one_of_two_equal_ready_structures_keeps_placement() -> void:
    _setup()
    ProductionManager._add_ready_to_place(_pid(), _placed, COST)
    _start_placing()
    _click_cameo(_placed, MOUSE_BUTTON_RIGHT)
    var balance: int = _em.get_balance(_pid())
    TestHelper.assert_true(_bm.is_build_mode, "the second one can still be placed")
    var before := _building_count()
    _click_map()
    TestHelper.assert_eq(_building_count(), before + 1, "the second one is placed")
    TestHelper.assert_eq(_em.get_balance(_pid()), balance, "and it was paid for already")
    _teardown()


func test_cancelling_a_queued_structure_keeps_placement() -> void:
    _setup()
    _start_placing()
    ProductionManager._queues[_queue_key()] = [ProductionQueue.new(_other, 1)]
    ProductionManager._active_index[_queue_key()] = 0
    _click_cameo(_other, MOUSE_BUTTON_RIGHT)
    _click_cameo(_other, MOUSE_BUTTON_RIGHT)
    TestHelper.assert_eq(
        ProductionManager.get_queue_count(_pid(), _other), 0, "the queued structure is cancelled"
    )
    TestHelper.assert_true(
        _bm.is_build_mode and _bm.current_building_type == _placed, "placement goes on"
    )
    _teardown()


func test_cancel_of_another_player_keeps_placement() -> void:
    _setup()
    _start_placing()
    var other_player := _pid() + 1
    ProductionManager._add_ready_to_place(other_player, _placed, COST)
    TestHelper.assert_true(
        ProductionManager.cancel_ready_building(other_player, PLACED_ID),
        "the other player's entry is cancelled"
    )
    TestHelper.assert_true(_bm.is_build_mode, "the local player's placement goes on")
    _teardown()


# production-manager spec, "Completed building awaits placement": the ready entry
# outlives the last factory, so its placement does too and stays paid.
func test_losing_the_construction_yard_keeps_the_paid_placement() -> void:
    _setup()
    var yard := Node3D.new()
    var factory := FactoryComponent.new()
    factory.player_id = _pid()
    factory.produces = [QUEUE]
    yard.add_child(factory)
    _scene.add_child(yard)
    _start_placing()
    var balance: int = _em.get_balance(_pid())
    yard.free()
    TestHelper.assert_true(
        ProductionManager.is_ready_to_place(_pid(), PLACED_ID) and _bm.is_build_mode,
        "the ready structure and its placement survive the yard"
    )
    var before := _building_count()
    _click_map()
    TestHelper.assert_eq(_building_count(), before + 1, "it can still be placed")
    TestHelper.assert_eq(_em.get_balance(_pid()), balance, "without paying again")
    _teardown()
