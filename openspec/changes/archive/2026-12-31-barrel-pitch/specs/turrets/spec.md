# turrets Specification

## MODIFIED Requirements

### Requirement: Socket data model
`ArtData` SHALL expose `sockets: Array[SocketData]` (default empty). `SocketData` SHALL be a `Resource` with `id: String`, `pivot: Transform3D` (a 3D position and rest orientation local to the entity origin), `yaw_free: bool` (default `true`), `barrel_length: float` (default `0.0`), `muzzle_offset: Vector3` (default zero, world units from the pivot in the axes of the socket), `placeholder_size: Vector3`, the fields of a barrel that tilts (`pitch_free: bool`, default `false`, `pitch_pivot: Vector3`, and `min_pitch`, `max_pitch` and `rest_pitch` in degrees), and `model_path: String` (default `""`), the turret model. Socket ids SHALL be unique within one `ArtData`. `ArtData.get_socket(id)` SHALL return the matching socket or `null`.

#### Scenario: 3D pivot preserved
- **WHEN** a `SocketData` is authored with a pivot that has a non-zero Y component
- **THEN** the loaded resource reports that exact 3D pivot

#### Scenario: Unknown socket id
- **WHEN** `get_socket("left")` is called on an `ArtData` with only a socket `id = "main"`
- **THEN** it returns `null`

#### Scenario: Empty socket list default
- **WHEN** an `ArtData` does not set `sockets`
- **THEN** `sockets` is empty and the entity is treated as having no turrets

### Requirement: Firing gate per weapon mount
`CombatComponent` SHALL evaluate each mount group with its own cooldown and range. When a group is ready and in range: a group whose sockets are `yaw_free` SHALL gate fire on turret alignment via `TurretComponent.slew` and MAY fire while the body is moving; a group that is body-mounted, or whose socket has `yaw_free = false`, SHALL retain the whole-body facing gate via `face_toward`. A group with a socket that has `pitch_free` SHALL also wait for the barrel (see Barrel pitch). A target within `CellUtil.CELL_SIZE` SHALL fire regardless of alignment.

#### Scenario: Rotatable turret fires while body moves
- **WHEN** a tank with a `yaw_free` mount drives forward and its target is in range but off the body heading
- **THEN** the turret yaws to the target and the weapon fires without the body stopping

#### Scenario: Fixed socket forces body facing
- **WHEN** a `yaw_free = false` socket's weapon has an in-range target off the body heading
- **THEN** the weapon holds fire until the body faces the target

#### Scenario: Close target ignores alignment
- **WHEN** the target is within `CellUtil.CELL_SIZE` on the XZ plane
- **THEN** the group fires subject to cooldown without requiring body or turret alignment

### Requirement: Socket muzzle spawn
The muzzle of a weapon on a socket SHALL be the socket's world transform with its yaw, moved by `muzzle_offset` and then by `barrel_length` along the socket's forward axis. The offset SHALL turn with the socket. On a socket with `pitch_free` the muzzle SHALL also turn about the joint by the pitch, and point along the tilted barrel. A weapon that is not on a socket SHALL use the body's muzzle (see the `combat-firing` capability), not any socket.

#### Scenario: Turret muzzle is offset and yawed
- **WHEN** a projectile fires from a socket whose pivot is right of center and whose yaw points at the target
- **THEN** the projectile's initial position is offset to the socket and rotated with its yaw

#### Scenario: Barrel beside the pivot
- **WHEN** a socket at `(0, 3, 0.5)` with `muzzle_offset = (0.4, 0.2, 0)` and `barrel_length = 1.5` has turned a quarter turn to the left
- **THEN** its muzzle is at `(-1.5, 3.2, 0.1)` from the entity's origin

#### Scenario: Body mount spawns near center
- **WHEN** a body-mounted weapon fires
- **THEN** the projectile spawns from the entity transform, not from any socket

#### Scenario: Joint below the socket
- **WHEN** a socket at `(0, 1.24, 0)` with `pitch_pivot = (0, -0.31, 0)` and `barrel_length = 1.42` has a pitch of 50 degrees
- **THEN** its muzzle is at `(0, 2.217, -0.675)` from the entity's origin

### Requirement: Instanced turret rendering
For `INFANTRY`, `VEHICLE`, and `AIRCRAFT` entities, `UnitMeshRenderer` SHALL render each socket as its own instance whose transform is the entity transform composed with the socket pivot and the current socket yaw. A socket with `pitch_free` SHALL be up to two instances: the part that tilts, which also has the pitch, and the rest. Both SHALL be baked ahead of time like other models. A fixed socket SHALL use its rest orientation. Until a real turret model exists, a generated placeholder box mesh SHALL be rendered for the socket.

#### Scenario: Turret instance follows the unit
- **WHEN** a registered unit moves or rotates
- **THEN** its socket instances follow `entity.global_transform` and keep their own yaw

#### Scenario: Fixed socket holds rest orientation
- **WHEN** a unit with a `yaw_free = false` socket is rendered
- **THEN** that socket instance uses the pivot rest orientation with no yaw

#### Scenario: Barrel of a unit
- **WHEN** a unit's turret with a marked barrel aims up
- **THEN** the instance of the barrel tilts about the joint, and the instance of the base only turns

### Requirement: Structure turret rendering
Entities that are not instanced (buildings, including the deployed Tick Tank) SHALL draw each socket as a node at the socket pivot, yawed by the socket yaw. The node SHALL show the socket's `model_path`, resolved for the active theater, or a box of `placeholder_size` when there is no model or it cannot be loaded, or nothing when that size is zero too. It SHALL be at the pivot from the moment it is created. On a socket with `pitch_free` the part that tilts SHALL follow the pitch.

