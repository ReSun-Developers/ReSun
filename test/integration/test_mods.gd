extends Node

# Mods and tweaks (#688): text files of a player that change values of the game for as long
# as it is selected. The test runner points ModLoader to the folders below.

const FOREIGN_MAP_TEST: GDScript = preload("res://test/integration/test_foreign_map.gd")
const MODS: String = "user://test_mods/"
const OTHER_MODS: String = "user://test_mods_beside/"
const TWEAKS: String = "user://test_tweaks/"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const TITAN: String = "GDI_TITAN"

var _gc: Node = null

## Entities of the game without mods.
var _game: Dictionary = {}


func _setup() -> void:
    ModLoader.mod_folders = [MODS.trim_suffix("/"), OTHER_MODS.trim_suffix("/")]
    _remove(MODS)
    _remove(OTHER_MODS)
    _remove(TWEAKS)
    _gc.select_game("ts")
    _game = EntityFactory.get_entities().duplicate()


func _teardown() -> void:
    _remove(MODS)
    _remove(OTHER_MODS)
    _remove(TWEAKS)
    ModLoader.mod_folders = [MODS.trim_suffix("/")]
    _gc.select_game("ts")
    TestHelper.assert_true(GameContext.rules == GameContext.current.rules, "game rules are back")
    TestHelper.assert_true(EntityFactory.get_entities() == _game, "game entities are back")


func _remove(folder: String) -> void:
    if not DirAccess.dir_exists_absolute(folder):
        return
    for name in DirAccess.get_directories_at(folder):
        _remove(folder.path_join(name))
    for name in DirAccess.get_files_at(folder):
        DirAccess.remove_absolute(folder.path_join(name))
    DirAccess.remove_absolute(folder)


func _write(path: String, text: String) -> void:
    DirAccess.make_dir_recursive_absolute(path.get_base_dir())
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(text)
    file.close()


## Writes a mod with one rules file. `about` are more lines for its mod.toml.
func _mod(id: String, rules: String, about: String = "", folder: String = MODS) -> void:
    _write(folder + id + "/mod.toml", 'id = "%s"\n%s\n' % [id, about])
    _write(folder + id + "/rules/units.toml", rules)


func _cost_mod(id: String, cost: int, about: String = "") -> void:
    _mod(id, "[entities.%s]\ncost = %d\n" % [SOLDIER, cost], about)


## Loads the game again, as at its start, and returns what `prefix` said.
func _start_game(prefix: String = "ModLoader: ") -> Array[String]:
    var log := TestHelper.WarningLog.new(prefix)
    OS.add_logger(log)
    _gc.select_game("ts")
    OS.remove_logger(log)
    var texts: Array[String] = []
    for text in log.texts:
        texts.append(text.trim_prefix(prefix).replace(MODS, "").replace(TWEAKS, ""))
    return texts


func _data(id: String) -> EntityData:
    return EntityFactory.get_entity_data(id)


## Ids of the mods in the order in which their files are applied.
func _load_order() -> Array:
    var ids: Array = []
    for patch in ModLoader.read_patches("ts"):
        ids.append(patch["mod"])
    return ids


func test_tweak() -> void:
    _setup()
    var game: EntityData = _game[SOLDIER]
    var cost := game.cost
    _write(TWEAKS + "ts.toml", "[global]\nbuild_speed = 0.9\n[entities.%s]\ncost = 7\n" % SOLDIER)
    _write(TWEAKS + "ra2.toml", "[entities.%s]\ncost = 8\n" % SOLDIER)
    TestHelper.assert_eq(_start_game(), [] as Array[String], "no complaint")
    TestHelper.assert_eq(_data(SOLDIER).cost, 7, "changed")
    TestHelper.assert_eq(_data(SOLDIER).strength, game.strength, "the rest stays")
    TestHelper.assert_eq(GlobalRules.get_current().build_speed, 0.9, "global")
    TestHelper.assert_eq(game.cost, cost, "the resource of the game is not touched")

    DirAccess.remove_absolute(TWEAKS + "ts.toml")
    _start_game()
    TestHelper.assert_true(_data(SOLDIER) == game, "without the file the game's own is back")
    _teardown()


