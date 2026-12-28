class_name ModLoader
extends RefCounted

## ModLoader — finds the mods and tweaks of a player. They come from anybody, so the folders
## are only searched for `.toml` files, which are read as text, and nothing is ever loaded.

const MOD_FILE: String = "mod.toml"
## The order the player wants, `order = ["one_mod", "another"]`, in the first folder.
const ORDER_FILE: String = "order.toml"

## Folders with one folder per mod, the first one wins. The tests have their own.
static var mod_folders: Array[String] = _default_mod_folders()
## Folder with the changes of the player, one `<game>.toml` per game.
static var tweak_folder: String = "user://tweaks"


## The changes of all mods for `game` in load order, then the tweaks, as RulesPatch wants them.
static func read_patches(game: String) -> Array[Dictionary]:
    var errors: Array[String] = []
    var files: Array[Dictionary] = []
    for mod in _sorted(_find_mods(game, errors), _wanted_order(errors), errors):
        _check_version(mod, errors)
        var folder := mod.folder.path_join("rules")
        for file in _names(DirAccess.get_files_at(folder) if _is_folder(folder) else []):
            if file.ends_with(".toml"):
                files.append({"source": folder.path_join(file), "mod": mod.id})
    var tweaks := tweak_folder.path_join(game + ".toml")
    if FileAccess.file_exists(tweaks):
        files.append({"source": tweaks})
    var patches: Array[Dictionary] = []
    for file in files:
        file["rules"] = TomlFile.read(file["source"], errors)
        file["can_add"] = true
        if not file["rules"].is_empty():
            patches.append(file)
    # The messages quote the files. A terminal would obey control characters in them.
    var control := RegEx.create_from_string("[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}]")
    for error in errors:
        push_warning("ModLoader: " + control.sub(error, "?", true))
    return patches


static func _default_mod_folders() -> Array[String]:
    var folders: Array[String] = ["user://mods"]
    # In the editor the executable is Redot itself.
    if OS.has_feature("template"):
        folders.append(OS.get_executable_path().get_base_dir().path_join("mods"))
    return folders


static func _is_folder(path: String) -> bool:
    return DirAccess.dir_exists_absolute(path)


## The same order on every system.
static func _names(names: PackedStringArray) -> PackedStringArray:
    names.sort()
    return names


## The mods for `game` by id.
static func _find_mods(game: String, errors: Array[String]) -> Dictionary[String, Mod]:
    var mods: Dictionary[String, Mod] = {}
    for parent in mod_folders:
        for name in _names(DirAccess.get_directories_at(parent) if _is_folder(parent) else []):
            var mod := _read_mod(parent.path_join(name), errors)
            if mod == null or not (mod.games.is_empty() or game in mod.games):
                continue
            if mods.has(mod.id):
                errors.append("%s: left out, %s is used" % [mod.folder, mods[mod.id].folder])
                continue
            mods[mod.id] = mod
    return mods


static func _read_mod(folder: String, errors: Array[String]) -> Mod:
    var path := folder.path_join(MOD_FILE)
    var known := errors.size()
    var values := TomlFile.read(path, errors)
    if errors.size() > known:
        return null
    var mod := Mod.new()
    mod.folder = folder
    var problems: Array[String] = []
    DataFields.apply(mod, values, problems)
    if mod.id != folder.get_file():
        problems.append('id: expected "%s", the name of the folder' % folder.get_file())
    for problem in problems:
        errors.append("%s: %s" % [path, problem])
    return mod if mod.id == folder.get_file() else null


## A mod for a newer version of the game is used all the same, but the player should know.
static func _check_version(mod: Mod, errors: Array[String]) -> void:
    if mod.game_version.is_empty():
        return
    # What a mod says can be any text, so it is quoted and cut.
    var quoted := func(text: String) -> String: return JSON.stringify(text).left(60)
    var name: String = quoted.call(mod.name if mod.name else mod.id)
    var version: String = ProjectSettings.get_setting("application/config/version")
    # At most nine digits, because the engine reports an error for a number of too many.
    var form := RegEx.create_from_string("^[0-9]{1,9}([.][0-9]{1,9}){0,7}\\z")
    if form.search(mod.game_version) == null:
        errors.append(
            (
                "mod %s: %s: game_version: expected a version like %s, got %s"
                % [mod.id, name, version, quoted.call(mod.game_version)]
            )
        )
    elif _is_newer(mod.game_version, version):
        errors.append(
            (
                "mod %s: %s is made for version %s of the game, and this is only %s"
                % [mod.id, name, mod.game_version, version]
            )
        )


