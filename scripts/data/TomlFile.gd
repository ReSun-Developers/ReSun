class_name TomlFile
extends RefCounted

## TomlFile — the one place that reads `.toml` files. They hold plain data and can come
## from anybody, so they are read as text and never go through `load()`.

## Bytes. Reading 1 MB takes seconds, and all values of the game are about that much.
const MAX_SIZE: int = 4 * 1024 * 1024


## The tables of the file at `path`, with String keys. A file that cannot be read gives an
## empty dictionary and one message in `errors`, which names the file and the place.
static func read(path: String, errors: Array[String]) -> Dictionary:
    var file := FileAccess.open(path, FileAccess.READ)
    if file == null:
        errors.append("%s: %s" % [path, error_string(FileAccess.get_open_error())])
        return {}
    if file.get_length() > MAX_SIZE:
        errors.append("%s: larger than %s" % [path, String.humanize_size(MAX_SIZE)])
        return {}
    var bytes := file.get_buffer(file.get_length())
    file.close()
    if bytes.slice(0, 3) == PackedByteArray([0xEF, 0xBB, 0xBF]):
        bytes = bytes.slice(3)
    var text := bytes.get_string_from_utf8()
    if text.to_utf8_buffer() != bytes:
        errors.append("%s: the text is not encoded as UTF-8" % path)
        return {}
    var problems: Array[String] = []
    var tables: Variant = TOML.parse_string(text, problems)
    if not problems.is_empty():
        # What follows the first one is often only its consequence.
        errors.append("%s, %s" % [path, problems[0]])
        return {}
    return _with_text_keys(tables)


## The reader's keys are StringNames, which `is String` does not accept.
static func _with_text_keys(value: Variant) -> Variant:
    if value is Dictionary:
        var out: Dictionary = {}
        for key: Variant in value:
            out[String(key)] = _with_text_keys(value[key])
        return out
    if value is Array:
        return (value as Array).map(_with_text_keys)
    return value