## Default, mod, tweak, map, mission: the later one wins, for every value by itself.
func test_order_of_the_layers() -> void:
    _setup()
    var game: EntityData = _game[SOLDIER]
    var line := "[entities.%s]\n" % SOLDIER
    _mod("a_mod", line + "cost = 1\nstrength = 1\nspeed = 1\nsight = 1\n")
    _write(TWEAKS + "ts.toml", line + "strength = 2\nspeed = 2\nsight = 2\n")
    _start_game()
    var values := func() -> Array:
        var data := _data(SOLDIER)
        return [data.cost, data.strength, data.speed, data.sight, data.armor]
    var of_mods := [1, 2, 2.0, 2, game.armor]
    TestHelper.assert_eq(values.call(), of_mods, "tweak over mod over game")
    var modded := _data(SOLDIER)

    for i in 2:
        (
            RulesPatch
            . start_match(
                [
                    {"source": "map", "rules": {"entities": {SOLDIER: {"speed": 3, "sight": 3}}}},
                    {"source": "mission", "rules": {"entities": {SOLDIER: {"sight": 4}}}},
                ]
            )
        )
        TestHelper.assert_eq(values.call(), [1, 2, 3.0, 4, game.armor], "mission over map")
        RulesPatch.end_match()
        TestHelper.assert_true(_data(SOLDIER) == modded, "after the match the mods are left")
        TestHelper.assert_eq(values.call(), of_mods, "with their values")
    _teardown()


## A weapon changed by a mod is the one that a map changes further, for all who carry it.
func test_weapon_of_mod_and_map() -> void:
    _setup()
    var weapon_id: String = _game[SOLDIER].weapons[0].id
    _mod("a_mod", "[weapons.%s]\ndamage = 50\n" % weapon_id)
    _start_game()
    var modded := _data(SOLDIER).weapons[0]
    TestHelper.assert_eq(modded.damage, 50, "mod")
    var rules := {"weapons": {weapon_id: {"attack_range": 9}}}
    RulesPatch.start_match([{"source": "map", "rules": rules}])
    var weapon := _data(SOLDIER).weapons[0]
    TestHelper.assert_eq([weapon.damage, weapon.attack_range], [50, 9.0], "mod and map")
    RulesPatch.start_match([{"source": "map", "rules": {"entities": {TITAN: {"cost": 1}}}}])
    TestHelper.assert_true(_data(SOLDIER).weapons[0] == modded, "next match: that of the mod")
    RulesPatch.end_match()
    _teardown()


func test_new_entries() -> void:
    _setup()
    var titan: EntityData = _game[TITAN]
    _mod(
        "heavy",
        (
            """
[entities.HEAVY_TITAN]
_inherits = "GDI_TITAN"
display_name = "Heavy Titan"
strength = 900
weapons = ["HeavyCannon"]

[weapons.HeavyCannon]
_inherits = "%s"
damage = 321

[entities.GDI_WOLVERINE]
_inherits = "GDI_TITAN"

[entities.LIGHT_TITAN]
_inherits = "GDI_TITEN"
"""
            % titan.weapons[0].id
        )
    )
    (
        TestHelper
        . assert_eq(
            _start_game("RulesPatch: "),
            (
                [
                    (
                        "heavy/rules/units.toml: entities.GDI_WOLVERINE: the id exists already, "
                        + "_inherits is for new ones"
                    ),
                    (
                        "heavy/rules/units.toml: entities.LIGHT_TITAN._inherits: "
                        + 'unknown id "GDI_TITEN"'
                        + ', did you mean "GDI_TITAN"?'
                    ),
                ]
                as Array[String]
            ),
            "one message for each mistake"
        )
    )
    TestHelper.assert_true(_data("GDI_WOLVERINE") == _game["GDI_WOLVERINE"], "not replaced")
    TestHelper.assert_true(_data("LIGHT_TITAN") == null, "not added")
    var heavy := _data("HEAVY_TITAN")
    TestHelper.assert_eq([heavy.id, heavy.strength], ["HEAVY_TITAN", 900], "added")
    TestHelper.assert_eq([heavy.cost, heavy.owner], [titan.cost, titan.owner], "like its parent")
    TestHelper.assert_eq(heavy.weapons[0].damage, 321, "with a new weapon")
    TestHelper.assert_true(_data(TITAN) == titan, "the parent stays")
    TestHelper.assert_true(
        EntityFactory.get_all_by_type(EntityData.EntityType.VEHICLE).has(heavy), "in the catalog"
    )
    var unit := EntityFactory.create_entity("HEAVY_TITAN")
    var health := unit.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(health.max_health, 900, "and it can be created")
    unit.free()

    var said := TestHelper.WarningLog.new("RulesPatch: ")
    OS.add_logger(said)
    var rules := {"entities": {"NEW": {"_inherits": TITAN}, "HEAVY_TITAN": {"cost": 1}}}
    RulesPatch.start_match([{"source": "map", "rules": rules}])
    OS.remove_logger(said)
    TestHelper.assert_eq(said.texts.size(), 1, "a map cannot add entries")
    TestHelper.assert_true(_data("NEW") == null, "and does not")
    TestHelper.assert_eq(_data("HEAVY_TITAN").cost, 1, "but can change those of a mod")
    RulesPatch.end_match()
    _teardown()


