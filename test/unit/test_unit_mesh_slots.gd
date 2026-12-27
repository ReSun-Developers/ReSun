extends Node

# Who owns which instance slot of UnitMeshRenderer. Every unit gets its own owner
# colour, so the colour written to a slot tells whose body or socket is drawn there.
# The headless renderer drops MultiMesh contents; the bucket's "custom" copy is what
# gets written to them.

const MODEL_PATH := "res://__test_unit_mesh_slots__.tscn"
const SOCKET_KEYS: Array[String] = ["__socket:slots_a", "__socket:slots_b", MODEL_PATH]
const DIE_TICKS: int = 15
const NO_CLIPS: Array[AnimClipData] = []

## One cell per region, all inside the playable map. The local player never explores
## the last one.
const PLACES: Array[Vector2i] = [
    Vector2i(40, 40), Vector2i(56, 40), Vector2i(40, 56), Vector2i(24, 40), Vector2i(40, 24)
]
const DARK: int = 4

enum Sight { SEEN, FOG, SHROUD }

var _renderer: UnitMeshRenderer
var _container: Node3D
var _scene: PackedScene
var _socket_mesh: ArrayMesh
var _fog_was := false
var _shroud_was := true
var _insets_was := Vector4i.ZERO

var _rng := RandomNumberGenerator.new()
## Place -> key of the revealer there, for places in sight.
var _revealers: Dictionary[int, int] = {}
## The slow model: what each unit is and where it is drawn, kept without any slots.
var _units: Array[Dictionary] = []
## Unit id -> what is left of it: {colour, place, body, sockets, expires}.
var _remains: Dictionary[int, Dictionary] = {}
var _now: int = 0
var _next_colour: float = 1.0
var _seen_events: Dictionary[String, int] = {}


func _setup() -> void:
    var root := (Engine.get_main_loop() as SceneTree).root
    _renderer = root.get_node("UnitMeshRenderer") as UnitMeshRenderer
    _renderer.clear_all()
    _container = Node3D.new()
    root.add_child(_container)
    TerrainSystem.init_grid(50, 50)
    _insets_was = Vector4i(
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset
    )
    _set_insets(BoundsSystem.DEFAULT_VISIBLE_INSETS)
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = true
    rules.shroud_enabled = true
    _scene = _model_scene()
    _scene.take_over_path(MODEL_PATH)
    _socket_mesh = ArrayMesh.new()
    _socket_mesh.add_surface_from_arrays(
        Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().surface_get_arrays(0)
    )
    _units.clear()
    _remains.clear()
    _revealers.clear()
    _seen_events.clear()
    _now = 0
    _next_colour = 1.0


func _teardown() -> void:
    _renderer.clear_all()
    _container.free()
    for unit in _units:
        if is_instance_valid(unit["node"]):
            unit["node"].free()
    _units.clear()
    for key: String in ModelBaker._bake_cache.keys():
        if key.begins_with(MODEL_PATH):
            ModelBaker._bake_cache.erase(key)
    _scene = null
    _set_insets(_insets_was)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _set_insets(insets: Vector4i) -> void:
    BoundsSystem.left_inset = insets.x
    BoundsSystem.right_inset = insets.y
    BoundsSystem.top_inset = insets.z
    BoundsSystem.bottom_inset = insets.w


## A box that sinks when it dies.
func _model_scene() -> PackedScene:
    var root := Node3D.new()
    var box := MeshInstance3D.new()
    box.name = "Box"
    box.mesh = BoxMesh.new()
    root.add_child(box)
    box.owner = root
    var animation := Animation.new()
    animation.length = DIE_TICKS / 30.0
    var track := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(track, "Box")
    animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
    animation.position_track_insert_key(track, animation.length, Vector3.DOWN)
    var library := AnimationLibrary.new()
    library.add_animation("die", animation)
    var player := AnimationPlayer.new()
    root.add_child(player)
    player.owner = root
    player.add_animation_library("", library)
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _die_clip() -> Array[AnimClipData]:
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.DIE
    return [clip]


