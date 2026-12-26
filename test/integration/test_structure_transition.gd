extends Node

# Deploy, undeploy and sale of a structure whose art has a DEPLOY clip (#438).
# The transition lasts GlobalRules.buildup_time: 0.06 min = 3.6 s = 108 ticks of
# the 30 Hz logic clock. The runner never reaches the end of a frame, so the
# deferred entity swap is called directly and a freed entity is one that is
# queued for deletion.

const YARD := "TEST_YARD"
const MCV := "TEST_MCV"
const BODY := "res://__transition_body__.tscn"
const CLIP := "res://__transition_clip__.tscn"
const TICKS := 108
const CLIP_SECONDS := 2.0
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
    BatchLoader._cache[BODY] = _scene("Body", false)
    BatchLoader._cache[CLIP] = _scene("Unfolding", true)

    var art := ArtData.new()
    art.id = YARD
    art.model_path = BODY
    if with_clip:
        var clip := AnimClipData.new()
        clip.role = AnimClipData.Role.DEPLOY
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


## Deploys an MCV onto ORIGIN through the deferred half of the deploy order and
## returns the structure.
func _deploy_yard(health_ratio := 1.0, selected := false) -> Node3D:
    var mcv := (
        _ef.spawn(
            MCV,
            {
                "world_pos": CellUtil.cell_to_world(ORIGIN + Vector2i(1, 1)),
                "player_id": _pid,
                "parent": _root
            }
        )
        as Node3D
    )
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
    var house := TriggerEngine.house_for_player(_pid)
    var trigger := {
        "id": "exists",
        "owner": house,
        "enabled": true,
        "tags": [{"id": "tag", "persistence": 2, "attach": "general"}],
        "events": [{"id": 32, "params": [YARD]}],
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
    TestHelper.assert_eq(_tech(), 0, "the yard no longer counts")
    TestHelper.assert_eq(_alive(house), 0, "nor for triggers")
    TestHelper.assert_eq(_balance(), 0, "an undeploy pays no refund")

    var data: EntityData = _ef.get_entity_data(MCV)
    deploy._do_undeploy(yard, yard.global_position, data, deploy._snapshot_entity(yard))
    TestHelper.assert_true(yard.is_queued_for_deletion(), "the yard leaves the world")
    var mcvs: Array[Node3D] = []
    for node: Node in World.spawn_container(World.Bucket.ENTITIES).get_children():
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == MCV:
            mcvs.append(node)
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
                    "at %d fps the sale commits on tick 108" % fps
                )
        TestHelper.assert_eq(_balance(), REFUND, "at %d fps the sale commits" % fps)
        MatchClock._accumulator = saved
        _teardown()


func test_length_follows_the_game_rules() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    var saved: float = rules.buildup_time
    rules.buildup_time = 0.02
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    _tick(35)
    TestHelper.assert_eq(_balance(), 0, "0.02 minutes is 36 ticks")
    _tick(1)
    TestHelper.assert_eq(_balance(), REFUND, "so the sale commits on tick 36")
    rules.buildup_time = saved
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


# --- Without a clip ----------------------------------------------------------


