extends Node

# Placement, deploy, undeploy and sale of a structure with a BUILDUP clip (#438).
# The clip lasts 2 s, which is 60 ticks of the 30 Hz logic clock. A placed
# structure is usable at once; the other three wait for the clip. Without a clip
# only a deploy waits, for 0.5 s = 15 ticks. The runner never reaches the end of a frame, so the
# deferred entity swap is called directly and a freed entity is one that is
# queued for deletion.

const YARD := "TEST_YARD"
const MCV := "TEST_MCV"
const BODY := "res://__transition_body__.tscn"
const CLIP := "res://__transition_clip__.tscn"
const CLIP_SECONDS := 2.0
const TICKS := 60
const SELL_SECONDS := 3.0
const SELL_TICKS := 90
const CLIPLESS_TICKS := 15
const ORIGIN := Vector2i(40, 40)
const COST := 2500
const REFUND := 1250

var _ef: Node = null
var _bm: Node = null
var _root: Node3D = null
var _pid: int = 0
var _saved: Dictionary = {}


func _scene(mesh_name: String, animated: bool) -> PackedScene:
    var root := Node3D.new()
    root.name = mesh_name + "Root"
    var mesh := MeshInstance3D.new()
    mesh.name = mesh_name
    mesh.mesh = BoxMesh.new()
    root.add_child(mesh)
    mesh.owner = root
    if animated:
        # The mesh rises from 0 to 10, so its height tells the clip position.
        var animation := Animation.new()
        animation.length = CLIP_SECONDS
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, NodePath(mesh_name))
        animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
        animation.position_track_insert_key(track, CLIP_SECONDS, Vector3(0, 10, 0))
        var library := AnimationLibrary.new()
        library.add_animation("unfold", animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _setup(with_clip := true) -> void:
    _pid = PlayerManager.get_local_player_id()
    var player := PlayerManager.get_player_data(_pid)
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": SpatialHash.instance._building_cells.duplicate(),
        "free": player.free_credits,
        "stored": player.stored_by_category.duplicate(),
    }
    _bm._buildings.clear()
    PrerequisiteSystem._player_buildings.clear()
    SpatialHash.instance._building_cells.clear()
    player.stored_by_category.clear()
    player.free_credits = 0
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    ArtComponent._clip_lengths.clear()
    BatchLoader._cache[BODY] = _scene("Body", false)
    BatchLoader._cache[CLIP] = _scene("Unfolding", true)

    var art := ArtData.new()
    art.id = YARD
    art.model_path = BODY
    if with_clip:
        var clip := AnimClipData.new()
        clip.role = AnimClipData.Role.BUILDUP
        clip.model_path = CLIP
        art.animations = [clip]
    var yard: EntityData = _ef.get_entity_data("GDI_CONSTRUCTION_YARD").duplicate()
    yard.id = YARD
    yard.undeploys_into = MCV
    yard.art_data = art
    yard.power = 100
    yard.exit_offset = Vector3(0, 0, 4)
    yard.radar = true
    var weapon := WeaponData.new()
    weapon.id = "TEST_GUN"
    weapon.damage = 1
    weapon.attack_range = 20.0
    yard.weapons = [weapon]
    var mcv: EntityData = _ef.get_entity_data("GDI_MCV").duplicate()
    mcv.id = MCV
    mcv.deploys_into = YARD
    _ef._entity_cache[YARD] = yard
    _ef._entity_cache[MCV] = mcv
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)


func _teardown() -> void:
    if is_instance_valid(_root):
        _root.free()
    _root = null
    for node: Node in World.spawn_container(World.Bucket.ENTITIES).get_children():
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id in [YARD, MCV]:
            node.free()
    _ef._entity_cache.erase(YARD)
    _ef._entity_cache.erase(MCV)
    BatchLoader._cache.erase(BODY)
    BatchLoader._cache.erase(CLIP)
    SelectionManager.deselect_all()
    var player := PlayerManager.get_player_data(_pid)
    player.free_credits = _saved["free"]
    player.stored_by_category = _saved["stored"]
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    SpatialHash.instance._building_cells = _saved["cells"]
    TriggerEngine.reset()


func _tick(count: int) -> void:
    for _i in count:
        MatchClock._advance_one_tick()


func _spawn_yard(origin := ORIGIN, player_id := -1, extra: Dictionary = {}) -> Node3D:
    var placement := {
        "world_pos": CellUtil.cell_origin_to_world(origin, Vector2i(3, 3)),
        "player_id": player_id if player_id >= 0 else _pid,
        "parent": _root,
    }
    placement.merge(extra)
    return _ef.spawn(YARD, placement) as Node3D


func _spawn_mcv() -> Node3D:
    var cell := ORIGIN + Vector2i(1, 1)
    var placement := {"world_pos": CellUtil.cell_to_world(cell), "player_id": _pid, "parent": _root}
    return _ef.spawn(MCV, placement) as Node3D


## Deploys an MCV onto ORIGIN through the deferred half of the deploy order and
## returns the structure.
func _deploy_yard(health_ratio := 1.0, selected := false) -> Node3D:
    var mcv := _spawn_mcv()
    var health := mcv.get_node("HealthComponent") as HealthComponent
    health.current_health = int(health.max_health * health_ratio)
    if selected:
        SelectionManager.add_entity(mcv.get_node("SelectComponent"))
    var deploy := _deploy(mcv)
    var snap := deploy._snapshot_entity(mcv)
    deploy._deselect_entity(mcv)
    deploy._do_deploy(mcv, ORIGIN, _ef.get_entity_data(YARD), snap)
    TestHelper.assert_true(mcv.is_queued_for_deletion(), "the MCV is replaced")
    mcv.free()
    return _bm.get_building_at_cell(ORIGIN)


## Runs the deferred half of the undeploy order.
func _swap_yard(yard: Node3D) -> void:
    var deploy := _deploy(yard)
    deploy._do_undeploy(
        yard, yard.global_position, _ef.get_entity_data(MCV), deploy._snapshot_entity(yard)
    )


func _spawned(id: String) -> Array[Node3D]:
    var found: Array[Node3D] = []
    for node: Node in World.spawn_container(World.Bucket.ENTITIES).get_children():
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == id and not node.is_queued_for_deletion():
            found.append(node)
    return found


## Places a yard on ORIGIN the way the sidebar does.
func _place_yard() -> Node3D:
    PlayerManager.get_player_data(_pid).free_credits = COST
    TestHelper.assert_true(
        _bm.place_building(_ef.get_entity_data(YARD), ORIGIN), "the yard is placed"
    )
    TestHelper.assert_eq(_balance(), 0, "and paid for")
    return _bm.get_building_at_cell(ORIGIN)


## Adds one clip per entry (mesh name -> role) and returns the model paths.
func _add_clips(art: ArtData, roles: Dictionary) -> Array[String]:
    var paths: Array[String] = []
    for mesh_name: String in roles:
        var clip := AnimClipData.new()
        clip.role = roles[mesh_name]
        clip.model_path = "res://__transition_%s__.tscn" % mesh_name
        BatchLoader._cache[clip.model_path] = _scene(mesh_name, true)
        art.animations.append(clip)
        paths.append(clip.model_path)
    return paths


