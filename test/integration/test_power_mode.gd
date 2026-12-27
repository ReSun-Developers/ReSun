extends Node

# Power mode (#655): the player switches own structures off and on. Shipped structures come
# through EntityFactory.spawn and are clicked through OrderSystem like a click on the map.
# The rules are those of the original: who can be switched is `TogglePower` plus a drain or
# `Powered=yes`, a switched-off structure drains nothing, and low power is a second reason
# to be offline that has nothing to do with the switch.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const OWN: int = 0
const ENEMY: int = 1
const PLANT: String = "GDI_POWER_PLANT"
const RADAR: String = "GDI_RADAR"
const DEPOT: String = "GDI_SERVICE_DEPOT"
const BARRACKS: String = "GDI_BARRACKS"
const TOWER: String = "GDI_COMPONENT_TOWER"
const RIFLE: String = "GDI_LIGHT_INFANTRY"
const QUEUE: String = "0:InfantryType"
const POWER: int = CursorState.Type.POWER
const BLOCKED: int = CursorState.Type.POWER_BLOCKED
const CLIP: String = "res://__power_mode_clip__.tscn"
const SIDEBAR: PackedScene = preload("res://scenes/ui/Sidebar.tscn")

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _bm: Node = null
var _pm: Node = null
var _am: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _saved: Dictionary = {}


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    var player: PlayerData = _pm.get_player_data(OWN)
    _saved = {
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "free": player.free_credits,
        "stored": player.stored_by_category.duplicate(),
        "tech": player.tech_level,
        "teams": range(2).map(func(id: int) -> int: return _pm.get_player_data(id).team_id),
    }
    PrerequisiteSystem._player_buildings.clear()
    player.free_credits = 10000
    player.stored_by_category.clear()
    player.tech_level = 10
    for id in 2:
        _pm.get_player_data(id).team_id = id
    ShroudSystem.explore_area(OWN, CENTER, 25)
    _sh.rebuild()
    OrderSystem.set_generator(PowerOrderGenerator.new())


func _teardown() -> void:
    # Shots of the defenses are children of the root.
    for child in _tree().root.get_children():
        if child is ProjectileController:
            child.free()
    OrderSystem.cancel()
    _sm.deselect_all()
    _entities.append_array(_soldiers())
    ProductionManager._queues.erase(QUEUE)
    ProductionManager._active_index.erase(QUEUE)
    ProductionManager._deduction_accums.erase(QUEUE)
    ProductionManager._ready_to_spawn.erase(OWN)
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    BatchLoader._cache.erase(CLIP)
    var player: PlayerData = _pm.get_player_data(OWN)
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    player.free_credits = _saved["free"]
    player.stored_by_category = _saved["stored"]
    player.tech_level = _saved["tech"]
    for id in 2:
        _pm.get_player_data(id).team_id = _saved["teams"][id]
    ShroudSystem.cover_shroud(OWN)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(
    id: String, offset: Vector2i, player_id: int = OWN, placement: Dictionary = {}
) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": _tree().root,
    }
    info.merge(placement)
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _power(entity: Node3D) -> PowerComponent:
    return entity.get_node("PowerComponent") as PowerComponent


func _resolve(target: Node3D) -> OrderResolution:
    var pos := target.global_position
    return OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, {})


## One click on `target`. Returns the cursor that the player saw.
func _click(target: Node3D) -> int:
    var resolution := _resolve(target)
    OrderSystem.issue(resolution.orders)
    return resolution.cursor


func _watch(entity: Node3D) -> Array[bool]:
    var changes: Array[bool] = []
    _power(entity).power_state_changed.connect(func(on: bool) -> void: changes.append(on))
    return changes


# --- the grid -----------------------------------------------------------------


