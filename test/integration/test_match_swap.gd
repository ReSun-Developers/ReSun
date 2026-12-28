extends Node

# Match replacement on the real scene tree. Booting a second mission through the
# real MainScene must leave exactly one World root, keep the camera pivot on a
# live node of the *active* match (the released match's pivot is detached, not
# reused), and keep the match HUD mounted. The per-slice tests miss this path:
# one drives `_swap_world` with bare maps, the other uses a stub session shell.

const MAIN_SCENE: PackedScene = preload("res://scenes/MainScene.tscn")
const MISSION_ID: String = "gdi01"

var _gc: Node = null
var _bm: Node = null


func _bounds() -> Node:
    return _tree().root.get_node_or_null("BoundsSystem")


func _guard() -> bool:
    if _gc == null:
        TestHelper.fail("GameContext not injected")
        return false
    if _bounds() == null:
        TestHelper.fail("BoundsSystem autoload not found")
        return false
    return true


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _teardown(scene: Node) -> void:
    # A structure that a failed test left behind would block the queue of the next one.
    for data: EntityData in ProductionManager.get_ready_buildings(0):
        ProductionManager.cancel_ready_building(0, data.id)
    # Build mode frees its preview at the end of the frame, too late for the next suite.
    for child in BuildingManager._preview.get_children():
        child.free()
    _gc.current_mission = null
    _tree().paused = false
    var bounds := _bounds()
    if bounds != null:
        bounds.camera_pivot = null
    if is_instance_valid(scene):
        _tree().root.remove_child(scene)
        scene.free()


func test_second_mission_replaces_world_and_rebinds_camera() -> void:
    if not _guard():
        return
    _gc.select_game("ts")
    var scene := MAIN_SCENE.instantiate()
    _tree().root.add_child(scene)

    var gameplay := scene.get_node_or_null("Gameplay") as Node
    TestHelper.assert_true(gameplay != null, "MainScene has a Gameplay node")
    if gameplay == null:
        _teardown(scene)
        return

    _gc.start_mission(MISSION_ID)
    var first_building_count: int = _bm._buildings.size() if _bm else 0
    _gc.start_mission(MISSION_ID)

    TestHelper.assert_true(first_building_count > 0, "first match registered map buildings")
    (
        TestHelper
        . assert_eq(
            _bm._buildings.size() if _bm else -1,
            first_building_count,
            "building registry does not accumulate across a mission reload",
        )
    )

    TestHelper.assert_eq(
        gameplay.get_child_count(), 1, "exactly one World root after a second match"
    )
    var world: Node = gameplay.get_child(0)
    TestHelper.assert_eq(world.name, "World", "the active container is a World root")

    var map := world.get_node_or_null("MissionMap")
    TestHelper.assert_true(map != null, "the second mission map is hosted under the World root")

    var cloud := _tree().get_first_node_in_group("cloud_shadow_overlay")
    TestHelper.assert_true(
        cloud != null, "the map's cloud shadow overlay is registered in its group"
    )
    if cloud != null:
        (
            TestHelper
            . assert_true(
                world.is_ancestor_of(cloud),
                "the cloud shadow overlay belongs to the active World, not the released match",
            )
        )

    var pivot: Node3D = _bounds().get("camera_pivot") as Node3D
    TestHelper.assert_true(is_instance_valid(pivot), "the camera pivot is a live node")
    if is_instance_valid(pivot):
        TestHelper.assert_true(pivot.is_inside_tree(), "the camera pivot is in the scene tree")
        (
            TestHelper
            . assert_true(
                world.is_ancestor_of(pivot),
                "the camera pivot belongs to the active World root, not the released match",
            )
        )

    var shell := scene.get_node_or_null("SessionShell")
    TestHelper.assert_true(shell != null, "MainScene has a session shell")
    if shell != null:
        var surface: Node = shell.get_surface()
        (
            TestHelper
            . assert_true(
                surface != null and surface.name == "HudSurface",
                "the match HUD surface is mounted after the swap",
            )
        )

    _teardown(scene)