## Gives yards that are created from now on a turret.
func _add_turret_socket() -> void:
    var socket := SocketData.new()
    socket.id = "main"
    socket.placeholder_size = Vector3.ONE
    _ef.get_entity_data(YARD).art_data.sockets = [socket] as Array[SocketData]


func _turret(yard: Node3D) -> TurretComponent:
    return yard.get_node("TurretComponent") as TurretComponent


func _deploy(entity: Node3D) -> DeployComponent:
    return entity.get_node("DeployComponent") as DeployComponent


func _health(entity: Node3D) -> HealthComponent:
    return entity.get_node("HealthComponent") as HealthComponent


func _balance() -> int:
    return EconomyManager.get_balance(_pid)


func _tech() -> int:
    return PrerequisiteSystem.get_build_count(_pid, YARD)


func _footprint_reserved() -> bool:
    for dx in 3:
        for dz in 3:
            if FoundationComponent.is_cell_buildable(ORIGIN + Vector2i(dx, dz)):
                return false
    return true


func _shown(scope: Node, node_name: String) -> bool:
    var node: Node = scope.find_child(node_name, true, false)
    if node == null:
        return false
    while node is Node3D:
        if not (node as Node3D).visible:
            return false
        node = node.get_parent()
    return true


func _clip_player(entity: Node) -> AnimationPlayer:
    return entity.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer


func _clip_height(entity: Node3D) -> float:
    return (entity.find_child("Unfolding", true, false) as Node3D).position.y


func _arm_exists_trigger() -> String:
    return _arm_trigger({"id": 32, "params": [YARD]})


func _arm_trigger(event: Dictionary) -> String:
    var house := TriggerEngine.house_for_player(_pid)
    var trigger := {
        "id": "watch",
        "owner": house,
        "enabled": true,
        "tags": [{"id": "tag", "persistence": 2, "attach": "general"}],
        "events": [event],
        "actions": [{"id": 11, "params": ["x"]}],
    }
    TestHelper.assert_true(TriggerEngine.arm([trigger]), "the trigger is armed")
    return house


func _alive(house: String) -> int:
    return int(TriggerEngine._alive.get(house, 0))


# --- Sale --------------------------------------------------------------------


func test_sale_commits_once_when_folded_up() -> void:
    _setup()
    var house := _arm_exists_trigger()
    var yard := _spawn_yard()
    var other := _spawn_yard(Vector2i(30, 30))
    for node: Node3D in [yard, other]:
        TriggerEngine.notify_built(house, YARD, node)
    var sold: Array = []
    var on_sold := func(node: Node3D, _data: EntityData) -> void: sold.append(node)
    _bm.building_sold.connect(on_sold)

    TestHelper.assert_true(_bm.sell_building(yard), "the sale is accepted")
    _tick(TICKS - 1)
    TestHelper.assert_eq(_balance(), 0, "no refund while the yard folds up")
    TestHelper.assert_eq(_tech(), 2, "it still counts as a building")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 200, "and gives power")
    TestHelper.assert_eq(_alive(house), 2, "triggers still count it")
    TestHelper.assert_true(_footprint_reserved(), "its cells stay reserved")
    var factories: Dictionary = ProductionManager._find_factories(_pid, "BuildingType")
    TestHelper.assert_eq(factories["count"], 2, "it keeps its production queue")
    TestHelper.assert_eq(factories["factory"], other, "but releases no unit")
    TestHelper.assert_true(not yard.is_queued_for_deletion(), "it is still there")
    TestHelper.assert_true(not _bm.sell_building(yard), "a second sale is refused")
    TestHelper.assert_true(
        not _deploy(yard).execute_undeploy(yard, Vector3(9, 0, 9)), "so is an undeploy"
    )

    _tick(1)
    TestHelper.assert_eq(_balance(), REFUND, "half the cost is refunded")
    TestHelper.assert_eq(_tech(), 1, "only the other yard counts")
    TestHelper.assert_eq(_alive(house), 1, "triggers drop it once")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "it leaves the world")
    TestHelper.assert_eq(sold, [yard], "the sale is announced once")

    _tick(TICKS * 2)
    TestHelper.assert_true(not _bm.sell_building(yard), "it cannot be sold again")
    _tick(TICKS * 2)
    TestHelper.assert_eq(_balance(), REFUND, "the refund is paid once")
    TestHelper.assert_eq(_tech(), 1, "the tech is removed once")
    _bm.building_sold.disconnect(on_sold)
    _teardown()


func test_destroyed_during_sale_pays_nothing() -> void:
    _setup()
    var house := _arm_exists_trigger()
    var yard := _spawn_yard()
    var other := _spawn_yard(Vector2i(30, 30))
    for node: Node3D in [yard, other]:
        TriggerEngine.notify_built(house, YARD, node)
    _bm.sell_building(yard)
    _tick(50)
    _health(yard).take_damage(300)
    TestHelper.assert_eq(_health(yard).current_health, 700, "it can be hit while it folds up")
    _health(yard).take_damage(5000)
    TestHelper.assert_true(yard.is_queued_for_deletion(), "and destroyed")
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), 0, "a destroyed yard pays no refund")
    TestHelper.assert_eq(_tech(), 1, "its tech is removed once")
    TestHelper.assert_eq(_alive(house), 1, "triggers drop it once")
    _teardown()


func test_sell_order_is_blocked_during_a_transition() -> void:
    _setup()
    var yard := _spawn_yard()
    var generator := SellOrderGenerator.new()
    var cursor := func() -> int:
        return generator.resolve(yard, ORIGIN, yard.global_position, {}).cursor
    TestHelper.assert_eq(cursor.call(), CursorState.Type.SELL, "an idle yard can be sold")
    _bm.sell_building(yard)
    TestHelper.assert_eq(cursor.call(), CursorState.Type.SELL_BLOCKED, "a folding one cannot")
    _teardown()


# --- Undeploy ----------------------------------------------------------------


func test_undeploy_swaps_when_folded_up() -> void:
    _setup()
    var house := _arm_exists_trigger()
    var yard := _spawn_yard()
    TriggerEngine.notify_built(house, YARD, yard)
    SelectionManager.add_entity(yard.get_node("SelectComponent"))
    var deploy := _deploy(yard)
    var destination := CellUtil.cell_to_world(Vector2i(35, 38))
    TestHelper.assert_true(deploy.execute_undeploy(yard, destination), "the order is accepted")
    _tick(TICKS - 1)
    TestHelper.assert_eq(_tech(), 1, "the yard counts until it is folded up")
    TestHelper.assert_eq(_alive(house), 1, "for triggers too")
    TestHelper.assert_true(_footprint_reserved(), "its cells stay reserved")
    TestHelper.assert_true(SelectionManager.selected_entities.size() == 1, "it stays selected")
    TestHelper.assert_true(deploy.is_transitioning(), "it reports the transition")
    TestHelper.assert_true(not _bm.sell_building(yard), "a sale is refused")
    TestHelper.assert_true(not deploy.execute_undeploy(yard, destination), "a repeat is refused")
    deploy.cancel_deploy()
    TestHelper.assert_true(deploy.is_transitioning(), "Stop does not cancel it")
    _health(yard).take_damage(600)

    _tick(1)
    _swap_yard(yard)
    TestHelper.assert_eq(_tech(), 0, "the yard no longer counts")
    TestHelper.assert_eq(_alive(house), 0, "nor for triggers")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 0, "nor for power")
    TestHelper.assert_eq(_balance(), 0, "an undeploy pays no refund")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the yard leaves the world")
    var mcvs := _spawned(MCV)
    TestHelper.assert_eq(mcvs.size(), 1, "one MCV takes its place")
    if mcvs.size() == 1:
        TestHelper.assert_true(
            is_equal_approx(_health(mcvs[0]).get_health_ratio(), 0.4),
            "it carries the damage taken while folding up"
        )
    _teardown()