func _new_colour() -> float:
    _next_colour += 1.0
    return _next_colour


# --- Steps -------------------------------------------------------------------


func _sight(place: int) -> Sight:
    if place == DARK:
        return Sight.SHROUD
    return Sight.SEEN if _revealers.has(place) else Sight.FOG


func _reveal(place: int) -> void:
    _revealers[place] = ShroudSystem.register_revealer(0, PLACES[place], 2)
    ShroudSystem.resolve_dirty()
    for id: int in _remains.keys():
        if _remains[id]["expires"] < 0 and _remains[id]["place"] == place:
            _remains.erase(id)
            _count("ghost_revealed")


func _hide(place: int) -> void:
    ShroudSystem.unregister_revealer(0, _revealers[place])
    _revealers.erase(place)
    ShroudSystem.resolve_dirty()


func _add_unit(place: int, enemy: bool, can_die: bool, sockets: Array[String]) -> Dictionary:
    var node := Node3D.new()
    node.position = CellUtil.cell_to_world(PLACES[place])
    var model := Node3D.new()
    model.name = "Model"
    node.add_child(model)
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = 1 if enemy else 0
    node.add_child(stats)
    _container.add_child(node)
    var unit: Dictionary = {
        "node": node,
        "enemy": enemy,
        "clips": _die_clip() if can_die else ([] as Array[AnimClipData]),
        "sockets": sockets,
        "place": place,
        "aboard": false,
    }
    _units.append(unit)
    _register(unit)
    return unit


func _register(unit: Dictionary) -> void:
    var node: Node3D = unit["node"]
    var sockets: Array = []
    for key: String in unit["sockets"]:
        sockets.append({"id": "", "key": key, "mesh": _socket_mesh})
    unit["aboard"] = false
    unit["colour"] = _new_colour()
    unit["drawn_colour"] = unit["colour"]
    unit["drawn_place"] = unit["place"]
    unit["ghost_at"] = -1
    unit["ghost_gone"] = false
    var registered := _renderer.register(
        node,
        MODEL_PATH,
        node.get_node("Model") as Node3D,
        Transform3D.IDENTITY,
        false,
        sockets,
        unit["colour"],
        unit["clips"]
    )
    TestHelper.assert_true(registered, "unit registers")


func _set_body(unit: Dictionary) -> bool:
    return _renderer.set_body(unit["node"], MODEL_PATH, Transform3D.IDENTITY, false, unit["clips"])


## Moves the renderer and the model on by one frame.
func _frame() -> void:
    _renderer._physics_process(0.0)
    for unit in _units:
        if unit["aboard"]:
            continue
        var sight := _sight(unit["place"]) if unit["enemy"] else Sight.SEEN
        if sight == Sight.SEEN:
            if unit["drawn_place"] != unit["place"]:
                _count("region_change")
            unit["drawn_place"] = unit["place"]
            unit["drawn_colour"] = unit["colour"]
            unit["ghost_at"] = -1
            unit["ghost_gone"] = false
        elif sight == Sight.SHROUD:
            unit["ghost_at"] = -1
        elif unit["ghost_at"] >= 0:
            if _sight(unit["ghost_at"]) != Sight.FOG:
                unit["ghost_at"] = -1
                unit["ghost_gone"] = true
        elif not unit["ghost_gone"]:
            unit["ghost_at"] = unit["place"]


## Takes a unit off the map: killed, or gone in some other way.
func _take_away(unit: Dictionary, killed: bool) -> void:
    var node: Node3D = unit["node"]
    var id := node.get_instance_id()
    var in_sight: bool = not unit["enemy"] or _sight(unit["place"]) == Sight.SEEN
    var left: Dictionary = {
        "colour": unit["drawn_colour"],
        "place": unit["drawn_place"],
        "body": _body_key(unit),
        "sockets": unit["sockets"],
        "expires": -1,
    }
    if killed and in_sight and not unit["clips"].is_empty():
        left["sockets"] = [] as Array[String]
        left["expires"] = _now + DIE_TICKS + UnitMeshRenderer.CORPSE_LINGER_TICKS
        _remains[id] = left
        _count("corpse")
    elif unit["ghost_at"] >= 0:
        _count("second_ghost" if _remains.has(id) else "ghost")
        _remains[id] = left
        left["bucket_place"] = left["place"]
        left["place"] = unit["ghost_at"]
    if killed:
        _renderer.play_clip(node, AnimClipData.Role.DIE)
    _renderer.unregister(node)