## Compares the parts as numbers. A part that is missing is 0.
static func _is_newer(version: String, other: String) -> bool:
    var parts := version.split(".")
    var others := other.split(".")
    for i in maxi(parts.size(), others.size()):
        var part := parts[i].to_int() if i < parts.size() else 0
        var other_part := others[i].to_int() if i < others.size() else 0
        if part != other_part:
            return part > other_part
    return false


static func _wanted_order(errors: Array[String]) -> PackedStringArray:
    var path := mod_folders[0].path_join(ORDER_FILE)
    if not FileAccess.file_exists(path):
        return []
    var order: Variant = TomlFile.read(path, errors).get("order", [])
    if order is Array and order.all(func(id: Variant) -> bool: return id is String):
        return PackedStringArray(order)
    errors.append("%s: order: expected a list of texts" % path)
    return []


## The mods in load order: what a mod depends on first, then as the player wants, then by id.
## Those that cannot be used are left out with a message.
static func _sorted(
    mods: Dictionary[String, Mod], wanted: PackedStringArray, errors: Array[String]
) -> Array[Mod]:
    var waiting: Array[String] = []
    for id in wanted:
        if mods.has(id) and id not in waiting:
            waiting.append(id)
    for id in _names(PackedStringArray(mods.keys())):
        if id not in waiting:
            waiting.append(id)
    # First, so that a mod that cannot be used keeps out no other.
    _leave_out_incomplete(waiting, mods, errors)
    _leave_out_conflicts(waiting, mods, errors)
    _leave_out_incomplete(waiting, mods, errors)

    var sorted: Array[Mod] = []
    while not waiting.is_empty():
        var next := _next(waiting, mods, true)
        if next.is_empty():
            # `load_after` is a wish and gives way.
            next = _next(waiting, mods, false)
        waiting.erase(next)
        sorted.append(mods[next])
    return sorted


static func _leave_out_conflicts(
    ids: Array[String], mods: Dictionary[String, Mod], errors: Array[String]
) -> void:
    var used: Array[String] = []
    for id: String in ids.duplicate():
        for other in used:
            if other in mods[id].conflicts or id in mods[other].conflicts:
                errors.append("mod %s: left out, it does not work with mod %s" % [id, other])
                ids.erase(id)
                break
        if id in ids:
            used.append(id)


## Leaves out the mods that need one that is missing, or each other.
static func _leave_out_incomplete(
    ids: Array[String], mods: Dictionary[String, Mod], errors: Array[String]
) -> void:
    var count := -1
    # Again, because one that is left out can be what another needs.
    while count != ids.size():
        count = ids.size()
        for id: String in ids.duplicate():
            for needed in mods[id].dependencies:
                if needed not in ids:
                    errors.append("mod %s: left out, it needs the mod %s" % [id, needed])
                    ids.erase(id)
                    break
    var circle := ids.duplicate()
    var free := _next(circle, mods, false)
    while not free.is_empty():
        circle.erase(free)
        free = _next(circle, mods, false)
    if not circle.is_empty():
        errors.append("mods %s: left out, they need each other" % ", ".join(circle))
        for id in circle:
            ids.erase(id)


## The first of `waiting` that waits for nobody, or "".
static func _next(
    waiting: Array[String], mods: Dictionary[String, Mod], with_wishes: bool
) -> String:
    for id in waiting:
        var first := mods[id].dependencies.duplicate()
        if with_wishes:
            first.append_array(mods[id].load_after)
        if not Array(first).any(waiting.has):
            return id
    return ""
