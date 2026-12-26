# Proposal

## Why

`ArtData.is_remappable` and `PlayerData.color` exist, but no model shows them: two players' units of one type look identical. New models are about to be authored and need a fixed team-colour contract first (#539).

## What Changes

- Define the team mask: alpha of the base colour texture, stored as `1 - 0.5 * mask`. Document it with the other rules for asset authors in `docs/model-authoring-contract.md`.
- Add `TeamColor.gdshader`, an opaque PBR shader (base colour, normal, ORM, emission) with an owner tint, and `TeamColor.gd`, which converts an imported material to it once per model.
- `UnitMeshRenderer` buckets carry per-instance custom data. `x` is the owner colour; `yzw` stay free for unit animation (#542).
- Structures, placeholders, clips and node-tree fallbacks take the same value through an instance shader uniform.
- `ArtComponent.refresh_team_color()` is the one refresh path. `StatsComponent.player_id_changed`, `PlayerManager.players_changed` and a ghost release trigger it.

## Capabilities

### New Capabilities
- `team-colour`: mask format, material conversion, owner colour on every entity visual, refresh.

### Modified Capabilities
- `unit-multimesh-rendering`: per-instance custom data that follows its unit.

## Impact

- Code: `UnitMeshRenderer`, `ArtComponent`, `StatsComponent`, `GhostDepot`, one line in `ModelBaker`.
- Current test models have no mask and render as before. Placeholder boxes of owned remappable entities change from grey to the owner's colour.
- Out of scope: capture gameplay, a lobby colour picker, new art.