# Runtime content spawned during match 1 (units, one-shot effects) must be a
# descendant of the active World root and gone from the scene tree once match 2
# starts. Spawns after the swap resolve to the incoming match.
func test_runtime_content_is_released_on_match_swap() -> void:
    if not _guard():
        return
    _gc.select_game("ts")
    var scene := MAIN_SCENE.instantiate()
    _tree().root.add_child(scene)

    var gameplay := scene.get_node_or_null("Gameplay") as Node
    TestHelper.assert_true(gameplay != null, "MainScene has a Gameplay node")
    if gameplay == null:
        _teardown(scene)
        return

    _gc.start_mission(MISSION_ID)
    var first_world: Node = gameplay.get_node_or_null("World")
    TestHelper.assert_true(first_world != null, "the first match created a World root")
    if first_world == null:
        _teardown(scene)
        return

    var data := EntityFactory.get_entity_data("GDI_LIGHT_INFANTRY")
    if data == null:
        TestHelper.fail("GDI_LIGHT_INFANTRY fixture missing")
        _teardown(scene)
        return
    var unit := EntityPlacer.place_entity(data, CellUtil.cell_to_world(Vector2i(10, 10)), 0)
    TestHelper.assert_true(unit != null, "a unit spawned through the seam")
    TestHelper.assert_true(
        first_world.is_ancestor_of(unit), "the unit is under the first match World root"
    )

    var fx := FxData.new()
    fx.id = "swap_test_fx"
    fx.kind = FxData.Kind.SPRITE
    fx.animation = &"default"
    fx.sprite_frames = SpriteFrames.new()
    var effect := FxSystem.play(fx, Transform3D.IDENTITY, true)
    TestHelper.assert_true(effect != null, "an effect spawned through the seam")
    if effect != null:
        TestHelper.assert_true(
            first_world.is_ancestor_of(effect), "the effect is under the first match World root"
        )

    var shooter := Node3D.new()
    first_world.add_child(shooter)
    var combat := CombatComponent.new()
    shooter.add_child(combat)
    var projectile_data := ProjectileData.new()
    projectile_data.id = "swap_test_projectile"
    var weapon := WeaponData.new()
    weapon.id = "swap_test_weapon"
    weapon.damage = 1
    combat._spawn_projectile(projectile_data, weapon, unit, Vector3.ZERO)
    var effects: Node = first_world.get_node_or_null(World.EFFECTS_NAME)
    var projectile: Node = null
    if effects != null and effects.get_child_count() > 0:
        projectile = effects.get_child(0)
    TestHelper.assert_true(projectile != null, "a fired projectile spawned through the seam")
    (
        TestHelper
        . assert_true(
            projectile != null and first_world.is_ancestor_of(projectile),
            "the projectile is under the first match World root",
        )
    )

    _gc.start_mission(MISSION_ID)

    TestHelper.assert_true(
        first_world.is_queued_for_deletion(), "the outgoing World root is released"
    )
    if is_instance_valid(unit):
        TestHelper.assert_true(not unit.is_inside_tree(), "the spawned unit left the scene tree")
    if is_instance_valid(effect):
        TestHelper.assert_true(
            not effect.is_inside_tree(), "the spawned effect left the scene tree"
        )
    if is_instance_valid(projectile):
        TestHelper.assert_true(
            not projectile.is_inside_tree(), "the spawned projectile left the scene tree"
        )
    shooter.free()

    var second_world: Node = gameplay.get_node_or_null("World")
    TestHelper.assert_true(second_world != null, "the second match created a World root")
    if second_world == null:
        _teardown(scene)
        return
    TestHelper.assert_true(second_world != first_world, "a new World root is active")
    (
        TestHelper
        . assert_true(
            second_world.get_node_or_null("MissionMap") != null,
            "the incoming World root still hosts the mission map",
        )
    )

    var late := EntityPlacer.place_entity(data, CellUtil.cell_to_world(Vector2i(12, 12)), 0)
    TestHelper.assert_true(late != null, "a spawn after the swap resolves")
    TestHelper.assert_true(
        second_world.is_ancestor_of(late), "the later unit belongs to the incoming World root"
    )

    _teardown(scene)