func test_destroyed_during_undeploy_leaves_no_unit() -> void:
    _setup()
    var yard := _spawn_yard()
    _spawn_yard(Vector2i(30, 30))
    var deploy := _deploy(yard)
    deploy.execute_undeploy(yard)
    _tick(TICKS - 1)
    _health(yard).take_damage(5000)
    _tick(TICKS)
    TestHelper.assert_eq(_tech(), 1, "only the destroyed yard is removed, once")
    TestHelper.assert_true(
        deploy._state == DeployComponent.DeployState.TRANSFORMING, "the swap was pending"
    )
    TestHelper.assert_true(_bm._find_building_index(yard) < 0, "it is out of the registry")
    _teardown()


## The swap runs at the end of the frame, so the yard can still die before it.
func test_destroyed_in_the_frame_of_the_swap_leaves_no_unit() -> void:
    for with_clip: bool in [true, false]:
        for dies: bool in [false, true]:
            var label := "clip %s, dies %s" % [with_clip, dies]
            _setup(with_clip)
            var house := _arm_trigger({"id": 48, "params": []})
            var yard := _spawn_yard()
            TriggerEngine.notify_built(house, YARD, yard)
            var lost: Array = []
            var on_lost := func(node: Node3D, _data: EntityData) -> void: lost.append(node)
            var texts: Array = []
            var on_text := func(text: String) -> void: texts.append(text)
            _bm.building_destroyed.connect(on_lost)
            TriggerEngine.text_requested.connect(on_text)
            _deploy(yard).execute_undeploy(yard, CellUtil.cell_to_world(Vector2i(35, 38)))
            if with_clip:
                _tick(TICKS)
            if dies:
                _health(yard).kill()
            _swap_yard(yard)
            _tick(1)
            _bm.building_destroyed.disconnect(on_lost)
            TriggerEngine.text_requested.disconnect(on_text)
            TestHelper.assert_eq(_spawned(MCV).size(), 0 if dies else 1, "%s: MCVs" % label)
            TestHelper.assert_true(yard.is_queued_for_deletion(), "%s: the yard is gone" % label)
            TestHelper.assert_eq(_tech(), 0, "%s: so is its tech" % label)
            TestHelper.assert_eq(_alive(house), 0, "%s: triggers drop it once" % label)
            TestHelper.assert_eq(lost.size(), 1 if dies else 0, "%s: destroyed or not" % label)
            TestHelper.assert_eq(texts, ["x"] if dies else [], "%s: for triggers too" % label)
            _teardown()


func test_sale_in_the_frame_of_the_swap_wins() -> void:
    _setup(false)
    var yard := _spawn_yard()
    _deploy(yard).execute_undeploy(yard, Vector3(9, 0, 9))
    TestHelper.assert_true(_bm.sell_building(yard), "the yard is sold before the swap")
    _swap_yard(yard)
    TestHelper.assert_eq(_balance(), REFUND, "the refund is paid")
    TestHelper.assert_eq(_spawned(MCV).size(), 0, "and no MCV appears")
    TestHelper.assert_eq(_tech(), 0, "the tech is removed once")
    _teardown()


## A match change detaches the old world before the end of the frame.
func test_world_removed_in_the_frame_of_the_swap_leaves_nothing() -> void:
    _setup(false)
    var yard := _spawn_yard()
    var mcv := _spawn_mcv()
    var yard_deploy := _deploy(yard)
    var yard_snap := yard_deploy._snapshot_entity(yard)
    var mcv_snap := _deploy(mcv)._snapshot_entity(mcv)
    var position := yard.global_position
    _root.get_parent().remove_child(_root)
    yard_deploy._do_undeploy(yard, position, _ef.get_entity_data(MCV), yard_snap)
    _deploy(mcv)._do_deploy(mcv, Vector2i(30, 30), _ef.get_entity_data(YARD), mcv_snap)
    TestHelper.assert_eq(_spawned(MCV).size(), 0, "no MCV reaches the next match")
    TestHelper.assert_eq(_spawned(YARD).size(), 0, "and no yard")
    _teardown()


func test_sale_during_the_undeploy_turn_wins() -> void:
    _setup()
    var yard := _spawn_yard()
    var deploy := _deploy(yard)
    deploy.undeploy_rotation = 90.0
    deploy.execute_undeploy(yard, Vector3(9, 0, 9))
    TestHelper.assert_true(deploy.is_transitioning(), "the yard turns first")
    TestHelper.assert_true(_bm.sell_building(yard), "a sale is accepted during the turn")
    for _i in 100:
        deploy._process(0.1)
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), REFUND, "the refund is paid")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the yard is gone")
    TestHelper.assert_eq(
        deploy._state, DeployComponent.DeployState.IDLE, "and no unit swap is pending"
    )
    _teardown()


# --- Deploy ------------------------------------------------------------------


func test_deployed_structure_works_when_unfolded() -> void:
    _setup()
    var yard := _deploy_yard(0.5, true)
    TestHelper.assert_true(yard != null, "the yard is on the map")
    if yard == null:
        _teardown()
        return
    var deploy := _deploy(yard)
    _tick(TICKS - 1)
    var factory: Dictionary = ProductionManager._find_factories(_pid, "BuildingType")
    TestHelper.assert_eq(_tech(), 0, "no tech while it unfolds")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 0, "no power")
    TestHelper.assert_eq(RadarSystem.get_online_count(_pid), 0, "no radar")
    TestHelper.assert_eq(factory["count"], 0, "no factory")
    TestHelper.assert_true(_footprint_reserved(), "its cells are reserved")
    TestHelper.assert_true(not _bm.sell_building(yard), "it cannot be sold")
    TestHelper.assert_true(not deploy.execute_undeploy(yard), "or packed up")
    TestHelper.assert_eq(SelectionManager.selected_entities.size(), 1, "it is selected")
    TestHelper.assert_eq(_health(yard).current_health, 500, "it carries the unit's health")

    _tick(1)
    factory = ProductionManager._find_factories(_pid, "BuildingType")
    TestHelper.assert_eq(_tech(), 1, "tech arrives when it is unfolded")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "with power")
    TestHelper.assert_eq(RadarSystem.get_online_count(_pid), 1, "radar")
    TestHelper.assert_eq(factory["factory"], yard, "and production")
    TestHelper.assert_true(not deploy.is_transitioning(), "it takes orders")
    _tick(TICKS * 2)
    TestHelper.assert_eq(_tech(), 1, "tech is granted once")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "power too")
    TestHelper.assert_true(_bm.sell_building(yard), "and it can be sold")
    _teardown()


func test_destroyed_while_unfolding_keeps_the_other_yard() -> void:
    _setup()
    _spawn_yard(Vector2i(30, 30))
    var yard := _deploy_yard()
    _tick(50)
    _health(yard).take_damage(5000)
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the unfolding yard is destroyed")
    _tick(TICKS)
    TestHelper.assert_eq(_tech(), 1, "the tech of the other yard is untouched")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "and its power")
    TestHelper.assert_eq(_bm.get_all_buildings().size(), 1, "one yard is registered")
    _teardown()


