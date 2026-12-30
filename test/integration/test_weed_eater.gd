extends Node

# The weed eater harvests veins and unloads them at the Tiberium Waste Facility (#732), with
# factory-spawned entities and every component ticked together.

const SAVE_LOAD := preload("res://scripts/editor/EditorSaveLoad.gd")
const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const PLAYER: int = 0
const WEED_EATER: String = "NOD_WEED_EATER"
const FACILITY: String = "NOD_TIBERIUM_WASTE_FACILITY"
const HARVESTER: String = "GDI_HARVESTER"
const REFINERIES: Array[String] = ["GDI_REFINERY", "NOD_REFINERY"]
const VEINS: String = "VEINS"
const CRYSTAL: String = "TIBERIUM_RIPARIUS"
const TREE: String = "TIBERIUM_TREE"
const WEED: String = "weed"
const UNLOADING: int = DockClientComponent.State.UNLOADING
const HARVESTING: int = HarvestComponent.State.HARVESTING
## The original gives the weed eater `Storage=7`, and the pool holds `WeedCapacity=56`.
const FULL_LOAD: float = 7.0
const POOL_LOADS: int = 8
## Value of a bale in `vein.tres`.
const WEED_VALUE: int = 10

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _em: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _strays: Array[Node] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    # Fields left behind by earlier suites must not attract the harvester.
    _strays = Engine.get_main_loop().get_nodes_in_group("resources")
    for stray in _strays:
        stray.remove_from_group("resources")


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    for stray in _strays:
        if is_instance_valid(stray):
            stray.add_to_group("resources")
    _strays.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, offset: Vector2i) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": PLAYER,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _spawn_field(id: String, origin: Vector2i, size: Vector2i) -> Array[Node3D]:
    var field: Array[Node3D] = []
    for x in size.x:
        for z in size.y:
            field.append(_spawn(id, origin + Vector2i(x, z)))
    return field


func _tick(frames: int) -> void:
    for i in frames:
        _sh._physics_process(DT)
        for entity in _entities:
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            var mover := entity.get_node_or_null("MovementController")
            if mover:
                mover._physics_process(DT)
            for part in [
                "DockHostComponent",
                "DockUnloadComponent",
                "DockClientComponent",
                "HarvestComponent",
            ]:
                var component := entity.get_node_or_null(part)
                if component and component.is_processing():
                    component._process(DT)


func _tick_until(done: Callable, max_seconds: float) -> bool:
    for i in int(max_seconds / DT):
        if done.call():
            return true
        _tick(1)
    return done.call()


func _harvest(entity: Node3D) -> HarvestComponent:
    return entity.get_node("HarvestComponent") as HarvestComponent


func _client(entity: Node3D) -> DockClientComponent:
    return entity.get_node("DockClientComponent") as DockClientComponent


func _cargo(entity: Node3D) -> Dictionary:
    return (entity.get_node("TransportComponent") as TransportComponent).cargo


func _bales_of(field: Array[Node3D]) -> float:
    var total := 0.0
    for node in field:
        if is_instance_valid(node) and not node.is_queued_for_deletion():
            total += (node.get_node("ResourceComponent") as ResourceComponent).get_amount()
    return total


## The cursor that `unit` offers over `target`, or -1 without an order.
func _order(unit: Node3D, target: Node3D) -> int:
    var cell := CellUtil.world_to_cell(target.global_position)
    var order := _harvest(unit).get_order_for_target(target, cell, target.global_position, {})
    return order.cursor if order else -1


# --- The whole round ---