The turret SHALL belong to the body on display: it SHALL appear and disappear with it, move to the damaged body and back, and take its owner colour, power state and fog ghost from the same code. Changing one structure SHALL NOT change another that uses the same model. Without a body there SHALL be no turret.

A turret at rest without a target SHALL take no work per physics tick.

The deployed Tick Tank SHALL declare a `yaw_free` socket whose weapon can track a target while the deployed structure is stationary.

#### Scenario: Deployed structure turret tracks
- **WHEN** the deployed Tick Tank has an in-range target off its facing
- **THEN** its turret yaws toward the target and fires

#### Scenario: Placement preview
- **WHEN** a structure with a socket is spawned as a detached preview that does not process
- **THEN** its turret is drawn at the socket pivot

#### Scenario: Model without a placeholder size
- **WHEN** a structure's socket has a `model_path` and a zero `placeholder_size`
- **THEN** the model is drawn at the socket and follows its yaw

#### Scenario: Model that cannot be loaded
- **WHEN** the `model_path` of a socket with a `placeholder_size` does not exist
- **THEN** a box of that size is drawn in the owner's colour

#### Scenario: Two structures of one type
- **WHEN** two players own a structure with the same turret model and one of the structures loses power
- **THEN** each turret has its owner's colour, and only the turret without power goes dark

#### Scenario: Damaged body
- **WHEN** a structure whose turret is turned drops to 50% health
- **THEN** the turret stands on the damaged body with the same yaw

#### Scenario: Clip in place of the structure
- **WHEN** a `BUILDUP` clip plays for a placement, a deploy, an undeploy or a sale
- **THEN** the turret is hidden, and after a placement or deploy it appears together with the body at its current yaw

#### Scenario: Idle turret
- **WHEN** a structure's turret has returned to rest and combat does not aim it
- **THEN** its `TurretComponent` does not process until combat aims it again

#### Scenario: Barrel on a damaged body
- **WHEN** a structure whose barrel is tilted is damaged, repaired, or covered by a clip for a while
- **THEN** the barrel has the pitch that combat aims it with whenever it is on display

### Requirement: Turret schema validation
Validation SHALL reject an `ArtData` with duplicate socket ids, or with a `pitch_free` socket whose limits are out of order or beyond 90 degrees or do not include `rest_pitch`, and an `EntityData` whose mount group references an unknown socket id or an out-of-range weapon index. Errors SHALL name the offending entity/art id.

#### Scenario: Duplicate socket id
- **WHEN** an `ArtData` declares two sockets with `id = "main"`
- **THEN** validation returns an error naming the art id

#### Scenario: Unknown socket in a group
- **WHEN** an `EntityData` mount group references a socket id absent from its `ArtData`
- **THEN** validation returns an error naming the entity id

#### Scenario: Out-of-range weapon index
- **WHEN** a mount group references a `weapon_index` outside `weapons`
- **THEN** validation returns an error naming the entity id

## ADDED Requirements

### Requirement: Barrel pitch
A socket with `pitch_free` SHALL have a pitch besides its yaw, starting at `rest_pitch`. 0 is level and up is positive. The barrel SHALL tilt about the axis that runs from side to side through `pitch_pivot`, the joint, which is given relative to the socket's pivot in its axes. The yaw SHALL come first and the pitch then.

While the entity has a live combat target, the pitch SHALL move at `rotation_speed` toward the one at which the line of the barrel goes through the point where a beam at that target ends, within `min_pitch` and `max_pitch`. This SHALL allow for the pose of the body and for a line that does not go through the joint. The pitch SHALL NOT overshoot, jump, or tremble at a target that stands still. Without a combat target it SHALL go back to `rest_pitch`, also while the unit drives. Without power it SHALL hold.

A weapon SHALL wait until the barrel is within the angle threshold of its aim. A target outside the limits SHALL count as aimed once the barrel is at the limit, so the limits never keep a weapon from firing. This SHALL hold for sockets that do not yaw as well.

A socket without `pitch_free` SHALL behave and be drawn as if there were no pitch.

#### Scenario: Aircraft above a turret
- **WHEN** a turret has a target in the air, within its limits
- **THEN** the barrel tilts up at `rotation_speed`, the shot waits for it and leaves the tip, and the line of the barrel goes through the middle of the target

#### Scenario: Turret on a slope
- **WHEN** the body of the turret leans
- **THEN** the line of the barrel still goes through the target

#### Scenario: Target outside the limits
- **WHEN** the target is steeper than `max_pitch` or lower than `min_pitch`
- **THEN** the barrel stops at the limit and the weapon fires

#### Scenario: Target gone
- **WHEN** a structure's turret has no target any more
- **THEN** the barrel goes back to `rest_pitch`, and the `TurretComponent` does not process after that

### Requirement: Marked barrel
The part of a turret model that tilts SHALL be every object whose name starts with `barrel__`, with all that is below it. When no object is marked, or a placeholder box is drawn, the whole turret SHALL tilt. Without `pitch_free` a mark SHALL have no effect. In the game's art the origin of a marked object SHALL be the joint of its socket.

#### Scenario: Marked object
- **WHEN** a turret has a base and an object `barrel__pitch` with a coil as its child
- **THEN** the object and the coil tilt, and the base only turns

#### Scenario: Joint of model and art data differ
- **WHEN** an art file of the game gives a `pitch_pivot` that is not the origin of a marked object of its model
- **THEN** a test fails and names the entity and the socket
