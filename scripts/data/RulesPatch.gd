class_name RulesPatch
extends RefCounted

## RulesPatch — values of the game that a map or a mission changes for one match. A patch is
## plain data: category, id, and only the fields that change.
##
##     {"entities": {"GDI_SANDBAGS": {"buildable": true}}, "global": {"build_speed": 0.2}}
##
## The changed entries are copies, and whatever names one of them is copied with it, so the
## resources of the game are never touched. The copies are handed to the owners of the data,
## `EntityFactory` and `GameContext`, where everybody asks for it, and dropped with the match.

## In the order they are applied: an entity can name a weapon that the same patch changes.
const CATEGORIES: Array[String] = ["global", "projectiles", "warheads", "weapons", "entities"]

## Where the resources that a field names by id are, below each data set of the game.
const FOLDERS: Dictionary[StringName, String] = {
    &"WeaponData": "weapons",
    &"ArtData": "art",
    &"FxData": "fx",
    &"VoiceData": "audio",
}

## One message per problem.
var errors: Array[String] = []

## Id -> entry of each category except "global". An entry is a copy once it is changed.
var _entries: Dictionary[String, Dictionary] = {}
var _rules: GlobalRules = null
## The copies made so far, by the resource they stand for.
var _copies: Dictionary[Resource, Resource] = {}
## Class -> id -> resource, filled when a patch first names one of the class.
var _named: Dictionary[StringName, Dictionary] = {}


## Puts the values for a match in effect: those of the game with `patches` on top, each
## {"source": where it comes from, "rules": the patch}. The later one wins, per field.
static func start_match(patches: Array[Dictionary]) -> void:
    end_match()
    if GameContext.rules == null or patches.all(_is_empty):
        return
    var patch := RulesPatch.new(EntityFactory.get_entities(), GameContext.rules)
    for part in patches:
        patch.add(part["source"], part["rules"])
    for error in patch.errors:
        push_warning("RulesPatch: " + error)
    patch._rules.projectiles = patch._entries["projectiles"]
    patch._rules.warheads = patch._entries["warheads"]
    GameContext.set_match_rules(patch._rules)
    EntityFactory.set_match_entities(patch._entries["entities"])


## Puts the values of the game back. Does nothing when none are changed.
static func end_match() -> void:
    GameContext.set_match_rules(null)
    EntityFactory.set_match_entities({})


static func _is_empty(patch: Dictionary) -> bool:
    return patch["rules"] is Dictionary and patch["rules"].is_empty()


func _init(entities: Dictionary, rules: GlobalRules) -> void:
    _rules = rules.duplicate()
    _entries = {
        "projectiles": rules.projectiles.duplicate(),
        "warheads": rules.warheads.duplicate(),
        "weapons": {},
        "entities": entities.duplicate(),
    }


## Applies the changes of one patch on top of those before it.
func add(source: String, rules: Variant) -> void:
    if not rules is Dictionary:
        errors.append("%s: rules: expected a table" % source)
        return
    for category: Variant in rules:
        if str(category) not in CATEGORIES:
            var hint := DataFields.suggestion(str(category), CATEGORIES)
            errors.append("%s: %s: unknown category%s" % [source, category, hint])
    for category in CATEGORIES:
        if not rules.has(category):
            continue
        var changes: Variant = rules[category]
        if not changes is Dictionary:
            errors.append("%s: %s: expected a table" % [source, category])
        elif category == "global":
            _change(_rules, changes, "%s: global" % source)
        else:
            _add_category(source, category, changes)


func _add_category(source: String, category: String, changes: Dictionary) -> void:
    if category == "weapons":
        _entries["weapons"] = _resources_of(&"WeaponData")
    var entries := _entries[category]
    for id: Variant in changes:
        var place := "%s: %s.%s" % [source, category, id]
        if not entries.has(id):
            var hint := DataFields.suggestion(str(id), entries.keys())
            errors.append("%s: unknown id%s" % [place, hint])
        elif not changes[id] is Dictionary:
            errors.append("%s: expected a table with the changed fields" % place)
        else:
            entries[id] = _own(entries[id])
            _change(entries[id], changes[id], place)
    if category == "weapons":
        _relink_weapons()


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
    var known := _resources_of(type)
    if not known.has(id):
        problem.append('unknown id "%s"%s' % [id, DataFields.suggestion(id, known.keys())])
    return known.get(id)


## Every resource of `type` in the data sets of the game by its id, the later data set wins.
## Weapons may be copies already.
func _resources_of(type: StringName) -> Dictionary:
    if not _named.has(type):
        _named[type] = {}
        for root in GameContext.current.data_sets if GameContext.current else []:
            _collect(root.path_join(FOLDERS[type]), type, _named[type])
    return _named[type]


func _collect(folder: String, type: StringName, into: Dictionary) -> void:
    for file in ResourceLoader.list_directory(folder):
        if file.ends_with("/"):
            _collect(folder.path_join(file), type, into)
        elif file.ends_with(".tres"):
            var resource := load(folder.path_join(file))
            var script := resource.get_script() as Script if resource else null
            if script and script.get_global_name() == type:
                into[resource.get("id")] = resource
