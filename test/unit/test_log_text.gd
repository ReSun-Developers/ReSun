extends Node

# Messages that quote text of mods, maps and missions (#722).


func test_what_is_not_visible_is_replaced() -> void:
    # Escape, bell, delete, a C1 control, line breaks, and marks for direction and width.
    for code: int in [
        0x1B, 0x07, 0x7F, 0x9B, 0x0A, 0x0D, 0x09, 0x85, 0x2028, 0x2029, 0x202E, 0x2066, 0x200B
    ]:
        var cleaned := LogText.clean("a%sb" % String.chr(code))
        TestHelper.assert_eq(cleaned, "a?b", "U+%04X" % code)


func test_other_text_stays() -> void:
    for text: String in ["", "Tänk, Größe", "Танк: 坦克", "דבّابة", '"a\\b" [2K 100% 🙂']:
        TestHelper.assert_eq(LogText.clean(text), text, "unchanged")


## The start says where the mistake is and the end what it is.
func test_long_text_loses_its_middle() -> void:
    var limit := LogText.MAX_LENGTH
    TestHelper.assert_eq(LogText.clean("x".repeat(limit)).length(), limit, "at the limit")
    TestHelper.assert_true(not LogText.clean("x".repeat(limit)).contains("…"), "nothing is cut")
    for length: int in [limit + 1, 100000]:
        var cleaned := LogText.clean("map.json: " + "\n".repeat(length) + ": unknown field")
        TestHelper.assert_eq(cleaned.length(), limit, "%d are cut" % length)
        TestHelper.assert_true(cleaned.begins_with("map.json: ?"), "start")
        TestHelper.assert_true(cleaned.contains("…"), "shows that something is missing")
        TestHelper.assert_true(cleaned.ends_with("?: unknown field"), "end")