func _advance(ticks: int) -> void:
    for i in ticks:
        MatchClock._advance_one_tick()
    _now += ticks
    for id: int in _remains.keys():
        if _remains[id]["expires"] >= 0 and _remains[id]["expires"] <= _now:
            _remains.erase(id)
            _count("corpse_expired")


func _count(event: String) -> void:
    _seen_events[event] = _seen_events.get(event, 0) + 1


# --- Comparison --------------------------------------------------------------


func _body_key(unit: Dictionary) -> String:
    return ModelBaker.bake_key(MODEL_PATH, unit["clips"])


func _region(place: int) -> Vector2i:
    return _renderer._region_key(CellUtil.cell_to_world(PLACES[place]))


## "region key" -> sorted colours of the instances that must be drawn there.
func _expected() -> Dictionary:
    var result: Dictionary = {}
    var drawn: Array[Array] = []
    for unit in _units:
        if not unit["aboard"]:
            drawn.append(
                [unit["drawn_place"], unit["drawn_colour"], _body_key(unit), unit["sockets"]]
            )
    for left: Dictionary in _remains.values():
        drawn.append(
            [left.get("bucket_place", left["place"]), left["colour"], left["body"], left["sockets"]]
        )
    for item in drawn:
        for key: String in [item[2]] + item[3]:
            result.get_or_add("%s %s" % [_region(item[0]), key], []).append(item[1])
    for colours: Array in result.values():
        colours.sort()
    return result


func _actual() -> Dictionary:
    var result: Dictionary = {}
    for region: Vector2i in _renderer._buckets:
        for key: String in _renderer._buckets[region]:
            var bucket: Dictionary = _renderer._buckets[region][key]
            var colours: Array = []
            for slot in (bucket["multimesh"] as MultiMesh).visible_instance_count:
                colours.append(bucket["custom"][slot].r)
            colours.sort()
            result["%s %s" % [region, key]] = colours
    return result


## The colours on the slots that a unit, ghost or corpse believes to own. Notes every
## slot in `taken`, so that two of them cannot share one.
func _owned_colours(entry: Dictionary, taken: Dictionary) -> Array:
    var slots: Array = [[entry["model_path"], entry["region"], entry["slot"]]]
    for socket: Dictionary in entry.get("sockets", []):
        slots.append([socket["key"], socket["region"], socket["slot"]])
    var colours: Array = []
    for slot: Array in slots:
        if taken.has(slot):
            return ["%s belongs to two" % [slot]]
        taken[slot] = true
        colours.append(_renderer._buckets[slot[1]][slot[0]]["custom"][slot[2]].r)
    return colours


## The first difference between renderer and model, or "".
func _difference() -> String:
    var expected := _expected()
    var actual := _actual()
    if actual != expected:
        return "drawn %s, expected %s" % [actual, expected]
    var taken: Dictionary = {}
    for unit in _units:
        if unit["aboard"]:
            continue
        var want: Array = []
        want.resize(1 + unit["sockets"].size())
        want.fill(unit["drawn_colour"])
        var got := _owned_colours(_renderer._registry[unit["node"]], taken)
        if got != want:
            return "unit %s owns slots with %s" % [unit["drawn_colour"], got]
    if _renderer._tombstones.size() != _remains.size():
        return "%d remains, expected %d" % [_renderer._tombstones.size(), _remains.size()]
    for id: int in _remains:
        var want: Array = []
        want.resize(1 + _remains[id]["sockets"].size())
        want.fill(_remains[id]["colour"])
        var got := _owned_colours(_renderer._tombstones[id], taken)
        if got != want:
            return "remains of %s own slots with %s" % [_remains[id]["colour"], got]
    return ""


