class_name RulesPatch
extends RefCounted

## RulesPatch — changes values of the game: for as long as the game is selected (mods and
## tweaks), and on top of that for one match (map and mission). A patch is plain data:
## category, id, and only the fields that change.
##
##     {"entities": {"GDI_SANDBAGS": {"buildable": true}}, "global": {"build_speed": 0.2}}
##
## The changed entries are copies, and whatever names one of them is copied with it, so the
## resources of the game are never touched. The copies are handed to the owners of the data,
## `EntityFactory` and `GameContext`, where everybody asks for it.
##
## Patches come as a list of parts, the later one wins per field. A part is
## `{"source": where it comes from, "rules": the patch}`. Parts of a mod have its id as `mod`,
## and those with `can_add` may add entries with `_inherits`. A new entry has the values that its
## parent has after this mod, wherever in the files of the mod the two are.

## In the order they are applied: an entity can name a weapon that another part changes.
const CATEGORIES: Array[String] = ["global", "projectiles", "warheads", "weapons", "entities"]

## Where the resources that a field names by id are, below each data set of the game.
const FOLDERS: Dictionary[StringName, String] = {
    &"WeaponData": "weapons",
    &"ArtData": "art",
    &"FxData": "fx",
    &"VoiceData": "audio",
}

## All weapons by id once a patch was applied, else empty. Nobody else has a list of them.
static var _game_weapons: Dictionary = {}
static var _match_weapons: Dictionary = {}

## One message per problem.
var errors: Array[String] = []

## Id -> entry of each category except "global". An entry is a copy once it is changed.
var _entries: Dictionary[String, Dictionary] = {}
var _rules: GlobalRules = null
## The copies made so far, by the resource they stand for. A new entry stands for itself.
var _copies: Dictionary[Resource, Resource] = {}
## Class -> id -> resource, filled when a patch first names one of the class.
var _named: Dictionary[StringName, Dictionary] = {}
## Field -> the last mod that changed it.
var _changed_by: Dictionary[String, String] = {}


## Changes the values of the game that was just loaded, until another one is.
static func start_game(parts: Array[Dictionary]) -> void:
    _game_weapons = {}
    _match_weapons = {}
    if GameContext.rules == null or parts.is_empty():
        return
    var patch := RulesPatch.new(parts)
    GameContext.rules = patch._rules
    EntityFactory.set_game_entities(patch._entries["entities"])
    _game_weapons = patch._entries["weapons"]


## Puts the values for a match in effect: those of the game with `parts` on top.
static func start_match(parts: Array[Dictionary]) -> void:
    end_match()
    var is_empty := func(part: Dictionary) -> bool:
        return part["rules"] is Dictionary and part["rules"].is_empty()
    if GameContext.rules == null or parts.all(is_empty):
        return
    var patch := RulesPatch.new(parts)
    GameContext.set_match_rules(patch._rules)
    EntityFactory.set_match_entities(patch._entries["entities"])
    _match_weapons = patch._entries["weapons"]


## Puts the values of the game back. Does nothing when none are changed.
static func end_match() -> void:
    GameContext.set_match_rules(null)
    EntityFactory.set_match_entities({})
    _match_weapons = {}


## Every weapon in effect by its id.
static func get_weapons() -> Dictionary:
    if not _match_weapons.is_empty():
        return _match_weapons
    if not _game_weapons.is_empty():
        return _game_weapons
    return _resources_of(&"WeaponData")


## Applies `parts` to copies of the values in effect.
func _init(parts: Array[Dictionary]) -> void:
    var rules := GameContext.rules
    _rules = rules.duplicate()
    _entries = {
        "projectiles": rules.projectiles.duplicate(),
        "warheads": rules.warheads.duplicate(),
        "weapons": get_weapons().duplicate(),
        "entities": EntityFactory.get_entities().duplicate(),
    }
    _named[&"WeaponData"] = _entries["weapons"]
    for part in parts:
        _check_categories(part["source"], part["rules"])
    var groups := _by_mod(parts)
    for category in CATEGORIES:
        for group in groups:
            _add_category(group, category)
        if category == "weapons":
            _relink_weapons()
    _rules.projectiles = _entries["projectiles"]
    _rules.warheads = _entries["warheads"]
    for error in errors:
        push_warning(LogText.clean("RulesPatch: " + error))


