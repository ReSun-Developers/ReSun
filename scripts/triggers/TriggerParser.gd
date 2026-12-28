class_name TriggerParser
extends RefCounted

## TriggerParser — parses and validates a map `triggers` array into trigger
## definitions. A trigger with a value of the wrong type is left out. A definition that can be
## read and is wrong is an error, and the caller must reject the whole set then. See the
## `trigger-engine` capability.

const ATTACH_KINDS: Array[String] = ["general", "house", "cell", "object"]
const MIN_PERSISTENCE: int = 0
const MAX_PERSISTENCE: int = 2

## The fields that are read here, with the type they have in a map file.
const TRIGGER_FIELDS: Dictionary[String, int] = {
    "id": TYPE_STRING,
    "owner": TYPE_STRING,
    "name": TYPE_STRING,
    "enabled": TYPE_BOOL,
    "difficulty": TYPE_ARRAY,
    "pass_on": TYPE_BOOL,
    "tags": TYPE_ARRAY,
    "events": TYPE_ARRAY,
    "actions": TYPE_ARRAY,
}
const TAG_FIELDS: Dictionary[String, int] = {
    "id": TYPE_STRING,
    "persistence": TYPE_FLOAT,
    "attach": TYPE_STRING,
    "cells": TYPE_ARRAY,
    "object": TYPE_STRING,
}
## Of an event and of an action.
const CALL_FIELDS: Dictionary[String, int] = {"id": TYPE_FLOAT, "params": TYPE_ARRAY}


## Returns `{definitions: Dictionary, errors: Array[String], skipped: Array[String]}`.
## `skipped` names the triggers that were left out. `global_names`/`local_names`/`waypoint_ids`
## are the declared names used to resolve references. `is_incomplete` says that some of them
## could not be read: a reference to an unknown name then only leaves out its own trigger, as
## it does when a trigger could not be read.
static func parse(
    triggers_data: Array,
    global_names: Array,
    local_names: Array,
    waypoint_ids: Array,
    is_incomplete: bool = false,
) -> Dictionary:
    var errors: Array[String] = []
    var skipped: Array[String] = []
    var readable: Array[Dictionary] = []
    # An action on a trigger that was left out does nothing, so its names count as known.
    var trigger_ids: Dictionary = {}
    var tag_ids: Dictionary = {}
    for i in triggers_data.size():
        var entry: Variant = triggers_data[i]
        if not _has_id(entry):
            skipped.append("entry %d" % (i + 1))
            continue
        trigger_ids[entry["id"]] = true
        var tags: Variant = entry.get("tags")
        for tag: Variant in tags if tags is Array else []:
            if _has_id(tag):
                tag_ids[tag["id"]] = true
        var part := _wrong_part(entry)
        if part.is_empty():
            readable.append(entry)
        else:
            skipped.append("%s (%s)" % [entry["id"], part])

    is_incomplete = is_incomplete or not skipped.is_empty()
    var known: Dictionary[String, Dictionary] = {
        "global": _as_set(global_names),
        "local": _as_set(local_names),
        "waypoint": _as_set(waypoint_ids),
        "trigger": trigger_ids,
        "tag": tag_ids,
    }
    var definitions: Dictionary = {}
    for raw in readable:
        var id: String = raw["id"]
        if definitions.has(id):
            errors.append("duplicate trigger id '%s'" % id)
            continue
        var unresolved: Array[String] = []
        var def := _parse_one(raw, known, unresolved, errors)
        if is_incomplete and not unresolved.is_empty():
            skipped.append("%s (%s)" % [id, unresolved[0]])
            continue
        for reference in unresolved:
            errors.append("trigger '%s' references %s" % [id, reference])
        definitions[id] = def
    return {"definitions": definitions, "errors": errors, "skipped": skipped}


static func _has_id(entry: Variant) -> bool:
    return entry is Dictionary and entry.get("id") is String and not entry["id"].is_empty()


static func _as_set(names: Array) -> Dictionary:
    var out: Dictionary = {}
    for name: Variant in names:
        out[name] = true
    return out


## The part of a trigger that has a value of the wrong type, or "".
static func _wrong_part(raw: Dictionary) -> String:
    var field := MapLoader.wrong_field(raw, TRIGGER_FIELDS)
    if not field.is_empty():
        return field
    var flags: Array = raw.get("difficulty", [])
    if not flags.all(func(flag: Variant) -> bool: return flag is bool):
        return "difficulty"
    if not (raw.get("tags", []) as Array).all(_is_tag):
        return "tags"
    if not (raw.get("events", []) as Array).all(_is_call.bind(TriggerCatalog.EVENTS)):
        return "events"
    if not (raw.get("actions", []) as Array).all(_is_call.bind(TriggerCatalog.ACTIONS)):
        return "actions"
    return ""


static func _is_tag(raw: Variant) -> bool:
    if not MapLoader.is_readable(raw, TAG_FIELDS):
        return false
    var cells: Array = raw.get("cells", [])
    return (
        DataFields.is_whole_number(raw.get("persistence", 0))
        and cells.all(func(cell: Variant) -> bool: return cell is String)
    )


