class_name CellRuns
## Text form of a value per cell in a map file: one entry covers a run of cells.
## `"18,17": "1 2*3"` means 1 on cell 18,17 and 2 on 18,18 to 18,20. A run follows y and
## ends before the first cell without a value.

const SEPARATOR: String = " "
const REPEAT: String = "*"


## The entries for `values`, which must not hold empty texts.
static func pack(values: Dictionary[Vector2i, String]) -> Dictionary[String, String]:
    var entries: Dictionary[String, String] = {}
    var cells := values.keys()
    cells.sort()
    var key := ""
    var next := Vector2i.MIN
    var i := 0
    while i < cells.size():
        var cell: Vector2i = cells[i]
        var value := values[cell]
        var count := 1
        while values.get(cell + Vector2i(0, count), "") == value:
            count += 1
        var text := _escape(value)
        if count > 1:
            text += REPEAT + str(count)
        if cell == next:
            entries[key] += SEPARATOR + text
        else:
            key = CellUtil.cell_key_str(cell)
            entries[key] = text
        next = cell + Vector2i(0, count)
        i += count
    return entries


## The values of an entry as [value, count] in their order. The value is null where the
## text makes no sense: what comes after it has lost its place. Nothing has room for more
## than `max_cells`, so what an entry holds beyond that many runs stays one text.
static func unpack(entry: String, max_cells: int) -> Array[Array]:
    var runs: Array[Array] = []
    for text in entry.split(SEPARATOR, true, max_cells):
        var value := text.get_slice(REPEAT, 0)
        var digits := text.trim_prefix(value + REPEAT) if text != value else "1"
        # As a float, because it may have more digits than an int can hold.
        var count := digits.to_float() if digits.is_valid_int() else 0.0
        if value.is_empty() or count < 1.0:
            runs.append([null, 1])
        else:
            runs.append([_unescape(value), int(minf(count, Vector2i.MAX.y))])
    return runs


## The characters that mean something in the text form are written as in a URL. The percent
## sign goes first, and last on the way back, so that a value may hold an escape itself.
static func _escape(value: String) -> String:
    return value.replace("%", "%25").replace(SEPARATOR, "%20").replace(REPEAT, "%2A")


static func _unescape(text: String) -> String:
    return text.replace("%2A", REPEAT).replace("%20", SEPARATOR).replace("%25", "%")
