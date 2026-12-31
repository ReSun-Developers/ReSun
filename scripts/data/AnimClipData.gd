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
## A SELL clip shows the structure being taken apart, from complete to gone. A sale plays
## it forward in place of the reversed BUILDUP clip, and takes as long as it lasts. An
## undeploy never uses it. One GLB can hold both animations: `clip_name` tells them apart.
##
## SPECIAL is a moving part that is always there, such as the arm of a service depot.
## At rest it shows the first frame of its animation `clip_name`. The structure plays
## the animations of the GLB by name (ArtComponent.play_clip), so one entry is enough
## for all of them. Its damaged model needs the same animations and runs along like the
## one of a door, see below. CHARGE is hidden at rest.
##
## PRODUCTION shows a factory at work: while a unit leaves it, or while a service depot
## repairs. It is hidden otherwise. On a construction yard (`EntityData.factory` is
## "BuildingType") it is the crane: always there, at rest on its first frame, and it plays
## once when a finished building from the sidebar is placed.
## Its damaged model runs along like the one of a door, see below.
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
## DOOR and UNDER_DOOR are the door of a factory and what one sees behind it. The door
## plays forward to open and backward to close, and the clip under it with each unit. They
## stay where they are when the damaged model takes over or gives way: it moves along
## unseen, in the time of the intact one. Without a damaged model the intact one stays.
##
## Only one animation of the GLB is played at a time. In Blender, export the scene with
## "Split Animation by Object" off, or only one part will move.
##
## IDLE, MOVE, FIRE and DIE are body clips: animations inside a unit's own model,
## played on the GPU by UnitMeshRenderer. They use only `role`, `clip_name` and
## `speed_scale`; IDLE and MOVE loop, FIRE and DIE play once.

## TAKING_OFF is an optional body clip posed by height above the surface. Its
## first frame matches IDLE at rest and its last matches MOVE at cruise. It runs
## backwards during descent, including when a short flight turns around. Timing
## comes from the aircraft, so speed_scale has no effect.

## The .tres files store the numbers: append new roles at the end.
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
    SELL,
    TAKING_OFF,
}

## Time-driven slots of the four-entry pose_clips shader uniform.
const BODY_ROLES: Array[Role] = [Role.IDLE, Role.MOVE, Role.FIRE, Role.DIE]
## Roles that gameplay state alone sets: neither played by name nor stopped by a blackout.
const STATE_ROLES: Array[Role] = [Role.GATE, Role.PRE_PRODUCTION, Role.CHARGE, Role.FILL]
## Roles that an event starts and whose damaged model runs along unseen, so that a swap
## keeps the pose.
const PAIRED_ROLES: Array[Role] = [Role.DOOR, Role.UNDER_DOOR, Role.PRODUCTION, Role.SPECIAL]
## Roles that honour `buildup_shading`.
const SHADED_ROLES: Array[Role] = [Role.BUILDUP, Role.SELL]

@export_group("Identity")
## How this clip is driven by the animation engine.
@export var role: Role = Role.ACTIVE

@export_group("Model")
## GLB scene for this clip (one file per animation). Leave empty for body clips.
@export var model_path: String = ""
## Animation to play inside the GLB. Empty plays the player's first animation, or
## for a body clip the one named after its role ("idle", "move", "fire", "die").
@export var clip_name: String = ""
## Damaged-variant GLB shown in place of this clip at low health (ACTIVE, DOOR,
## UNDER_DOOR, PRODUCTION, SPECIAL, GATE, PRE_PRODUCTION, CHARGE and FILL only).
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

@export_group("Buildup")
## Hold an ACTIVE clip at its first pose while BUILDUP shows the same moving part.
@export var start_after_buildup: bool = false
## Assign a resource to fade from grainy grey to full colour. Only used for BUILDUP and,
## in reverse, for SELL.
@export var buildup_shading: BuildupShading = null


func is_body_clip() -> bool:
    return role in BODY_ROLES or role == Role.TAKING_OFF


## Name of a body clip's animation inside the unit's model.
func body_animation_name() -> StringName:
    if not clip_name.is_empty():
        return StringName(clip_name)
    return StringName((Role.find_key(role) as String).to_lower())


## Whether gameplay state alone sets what the clip shows.
func is_state_clip() -> bool:
    return role in STATE_ROLES


func has_damaged_model() -> bool:
    var can_have_one := role == Role.ACTIVE or role in PAIRED_ROLES or is_state_clip()
    return can_have_one and not damaged_model_path.is_empty()
