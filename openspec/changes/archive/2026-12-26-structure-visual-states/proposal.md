# Proposal

## Why

A structure's main body looks intact until it dies: `ArtComponent._on_health_changed` updates the animation clips and never touches the base model (#541). A structure also looks the same with and without power, and lights authored in a GLB are untested in this project (#433). Both live in the state handling of `ArtComponent`, so they are one change.

## What Changes

- `ArtData.damaged_model_path`: an optional second body, shown at or below half health and swapped back on repair, together with the damaged clips.
- Model lights (`KHR_lights_punctual`) and emissive surfaces go dark while the structure is powered down. A node named `LIGHT_ALWAYS_*` is exempt.
- Model light ranges are capped at 8 world units; shadows stay off, as the importer leaves them.
- A fog ghost keeps the damage and power look it had when it was last seen. The live state is applied on reveal.
- **Fix**: state changes during buildup no longer show ACTIVE clips on a structure that is not built yet.
- **Fix**: a blackout during buildup no longer pauses the BUILDUP clip. One-shots do not resume, so the structure stayed invisible.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `art-component`: damaged body, power gating of lights and emission, buildup rules.
- `power-grid`: BUILDUP is exempt from the blackout pause; lights and emission join the powered-down look.
- `fog-rendering`: structure ghosts keep the last seen damage and power look.
- `rendering-budget`: budget for model lights.
- `entity-data`: `ArtData.damaged_model_path`.

## Impact

- Code: `ArtComponent.gd`, `ArtData.gd`, `GhostDepot.gd`, new `ModelLights.gd`.
- Docs: `docs/model-lights.md` (authoring contract), `GLOSSARY.md`.
- No shipped art uses the new field, so shipped structures keep their body. Emissive surfaces of existing powered structures now go dark in a blackout.
- Out of scope: fire and smoke (#436), deploy animation (#438), units, new art.