func test_weed_eater_collects_veins_and_unloads_at_the_facility() -> void:
    _setup()
    var facility := _spawn(FACILITY, Vector2i.ZERO)
    var origin := CellUtil.world_to_cell_origin(facility.global_position, Vector2i(3, 3))
    # Nearer than the veins: what a weed eater that takes tiberium would go for.
    var crystals := _spawn_field(CRYSTAL, Vector2i(8, 0), Vector2i(1, 2))
    var veins := _spawn_field(VEINS, Vector2i(12, -2), Vector2i(4, 4))
    var weed_eater := _spawn(WEED_EATER, Vector2i(6, 0))
    var weeds: int = _em.get_balance(PLAYER, WEED)
    var credits: int = _em.get_balance(PLAYER)
    var tiberium := _bales_of(crystals)
    var veins_before := _bales_of(veins)

    _harvest(weed_eater)._assess_next_action()
    var docked := _tick_until(
        func() -> bool: return _client(weed_eater).get_state() == UNLOADING, 90.0
    )
    var load := _cargo(weed_eater).duplicate()
    var dock_cell := CellUtil.world_to_cell(weed_eater.global_position) - origin
    var heading := -weed_eater.global_transform.basis.z
    var emptied := _tick_until(func() -> bool: return _harvest(weed_eater).get_cargo() <= 0.0, 30.0)
    var gained: int = _em.get_balance(PLAYER, WEED) - weeds
    var paid: int = _em.get_balance(PLAYER) - credits
    var goes_on := _tick_until(func() -> bool: return _harvest(weed_eater).get_cargo() > 1.0, 60.0)
    var second_load := _cargo(weed_eater).keys()
    var untouched := _bales_of(crystals)
    _teardown()

    TestHelper.assert_eq(veins_before, 16.0, "fixture: 16 cells of veins with one bale each")
    TestHelper.assert_true(tiberium > FULL_LOAD, "fixture: enough tiberium for a load")
    TestHelper.assert_true(docked, "it drives to the facility and unloads")
    TestHelper.assert_eq(load.keys(), ["vein"], "it carries only veins")
    TestHelper.assert_true(
        is_equal_approx(load.get("vein", 0.0), FULL_LOAD), "it is full: %s" % load
    )
    TestHelper.assert_eq(dock_cell, Vector2i(2, 1), "it stands on the middle of the pad")
    TestHelper.assert_true(heading.dot(Vector3.RIGHT) > 0.99, "it faces east: %s" % heading)
    TestHelper.assert_true(emptied, "it gets rid of the whole load")
    TestHelper.assert_eq(gained, int(FULL_LOAD) * WEED_VALUE, "the owner's weeds rise")
    TestHelper.assert_eq(paid, 0, "weeds are no money")
    TestHelper.assert_true(goes_on, "it goes back for more")
    TestHelper.assert_eq(second_load, ["vein"], "and takes veins again")
    TestHelper.assert_eq(untouched, tiberium, "the tiberium is left alone")


func test_facility_holds_the_weeds_of_eight_loads() -> void:
    _setup()
    var before: int = _em.get_storage_capacity(PLAYER, WEED)
    var before_tiberium: int = _em.get_storage_capacity(PLAYER, "tiberium")
    _spawn(FACILITY, Vector2i.ZERO)
    var room: int = _em.get_storage_capacity(PLAYER, WEED) - before
    var room_tiberium: int = _em.get_storage_capacity(PLAYER, "tiberium") - before_tiberium
    _teardown()
    TestHelper.assert_eq(room, POOL_LOADS * int(FULL_LOAD) * WEED_VALUE, "room for weeds")
    TestHelper.assert_eq(room_tiberium, 0, "no room for tiberium")


