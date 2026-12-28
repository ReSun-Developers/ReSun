class_name DataFields
extends RefCounted

## DataFields — sets the exported fields of a resource from values that were read from a text
## file. `Object.set()` turns a wrong type into 0 or an empty list without a word, so the types
## are checked here.
##
## How a value is written: whole numbers may come as 5.0, which is what the JSON reader makes of
## a 5. A choice is its name or its number, a vector a list of numbers, a color `"#rrggbb"`. A
## list replaces the old one, `{_add = […], _remove = […]}` changes it. A table is merged by key.
## Another resource is named by its id.
##
## A number has to be in the range that its field declares, `@export_range(0, 100)`, which for a
## vector is `@export_custom(PROPERTY_HINT_RANGE, "0,100")`. Without one the limit is
## `MAX_NUMBER`. That keeps loops, allocations and sums of the game within bounds.

## Largest number, with either sign, that a field takes when it declares no range.
const MAX_NUMBER: float = 1e9

## Hint of a table that is taken as it is, because its user checks what it contains.
const ANY_CONTENT: String = "any_content"


## Sets every field that `values` names. A field that does not exist or has the wrong type is
## left as it is and gives one message in `errors`, which begins with the field. Lists and tables
## are replaced and never changed in place, so a shallow copy of a resource can be the target.
## `find_resource` gives the resource of a class with an id, `func(type: StringName, id: String,
## problem: Array[String]) -> Resource`. Without it, or when it returns null, the field stays.
static func apply(
    target: Resource,
    values: Dictionary,
    errors: Array[String],
    find_resource: Callable = Callable()
) -> void:
    var fields := fields_of(target)
    for field: String in values:
        if not fields.has(field):
            errors.append("%s: unknown field%s" % [field, suggestion(field, fields.keys())])
            continue
        var property := fields[field]
        var problem: Array[String] = []
        var value: Variant = _convert(
            values[field], property, target.get(field), find_resource, problem
        )
        if value != null:
            target.set(field, value)
        elif problem.is_empty():
            errors.append(_mistake(field, _expected(property), values[field]))
        else:
            errors.append("%s: %s" % [field, problem[0]])


## The exported fields of `resource` by name, as `get_property_list()` describes them.
static func fields_of(resource: Resource) -> Dictionary[String, Dictionary]:
    const EXPORTED := PROPERTY_USAGE_SCRIPT_VARIABLE | PROPERTY_USAGE_STORAGE
    var fields: Dictionary[String, Dictionary] = {}
    for property in resource.get_property_list():
        if property.usage & EXPORTED == EXPORTED:
            fields[property.name] = property
    return fields


## `, did you mean "x"?` with the known name closest to `text`, or "" when none is close.
static func suggestion(text: String, known: Array) -> String:
    var best := ""
    var best_similarity := 0.5
    for candidate: String in known:
        var similarity := text.to_lower().similarity(candidate.to_lower())
        if similarity > best_similarity:
            best = candidate
            best_similarity = similarity
    return ', did you mean "%s"?' % best if best else ""


## Whether `value` is a whole number that the game can use, for values that belong to no field.
static func is_whole_number(value: Variant) -> bool:
    return _is_whole(value) and _in_range(value)


## `value` as `property` needs it, or null when that is not possible. `problem` then says why,
## or stays empty when the type is wrong.
static func _convert(
    value: Variant,
    property: Dictionary,
    current: Variant,
    find_resource: Callable,
    problem: Array[String]
) -> Variant:
    match int(property["type"]):
        TYPE_INT:
            if property["hint"] == PROPERTY_HINT_ENUM:
                return _choice(value, property["hint_string"])
            return int(value) if _is_whole(value) and _in_range(value, property) else null
        TYPE_FLOAT:
            return float(value) if _in_range(value, property) else null
        TYPE_VECTOR2I:
            var cell: Variant = _numbers(value, 2, property)
            var is_cell: bool = cell != null and (cell as Array).all(_is_whole)
            return Vector2i(int(cell[0]), int(cell[1])) if is_cell else null
        TYPE_VECTOR3:
            var axes: Variant = _numbers(value, 3, property)
            return Vector3(axes[0], axes[1], axes[2]) if axes != null else null
        TYPE_COLOR:
            var is_color: bool = value is String and Color.html_is_valid(value)
            return Color.html(value) if is_color else null
        TYPE_DICTIONARY:
            if current == null or property["hint_string"] == ANY_CONTENT:
                return value if value is Dictionary else null
            return _merged(value, current, problem)
        TYPE_OBJECT:
            if not value is String:
                return null
            return _resource(property["class_name"], value, find_resource, problem)
        TYPE_ARRAY, TYPE_PACKED_STRING_ARRAY:
            return _list(value, property, current, find_resource, problem)
        var type:
            return value if typeof(value) == type else null


