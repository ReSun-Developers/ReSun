extends Node

# An exported game must hold the same values as the editor (#706). The editor does not run the
# scripts of resources; it compares each loaded value with the default of the script. It cannot
# compare a packed array with a plain one, and then drops the loaded value (godot#124452):
#   @export var owner: PackedStringArray = []                    # default is an Array: value lost
#   @export var owner: PackedStringArray = PackedStringArray()   # right
# The list is then empty in the inspector, saving there deletes it from the file, and so does the
# export when it turns text resources into binary ones.

const CONVERT_SETTING := "editor/export/convert_text_resources_to_binary"
const SCRIPTS_ROOT := "res://scripts"
const MIN_CHECKED_PROPERTIES := 500


# Text files reach the exported game as they are. The converted ones also come from a cache in
# .godot/exported, which keeps wrong files after their script was fixed.
func test_export_keeps_text_resources() -> void:
    TestHelper.assert_true(
        ProjectSettings.has_setting(CONVERT_SETTING), "the engine must know %s" % CONVERT_SETTING
    )
    TestHelper.assert_eq(
        ProjectSettings.get_setting(CONVERT_SETTING), false, "%s must stay off" % CONVERT_SETTING
    )


func test_exported_defaults_have_the_type_of_their_property() -> void:
    var wrong: Array[String] = []
    var checked := _check_dir(SCRIPTS_ROOT, wrong)
    TestHelper.assert_true(
        checked >= MIN_CHECKED_PROPERTIES, "only %d properties were checked" % checked
    )
    TestHelper.assert_true(
        wrong.is_empty(),
        "write the default with its constructor, e.g. PackedStringArray():\n" + "\n".join(wrong)
    )


func test_check_finds_a_plain_array_as_default() -> void:
    var wrong: Array[String] = []
    var path := "user://planted_export_defaults.gd"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(
        (
            "extends Resource\n"
            + "@export var literal: PackedStringArray = []\n"
            + "@export var filled: PackedInt32Array = [1]\n"
            + "@export var constructed: PackedStringArray = PackedStringArray()\n"
            + "@export var none: PackedStringArray\n"
            + "@export var typed: Array[String] = []\n"
            + "@export var number: float = 1\n"
            + "@export var text: StringName = ''\n"
            + "@export var object: Resource = null\n"
        )
    )
    file.close()
    # The engine only knows the defaults of a script that was loaded from a file.
    var script := load(path) as GDScript
    DirAccess.remove_absolute(path)
    TestHelper.assert_eq(_check_script(script, "planted", wrong), 8, "all properties are checked")
    var expected: Array[String] = ["planted: literal", "planted: filled"]
    TestHelper.assert_eq(wrong, expected, "wrong defaults")


func _check_dir(dir: String, wrong: Array[String]) -> int:
    var checked := 0
    for sub_dir in DirAccess.get_directories_at(dir):
        checked += _check_dir(dir.path_join(sub_dir), wrong)
    for file_name in DirAccess.get_files_at(dir):
        if file_name.ends_with(".gd"):
            var path := dir.path_join(file_name)
            checked += _check_script(load(path), path, wrong)
    return checked


## Returns how many exported properties the script has.
func _check_script(script: GDScript, label: String, wrong: Array[String]) -> int:
    var checked := 0
    for property in script.get_script_property_list():
        if not property["usage"] & PROPERTY_USAGE_STORAGE:
            continue
        checked += 1
        # Null is right: the engine compares it with anything.
        var default: Variant = script.get_property_default_value(property["name"])
        if default != null and typeof(default) != property["type"]:
            wrong.append("%s: %s" % [label, property["name"]])
    return checked
