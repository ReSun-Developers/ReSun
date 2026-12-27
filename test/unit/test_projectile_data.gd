extends Node

# ProjectileData tests — schema defaults, .tres load/validation,
# and weapon → projectile reference resolvability.

const PROJECTILE_DIR := "res://games/ts/projectiles/"
const WEAPON_DIR := "res://games/ts/weapons/"


func _load_dir(dir_path: String) -> Array[Resource]:
    var out: Array[Resource] = []
    var dir := DirAccess.open(dir_path)
    if not dir:
        return out
    dir.list_dir_begin()
    var file_name := dir.get_next()
    while file_name != "":
        if file_name.ends_with(".tres"):
            var res := load(dir_path + file_name)
            if res:
                out.append(res)
        file_name = dir.get_next()
    dir.list_dir_end()
    return out


func test_new_fields_default_to_noop():
    var p := ProjectileData.new()
    TestHelper.assert_true(not p.rotates_to_face, "rotates_to_face defaults to false")
    TestHelper.assert_true(not p.is_ranged, "is_ranged defaults to false")
    TestHelper.assert_eq(p.tint_color, Color(1, 1, 1, 1), "tint_color defaults to opaque white")


func test_empty_id_fails_validation():
    var p := ProjectileData.new()
    TestHelper.assert_true(not p.validate().is_empty(), "empty id reports a validation error")


func test_all_projectiles_load_and_validate():
    var projectiles := _load_dir(PROJECTILE_DIR)
    TestHelper.assert_true(not projectiles.is_empty(), "projectile .tres files found")
    var bad: PackedStringArray = []
    for res in projectiles:
        if not (res is ProjectileData):
            bad.append("%s is not ProjectileData" % res.resource_path)
            continue
        if not res.validate().is_empty():
            bad.append("%s failed validate()" % res.resource_path)
    TestHelper.assert_true(bad.is_empty(), "invalid projectiles: %s" % ", ".join(bad))


func test_weapon_projectile_references_resolve():
    var ids := {}
    for res in _load_dir(PROJECTILE_DIR):
        if res is ProjectileData and not res.id.is_empty():
            ids[res.id] = true
    var checked := 0
    var dangling: PackedStringArray = []
    for res in _load_dir(WEAPON_DIR):
        if not (res is WeaponData) or res.projectile.is_empty():
            continue
        checked += 1
        if not ids.has(res.projectile):
            dangling.append("%s -> '%s'" % [res.id, res.projectile])
    TestHelper.assert_true(checked > 0, "weapons with a projectile found")
    TestHelper.assert_true(
        dangling.is_empty(), "dangling projectile references: %s" % ", ".join(dangling)
    )
