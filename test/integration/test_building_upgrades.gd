extends Node

# Building upgrades (issue #416): an upgrade is placed on a structure of the same
# owner, gives it power or a weapon, and shares whatever happens to it. Expected
# numbers follow the original rules: output is the sum of host and upgrades, a sale
# takes out one upgrade at a time for half its price, a lost host pays nothing.

const EditorSaveLoad: GDScript = preload("res://scripts/editor/EditorSaveLoad.gd")
const SIDEBAR_SCENE: PackedScene = preload("res://scenes/ui/Sidebar.tscn")
const PLANT := "TEST_UP_PLANT"
const TOWER := "TEST_UP_TOWER"
const TURBINE := "TEST_UP_TURBINE"
const GUN := "TEST_UP_GUN"
const TARGET := "TEST_UP_TARGET"
const BODY := "res://__upgrade_body__.tscn"
const DAMAGED := "res://__upgrade_damaged__.tscn"
const ROTOR := "res://__upgrade_rotor__.tscn"
const BARREL := "res://__upgrade_barrel__.tscn"
const PLANT_CELL := Vector2i(40, 40)
const TOWER_CELL := Vector2i(45, 40)
const FIRST := Vector3(1.0, 0.5, 1.0)
const SECOND := Vector3(-1.0, 0.5, 1.0)
const MOUNT := Vector3(0.0, 2.0, 0.0)
const PIVOT := Vector3(0.0, 0.5, 0.0)
const TURBINE_COST := 100
const GUN_COST := 151
const STEP: float = 1.0 / 60.0
const RED := Color8(200, 30, 10)
const BLUE := Color8(10, 40, 220)

var _ef: Node = null
var _bm: Node = null
var _root: Node3D = null
var _saved: Dictionary = {}
var _muzzles: Array[Vector3] = []


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


# --- Fixtures ----------------------------------------------------------------


## A mesh `mesh_name`; with a clip, its height tells the clip position.
func _scene(mesh_name: String, offset := Vector3.ZERO, clip := "") -> PackedScene:
    var root := Node3D.new()
    root.name = mesh_name + "Root"
    root.position = offset
    var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
    image.fill(Color(0.9, 0.9, 0.9, 0.5))
    var material := StandardMaterial3D.new()
    material.albedo_texture = ImageTexture.create_from_image(image)
    material.emission_enabled = true
    material.emission_energy_multiplier = 2.0
    var mesh := MeshInstance3D.new()
    mesh.name = mesh_name
    mesh.mesh = BoxMesh.new()
    (mesh.mesh as BoxMesh).material = material
    root.add_child(mesh)
    mesh.owner = root
    if not clip.is_empty():
        var animation := Animation.new()
        animation.length = 1.0
        var track := animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(track, NodePath(mesh_name))
        animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
        animation.position_track_insert_key(track, 1.0, Vector3(0, 10, 0))
        var library := AnimationLibrary.new()
        library.add_animation(clip, animation)
        var player := AnimationPlayer.new()
        player.add_animation_library("", library)
        root.add_child(player)
        player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _structure(id: String, foundation: Vector2i, model: String) -> EntityData:
    var data := EntityData.new()
    data.id = id
    data.entity_type = EntityData.EntityType.BUILDING
    data.strength = 100
    data.foundation = foundation
    data.height = 2.0
    data.owner = PackedStringArray(["GDI"])
    data.buildable_queue = "BuildingType"
    data.art_data = ArtData.new()
    data.art_data.id = id
    data.art_data.is_remappable = true
    data.art_data.model_path = model
    _ef._entity_cache[id] = data
    return data


func _data(id: String) -> EntityData:
    return _ef.get_entity_data(id) as EntityData


func _setup(credits := 1000) -> void:
    var rules := GlobalRules.get_current()
    var pid: int = PlayerManager.get_local_player_id()
    _saved = {
        "fog": rules.fog_of_war,
        "shroud": rules.shroud_enabled,
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": SpatialHash.instance._building_cells.duplicate(),
        "ready": ProductionManager._ready_to_place.duplicate(true),
        "waiting": ProductionManager._waiting_for_placement.duplicate(),
        "pid": pid,
        "insets":
        [
            BoundsSystem.left_inset,
            BoundsSystem.right_inset,
            BoundsSystem.top_inset,
            BoundsSystem.bottom_inset,
        ],
    }
    # Other suites leave insets behind that put the test cells outside the map.
    BoundsSystem.apply_saved_bounds({})
    rules.fog_of_war = false
    rules.shroud_enabled = false
    _bm._buildings.clear()
    PrerequisiteSystem._player_buildings.clear()
    SpatialHash.instance._building_cells.clear()
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    PlayerManager.get_player_data(0).color = RED
    PlayerManager.get_player_data(1).color = BLUE
    PlayerManager.get_player_data(0).team_id = 0
    PlayerManager.get_player_data(1).team_id = 1
    PlayerManager.get_player_data(0).stored_by_category.clear()
    PlayerManager.get_player_data(0).free_credits = credits
    BatchLoader._cache[BODY] = _scene("Body", Vector3(0, 0.3, 0))
    BatchLoader._cache[DAMAGED] = _scene("Damaged", Vector3(0.2, 0, 0))
    BatchLoader._cache[ROTOR] = _scene("Rotor", Vector3.ZERO, "spin")
    BatchLoader._cache[BARREL] = _scene("Barrel")

    var plant := _structure(PLANT, Vector2i(2, 2), BODY)
    plant.power = 100
    plant.cost = 300
    plant.upgrade_slots = 2
    plant.art_data.damaged_model_path = DAMAGED
    plant.art_data.power_up1_loc = FIRST
    plant.art_data.power_up2_loc = SECOND
    var tower := _structure(TOWER, Vector2i(1, 1), BODY)
    tower.cost = 200
    tower.upgrade_slots = 1
    tower.rotation_speed = 180.0
    tower.art_data.power_up1_loc = MOUNT
    var turbine := _structure(TURBINE, Vector2i(1, 1), ROTOR)
    turbine.strength = 0
    turbine.power = 50
    turbine.cost = TURBINE_COST
    turbine.powers_up_building = PLANT
    var gun := _structure(GUN, Vector2i(1, 1), "")
    gun.strength = 0
    gun.power = -20
    gun.cost = GUN_COST
    gun.powers_up_building = TOWER
    var weapon := WeaponData.new()
    weapon.id = GUN
    weapon.damage = 5
    weapon.rate_of_fire = 120.0
    weapon.attack_range = 8.0
    weapon.warhead = "SA"
    weapon.projectile = "Cannon"
    var weapons: Array[WeaponData] = [weapon]
    gun.weapons = weapons
    var socket := SocketData.new()
    socket.id = "main"
    socket.pivot.origin = PIVOT
    socket.model_path = BARREL
    var sockets: Array[SocketData] = [socket]
    gun.art_data.sockets = sockets
    _structure(TARGET, Vector2i(1, 1), BODY)

    _root = Node3D.new()
    _tree().root.add_child(_root)
    _muzzles.clear()
    _tree().node_added.connect(_on_node_added)