## The order of the entries in a file, and of the files of one mod, does not matter.
func test_a_new_entry_can_come_before_its_parent() -> void:
    _setup()
    _mod(
        "tanks",
        (
            """
[entities.HEAVIEST]
_inherits = "HEAVIER"
cost = 3

[entities.HEAVIER]
_inherits = "HEAVY"
strength = 2

[entities.HEAVY]
_inherits = "GDI_TITAN"
strength = 1
sight = 9

[weapons.Big]
_inherits = "Middle"

[weapons.Middle]
_inherits = "%s"
damage = 77
"""
            % _game[TITAN].weapons[0].id
        )
    )
    _write(MODS + "tanks/rules/a_first.toml", '[entities.HEAVY]\ncost = 2\nweapons = ["Big"]')
    _write(MODS + "tanks/rules/z_last.toml", "[entities.GDI_TITAN]\nheight = 5\nstrength = 5")
    TestHelper.assert_eq(_start_game("RulesPatch: "), [] as Array[String], "no complaint")
    var values: Array = []
    for id: String in ["HEAVY", "HEAVIER", "HEAVIEST"]:
        var data := _data(id)
        values.append([data.cost, data.strength, data.sight, data.height] if data else null)
    TestHelper.assert_eq(
        values, [[2, 1, 9, 5.0], [2, 2, 9, 5.0], [3, 2, 9, 5.0]], "each has those of its parent"
    )
    TestHelper.assert_eq(_data("HEAVIEST").weapons[0].damage, 77, "also a weapon")
    _teardown()


func test_entries_that_cannot_be_added() -> void:
    _setup()
    _mod(
        "round",
        """
[entities.""]
_inherits = "GDI_TITAN"
[entities.ROUND_A]
_inherits = "ROUND_B"
[entities.ROUND_B]
_inherits = "ROUND_C"
[entities.ROUND_C]
_inherits = "ROUND_A"
[entities.ITSELF]
_inherits = "ITSELF"
[entities.NUMBER]
_inherits = 5
[entities.GOOD]
_inherits = "GDI_TITAN"
"""
    )
    var place := "round/rules/units.toml: entities."
    (
        TestHelper
        . assert_eq(
            _start_game("RulesPatch: "),
            (
                [
                    place + ": the id is empty",
                    place + "ROUND_A: _inherits goes round in a circle: ROUND_A, ROUND_B, ROUND_C",
                    place + "ITSELF: _inherits goes round in a circle: ITSELF",
                    place + 'NUMBER._inherits: unknown id "5"',
                ]
                as Array[String]
            ),
            "one message each"
        )
    )
    TestHelper.assert_true(not EntityFactory.get_entities().has(""), "none without an id")
    TestHelper.assert_true(_data("ROUND_A") == null and _data("ITSELF") == null, "none of a circle")
    TestHelper.assert_true(_data("GOOD") != null, "the others are added")

    # As many as fit in a file, each one the child of the next.
    var chain := ""
    for i in 3000:
        chain += '[entities.C%d]\n_inherits = "C%d"\n' % [i, i + 1]
    _mod("round", chain + '[entities.C3000]\n_inherits = "GDI_TITAN"\n')
    TestHelper.assert_eq(_start_game("RulesPatch: "), [] as Array[String], "a long chain is fine")
    TestHelper.assert_eq(_data("C0").cost, _game[TITAN].cost, "to its end")
    _teardown()


