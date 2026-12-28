extends Node

# Maps and missions that change values of the game (#642), played as real matches in the main
# scene. The game's own resources are compared with what they held before the first match.

const MAIN_SCENE: PackedScene = preload("res://scenes/MainScene.tscn")
const MAP_EDITOR_SCENE: PackedScene = preload("res://scenes/editor/MapEditor.tscn")
const FOREIGN_MAP_TEST: GDScript = preload("res://test/integration/test_foreign_map.gd")
const DIR: String = "user://rules_patch_test/"
const SANDBAGS: String = "GDI_SANDBAGS"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const BARRACKS: String = "GDI_BARRACKS"
const YARD: String = "GDI_CONSTRUCTION_YARD"

var _gc: Node = null

var _scene: Node = null
## Texts of the resources that a test must leave as they are.
var _original: Dictionary[Resource, String] = {}


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _setup() -> void:
    _gc.select_game("ts")
    DirAccess.make_dir_recursive_absolute(DIR)
    _scene = MAIN_SCENE.instantiate()
    _tree().root.add_child(_scene)
    _original = {}
    for data: EntityData in EntityFactory.get_entities().values():
        _original[data] = _text_of(data)
        for weapon in data.weapons + data.elite_weapons:
            _original[weapon] = _text_of(weapon)
    _original[GameContext.rules] = _text_of(GameContext.rules)
    for table: Dictionary in [GameContext.rules.warheads, GameContext.rules.projectiles]:
        for entry: Resource in table.values():
            _original[entry] = _text_of(entry)


func _teardown() -> void:
    for child in BuildingManager._preview.get_children():
        child.free()
    _gc.current_mission = null
    _tree().paused = false
    BoundsSystem.camera_pivot = null
    if is_instance_valid(_scene):
        _tree().root.remove_child(_scene)
        _scene.free()
    _expect_base("after the test")
    for file in DirAccess.get_files_at(DIR):
        DirAccess.remove_absolute(DIR + file)
    DirAccess.remove_absolute(DIR)
    Cheats.no_prereqs = false
    Cheats.no_build_time = false
    CampaignCatalog._load_from_context()
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)


## Every value of a resource that is stored in its file.
func _text_of(resource: Resource) -> String:
    var values: Array = []
    for field in DataFields.fields_of(resource):
        values.append([field, resource.get(field)])
    return str(values)


## The values in effect are those of the game, in the game's own objects, and unchanged.
func _expect_base(when: String) -> void:
    TestHelper.assert_true(GameContext.rules == GameContext.current.rules, "game rules " + when)
    var changed: Array[String] = []
    for data: EntityData in EntityFactory.get_entities().values():
        if not _original.has(data):
            changed.append(data.id)
    TestHelper.assert_eq(changed, [] as Array[String], "game entities " + when)
    for resource: Resource in _original:
        if _text_of(resource) != _original[resource]:
            TestHelper.fail("%s was changed in place %s" % [resource.get("id"), when])


## Starts a match on a map of 20x20 cells with `rules` in its file. The local player owns a
## construction yard and a barracks.
func _play(rules: Variant = null, mission_rules: Dictionary = {}, entities: Array = []) -> void:
    var map := {
        "version": 4,
        "grid_cells": [40, 40],
        "map_size": [40, 40],
        "vertices": {},
        "cells": {},
        "entities":
        (
            [
                {"id": YARD, "cell": "30,30", "player_id": 0},
                {"id": BARRACKS, "cell": "36,36", "player_id": 0},
            ]
            + entities
        ),
    }
    if rules != null:
        map["rules"] = rules
    var file := FileAccess.open(DIR + "map.json", FileAccess.WRITE)
    file.store_string(JSON.stringify(map))
    file.close()
    var mission := Mission.new()
    mission.id = "patched"
    mission.map_path = DIR + "map.json"
    mission.player_house = "GDI"
    mission.show_briefing = false
    mission.rules = mission_rules
    CampaignCatalog._missions["patched"] = mission
    GameContext.start_mission("patched")
    TestHelper.assert_eq(BuildingManager._buildings.size() >= 2, true, "fixture: map is loaded")


func _data(id: String) -> EntityData:
    return EntityFactory.get_entity_data(id)