func _teardown() -> void:
    _tree().node_added.disconnect(_on_node_added)
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    for entity in _root.get_children():
        _bm.unregister_building_entity(entity as Node3D)
    _root.free()
    _root = null
    if _saved.has("layers"):
        _ef.set_game_entities(_saved["entities"])
        _ef._data_sets = _saved["layers"]
    for id: String in [PLANT, TOWER, TURBINE, GUN, TARGET]:
        _ef._entity_cache.erase(id)
    for path: String in [BODY, DAMAGED, ROTOR, BARREL]:
        BatchLoader._cache.erase(path)
    _bm.exiting_build_mode = false
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _saved["fog"]
    rules.shroud_enabled = _saved["shroud"]
    _bm._buildings = _saved["buildings"]
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    SpatialHash.instance._building_cells = _saved["cells"]
    ProductionManager._ready_to_place = _saved["ready"]
    ProductionManager._waiting_for_placement = _saved["waiting"]
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    PlayerManager._local_player_id = _saved["pid"]
    BoundsSystem.left_inset = _saved["insets"][0]
    BoundsSystem.right_inset = _saved["insets"][1]
    BoundsSystem.top_inset = _saved["insets"][2]
    BoundsSystem.bottom_inset = _saved["insets"][3]


func _on_node_added(node: Node) -> void:
    if node is ProjectileController:
        _muzzles.append((node as ProjectileController)._spawn_origin)


func _spawn(id: String, cell: Vector2i, player_id := 0) -> Node3D:
    var pos := CellUtil.cell_origin_to_world(cell, _data(id).foundation)
    return _ef.spawn(id, {"world_pos": pos, "player_id": player_id, "parent": _root}) as Node3D


func _place(id: String, cell: Vector2i) -> bool:
    return _bm.place_building(_data(id), cell)


func _installed(host: Node3D) -> Array:
    return UpgradeHostComponent.of(host).get_upgrades().map(
        func(u: EntityData) -> String: return u.id
    )


func _credits() -> int:
    return EconomyManager.get_balance(0)


func _set_health(entity: Node3D, health: int) -> void:
    (entity.get_node("HealthComponent") as HealthComponent).current_health = health


func _health(entity: Node3D) -> int:
    return (entity.get_node("HealthComponent") as HealthComponent).current_health


func _meshes(scope: Node, mesh_name: String) -> Array[Node]:
    return scope.find_children(mesh_name, "MeshInstance3D", true, false)


func _color(mesh: Node) -> String:
    var value: Variant = (mesh as MeshInstance3D).get_instance_shader_parameter("team_color")
    return "unset" if value == null else "%06x" % (int(value) - 1)


## One physics tick in engine order: guard, combat, then the turret.
func _tick(entity: Node3D, seconds := STEP) -> void:
    for component: String in ["GuardComponent", "CombatComponent", "TurretComponent"]:
        if entity.has_node(component):
            entity.get_node(component)._physics_process(seconds)


# --- Placement ---------------------------------------------------------------


func test_upgrade_goes_into_its_host_and_is_no_entity() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    var entities := _root.get_child_count()
    var cells: Dictionary = SpatialHash.instance._building_cells.duplicate()
    TestHelper.assert_true(not cells.is_empty(), "the host occupies its cells")
    # Every cell of the footprint is a valid click.
    for offset: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
        TestHelper.assert_true(
            _bm.can_place(_data(TURBINE), PLANT_CELL + offset), "valid on cell %s" % offset
        )
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL + Vector2i(1, 1)), "placed")
    TestHelper.assert_eq(_installed(plant), [TURBINE], "the host has it")
    TestHelper.assert_eq(_credits(), 1000 - TURBINE_COST, "charged once")
    TestHelper.assert_eq(_root.get_child_count(), entities, "no new entity")
    TestHelper.assert_eq(_bm.get_all_buildings().size(), 1, "no new structure")
    TestHelper.assert_eq(SpatialHash.instance._building_cells, cells, "same occupied cells")
    _teardown()


func test_upgrade_is_refused_without_a_fitting_host() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    var tower := _spawn(TOWER, TOWER_CELL)
    var enemy := _spawn(PLANT, PLANT_CELL + Vector2i(0, 5), 1)
    TestHelper.assert_true(_bm.can_place(_data(TURBINE), PLANT_CELL), "valid on the own plant")
    for cheat: bool in [false, true]:
        Cheats.place_anywhere = cheat
        for cell: Vector2i in [
            PLANT_CELL + Vector2i(2, 0),
            PLANT_CELL - Vector2i(1, 0),
            TOWER_CELL,
            PLANT_CELL + Vector2i(0, 5),
            Vector2i(-3, -3)
        ]:
            TestHelper.assert_true(not _bm.can_place(_data(TURBINE), cell), "invalid %s" % cell)
            TestHelper.assert_true(not _place(TURBINE, cell), "refused at %s" % cell)
    TestHelper.assert_eq(_root.get_child_count(), 3, "nothing was put on the map")
    for host: Node3D in [plant, tower, enemy]:
        TestHelper.assert_eq(_installed(host), [], "nor into a host")
    TestHelper.assert_eq(_credits(), 1000, "nor charged")
    _teardown()


func test_full_host_takes_no_more() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    var tower := _spawn(TOWER, TOWER_CELL)
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "first")
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "second")
    TestHelper.assert_true(not _place(TURBINE, PLANT_CELL), "no third")
    TestHelper.assert_true(_place(GUN, TOWER_CELL), "one weapon")
    TestHelper.assert_true(not _place(GUN, TOWER_CELL), "no second weapon")
    TestHelper.assert_eq(_installed(plant).size(), 2, "two turbines")
    TestHelper.assert_eq(_installed(tower).size(), 1, "one gun")
    TestHelper.assert_eq(_credits(), 1000 - 2 * TURBINE_COST - GUN_COST, "paid for three")
    _teardown()