## A finished unit that waits for a busy factory belongs to its match (#667).
func test_waiting_unit_does_not_come_in_the_next_match() -> void:
    if not _guard():
        return
    _gc.select_game("ts")
    var scene := MAIN_SCENE.instantiate()
    _tree().root.add_child(scene)
    _gc.start_mission(MISSION_ID)
    var data := EntityFactory.get_entity_data("GDI_LIGHT_INFANTRY")
    var barracks := EntityFactory.get_entity_data("GDI_BARRACKS")
    var at := CellUtil.cell_to_world(Vector2i(20, 20))
    var factory := EntityPlacer.place_entity(barracks, at, 0)
    (factory.get_node("FactoryComponent") as FactoryComponent).is_busy = true
    ProductionManager._add_ready_to_spawn(data, 0, "")
    ProductionManager._process(0.1)
    TestHelper.assert_true(ProductionManager.is_ready_to_spawn(0, data.id), "fixture: it waits")

    _gc.start_mission(MISSION_ID)

    var credits: int = EconomyManager.get_balance(0)
    var came: Array[Node3D] = []
    var note := func(entity: Node3D, _data: EntityData) -> void: came.append(entity)
    EntityPlacer.entity_placed.connect(note)
    EntityPlacer.place_entity(barracks, at, 0)
    came.clear()
    ProductionManager._process(0.1)
    EntityPlacer.entity_placed.disconnect(note)
    TestHelper.assert_eq(came.size(), 0, "nobody comes out of the new barracks")
    TestHelper.assert_true(not ProductionManager.is_ready_to_spawn(0, data.id), "nobody waits")
    TestHelper.assert_eq(EconomyManager.get_balance(0), credits, "and nothing is refunded")
    _teardown(scene)


## Runs the first match of a swap test, or returns null when the harness is incomplete.
func _start_first_match() -> Node:
    if not _guard():
        return null
    _gc.select_game("ts")
    var scene := MAIN_SCENE.instantiate()
    _tree().root.add_child(scene)
    _gc.start_mission(MISSION_ID)
    return scene


## Finishes a structure like a player does: ordered, paid and waiting to be placed.
func _finish_structure(data: EntityData) -> void:
    Cheats.no_prereqs = true
    Cheats.no_build_time = true
    TestHelper.assert_true(ProductionManager.start_production(0, data), "fixture: it is ordered")
    ProductionManager._process(0.1)
    Cheats.no_build_time = false
    TestHelper.assert_true(
        ProductionManager.is_ready_to_place(0, data.id), "fixture: it waits to be placed"
    )


## Why the balance of the local player changed while `action` ran.
func _payments_during(action: Callable) -> Array[String]:
    var reasons: Array[String] = []
    var note := func(player_id: int, _balance: int, reason: String, _category: String) -> void:
        if player_id == 0:
            reasons.append(reason)
    EconomyManager.credits_changed.connect(note)
    action.call()
    EconomyManager.credits_changed.disconnect(note)
    return reasons


func test_ready_building_does_not_survive_match_swap() -> void:
    var scene := _start_first_match()
    if scene == null:
        return
    var plant := EntityFactory.get_entity_data("GDI_POWER_PLANT")
    _finish_structure(plant)

    _gc.start_mission(MISSION_ID)

    TestHelper.assert_eq(
        ProductionManager.get_ready_buildings(0).size(), 0, "nothing waits to be placed"
    )
    TestHelper.assert_true(
        not ProductionManager.place_ready_building(0, plant.id), "it cannot be placed for free"
    )
    TestHelper.assert_true(not BuildingManager.is_build_mode, "and build mode does not start")
    _teardown(scene)


func test_placement_block_does_not_survive_match_swap() -> void:
    var scene := _start_first_match()
    if scene == null:
        return
    var plant := EntityFactory.get_entity_data("GDI_POWER_PLANT")
    var key := ProductionManager.get_queue_key(0, plant.buildable_queue)
    _finish_structure(plant)
    TestHelper.assert_true(
        ProductionManager._waiting_for_placement.get(key, false),
        "fixture: the finished structure blocks the queue"
    )

    _gc.start_mission(MISSION_ID)

    TestHelper.assert_true(ProductionManager.start_production(0, plant), "a new order is taken")
    ProductionManager._process(0.5)
    TestHelper.assert_true(ProductionManager.get_progress(key) > 0.0, "and it is being built")
    ProductionManager.cancel_production(0, key, 0)
    _teardown(scene)


