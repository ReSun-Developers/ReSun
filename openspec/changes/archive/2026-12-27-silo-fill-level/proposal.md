# Silos show how full they are (#439)

## Why

The new silos have glass walls and a model of the Tiberium behind them, which can rise and fall. Nothing in the code sets it. The silos do not even add to the storage of their owner.

## What Changes

- A clip role `FILL`. Its pose is the fill level of the owner's storage. All silos of a player show the same level.
- Both silos get the capacity of the original: 60 bales of 25 credits, 1500.
- `ArtData.silo_damage`, which had no effect, is removed. The clip says the same.

## Impact

- Code: `StorageLevelComponent.gd` (new), `EconomyManager.gd`, `SelectComponent.gd`, `ArtComponent.gd`, `AnimClipData.gd`, `ArtData.gd`, `EntityFactory.gd`.
- Data: both silos.
- Out of scope: the models, and the limit of what can be stored (deposits above the capacity are still accepted).