func test_host_that_is_dead_or_folds_up_takes_none() -> void:
    _setup()
    # The rotor's one second clip serves as the buildup of the plant.
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.BUILDUP
    clip.model_path = ROTOR
    var clips: Array[AnimClipData] = [clip]
    _data(PLANT).art_data.animations = clips
    ArtComponent._clip_lengths.clear()
    var plant := _spawn(PLANT, PLANT_CELL)
    TestHelper.assert_true(_bm.can_place(_data(TURBINE), PLANT_CELL), "valid at first")
    _set_health(plant, 0)
    TestHelper.assert_true(not _bm.can_place(_data(TURBINE), PLANT_CELL), "not on a dead one")
    _set_health(plant, 100)
    TestHelper.assert_true(_bm.can_place(_data(TURBINE), PLANT_CELL), "valid again")
    TestHelper.assert_true(_bm.sell_building(plant), "the sale starts")
    TestHelper.assert_true(StructureTransitionComponent.is_active_on(plant), "it folds up")
    TestHelper.assert_true(not _place(TURBINE, PLANT_CELL), "not while it folds up")
    TestHelper.assert_eq(_credits(), 1000, "nothing is charged")
    _teardown()


func test_unaffordable_upgrade_is_refused_but_a_produced_one_is_paid() -> void:
    _setup(TURBINE_COST - 1)
    var plant := _spawn(PLANT, PLANT_CELL)
    TestHelper.assert_true(not _place(TURBINE, PLANT_CELL), "too expensive")
    TestHelper.assert_eq(_installed(plant), [], "not installed")
    ProductionManager._ready_to_place[0] = [{"data": _data(TURBINE)}]
    TestHelper.assert_true(
        ProductionManager.is_ready_to_place(0, TURBINE), "production has finished one"
    )
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "that one can be placed")
    TestHelper.assert_eq(_credits(), TURBINE_COST - 1, "without paying again")
    TestHelper.assert_true(not ProductionManager.is_ready_to_place(0, TURBINE), "and is used up")
    _teardown()


func test_installing_repairs_the_host() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    _set_health(plant, 20)
    _place(TURBINE, PLANT_CELL)
    TestHelper.assert_eq(_health(plant), 100, "full health")
    _set_health(plant, 30)
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "second")
    TestHelper.assert_true(not _place(TURBINE, PLANT_CELL), "no third")
    _set_health(plant, 40)
    TestHelper.assert_true(not _place(TURBINE, PLANT_CELL), "a refused one")
    TestHelper.assert_eq(_health(plant), 40, "repairs nothing")
    _teardown()


# --- Sidebar -----------------------------------------------------------------


## The words on the cameo of `id` once the sidebar has done its pending refresh, or
## null when it has no such cameo.
func _cameo_text(sidebar: Control, id: String) -> Variant:
    if sidebar._grid_dirty:
        sidebar._refresh_grid()
    for button: Button in sidebar._cameo_buttons:
        if button.get_meta("entity_id") == id:
            var labels := button.find_children("*", "Label", true, false)
            return " ".join(labels.map(func(label: Label) -> String: return label.text))
    return null


## A sidebar with the shipped Vulcan cannon finished for the tower that is returned.
func _finish_vulcan(sidebar: Control) -> Node3D:
    PrerequisiteSystem.register_building(0, _data("GDI_CONSTRUCTION_YARD"))
    PrerequisiteSystem.register_building(0, _data("GDI_BARRACKS"))
    var tower := _spawn("GDI_COMPONENT_TOWER", TOWER_CELL)
    _root.add_child(sidebar)
    var vulcan := _data("GDI_VULCAN_CANNON")
    TestHelper.assert_true(ProductionManager.start_production(0, vulcan), "it can be built")
    ProductionManager._complete_item(ProductionManager.get_queue_key(0, vulcan.buildable_queue), 0)
    TestHelper.assert_eq(_credits(), 850, "and is paid")
    TestHelper.assert_true(
        str(_cameo_text(sidebar, vulcan.id)).contains("Ready"), "its cameo says so"
    )
    return tower


func test_cameo_is_no_longer_ready_after_the_upgrade_is_placed() -> void:
    _setup()
    var sidebar := SIDEBAR_SCENE.instantiate() as Control
    var tower := _finish_vulcan(sidebar)
    ProductionManager.place_ready_building(0, "GDI_VULCAN_CANNON")
    var preview := _bm._building_preview as Node3D
    _cameo_text(sidebar, "GDI_VULCAN_CANNON")
    TestHelper.assert_true(_place("GDI_VULCAN_CANNON", TOWER_CELL), "placed")
    _bm.exit_build_mode()
    preview.free()
    TestHelper.assert_eq(_installed(tower), ["GDI_VULCAN_CANNON"], "on the tower")
    var text: Variant = _cameo_text(sidebar, "GDI_VULCAN_CANNON")
    TestHelper.assert_true(text != null, "another one can be built")
    TestHelper.assert_true(not str(text).contains("Ready"), "but is not ready: %s" % text)
    _teardown()


func test_finished_upgrade_can_be_cancelled_after_the_last_host_is_lost() -> void:
    _setup()
    var sidebar := SIDEBAR_SCENE.instantiate() as Control
    var tower := _finish_vulcan(sidebar)
    var vulcan := _data("GDI_VULCAN_CANNON")
    (tower.get_node("HealthComponent") as HealthComponent).take_damage(9999)
    TestHelper.assert_true(not PrerequisiteSystem.can_build(0, vulcan), "no new one")
    # Without its cameo the paid upgrade is lost, and it blocks the construction yard.
    TestHelper.assert_true(_cameo_text(sidebar, vulcan.id) != null, "the paid one keeps its cameo")
    ProductionManager.handle_cameo_click(0, vulcan, MOUSE_BUTTON_RIGHT, false)
    TestHelper.assert_eq(_credits(), 1000, "a right click pays it back")
    TestHelper.assert_eq(_cameo_text(sidebar, vulcan.id), null, "and removes the cameo")
    _teardown()