func test_mcv_destroyed_in_the_frame_of_the_swap_leaves_no_yard() -> void:
    for with_clip: bool in [true, false]:
        _setup(with_clip)
        var mcv := _spawn_mcv()
        var deploy := _deploy(mcv)
        var snap := deploy._snapshot_entity(mcv)
        _health(mcv).kill()
        TestHelper.assert_true(mcv.is_queued_for_deletion(), "the MCV is destroyed")
        deploy._do_deploy(mcv, ORIGIN, _ef.get_entity_data(YARD), snap)
        TestHelper.assert_eq(_spawned(YARD).size(), 0, "clip %s: no yard appears" % with_clip)
        TestHelper.assert_true(not _footprint_reserved(), "and no cell is reserved")
        _teardown()


func test_unfolding_structure_holds_fire() -> void:
    _setup()
    var yard := _deploy_yard()
    var combat := yard.get_node("CombatComponent") as CombatComponent
    var shots: Array = []
    combat.weapon_fired.connect(func(w: WeaponData, _t: Node3D) -> void: shots.append(w))
    yard.rotation.y = 0.0
    var fire := func() -> void:
        combat.set_ground_target(yard.global_position + Vector3(0, 0, -6), true)
        for _i in 200:
            combat._physics_process(0.1)
    fire.call()
    TestHelper.assert_eq(shots.size(), 0, "no shot while it unfolds")
    _tick(TICKS)
    fire.call()
    TestHelper.assert_true(shots.size() > 0, "it fires when it is unfolded")
    _teardown()


# --- Clock and lifetime ------------------------------------------------------


func test_length_does_not_depend_on_the_frame_rate() -> void:
    for fps: int in [7, 30, 144]:
        _setup()
        var yard := _spawn_yard()
        var saved := MatchClock._accumulator
        MatchClock._accumulator = 0.0
        _bm.sell_building(yard)
        var start: int = MatchClock.frame
        TestHelper.assert_eq(_balance(), 0, "the sale does not commit at once")
        while _balance() == 0 and MatchClock.frame < start + 1000:
            var before: int = MatchClock.frame
            MatchClock._process(1.0 / fps)
            if _balance() > 0:
                TestHelper.assert_true(
                    before < start + TICKS and MatchClock.frame >= start + TICKS,
                    "at %d fps the sale commits on tick 60" % fps
                )
        TestHelper.assert_eq(_balance(), REFUND, "at %d fps the sale commits" % fps)
        MatchClock._accumulator = saved
        _teardown()


func test_length_is_the_length_of_the_clip() -> void:
    # speed_scale -> ticks a 2 s clip takes at 30 ticks per second.
    var cases := {0.5: 120, 1.0: 60, 2.0: 30, 3.0: 20}
    for speed: float in cases:
        var ticks: int = cases[speed]
        _setup()
        var art: ArtData = _ef.get_entity_data(YARD).art_data
        art.animations[0].speed_scale = speed
        var yard := _deploy_yard()
        _tick(ticks - 1)
        TestHelper.assert_eq(_tech(), 0, "at speed %s the yard still unfolds" % speed)
        _tick(1)
        TestHelper.assert_eq(_tech(), 1, "at speed %s it is usable on tick %d" % [speed, ticks])
        _bm.sell_building(yard)
        _tick(ticks - 1)
        TestHelper.assert_eq(_balance(), 0, "at speed %s the sale waits as long" % speed)
        _tick(1)
        TestHelper.assert_eq(_balance(), REFUND, "at speed %s it commits then" % speed)
        _teardown()


func test_length_is_that_of_the_named_animation() -> void:
    _setup()
    var entry: AnimClipData = _ef.get_entity_data(YARD).art_data.animations[0]
    entry.clip_name = "unfold"
    var root := (BatchLoader._cache[CLIP] as PackedScene).instantiate()
    var player := root.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
    var other := Animation.new()
    other.length = 9.0
    # Listed before "unfold", so it is the player's first animation.
    player.get_animation_library("").add_animation("a_wave", other)
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    BatchLoader._cache[CLIP] = scene
    _deploy_yard()
    _tick(TICKS - 1)
    TestHelper.assert_eq(_tech(), 0, "the yard unfolds for the length of its clip")
    _tick(1)
    TestHelper.assert_eq(_tech(), 1, "and not for that of another animation in the file")
    _teardown()


func test_match_clock_reset_does_not_strand_a_structure() -> void:
    _setup()
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    _tick(50)
    var frame: int = MatchClock.frame
    MatchClock.reset()
    _tick(TICKS - 50)
    TestHelper.assert_eq(_balance(), REFUND, "the sale still commits")
    MatchClock.frame = frame
    _teardown()


func test_world_removed_during_transitions() -> void:
    _setup()
    var sold := _spawn_yard()
    _bm.sell_building(sold)
    var opening := _spawn_yard(Vector2i(30, 30), _pid, {"opening": true})
    TestHelper.assert_true(_deploy(opening).is_transitioning(), "a yard is unfolding")
    _tick(50)
    # MissionBoot clears the registry, detaches the old world, then frees it.
    _bm.clear_registry()
    PrerequisiteSystem.reset_for_match()
    _root.get_parent().remove_child(_root)
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), 0, "no refund reaches the next match")
    TestHelper.assert_eq(_tech(), 0, "and no tech")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 0, "and no power")
    _root.free()
    _tick(TICKS)
    _teardown()


func test_blackout_does_not_stop_the_transition() -> void:
    _setup()
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    (yard.get_node("PowerComponent") as PowerComponent).set_online(false)
    TestHelper.assert_true(_clip_player(yard).is_playing(), "the clip keeps playing")
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), REFUND, "and the sale commits")
    _teardown()


# --- Placement ---------------------------------------------------------------


func test_placed_structure_is_usable_at_once() -> void:
    _setup()
    var yard := _place_yard()
    if yard == null:
        _teardown()
        return
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the buildup plays")
    TestHelper.assert_true(not _shown(yard, "Body"), "in place of the body")
    TestHelper.assert_eq(_tech(), 1, "its tech counts from the first tick")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "with power")
    TestHelper.assert_eq(RadarSystem.get_online_count(_pid), 1, "radar")
    var factory: Dictionary = ProductionManager._find_factories(_pid, "BuildingType")
    TestHelper.assert_eq(factory["factory"], yard, "and production")
    TestHelper.assert_true(not _deploy(yard).is_transitioning(), "it takes orders")
    _clip_player(yard).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(_shown(yard, "Body"), "the body follows the clip")
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "which is gone")
    TestHelper.assert_eq(_tech(), 1, "the tech is granted once")
    _teardown()


func test_placed_structure_without_a_clip_just_appears() -> void:
    _setup(false)
    var yard := _place_yard()
    TestHelper.assert_true(yard != null and _shown(yard, "Body"), "the body shows at once")
    TestHelper.assert_eq(_tech(), 1, "and the yard counts")
    _teardown()


# --- Without a clip ----------------------------------------------------------