func test_no_refund_into_next_match() -> void:
    var scene := _start_first_match()
    if scene == null:
        return
    var opening: int = EconomyManager.get_balance(0)
    var plant := EntityFactory.get_entity_data("GDI_POWER_PLANT")
    _finish_structure(plant)
    TestHelper.assert_eq(
        EconomyManager.get_balance(0), opening - plant.cost, "fixture: the structure was paid"
    )

    _gc.start_mission(MISSION_ID)

    TestHelper.assert_eq(EconomyManager.get_balance(0), opening, "the match has its own credits")
    TestHelper.assert_true(
        not ProductionManager.cancel_ready_building(0, plant.id), "there is nothing to cancel"
    )
    TestHelper.assert_eq(EconomyManager.get_balance(0), opening, "and nothing is refunded")
    _teardown(scene)


## The old factories leave the tree during the swap. They must not find their orders any
## more, or they cancel them one by one and pay them back.
func test_running_production_ends_without_refund() -> void:
    var scene := _start_first_match()
    if scene == null:
        return
    var soldier := EntityFactory.get_entity_data("GDI_LIGHT_INFANTRY")
    var key := ProductionManager.get_queue_key(0, soldier.buildable_queue)
    var barracks := EntityFactory.get_entity_data("GDI_BARRACKS")
    var factory := EntityPlacer.place_entity(barracks, CellUtil.cell_to_world(Vector2i(20, 20)), 0)
    var factory_component := factory.get_node("FactoryComponent") as FactoryComponent
    factory_component.is_busy = true
    Cheats.no_prereqs = true
    Cheats.no_build_time = true
    ProductionManager.start_production(0, soldier)
    ProductionManager._process(0.1)
    Cheats.no_build_time = false
    TestHelper.assert_true(
        ProductionManager.is_ready_to_spawn(0, soldier.id), "fixture: one waits for the exit"
    )
    ProductionManager.start_production(0, soldier, 3)
    ProductionManager._process(0.5)
    TestHelper.assert_true(ProductionManager.get_progress(key) > 0.0, "fixture: one is in training")

    var ended: Array[String] = []
    var note := func(queue_key: String) -> void: ended.append(queue_key)
    ProductionManager.production_cancelled.connect(note)
    var payments := _payments_during(func() -> void: _gc.start_mission(MISSION_ID))
    ProductionManager.production_cancelled.disconnect(note)

    TestHelper.assert_eq(payments, [] as Array[String], "the swap pays nothing back")
    TestHelper.assert_eq(ended, [key] as Array[String], "the end is announced once per queue")
    TestHelper.assert_eq(ProductionManager.get_queue_items(key).size(), 0, "nobody is in training")
    TestHelper.assert_true(not ProductionManager.is_ready_to_spawn(0, soldier.id), "nobody waits")

    # A late report of the old factory finds the orders of the new match.
    EntityPlacer.place_entity(barracks, CellUtil.cell_to_world(Vector2i(20, 20)), 0)
    ProductionManager.start_production(0, soldier, 2)
    ProductionManager._process(0.5)
    var progress := ProductionManager.get_progress(key)
    TestHelper.assert_true(progress > 0.0, "fixture: the new match trains a soldier")
    payments = _payments_during(
        func() -> void:
            factory_component.factories_changed.emit()
            factory_component.became_free.emit()
    )
    TestHelper.assert_eq(payments, [] as Array[String], "the old factory cancels nothing")
    TestHelper.assert_eq(ProductionManager.get_queue_count(0, soldier), 2, "both orders stay")
    TestHelper.assert_eq(ProductionManager.get_progress(key), progress, "with their progress")
    ProductionManager.cancel_production(0, key, 0, 2)
    _teardown(scene)


## The next click on the map would otherwise build the structure of the last match.
func test_build_mode_does_not_survive_match_swap() -> void:
    var scene := _start_first_match()
    if scene == null:
        return
    var plant := EntityFactory.get_entity_data("GDI_POWER_PLANT")
    _finish_structure(plant)
    ProductionManager.place_ready_building(0, plant.id)
    TestHelper.assert_true(BuildingManager.is_build_mode, "fixture: it is being placed")

    _gc.start_mission(MISSION_ID)

    TestHelper.assert_true(not BuildingManager.is_build_mode, "build mode has ended")
    TestHelper.assert_true(BuildingManager.current_building_type == null, "nothing is selected")
    TestHelper.assert_true(not BuildingManager._preview.visible, "and no preview is shown")
    _teardown(scene)