func test_upgrade_in_production_keeps_its_cameo_without_a_host() -> void:
    _setup()
    var sidebar := SIDEBAR_SCENE.instantiate() as Control
    PrerequisiteSystem.register_building(0, _data("GDI_CONSTRUCTION_YARD"))
    PrerequisiteSystem.register_building(0, _data("GDI_BARRACKS"))
    var tower := _spawn("GDI_COMPONENT_TOWER", TOWER_CELL)
    _root.add_child(sidebar)
    var vulcan := _data("GDI_VULCAN_CANNON")
    TestHelper.assert_true(ProductionManager.start_production(0, vulcan), "in production")
    (tower.get_node("HealthComponent") as HealthComponent).take_damage(9999)
    TestHelper.assert_true(_cameo_text(sidebar, vulcan.id) != null, "it keeps its cameo")
    TestHelper.assert_eq(_cameo_text(sidebar, "GDI_SAM_UPGRADE"), null, "unlike the others")
    ProductionManager.cancel_production(
        0, ProductionManager.get_queue_key(0, vulcan.buildable_queue), 0
    )
    TestHelper.assert_eq(_cameo_text(sidebar, vulcan.id), null, "until it is cancelled")
    _teardown()


# --- Pointer -----------------------------------------------------------------


func _camera_at(point: Vector3) -> Camera3D:
    var camera := Camera3D.new()
    _root.add_child(camera)
    camera.look_at_from_position(point + Vector3(0, 20, 20), point)
    return camera


func test_pointer_on_the_host_picks_it_and_marks_only_hosts() -> void:
    _setup()
    var tower := _spawn(TOWER, TOWER_CELL)
    _data(TOWER).height = 6.0
    var plant := _spawn(PLANT, PLANT_CELL)
    # The top of a tall host covers ground that lies cells behind it.
    var top := tower.global_position + Vector3(0, 5.5, 0)
    var camera := _camera_at(top)
    var screen := camera.unproject_position(top)
    TestHelper.assert_eq(
        _bm.pointed_origin(_data(GUN), camera, screen), TOWER_CELL, "the top belongs to the tower"
    )
    TestHelper.assert_true(
        _bm.pointed_origin(_data(TOWER), camera, screen) != TOWER_CELL,
        "a normal structure still goes by the ground"
    )
    TestHelper.assert_eq(
        _bm.upgrade_position_at(_data(GUN), TOWER_CELL),
        tower.global_position + MOUNT,
        "shown where it will sit"
    )
    TestHelper.assert_eq(_bm.upgrade_position_at(_data(GUN), PLANT_CELL), null, "not on a plant")

    var white: Array[Vector2i] = _bm._white_cells_in_bounds(_data(TURBINE))
    white.sort()
    TestHelper.assert_eq(
        white,
        [
            PLANT_CELL,
            PLANT_CELL + Vector2i(0, 1),
            PLANT_CELL + Vector2i(1, 0),
            PLANT_CELL + Vector2i(1, 1)
        ],
        "only the plant is marked"
    )
    _bm.current_building_type = _data(TURBINE)
    TestHelper.assert_eq(
        _bm._resolve_highlight_cell_state(PLANT_CELL),
        PlacementGridOverlay.CellState.FREE,
        "green on the plant"
    )
    TestHelper.assert_eq(
        _bm._resolve_highlight_cell_state(PLANT_CELL + Vector2i(2, 0)),
        PlacementGridOverlay.CellState.BLOCKED,
        "red beside it"
    )
    _bm.current_building_type = null
    _place(TURBINE, PLANT_CELL)
    TestHelper.assert_eq(
        _bm.upgrade_position_at(_data(TURBINE), PLANT_CELL),
        plant.global_position + SECOND,
        "the next one goes into the second slot"
    )
    _teardown()


func test_pointer_does_not_find_an_unseen_enemy_structure() -> void:
    for owner_id: int in [0, 1]:
        _setup()
        var plant := _spawn(PLANT, PLANT_CELL, owner_id)
        _data(PLANT).height = 6.0
        # The ground behind the top of the plant is cells away from it.
        var top := plant.global_position + Vector3(0, 5.5, 0)
        var camera := _camera_at(top)
        var origin: Variant = _bm.pointed_origin(
            _data(TURBINE), camera, camera.unproject_position(top)
        )
        TestHelper.assert_eq(
            origin == PLANT_CELL, owner_id == 0, "player %d: snaps to its own plant only" % owner_id
        )
        _teardown()


func test_clicks_place_the_upgrade_in_both_placement_modes() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    var tower := _spawn(TOWER, TOWER_CELL)
    var camera := _camera_at(plant.global_position)
    camera.make_current()
    var on_plant := camera.unproject_position(plant.global_position + Vector3(0, 1, 0))
    var on_tower := camera.unproject_position(tower.global_position + Vector3(0, 1, 0))
    _bm.enter_build_mode(_data(TURBINE))
    var preview := _bm._building_preview as Node3D
    _bm._try_place_building(on_tower)
    TestHelper.assert_eq(_installed(tower), [], "build mode refuses the tower")
    TestHelper.assert_true(_bm.is_build_mode, "and stays on for another try")
    _bm._try_place_building(on_plant)
    TestHelper.assert_eq(_installed(plant), [TURBINE], "and takes the plant")
    TestHelper.assert_true(not _bm.is_build_mode, "which ends it")
    # The runner never ends a frame, so a queued preview would stay for later suites.
    preview.free()

    Cheats.place_anywhere = true
    for cell: Vector2i in [TOWER_CELL, PLANT_CELL]:
        EntityPlacer.start_placing(_data(TURBINE))
        EntityPlacer._commit_at(_data(TURBINE), cell)
        TestHelper.assert_eq(
            EntityPlacer.is_placing(), cell == TOWER_CELL, "free placement ends on the plant only"
        )
        EntityPlacer.exit_placing_mode()
    TestHelper.assert_eq(_installed(plant), [TURBINE, TURBINE], "the second turbine is in")
    TestHelper.assert_eq(_installed(tower), [], "the tower has none")
    _teardown()


# --- Power -------------------------------------------------------------------