func _spawn(id: String, cell: Vector2i) -> Node3D:
    return EntityPlacer.place_entity(_data(id), CellUtil.cell_to_world(cell), 0)


func _sidebar() -> Node:
    return _scene.get_node("SessionShell").get_surface().find_child("Sidebar", true, false)


## Ids of the structures on the first tab of the sidebar.
func _listed() -> Array:
    return _sidebar()._get_buildable([EntityData.EntityType.BUILDING]).map(
        func(data: EntityData) -> String: return data.id
    )


## Speed of a queue without what low power takes away.
func _factory_bonus(queue_key: String) -> float:
    var speed := ProductionManager._get_production_speed(queue_key)
    return speed / PowerGrid.get_build_rate(0)


func _warnings_of(action: Callable) -> Array[String]:
    var warnings := TestHelper.WarningLog.new("RulesPatch: ")
    OS.add_logger(warnings)
    action.call()
    OS.remove_logger(warnings)
    var texts: Array[String] = []
    for text in warnings.texts:
        texts.append(text.trim_prefix("RulesPatch: ").trim_prefix(DIR))
    return texts


func test_a_map_allows_sandbags_and_the_next_does_not() -> void:
    _setup()
    TestHelper.assert_eq(_data(SANDBAGS).buildable, false, "fixture: normally not built")
    _play({"entities": {SANDBAGS: {"buildable": true, "strength": 777}}})
    TestHelper.assert_true(_listed().has(SANDBAGS), "in the sidebar")
    var data := _data(SANDBAGS)
    Cheats.no_build_time = true
    TestHelper.assert_true(ProductionManager.start_production(0, data), "it can be ordered")
    ProductionManager._process(0.1)
    Cheats.no_build_time = false
    TestHelper.assert_true(ProductionManager.is_ready_to_place(0, SANDBAGS), "it gets finished")
    TestHelper.assert_true(
        BuildingManager.place_building(data, Vector2i(34, 30)), "and it can be placed"
    )
    var built: Node3D = BuildingManager._buildings.back()["node"]
    var health := built.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(health.max_health, 777, "with the strength of the map")

    _play()
    TestHelper.assert_true(not _listed().has(SANDBAGS), "gone from the sidebar")
    TestHelper.assert_true(_listed().has("GDI_POWER_PLANT"), "which is not empty")
    TestHelper.assert_true(
        not ProductionManager.start_production(0, _data(SANDBAGS)), "it cannot be ordered"
    )
    _expect_base("in the next match")
    _teardown()


func test_mission_over_map_over_game() -> void:
    _setup()
    var game := _data(SOLDIER)
    var game_sight := game.sight
    _play(
        {"entities": {SOLDIER: {"cost": 11, "strength": 12}}, "global": {"build_speed": 0.9}},
        {"entities": {SOLDIER: {"cost": 21}}}
    )
    var data := _data(SOLDIER)
    TestHelper.assert_eq(
        [data.cost, data.strength, data.sight], [21, 12, game_sight], "mission, map, game"
    )
    TestHelper.assert_eq(GlobalRules.get_current().build_speed, 0.9, "the map's own value")

    _play({"entities": {SOLDIER: {"strength": 34}}})
    data = _data(SOLDIER)
    TestHelper.assert_eq([data.cost, data.strength], [game.cost, 34], "another map, other values")
    _teardown()


func test_placed_and_later_built_entities_have_the_values() -> void:
    _setup()
    _play(
        {"entities": {SOLDIER: {"strength": 91, "speed": 9}}},
        {},
        [{"id": SOLDIER, "cell": "33,33", "player_id": 0}]
    )
    var world := World.get_active()
    var units: Array[Node3D] = [_spawn(SOLDIER, Vector2i(34, 27))]
    for node in world.get_node("MissionMap").get_children():
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == SOLDIER:
            units.append(node)
    TestHelper.assert_eq(units.size(), 2, "fixture: one placed by the map, one later")
    for unit in units:
        var health := unit.get_node("HealthComponent") as HealthComponent
        TestHelper.assert_eq([health.max_health, health.current_health], [91, 91], "strength")
        var movement := unit.get_node("MovementController") as MovementController
        TestHelper.assert_eq(
            snappedf(movement.move_speed, 0.001),
            snappedf(GameContext.rules.speed_to_units_per_second(9.0), 0.001),
            "speed"
        )
    _teardown()


