extends Node


class TestDigger:
    extends MovementController
    var submerged: bool = false
    var pose: Transform3D = Transform3D.IDENTITY

    func is_submerged() -> bool:
        return submerged

    func is_underground() -> bool:
        return submerged or pose != Transform3D.IDENTITY

    func dig_transform() -> Transform3D:
        return pose


func _unit() -> Node3D:
    var unit: Node3D = Node3D.new()
    var movement: TestDigger = TestDigger.new()
    movement.name = "MovementController"
    unit.add_child(movement)
    var dig: DigComponent = DigComponent.new()
    dig.name = "DigComponent"
    unit.add_child(dig)
    var model: MeshInstance3D = MeshInstance3D.new()
    model.mesh = BoxMesh.new()
    model.name = "Body"
    model.position = Vector3.UP
    unit.add_child(model)
    unit.position = Vector3(12, 0, 7)
    unit.rotation.y = PI / 2.0
    (Engine.get_main_loop() as SceneTree).root.add_child(unit)
    return unit


func test_body_pitches_about_the_unit_origin_and_disappears_below_ground() -> void:
    var unit: Node3D = _unit()
    var movement: TestDigger = unit.get_node("MovementController") as TestDigger
    var model: Node3D = unit.get_node("Body") as Node3D
    var rest: Transform3D = unit.global_transform
    TestHelper.assert_true(UnitMeshRenderer.register(unit, "", model, model.transform, false))
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(model.is_visible_in_tree(), "a surface body is visible")
    movement.pose = Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3.DOWN * 0.5)
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(
        model.global_position.is_equal_approx(Vector3(11, -0.5, 7)),
        "dive rotates the upward model offset into the unit's heading"
    )
    TestHelper.assert_true(unit.global_transform == rest, "only the visual pitches")
    movement.submerged = true
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(not model.is_visible_in_tree(), "no submerged geometry or shadow")
    unit.position.x += 40
    movement.submerged = false
    movement.pose = Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3.DOWN * 0.5)
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(model.is_visible_in_tree(), "the body reappears during the climb")
    TestHelper.assert_true(
        model.global_position.is_equal_approx(Vector3(53, -0.5, 7)), "climb at destination"
    )
    movement.pose = Transform3D.IDENTITY
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(model.position.is_equal_approx(Vector3.UP), "original offset restored")
    UnitMeshRenderer.unregister(unit, true)
    unit.free()


func test_socket_pitches_with_the_body() -> void:
    var unit: Node3D = _unit()
    var movement: TestDigger = unit.get_node("MovementController") as TestDigger
    var model: MeshInstance3D = unit.get_node("Body") as MeshInstance3D
    var mesh: ArrayMesh = ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, model.mesh.surface_get_arrays(0))
    var socket: Dictionary = {
        "key": "test_nose",
        "mesh": mesh,
        "pivot": Transform3D(Basis.IDENTITY, Vector3.FORWARD),
    }
    TestHelper.assert_true(
        UnitMeshRenderer.register(unit, "", model, model.transform, false, [socket])
    )
    var nose: Dictionary = UnitMeshRenderer._registry[unit]["sockets"][0]
    var rest: Transform3D = UnitMeshRenderer._socket_world(unit, nose, null)
    TestHelper.assert_true(rest.origin.is_equal_approx(Vector3(11, 0, 7)), "nose faces west")
    movement.pose = Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3.DOWN * 0.5)
    UnitMeshRenderer._physics_process(0.0)
    var dive: Transform3D = UnitMeshRenderer._socket_world(unit, nose, null)
    TestHelper.assert_true(
        dive.origin.is_equal_approx(Vector3(12, -1.5, 7)), "socket follows the nose down"
    )
    UnitMeshRenderer.unregister(unit, true)
    unit.free()


func test_an_unseen_climb_does_not_create_a_ghost_at_the_destination() -> void:
    TerrainSystem.init_grid(50, 50)
    var rules: GlobalRules = GlobalRules.get_current()
    var fog: bool = rules.fog_of_war
    var shroud: bool = rules.shroud_enabled
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var local: int = PlayerManager.get_local_player_id()
    var enemy: PlayerData = PlayerManager.get_player_data(1 if local == 0 else 0)
    var team: int = enemy.team_id
    enemy.team_id = PlayerManager.get_player_data(local).team_id + 1
    var unit: Node3D = _unit()
    var movement: TestDigger = unit.get_node("MovementController") as TestDigger
    var model: Node3D = unit.get_node("Body") as Node3D
    var stats: StatsComponent = StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = enemy.player_id
    unit.add_child(stats)
    var cell: Vector2i = Vector2i(40, 40)
    unit.position = CellUtil.cell_to_world(cell)
    ShroudSystem.explore_area(local, cell, 2)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_true(UnitMeshRenderer.register(unit, "", model, model.transform, false))
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(UnitMeshRenderer.is_ghost(unit), "surface sighting freezes in fog")
    var seen: int = ShroudSystem.register_revealer(local, cell, 3)
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(not UnitMeshRenderer.is_ghost(unit), "sight restores the unit")
    movement.submerged = true
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(not model.is_visible_in_tree(), "hidden even in sight")
    ShroudSystem.unregister_revealer(local, seen)
    unit.position = CellUtil.cell_to_world(cell + Vector2i.RIGHT)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_eq(
        ShroudSystem.cell_state_to_local(cell + Vector2i.RIGHT), ShroudSystem.STATE_FOG
    )
    movement.submerged = false
    UnitMeshRenderer._physics_process(0.0)
    TestHelper.assert_true(not UnitMeshRenderer.is_ghost(unit), "no new sighting below fog")
    TestHelper.assert_true(not model.is_visible_in_tree(), "the destination stays secret")
    UnitMeshRenderer.unregister(unit, true)
    unit.free()
    enemy.team_id = team
    rules.fog_of_war = fog
    rules.shroud_enabled = shroud