func test_turbines_raise_the_output_of_the_plant() -> void:
    _setup()
    _data(PLANT).powered = true
    var plant := _spawn(PLANT, PLANT_CELL)
    TestHelper.assert_eq(PowerGrid.get_output(0), 100, "plant alone")
    _place(TURBINE, PLANT_CELL)
    TestHelper.assert_eq(PowerGrid.get_output(0), 150, "one turbine")
    _place(TURBINE, PLANT_CELL)
    TestHelper.assert_eq(PowerGrid.get_output(0), 200, "two turbines")
    _spawn(TOWER, TOWER_CELL)
    _place(GUN, TOWER_CELL)
    TestHelper.assert_eq(PowerGrid.get_drain(0), 20, "the gun drains")
    TestHelper.assert_eq(PowerGrid.get_output(0), 200, "and leaves the output alone")
    (plant.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(PowerGrid.get_output(0), 0, "a captured plant is lost")
    TestHelper.assert_eq(PowerGrid.get_output(1), 200, "with its turbines")
    TestHelper.assert_true(PowerGrid.is_low_power(0), "the old owner has a deficit")
    _bm.unregister_building_entity(plant)
    plant.free()
    TestHelper.assert_eq(PowerGrid.get_output(1), 0, "a destroyed plant takes them with it")
    TestHelper.assert_eq(_credits(), 1000 - 2 * TURBINE_COST - GUN_COST, "without a refund")
    _teardown()


# --- Weapon ------------------------------------------------------------------


func test_rpg_faces_out_at_rest_and_fires_from_the_tube_after_turning() -> void:
    _setup()
    var tower: Node3D = _spawn("GDI_COMPONENT_TOWER", TOWER_CELL)
    TestHelper.assert_true(_place("GDI_RPG_UPGRADE", TOWER_CELL), "installed RPG launcher")
    var turret: TurretComponent = tower.get_node_or_null("TurretComponent")
    TestHelper.assert_true(turret != null, "tower gained a turret")
    if turret == null:
        _teardown()
        return
    var sockets: Array[SocketData] = turret.get_sockets()
    TestHelper.assert_eq(sockets.size(), 1, "RPG launcher has one rotating mount")
    if sockets.size() == 1:
        var id: String = sockets[0].id
        var muzzle: Transform3D = WeaponMuzzle.resolve(tower, null, 0, turret, id)
        TestHelper.assert_true(
            (-muzzle.basis.z).is_equal_approx(Vector3.BACK), "launcher rests toward positive Z"
        )
        var target: Vector3 = tower.global_position + Vector3.RIGHT * 8.0
        TestHelper.assert_true(turret.slew(id, target, 2.0), "turns to the target")
        muzzle = WeaponMuzzle.resolve(tower, null, 0, turret, id)
        TestHelper.assert_true((-muzzle.basis.z).is_equal_approx(Vector3.RIGHT), "aims east")
        # At a 90 degree turn, the left tube ends 1.16 m east and 0.23 m north.
        var tip: Vector3 = tower.global_position + Vector3(1.16, 1.56, -0.23)
        TestHelper.assert_true(muzzle.origin.is_equal_approx(tip), "shot starts at the left tube")
    _teardown()


func test_gun_arms_the_tower_and_fires_from_its_mount() -> void:
    _setup()
    var tower := _spawn(TOWER, TOWER_CELL)
    var enemy := _spawn(TARGET, TOWER_CELL + Vector2i(4, 0), 1)
    TestHelper.assert_true(not tower.has_node("CombatComponent"), "unarmed at first")
    _place(GUN, TOWER_CELL)
    for component: String in ["CombatComponent", "GuardComponent", "TurretComponent"]:
        TestHelper.assert_true(tower.has_node(component), "it has a %s" % component)
    if not tower.has_node("CombatComponent"):
        _teardown()
        return
    # A quarter turn at the tower's 180 degrees per second takes 0.5 s.
    tower.get_node("CombatComponent").set_target(enemy)
    for i in 28:
        _tick(tower)
    TestHelper.assert_eq(_muzzles.size(), 0, "holds fire while it turns")
    for i in 4:
        _tick(tower)
    TestHelper.assert_eq(_muzzles.size(), 1, "one shot when it is aimed")
    if _muzzles.size() == 1:
        TestHelper.assert_true(
            _muzzles[0].is_equal_approx(tower.global_position + MOUNT + PIVOT),
            "from the mount, got %s" % (_muzzles[0] - tower.global_position)
        )
    var barrel := _meshes(tower, "Barrel")
    TestHelper.assert_eq(barrel.size(), 1, "one barrel is drawn")
    if barrel.size() == 1:
        var pose := (barrel[0] as Node3D).global_transform
        TestHelper.assert_true(
            pose.origin.is_equal_approx(tower.global_position + MOUNT + PIVOT), "at the mount"
        )
        TestHelper.assert_true((-pose.basis.z).dot(Vector3.RIGHT) > 0.99, "facing the enemy")
    _teardown()


func test_low_power_silences_only_a_powered_host() -> void:
    for powered: bool in [false, true]:
        _setup()
        _data(TOWER).powered = powered
        var tower := _spawn(TOWER, TOWER_CELL)
        var enemy := _spawn(TARGET, TOWER_CELL + Vector2i(0, -4), 1)
        _place(GUN, TOWER_CELL)
        TestHelper.assert_true(PowerGrid.is_low_power(0), "the gun has no power")
        tower.get_node("CombatComponent").set_target(enemy)
        for i in 3:
            _tick(tower)
        TestHelper.assert_eq(
            _muzzles.size(), 0 if powered else 1, "shots of a tower with powered = %s" % powered
        )
        _teardown()


func test_sold_gun_disarms_the_tower() -> void:
    _setup()
    var tower := _spawn(TOWER, TOWER_CELL)
    _place(GUN, TOWER_CELL)
    TestHelper.assert_eq(_meshes(tower, "Barrel").size(), 1, "armed")
    _bm.sell_building(tower)
    for component: String in ["CombatComponent", "GuardComponent", "TurretComponent"]:
        TestHelper.assert_true(not tower.has_node(component), "no %s left" % component)
    TestHelper.assert_eq(_meshes(tower, "Barrel").size(), 0, "nor a barrel")
    TestHelper.assert_eq(PowerGrid.get_drain(0), 0, "nor its drain")
    TestHelper.assert_true(_place(GUN, TOWER_CELL), "the slot is free again")
    _teardown()


# --- Sale --------------------------------------------------------------------


func test_sale_takes_out_the_upgrades_before_the_host() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    _place(TURBINE, PLANT_CELL)
    _place(TURBINE, PLANT_CELL)
    var before := _credits()
    TestHelper.assert_true(_bm.sell_building(plant), "first sale")
    TestHelper.assert_eq(_installed(plant), [TURBINE], "one turbine is left")
    TestHelper.assert_eq(_credits() - before, 50, "half the price of a turbine")
    TestHelper.assert_eq(PowerGrid.get_output(0), 150, "and its power is gone")
    TestHelper.assert_true(_bm.sell_building(plant), "second sale")
    TestHelper.assert_eq(_credits() - before, 100, "the other turbine")
    TestHelper.assert_true(not plant.is_queued_for_deletion(), "the plant still stands")
    TestHelper.assert_true(_bm.sell_building(plant), "third sale")
    TestHelper.assert_eq(_credits() - before, 250, "half the price of the plant")
    TestHelper.assert_true(plant.is_queued_for_deletion(), "which is gone now")
    _teardown()


func test_enemy_host_cannot_be_stripped() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL, 1)
    UpgradeHostComponent.of(plant).install(_data(TURBINE))
    TestHelper.assert_true(not _bm.sell_building(plant), "refused")
    TestHelper.assert_eq(_installed(plant), [TURBINE], "it keeps its turbine")
    TestHelper.assert_eq(_credits(), 1000, "nothing is paid")
    _teardown()