func test_switched_off_radar_stops_and_drains_nothing_until_it_is_switched_on() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var radar := _spawn(RADAR, Vector2i.ZERO)
    var component := radar.get_node("RadarComponent") as RadarComponent
    TestHelper.assert_eq(PowerGrid.get_drain(OWN), 50, "the radar drains 50")
    TestHelper.assert_true(component.has_radar(), "and works")
    TestHelper.assert_eq(_click(radar), POWER, "it can be switched")
    TestHelper.assert_eq(PowerGrid.get_drain(OWN), 0, "off, it drains nothing")
    TestHelper.assert_true(not component.has_radar(), "and does not work")
    TestHelper.assert_eq(_click(radar), POWER, "it can be switched again")
    TestHelper.assert_eq(PowerGrid.get_drain(OWN), 50, "on, it drains 50 again")
    TestHelper.assert_true(component.has_radar(), "and works again")
    _teardown()


func test_switching_one_off_ends_the_low_power_of_the_others() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var center := _spawn("GDI_UPGRADE_CENTER", Vector2i(6, 0))
    var radar := _spawn(RADAR, Vector2i.ZERO)
    TestHelper.assert_true(PowerGrid.is_low_power(OWN), "100 against 150 is low power")
    TestHelper.assert_true(not _power(radar).is_online, "the radar is offline")
    _click(center)
    TestHelper.assert_true(not PowerGrid.is_low_power(OWN), "100 against 50 is enough")
    TestHelper.assert_true(_power(radar).is_online, "the radar works")
    TestHelper.assert_true(not _power(center).is_online, "the switched-off one does not")
    _teardown()


func test_switched_off_structure_stays_off_through_a_blackout() -> void:
    _setup()
    var plant := _spawn(PLANT, Vector2i(-6, 0))
    var radar := _spawn(RADAR, Vector2i.ZERO)
    var other := _spawn("GDI_FIRESTORM_GENERATOR", Vector2i(6, 0))
    _click(radar)
    var changes := _watch(radar)
    plant.free()
    TestHelper.assert_true(PowerGrid.is_low_power(OWN), "the blackout is there")
    _spawn(PLANT, Vector2i(-6, 0))
    _spawn(PLANT, Vector2i(-6, 5))
    TestHelper.assert_true(_power(other).is_online, "it is over for the others")
    TestHelper.assert_true(not _power(radar).is_online, "the switched-off one stays off")
    TestHelper.assert_eq(changes, [] as Array[bool], "nobody is told otherwise in between")
    _click(radar)
    TestHelper.assert_true(_power(radar).is_online, "until the player switches it on")
    _teardown()


func test_structure_switched_on_in_a_blackout_waits_for_power() -> void:
    _setup()
    var radar := _spawn(RADAR, Vector2i.ZERO)
    _click(radar)
    TestHelper.assert_true(not PowerGrid.is_low_power(OWN), "without a drain there is no blackout")
    var changes := _watch(radar)
    # Its own 50 are what causes the low power.
    _click(radar)
    TestHelper.assert_true(PowerGrid.is_low_power(OWN), "now there is one")
    TestHelper.assert_true(not _power(radar).is_online, "so the radar stays offline")
    TestHelper.assert_eq(changes, [] as Array[bool], "and does not start for a moment")
    _spawn(PLANT, Vector2i(-6, 0))
    TestHelper.assert_true(_power(radar).is_online, "it starts when there is power")
    TestHelper.assert_eq(changes, [true] as Array[bool], "once")
    _teardown()


func test_upgrades_of_a_switched_off_tower_drain_nothing() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var tower := _spawn(TOWER, Vector2i.ZERO)
    _click(tower)
    var host := UpgradeHostComponent.of(tower)
    TestHelper.assert_true(host.install(_ef.get_entity_data("GDI_VULCAN_CANNON")), "it is armed")
    TestHelper.assert_eq(PowerGrid.get_drain(OWN), 0, "the gun drains nothing either")
    _click(tower)
    TestHelper.assert_eq(PowerGrid.get_drain(OWN), 30, "on, tower and gun drain 10 + 20")
    _teardown()


func test_switch_survives_an_owner_change() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0), ENEMY)
    var radar := _spawn(RADAR, Vector2i.ZERO)
    _click(radar)
    var stats := radar.get_node("StatsComponent") as StatsComponent
    stats.player_id = ENEMY
    TestHelper.assert_eq(PowerGrid.get_drain(ENEMY), 0, "it drains nothing from the new owner")
    TestHelper.assert_true(not _power(radar).is_online, "and stays off")
    TestHelper.assert_eq(_click(radar), BLOCKED, "the old owner has no say any more")
    stats.player_id = OWN
    TestHelper.assert_eq(_click(radar), POWER, "who owns it switches it")
    TestHelper.assert_true(not _power(radar).is_switched_off, "on again")
    _teardown()


