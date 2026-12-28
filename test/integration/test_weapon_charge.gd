extends Node

# A weapon that charges before every shot (#583): the shipped Obelisk of Light against a
# Titan that stands still, ticked at the logic rate of 30 a second.

const DT: float = 1.0 / 30.0
const CENTER: Vector2i = Vector2i(60, 60)
const OBELISK: String = "NOD_OBELISK_OF_LIGHT"
const TITAN: String = "GDI_TITAN"
const BODY: String = "res://__charge_body__.tscn"
const GLOW: String = "res://__charge_glow__.tscn"
const GLOW_DAMAGED: String = "res://__charge_glow_damaged__.tscn"
## 12 frames of the original's charge clip, 3 ticks each.
const CHARGE: int = 36
## ROF=120 of the original.
const REARM: int = 120
const CLIP_SECONDS: float = 2.0

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null
var _am: Node = null

var _entities: Array[Node3D] = []
var _shipped: EntityData = null
var _obelisk: Node3D = null
var _combat: CombatComponent = null
## Ticks at which a shot was fired, counted from the start of the test.
var _shots: Array[int] = []
var _now: int = 0


func _setup(with_clip := false) -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _shots.clear()
    _now = 0
    _shipped = _ef.get_entity_data(OBELISK)
    var data: EntityData = _shipped.duplicate()
    data.art_data = data.art_data.duplicate()
    data.art_data.model_path = ""
    data.art_data.damaged_model_path = ""
    data.art_data.animations = [] as Array[AnimClipData]
    if with_clip:
        for path: String in [BODY, GLOW, GLOW_DAMAGED]:
            BatchLoader._cache[path] = _model()
        data.art_data.model_path = BODY
        var clip := AnimClipData.new()
        clip.role = AnimClipData.Role.CHARGE
        clip.model_path = GLOW
        clip.damaged_model_path = GLOW_DAMAGED
        clip.clip_name = "charge"
        data.art_data.animations = [clip] as Array[AnimClipData]
    _ef._entity_cache[OBELISK] = data
    _obelisk = _spawn(OBELISK, Vector2i.ZERO, 1)
    # Its owner has no power plant.
    (_obelisk.get_node("PowerComponent") as PowerComponent).set_online(true)
    _combat = _obelisk.get_node("CombatComponent") as CombatComponent
    _combat.weapon_fired.connect(func(_w: WeaponData, _t: Node3D) -> void: _shots.append(_now))


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    _ef._entity_cache[OBELISK] = _shipped
    for path: String in [BODY, GLOW, GLOW_DAMAGED]:
        BatchLoader._cache.erase(path)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


