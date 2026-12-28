## MODIFIED Requirements

### Requirement: Socket data model
`ArtData` SHALL expose `sockets: Array[SocketData]` (default empty). `SocketData` SHALL be a `Resource` with `id: String`, `pivot: Transform3D` (a 3D position and rest orientation local to the entity origin), `yaw_free: bool` (default `true`), `barrel_length: float` (default `0.0`), `muzzle_offset: Vector3` (default zero, world units from the pivot in the axes of the socket), `placeholder_size: Vector3`, and `model_path: String` (default `""`), the turret model. Socket ids SHALL be unique within one `ArtData`. `ArtData.get_socket(id)` SHALL return the matching socket or `null`.

#### Scenario: 3D pivot preserved
- **WHEN** a `SocketData` is authored with a pivot that has a non-zero Y component
- **THEN** the loaded resource reports that exact 3D pivot

#### Scenario: Unknown socket id
- **WHEN** `get_socket("left")` is called on an `ArtData` with only a socket `id = "main"`
- **THEN** it returns `null`

#### Scenario: Empty socket list default
- **WHEN** an `ArtData` does not set `sockets`
- **THEN** `sockets` is empty and the entity is treated as having no turrets

### Requirement: Socket muzzle spawn
The muzzle of a weapon on a socket SHALL be the socket's world transform with its yaw, moved by `muzzle_offset` and then by `barrel_length` along the socket's forward axis. The offset SHALL turn with the socket. A weapon that is not on a socket SHALL use the body's muzzle (see the `combat-firing` capability), not any socket.

#### Scenario: Turret muzzle is offset and yawed
- **WHEN** a projectile fires from a socket whose pivot is right of center and whose yaw points at the target
- **THEN** the projectile's initial position is offset to the socket and rotated with its yaw

#### Scenario: Barrel beside the pivot
- **WHEN** a socket at `(0, 3, 0.5)` with `muzzle_offset = (0.4, 0.2, 0)` and `barrel_length = 1.5` has turned a quarter turn to the left
- **THEN** its muzzle is at `(-1.5, 3.2, 0.1)` from the entity's origin

#### Scenario: Body mount spawns near center
- **WHEN** a body-mounted weapon fires
- **THEN** the projectile spawns from the entity transform, not from any socket
