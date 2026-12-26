# Proposal

## Why

Units render as static MultiMesh instances. `ModelBaker` drops skeletons and animations, so infantry cannot walk, fire or die visibly and mech legs and rotors stand still (#542, rotor part of #437).

## What Changes

- Unit models are authored as ordinary skinned or node-animated GLBs with clips named `idle`, `move`, `fire` and `die`.
- `PoseBaker` samples those clips into a small pose texture when the model is baked. The vertex shader poses each instance from it.
- `ArtData.animations` accepts four body roles (`IDLE`, `MOVE`, `FIRE`, `DIE`). Movement, weapon fire and death select the clip.
- Each instance has its own clip, start time and phase in the free `yzw` of the MultiMesh custom data.
- A fog ghost holds its pose. A visible death leaves a corpse for a few seconds.
- LODs of animated models are judged with their joints bent.
- Units without body clips keep the static path.

## Capabilities

### New Capabilities
- `unit-animation`: clip selection, playback, phase, fog and corpses for instanced units.

### Modified Capabilities
- `unit-multimesh-rendering`: custom data carries animation state; body clips are part of the bake; LODs hold for bent models.
- `entity-data`: body roles in `AnimClipData` and their validation.

## Impact

- Code: `ModelBaker`, `UnitMeshRenderer`, `TeamColor`, `ArtComponent`, `MovementController` (one signal), `MatchClock` (one getter), new `PoseBaker` and `UnitClipSet`, a global shader uniform `unit_anim_ticks`.
- `TeamColor.gdshader` moves into `TeamColor.gdshaderinc`, shared with the animated variant.
- No existing model has clips, so nothing in the game looks different yet.
- Out of scope: animated turret (socket) models, which is what remains of #437; matching step length to speed; new art.