func test_deploy_without_a_clip_takes_half_a_second() -> void:
    _setup(false)
    _add_turret_socket()
    var yard := _deploy_yard()
    TestHelper.assert_true(_shown(yard, "Body"), "it stands there in its normal look")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "with its turret")
    _tick(CLIPLESS_TICKS - 1)
    TestHelper.assert_true(_shown(yard, "Body"), "all the time")
    TestHelper.assert_eq(_tech(), 0, "without tech")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 0, "or power")
    TestHelper.assert_true(not _bm.sell_building(yard), "and cannot be sold")
    TestHelper.assert_true(not _deploy(yard).execute_undeploy(yard), "or packed up")
    _tick(1)
    TestHelper.assert_eq(_tech(), 1, "after 15 ticks it counts")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "with power")
    TestHelper.assert_true(_shown(yard, "Body"), "and looks the same")
    TestHelper.assert_true(_bm.sell_building(yard), "it is sold")
    TestHelper.assert_eq(_balance(), REFUND, "at once")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "and removed")
    _teardown()


func test_clipless_deploy_time_is_a_game_rule() -> void:
    _setup(false)
    var rules := GlobalRules.get_current()
    var saved: float = rules.clipless_deploy_time
    rules.clipless_deploy_time = 1.0
    _deploy_yard()
    _tick(29)
    TestHelper.assert_eq(_tech(), 0, "1 second is 30 ticks")
    _tick(1)
    TestHelper.assert_eq(_tech(), 1, "so the yard is usable on tick 30")
    rules.clipless_deploy_time = saved
    _teardown()


func test_sale_and_undeploy_without_a_clip_are_instant() -> void:
    _setup(false)
    var yard := _spawn_yard()
    TestHelper.assert_true(_deploy(yard).execute_undeploy(yard), "it packs up")
    _swap_yard(yard)
    TestHelper.assert_eq(_tech(), 0, "and stops counting at once")
    TestHelper.assert_eq(_spawned(MCV).size(), 1, "with an MCV in its place")
    yard.free()
    yard = _spawn_yard()
    TestHelper.assert_true(_bm.sell_building(yard), "a yard is sold")
    TestHelper.assert_eq(_balance(), REFUND, "with its refund at once")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "and removed")
    TestHelper.assert_true(not _bm.sell_building(yard), "it cannot be sold twice")
    _teardown()


func test_structure_without_a_clip_carries_no_transition() -> void:
    _setup(false)
    var yard := _spawn_yard()
    TestHelper.assert_true(StructureTransitionComponent.of(yard) == null, "none without a clip")
    var wall := _ef.create_entity("GDI_WALL") as Node3D
    TestHelper.assert_true(wall != null, "the wall exists")
    if wall:
        TestHelper.assert_true(StructureTransitionComponent.of(wall) == null, "or on a wall")
        wall.free()
    _teardown()
    _setup()
    yard = _spawn_yard()
    TestHelper.assert_true(StructureTransitionComponent.of(yard) != null, "one with a clip")
    _teardown()


## Every way in which a listed clip cannot play counts as no clip.
func test_unusable_clip_counts_as_no_clip() -> void:
    for problem: String in ["missing file", "no such animation", "no animation", "speed 0"]:
        _setup()
        var entry: AnimClipData = _ef.get_entity_data(YARD).art_data.animations[0]
        match problem:
            "missing file":
                BatchLoader._cache.erase(CLIP)
            "no such animation":
                entry.clip_name = "typo"
            "no animation":
                BatchLoader._cache[CLIP] = _scene("Unfolding", false)
            "speed 0":
                entry.speed_scale = 0.0
        var yard := _deploy_yard()
        TestHelper.assert_true(_shown(yard, "Body"), "%s: the body shows" % problem)
        TestHelper.assert_true(not _shown(yard, "Unfolding"), "%s: not the clip" % problem)
        _tick(CLIPLESS_TICKS - 1)
        TestHelper.assert_eq(_tech(), 0, "%s: the deploy takes 15 ticks" % problem)
        _tick(1)
        TestHelper.assert_eq(_tech(), 1, "%s: then the yard is usable" % problem)
        TestHelper.assert_true(_bm.sell_building(yard), "%s: it is sold" % problem)
        TestHelper.assert_eq(_balance(), REFUND, "%s: at once" % problem)
        _teardown()


func test_structure_from_the_map_is_complete() -> void:
    _setup()
    var yard := _spawn_yard()
    TestHelper.assert_eq(_tech(), 1, "a yard placed by the map counts at once")
    TestHelper.assert_true(_shown(yard, "Body"), "and shows its body")
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "without the clip")
    _teardown()


# --- Visuals -----------------------------------------------------------------


func test_clip_plays_forward_when_deployed() -> void:
    _setup()
    var yard := _deploy_yard(0.3)
    TestHelper.assert_true(not _shown(yard, "Body"), "the body is hidden while it unfolds")
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the clip shows in its place")
    TestHelper.assert_true(is_equal_approx(_clip_height(yard), 0.0), "from the packed pose")
    var player := _clip_player(yard)
    player.advance(1.0)
    TestHelper.assert_true(
        absf(_clip_height(yard) - 5.0) < 0.01, "a 2 s clip is half done after 1 s"
    )
    _health(yard).take_damage(1)
    TestHelper.assert_true(not _shown(yard, "Body"), "damage does not show the body early")
    _tick(TICKS)
    TestHelper.assert_true(_shown(yard, "Body"), "the body appears when it is unfolded")
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "and the clip is gone")
    _teardown()


func test_clip_plays_backward_when_sold() -> void:
    _setup()
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    TestHelper.assert_true(not _shown(yard, "Body"), "the body is hidden while it folds up")
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the clip shows in its place")
    TestHelper.assert_true(absf(_clip_height(yard) - 10.0) < 0.01, "from the complete pose")
    var player := _clip_player(yard)
    player.advance(1.0)
    TestHelper.assert_true(absf(_clip_height(yard) - 5.0) < 0.01, "down to half height")
    player.advance(10.0)
    TestHelper.assert_true(absf(_clip_height(yard)) < 0.01, "it rests packed until the commit")
    _tick(TICKS)
    TestHelper.assert_true(not _shown(yard, "Body"), "the body never flashes back")
    _teardown()


func test_sale_takes_over_from_the_placement_buildup() -> void:
    _setup()
    var yard := _place_yard()
    var player := _clip_player(yard)
    player.advance(0.5)
    TestHelper.assert_true(absf(_clip_height(yard) - 2.5) < 0.01, "the buildup plays")
    TestHelper.assert_true(_bm.sell_building(yard), "a yard can be sold while it builds up")
    TestHelper.assert_true(absf(_clip_height(yard) - 10.0) < 0.01, "it folds up as a whole")
    _tick(TICKS - 1)
    player.advance(CLIP_SECONDS + 0.5)
    TestHelper.assert_true(absf(_clip_height(yard)) < 0.01, "to the packed pose")
    TestHelper.assert_true(not _shown(yard, "Body"), "the end of the clip shows no body")
    TestHelper.assert_true(_shown(yard, "Unfolding"), "and leaves the clip")
    TestHelper.assert_eq(_balance(), 0, "the sale takes the whole clip")
    _tick(1)
    TestHelper.assert_eq(_balance(), REFUND, "then it commits")
    TestHelper.assert_eq(_tech(), 0, "and the tech goes")
    _teardown()