func test_weapons_warheads_and_projectiles() -> void:
    _setup()
    var weapon_id := _data(SOLDIER).weapons[0].id
    var warhead_id := _data(SOLDIER).weapons[0].warhead
    var others := EntityFactory.get_entities().values().filter(
        func(data: EntityData) -> bool:
            return data.weapons.any(func(w: WeaponData) -> bool: return w and w.id == weapon_id)
    )
    TestHelper.assert_true(others.size() > 1, "fixture: more than one unit has the weapon")
    _play(
        {
            "weapons": {weapon_id: {"damage": 1234}},
            "warheads": {warhead_id: {"armor_damage_multipliers": {"none": 3}}},
            "projectiles": {"Invisible": {"speed_override": 7}},
        },
        {
            "weapons": {weapon_id: {"attack_range": 17}},
            "entities": {BARRACKS: {"weapons": [weapon_id]}},
        }
    )
    for data: EntityData in others:
        for weapon in _data(data.id).weapons:
            if weapon.id == weapon_id:
                TestHelper.assert_eq(
                    [weapon.damage, weapon.attack_range], [1234, 17.0], "carried by " + data.id
                )
    var combat := _spawn(SOLDIER, Vector2i(34, 27)).get_node("CombatComponent") as CombatComponent
    TestHelper.assert_eq(combat.weapons[0].damage, 1234, "in the hands of a unit")
    TestHelper.assert_true(
        _data(BARRACKS).weapons[0] == combat.weapons[0], "a structure armed by id has the same"
    )
    TestHelper.assert_eq(
        GlobalRules.compute_warhead_damage(100, warhead_id, "none"), 300, "changed armor"
    )
    TestHelper.assert_eq(
        GlobalRules.compute_warhead_damage(100, warhead_id, "wood"), 60, "the others stay"
    )
    var projectile := GlobalRules.get_current().get_projectile("Invisible")
    TestHelper.assert_eq(projectile.speed_override, 7.0, "projectile")

    _play()
    combat = _spawn(SOLDIER, Vector2i(34, 27)).get_node("CombatComponent")
    TestHelper.assert_true(combat.weapons[0] in _original, "the next match has the game's weapon")
    TestHelper.assert_eq(
        GlobalRules.compute_warhead_damage(100, warhead_id, "none"), 100, "and warhead"
    )
    _teardown()


func test_lists() -> void:
    _setup()
    var game_owner := Array(_data(SOLDIER).owner)
    _play(
        {
            "entities":
            {
                SANDBAGS:
                {"prerequisite": {"_remove": ["NOD_HAND_OF_NOD"], "_add": [YARD, "GDI_BARRACKS"]}},
                SOLDIER: {"owner": ["Nod"]},
            }
        },
        {"entities": {SANDBAGS: {"prerequisite": {"_add": ["GDI_RADAR"]}}}}
    )
    TestHelper.assert_eq(
        Array(_data(SANDBAGS).prerequisite),
        ["GDI_BARRACKS", YARD, "GDI_RADAR"],
        "taken out and added, one after the other"
    )
    TestHelper.assert_eq(Array(_data(SOLDIER).owner), ["Nod"], "a plain list replaces")
    TestHelper.assert_true(game_owner != ["Nod"], "fixture: it was another")
    _teardown()