## Without a facility it fills up and waits. It does not go to the refinery, which would
## refuse the load.
func test_full_weed_eater_waits_for_a_facility() -> void:
    _setup()
    var refinery := _spawn("NOD_REFINERY", Vector2i(-8, 0))
    _spawn_field(VEINS, Vector2i(6, -2), Vector2i(4, 4))
    var weed_eater := _spawn(WEED_EATER, Vector2i(4, 0))
    var weeds: int = _em.get_balance(PLAYER, WEED)
    _harvest(weed_eater)._assess_next_action()
    var filled := _tick_until(
        func() -> bool: return _harvest(weed_eater).get_cargo() >= FULL_LOAD, 90.0
    )
    _tick(600)
    var kept := _harvest(weed_eater).get_cargo()
    var host := refinery.get_node("DockHostComponent") as DockHostComponent
    var at_refinery := host.get_effective_queue_size()
    var gained_before: int = _em.get_balance(PLAYER, WEED) - weeds
    _spawn(FACILITY, Vector2i.ZERO)
    var emptied := _tick_until(func() -> bool: return _harvest(weed_eater).get_cargo() <= 0.0, 60.0)
    var gained: int = _em.get_balance(PLAYER, WEED) - weeds
    _teardown()
    TestHelper.assert_true(filled, "fixture: it fills up")
    TestHelper.assert_eq(kept, FULL_LOAD, "it keeps the load")
    TestHelper.assert_eq(at_refinery, 0, "it does not go to the refinery")
    TestHelper.assert_eq(gained_before, 0, "nothing is booked without a facility")
    TestHelper.assert_true(emptied, "it unloads as soon as there is a facility")
    TestHelper.assert_eq(gained, int(FULL_LOAD) * WEED_VALUE, "the whole load is booked")


func test_load_is_neither_lost_nor_doubled_when_the_facility_goes() -> void:
    for is_sold: bool in [true, false]:
        _setup()
        var facility := _spawn(FACILITY, Vector2i.ZERO)
        var weed_eater := _spawn(WEED_EATER, Vector2i(6, 0))
        _harvest(weed_eater).set_cargo("vein", FULL_LOAD)
        var weeds: int = _em.get_balance(PLAYER, WEED)
        _harvest(weed_eater)._assess_next_action()
        _tick_until(func() -> bool: return _harvest(weed_eater).get_cargo() < FULL_LOAD / 2.0, 60.0)
        if is_sold:
            _bm.sell_building(facility)
        else:
            (facility.get_node("HealthComponent") as HealthComponent).kill()
        facility.free()
        _sh.rebuild()
        _tick(300)
        var rest := _harvest(weed_eater).get_cargo()
        var booked: int = _em.get_balance(PLAYER, WEED) - weeds
        _spawn(FACILITY, Vector2i(0, 8))
        var emptied := _tick_until(
            func() -> bool: return _harvest(weed_eater).get_cargo() <= 0.0, 60.0
        )
        var gained: int = _em.get_balance(PLAYER, WEED) - weeds
        _teardown()
        var label := "sold" if is_sold else "destroyed"
        var missing := FULL_LOAD * WEED_VALUE - rest * WEED_VALUE - booked
        TestHelper.assert_true(rest > 0.0 and booked > 0, "fixture: in the middle, " + label)
        TestHelper.assert_true(absf(missing) < 1.0, "booked and rest add up, " + label)
        TestHelper.assert_true(emptied, "the rest goes to the next facility, " + label)
        # What the lost facility had not booked yet is less than one.
        var whole := int(FULL_LOAD) * WEED_VALUE
        TestHelper.assert_true(gained in [whole - 1, whole], "%d booked, %s" % [gained, label])


# --- Who takes what ---


func test_tiberium_harvester_ignores_veins() -> void:
    _setup()
    var veins := _spawn_field(VEINS, Vector2i(3, 0), Vector2i(2, 2))
    var harvester := _spawn(HARVESTER, Vector2i.ZERO)
    _harvest(harvester)._assess_next_action()
    _tick(600)
    var left := _bales_of(veins)
    var cargo := _harvest(harvester).get_cargo()
    _spawn(CRYSTAL, Vector2i(-4, 0))
    var collects := _tick_until(
        func() -> bool: return _harvest(harvester)._state == HARVESTING, 30.0
    )
    _teardown()
    TestHelper.assert_eq(left, 4.0, "the veins stay")
    TestHelper.assert_eq(cargo, 0.0, "it stays empty")
    TestHelper.assert_true(collects, "it takes tiberium as soon as there is some")


