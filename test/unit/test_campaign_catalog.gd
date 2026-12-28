extends Node

# CampaignCatalog unit tests — fixture registration, earlier-vs-later root
# layering, missing-dir survival, idempotent registration, game-switch reset,
# unload, ordering, and null/empty lookups. GameContext is snapshotted and
# restored around every mutating test.

const CAMPAIGN_FIXTURE: String = "res://test/fixtures/campaigns/campaigns/"
const MISSION_FIXTURE: String = "res://test/fixtures/campaigns/missions/"
const CAMPAIGN_OVERRIDE: String = "res://test/fixtures/campaigns_override/campaigns/"
const MISSION_OVERRIDE: String = "res://test/fixtures/campaigns_override/missions/"
const MISSING_FIXTURE: String = "res://test/fixtures/does_not_exist/"
const SCRATCH: String = "user://campaign_catalog_test/"

var _gc: Node = null
var _cc: Node = null


class EngineErrors:
    extends Logger
    var texts: Array[String] = []

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        code: String,
        rationale: String,
        _editor_notify: bool,
        _error_type: int,
        _script_backtraces: Array[ScriptBacktrace]
    ) -> void:
        texts.append(rationale if rationale else code)


func _guard() -> bool:
    if _gc == null or _cc == null:
        TestHelper.fail("GameContext/CampaignCatalog not injected")
        return false
    return true


func _ids(campaigns: Array) -> Array[String]:
    var out: Array[String] = []
    for campaign in campaigns:
        out.append((campaign as Campaign).id)
    return out


func _register_fixture() -> void:
    _cc.reset_content()
    _cc.register_data_set(CAMPAIGN_FIXTURE, MISSION_FIXTURE)


func test_real_game_content_resolves() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _gc.select_game("ts")
    TestHelper.assert_true(_cc.get_campaign("gdi") != null, "ts campaign gdi resolves")
    TestHelper.assert_true(_cc.get_mission("gdi01") != null, "ts mission gdi01 resolves")
    var gdi: Campaign = _cc.get_campaign("gdi")
    if gdi:
        TestHelper.assert_eq(gdi.first_mission_id(), "gdi01", "gdi starts with gdi01")
    TestHelper.restore_game_context(_gc, snap)


func test_register_fixture_campaigns_and_missions() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    TestHelper.assert_true(_cc.get_campaign("alpha") != null, "fixture campaign loads")
    (
        TestHelper
        . assert_eq(
            (_cc.get_campaign("alpha") as Campaign).display_name,
            "Alpha Campaign",
            "fixture campaign fields load",
        )
    )
    TestHelper.assert_true(_cc.get_mission("alpha01") != null, "fixture mission loads")
    TestHelper.assert_true(
        _cc.get_campaign("beta") != null, "nested subdirectory campaign is discovered"
    )
    TestHelper.assert_true(
        _cc.get_mission("beta01") != null, "nested subdirectory mission is discovered"
    )
    TestHelper.restore_game_context(_gc, snap)


func test_later_root_overrides_id() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    _cc.register_data_set(CAMPAIGN_OVERRIDE, MISSION_OVERRIDE)
    var campaign: Campaign = _cc.get_campaign("alpha")
    var mission: Mission = _cc.get_mission("alpha01")
    TestHelper.assert_true(campaign != null, "overridden campaign id still resolves")
    if campaign:
        TestHelper.assert_eq(
            campaign.display_name, "Alpha Campaign Override", "later root wins the campaign id"
        )
    TestHelper.assert_true(mission != null, "overridden mission id still resolves")
    if mission:
        TestHelper.assert_eq(
            mission.display_name, "Alpha Mission Override", "later root wins the mission id"
        )
    TestHelper.restore_game_context(_gc, snap)


func test_register_is_idempotent_per_path() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    var size: int = _cc._data_sets.size()
    _cc.register_data_set(CAMPAIGN_FIXTURE, MISSION_FIXTURE)
    TestHelper.assert_eq(_cc._data_sets.size(), size, "same campaigns path not registered twice")
    TestHelper.restore_game_context(_gc, snap)


func test_missing_directory_warns_without_crash() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _cc.reset_content()
    _cc.register_data_set(MISSING_FIXTURE, MISSING_FIXTURE)
    TestHelper.assert_true(
        _cc._data_sets.has(MISSING_FIXTURE), "missing dir still registers, no crash"
    )
    TestHelper.assert_eq(_cc.list_campaigns().size(), 0, "no campaigns from a missing dir")
    TestHelper.assert_true(_cc.get_mission("gdi01") == null, "no missions from a missing dir")
    TestHelper.restore_game_context(_gc, snap)