func test_load_order() -> void:
    _setup()
    for id: String in ["d", "b", "a", "c"]:
        _cost_mod(id, 1)
    TestHelper.assert_eq(_load_order(), ["a", "b", "c", "d"], "by id")
    _write(MODS + "order.toml", 'order = ["c", "gone", "a", "c"]')
    TestHelper.assert_eq(_load_order(), ["c", "a", "b", "d"], "as the player wants")
    _cost_mod("c", 1, 'dependencies = ["d"]')
    TestHelper.assert_eq(_load_order(), ["a", "b", "d", "c"], "what it needs comes first")
    _cost_mod("a", 1, 'load_after = ["b", "not_there"]')
    TestHelper.assert_eq(_load_order(), ["b", "a", "d", "c"], "after another")
    _cost_mod("b", 1, 'load_after = ["a"]')
    var order := _load_order()
    order.sort()
    TestHelper.assert_eq(order, ["a", "b", "c", "d"], "two wishes against each other: all load")
    _teardown()


func test_mods_that_cannot_be_used() -> void:
    _setup()
    _cost_mod("good", 5)
    _cost_mod("needs", 6, 'dependencies = ["missing"]')
    _cost_mod("also_needs", 6, 'dependencies = ["needs"]')
    _cost_mod("round_a", 6, 'dependencies = ["round_b"]')
    _cost_mod("round_b", 6, 'dependencies = ["round_a"]')
    _cost_mod("rival", 6, 'conflicts = ["good"]')
    _cost_mod("other_game", 6, 'games = ["ra2"]')
    _cost_mod("this_game", 5, 'games = ["ra2", "ts"]')
    _mod("syntax", "[entities.%s\ncost = 6\n" % SOLDIER)
    _write(MODS + "broken/mod.toml", 'id = "broken')
    _write(MODS + "renamed/mod.toml", 'id = "old_name"\nautor = "x"\n')
    DirAccess.make_dir_recursive_absolute(MODS + "empty")
    _mod("good", "[entities.%s]\ncost = 6\n" % SOLDIER, "", OTHER_MODS)
    _write(TWEAKS + "ts.toml", "cost = = 6")
    var said := _start_game()
    said.sort()
    var expected: Array[String] = [
        "%sgood: left out, good is used" % OTHER_MODS,
        "broken/mod.toml, line 1, column ",
        "empty/mod.toml: File not found",
        "mod needs: left out, it needs the mod missing",
        "mod also_needs: left out, it needs the mod needs",
        "mod rival: left out, it does not work with mod good",
        "mods round_a, round_b: left out, they need each other",
        'renamed/mod.toml: autor: unknown field, did you mean "authors"?',
        'renamed/mod.toml: id: expected "renamed", the name of the folder',
        "syntax/rules/units.toml, line 1, column ",
        "ts.toml, line 1, column ",
    ]
    expected.sort()
    TestHelper.assert_eq(said.size(), expected.size(), "one message each: %s" % "\n".join(said))
    for i in mini(said.size(), expected.size()):
        TestHelper.assert_true(said[i].begins_with(expected[i]), "%s: %s" % [expected[i], said[i]])
    TestHelper.assert_eq(_data(SOLDIER).cost, 5, "the good ones are in effect")
    _teardown()


## A mod that is not used itself does not keep out another one.
func test_conflict_with_a_mod_that_is_left_out() -> void:
    _setup()
    _cost_mod("a_needs", 6, 'dependencies = ["missing"]\nconflicts = ["good"]')
    _cost_mod("b_round", 6, 'dependencies = ["c_round"]\nconflicts = ["good"]')
    _cost_mod("c_round", 6, 'dependencies = ["b_round"]')
    _cost_mod("good", 5)
    _cost_mod("rival", 6, 'conflicts = ["good"]')
    _cost_mod("with_rival", 6, 'dependencies = ["rival"]')
    var said := _start_game()
    said.sort()
    (
        TestHelper
        . assert_eq(
            said,
            (
                [
                    "mod a_needs: left out, it needs the mod missing",
                    "mod rival: left out, it does not work with mod good",
                    "mod with_rival: left out, it needs the mod rival",
                    "mods b_round, c_round: left out, they need each other",
                ]
                as Array[String]
            ),
            "one message each"
        )
    )
    TestHelper.assert_eq(_data(SOLDIER).cost, 5, "the good one is in effect")
    _teardown()