func test_late_model_starts_the_placement_buildup() -> void:
    _setup()
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var yard := _place_yard()
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    (yard.get_node("ArtComponent") as ArtComponent)._on_batch_model_loaded(BODY)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the buildup starts with the model")
    TestHelper.assert_true(not _shown(yard, "Body"), "in place of the body")
    _clip_player(yard).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(_shown(yard, "Body"), "which follows it")
    _teardown()


func test_undeploy_takes_over_from_the_placement_buildup() -> void:
    _setup()
    var yard := _place_yard()
    var player := _clip_player(yard)
    player.advance(0.5)
    TestHelper.assert_true(_deploy(yard).execute_undeploy(yard), "it can pack up at once")
    player.advance(CLIP_SECONDS + 0.5)
    TestHelper.assert_true(not _shown(yard, "Body"), "without a flash of the body")
    _tick(TICKS - 1)
    TestHelper.assert_eq(_tech(), 1, "it counts until it is folded up")
    _tick(1)
    _swap_yard(yard)
    TestHelper.assert_eq(_tech(), 0, "and not after")
    _teardown()


func test_deployed_yard_is_sold_in_its_first_usable_tick() -> void:
    _setup()
    var yard := _deploy_yard()
    TestHelper.assert_true(not _bm.sell_building(yard), "not while it unfolds")
    _tick(TICKS)
    TestHelper.assert_true(_bm.sell_building(yard), "but as soon as it is usable")
    TestHelper.assert_true(absf(_clip_height(yard) - 10.0) < 0.01, "from the complete pose")
    TestHelper.assert_true(not _shown(yard, "Body"), "with the clip in place of the body")
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), REFUND, "with one refund")
    TestHelper.assert_eq(_tech(), 0, "and no tech left")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "power goes with the freed yard")
    yard.free()
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 0, "and does not stay behind")
    _teardown()


func test_other_clips_and_turrets_stay_hidden_while_folding_up() -> void:
    _setup()
    var art: ArtData = _ef.get_entity_data(YARD).art_data
    var paths := _add_clips(
        art, {"Door": AnimClipData.Role.DOOR, "UnderDoor": AnimClipData.Role.UNDER_DOOR}
    )
    _add_turret_socket()
    var yard := _spawn_yard()
    TestHelper.assert_true(_shown(yard, "Door"), "an idle yard shows its door")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "and its turret")

    _bm.sell_building(yard)
    _turret(yard)._physics_process(0.1)
    TestHelper.assert_true(not _shown(yard, "Door"), "the sale hides the door")
    # A unit that was produced before the sale is still on its way out.
    yard.get_node("ExitComponent").unit_spawned.emit(null)
    yard.get_node("ExitComponent").exit_completed.emit()
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard folds up")
    TestHelper.assert_true(not _shown(yard, "Door"), "a closing door does not show")
    TestHelper.assert_true(not _shown(yard, "UnderDoor"), "or the clip under the door")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "or its turret")
    for path: String in paths:
        BatchLoader._cache.erase(path)
    _teardown()


## No physics tick runs here: a frame can be drawn before the next one.
func test_turret_follows_the_transition_at_once() -> void:
    _setup()
    _add_turret_socket()
    var yard := _ef.create_entity(YARD) as Node3D
    # The order of EntityFactory.spawn: configure, start to unfold, enter the tree.
    StructureTransitionComponent.of(yard).begin_opening()
    _root.add_child(yard)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard unfolds")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "without its turret")
    _tick(TICKS)
    TestHelper.assert_true(_shown(yard, "Body"), "the yard is unfolded")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "and its turret appears with the body")
    StructureTransitionComponent.fold_up(yard, func() -> void: pass)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard folds up")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "and its turret goes with the body")
    _teardown()


## Also without a physics tick in between. The turret works meanwhile.
func test_turret_is_hidden_during_the_placement_buildup() -> void:
    _setup()
    _add_turret_socket()
    var yard := _spawn_yard()
    TestHelper.assert_true(_shown(yard, "Socket_main"), "a complete yard shows its turret")
    (yard.get_node("ArtComponent") as ArtComponent).play_buildup()
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the buildup plays")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "without the turret on top")
    _turret(yard)._physics_process(0.1)
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "a physics tick keeps it hidden")
    _clip_player(yard).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(_shown(yard, "Body"), "the buildup is over")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "the turret returns with the body")

    (yard.get_node("ArtComponent") as ArtComponent).play_buildup()
    _bm.sell_building(yard)
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "a sale keeps it hidden")
    _clip_player(yard).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "until the yard is gone")
    _teardown()


func test_placed_structure_does_not_wait_for_a_clip_that_never_ends() -> void:
    for speed: float in [0.0, -1.0]:
        _setup()
        _ef.get_entity_data(YARD).art_data.animations[0].speed_scale = speed
        var yard := _place_yard()
        _clip_player(yard).advance(CLIP_SECONDS + 0.1)
        TestHelper.assert_true(_shown(yard, "Body"), "speed %s: the yard shows" % speed)
        TestHelper.assert_true(not _shown(yard, "Unfolding"), "speed %s: not the clip" % speed)
        _teardown()


func test_production_clip_waits_for_the_buildup() -> void:
    _setup()
    # Only a factory of units shows this clip while one leaves; a yard's is its crane (#729).
    _ef.get_entity_data(YARD).factory = "VehicleType"
    var paths := _add_clips(
        _ef.get_entity_data(YARD).art_data, {"Smoke": AnimClipData.Role.PRODUCTION}
    )
    var yard := _spawn_yard()
    (yard.get_node("ArtComponent") as ArtComponent).play_buildup()
    # A placed factory works from its first frame, so a unit can leave now.
    yard.get_node("FactoryComponent").exit_in_progress.emit()
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the buildup plays")
    TestHelper.assert_true(not _shown(yard, "Smoke"), "the production clip is hidden under it")
    _clip_player(yard).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "the buildup is over")
    TestHelper.assert_true(_shown(yard, "Smoke"), "the running production clip appears")
    yard.get_node("ExitComponent").exit_completed.emit()
    TestHelper.assert_true(not _shown(yard, "Smoke"), "and goes when the unit is out")
    for path: String in paths:
        BatchLoader._cache.erase(path)
    _teardown()


func test_model_that_loads_late_joins_the_transition() -> void:
    _setup()
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var yard := _deploy_yard()
    var art := yard.get_node("ArtComponent") as ArtComponent
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "nothing is loaded yet")
    _tick(45)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    art._on_batch_model_loaded(BODY)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the clip appears with the model")
    TestHelper.assert_true(not _shown(yard, "Body"), "the body still waits")
    TestHelper.assert_true(
        absf(_clip_height(yard) - 7.5) < 0.01, "at 45 of 60 ticks it stands at three quarters"
    )
    _tick(TICKS - 45)
    TestHelper.assert_true(_shown(yard, "Body"), "and it ends on time")
    _teardown()


func test_folding_up_under_fog_is_not_revealed() -> void:
    _check_folding_up_under_fog(ORIGIN + Vector2i(1, 1), 6)


func test_folding_up_under_fog_when_only_a_corner_was_seen() -> void:
    _check_folding_up_under_fog(ORIGIN - Vector2i(1, 1), 2)


