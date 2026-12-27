class_name DepotArm extends RefCounted

## Plays the arm of a service depot: "extend" once, "work" in a loop, "retract" once.
## A change of mind waits for the running one-shot, so the arm never jumps. A clip the
## art does not have is skipped. Only visual: the repair does not wait for the arm.

enum Phase { REST, EXTEND, WORK, RETRACT }

const CLIPS: Dictionary[int, String] = {
    Phase.EXTEND: "extend",
    Phase.WORK: "work",
    Phase.RETRACT: "retract",
}

var phase: Phase = Phase.REST

var _art: ArtComponent = null
var _working: bool = false


func _init(art: ArtComponent) -> void:
    _art = art
    if _art:
        _art.clip_finished.connect(_on_clip_finished)


func set_working(working: bool) -> void:
    _working = working
    if (phase == Phase.REST and working) or (phase == Phase.WORK and not working):
        _advance()


func _on_clip_finished(role: AnimClipData.Role, clip_name: String) -> void:
    if role == AnimClipData.Role.SPECIAL and clip_name == CLIPS.get(phase, ""):
        _advance()


func _advance() -> void:
    match phase:
        Phase.REST, Phase.RETRACT:
            _enter(Phase.EXTEND if _working else Phase.REST)
        Phase.EXTEND, Phase.WORK:
            _enter(Phase.WORK if _working else Phase.RETRACT)


func _enter(next: Phase) -> void:
    phase = next
    if phase == Phase.REST:
        _art.rest_clip(AnimClipData.Role.SPECIAL)
        return
    var plays := _art.play_clip(AnimClipData.Role.SPECIAL, CLIPS[phase], phase == Phase.WORK)
    if not plays and phase != Phase.WORK:
        _advance()