## What the log says about a mod with this line in its mod.toml, in a game of `version`.
func _said_about_version(line: String, version: String) -> Array[String]:
    var setting := "application/config/version"
    var real: Variant = ProjectSettings.get_setting(setting)
    ProjectSettings.set_setting(setting, version)
    _cost_mod("a_mod", 5, 'name = "Big Tanks"\n' + line)
    var said := _start_game()
    ProjectSettings.set_setting(setting, real)
    TestHelper.assert_eq(_data(SOLDIER).cost, 5, "loaded with %s" % line.left(60))
    return said


func test_mod_for_a_newer_version_of_the_game() -> void:
    _setup()
    for versions: Array in [
        ["0.2.0", "0.1.0"],
        ["0.10.0", "0.9.0"],
        ["1", "0.99.99"],
        ["0.1.0.1", "0.1.0"],
        ["0.1.1", "0.1"],
        ["2.0", "1.9.9"],
    ]:
        var newer: String = versions[0]
        var older: String = versions[1]
        TestHelper.assert_eq(
            _said_about_version('game_version = "%s"' % newer, older),
            (
                [
                    (
                        'mod a_mod: "Big Tanks" is made for version %s of the game, ' % newer
                        + "and this is only %s" % older
                    )
                ]
                as Array[String]
            ),
            "%s in %s" % [newer, older]
        )
        for version: String in [older, newer]:
            var said := _said_about_version('game_version = "%s"' % older, version)
            TestHelper.assert_eq(said, [] as Array[String], "%s in %s" % [older, version])
    for same: Array in [["0.1", "0.1.0"], ["0.1.0.0", "0.1"], ["0.01.0", "0.1.0"]]:
        var said := _said_about_version('game_version = "%s"' % same[0], same[1])
        TestHelper.assert_eq(said, [] as Array[String], "%s is %s" % same)
    for line: String in ["", 'game_version = ""']:
        TestHelper.assert_eq(_said_about_version(line, "0.1.0"), [] as Array[String], "none")
    _teardown()


## Everything that is reported as a warning or an error, also by the engine.
class ReportLog:
    extends Logger
    var count: int = 0

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        _code: String,
        _rationale: String,
        _editor_notify: bool,
        _error_type: int,
        _script_backtraces: Array[ScriptBacktrace]
    ) -> void:
        count += 1


func test_mod_with_a_version_that_cannot_be_read() -> void:
    _setup()
    var errors := ReportLog.new()
    OS.add_logger(errors)
    for version: String in [
        "new",
        "v0.2",
        "0.2-beta",
        "0..2",
        ".2",
        "0.2.",
        "-1.0",
        "+1",
        "0.2\\n",
        " ",
        "٣",
        "9".repeat(30),
        # TomlFile takes texts of up to 20000 characters.
        "9".repeat(19000),
        "1.".repeat(9000) + "1",
    ]:
        errors.count = 0
        var said := _said_about_version('game_version = "%s"' % version, "0.1.0")
        var what := version.left(20)
        TestHelper.assert_eq(said.size(), 1, "%s: one message, %s" % [what, said])
        TestHelper.assert_eq(errors.count, 1, "%s: and none of the engine" % what)
        var start := 'mod a_mod: "Big Tanks": game_version: expected a version like 0.1.0, got "'
        var text := "".join(said)
        TestHelper.assert_true(text.begins_with(start), "%s: %s" % [what, text.left(200)])
        TestHelper.assert_true(text.length() < 200 and not text.contains("\n"), "%s: short" % what)
    OS.remove_logger(errors)
    for value: String in ["0.2", "2", "true", '["0.2"]', "{major = 1}"]:
        var said := _said_about_version("game_version = " + value, "0.1.0")
        TestHelper.assert_eq(said.size(), 1, "%s: one message" % value)
        TestHelper.assert_true(
            "".join(said).begins_with("a_mod/mod.toml: game_version: expected a text"), str(said)
        )
    _teardown()