func _check_categories(source: String, rules: Variant) -> void:
    if not rules is Dictionary:
        errors.append("%s: rules: expected a table" % source)
        return
    for category: Variant in rules:
        if str(category) not in CATEGORIES:
            var hint := DataFields.suggestion(str(category), CATEGORIES)
            errors.append("%s: %s: unknown category%s" % [source, category, hint])
        elif not rules[category] is Dictionary:
            errors.append("%s: %s: expected a table" % [source, category])


## Neighbours in `parts` that belong to the same mod together, every other part alone.
func _by_mod(parts: Array[Dictionary]) -> Array[Array]:
    var groups: Array[Array] = []
    var last: String = ""
    for part in parts:
        var mod: String = part.get("mod", "")
        if mod.is_empty() or mod != last:
            groups.append([])
        groups[-1].append(part)
        last = mod
    return groups


func _add_category(group: Array, category: String) -> void:
    # Id -> its changes in the files of this mod, the one that adds it first.
    var changes: Dictionary[String, Array] = {}
    for part: Dictionary in group:
        var patch: Variant = part["rules"]
        if not (patch is Dictionary and patch.get(category) is Dictionary):
            continue
        if category == "global":
            _note_mod(part, category, patch[category])
            _change(_rules, patch[category], "%s: global" % part["source"])
            continue
        for id: String in patch[category]:
            var place := "%s: %s.%s" % [part["source"], category, id]
            if id.is_empty():
                errors.append("%s: the id is empty" % place)
            elif not patch[category][id] is Dictionary:
                errors.append("%s: expected a table with the changed fields" % place)
            else:
                var fields: Dictionary = patch[category][id].duplicate()
                var change := {"part": part, "place": place, "fields": fields}
                var known: Array = changes.get_or_add(id, [])
                if part.get("can_add", false) and fields.has("_inherits"):
                    change["parent"] = fields["_inherits"]
                    fields.erase("_inherits")
                    if known.is_empty() or not known[0].has("parent"):
                        known.push_front(change)
                        continue
                known.append(change)
    for id in _parents_first(changes, _entries.get(category, {})):
        for change: Dictionary in changes[id]:
            _apply_change(category, id, change)


## The ids of `changes`, each after the one that it inherits from. Those that go round in a
## circle are left out with a message.
func _parents_first(changes: Dictionary[String, Array], entries: Dictionary) -> Array[String]:
    var sorted: Dictionary[String, bool] = {}
    for id in changes:
        var line: Array[String] = []
        var seen: Dictionary[String, bool] = {}
        var next: Variant = id
        while next is String and changes.has(next) and not sorted.has(next) and not seen.has(next):
            line.append(next)
            seen[next] = true
            next = null if entries.has(next) else changes[next][0].get("parent")
        if next is String and seen.has(next):
            var circle := line.slice(line.find(next))
            line = line.slice(0, line.find(next))
            for one in circle:
                sorted[one] = false
            var place: String = changes[next][0]["place"]
            errors.append("%s: _inherits goes round in a circle: %s" % [place, ", ".join(circle)])
        line.reverse()
        for one in line:
            sorted[one] = true
    var out: Array[String] = []
    for id in sorted:
        if sorted[id]:
            out.append(id)
    return out


func _apply_change(category: String, id: String, change: Dictionary) -> void:
    var entries := _entries[category]
    if change.has("parent"):
        if not _add_entry(entries, id, change["parent"], change["place"]):
            return
    elif not entries.has(id):
        var hint := DataFields.suggestion(id, entries.keys())
        errors.append("%s: unknown id%s" % [change["place"], hint])
        return
    entries[id] = _own(entries[id])
    _note_mod(change["part"], "%s.%s" % [category, id], change["fields"])
    _change(entries[id], change["fields"], change["place"])