func _look_from(cell: Vector2i, radius: int) -> int:
    var key: int = ShroudSystem.register_revealer(_pid, cell, radius, 0.0, true)
    ShroudSystem.resolve_dirty()
    return key


func _stop_looking(key: int) -> void:
    ShroudSystem.unregister_revealer(_pid, key)
    ShroudSystem.resolve_dirty()


func _check_folding_up_under_fog(eye: Vector2i, radius: int) -> void:
    _setup()
    var rules := GlobalRules.get_current()
    var saved := [
        rules.fog_of_war,
        rules.shroud_enabled,
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset,
    ]
    rules.fog_of_war = true
    rules.shroud_enabled = true
    BoundsSystem.left_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.x)
    BoundsSystem.right_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.y)
    BoundsSystem.top_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.z)
    BoundsSystem.bottom_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.w)
    TerrainSystem.init_grid(50, 50)
    var depot := GhostDepot.get_instance()
    var enemy := 1 if _pid == 0 else 0
    TestHelper.assert_true(PlayerManager.is_enemy(_pid, enemy), "the owner is an enemy")
    var yard := _spawn_yard(ORIGIN, enemy)
    var yard_id := yard.get_instance_id()
    _stop_looking(_look_from(eye, radius))
    TestHelper.assert_true(depot.has_ghost(yard), "the enemy yard is a fog ghost")
    TestHelper.assert_true(_shown(depot, "Body"), "that shows its body")

    _deploy(yard).execute_undeploy(yard)
    TestHelper.assert_true(_deploy(yard).is_transitioning(), "it packs up under fog")
    TestHelper.assert_true(_shown(depot, "Body"), "the ghost does not change")
    TestHelper.assert_true(not _shown(yard, "Unfolding"), "the clip is not visible")
    _stop_looking(_look_from(ORIGIN - Vector2i(10, 10), 1))
    TestHelper.assert_true(_shown(depot, "Body"), "scouting elsewhere does not change it")

    var key := _look_from(eye, radius)
    TestHelper.assert_true(not _shown(yard, "Body"), "a look reveals that it packs up")
    TestHelper.assert_true(_shown(yard, "Unfolding"), "with the clip")
    _stop_looking(key)
    _tick(TICKS)
    _swap_yard(yard)
    TestHelper.assert_true(depot._entries.has(yard_id), "the ghost outlives the swap")
    yard.free()
    _stop_looking(_look_from(eye, radius))
    TestHelper.assert_true(not depot._entries.has(yard_id), "until the player looks again")
    for visual in depot.get_children():
        if visual.is_queued_for_deletion():
            visual.free()
    depot.release_all()
    rules.fog_of_war = saved[0]
    rules.shroud_enabled = saved[1]
    BoundsSystem.left_inset = saved[2]
    BoundsSystem.right_inset = saved[3]
    BoundsSystem.top_inset = saved[4]
    BoundsSystem.bottom_inset = saved[5]
    _teardown()


# --- Own clip for the sale ---------------------------------------------------


## Gives the art a SELL clip in the same model file as the BUILDUP clip. It lasts 3 s
## and moves the mesh from 20 to 29, so the height also tells which clip runs.
func _setup_sell_clip(with_buildup := true) -> void:
    _setup()
    var root := (BatchLoader._cache[CLIP] as PackedScene).instantiate()
    var animation := Animation.new()
    animation.length = SELL_SECONDS
    var track := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(track, NodePath("Unfolding"))
    animation.position_track_insert_key(track, 0.0, Vector3(0, 20, 0))
    animation.position_track_insert_key(track, SELL_SECONDS, Vector3(0, 29, 0))
    _clip_player(root).get_animation_library("").add_animation("demolish", animation)
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    BatchLoader._cache[CLIP] = scene
    var art: ArtData = _ef.get_entity_data(YARD).art_data
    art.animations[0].clip_name = "unfold"
    var sell := AnimClipData.new()
    sell.role = AnimClipData.Role.SELL
    sell.model_path = CLIP
    sell.clip_name = "demolish"
    if with_buildup:
        art.animations.append(sell)
    else:
        art.animations = [sell]


func _sell_entry() -> AnimClipData:
    return _ef.get_entity_data(YARD).art_data.first_clip(AnimClipData.Role.SELL)


## The player of the one clip on display, or null when there is none.
func _cover_player(yard: Node3D) -> AnimationPlayer:
    var found: Array[AnimationPlayer] = []
    for player: AnimationPlayer in yard.find_children("*", "AnimationPlayer", true, false):
        if (player.get_parent() as Node3D).is_visible_in_tree():
            found.append(player)
    TestHelper.assert_true(found.size() <= 1, "at most one clip shows at a time")
    return found[0] if found.size() == 1 else null


func _assert_cover(yard: Node3D, height: float, msg: String) -> void:
    var player := _cover_player(yard)
    TestHelper.assert_true(player != null, "%s: a clip shows" % msg)
    if player:
        var got := (player.get_node("../Unfolding") as Node3D).position.y
        TestHelper.assert_true(absf(got - height) < 0.01, "%s: at %s, not %s" % [msg, height, got])
    TestHelper.assert_true(not _shown(yard, "Body"), "%s: in place of the body" % msg)


## Checks that a running sale commits on tick `ticks` and not before.
func _assert_sale_takes(ticks: int, msg: String) -> void:
    _tick(ticks - 1)
    TestHelper.assert_eq(_balance(), 0, "%s: no refund before the end" % msg)
    TestHelper.assert_eq(_tech(), 1, "%s: it still counts" % msg)
    _tick(1)
    TestHelper.assert_eq(_balance(), REFUND, "%s: then the refund" % msg)
    TestHelper.assert_eq(_tech(), 0, "%s: and the tech goes" % msg)


func test_sale_plays_its_own_clip_forward() -> void:
    _setup_sell_clip()
    var yard := _spawn_yard()
    TestHelper.assert_true(_cover_player(yard) == null, "no clip shows at rest")
    TestHelper.assert_true(_shown(yard, "Body"), "but the body")
    TestHelper.assert_true(_bm.sell_building(yard), "the sale is accepted")
    _assert_cover(yard, 20.0, "from the first frame")
    var player := _cover_player(yard)
    if player:
        player.advance(1.0)
        _assert_cover(yard, 23.0, "after 1 s")
        player.advance(10.0)
        _assert_cover(yard, 29.0, "until the commit")
    TestHelper.assert_true(not _bm.sell_building(yard), "a second sale is refused")
    TestHelper.assert_true(not _deploy(yard).execute_undeploy(yard), "so is an undeploy")
    _assert_sale_takes(SELL_TICKS, "sale")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the yard leaves the world")
    TestHelper.assert_true(not _shown(yard, "Body"), "without a flash of the body")
    _teardown()


