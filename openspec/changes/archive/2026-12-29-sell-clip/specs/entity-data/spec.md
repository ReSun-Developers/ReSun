## MODIFIED Requirements

### Requirement: ArtData animation clip schema

`ArtData` SHALL expose `animations: Array[AnimClipData]` (default empty), replacing `active_anims`. Each `AnimClipData` SHALL be a `Resource` with a `role: Role` enum (default `ACTIVE`), `model_path: String` (default `""`), `clip_name: String` (default `""`, meaning the player's first animation), `damaged_model_path: String` (default `""`), `speed_scale: float` (default `1.0`), `loop: bool` (default `true`), `offset: Vector3` (default `Vector3.ZERO`), and `requires_power: bool` (default `true`). The `Role` enum SHALL include at least `ACTIVE`, `DOOR`, `UNDER_DOOR`, `PRODUCTION`, `PRE_PRODUCTION`, `BUILDUP`, `DEPLOY`, `SPECIAL`, `CHARGE`, `POWER_UP`, `GATE`, `FILL`, and `SELL`, and the body roles `IDLE`, `MOVE`, `FIRE`, and `DIE`. A new role SHALL be appended at the end, because art files store the number. A body clip is an animation inside the unit's own model: its `model_path` SHALL be empty, and an empty `clip_name` SHALL mean the role's name in lower case. `ArtData.validate()` SHALL report an animation entry whose `model_path` is empty unless it is a body clip, and a body clip that sets `model_path` or has a `speed_scale` that is not positive.

#### Scenario: Defaults on a new entry
- **WHEN** an `AnimClipData` is created with no fields set
- **THEN** `role` is `ACTIVE`, `model_path` is empty, `speed_scale` is `1.0`, `loop` is true, `offset` is `Vector3.ZERO`, and `requires_power` is true

#### Scenario: Multiple clips on one building
- **WHEN** an `ArtData` sets `animations` to a rotating-antenna `ACTIVE` entry and a `DOOR` entry
- **THEN** both entries are retained in order and expose their own `model_path` and `offset`

#### Scenario: Validation flags empty model path
- **WHEN** `ArtData.validate()` runs with an `ACTIVE` animation entry whose `model_path` is empty
- **THEN** the returned errors include an entry identifying the missing animation model path

#### Scenario: Body clip validation
- **WHEN** `ArtData.validate()` runs with a `MOVE` entry without `model_path`, and with one that sets it
- **THEN** the first is valid and the second is reported