# --- Tests -------------------------------------------------------------------

## How often each step is picked.
const STEPS: Dictionary[String, int] = {
    "register": 30,
    "move": 20,
    "look": 12,
    "recolour": 6,
    "board": 6,
    "die": 12,
    "remove": 6,
    "wait": 8,
}


func _pick_step() -> String:
    var roll := _rng.randi_range(0, 99)
    for step in STEPS:
        roll -= STEPS[step]
        if roll < 0:
            return step
    return "wait"


func _random_step() -> String:
    var step := _pick_step()
    var living := _units.filter(func(unit: Dictionary) -> bool: return not unit["aboard"])
    # Every now and then the map empties, so that buckets go and come back.
    var crowd := 30 if (_now / 400) % 2 == 0 else 3
    if living.is_empty() or (step == "register" and living.size() < crowd):
        var sockets: Array[String] = []
        for i in _rng.randi_range(0, 3):
            sockets.append(SOCKET_KEYS[_rng.randi_range(0, SOCKET_KEYS.size() - 1)])
        var place := _rng.randi_range(0, PLACES.size() - 1)
        _add_unit(place, _rng.randf() < 0.6, _rng.randf() < 0.6, sockets)
        return "register"
    var unit: Dictionary = living[_rng.randi_range(0, living.size() - 1)]
    match step:
        "move":
            unit["place"] = _rng.randi_range(0, PLACES.size() - 1)
            unit["node"].position = CellUtil.cell_to_world(PLACES[unit["place"]])
        "look":
            var place := _rng.randi_range(0, DARK - 1)
            if _revealers.has(place):
                _hide(place)
            else:
                _reveal(place)
        "recolour":
            # A ghost keeps its colour until later; test_unit_animation.gd covers that.
            if unit["ghost_at"] < 0:
                unit["colour"] = _new_colour()
                unit["drawn_colour"] = unit["colour"]
                _renderer.set_team_color(unit["node"], unit["colour"])
        "board":
            var aboard := _units.filter(func(other: Dictionary) -> bool: return other["aboard"])
            if aboard.is_empty():
                _take_away(unit, false)
                unit["aboard"] = true
            else:
                _register(aboard[0])
                step = "unload"
        "die", "remove":
            _take_away(unit, step == "die")
            _units.erase(unit)
            unit["node"].free()
        _:
            _advance(_rng.randi_range(1, 60))
    return step


## Another model: with the die clip, or without it. A ghost has its own test.
func _change_body(unit: Dictionary) -> void:
    if unit.is_empty() or unit["aboard"] or unit["ghost_at"] >= 0:
        return
    unit["clips"] = _die_clip() if unit["clips"].is_empty() else NO_CLIPS
    TestHelper.assert_true(_set_body(unit), "the unit gets the other body")
    _count("body")


func test_random_life_keeps_every_owner_on_its_slot():
    var totals: Dictionary[String, int] = {}
    for run in 4:
        _setup()
        _rng.seed = 553 + run
        var regions: Dictionary[Vector2i, bool] = {}
        for place in PLACES.size():
            TestHelper.assert_true(BoundsSystem.is_in_play_area(PLACES[place]), "place is on map")
            regions[_region(place)] = true
        TestHelper.assert_eq(regions.size(), PLACES.size(), "every place is in its own region")
        for place in DARK:
            _reveal(place)
        var buckets: Array = []
        for i in 500:
            var step := _random_step()
            if i % 8 == 0:
                _change_body(_units[i % _units.size()] if _units else {})
            _frame()
            _count(step)
            var difference := _difference()
            if not difference.is_empty():
                TestHelper.fail("run %d, step %d (%s): %s" % [run, i, step, difference])
                break
            var left := _actual().keys()
            if buckets.any(func(key: String) -> bool: return key not in left):
                _count("bucket_emptied")
            buckets = left
        for event in _seen_events:
            totals[event] = totals.get(event, 0) + _seen_events[event]
        _renderer.clear_all()
        TestHelper.assert_true(_renderer._buckets.is_empty(), "nothing is left after clear_all")
        TestHelper.assert_eq(_renderer._active_count, 0, "and nothing is counted")
        _teardown()
    for event: String in [
        "region_change",
        "recolour",
        "body",
        "unload",
        "remove",
        "corpse",
        "corpse_expired",
        "ghost",
        "second_ghost",
        "ghost_revealed",
        "bucket_emptied",
    ]:
        TestHelper.assert_true(totals.get(event, 0) >= 3, "%s happened: %s" % [event, totals])


