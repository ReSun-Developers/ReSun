class_name DataFields
extends RefCounted

## DataFields — sets the exported fields of a resource from values that were read from a text
## file. `Object.set()` turns a wrong type into 0 or an empty list without a word, so the types
## are checked here.


## Sets every field that `values` names. A field that does not exist or has the wrong type is
## left as it is and gives one message in `errors`, which begins with the field.
static func apply(target: Resource, values: Dictionary, errors: Array[String]) -> void:
    var fields: Dictionary[String, Dictionary] = {}
    for property in target.get_property_list():
        if (
            property.usage & PROPERTY_USAGE_SCRIPT_VARIABLE
            and property.usage & PROPERTY_USAGE_STORAGE
        ):
            fields[property.name] = property
    for field: String in values:
        if not fields.has(field):
            errors.append("%s: unknown field%s" % [field, suggestion(field, fields.keys())])
            continue
        var expected := _expected(fields[field])
        var value: Variant = _convert(values[field], fields[field])
        if value == null:
            errors.append("%s: expected %s, got %s" % [field, expected, _shown(values[field])])
            continue
        target.set(field, value)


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


## `value` as `property` needs it, or null when it has the wrong type.
static func _convert(value: Variant, property: Dictionary) -> Variant:
    match int(property["type"]):
        TYPE_PACKED_STRING_ARRAY:
            var texts: Variant = _convert_list(value, TYPE_STRING)
            return null if texts == null else PackedStringArray(texts as Array)
        TYPE_ARRAY:
            return _convert_list(value, _element_type(property))
        var type:
            return value if typeof(value) == type else null


static func _convert_list(value: Variant, element_type: int) -> Variant:
    if not value is Array:
        return null
    for element: Variant in value:
        if typeof(element) != element_type:
            return null
    return Array(value as Array, element_type, "", null)


static func _expected(property: Dictionary) -> String:
    match int(property["type"]):
        TYPE_PACKED_STRING_ARRAY:
            return "a list of texts"
        TYPE_ARRAY:
            return "a list of %ss" % _type_name(_element_type(property))
        var type:
            return "a " + _type_name(type)


## Type of the elements of a typed array, from its hint `<type>:<class>`.
static func _element_type(property: Dictionary) -> int:
    return String(property["hint_string"]).to_int()


static func _type_name(type: int) -> String:
    match type:
        TYPE_BOOL:
            return "true or false"
        TYPE_INT:
            return "whole number"
        TYPE_FLOAT:
            return "number"
        TYPE_STRING:
            return "text"
        TYPE_DICTIONARY:
            return "table"
    return type_string(type)


static func _shown(value: Variant) -> String:
    return JSON.stringify(value).left(60)