# --- who can be switched -------------------------------------------------------


func test_only_own_structures_that_the_rules_allow_can_be_switched() -> void:
    _setup()
    TestHelper.assert_eq(_click(_spawn(RADAR, Vector2i.ZERO)), POWER, "an own radar can")
    var refused := {
        "an enemy radar": _spawn(RADAR, Vector2i(6, 0), ENEMY),
        "a power plant": _spawn(PLANT, Vector2i(-6, 0)),
        "a tech center, though it drains power": _spawn("GDI_TECH_CENTER", Vector2i(0, 6)),
        "a wall without power": _spawn("GDI_WALL", Vector2i(0, -6)),
        "a soldier": _spawn(RIFLE, Vector2i(5, 5)),
    }
    for what: String in refused:
        var target: Node3D = refused[what]
        var drain := PowerGrid.get_drain(OWN)
        TestHelper.assert_eq(_click(target), BLOCKED, "%s cannot" % what)
        TestHelper.assert_eq(_resolve(target).orders.size(), 0, "%s gets no order" % what)
        TestHelper.assert_true(not _bm.switch_power(target, false), "%s refuses it" % what)
        TestHelper.assert_eq(PowerGrid.get_drain(OWN), drain, "%s drains as before" % what)
    var ground := OrderSystem.resolve(null, CENTER, CellUtil.cell_to_world(CENTER), {})
    TestHelper.assert_eq(ground.cursor, BLOCKED, "nor can the ground")
    _teardown()