func test_without_a_clip_nothing_waits() -> void:
    _setup(false)
    var yard := _deploy_yard()
    TestHelper.assert_eq(_tech(), 1, "a deployed yard counts at once")
    TestHelper.assert_eq(PowerGrid.get_output(_pid), 100, "with power")
    TestHelper.assert_true(_shown(yard, "Body"), "and shows its body")
    var deploy := _deploy(yard)
    TestHelper.assert_true(deploy.execute_undeploy(yard), "it packs up at once")
    TestHelper.assert_eq(_tech(), 0, "and stops counting")
    yard.free()
    yard = _spawn_yard()
    TestHelper.assert_true(_bm.sell_building(yard), "a yard is sold at once")
    TestHelper.assert_eq(_balance(), REFUND, "with its refund")
    TestHelper.assert_true(yard.is_queued_for_deletion(), "and removed")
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
    player.advance(1.8)
    TestHelper.assert_true(
        absf(_clip_height(yard) - 5.0) < 0.01, "a 2 s clip is half done after 1.8 of 3.6 s"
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
    player.advance(1.8)
    TestHelper.assert_true(absf(_clip_height(yard) - 5.0) < 0.01, "down to half height")
    player.advance(10.0)
    TestHelper.assert_true(absf(_clip_height(yard)) < 0.01, "it rests packed until the commit")
    _tick(TICKS)
    TestHelper.assert_true(not _shown(yard, "Body"), "the body never flashes back")
    _teardown()


func test_sale_takes_over_from_the_placement_buildup() -> void:
    _setup()
    var buildup := AnimClipData.new()
    buildup.role = AnimClipData.Role.BUILDUP
    buildup.model_path = "res://__transition_buildup__.tscn"
    BatchLoader._cache[buildup.model_path] = _scene("Scaffold", true)
    (_ef.get_entity_data(YARD).art_data.animations as Array).append(buildup)
    var yard := _spawn_yard()
    var players := yard.find_children("*", "AnimationPlayer", true, false)
    (yard.get_node("ArtComponent") as ArtComponent).play_buildup()
    TestHelper.assert_true(_shown(yard, "Scaffold"), "the buildup plays")
    (players[1] as AnimationPlayer).advance(1.0)
    _bm.sell_building(yard)
    TestHelper.assert_true(not _shown(yard, "Scaffold"), "the sale ends it")
    for player: AnimationPlayer in players:
        player.advance(1.5)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard folds up")
    TestHelper.assert_true(not _shown(yard, "Body"), "without a flash of the body")
    BatchLoader._cache.erase(buildup.model_path)
    _teardown()


func test_other_clips_and_turrets_stay_hidden_while_folding_up() -> void:
    _setup()
    var art: ArtData = _ef.get_entity_data(YARD).art_data
    var paths := _add_clips(
        art, {"Door": AnimClipData.Role.DOOR, "UnderDoor": AnimClipData.Role.UNDER_DOOR}
    )
    var yard := _spawn_yard()
    var socket := SocketData.new()
    socket.id = "main"
    socket.placeholder_size = Vector3.ONE
    art.sockets = [socket]
    var turret := TurretComponent.new()
    yard.add_child(turret)
    turret.configure(_ef.get_entity_data(YARD))
    turret._physics_process(0.1)
    TestHelper.assert_true(_shown(yard, "Door"), "an idle yard shows its door")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "and its turret")

    _bm.sell_building(yard)
    turret._physics_process(0.1)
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
    var yard := _ef.create_entity(YARD) as Node3D
    var data: EntityData = _ef.get_entity_data(YARD).duplicate()
    data.art_data = data.art_data.duplicate()
    var socket := SocketData.new()
    socket.id = "main"
    socket.placeholder_size = Vector3.ONE
    data.art_data.sockets = [socket] as Array[SocketData]
    var turret := TurretComponent.new()
    yard.add_child(turret)
    turret.configure(data)
    # The order of EntityFactory.spawn: configure, start to unfold, enter the tree.
    StructureTransitionComponent.of(yard).begin_opening()
    _root.add_child(yard)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard unfolds")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "without its turret")
    _tick(TICKS)
    TestHelper.assert_true(_shown(yard, "Body"), "the yard is unfolded")
    TestHelper.assert_true(_shown(yard, "Socket_main"), "and its turret appears with the body")
    StructureTransitionComponent.of(yard).begin_closing()
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the yard folds up")
    TestHelper.assert_true(not _shown(yard, "Socket_main"), "and its turret goes with the body")
    _teardown()


func test_production_clip_waits_for_the_buildup() -> void:
    _setup()
    var paths := _add_clips(
        _ef.get_entity_data(YARD).art_data,
        {"Scaffold": AnimClipData.Role.BUILDUP, "Smoke": AnimClipData.Role.PRODUCTION}
    )
    var yard := _spawn_yard()
    (yard.get_node("ArtComponent") as ArtComponent).play_buildup()
    # A placed factory works from its first frame, so a unit can leave now.
    yard.get_node("FactoryComponent").exit_in_progress.emit()
    TestHelper.assert_true(_shown(yard, "Scaffold"), "the buildup plays")
    TestHelper.assert_true(not _shown(yard, "Smoke"), "the production clip is hidden under it")
    var scaffold := yard.find_child("Scaffold", true, false).get_parent()
    _clip_player(scaffold).advance(CLIP_SECONDS + 0.1)
    TestHelper.assert_true(not _shown(yard, "Scaffold"), "the buildup is over")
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
    _tick(81)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    art._on_batch_model_loaded(BODY)
    TestHelper.assert_true(_shown(yard, "Unfolding"), "the clip appears with the model")
    TestHelper.assert_true(not _shown(yard, "Body"), "the body still waits")
    TestHelper.assert_true(
        absf(_clip_height(yard) - 7.5) < 0.01, "at 81 of 108 ticks it stands at three quarters"
    )
    _tick(TICKS - 81)
    TestHelper.assert_true(_shown(yard, "Body"), "and it ends on time")
    _teardown()


func test_missing_clip_model_keeps_the_body() -> void:
    _setup()
    BatchLoader._cache.erase(CLIP)
    var yard := _spawn_yard()
    _bm.sell_building(yard)
    TestHelper.assert_true(_shown(yard, "Body"), "without the clip model the body stays")
    _tick(TICKS)
    TestHelper.assert_eq(_balance(), REFUND, "and the sale commits as usual")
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
    depot.release_all()
    rules.fog_of_war = saved[0]
    rules.shroud_enabled = saved[1]
    BoundsSystem.left_inset = saved[2]
    BoundsSystem.right_inset = saved[3]
    BoundsSystem.top_inset = saved[4]
    BoundsSystem.bottom_inset = saved[5]
    _teardown()