func test_orders_are_offered_only_for_what_the_harvester_can_carry() -> void:
    _setup()
    var veins := _spawn(VEINS, Vector2i(8, 0))
    var crystal := _spawn(CRYSTAL, Vector2i(8, 3))
    var facility := _spawn(FACILITY, Vector2i.ZERO)
    var refinery := _spawn("NOD_REFINERY", Vector2i(0, 8))
    var weed_eater := _spawn(WEED_EATER, Vector2i(12, 0))
    # Of the other side, like the owner of a captured refinery has it.
    var harvester := _spawn(HARVESTER, Vector2i(12, 3))
    var offered := {
        "weed eater, veins": _order(weed_eater, veins),
        "weed eater, tiberium": _order(weed_eater, crystal),
        "weed eater, facility": _order(weed_eater, facility),
        "weed eater, refinery": _order(weed_eater, refinery),
        "harvester, veins": _order(harvester, veins),
        "harvester, tiberium": _order(harvester, crystal),
        "harvester, facility": _order(harvester, facility),
        "harvester, captured refinery": _order(harvester, refinery),
    }
    _teardown()
    var expected := {
        "weed eater, veins": CursorState.Type.HARVEST,
        "weed eater, tiberium": -1,
        "weed eater, facility": CursorState.Type.ENTER,
        "weed eater, refinery": -1,
        "harvester, veins": -1,
        "harvester, tiberium": CursorState.Type.HARVEST,
        "harvester, facility": -1,
        "harvester, captured refinery": CursorState.Type.ENTER,
    }
    for label: String in expected:
        TestHelper.assert_eq(offered[label], int(expected[label]), label)


## A dock without a list of categories takes everything. Each kind has its own value and
## its own storage.
func test_mixed_load_is_booked_by_category() -> void:
    _setup()
    var refinery := _spawn("NOD_REFINERY", Vector2i.ZERO)
    var unload := refinery.get_node("DockUnloadComponent") as DockUnloadComponent
    unload.accepted_resource_categories = PackedStringArray()
    var harvester := _spawn(HARVESTER, Vector2i(6, 0))
    _harvest(harvester).set_cargo("tiberium_green", 4.0)
    _harvest(harvester).set_cargo("vein", 2.0)
    var tiberium: int = _em.get_balance(PLAYER, "tiberium")
    var weeds: int = _em.get_balance(PLAYER, WEED)
    _harvest(harvester).set_target_refinery(refinery)
    var emptied := _tick_until(func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 30.0)
    var gained_tiberium: int = _em.get_balance(PLAYER, "tiberium") - tiberium
    var gained_weeds: int = _em.get_balance(PLAYER, WEED) - weeds
    _teardown()
    TestHelper.assert_true(emptied, "fixture: it unloads")
    TestHelper.assert_eq(gained_tiberium, 100, "4 bales of green tiberium")
    TestHelper.assert_eq(gained_weeds, 2 * WEED_VALUE, "2 bales of veins")


## Every load pays its whole value when the harvester is empty, not only with the next one.
func test_refinery_pays_the_whole_value_of_each_load() -> void:
    var loads: Dictionary[String, int] = {"tiberium_green": 700, "tiberium_blue": 1120}
    for id in REFINERIES:
        _setup()
        var refinery := _spawn(id, Vector2i.ZERO)
        var harvester := _spawn(HARVESTER, Vector2i(6, 0))
        for type: String in loads:
            var credits: int = _em.get_balance(PLAYER)
            _harvest(harvester).set_cargo(type, 28.0)
            _harvest(harvester).set_target_refinery(refinery)
            var emptied := _tick_until(
                func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 60.0
            )
            var paid: int = _em.get_balance(PLAYER) - credits
            TestHelper.assert_true(emptied, "fixture: %s unloads at %s" % [type, id])
            TestHelper.assert_eq(paid, loads[type], "%s at %s" % [type, id])
        _teardown()