## Whether an event or action and its parameters have the types that `catalog` declares.
static func _is_call(raw: Variant, catalog: Dictionary) -> bool:
    if not MapLoader.is_readable(raw, CALL_FIELDS):
        return false
    if not DataFields.is_whole_number(raw.get("id", 0)):
        return false
    var params: Array = raw.get("params", [])
    var meta: Variant = catalog.get(int(raw.get("id", -1)))
    var declared: Array = meta["params"] if meta else []
    for i in mini(params.size(), declared.size()):
        var is_number: bool = declared[i]["type"] == "int"
        if not (DataFields.is_whole_number(params[i]) if is_number else params[i] is String):
            return false
    return true


## `unresolved` gets the names that the trigger refers to and that are not `known`.
static func _parse_one(
    raw: Dictionary,
    known: Dictionary[String, Dictionary],
    unresolved: Array[String],
    errors: Array[String],
) -> Dictionary:
    var id: String = raw["id"]
    var tags: Array = []
    for tag_entry: Dictionary in raw.get("tags", []):
        var tag := _parse_tag(tag_entry, id, errors)
        if not tag.is_empty():
            tags.append(tag)
    if tags.is_empty():
        errors.append("trigger '%s' has no tags and can never be armed" % id)

    var events: Array = []
    for entry: Dictionary in raw.get("events", []):
        var event := _parse_call(entry, "event", TriggerCatalog.EVENTS, id, errors)
        if not event.is_empty():
            _check_refs(event, TriggerCatalog.EVENTS, known, unresolved)
            events.append(event)
    if events.is_empty():
        errors.append("trigger '%s' has no events" % id)

    var actions: Array = []
    for entry: Dictionary in raw.get("actions", []):
        var action := _parse_call(entry, "action", TriggerCatalog.ACTIONS, id, errors)
        if not action.is_empty():
            _check_refs(action, TriggerCatalog.ACTIONS, known, unresolved)
            actions.append(action)

    return {
        "id": id,
        "owner": raw.get("owner", ""),
        "name": raw.get("name", ""),
        "enabled": raw.get("enabled", true),
        "difficulty": _parse_difficulty(raw.get("difficulty", [])),
        "pass_on": raw.get("pass_on", false),
        "tags": tags,
        "events": events,
        "actions": actions,
    }


static func _parse_difficulty(flags: Array) -> Array:
    return flags if flags.size() == 3 else [true, true, true]


static func _parse_tag(raw: Dictionary, trigger_id: String, errors: Array[String]) -> Dictionary:
    var persistence := int(raw.get("persistence", 0))
    if persistence < MIN_PERSISTENCE or persistence > MAX_PERSISTENCE:
        errors.append("trigger '%s' tag persistence %d out of range" % [trigger_id, persistence])
        return {}
    var attach: String = raw.get("attach", "general")
    if not ATTACH_KINDS.has(attach):
        errors.append("trigger '%s' tag attach '%s' unknown" % [trigger_id, attach])
        return {}
    var holders: Array = []
    if attach == "cell":
        var cells: Array = raw.get("cells", [])
        if cells.is_empty():
            errors.append("trigger '%s' cell tag has no cells" % trigger_id)
            return {}
        for cell_text: String in cells:
            var cell: Variant = ScenarioState.parse_cell(cell_text)
            if cell == null:
                errors.append("trigger '%s' has malformed cell '%s'" % [trigger_id, cell_text])
                return {}
            holders.append({"type": "cell", "cell": cell})
    elif attach == "object":
        var object_id: String = raw.get("object", "")
        if object_id.is_empty():
            errors.append("trigger '%s' object tag has no object id" % trigger_id)
            return {}
        holders.append({"type": "object", "id": object_id})
    return {
        "id": raw.get("id", ""),
        "persistence": persistence,
        "attach": attach,
        "holders": holders,
    }


## An event or an action, which `kind` says, or `{}` when it is not in the catalog.
static func _parse_call(
    raw: Dictionary, kind: String, catalog: Dictionary, trigger_id: String, errors: Array[String]
) -> Dictionary:
    var id := int(raw.get("id", -1))
    if not catalog.has(id):
        errors.append("trigger '%s' names unknown %s id %d" % [trigger_id, kind, id])
        return {}
    var params: Array = raw.get("params", [])
    var arity: int = catalog[id]["params"].size()
    if params.size() != arity:
        errors.append(
            (
                "trigger '%s' %s %d expects %d params, got %d"
                % [trigger_id, kind, id, arity, params.size()]
            )
        )
        return {}
    return {"id": id, "params": params}


static func _check_refs(
    call: Dictionary,
    catalog: Dictionary,
    known: Dictionary[String, Dictionary],
    unresolved: Array[String]
) -> void:
    var declared: Array = catalog[call["id"]]["params"]
    for i in declared.size():
        var type: String = declared[i]["type"]
        if known.has(type) and not known[type].has(call["params"][i]):
            unresolved.append("unknown %s '%s'" % [type, call["params"][i]])


## Merges an overlay array of trigger entries into `triggers_data` by trigger id.
## Keys present on an overlay entry replace the base entry's; base entries the
## overlay does not name are returned unchanged. New ids are appended, and so are entries
## without an id.
static func merge_overlay(triggers_data: Array, overlay: Array) -> Array:
    var out: Array = triggers_data.duplicate()
    var places: Dictionary[String, int] = {}
    for i in out.size():
        if _has_id(out[i]):
            places[out[i]["id"]] = i
    for patch: Variant in overlay:
        if _has_id(patch) and places.has(patch["id"]):
            var place := places[patch["id"]]
            out[place] = out[place].merged(patch, true)
            continue
        if _has_id(patch):
            places[patch["id"]] = out.size()
        out.append(patch)
    return out
