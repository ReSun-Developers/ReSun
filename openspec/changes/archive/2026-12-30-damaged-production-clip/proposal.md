# Production clips can have a damaged model (#738)

## Why

A `PRODUCTION` clip could have one model only. While a damaged service depot repairs a unit, the intact floor of its light clip lies over the hole in the floor, and the pit seems to close.

## What Changes

- A `PRODUCTION` clip can name a `damaged_model_path`. It swaps in the way the damaged model of a door does: it runs along unseen, and the intact one leads.
- `AnimClipData.DOOR_ROLES` is now `PAIRED_ROLES`, because production joins it.
- A damaged model that starts together with the intact one, also that of a door, no longer runs one frame ahead of it.
- Clips without a damaged model behave as before, with two exceptions in a factory: a clip that a blackout cut short starts from its beginning with the next unit, and one that ends behind the `BUILDUP` clip shows its last frame until the unit is out.

## Impact

- Code: `AnimClipData.gd`, `ArtComponent.gd`. `EntityModels` loads the new models ahead through `has_damaged_model()`.
- Out of scope: the models. No shipped art names a damaged model for this role yet.
