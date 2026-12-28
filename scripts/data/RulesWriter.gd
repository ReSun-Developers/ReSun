class_name RulesWriter
extends RefCounted

## RulesWriter — writes all values in effect to `.toml` files, in the form in which a mod can
## change them. The finished game has its own data only in a binary form.

const FLAG: String = "--write-rules"


## Writes one file per category into `folder`. Returns whether it worked.
static func write(folder: String) -> bool:
    var rules := GameContext.rules
    if rules == null or DirAccess.make_dir_recursive_absolute(folder) != OK:
        return false
    var tables: Dictionary[String, Dictionary] = {
        "projectiles": rules.projectiles,
        "warheads": rules.warheads,
        "weapons": RulesPatch.get_weapons(),
        "entities": EntityFactory.get_entities(),
    }
    var is_written := _write_file(folder, "global", "[global]\n" + _fields(rules))
    for category in tables:
        var text := ""
        var ids := tables[category].keys()
        ids.sort()
        for id: String in ids:
            text += "[%s.%s]\n%s\n" % [category, _key(id), _fields(tables[category][id])]
        is_written = _write_file(folder, category, text) and is_written
    return is_written


static func _write_file(folder: String, category: String, text: String) -> bool:
    var file := FileAccess.open(folder.path_join(category + ".toml"), FileAccess.WRITE)
    return file != null and file.store_string(text)


static func _fields(entry: Resource) -> String:
    var text := ""
    var fields := DataFields.fields_of(entry)
    for field in fields:
        var value := _value(entry.get(field), fields[field])
        if not value.is_empty() and field != "id":
            text += "%s = %s\n" % [field, value]
    return text


## `value` as TOML, or "" for what a patch cannot change.
static func _value(value: Variant, property: Dictionary = {}) -> String:
    match typeof(value):
        TYPE_INT when property.get("hint") == PROPERTY_HINT_ENUM:
            for choice: String in property["hint_string"].split(","):
                if choice.get_slice(":", 1).to_int() == value:
                    return JSON.stringify(choice.get_slice(":", 0))
        TYPE_BOOL, TYPE_INT, TYPE_FLOAT:
            return var_to_str(value)
        TYPE_STRING:
            return JSON.stringify(value)
        TYPE_VECTOR2I:
            return _list([value.x, value.y])
        TYPE_VECTOR3:
            return _list([value.x, value.y, value.z])
        TYPE_COLOR:
            return '"#%s"' % value.to_html(value.a < 1.0)
        TYPE_ARRAY, TYPE_PACKED_STRING_ARRAY:
            return _list(value)
        TYPE_DICTIONARY:
            var parts: Array[String] = []
            for key: Variant in value:
                var part := _value(value[key])
                if part.is_empty():
                    return ""
                parts.append("%s = %s" % [_key(str(key)), part])
            return "{ %s }" % ", ".join(parts)
        TYPE_OBJECT:
            var script := value.get_script() as Script if value else null
            if script and RulesPatch.FOLDERS.has(script.get_global_name()):
                return JSON.stringify(value.get("id"))
    return ""


static func _list(values: Variant) -> String:
    var parts: Array[String] = []
    for value: Variant in values:
        var part := _value(value)
        if part.is_empty():
            return ""
        parts.append(part)
    return "[%s]" % ", ".join(parts)


static func _key(text: String) -> String:
    return text if text.is_valid_identifier() else JSON.stringify(text)
