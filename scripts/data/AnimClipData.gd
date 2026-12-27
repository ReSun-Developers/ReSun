class_name AnimClipData extends Resource

## One animated visual attached to an entity: a GLB clip plus where and how it
## plays. Mirrors the art.ini ActiveAnim / DoorAnim / ProductionAnim family.
## Behavior is driven by `role`: ACTIVE entries loop and are power-gated and
## damaged-swapped; the other roles are one-shot lifecycle clips.
##
## A BUILDUP clip shows the structure unfolding, from packed to complete. It plays
## forward when the structure is placed or deployed, and backward before a sale or
## undeploy. A placed structure works from its first frame; for the others the
## length of the clip, divided by `speed_scale`, is the time the action takes.
## Structures without one (walls, pavement) just appear. DEPLOY is not used.
##
## SPECIAL is a moving part that is always there, such as the arm of a service depot.
## At rest it shows the first frame of its animation `clip_name`. The structure plays
## the animations of the GLB by name (ArtComponent.play_clip), so one entry is enough
## for all of them. PRODUCTION and CHARGE are hidden at rest.
##
## A GATE clip shows the barrier of a gate, from closed to open. It plays forward to
## open and backward to close, and its length is fitted to
## `EntityData.gate_travel_ticks`, so `speed_scale` has no effect. Power has none either.
##
## A PRE_PRODUCTION clip shows how a refinery takes the container off a harvester, from
## an idle clamp without a container to the container inside. At rest it shows its first
## frame. ContainerTransfer sets the pose while a harvester unloads.
##
## A CHARGE clip shows a weapon with `requires_charge` charging up. It is visible only
## then, and its length is fitted to `WeaponData.charge_ticks`.
##
## A FILL clip shows how full the storage of the owner is, from empty (first frame) to
## full (last frame). StorageLevelComponent sets the pose.
##
## Only one animation of the GLB is played at a time. In Blender, export the scene with
## "Split Animation by Object" off, or only one part will move.
##
## IDLE, MOVE, FIRE and DIE are body clips: animations inside a unit's own model,
## played on the GPU by UnitMeshRenderer. They use only `role`, `clip_name` and
## `speed_scale`; IDLE and MOVE loop, FIRE and DIE play once.

enum Role {
    ACTIVE,
    DOOR,
    UNDER_DOOR,
    PRODUCTION,
    PRE_PRODUCTION,
    BUILDUP,
    DEPLOY,
    SPECIAL,
    CHARGE,
    POWER_UP,
    GATE,
    IDLE,
    MOVE,
    FIRE,
    DIE,
    FILL,
}

const BODY_ROLES: Array[Role] = [Role.IDLE, Role.MOVE, Role.FIRE, Role.DIE]
## Roles that gameplay state alone sets: neither played by name nor stopped by a blackout.
const STATE_ROLES: Array[Role] = [Role.GATE, Role.PRE_PRODUCTION, Role.CHARGE, Role.FILL]

@export_group("Identity")
## How this clip is driven by the animation engine.
@export var role: Role = Role.ACTIVE

@export_group("Model")
## GLB scene for this clip (one file per animation). Leave empty for body clips.
@export var model_path: String = ""
## Animation to play inside the GLB. Empty plays the player's first animation, or
## for a body clip the one named after its role ("idle", "move", "fire", "die").
@export var clip_name: String = ""
## Damaged-variant GLB shown in place of this clip at low health (ACTIVE, GATE,
## PRE_PRODUCTION, CHARGE and FILL only).
@export var damaged_model_path: String = ""

@export_group("Playback")
## Playback rate multiplier on the clip's AnimationPlayer.
@export var speed_scale: float = 1.0
## Whether the clip loops (ACTIVE) or plays once (one-shots).
@export var loop: bool = true
## Local-space placement relative to the entity origin.
@export var offset: Vector3 = Vector3.ZERO
## Whether the owning structure must be online for this clip to run.
@export var requires_power: bool = true
## Hides an ACTIVE clip while the structure is offline or its energy barrier is off, such
## as the beams of a laser fence. Needs `requires_power`.
@export var hidden_offline: bool = false


func is_body_clip() -> bool:
    return role in BODY_ROLES


## Name of a body clip's animation inside the unit's model.
func body_animation_name() -> StringName:
    if not clip_name.is_empty():
        return StringName(clip_name)
    return StringName((Role.find_key(role) as String).to_lower())


## Whether gameplay state alone sets what the clip shows.
func is_state_clip() -> bool:
    return role in STATE_ROLES


func has_damaged_model() -> bool:
    return (role == Role.ACTIVE or is_state_clip()) and not damaged_model_path.is_empty()
