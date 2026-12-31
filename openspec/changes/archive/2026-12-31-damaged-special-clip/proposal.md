# Special clips can have a damaged model (#747)

## Why

A `SPECIAL` clip could have one model only. The hood, drum and arm of the GDI service depot are such a clip, so the intact hood stands on the broken deck of a damaged depot.

## What Changes

- A `SPECIAL` clip can name a `damaged_model_path`. It swaps in the way the damaged model of a door or a `PRODUCTION` clip does: it runs along unseen, and the intact one leads.
- The damaged model stays in step when one animation follows another at once. It would have run one frame ahead from there on.
- A damaged model without the animation that is played holds its pose, instead of going on with the one before.
- A clip that is played without power waits on its first frame. Until now it kept the pose from before, for the light of a depot the bind pose. This also holds for clips without a damaged model, which are the same as before in everything else.

## Impact

- Code: `AnimClipData.gd`, `ArtComponent.gd`. `EntityModels` loads the new models ahead through `has_damaged_model()`.
- Out of scope: the models. No shipped art names a damaged model for this role yet.
