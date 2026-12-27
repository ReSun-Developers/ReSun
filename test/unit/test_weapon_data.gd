extends Node

# WeaponData FX field tests — muzzle_fx default and assignment.


func test_muzzle_fx_default_and_assignment():
    var weapon := WeaponData.new()
    TestHelper.assert_eq(weapon.muzzle_fx, null, "muzzle_fx defaults to null")
    var effect := FxData.new()
    effect.id = "MuzzleSmall"
    effect.kind = FxData.Kind.SPRITE
    effect.sprite_frames = SpriteFrames.new()
    weapon.muzzle_fx = effect
    TestHelper.assert_eq(weapon.muzzle_fx, effect, "muzzle_fx accepts an assigned FxData")


func _valid_weapon() -> WeaponData:
    var weapon := WeaponData.new()
    weapon.id = "TEST"
    weapon.damage = 10
    weapon.attack_range = 4.0
    return weapon


func test_negative_damage_is_a_repair_weapon():
    var weapon := _valid_weapon()
    TestHelper.assert_eq(weapon.validate().size(), 0, "an ordinary weapon is valid")
    TestHelper.assert_true(not weapon.is_repair(), "and does not repair")
    weapon.damage = -50
    TestHelper.assert_eq(weapon.validate().size(), 0, "a repair weapon is valid")
    TestHelper.assert_true(weapon.is_repair(), "and repairs")
    weapon.damage = 0
    TestHelper.assert_true(not weapon.is_repair(), "no damage is no repair")


func test_negative_value_in_another_field_is_reported():
    for field: String in [
        "attack_range",
        "minimum_range",
        "rate_of_fire",
        "speed",
        "burst",
        "splash_radius",
        "ambient_damage",
    ]:
        for damage: int in [10, -50]:
            var weapon := _valid_weapon()
            weapon.damage = damage
            TestHelper.assert_eq(weapon.validate().size(), 0, "%s: valid before" % field)
            weapon.set(field, -1)
            var errors := weapon.validate()
            TestHelper.assert_eq(errors.size(), 1, "%s = -1, damage %d" % [field, damage])


func test_shipped_weapons_are_valid():
    var checked := 0
    for file in DirAccess.get_files_at("res://games/ts/weapons"):
        if not file.ends_with(".tres"):
            continue
        var weapon := load("res://games/ts/weapons/" + file) as WeaponData
        TestHelper.assert_true(weapon != null, "%s loads" % file)
        if weapon:
            checked += 1
            TestHelper.assert_eq(weapon.validate(), PackedStringArray(), file)
    TestHelper.assert_true(checked > 10, "weapons were checked: %d" % checked)