## Everybody who keeps a value of an entity type, a weapon or the rules for himself.
func test_holders_of_values_have_those_of_the_match() -> void:
    _setup()
    _play(
        {
            "global":
            {
                "multiple_factory": 1.0,
                "starting_credits": 4321,
                "tech_level": 3,
                "veteran_combat": 2.0,
                "tree_growth_rate": 7.0,
                "growth_rate": 8.0,
            },
            "entities":
            {
                YARD: {"undeploys_into": SOLDIER},
                "GDI_REFINERY": {"free_unit": SOLDIER},
                "GDI_POWER_PLANT":
                {"power": 555, "upgrade_slots": 3, "cost": 7, "foundation": [3, 2]},
                "GDI_POWER_TURBINE": {"power": 1000},
                "GDI_RADAR": {"tech_level": 4, "prerequisite": []},
                "GDI_MAMMOTH_MK2": {"weapon_mount_groups": []},
                BARRACKS: {"factory": "VehicleType"},
            },
        }
    )
    var rules := GlobalRules.get_current()
    TestHelper.assert_eq(EconomyManager.get_balance(0), 4321, "credits of the player")
    TestHelper.assert_eq(PlayerManager.get_player_data(0).tech_level, 3, "tech level")
    TestHelper.assert_eq(
        PrerequisiteSystem.evaluate_build(0, _data("GDI_RADAR")).reason,
        PrerequisiteSystem.BuildReason.TECH_LEVEL,
        "prerequisites"
    )
    TestHelper.assert_eq(rules.get_veteran_combat_multiplier(1), 3.0, "veterancy")
    TestHelper.assert_eq(
        [ResourceGrowthSystem._tree_timer, ResourceGrowthSystem._resource_timer],
        [420.0, 480.0],
        "growth of tiberium"
    )
    var tank_queue := ProductionManager.get_queue_key(0, "VehicleType")
    TestHelper.assert_true(is_equal_approx(_factory_bonus(tank_queue), 1.0), "one factory")
    _spawn(BARRACKS, Vector2i(26, 40))
    TestHelper.assert_true(is_equal_approx(_factory_bonus(tank_queue), 2.0), "a second one")

    var plant := _spawn("GDI_POWER_PLANT", Vector2i(26, 32))
    var upgrades := UpgradeHostComponent.of(plant)
    for i in 3:
        TestHelper.assert_true(upgrades.install(_data("GDI_POWER_TURBINE")), "a third upgrade fits")
    TestHelper.assert_eq(
        (plant.get_node("PowerComponent") as PowerComponent).power, 3555, "power with upgrades"
    )
    TestHelper.assert_eq(
        (plant.get_node("FoundationComponent") as FoundationComponent).foundation,
        Vector2i(3, 2),
        "cells it takes"
    )
    var refinery := _spawn("GDI_REFINERY", Vector2i(30, 22))
    TestHelper.assert_eq(
        (refinery.get_node("FreeUnitComponent") as FreeUnitComponent).free_unit_id,
        SOLDIER,
        "free unit"
    )
    var yard: Node3D = BuildingManager._buildings[0]["node"]
    TestHelper.assert_eq(
        (yard.get_node("DeployComponent") as DeployComponent).undeploys_into, SOLDIER, "packs into"
    )
    var cameo: Button = _sidebar()._create_cameo(_data("GDI_POWER_PLANT"))
    TestHelper.assert_true(cameo.tooltip_text.contains("$7\n"), "price in the sidebar")
    cameo.free()
    TestHelper.finish_model_loads()
    ShroudSystem._growth_timer = 500.0

    _play()
    TestHelper.assert_eq(ShroudSystem._growth_timer, 0.0, "next: the shroud starts anew as well")
    TestHelper.assert_eq(
        EconomyManager.get_balance(0), GameContext.current.rules.starting_credits, "next: credits"
    )
    TestHelper.assert_eq(
        ResourceGrowthSystem._tree_timer,
        GameContext.current.rules.tree_growth_rate * 60.0,
        "next: growth does not wait for the interval of the last match"
    )
    TestHelper.assert_eq(PlayerManager.get_player_data(0).tech_level, 10, "next: tech level")
    _spawn(BARRACKS, Vector2i(26, 40))
    var soldiers := ProductionManager.get_queue_key(0, "InfantryType")
    TestHelper.assert_true(is_equal_approx(_factory_bonus(soldiers), 1.4), "next: speed")
    _teardown()