func _buildup_clip() -> AnimClipData:
    var root := Node3D.new()
    var animation := Animation.new()
    animation.length = 1.0
    var library := AnimationLibrary.new()
    library.add_animation("unfold", animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    BatchLoader._cache[CLIP] = scene
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.BUILDUP
    clip.model_path = CLIP
    return clip


func test_not_during_buildup_and_sale() -> void:
    _setup()
    var art := ArtData.new()
    art.id = "POWER_MODE_RADAR"
    art.animations = [_buildup_clip()]
    var overrides := {"overrides": {"art_data": art}}
    var radar := _spawn(RADAR, Vector2i.ZERO, OWN, overrides.merged({"opening": true}))
    TestHelper.assert_true(StructureTransitionComponent.is_active_on(radar), "it unfolds")
    TestHelper.assert_eq(_click(radar), BLOCKED, "so it cannot be switched")
    for i in 30:
        MatchClock.tick.emit(i)
    var animation := radar.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
    (radar.get_node("ArtComponent") as ArtComponent).play_buildup()
    TestHelper.assert_eq(_click(radar), BLOCKED, "nor one that was placed and still rises")
    animation.advance(1.0)
    TestHelper.assert_eq(_click(radar), POWER, "complete, it can")
    TestHelper.assert_eq(SwitchedOffIcons.get_marked(_tree()).size(), 1, "and gets its icon")
    TestHelper.assert_true(_bm.sell_building(radar), "a switched-off one can be sold")
    TestHelper.assert_true(StructureTransitionComponent.is_active_on(radar), "it folds up")
    TestHelper.assert_eq(_click(radar), BLOCKED, "so it cannot be switched")
    TestHelper.assert_eq(SwitchedOffIcons.get_marked(_tree()).size(), 0, "and has no icon")
    _teardown()


## `TogglePower=no` in RULES.INI and FIRESTRM.INI; yes is the default of the original.
func test_shipped_structures_follow_the_original_rules() -> void:
    var not_switchable: Array[String] = [
        "GATECH",
        "GACNST",
        "GADPSA",
        "GAICBM",
        "GATICK",
        "GAARTY",
        "PROC",
        "GASILO",
        "GAPOWR",
        "NAPOWR",
        "NAAPWR",
        "NATECH",
        "GAKODK",
        "NAMNTK",
        "NAWAST",
        "NAFNCE",
    ]
    var checked := 0
    var found := {}
    for data: EntityData in _ef.get_all_by_type(EntityData.EntityType.BUILDING):
        # The laser fence post belongs to #646.
        if data.legacy_id.is_empty() or data.legacy_id == "NAPOST":
            continue
        var expected := data.legacy_id not in not_switchable
        if not expected:
            found[data.legacy_id] = true
        TestHelper.assert_eq(data.toggle_power, expected, "%s (%s)" % [data.id, data.legacy_id])
        checked += 1
    TestHelper.assert_true(checked > 100, "%d structures were checked" % checked)
    TestHelper.assert_eq(found.size(), not_switchable.size(), "every one of the list exists")


# --- the mode -------------------------------------------------------------------


func test_mode_stays_for_several_structures_until_it_is_left() -> void:
    _setup()
    var structures: Array[Node3D] = [
        _spawn(RADAR, Vector2i(-6, 0)), _spawn(DEPOT, Vector2i.ZERO), _spawn(TOWER, Vector2i(6, 0))
    ]
    for structure in structures:
        _click(structure)
    for structure in structures:
        TestHelper.assert_true(_power(structure).is_switched_off, "%s is off" % structure.name)
    TestHelper.assert_true(OrderSystem.is_power_mode(), "the mode goes on")
    # The right mouse button and Escape end every action mode this way.
    TestHelper.assert_true(OrderSystem.is_action_mode(), "it is one that they end")
    OrderSystem.cancel()
    TestHelper.assert_true(not OrderSystem.is_power_mode(), "the mode is left")
    TestHelper.assert_true(_power(structures[0]).is_switched_off, "what is off stays off")
    _teardown()


func test_order_that_runs_twice_does_not_undo_itself() -> void:
    _setup()
    var radar := _spawn(RADAR, Vector2i.ZERO)
    var orders := _resolve(radar).orders
    TestHelper.assert_eq(orders.size(), 1, "a click gives one order")
    OrderSystem.issue(orders)
    OrderSystem.issue(orders)
    TestHelper.assert_true(_power(radar).is_switched_off, "the radar is off")
    _teardown()


func _key(keycode: Key) -> InputEventKey:
    var event := InputEventKey.new()
    event.physical_keycode = keycode
    event.pressed = true
    return event


func test_button_and_hotkey_enter_and_leave_the_mode() -> void:
    _setup()
    OrderSystem.cancel()
    var sidebar := SIDEBAR.instantiate() as Control
    _tree().root.add_child(sidebar)
    var button := sidebar.get_node("%PowerButton") as Button
    button.pressed.emit()
    TestHelper.assert_true(OrderSystem.is_power_mode(), "the button enters the mode")
    TestHelper.assert_true(button.button_pressed, "and shows it")
    sidebar._unhandled_key_input(_key(KEY_P))
    TestHelper.assert_true(not OrderSystem.is_action_mode(), "the P key leaves it")
    TestHelper.assert_true(not button.button_pressed, "the button is up")
    sidebar._unhandled_key_input(_key(KEY_O))
    TestHelper.assert_true(not OrderSystem.is_action_mode(), "another key does nothing")
    sidebar._unhandled_key_input(_key(KEY_P))
    TestHelper.assert_true(OrderSystem.is_power_mode(), "the P key enters it")
    (sidebar.get_node("%SellButton") as Button).pressed.emit()
    TestHelper.assert_true(OrderSystem.is_sell_mode(), "sell mode replaces it")
    TestHelper.assert_true(not button.button_pressed, "and only one button is down")
    OrderSystem.cancel()
    _bm.is_build_mode = true
    sidebar._unhandled_key_input(_key(KEY_P))
    _bm.is_build_mode = false
    TestHelper.assert_true(not OrderSystem.is_action_mode(), "not while a building is placed")
    sidebar.free()
    _teardown()


func test_only_the_owner_sees_the_icon() -> void:
    _setup()
    var radar := _spawn(RADAR, Vector2i.ZERO)
    _spawn(RADAR, Vector2i(6, 0))
    TestHelper.assert_eq(SwitchedOffIcons.get_marked(_tree()), [] as Array[Node3D], "none yet")
    _click(radar)
    var marked := SwitchedOffIcons.get_marked(_tree())
    TestHelper.assert_eq(marked, [radar] as Array[Node3D], "the switched-off one is marked")
    (radar.get_node("StatsComponent") as StatsComponent).player_id = ENEMY
    marked = SwitchedOffIcons.get_marked(_tree())
    TestHelper.assert_eq(marked, [] as Array[Node3D], "an enemy's is not")
    _teardown()


func test_eva_tells_what_happened() -> void:
    _setup()
    var radar := _spawn(RADAR, Vector2i.ZERO)
    var lines: Array[String] = [_am.EVA_BUILDING_OFFLINE, _am.EVA_BUILDING_ONLINE]
    var cache: Dictionary = _am._audio_cache.duplicate()
    for line in lines:
        _am._audio_cache.erase(line)
    _click(radar)
    _click(radar)
    TestHelper.assert_true(not _power(radar).is_switched_off, "it works without a recording")
    for line in lines:
        var audio := AudioData.new()
        audio.id = line
        audio.path = "res://test/fixtures/audio/test_tone.wav"
        _am._audio_cache[line] = audio
        # Expires the retrigger throttle, which counts from the start of the program.
        _am._last_played_at[line] = -100000
    for line in lines:
        TestHelper.assert_eq(_am.get_active_count(line), 0, "%s is not heard yet" % line)
        _click(radar)
        TestHelper.assert_eq(_am.get_active_count(line), 1, "%s is heard" % line)
    for line in lines:
        for player: Node in (_am._active_players_by_id.get(line, []) as Array).duplicate():
            player.emit_signal("finished")
    _am._audio_cache = cache
    _teardown()


# --- what stops -----------------------------------------------------------------


func test_switched_off_tower_does_not_shoot() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var tower := _spawn(TOWER, Vector2i.ZERO)
    UpgradeHostComponent.of(tower).install(_ef.get_entity_data("GDI_VULCAN_CANNON"))
    _spawn("NOD_LIGHT_INFANTRY", Vector2i(3, 0), ENEMY)
    var shots: Array[Node] = []
    var combat := tower.get_node("CombatComponent") as CombatComponent
    combat.weapon_fired.connect(func(_w: Variant, _t: Variant) -> void: shots.append(tower))
    _click(tower)
    _tick_tower(tower)
    TestHelper.assert_eq(shots.size(), 0, "off, it lets the enemy be")
    _click(tower)
    _tick_tower(tower)
    TestHelper.assert_true(shots.size() > 0, "on, it shoots")
    _teardown()


func _tick_tower(tower: Node3D) -> void:
    for i in 240:
        for part in ["GuardComponent", "CombatComponent", "TurretComponent"]:
            var component := tower.get_node_or_null(part)
            if component:
                component._physics_process(DT)


func _produce(seconds: float) -> void:
    for i in roundi(seconds * 10.0):
        ProductionManager._process(0.1)


func _soldiers() -> Array[Node3D]:
    var found: Array[Node3D] = []
    for entity in _tree().get_nodes_in_group("entities"):
        var stats := entity.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == RIFLE:
            found.append(entity as Node3D)
    return found


func test_production_waits_while_the_only_factory_is_off() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var barracks := _spawn(BARRACKS, Vector2i.ZERO)
    var rifle: EntityData = _ef.get_entity_data(RIFLE)
    TestHelper.assert_true(ProductionManager.start_production(OWN, rifle), "training starts")
    _produce(0.5)
    var progress: float = ProductionManager.get_progress(QUEUE)
    TestHelper.assert_true(progress > 0.0 and progress < 1.0, "it is under way")
    _click(barracks)
    var credits: int = EconomyManager.get_balance(OWN)
    _produce(60.0)
    TestHelper.assert_eq(ProductionManager.get_progress(QUEUE), progress, "it stands still")
    TestHelper.assert_eq(EconomyManager.get_balance(OWN), credits, "and costs nothing")
    TestHelper.assert_true(
        not ProductionManager.start_production(OWN, rifle), "nothing new can be ordered"
    )
    _click(barracks)
    _produce(60.0)
    TestHelper.assert_eq(_soldiers().size(), 1, "on again, the soldier is finished")
    _teardown()


func test_other_factory_takes_over_from_a_switched_off_one() -> void:
    _setup()
    _spawn(PLANT, Vector2i(-6, 0))
    var primary := _spawn(BARRACKS, Vector2i.ZERO)
    var other := _spawn(BARRACKS, Vector2i(10, 0))
    (primary.get_node("FactoryComponent") as FactoryComponent).set_primary()
    _click(primary)
    TestHelper.assert_true(
        ProductionManager.start_production(OWN, _ef.get_entity_data(RIFLE)), "training starts"
    )
    var exits := []
    for factory: Node3D in [primary, other]:
        var component := factory.get_node("FactoryComponent") as FactoryComponent
        component.exit_in_progress.connect(func() -> void: exits.append(factory))
    _produce(60.0)
    TestHelper.assert_eq(_soldiers().size(), 1, "the soldier is finished")
    TestHelper.assert_eq(exits, [other], "and leaves the barracks that is on")
    _teardown()


## What the cameo of the soldier shows.
func _is_shown_on_hold(sidebar: Control) -> bool:
    for cameo: Button in sidebar._cameo_buttons:
        if cameo.get_meta("entity_id") == RIFLE:
            var texts := cameo.find_children("*", "Label", true, false).map(
                func(label: Label) -> String: return label.text
            )
            return "On hold" in texts
    TestHelper.assert_true(false, "the soldier has a cameo")
    return false


## The end of a frame: deferred calls run first, and then what was queued is deleted.
func _end_frame(sidebar: Control, deleted: Node = null) -> void:
    for step in 2:
        if sidebar._grid_dirty:
            sidebar._refresh_grid()
        if step == 0 and deleted:
            deleted.free()


func test_sidebar_shows_when_production_stands_still() -> void:
    _setup()
    var off := _spawn(BARRACKS, Vector2i.ZERO)
    var on := _spawn(BARRACKS, Vector2i(10, 0))
    var sidebar := SIDEBAR.instantiate() as Control
    _tree().root.add_child(sidebar)
    sidebar._switch_tab(1)
    ProductionManager.start_production(OWN, _ef.get_entity_data(RIFLE))
    _click(off)
    _end_frame(sidebar)
    TestHelper.assert_true(not _is_shown_on_hold(sidebar), "the other barracks goes on")
    (on.get_node("HealthComponent") as HealthComponent).kill()
    TestHelper.assert_true(on.is_queued_for_deletion(), "it is destroyed")
    _end_frame(sidebar, on)
    TestHelper.assert_true(_is_shown_on_hold(sidebar), "the one that is left is off")
    _click(off)
    _end_frame(sidebar)
    TestHelper.assert_true(not _is_shown_on_hold(sidebar), "until it is switched on")
    sidebar.free()
    _teardown()


func test_switched_off_depot_lets_its_guests_go_and_takes_none() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var host := depot.get_node("DockHostComponent") as DockHostComponent
    var clients: Array[DockClientComponent] = []
    for x in [6, 8]:
        var tank := _spawn("GDI_TITAN", Vector2i(x, 0))
        clients.append(tank.get_node("DockClientComponent") as DockClientComponent)
        clients[-1].seek_dock(tank, depot)
    TestHelper.assert_eq(host.current_docker, clients[0], "one tank has the slot")
    TestHelper.assert_eq(host.get_queue_size(), 1, "one waits")
    _click(depot)
    TestHelper.assert_eq(host.current_docker, null, "off, the slot is empty")
    TestHelper.assert_eq(host.get_queue_size(), 0, "and nobody waits")
    TestHelper.assert_true(not host.request_dock(clients[0]), "it takes nobody")
    TestHelper.assert_eq(host.current_docker, null, "the slot stays empty")
    _click(depot)
    TestHelper.assert_true(host.request_dock(clients[1]), "on again, it takes the next one")
    _teardown()