func test_game_switch_reloads_campaigns() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    TestHelper.assert_true(_cc.get_campaign("alpha") != null, "fixture loaded before switch")
    _gc.select_game("ts")
    TestHelper.assert_true(_cc.get_campaign("alpha") == null, "old game's campaigns dropped")
    TestHelper.assert_true(_cc.get_mission("alpha01") == null, "old game's missions dropped")
    TestHelper.assert_true(_cc.get_campaign("gdi") != null, "new game's campaigns loaded")
    TestHelper.assert_true(_cc.get_mission("gdi01") != null, "new game's missions loaded")
    TestHelper.restore_game_context(_gc, snap)


func test_unload_empties_registry() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _gc.select_game("ts")
    TestHelper.assert_true(_cc.get_campaign("gdi") != null, "mission content present before unload")
    _gc.select_game("")
    TestHelper.assert_eq(_cc.list_campaigns().size(), 0, "unload clears the campaign registry")
    TestHelper.assert_true(_cc.get_mission("gdi01") == null, "unload clears the mission registry")
    TestHelper.restore_game_context(_gc, snap)


func test_list_campaigns_ordered() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    TestHelper.assert_eq(
        _ids(_cc.list_campaigns()), ["alpha", "beta", "zulu"], "campaigns listed by ascending id"
    )
    TestHelper.restore_game_context(_gc, snap)


func test_unknown_id_returns_null() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _register_fixture()
    TestHelper.assert_true(_cc.get_campaign("nope") == null, "unknown campaign id returns null")
    TestHelper.assert_true(_cc.get_mission("nope") == null, "unknown mission id returns null")
    TestHelper.restore_game_context(_gc, snap)


func test_empty_catalog_lists_nothing() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    _cc.reset_content()
    var campaigns: Array[Campaign] = _cc.list_campaigns()
    TestHelper.assert_eq(campaigns.size(), 0, "empty catalog has no campaigns")
    TestHelper.assert_true(_cc.get_campaign("gdi") == null, "empty catalog has no lookups")
    TestHelper.restore_game_context(_gc, snap)


func test_broken_files_are_skipped_with_one_message_each() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    var files := {
        "a_syntax.toml": 'id = "syntax"\nbriefing = "never closed\nmap_path = ""\n',
        "b_no_id.toml": 'display_name = "Nobody"\n',
        "c_fields.toml":
        (
            'id = "fields"\ndisplay_nam = "Typo"\nstarting_credits = "many"\n'
            + 'show_briefing = false\ntriggers = ["none"]\n'
        ),
        "d_good.toml": '\ufeffid = "good"\nstarting_credits = 12\n',
    }
    DirAccess.make_dir_recursive_absolute(SCRATCH)
    for file_name: String in files:
        var file := FileAccess.open(SCRATCH + file_name, FileAccess.WRITE)
        file.store_string(files[file_name])
        file.close()
    var latin := FileAccess.open(SCRATCH + "e_latin.toml", FileAccess.WRITE)
    latin.store_buffer('id = "caf'.to_utf8_buffer() + PackedByteArray([0xE9, 0x22, 0x0A]))
    latin.close()
    var warnings := TestHelper.WarningLog.new("CampaignCatalog")
    _cc.reset_content()
    OS.add_logger(warnings)
    _cc.register_data_set(CAMPAIGN_FIXTURE, SCRATCH)
    OS.remove_logger(warnings)
    for file_name in DirAccess.get_files_at(SCRATCH):
        DirAccess.remove_absolute(SCRATCH + file_name)
    DirAccess.remove_absolute(SCRATCH)

    TestHelper.assert_eq(warnings.texts.size(), 6, "one message per problem")
    var mission_warnings := "\n".join(warnings.texts)
    for part: String in [
        SCRATCH + "a_syntax.toml, line 2, column 25: ",
        SCRATCH + "b_no_id.toml: skipped, it has no id",
        SCRATCH + 'c_fields.toml: display_nam: unknown field, did you mean "display_name"?',
        (
            SCRATCH
            + "c_fields.toml: starting_credits: expected a whole number from -1000000000 to "
            + '1000000000, got "many"'
        ),
        SCRATCH + 'c_fields.toml: triggers: expected a list of tables, got ["none"]',
        SCRATCH + "e_latin.toml: the text is not encoded as UTF-8",
    ]:
        TestHelper.assert_true(mission_warnings.contains(part), "message: " + part)
    TestHelper.assert_true(_cc.get_mission("syntax") == null, "a broken file gives no mission")
    var partly: Mission = _cc.get_mission("fields")
    TestHelper.assert_true(partly != null, "a mission with a wrong value is kept")
    if partly:
        TestHelper.assert_eq(partly.show_briefing, false, "its right values are used")
        TestHelper.assert_eq(partly.starting_credits, -1, "the wrong one keeps its default")
    var good: Mission = _cc.get_mission("good")
    TestHelper.assert_true(good != null, "broken files do not stop the others")
    if good:
        TestHelper.assert_eq(good.starting_credits, 12, "its values are read")
    TestHelper.restore_game_context(_gc, snap)