## The lights and fans of a yard are ACTIVE clips, its crane is a PRODUCTION clip.
func test_nothing_else_shows_through_the_sell_clip() -> void:
    _setup_sell_clip()
    var paths := _add_clips(
        _ef.get_entity_data(YARD).art_data,
        {"Fans": AnimClipData.Role.ACTIVE, "Crane": AnimClipData.Role.PRODUCTION}
    )
    var yard := _spawn_yard()
    var art := yard.get_node("ArtComponent") as ArtComponent
    TestHelper.assert_true(art.play_clip(AnimClipData.Role.PRODUCTION, "", true), "the crane works")
    TestHelper.assert_true(_shown(yard, "Fans"), "the fans show before the sale")
    TestHelper.assert_true(_shown(yard, "Crane"), "and so does the crane")
    _bm.sell_building(yard)
    var power := yard.get_node("PowerComponent") as PowerComponent
    var changes: Dictionary[String, Callable] = {
        "at the start": func() -> void: pass,
        "when damaged": func() -> void: _health(yard).take_damage(_health(yard).max_health * 3 / 4),
        "in a blackout": power.set_online.bind(false),
        "with power again": power.set_online.bind(true),
    }
    for moment: String in changes:
        changes[moment].call()
        # Also checks that no second clip shows.
        var player := _cover_player(yard)
        TestHelper.assert_true(player != null and player.is_playing(), "%s: it plays" % moment)
        TestHelper.assert_true(not _shown(yard, "Fans"), "%s: no fans" % moment)
        TestHelper.assert_true(not _shown(yard, "Crane"), "%s: no crane" % moment)
        TestHelper.assert_true(not _shown(yard, "Body"), "%s: no body" % moment)
    _assert_sale_takes(SELL_TICKS, "after all that")
    for path: String in paths:
        BatchLoader._cache.erase(path)
    _teardown()


func test_destroyed_during_the_sell_clip_pays_nothing() -> void:
    _setup_sell_clip()
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    _tick(SELL_TICKS - 1)
    _health(yard).take_damage(5000)
    TestHelper.assert_true(yard.is_queued_for_deletion(), "it can be destroyed until the end")
    _tick(SELL_TICKS)
    TestHelper.assert_eq(_balance(), 0, "and pays no refund then")
    _teardown()


func test_undeploy_ignores_the_sell_clip() -> void:
    _setup_sell_clip()
    var yard := _spawn_yard()
    var closed: Array[bool] = []
    StructureTransitionComponent.of(yard).closed.connect(func() -> void: closed.append(true))
    TestHelper.assert_true(_deploy(yard).execute_undeploy(yard), "it packs up")
    _assert_cover(yard, 10.0, "from the complete pose")
    var player := _cover_player(yard)
    if player:
        player.advance(1.5)
        _assert_cover(yard, 2.5, "backward")
    _tick(TICKS - 1)
    TestHelper.assert_eq(closed.size(), 0, "not folded up yet")
    _tick(1)
    TestHelper.assert_eq(closed.size(), 1, "after the length of the BUILDUP clip")
    _swap_yard(yard)
    TestHelper.assert_eq(_spawned(MCV).size(), 1, "an MCV takes its place")
    _teardown()


func test_deployed_yard_with_a_sell_clip() -> void:
    _setup_sell_clip()
    var yard := _deploy_yard()
    _assert_cover(yard, 0.0, "it unfolds with the BUILDUP clip")
    _tick(TICKS - 1)
    TestHelper.assert_eq(_tech(), 0, "for its length")
    _tick(1)
    TestHelper.assert_eq(_tech(), 1, "then it is usable")
    TestHelper.assert_true(_shown(yard, "Body"), "and shows its body")
    _bm.sell_building(yard)
    _assert_cover(yard, 20.0, "the sale uses the SELL clip")
    _assert_sale_takes(SELL_TICKS, "deployed yard")
    _teardown()


func test_sell_clip_takes_over_from_the_placement_buildup() -> void:
    _setup_sell_clip()
    var yard := _place_yard()
    var buildup := _cover_player(yard)
    TestHelper.assert_true(buildup != null, "the buildup plays")
    if buildup:
        buildup.advance(0.5)
        _assert_cover(yard, 2.5, "the buildup")
        TestHelper.assert_true(_bm.sell_building(yard), "it can be sold meanwhile")
        _assert_cover(yard, 20.0, "the sale")
        buildup.advance(CLIP_SECONDS + 0.5)
        _assert_cover(yard, 20.0, "past the end of the buildup")
        _assert_sale_takes(SELL_TICKS, "interrupted buildup")
    _teardown()


func test_structure_with_only_a_sell_clip() -> void:
    _setup_sell_clip(false)
    var yard := _place_yard()
    TestHelper.assert_true(_shown(yard, "Body"), "a placed yard just appears")
    _bm.sell_building(yard)
    _assert_cover(yard, 20.0, "its sale has the clip")
    _assert_sale_takes(SELL_TICKS, "only a SELL clip")
    _teardown()

    _setup_sell_clip(false)
    yard = _spawn_yard()
    TestHelper.assert_true(_deploy(yard).execute_undeploy(yard), "it packs up")
    TestHelper.assert_true(_cover_player(yard) == null, "without a clip")
    _swap_yard(yard)
    TestHelper.assert_eq(_spawned(MCV).size(), 1, "and at once")
    _teardown()

    _setup_sell_clip(false)
    yard = _deploy_yard()
    TestHelper.assert_true(_shown(yard, "Body"), "a deployed yard stands there at once")
    _tick(CLIPLESS_TICKS - 1)
    TestHelper.assert_eq(_tech(), 0, "but takes the time of one without a clip")
    _tick(1)
    TestHelper.assert_eq(_tech(), 1, "to be usable")
    _teardown()


func test_unusable_sell_clip_counts_as_none() -> void:
    for problem: String in ["missing file", "no such animation", "speed 0"]:
        for with_buildup: bool in [true, false]:
            var msg := "%s, BUILDUP clip %s" % [problem, with_buildup]
            _setup_sell_clip(with_buildup)
            match problem:
                "missing file":
                    _sell_entry().model_path = "res://__no_such_sell_clip__.tscn"
                "no such animation":
                    _sell_entry().clip_name = "typo"
                "speed 0":
                    _sell_entry().speed_scale = 0.0
            var yard := _spawn_yard()
            TestHelper.assert_true(_bm.sell_building(yard), "%s: it is sold" % msg)
            if with_buildup:
                _assert_cover(yard, 10.0, msg)
                _assert_sale_takes(TICKS, msg)
            else:
                TestHelper.assert_eq(_balance(), REFUND, "%s: at once" % msg)
            _teardown()


func test_sell_clip_has_its_own_speed() -> void:
    _setup_sell_clip()
    _sell_entry().speed_scale = 2.0
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    _assert_sale_takes(45, "3 s at double speed")
    _teardown()


func test_model_that_loads_late_joins_the_sell_clip() -> void:
    _setup_sell_clip()
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var yard := _spawn_yard()
    TestHelper.assert_true(_bm.sell_building(yard), "it is sold before its model is there")
    TestHelper.assert_true(_cover_player(yard) == null, "nothing is loaded yet")
    _tick(30)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    (yard.get_node("ArtComponent") as ArtComponent)._on_batch_model_loaded(BODY)
    _assert_cover(yard, 23.0, "at 30 of 90 ticks")
    _assert_sale_takes(SELL_TICKS - 30, "late model")
    _teardown()


func test_model_of_the_sell_clip_is_loaded_ahead() -> void:
    _setup_sell_clip()
    _sell_entry().model_path = "res://__sell_model__.tscn"
    var art: ArtData = _ef.get_entity_data(YARD).art_data
    TestHelper.assert_eq(
        EntityModels.of_art(art, EntityData.EntityType.BUILDING),
        [BODY, CLIP, "res://__sell_model__.tscn"] as Array[String],
        "the list of models has it"
    )
    _teardown()
