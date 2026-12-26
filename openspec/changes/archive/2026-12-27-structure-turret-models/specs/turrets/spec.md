## MODIFIED Requirements

### Requirement: Socket data model
`ArtData` SHALL expose `sockets: Array[SocketData]` (default empty). `SocketData` SHALL be a `Resource` with `id: String`, `pivot: Transform3D` (a 3D position and rest orientation local to the entity origin), `yaw_free: bool` (default `true`), `barrel_length: float` (default `0.0`), `placeholder_size: Vector3`, and `model_path: String` (default `""`), the turret model. Socket ids SHALL be unique within one `ArtData`. `ArtData.get_socket(id)` SHALL return the matching socket or `null`.

#### Scenario: 3D pivot preserved
- **WHEN** a `SocketData` is authored with a pivot that has a non-zero Y component
- **THEN** the loaded resource reports that exact 3D pivot

#### Scenario: Unknown socket id
- **WHEN** `get_socket("left")` is called on an `ArtData` with only a socket `id = "main"`
- **THEN** it returns `null`

#### Scenario: Empty socket list default
- **WHEN** an `ArtData` does not set `sockets`
- **THEN** `sockets` is empty and the entity is treated as having no turrets

### Requirement: Structure turret rendering
Entities that are not instanced (buildings, including the deployed Tick Tank) SHALL draw each socket as a node at the socket pivot, yawed by the socket yaw. The node SHALL show the socket's `model_path`, resolved for the active theater, or a box of `placeholder_size` when there is no model or it cannot be loaded, or nothing when that size is zero too. It SHALL be at the pivot from the moment it is created.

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