## The end of a match in the middle of everything that could carry its values along.
func test_nothing_survives_the_match() -> void:
    _setup()
    var game := _data(SOLDIER)
    var game_strength := game.strength
    var patch := {
        "global": {"multiple_factory": 1.0, "growth_rate": 900},
        "entities": {SOLDIER: {"strength": 91, "cost": 33}, SANDBAGS: {"buildable": true}},
    }
    var endings: Dictionary[String, Callable] = {
        "another map": _play,
        "the same mission without changes": _play.bind({}),
        "a switch of the game": _switch_game,
        "the World leaving the tree": _remove_world,
    }
    for ending: String in endings:
        _play(patch)
        TestHelper.assert_eq(_data(SOLDIER).strength, 91, "fixture: the map changes values")
        var soldier := _spawn(SOLDIER, Vector2i(34, 27))
        var selected := soldier.get_node("SelectComponent") as SelectComponent
        SelectionManager.select_entity(selected)
        _spawn(BARRACKS, Vector2i(26, 40))
        Cheats.no_build_time = true
        ProductionManager.start_production(0, _data(SANDBAGS))
        ProductionManager._process(0.1)
        Cheats.no_build_time = false
        EntityPlacer.start_placing(_data(SANDBAGS))
        BuildingManager.enter_build_mode(_data(SANDBAGS))
        ProductionManager.start_production(0, _data(SOLDIER), 2)
        ProductionManager._process(0.1)
        TestHelper.assert_eq(
            ProductionManager.get_queue_count(0, _data(SOLDIER)), 2, "fixture: two in training"
        )

        endings[ending].call()
        _expect_base("after " + ending)
        _play()
        _expect_base("in the match after " + ending)
        TestHelper.assert_eq(
            ProductionManager.get_queue_count(0, _data(SOLDIER)), 0, "nobody is in training"
        )
        TestHelper.assert_true(not BuildingManager.is_build_mode, "nothing is being placed")
        TestHelper.assert_true(not EntityPlacer.is_placing(), "nor with the cheat")
        for select: SelectComponent in SelectionManager.selected_entities:
            TestHelper.assert_true(select != selected, "nobody is selected")
        TestHelper.assert_true(not _listed().has(SANDBAGS), "no sandbags")
        ProductionManager.start_production(0, _data(SOLDIER))
        ProductionManager._process(0.1)
        var key := ProductionManager.get_queue_key(0, "InfantryType")
        var item: ProductionQueue = ProductionManager.get_queue_items(key)[0]
        TestHelper.assert_true(item.entity_data == game, "the game's own soldier is trained")
        var health := _spawn(SOLDIER, Vector2i(34, 27)).get_node("HealthComponent")
        TestHelper.assert_eq(health.max_health, game_strength, "and as strong as ever")
        ProductionManager.cancel_production(0, key, 0)
    _teardown()


func _switch_game() -> void:
    GameContext.select_game("")
    # The World of the old match is still there, and ends it later.
    RulesPatch.end_match()
    TestHelper.assert_true(GameContext.rules == null, "no game, no rules")
    TestHelper.assert_eq(EntityFactory.get_entities().size(), 0, "and no entities")
    GameContext.select_game("ts")


func _remove_world() -> void:
    var world := World.get_active()
    world.get_parent().remove_child(world)
    world.queue_free()