func test_version_warning_names_only_mods_that_are_used() -> void:
    _setup()
    var newer := 'game_version = "999.0"\n'
    _cost_mod("no_name", 5, newer)
    _cost_mod("line_name", 5, newer + 'name = "A\\nB%s"' % "x".repeat(1000))
    _cost_mod("other_game", 6, newer + 'games = ["ra2"]')
    _cost_mod("z_needs", 6, newer + 'dependencies = ["missing"]')
    var said := _start_game()
    var tail := (
        " is made for version 999.0 of the game, and this is only %s"
        % ProjectSettings.get_setting("application/config/version")
    )
    (
        TestHelper
        . assert_eq(
            said,
            (
                [
                    "mod z_needs: left out, it needs the mod missing",
                    'mod line_name: "A\\nB%s' % "x".repeat(55) + tail,
                    'mod no_name: "no_name"' + tail,
                ]
                as Array[String]
            ),
            "one message each, in one line"
        )
    )
    _teardown()


## In a terminal they could delete lines, or look like messages of the game.
func test_messages_have_no_control_characters() -> void:
    _setup()
    var hostile := "\\u001b[2K\\u0007\\u202e\\u2028\\u007f"
    for lines: String in [
        'name = "Tänk%s"\ngame_version = "999.0"' % hostile,
        'name = "Tänk"\ngame_version = "%s"' % hostile,
        'name = "Tänk"\n"field\\n%s" = 1' % hostile,
    ]:
        _cost_mod("a_mod", 5, lines)
        var said := _start_game()
        TestHelper.assert_eq(said.size(), 1, "one message: %s" % [said])
        var text := "".join(said)
        TestHelper.assert_true(text.contains("Tänk") or text.contains("field"), "readable")
        for i in text.length():
            var code := text.unicode_at(i)
            var is_control := code < 32 or code in [0x7F, 0x202E, 0x2028]
            TestHelper.assert_true(not is_control, "%d in %s" % [code, text.c_escape()])
    _teardown()


## Every mod would be compared with nonsense otherwise.
func test_version_of_the_game_can_be_read() -> void:
    var version: String = ProjectSettings.get_setting("application/config/version")
    TestHelper.assert_true(version.split(".").size() >= 2, "it has parts: %s" % version)
    for part in version.split("."):
        TestHelper.assert_true(part.is_valid_int(), "%s is a number" % part)


func test_mistakes_in_a_mod() -> void:
    _setup()
    _mod(
        "oops", '[entities.%s]\ncostt = 1\ncost = "free"\nsight = 9\n[entities.NOBODY]\n' % SOLDIER
    )
    var said := _start_game("RulesPatch: ")
    var place := "oops/rules/units.toml: entities.%s." % SOLDIER
    (
        TestHelper
        . assert_eq(
            said,
            (
                [
                    place + 'costt: unknown field, did you mean "cost"?',
                    place + 'cost: expected a whole number from 0 to 1000000000, got "free"',
                    "oops/rules/units.toml: entities.NOBODY: unknown id",
                ]
                as Array[String]
            ),
            "one message each"
        )
    )
    TestHelper.assert_eq(_data(SOLDIER).sight, 9, "the rest is in effect")
    _teardown()


class PrintLog:
    extends Logger
    var texts: Array[String] = []

    func _log_message(message: String, _is_error: bool) -> void:
        if message.begins_with("RulesPatch: "):
            texts.append(message.strip_edges())


func test_two_mods_that_change_the_same_value() -> void:
    _setup()
    var warhead_id: String = _game[SOLDIER].weapons[0].warhead
    var armor := "[warheads.%s.armor_damage_multipliers]\n" % warhead_id
    var line := "[entities.%s]\n" % SOLDIER
    _mod(
        "first",
        line + 'cost = 1\nsight = 3\nowner = {_add = ["A"]}\n' + armor + "none = 2\nwood = 2"
    )
    _mod(
        "second",
        line + 'cost = 2\nspeed = 3\nowner = {_add = ["B"]}\n' + armor + "none = 3\nlight = 3"
    )
    _write(TWEAKS + "ts.toml", line + "speed = 4\n")
    var log := PrintLog.new()
    OS.add_logger(log)
    _gc.select_game("ts")
    OS.remove_logger(log)
    var tail := ": mod second replaces the value of mod first"
    (
        TestHelper
        . assert_eq(
            log.texts,
            (
                [
                    "RulesPatch: warheads.%s.armor_damage_multipliers.none%s" % [warhead_id, tail],
                    "RulesPatch: entities.%s.cost%s" % [SOLDIER, tail],
                ]
                as Array[String]
            ),
            "the log names both, only for what both change"
        )
    )
    var data := _data(SOLDIER)
    TestHelper.assert_eq([data.cost, data.sight, data.speed], [2, 3, 4.0], "the later one wins")
    TestHelper.assert_true(data.owner.has("A") and data.owner.has("B"), "both added to the list")
    _teardown()