# --- Visuals -----------------------------------------------------------------


func test_upgrades_are_drawn_in_their_slots_and_share_the_state_of_the_host() -> void:
    _setup()
    var plant := _spawn(PLANT, PLANT_CELL)
    _place(TURBINE, PLANT_CELL)
    _place(TURBINE, PLANT_CELL)
    for health: int in [100, 20, 100]:
        _set_health(plant, health)
        var rotors := _meshes(plant, "Rotor")
        TestHelper.assert_eq(rotors.size(), 2, "health %d: two rotors" % health)
        if rotors.size() != 2:
            break
        var offsets: Array = rotors.map(
            func(r: Node3D) -> Vector3:
                return (r.global_position - plant.global_position).snapped(Vector3.ONE * 0.01)
        )
        for slot: Vector3 in [FIRST, SECOND]:
            TestHelper.assert_true(offsets.has(slot), "health %d: one at %s" % [health, slot])
        for rotor in rotors:
            TestHelper.assert_true((rotor as Node3D).is_visible_in_tree(), "that shows")
            TestHelper.assert_eq(_color(rotor), "c81e0a", "in the owner's colour")
    (plant.get_node("StatsComponent") as StatsComponent).player_id = 1
    for rotor in _meshes(plant, "Rotor"):
        TestHelper.assert_eq(_color(rotor), "0a28dc", "a new owner recolours it")
    _bm.sell_building(plant)
    TestHelper.assert_eq(_meshes(plant, "Rotor").size(), 2, "not ours to sell any more")
    _teardown()