## Without the lists of units and remains there is nothing to search through.
func test_release_finds_the_moved_owner_without_the_unit_list():
    _setup()
    for place in DARK:
        _reveal(place)
    var twins: Array[String] = [SOCKET_KEYS[0], SOCKET_KEYS[0]]
    var first := _add_unit(0, false, false, twins)
    var last := _add_unit(0, false, false, twins)
    var first_entry: Dictionary = _renderer._registry[first["node"]]
    var last_entry: Dictionary = _renderer._registry[last["node"]]
    TestHelper.assert_eq(last_entry["slot"], 1, "the other unit is behind it")
    var registry := _renderer._registry
    var tombstones := _renderer._tombstones
    _renderer._registry = {}
    _renderer._tombstones = {}
    _renderer._release_slot(first_entry["model_path"], first_entry["region"], first_entry["slot"])
    _renderer._release_sockets(first_entry["sockets"])
    _renderer._registry = registry
    _renderer._tombstones = tombstones
    TestHelper.assert_eq(last_entry["slot"], 0, "the body follows its instance")
    var socket_slots: Array = last_entry["sockets"].map(
        func(s: Dictionary) -> int: return s["slot"]
    )
    socket_slots.sort()
    TestHelper.assert_eq(socket_slots, [0, 1], "and so do both sockets")
    _renderer._registry.erase(first["node"])
    _renderer._active_count -= 1
    TestHelper.assert_eq(_owned_colours(last_entry, {}).count(last["colour"]), 3, "on its own data")
    _teardown()


func test_enemy_in_fog_keeps_the_body_it_was_last_seen_with():
    _setup()
    _reveal(0)
    var unit := _add_unit(0, true, false, [])
    _frame()
    var seen_as := _body_key(unit)
    var entry: Dictionary = _renderer._registry[unit["node"]]
    _hide(0)
    _frame()
    TestHelper.assert_true(entry["fogged"], "fixture: it is a ghost")
    unit["clips"] = _die_clip()
    TestHelper.assert_true(_set_body(unit), "the change is accepted")
    _frame()
    TestHelper.assert_eq(entry["model_path"], seen_as, "the ghost tells nothing")
    _reveal(0)
    _frame()
    TestHelper.assert_eq(entry["model_path"], _body_key(unit), "in sight it has the new body")
    TestHelper.assert_eq(_difference(), "", "and one slot")
    # Changed and changed back in fog: nothing to show afterwards.
    _hide(0)
    _frame()
    var clips: Array[AnimClipData] = unit["clips"]
    unit["clips"] = NO_CLIPS
    _set_body(unit)
    unit["clips"] = clips
    _set_body(unit)
    _reveal(0)
    _frame()
    TestHelper.assert_eq(entry["model_path"], _body_key(unit), "the last request counts")
    TestHelper.assert_eq(_difference(), "", "and one slot again")
    _teardown()


func test_unit_without_an_instance_stays_a_model_tree():
    _setup()
    var unit := _add_unit(0, false, false, [])
    var entry: Dictionary = _renderer._registry[unit["node"]]
    _renderer._release_slot(entry["model_path"], entry["region"], entry["slot"])
    entry["slot"] = -1
    unit["clips"] = _die_clip()
    TestHelper.assert_true(not _set_body(unit), "it cannot show another body")
    TestHelper.assert_eq(entry["slot"], -1, "it gets no slot")
    TestHelper.assert_true(_renderer._buckets.is_empty(), "nothing is drawn as an instance")
    _teardown()