func test_resource_among_the_missions_is_not_loaded() -> void:
    if not _guard():
        return
    var snap := TestHelper.snapshot_game_context(_gc)
    DirAccess.make_dir_recursive_absolute(SCRATCH)
    var mission := Mission.new()
    mission.id = "from_a_resource"
    for extension: String in ["tres", "res"]:
        ResourceSaver.save(mission, SCRATCH + "mission." + extension)
    TestHelper.assert_eq(DirAccess.get_files_at(SCRATCH).size(), 2, "fixture: files are there")
    _cc.reset_content()
    _cc.register_data_set(SCRATCH, SCRATCH)
    TestHelper.assert_eq(_cc._missions, {}, "only .toml files are read")
    TestHelper.assert_eq(
        ResourceLoader.has_cached(SCRATCH + "mission.tres"), false, "the file was not loaded"
    )
    for file_name in DirAccess.get_files_at(SCRATCH):
        DirAccess.remove_absolute(SCRATCH + file_name)
    DirAccess.remove_absolute(SCRATCH)
    TestHelper.restore_game_context(_gc, snap)


func test_deep_nesting_is_an_error() -> void:
    for text: String in ["x = " + "[".repeat(5000), "x = " + "{a=".repeat(5000), "a.".repeat(5000)]:
        var errors: Array[String] = []
        TestHelper.assert_true(TOML.parse_string(text, errors) == null, "refused")
        TestHelper.assert_true(not errors.is_empty(), "with a message: " + text.left(10))
    TestHelper.assert_eq(
        TOML.parse_string("x = " + "[".repeat(60) + "]".repeat(60)).size(), 1, "60 levels are fine"
    )


## A dotted key opens as many levels as it has parts.
func test_deep_dotted_keys_in_inline_tables_are_an_error() -> void:
    var key := "a.".repeat(20) + "a"
    TestHelper.assert_eq(
        TOML.parse_string("%s = {%s = 1}" % [key, key]).size(), 1, "42 levels are fine"
    )
    var text := ("%s = {" % key).repeat(10) + "b = 1" + "}".repeat(10)
    var errors: Array[String] = []
    TestHelper.assert_true(TOML.parse_string(text, errors) == null, "210 levels are refused")
    TestHelper.assert_true(errors[0].contains("Nested deeper"), "the message says why")


## The reader needs quadratic time for a single long text.
func test_long_texts_and_files_are_refused() -> void:
    var errors: Array[String] = []
    var long := "x".repeat(20000)
    var read: Variant = TOML.parse_string('a = "%s"' % long, errors)
    TestHelper.assert_eq(read, {&"a": long}, "a long briefing is fine")
    for text: String in ["x", "\\n"]:
        for form: String in ['b = 1\na = "%s"', 'b = 1\na = """%s"""']:
            errors = []
            TestHelper.assert_true(
                TOML.parse_string(form % text.repeat(200000), errors) == null, "too long is refused"
            )
            TestHelper.assert_true(errors[0].begins_with("line 2, "), "with the place of the text")
    for text: String in ["1".repeat(200000), "a".repeat(200000)]:
        TestHelper.assert_true(TOML.parse_string("a = " + text) == null, "refused as a value")
        TestHelper.assert_true(TOML.parse_string(text + " = 1") == null, "refused as a key")
    errors = []
    TestHelper.assert_true(
        TOML.parse_string("a = [%s]" % ",".repeat(600000), errors) == null, "too many signs"
    )
    TestHelper.assert_eq(errors.size(), 1, "with one message")

    var path := "user://long.toml"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string("a = 1\n" + "# comment\n".repeat(500000))
    file.close()
    errors = []
    TestHelper.assert_eq(TomlFile.read(path, errors), {}, "a file of 5 MB is refused")
    TestHelper.assert_eq(errors.size(), 1, "one message")
    TestHelper.assert_true(errors[0].begins_with(path + ": "), "which names the file")
    DirAccess.remove_absolute(path)


## The reader's own mistakes go to the log of the engine, without file and line.
func test_mistakes_are_reported_by_the_reader_and_not_the_engine() -> void:
    var log_errors := EngineErrors.new()
    OS.add_logger(log_errors)
    for text: String in ["a = 1, b = 2", "a = 12345678901234567890", ", a = 1"]:
        var errors: Array[String] = []
        TestHelper.assert_true(TOML.parse_string(text, errors) == null, "refused: " + text)
        TestHelper.assert_true(errors[0].begins_with("line 1, "), "with the line: " + text)
    OS.remove_logger(log_errors)
    TestHelper.assert_eq(log_errors.texts, [], "nothing from the engine")