## Scripts, resources and .remap files in a mod are never touched, whatever names them.
func test_nothing_of_a_mod_runs() -> void:
    _setup()
    var hostile: String = FOREIGN_MAP_TEST.HOSTILE_RESOURCE
    var mark: StringName = FOREIGN_MAP_TEST.MARK
    var folder := MODS + "evil/"
    _mod("evil", '[entities.%s]\nart_data = "%srules/a.tres"\ncost = 3\n' % [SOLDIER, folder])
    for path: String in ["a.tres", "rules/a.tres", "rules/b.toml.tres", "mod.tres"]:
        _write(folder + path, hostile)
    _write(
        folder + "rules/code.gd", 'extends Node\nstatic var x := Engine.set_meta("%s", 1)' % mark
    )
    for path: String in ["units.toml.remap", "c.tres.remap", "c.toml.remap"]:
        _write(folder + "rules/" + path, '[remap]\npath="%sa.tres"\n' % folder)
    _start_game()
    TestHelper.assert_true(not Engine.has_meta(mark), "nothing has run")
    TestHelper.assert_eq(_data(SOLDIER).cost, 3, "the text file is in effect")
    ResourceLoader.load(folder + "a.tres", "", ResourceLoader.CACHE_MODE_IGNORE)
    TestHelper.assert_true(Engine.has_meta(mark), "fixture: loading it runs the script")
    Engine.remove_meta(mark)
    _teardown()


## The files that `--write-rules` makes name every value in effect, in the form of a mod.
func test_written_rules_can_be_read_again() -> void:
    _setup()
    _mod(
        "small",
        '[entities.TINY]\n_inherits = "%s"\ncost = 3\ndisplay_name = "A \\"B\\" \\\\ ä"' % SOLDIER
    )
    _start_game()
    var folder := MODS + "written/rules"
    TestHelper.assert_true(RulesWriter.write(folder), "written")
    TestHelper.assert_eq(
        Array(DirAccess.get_files_at(folder)),
        ["entities.toml", "global.toml", "projectiles.toml", "warheads.toml", "weapons.toml"],
        "one file per category"
    )
    var errors: Array[String] = []
    var written := TomlFile.read(folder + "/entities.toml", errors)
    TestHelper.assert_eq(errors, [] as Array[String], "readable")
    TestHelper.assert_eq(
        written["entities"].size(), EntityFactory.get_entities().size(), "every entity"
    )
    TestHelper.assert_eq(written["entities"]["TINY"]["cost"], 3, "with the values in effect")
    TestHelper.assert_eq(written["entities"]["TINY"]["entity_type"], "Infantry", "choice by name")
    TestHelper.assert_eq(written["entities"]["TINY"]["display_name"], 'A "B" \\ ä', "text")

    var before: Dictionary = {}
    for id: String in EntityFactory.get_entities():
        before[id] = _values_of(_data(id))
    var rules_before := _values_of(GameContext.rules)
    _write(MODS + "written/mod.toml", 'id = "written"')
    TestHelper.assert_eq(_start_game("RulesPatch: "), [] as Array[String], "no complaint")
    var different: Array[String] = []
    for id: String in before:
        if _values_of(_data(id)) != before[id]:
            different.append(id)
    TestHelper.assert_eq(different, [] as Array[String], "the same entities")
    TestHelper.assert_eq(_values_of(GameContext.rules), rules_before, "the same global rules")
    _teardown()


## Values of a resource as text; resources in it by their own values.
func _values_of(resource: Resource) -> String:
    var out: Array = []
    for field in DataFields.fields_of(resource):
        var value: Variant = resource.get(field)
        if value is Array and not value.is_empty() and value[0] is WeaponData:
            value = value.map(_values_of)
        elif field in ["warheads", "projectiles"]:
            value = value.values().map(_values_of)
        out.append([field, value])
    return str(out)
