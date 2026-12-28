# A damaged factory shows a damaged door (#665)

## Why

A damaged war factory keeps its intact door. In the original, the Nod war factory (`DamagedDoor=yes`) has a second set of door frames for half health and below, and the frame number still comes from the door alone. The GDI and the mobile war factory have no such door. The picture under the door (`UnderDoorAnim`) has a damaged version in every war factory, without a flag.

## What Changes

- A `DOOR` and an `UNDER_DOOR` clip can name a `damaged_model_path`.
- The damaged model runs along unseen, as the one of a gate does. The intact one leads, so a swap changes neither the position nor the cut of a unit on its way out.
- Without a damaged model the intact one stays, as before.

## Impact

- Code: `AnimClipData.gd`, `ArtComponent.gd`. `EntityModels` loads the new models ahead through `has_damaged_model()`.
- Out of scope: the models. No shipped art has a door yet. Gates have their own role and could do this before.