func test_messages() -> void:
    _setup()
    var said := _warnings_of(
        (
            _play
            . bind(
                {
                    "enities": {},
                    "global": {"build_sped": 1, "starting_credits": 5.5, "land_types": {"x": {}}},
                    "weapons": 5,
                    "warheads": {"SA": {"armor_damage_multipliers": {"nome": 1}}},
                    "entities":
                    {
                        "GDI_SANDBAG": {"buildable": true},
                        SANDBAGS:
                        {
                            "buildabel": true,
                            "buildable": "yes",
                            "strength": "strong",
                            "cost": null,
                            "speed": [1],
                            "owner": "GDI",
                            "foundation": [1.5, 1],
                            "pip_color": "greenish",
                            "entity_type": "Boat",
                            "weapons": ["Minigum"],
                            "art_data": 7,
                            "weapon_mount_groups": [{}],
                            "id": "OTHER",
                            "height": 3,
                        },
                        SOLDIER: 5,
                        BARRACKS: {"strength": 0},
                    },
                },
                {"entities": {"NOBODY_KNOWS_THIS": {}}}
            )
        )
    )
    said.sort()
    var bags := "map.json: entities.%s." % SANDBAGS
    var expected: Array[String] = [
        'map.json: enities: unknown category, did you mean "entities"?',
        'map.json: global.build_sped: unknown field, did you mean "build_speed"?',
        "map.json: global.starting_credits: expected a whole number from 0 to 1000000000, got 5.5",
        "map.json: global.land_types: cannot be changed here",
        "map.json: weapons: expected a table",
        "map.json: warheads.SA: SA: armor_damage_multipliers references unknown armor type 'nome'",
        'map.json: entities.GDI_SANDBAG: unknown id, did you mean "GDI_SANDBAGS"?',
        bags + 'buildabel: unknown field, did you mean "buildable"?',
        bags + 'buildable: expected true or false, got "yes"',
        bags + 'strength: expected a whole number from 0 to 1000000000, got "strong"',
        bags + "cost: expected a whole number from 0 to 1000000000, got null",
        bags + "speed: expected a number from 0 to 1000, got [1.0]",
        bags + 'owner: expected a list of texts, got "GDI"',
        bags + "foundation: expected two whole numbers like [1, 2] from 1 to 16, got [1.5,1.0]",
        bags + 'pip_color: expected a color like "#ff8000", got "greenish"',
        (
            bags
            + "entity_type: expected one of Infantry, Vehicle, Building, Aircraft, Terrain, "
            + 'Overlay, Smudge, got "Boat"'
        ),
        bags + 'weapons: unknown id "Minigum", did you mean "Minigun"?',
        bags + "art_data: expected an id of ArtData, got 7.0",
        bags + "weapon_mount_groups: expected a list of WeaponMountGroupData ids, got [{}]",
        bags + "id: cannot be changed",
        "map.json: entities.%s: expected a table with the changed fields" % SOLDIER,
        "map.json: entities.%s: %s: strength must be > 0" % [BARRACKS, BARRACKS],
        (
            "map.json: entities.%s: %s: buildable building must have strength > 0"
            % [BARRACKS, BARRACKS]
        ),
        "mission patched: entities.NOBODY_KNOWS_THIS: unknown id",
    ]
    expected.sort()
    TestHelper.assert_eq("\n".join(said), "\n".join(expected), "one message per problem")
    var data := _data(SANDBAGS)
    TestHelper.assert_eq(data.height, 3.0, "the rest of the patch is applied")
    TestHelper.assert_eq([data.id, data.strength], [SANDBAGS, 250], "wrong values are not")

    said = _warnings_of(_play.bind("nonsense"))
    TestHelper.assert_eq(
        said, ["map.json: rules: expected a table"] as Array[String], "rules of a wrong type"
    )
    said = _warnings_of(_play)
    TestHelper.assert_eq(said.size(), 0, "a map without rules says nothing")
    _teardown()


## Numbers with which the game would hang, use up the memory, divide by zero or pay for a unit.
func test_numbers_out_of_range_are_refused() -> void:
    _setup()
    var weapon := _data(SOLDIER).weapons[0].id
    var refused: Array[Array] = [
        ["global", "", "logic_fps", 0],
        ["global", "", "default_projectile_speed", 1e300],
        ["global", "", "shared_slots_per_cell", 1000000000],
        ["global", "", "tree_spawn_radius", 1000000000],
        ["global", "", "ramp_accel_time", 0],
        ["entities", SOLDIER, "cost", -100],
        ["entities", SOLDIER, "cost", 1e30],
        ["entities", SOLDIER, "points", 1e30],
        ["entities", SOLDIER, "sight", 1000000000],
        ["entities", SOLDIER, "speed", -1],
        ["entities", SOLDIER, "speed", NAN],
        ["entities", SOLDIER, "speed", INF],
        ["entities", SOLDIER, "fence_range", 1000000000],
        ["entities", SOLDIER, "radius_cells", 1000000000],
        ["entities", SOLDIER, "foundation", [1000000000, 1]],
        ["entities", SOLDIER, "foundation", [1, 0]],
        ["entities", SOLDIER, "hitbox_size", [1, 1, -1]],
        ["entities", SOLDIER, "spawn_offset", [0, 1e300, 0]],
        ["entities", SOLDIER, "storage_capacity", {"tiberium": 1e30}],
        ["entities", SOLDIER, "storage_capacity", {"tiberium": {"a": 1}}],
        ["entities", SOLDIER, "bib_cells", [[0, 1e30]]],
        ["weapons", weapon, "attack_range", 1000000000],
        ["weapons", weapon, "laser_duration", 1000000000],
        ["warheads", "SA", "armor_damage_multipliers", {"light": 1e300}],
    ]
    for case in refused:
        var fields := {case[2]: case[3]}
        var patch: Dictionary = {case[0]: fields if case[0] == "global" else {case[1]: fields}}
        var said := _warnings_of(_start_match.bind(patch))
        TestHelper.assert_eq(said.size(), 1, "one message: %s" % [case])
        TestHelper.assert_true(
            " ".join(said).contains("." + case[2] + ": "), "names the field: %s" % [said]
        )
        TestHelper.assert_eq(_value_of(case), _value_of(case, true), "no change: %s" % [case])
    _teardown()