## A box that rises by 1 in its clip "charge".
func _model() -> PackedScene:
    var root := Node3D.new()
    var box := MeshInstance3D.new()
    box.name = "Box"
    box.mesh = BoxMesh.new()
    root.add_child(box)
    box.owner = root
    var animation := Animation.new()
    animation.length = CLIP_SECONDS
    var track := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(track, "Box")
    animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
    animation.position_track_insert_key(track, CLIP_SECONDS, Vector3.UP)
    var library := AnimationLibrary.new()
    library.add_animation("charge", animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn(id: String, offset: Vector2i, player_id: int) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


## A target that outlives many shots.
func _spawn_target(offset := Vector2i(5, 0)) -> Node3D:
    var target := _spawn(TITAN, offset, 0)
    var health := target.get_node("HealthComponent") as HealthComponent
    health.max_health = 100000
    health.current_health = 100000
    return target


func _tick(ticks: int) -> void:
    for i in ticks:
        _now += 1
        _combat._physics_process(DT)
        for record in _art()._clips:
            for key: String in ["player", "damaged_player"]:
                if record.get(key):
                    (record[key] as AnimationPlayer).advance(DT)


func _art() -> ArtComponent:
    return _obelisk.get_node("ArtComponent") as ArtComponent


# --- Time --------------------------------------------------------------------


func test_shot_follows_the_charge() -> void:
    _setup()
    _combat.set_target(_spawn_target())
    _tick(CHARGE - 1)
    TestHelper.assert_eq(_shots.size(), 0, "no shot while it charges")
    _tick(3)
    TestHelper.assert_eq(_shots.size(), 1, "one shot after the charge")
    _tick(REARM + CHARGE - 5)
    TestHelper.assert_eq(_shots.size(), 1, "it rearms and charges again")
    _tick(10)
    TestHelper.assert_eq(_shots.size(), 2, "then it fires again")
    TestHelper.assert_true(
        absi(_shots[1] - _shots[0] - REARM - CHARGE) <= 2, "after both: %s" % [_shots]
    )
    _teardown()


func test_other_weapons_do_not_charge() -> void:
    _setup()
    var plain := _combat.weapons[0].duplicate() as WeaponData
    plain.requires_charge = false
    _combat.weapons = [plain]
    _combat._init_cooldowns()
    _combat.set_target(_spawn_target())
    _tick(2)
    TestHelper.assert_eq(_shots.size(), 1, "it fires at once")
    _teardown()


# --- Losing the charge -------------------------------------------------------


func test_target_out_of_range_gets_no_shot() -> void:
    _setup()
    var target := _spawn_target()
    var near := target.global_position
    _combat.set_target(target, true)
    _tick(CHARGE - 6)
    target.global_position = near + Vector3(60, 0, 0)
    _tick(CHARGE * 2)
    TestHelper.assert_eq(_shots.size(), 0, "it got away")
    target.global_position = near
    _combat.set_target(target, true)
    _tick(CHARGE - 6)
    TestHelper.assert_eq(_shots.size(), 0, "the old charge is gone")
    _tick(8)
    TestHelper.assert_eq(_shots.size(), 1, "a whole new one leads to the shot")
    _teardown()


func test_dead_target_ends_the_charge() -> void:
    _setup()
    var target := _spawn_target()
    _combat.set_target(target)
    _tick(CHARGE - 6)
    (target.get_node("HealthComponent") as HealthComponent).kill()
    _tick(CHARGE)
    TestHelper.assert_eq(_shots.size(), 0, "nobody to fire at")
    _combat.set_target(_spawn_target(Vector2i(0, 5)))
    _tick(CHARGE - 6)
    TestHelper.assert_eq(_shots.size(), 0, "the next target needs a charge of its own")
    _tick(8)
    TestHelper.assert_eq(_shots.size(), 1, "and gets it")
    _teardown()


func test_blackout_ends_the_charge() -> void:
    _setup()
    var power := _obelisk.get_node("PowerComponent") as PowerComponent
    _combat.set_target(_spawn_target())
    _tick(CHARGE - 6)
    power.set_online(false)
    _tick(CHARGE * 2)
    TestHelper.assert_eq(_shots.size(), 0, "no shot without power")
    power.set_online(true)
    _tick(CHARGE - 6)
    TestHelper.assert_eq(_shots.size(), 0, "it starts from nothing")
    _tick(8)
    TestHelper.assert_eq(_shots.size(), 1, "and fires at the same target")
    _teardown()


## The beam of the Obelisk (#668) starts at its tip, and a cancelled charge has none.
func test_beam_comes_with_the_shot() -> void:
    _setup()
    if is_instance_valid(FxSystem._beams):
        FxSystem._beams.free()
    var power := _obelisk.get_node("PowerComponent") as PowerComponent
    var target := _spawn_target()
    _combat.set_target(target)
    _tick(CHARGE - 6)
    power.set_online(false)
    _tick(CHARGE)
    TestHelper.assert_true(not is_instance_valid(FxSystem._beams), "no beam without a shot")
    power.set_online(true)
    _tick(CHARGE + 2)
    TestHelper.assert_eq(_shots.size(), 1, "then it fires")
    TestHelper.assert_true(is_instance_valid(FxSystem._beams), "with a beam")
    if is_instance_valid(FxSystem._beams):
        TestHelper.assert_eq(FxSystem._beams.live_count(), 1, "one")
        var beam: BeamRenderer.Beam = FxSystem._beams._live[0]
        var start := beam.from - _obelisk.global_position
        TestHelper.assert_true(start.y > 2.8 and start.y < 3.3, "from the tip: %s" % start)
        var end := beam.to - target.global_position
        TestHelper.assert_true(Vector2(end.x, end.z).length() < 0.01, "to the target: %s" % end)
        TestHelper.assert_true(end.y > 0.2, "above its feet")
        FxSystem._beams.free()
    _teardown()


func test_change_of_target_keeps_the_charge() -> void:
    _setup()
    var first := _spawn_target()
    var second := _spawn_target(Vector2i(0, 5))
    _combat.set_target(first)
    _tick(CHARGE - 6)
    _combat.set_target(second)
    _tick(8)
    TestHelper.assert_eq(_shots.size(), 1, "no second charge")
    var health := first.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(health.current_health, health.max_health, "the first is spared")
    health = second.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_true(health.current_health < health.max_health, "the second is hit")
    _teardown()


func test_forced_fire_at_the_ground_charges_as_well() -> void:
    _setup()
    _combat.set_ground_target(CellUtil.cell_to_world(CENTER + Vector2i(5, 0)))
    _tick(CHARGE - 1)
    TestHelper.assert_eq(_shots.size(), 0, "not at once")
    _tick(3)
    TestHelper.assert_eq(_shots.size(), 1, "after the charge")
    _teardown()


# --- What is seen and heard --------------------------------------------------


func test_clip_shows_only_during_the_charge_and_fits_it() -> void:
    _setup(true)
    var record := _art()._first_role(AnimClipData.Role.CHARGE)
    var node: Node3D = record["node"]
    var damaged: Node3D = record["damaged_node"]
    TestHelper.assert_true(not node.visible and not damaged.visible, "nothing glows at rest")
    _combat.set_target(_spawn_target())
    _tick(CHARGE / 2)
    TestHelper.assert_true(node.visible and not damaged.visible, "it glows")
    var height := (node.get_node("Box") as Node3D).position.y
    # The clip is 2 s long, the charge 1.2 s.
    TestHelper.assert_true(absf(height - 0.5) < 0.05, "half the clip, half the time: %s" % height)
    var health := _obelisk.get_node("HealthComponent") as HealthComponent
    health.take_damage(health.max_health * 6 / 10)
    TestHelper.assert_true(damaged.visible and not node.visible, "the damaged one takes over")
    height = (damaged.get_node("Box") as Node3D).position.y
    TestHelper.assert_true(absf(height - 0.5) < 0.05, "at the same place: %s" % height)
    _tick(CHARGE / 2 + 2)
    TestHelper.assert_eq(_shots.size(), 1, "fixture: it has fired")
    TestHelper.assert_true(not node.visible and not damaged.visible, "dark after the shot")
    health.heal(health.max_health)
    TestHelper.assert_true(not node.visible and not damaged.visible, "a repair lights nothing")
    _tick(REARM + 2)
    TestHelper.assert_true(node.visible, "it glows for the next shot")
    _combat.clear_target()
    TestHelper.assert_true(not node.visible, "dark at once without a target")
    _teardown()


func test_switched_off_while_it_charges() -> void:
    _setup(true)
    var power := _obelisk.get_node("PowerComponent") as PowerComponent
    _spawn("NOD_ADVANCED_POWER_PLANT", Vector2i(-8, 0), 1)
    var local_player: int = PlayerManager._local_player_id
    PlayerManager._local_player_id = 1
    var record := _art()._first_role(AnimClipData.Role.CHARGE)
    var node: Node3D = record["node"]
    var damaged: Node3D = record["damaged_node"]
    _combat.set_target(_spawn_target())
    _tick(CHARGE / 2)
    TestHelper.assert_true(node.visible, "fixture: it charges")
    TestHelper.assert_true(_bm.switch_power(_obelisk, false), "its owner may switch it off")
    TestHelper.assert_true(not power.is_online, "fixture: it is offline")
    _tick(1)
    TestHelper.assert_true(not node.visible and not damaged.visible, "dark with the next tick")
    _tick(CHARGE * 2)
    TestHelper.assert_eq(_shots.size(), 0, "no shot while it is off")
    TestHelper.assert_true(not node.visible and not damaged.visible, "and it stays dark")

    TestHelper.assert_true(_bm.switch_power(_obelisk, true), "and on again")
    TestHelper.assert_true(power.is_online, "fixture: there is power for it")
    PlayerManager._local_player_id = local_player
    _tick(CHARGE / 2)
    TestHelper.assert_true(node.visible, "it charges again")
    var height := (node.get_node("Box") as Node3D).position.y
    TestHelper.assert_true(absf(height - 0.5) < 0.05, "from the start: %s" % height)
    TestHelper.assert_eq(_shots.size(), 0, "the old charge is gone")
    _tick(CHARGE / 2 + 2)
    TestHelper.assert_eq(_shots.size(), 1, "one shot after a whole charge")
    TestHelper.assert_true(not node.visible, "dark after the shot")
    _teardown()


func test_charge_sound_plays_once_per_charge() -> void:
    _am.register_data_set("res://games/ts/audio/")
    var weapon := load("res://games/ts/weapons/laserfire.tres") as WeaponData
    TestHelper.assert_true(_am.get_audio_data(weapon.charge_sound) != null, "the sound exists")
    TestHelper.assert_true(weapon.charge_sound != weapon.sound_report, "not that of the shot")
    _setup()
    var charges: Array[float] = []
    _combat.charge_started.connect(
        func(_w: WeaponData, seconds: float) -> void: charges.append(seconds)
    )
    _combat.set_target(_spawn_target())
    _tick(CHARGE + 2)
    TestHelper.assert_eq(charges.size(), 1, "one charge, one start")
    TestHelper.assert_true(is_equal_approx(charges[0], 1.2), "36 ticks of 30 a second")
    _teardown()
