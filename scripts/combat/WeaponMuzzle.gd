class_name WeaponMuzzle extends RefCounted

## Where the shot of a weapon starts. Projectiles, muzzle effects and beams all ask here,
## so they cannot drift apart.


## World transform of the muzzle, with -Z along the barrel. A weapon on a socket follows
## its turret and the tilt of its barrel; any other weapon follows the body of `entity`,
## which has one muzzle for the first weapon and one for all others. `mirrored` is the
## other barrel of a pair.
static func resolve(
    entity: Node3D,
    art: ArtData,
    weapon_index: int,
    turret: TurretComponent = null,
    socket_id: String = "",
    mirrored: bool = false
) -> Transform3D:
    var muzzle := entity.global_transform
    var offset := Vector3.ZERO
    var barrel := 0.0
    var socket := turret.get_socket(socket_id) if turret else null
    if socket:
        muzzle = turret.get_barrel_world_transform(socket_id)
        offset = socket.muzzle_offset
        barrel = socket.barrel_length
    elif art:
        var first := weapon_index == 0
        offset = art.primary_fire_offset if first else art.secondary_fire_offset
        barrel = art.primary_barrel_length if first else art.secondary_barrel_length
    if mirrored:
        offset.x = -offset.x
    muzzle.origin = muzzle * (offset + Vector3.FORWARD * barrel)
    return muzzle