## A mod can be much stronger and larger than the original.
func test_large_numbers_are_accepted() -> void:
    _setup()
    var weapon := _data(SOLDIER).weapons[0].id
    var accepted: Array[Array] = [
        ["global", "", "max_damage", 1000000],
        ["global", "", "starting_credits", 1000000000],
        ["entities", SOLDIER, "strength", 1000000],
        ["entities", SOLDIER, "cost", 0],
        ["entities", SOLDIER, "sight", 30],
        ["entities", SOLDIER, "speed", 200.0],
        ["entities", SOLDIER, "foundation", Vector2i(12, 12)],
        ["weapons", weapon, "damage", -1000000],
        ["weapons", weapon, "attack_range", 60.0],
    ]
    for case in accepted:
        var value: Variant = case[3]
        var fields := {case[2]: [value.x, value.y] if value is Vector2i else value}
        var patch: Dictionary = {case[0]: fields if case[0] == "global" else {case[1]: fields}}
        var said := _warnings_of(_start_match.bind(patch))
        TestHelper.assert_eq(said, [] as Array[String], "no message: %s" % [case])
        TestHelper.assert_eq(_value_of(case), var_to_str(value), "in effect: %s" % [case])
    RulesPatch.end_match()
    _teardown()


func test_a_harvester_that_cannot_move() -> void:
    _setup()
    _play({"entities": {"GDI_HARVESTER": {"speed": 0}}})
    var harvester := _spawn("GDI_HARVESTER", Vector2i(34, 27))
    TestHelper.assert_true(not harvester.has_node("MovementController"), "fixture: it cannot move")
    var harvest := harvester.get_node("HarvestComponent") as HarvestComponent
    harvest.set_target_node(_spawn("TIBERIUM_GREEN_01", Vector2i(38, 27)))
    TestHelper.assert_eq(
        harvest._state, HarvestComponent.State.SEEK_NODE, "waits, without an error"
    )
    _teardown()


## Nobody can reserve the cell of a structure. A search that finds one there again and again
## never ends: the next one starts in the same frame.
func test_a_structure_that_counts_as_a_resource() -> void:
    _setup()
    var crystals := {"resource_category": "tiberium", "resource_type_id": "tiberium_green"}
    _play({"entities": {BARRACKS: crystals}})
    var harvester := _spawn("GDI_HARVESTER", Vector2i(34, 27))
    var harvest := harvester.get_node("HarvestComponent") as HarvestComponent
    var crystal := _spawn("TIBERIUM_GREEN_01", Vector2i(38, 27))
    harvest._assess_next_action()
    TestHelper.assert_true(harvest._current_resource == crystal, "fixture: takes the crystal")
    harvest._release_resource_cell()
    crystal.free()
    harvest._assess_next_action()
    var state := harvest._state
    # Ends the search, which would hang the test run.
    harvester.free()
    TestHelper.assert_eq(state, HarvestComponent.State.HIBERNATE, "leaves the structure alone")
    _teardown()


## The values of a match without the match, which takes a second to load.
func _start_match(patch: Dictionary) -> void:
    RulesPatch.start_match([{"source": "patch", "rules": patch}])


## The value that a case of the tests above is about, in the match or in the game.
func _value_of(case: Array, of_game: bool = false) -> String:
    if of_game:
        RulesPatch.end_match()
    var entry: Resource = GameContext.rules
    match case[0]:
        "entities":
            entry = _data(SOLDIER)
        "weapons":
            entry = _data(SOLDIER).weapons[0]
        "warheads":
            entry = GameContext.rules.get_warhead("SA")
    return var_to_str(entry.get(case[2]))