static func _list(
    value: Variant,
    property: Dictionary,
    current: Variant,
    find_resource: Callable,
    problem: Array[String]
) -> Variant:
    var element := _element(property)
    var is_change: bool = (
        value is Dictionary
        and not value.is_empty()
        and value.keys().all(func(key: String) -> bool: return key in ["_add", "_remove"])
    )
    if not is_change and not value is Array:
        return null
    var parts: Dictionary[String, Array] = {"_add": [], "_remove": []}
    for part: String in parts:
        var given: Variant = value.get(part, []) if is_change else (value if part == "_add" else [])
        if not given is Array:
            return null
        for entry: Variant in given:
            var converted: Variant = _convert(entry, element, null, find_resource, problem)
            if converted == null:
                return null
            parts[part].append(converted)
    var out: Array = Array(current).duplicate() if is_change else []
    for entry: Variant in parts["_remove"]:
        out.erase(entry)
    for entry: Variant in parts["_add"]:
        if not (is_change and entry in out):
            out.append(entry)
    if property["type"] == TYPE_PACKED_STRING_ARRAY:
        return PackedStringArray(out)
    var typed: Array = (current as Array).duplicate()
    typed.assign(out)
    return typed


## `value` merged into the table `current`. Its values have the type of those that are there.
static func _merged(value: Variant, current: Dictionary, problem: Array[String]) -> Variant:
    if not value is Dictionary:
        return null
    var out := current.duplicate()
    var sample: Variant = null if current.is_empty() else current.values()[0]
    if sample is Object:
        problem.append("cannot be changed here")
        return null
    for key: Variant in value:
        var entry: Variant = value[key]
        if sample is int:
            entry = int(entry) if _is_whole(entry) and _in_range(entry) else null
        elif sample is float:
            entry = float(entry) if _in_range(entry) else null
        elif sample != null or not _in_range(entry):
            entry = null
        if entry == null:
            var type := typeof(sample) if sample != null else TYPE_FLOAT
            var expected := _expected({"type": type, "hint": PROPERTY_HINT_NONE})
            problem.append(_mistake(key, expected, value[key]))
            return null
        out[key] = entry
    return out


static func _resource(
    type: StringName, id: String, find_resource: Callable, problem: Array[String]
) -> Resource:
    if not find_resource.is_valid():
        return null
    return find_resource.call(type, id, problem)


## The number of a choice, given by its name or number, from a hint `None:0,Low:1`.
static func _choice(value: Variant, hint: String) -> Variant:
    for choice in hint.split(","):
        var number := choice.get_slice(":", 1).to_int()
        if value is String and choice.get_slice(":", 0).nocasecmp_to(value) == 0:
            return number
        if _is_whole(value) and int(value) == number:
            return number
    return null


static func _is_number(value: Variant) -> bool:
    return value is int or (value is float and is_finite(value))


static func _is_whole(value: Variant) -> bool:
    return value is int or (_is_number(value) and value == floorf(value))


static func _in_range(value: Variant, property: Dictionary = {}) -> bool:
    var limits := _limits(property)
    return _is_number(value) and value >= limits[0] and value <= limits[1]


## The smallest and the largest number that `property` takes.
static func _limits(property: Dictionary) -> Array[float]:
    if property.get("hint") != PROPERTY_HINT_RANGE:
        return [-MAX_NUMBER, MAX_NUMBER]
    var hint: String = property["hint_string"]
    return [hint.get_slice(",", 0).to_float(), hint.get_slice(",", 1).to_float()]


static func _numbers(value: Variant, count: int, property: Dictionary) -> Variant:
    if value is Array and value.size() == count and value.all(_in_range.bind(property)):
        return value
    return null


## What the elements of a list are, in the form of a property. The hint of a typed array is
## `<type>:`, or `<type>/<hint>:<class>` for resources.
static func _element(property: Dictionary) -> Dictionary:
    var hint: String = property["hint_string"]
    return {
        "type": hint.get_slice(":", 0).get_slice("/", 0).to_int(),
        "hint": PROPERTY_HINT_NONE,
        "hint_string": "",
        "class_name": StringName(hint.get_slice(":", 1)),
    }


static func _mistake(field: String, expected: String, value: Variant) -> String:
    return "%s: expected %s, got %s" % [field, expected, JSON.stringify(value).left(60)]


static func _expected(property: Dictionary) -> String:
    match int(property["type"]):
        TYPE_BOOL:
            return "true or false"
        TYPE_INT:
            if property["hint"] == PROPERTY_HINT_ENUM:
                var names: Array[String] = []
                for choice: String in property["hint_string"].split(","):
                    names.append(choice.get_slice(":", 0))
                return "one of " + ", ".join(names)
            return "a whole number" + _range_text(property)
        TYPE_FLOAT:
            return "a number" + _range_text(property)
        TYPE_STRING:
            return "a text"
        TYPE_VECTOR2I:
            return "two whole numbers like [1, 2]" + _range_text(property)
        TYPE_VECTOR3:
            return "three numbers like [1, 2, 3]" + _range_text(property)
        TYPE_COLOR:
            return 'a color like "#ff8000"'
        TYPE_DICTIONARY:
            return "a table"
        TYPE_OBJECT:
            return "an id of " + String(property["class_name"])
        TYPE_ARRAY, TYPE_PACKED_STRING_ARRAY:
            match int(_element(property)["type"]):
                TYPE_STRING:
                    return "a list of texts"
                TYPE_DICTIONARY:
                    return "a list of tables"
                TYPE_OBJECT:
                    return "a list of %s ids" % _element(property)["class_name"]
            return "a list, each entry " + _expected(_element(property))
    return type_string(property["type"])


static func _range_text(property: Dictionary) -> String:
    var texts := _limits(property).map(
        func(limit: float) -> String: return str(limit).trim_suffix(".0")
    )
    return " from %s to %s" % texts