## `tiberium.tres` is such a type: its id is the name of the category.
func test_type_without_a_category_goes_to_the_storage_of_its_own_name() -> void:
    _setup()
    var saved := GlobalRules.get_current()
    var spice := ResourceType.new()
    spice.id = "spice"
    spice.value = 5.0
    var rules := saved.duplicate() as GlobalRules
    rules.resource_types = saved.resource_types.duplicate()
    rules.resource_types["spice"] = spice
    _ef.set_global_rules(rules)
    var refinery := _spawn("NOD_REFINERY", Vector2i.ZERO)
    var unload := refinery.get_node("DockUnloadComponent") as DockUnloadComponent
    unload.accepted_resource_categories = PackedStringArray(["spice", "tiberium"])
    var harvester := _spawn(HARVESTER, Vector2i(6, 0))
    _harvest(harvester).set_cargo("spice", 4.0)
    _harvest(harvester).set_cargo("tiberium", 2.0)
    var before: int = _em.get_balance(PLAYER, "tiberium")
    _harvest(harvester).set_target_refinery(refinery)
    var emptied := _tick_until(func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 30.0)
    var gained: int = _em.get_balance(PLAYER, "spice")
    var gained_tiberium: int = _em.get_balance(PLAYER, "tiberium") - before
    _ef.set_global_rules(saved)
    PlayerManager.get_player_data(PLAYER).stored_by_category.erase("spice")
    _teardown()
    TestHelper.assert_true(emptied, "fixture: it unloads")
    TestHelper.assert_eq(gained, 20, "4 bales of spice at 5")
    TestHelper.assert_eq(gained_tiberium, 50, "2 bales of tiberium at 25")


# --- Veins on the map ---


## As the map editor writes them: a field that is half eaten stays so.
func test_veins_of_a_map_file_can_be_harvested() -> void:
    _setup()
    var cell := CENTER + Vector2i(4, 0)
    var saved: Dictionary = SAVE_LOAD.build_entity_entry(
        {"id": VEINS, "current_health": 200, "cell": "%d,%d" % [cell.x, cell.y]}
    )
    var path := "user://test_weed_eater_map.json"
    TerrainSystem.export_to_json(path, {"entities": [saved]})
    var root := Node3D.new()
    root.set_meta("is_map_editor", true)
    Engine.get_main_loop().root.add_child(root)
    var loaded := MapLoader.load_map_into(path, root)
    DirAccess.remove_absolute(path)
    var weed_eater := _spawn(WEED_EATER, Vector2i.ZERO)
    var node := loaded[0]["node"] as Node3D if loaded.size() == 1 else null
    var bales := (node.get_node("ResourceComponent") as ResourceComponent).get_amount()
    _harvest(weed_eater)._assess_next_action()
    var targeted := _harvest(weed_eater)._current_resource == node
    _tick_until(func() -> bool: return _harvest(weed_eater).get_cargo() >= 0.49, 30.0)
    var cargo := _harvest(weed_eater).get_cargo()
    _teardown()
    root.free()
    TestHelper.assert_eq(bales, 0.5, "half a bale is left of it")
    TestHelper.assert_true(targeted, "the weed eater goes for it")
    TestHelper.assert_true(absf(cargo - 0.5) < 0.01, "and takes that half: %f" % cargo)


## Without a veinhole they stay as they are. The tree next to them seeds tiberium around
## crystals, which shows that the spot is free for it.
func test_veins_next_to_a_tiberium_tree_do_not_spread() -> void:
    var spreads: Dictionary[String, bool] = {}
    for id: String in [VEINS, CRYSTAL]:
        _setup()
        var tree := _spawn(TREE, Vector2i(-3, 0))
        var source := _spawn(id, Vector2i.ZERO)
        var saved: Array = ResourceGrowthSystem._cached_trees
        ResourceGrowthSystem._cached_trees = [tree]
        for i in 60:
            ResourceGrowthSystem._process_resource(source, GlobalRules.get_current())
        ResourceGrowthSystem._cached_trees = saved
        var grown := 0
        for node in Engine.get_main_loop().get_nodes_in_group("resources"):
            if node != source and node != tree:
                grown += 1
                _entities.append(node)
        spreads[id] = grown > 0
        _teardown()
    TestHelper.assert_true(spreads[CRYSTAL], "fixture: a crystal spreads there")
    TestHelper.assert_true(not spreads[VEINS], "veins do not")