func test_the_values_of_the_game_are_in_range() -> void:
    var rules := GameContext.rules
    var entries: Array = [rules] + rules.projectiles.values() + rules.warheads.values()
    for data: EntityData in EntityFactory.get_entities().values():
        entries.append_array([data] + data.weapons + data.elite_weapons)
    var checked := 0
    for entry: Resource in entries:
        var fields := DataFields.fields_of(entry)
        for field in fields:
            var value: Variant = entry.get(field)
            if value is Vector2i or value is Vector3:
                value = [value.x, value.y] + ([value.z] if value is Vector3 else [])
            elif (
                not (value is int or value is float) or fields[field]["hint"] == PROPERTY_HINT_ENUM
            ):
                continue
            var errors: Array[String] = []
            DataFields.apply(entry.duplicate(), {field: value}, errors)
            if errors:
                TestHelper.fail("%s: %s" % [entry.resource_path, errors[0]])
            checked += 1
    TestHelper.assert_true(checked > 1000, "fixture: %d numbers were checked" % checked)


## Every text of a patch names a resource whose script leaves a mark as soon as it is loaded.
func test_texts_are_never_loaded() -> void:
    _setup()
    var path := DIR + "hostile.tres"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(FOREIGN_MAP_TEST.HOSTILE_RESOURCE)
    file.close()
    var entity := _hostile_fields(_data(SOLDIER), path)
    entity["weapons"] = [path]
    entity["art_data"] = path
    entity["voice_data"] = path
    var weapon := _data(SOLDIER).weapons[0]
    var warhead := _hostile_fields(GameContext.rules.get_warhead(weapon.warhead), path)
    warhead["impact_fx"] = path
    # Without these three the shot would not get as far as the other texts.
    var weapon_fields := _hostile_fields(weapon, path)
    weapon_fields.erase("warhead")
    weapon_fields.erase("projectile")
    var projectile := GameContext.rules.get_projectile(weapon.projectile)
    _play(
        {
            "entities": {SOLDIER: entity, path: {"weapons": [path]}},
            "weapons": {weapon.id: weapon_fields},
            "warheads": {weapon.warhead: warhead},
            "projectiles": {weapon.projectile: _hostile_fields(projectile, path)},
        }
    )
    TestHelper.assert_eq(_data(SOLDIER).display_name, path, "fixture: the texts are in effect")
    var soldier := _spawn(SOLDIER, Vector2i(34, 27))
    var target := _spawn(SOLDIER, Vector2i(34, 28))
    var combat := soldier.get_node("CombatComponent") as CombatComponent
    TestHelper.assert_eq(combat.weapons[0].sound_report, path, "fixture: also in the weapon")
    combat._fire_weapon(combat.weapons[0], target)
    var health := target.get_node("HealthComponent") as HealthComponent
    health.take_damage(100000, weapon.warhead)
    _sidebar()._create_cameo(_data(SOLDIER)).free()
    TestHelper.finish_model_loads()
    TestHelper.assert_true(not Engine.has_meta(FOREIGN_MAP_TEST.MARK), "nothing was loaded")
    ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
    TestHelper.assert_true(
        Engine.has_meta(FOREIGN_MAP_TEST.MARK), "fixture: loading it runs the script"
    )
    Engine.remove_meta(FOREIGN_MAP_TEST.MARK)
    _teardown()


func _hostile_fields(resource: Resource, path: String) -> Dictionary:
    var out := {}
    var fields := DataFields.fields_of(resource)
    for field in fields:
        if fields[field]["type"] == TYPE_STRING and field != "id":
            out[field] = path
        elif fields[field]["type"] == TYPE_PACKED_STRING_ARRAY:
            out[field] = [path]
    return out


## The map editor shows the values of the game, also for a map that changes some.
func test_map_editor_has_the_values_of_the_game() -> void:
    _setup()
    var game := _data(SOLDIER)
    var patch := {"entities": {SOLDIER: {"strength": 91}}}
    _play(patch, {}, [{"id": SOLDIER, "cell": "33,33", "player_id": 0}])
    _tree().root.remove_child(_scene)
    _expect_base("when the main scene is closed")
    var editor := MAP_EDITOR_SCENE.instantiate()
    _tree().root.add_child(editor)
    editor._save_load._on_load_file_selected(DIR + "map.json")
    var node: Node3D = editor._painted_entities["33,33"]["node"]
    var health := node.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(health.max_health, game.strength, "the map's soldier in the editor")
    _expect_base("in the map editor")
    editor._save_load._on_save_file_selected(DIR + "saved.json")
    var saved: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "saved.json"))
    TestHelper.assert_eq(saved["rules"], JSON.parse_string(JSON.stringify(patch)), "and saved")
    _tree().root.remove_child(editor)
    editor.free()
    _teardown()