func test_fog_ghost_shows_the_upgrades_as_last_seen() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var plant := _spawn(PLANT, PLANT_CELL, 1)
    var host := UpgradeHostComponent.of(plant)
    var depot := GhostDepot.get_instance()
    var key: int = ShroudSystem.register_revealer(0, PLANT_CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    host.install(_data(TURBINE))
    TestHelper.assert_eq(_meshes(plant, "Rotor").size(), 1, "seen with one turbine")
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_true(depot.has_ghost(plant), "the enemy plant is a ghost")
    host.install(_data(TURBINE))
    TestHelper.assert_eq(_meshes(depot, "Rotor").size(), 1, "the ghost keeps one turbine")
    TestHelper.assert_eq(_meshes(plant, "Rotor").size(), 0, "and the second stays hidden")
    key = ShroudSystem.register_revealer(0, PLANT_CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_eq(_meshes(plant, "Rotor").size(), 2, "a new look shows both")
    ShroudSystem.unregister_revealer(0, key)
    depot.release_all()
    _teardown()


func test_idle_clip_of_the_upgrade_loops() -> void:
    _setup()
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.IDLE
    clip.clip_name = "spin"
    var clips: Array[AnimClipData] = [clip]
    _data(TURBINE).art_data.animations = clips
    var plant := _spawn(PLANT, PLANT_CELL)
    _place(TURBINE, PLANT_CELL)
    var players := plant.find_children("*", "AnimationPlayer", true, false)
    TestHelper.assert_eq(players.size(), 1, "the rotor has its player")
    if players.size() == 1:
        var player := players[0] as AnimationPlayer
        TestHelper.assert_true(player.is_playing(), "it plays")
        player.advance(2.25)
        TestHelper.assert_true(player.is_playing(), "it still plays after two rounds")
        var height := (_meshes(plant, "Rotor")[0] as Node3D).position.y
        TestHelper.assert_true(absf(height - 2.5) < 0.1, "a quarter into the third: %s" % height)
    _teardown()


func test_upgrade_without_a_model_is_a_box() -> void:
    _setup()
    _data(TURBINE).art_data.model_path = ""
    _data(TURBINE).art_data.placeholder_size = Vector3(1, 2, 1)
    var plant := _spawn(PLANT, PLANT_CELL)
    var before := _meshes(plant, "*").size()
    _place(TURBINE, PLANT_CELL)
    var meshes := _meshes(plant, "*")
    TestHelper.assert_eq(meshes.size(), before + 1, "one more mesh")
    var box := meshes[meshes.size() - 1] as MeshInstance3D
    TestHelper.assert_eq(box.mesh.get_aabb().size, Vector3(1, 2, 1), "of its size")
    TestHelper.assert_true(
        box.global_position.is_equal_approx(plant.global_position + FIRST + Vector3(0, 1, 0)),
        "standing in the slot"
    )
    _teardown()


# --- Map ---------------------------------------------------------------------


func test_map_entry_loads_and_saves_upgrades() -> void:
    _setup()
    var saved: Dictionary = EditorSaveLoad.build_entity_entry(
        {
            "id": PLANT,
            "player_id": 0,
            "current_health": 40,
            "upgrades": [TURBINE, GUN, "TEST_UP_UNKNOWN", TURBINE]
        }
    )
    saved["cell"] = "%d,%d" % [PLANT_CELL.x, PLANT_CELL.y]
    var path := "user://test_building_upgrades.json"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(JSON.stringify({"version": 1, "entities": [saved]}))
    file.close()
    var loaded := MapLoader.load_map_into(path, _root)
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    TestHelper.assert_eq(loaded.size(), 1, "the plant is loaded")
    if loaded.size() == 1:
        var plant := loaded[0]["node"] as Node3D
        TestHelper.assert_eq(_installed(plant), [TURBINE, TURBINE], "with the fitting upgrades")
        TestHelper.assert_eq(_health(plant), 40, "at the health of the map")
        TestHelper.assert_eq(PowerGrid.get_output(0), 200, "giving power")
    _teardown()


func _load_entities(entities: Array) -> Array[Dictionary]:
    var path := "user://test_building_upgrades.json"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(JSON.stringify({"version": 1, "entities": entities}))
    file.close()
    var loaded: Array[Dictionary] = MapLoader.load_map_into(path, _root)
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    return loaded


func test_broken_upgrade_list_does_not_stop_the_map() -> void:
    for broken: Variant in [null, 5, [null, 5, TURBINE]]:
        _setup()
        var loaded := _load_entities(
            [
                {"id": PLANT, "player_id": 0, "cell": "40,40", "upgrades": broken},
                {"id": TOWER, "player_id": 0, "cell": "45,40"},
            ]
        )
        TestHelper.assert_eq(loaded.size(), 2, "upgrades = %s: all structures load" % [broken])
        if loaded.size() == 2:
            TestHelper.assert_eq(
                _installed(loaded[0]["node"]),
                [TURBINE] if broken is Array else [],
                "upgrades = %s: only the valid one" % [broken]
            )
        _teardown()


func test_upgrade_as_a_map_entity_is_skipped() -> void:
    _setup()
    var loaded := _load_entities(
        [
            {"id": GUN, "player_id": 0, "cell": "42,40"},
            {"id": TOWER, "player_id": 0, "cell": "45,40"},
        ]
    )
    # It would be a structure without health, which nobody can destroy.
    TestHelper.assert_eq(_root.get_child_count(), 1, "one structure stands")
    TestHelper.assert_eq(loaded.size(), 1, "one entry is loaded")
    if loaded.size() == 1:
        TestHelper.assert_eq(loaded[0]["key"], "45,40", "the tower")
    _teardown()


# --- Shipped data ------------------------------------------------------------


func test_shipped_upgrades_fit_their_hosts_and_need_the_right_structures() -> void:
    # cost, power, host, structures that must stand: RULES.INI of the original.
    var expected := {
        "GDI_POWER_TURBINE": [100, 50, "GDI_POWER_PLANT", ["GDI_POWER_PLANT"]],
        "GDI_VULCAN_CANNON": [150, -20, "GDI_COMPONENT_TOWER", ["GDI_BARRACKS"]],
        "GDI_RPG_UPGRADE": [600, -20, "GDI_COMPONENT_TOWER", ["GDI_BARRACKS"]],
        "GDI_SAM_UPGRADE": [300, -30, "GDI_COMPONENT_TOWER", ["GDI_RADAR"]],
    }
    _setup()
    for id: String in expected:
        var data := _data(id)
        TestHelper.assert_eq(data.cost, expected[id][0], "%s cost" % id)
        TestHelper.assert_eq(data.power, expected[id][1], "%s power" % id)
        TestHelper.assert_true(data.validate().is_empty(), "%s is valid data" % id)
        var host := _ef.create_entity(expected[id][2]) as Node3D
        (host.get_node("StatsComponent") as StatsComponent).player_id = 0
        TestHelper.assert_true(UpgradeHostComponent.of(host).accepts(data, 0), "%s fits" % id)
        host.free()
        PrerequisiteSystem._player_buildings.clear()
        PrerequisiteSystem.register_building(0, _data("GDI_CONSTRUCTION_YARD"))
        var needed: Array = expected[id][3].duplicate()
        if not needed.has(expected[id][2]):
            needed.append(expected[id][2])
        for structure: String in needed:
            TestHelper.assert_true(not PrerequisiteSystem.can_build(0, data), "%s is locked" % id)
            PrerequisiteSystem.register_building(0, _data(structure))
        TestHelper.assert_true(PrerequisiteSystem.can_build(0, data), "%s unlocks" % id)
    _teardown()


func test_shipped_tower_with_a_vulcan_shoots_at_an_enemy() -> void:
    _setup()
    var tower := _spawn("GDI_COMPONENT_TOWER", TOWER_CELL)
    var enemy := _spawn(TARGET, TOWER_CELL + Vector2i(0, -3), 1)
    TestHelper.assert_true(_place("GDI_VULCAN_CANNON", TOWER_CELL), "mounted")
    TestHelper.assert_true(tower.has_node("CombatComponent"), "armed")
    if tower.has_node("CombatComponent"):
        var shots: Array[Node3D] = []
        var combat := tower.get_node("CombatComponent") as CombatComponent
        combat.weapon_fired.connect(
            func(_weapon: WeaponData, target: Node3D) -> void: shots.append(target)
        )
        # No order: the tower finds the enemy itself, once its owner has seen it.
        var key: int = ShroudSystem.register_revealer(0, TOWER_CELL, 5, 0.0, true)
        ShroudSystem.resolve_dirty()
        SpatialHash.instance.rebuild()
        for i in 120:
            _tick(tower)
        ShroudSystem.unregister_revealer(0, key)
        TestHelper.assert_true(shots.has(enemy), "it fires at the enemy")
    _teardown()


func test_upgrade_damage_depends_on_health_even_without_a_damaged_host_model() -> void:
    _setup()
    _data(PLANT).art_data.damaged_model_path = ""
    var turbine := _data(TURBINE)
    turbine.art_data.damaged_model_path = DAMAGED
    var plant := _spawn(PLANT, PLANT_CELL)
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "installed")
    for hp: int in [100, 50, 51]:
        _set_health(plant, hp)
        var visible: Array[String] = []
        for mesh: MeshInstance3D in _meshes(plant, "*"):
            if mesh.is_visible_in_tree() and mesh.name != "Body":
                visible.append(mesh.name)
                TestHelper.assert_eq(_color(mesh), "c81e0a", "still in the owner's colour")
        var expected := "Damaged" if hp == 50 else "Rotor"
        TestHelper.assert_eq(visible, [expected], "health %d: one visible upgrade" % hp)
    _teardown()


func test_upgrade_idle_pauses_with_the_host_and_resumes_after_repair() -> void:
    _setup()
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.IDLE
    clip.clip_name = "spin"
    var turbine := _data(TURBINE)
    turbine.art_data.animations = [clip]
    turbine.art_data.damaged_model_path = BARREL
    BatchLoader._cache[BARREL] = _scene("BrokenRotor", Vector3.ZERO, "spin")
    var plant := _spawn(PLANT, PLANT_CELL)
    var power := plant.get_node("PowerComponent") as PowerComponent
    power.set_switched_off(true)
    TestHelper.assert_true(_place(TURBINE, PLANT_CELL), "installed while off")
    for hp: int in [100, 50, 51]:
        _set_health(plant, hp)
        var name := "BrokenRotor" if hp == 50 else "Rotor"
        var meshes := _meshes(plant, name)
        TestHelper.assert_eq(meshes.size(), 1, "health %d: %s present" % [hp, name])
        if meshes.is_empty():
            continue
        var mesh := meshes[0] as Node3D
        TestHelper.assert_true(mesh.is_visible_in_tree(), "current model is visible")
        var players := mesh.get_parent().find_children("*", "AnimationPlayer", true, false)
        var idle := players[0] as AnimationPlayer
        TestHelper.assert_true(not idle.is_playing(), "offline upgrade is paused")
        power.set_switched_off(false)
        TestHelper.assert_true(idle.is_playing(), "its animation starts with the power")
        idle.advance(0.25)
        var frame := idle.current_animation_position
        TestHelper.assert_true(frame > 0.0, "the animation moved")
        power.set_switched_off(true)
        TestHelper.assert_true(not idle.is_playing(), "a power cut pauses the animation")
        power.set_switched_off(false)
        TestHelper.assert_true(is_equal_approx(idle.current_animation_position, frame), "resumes")
        power.set_switched_off(true)
    _teardown()


func _load_firestorm_upgrades() -> void:
    _saved["layers"] = _ef._data_sets.duplicate()
    _saved["entities"] = _ef.get_entities()
    _ef.set_game_entities(_ef.get_entities().duplicate())
    _ef.register_data_set("res://games/fs/entities/")


func test_upgrade_center_accepts_any_pair_in_order_and_refuses_a_third() -> void:
    _setup()
    var ids := ["GDI_SEEKER_CONTROL", "GDI_ION_CANNON_UPLINK", "GDI_DROP_POD_NODE"]
    TestHelper.assert_true(_data(ids[0]) != null and _data(ids[1]) != null, "TS has two upgrades")
    TestHelper.assert_true(_data(ids[2]) == null, "Drop Pod Node is absent in base TS")
    _load_firestorm_upgrades()
    var center := _spawn("GDI_UPGRADE_CENTER", PLANT_CELL)
    var host := UpgradeHostComponent.of(center)
    TestHelper.assert_true(host != null, "the shipped Upgrade Center takes upgrades")
    TestHelper.assert_true(_data(ids[2]) != null, "Firestorm adds Drop Pod Node")
    if host and ids.all(func(id: String) -> bool: return _data(id) != null):
        var power := center.get_node("PowerComponent") as PowerComponent
        var base := power.power
        for first: String in ids:
            for second: String in ids:
                TestHelper.assert_true(host.install(_data(first)), "slot one: %s" % first)
                TestHelper.assert_true(host.install(_data(second)), "slot two: %s" % second)
                TestHelper.assert_true(not host.install(_data(first)), "full")
                TestHelper.assert_eq(_installed(center), [first, second], "both in order")
                TestHelper.assert_eq(
                    power.power, base + _data(first).power + _data(second).power, "combined drain"
                )
                host.remove_last()
                host.remove_last()
        TestHelper.assert_eq(power.power, base, "empty again")
    _teardown()


func test_upgrade_center_data_and_sidebar() -> void:
    _setup()
    var center := _data("GDI_UPGRADE_CENTER")
    # The two lids on the PoC mesh are 14 cm left of the placeholder positions.
    TestHelper.assert_eq(center.art_data.upgrade_position(0), Vector3(0.86, 0.62, 1.62), "right")
    TestHelper.assert_eq(center.art_data.upgrade_position(1), Vector3(-1.14, 0.62, 1.62), "left")
    var tech := "GDI_TECH_CENTER"
    var war := "GDI_WAR_FACTORY"
    var expected := {
        "GDI_SEEKER_CONTROL": ["GAPLUG2", 1000, -50, [center.id, tech, war]],
        "GDI_ION_CANNON_UPLINK": ["GAPLUG3", 1500, -100, [center.id, tech]],
        "GDI_DROP_POD_NODE": ["GAPLUG4", 1000, -20, [center.id]],
    }
    _load_firestorm_upgrades()
    PlayerManager.get_player_data(0).tech_level = 10
    for id: String in ["GDI_CONSTRUCTION_YARD", "GDI_POWER_PLANT", center.id, tech, war]:
        PrerequisiteSystem.register_building(0, _data(id))
    var sidebar := SIDEBAR_SCENE.instantiate() as Control
    var menu: Array[EntityData] = sidebar._get_buildable([EntityData.EntityType.BUILDING])
    sidebar.free()
    TestHelper.assert_true(menu.has(_data("GDI_POWER_TURBINE")), "upgrade menu active")
    for id: String in expected:
        var data := _data(id)
        TestHelper.assert_true(data != null, "%s is registered" % id)
        if data == null:
            continue
        TestHelper.assert_eq(data.legacy_id, expected[id][0], id)
        TestHelper.assert_eq(data.cost, expected[id][1], id)
        TestHelper.assert_eq(data.power, expected[id][2], id)
        TestHelper.assert_eq(data.tech_level, 10, id)
        TestHelper.assert_eq(Array(data.prerequisite_necessary), expected[id][3], id)
        TestHelper.assert_true(data.validate().is_empty(), "%s valid" % id)
        TestHelper.assert_eq(data.art_data.animations.size(), 1, "idle only")
        var idle := data.art_data.animations[0]
        TestHelper.assert_eq(idle.role, AnimClipData.Role.IDLE, "idle role")
        TestHelper.assert_eq(idle.body_animation_name(), &"idle", "idle name")
        TestHelper.assert_true(not menu.has(data), "hidden until functional")
        var enabled := data.duplicate() as EntityData
        enabled.buildable = true
        TestHelper.assert_true(PrerequisiteSystem.can_build(0, enabled), "all prerequisites met")
        TestHelper.assert_true(not PrerequisiteSystem.can_build(0, data), "production disabled")
    _teardown()