## Adds a copy of the entry `parent`, with the values it has at this point.
func _add_entry(entries: Dictionary, id: String, parent: Variant, place: String) -> bool:
    if entries.has(id):
        errors.append("%s: the id exists already, _inherits is for new ones" % place)
        return false
    if not entries.has(parent):
        var hint := DataFields.suggestion(str(parent), entries.keys())
        errors.append('%s._inherits: unknown id "%s"%s' % [place, parent, hint])
        return false
    var entry: Resource = entries[parent].duplicate()
    entry.set("id", id)
    entries[id] = entry
    _copies[entry] = entry
    return true


## Tells in the log when a mod changes what another mod has changed.
func _note_mod(part: Dictionary, place: String, fields: Dictionary) -> void:
    if not part.has("mod"):
        return
    for field: String in fields:
        var value: Variant = fields[field]
        if value is Dictionary:
            # Both changes of a list count, and a table is merged by key.
            if not (value.has("_add") or value.has("_remove")):
                _note_mod(part, "%s.%s" % [place, field], value)
            continue
        var key := "%s.%s" % [place, field]
        var other: String = _changed_by.get(key, part["mod"])
        if other != part["mod"]:
            var message := "RulesPatch: %s: mod %s replaces the value of mod %s"
            print(LogText.clean(message % [key, part["mod"], other]))
        _changed_by[key] = part["mod"]


## Sets fields of `entry`, which is a copy already. What its own check then complains about, and
## did not before, is reported as well.
func _change(entry: Resource, fields: Dictionary, place: String) -> void:
    var accepted := fields.duplicate()
    if accepted.erase("id"):
        errors.append("%s.id: cannot be changed" % place)
    var problems: Array[String] = []
    var before := _check(entry)
    DataFields.apply(entry, accepted, problems, _find_resource)
    for problem in problems:
        errors.append("%s.%s" % [place, problem])
    for complaint in _check(entry):
        if complaint not in before:
            errors.append("%s: %s" % [place, complaint])


func _check(entry: Resource) -> PackedStringArray:
    if entry is GlobalRules:
        return (entry as GlobalRules).validate_cell_occupancy()
    var complaints: PackedStringArray = []
    if entry.has_method("validate"):
        complaints.append_array(entry.call("validate"))
    if entry is WarheadData:
        complaints.append_array(
            (entry as WarheadData).validate_against_armor(_rules.get_armor_ids())
        )
    return complaints


## The copy that stands for `entry`. Shallow, because no list or table is changed in place.
func _own(entry: Resource) -> Resource:
    if entry in _copies.values():
        return entry
    if not _copies.has(entry):
        _copies[entry] = entry.duplicate()
    return _copies[entry]


## Gives the entities the copies of the weapons they carry.
func _relink_weapons() -> void:
    var entities := _entries["entities"]
    for id: String in entities:
        for field: String in ["weapons", "elite_weapons"]:
            var weapons: Array[WeaponData] = entities[id].get(field)
            var linked: Array[WeaponData] = []
            for weapon in weapons:
                linked.append(_copies.get(weapon, weapon))
            if linked == weapons:
                continue
            entities[id] = _own(entities[id])
            entities[id].set(field, linked)


## The resource that a field of `type` names by its `id`, see `DataFields.apply`.
func _find_resource(type: StringName, id: String, problem: Array[String]) -> Resource:
    if not FOLDERS.has(type):
        problem.append("cannot be changed here")
        return null
    if not _named.has(type):
        _named[type] = _resources_of(type)
    var known := _named[type]
    if not known.has(id):
        problem.append('unknown id "%s"%s' % [id, DataFields.suggestion(id, known.keys())])
    return known.get(id)


## Every resource of `type` in the data sets of the game by its id, the later data set wins.
static func _resources_of(type: StringName) -> Dictionary:
    var out := {}
    for root in GameContext.current.data_sets if GameContext.current else []:
        _collect(root.path_join(FOLDERS[type]), type, out)
    return out


static func _collect(folder: String, type: StringName, into: Dictionary) -> void:
    for file in ResourceLoader.list_directory(folder):
        if file.ends_with("/"):
            _collect(folder.path_join(file), type, into)
        elif file.ends_with(".tres"):
            var resource := load(folder.path_join(file))
            var script := resource.get_script() as Script if resource else null
            if script and script.get_global_name() == type:
                into[resource.get("id")] = resource
