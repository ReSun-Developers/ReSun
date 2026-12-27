# Laser fence between two posts (#633)

## Why

The Laser Fence Post and the fence section exist as data, but the post cannot be built and nothing connects two posts. Several values also differ from the original.

## What Changes

- Two posts of one player in line and in range get a run of free sections between them, when a post is placed, when a map is loaded, and when a post changes its owner. The run goes with either post.
- The run is on while both posts are finished and have power. On, it blocks every ground unit, destroys those that stand in it, and stops low shells. Off, everybody walks and shoots through.
- A post on a run splits it, a gate removes it.
- The placement preview shows the runs and highlights their cells green.
- The part that is solid and deadly while on is a component of its own, `EnergyBarrierComponent`. The Firestorm Defense (#639) can use it.
- An animation clip can be hidden while its structure is offline (`AnimClipData.hidden_offline`), for the beams.
- The post is in the build menu, and the data of post and section are those of the original.

## Capabilities

### New Capabilities

- `energy-barrier`: a cell that is switched between solid and free.
- `laser-fence`: posts, runs and sections.

### Modified Capabilities

- `wall-connections`: a fence joins along its run only.
- `foundation-component`: an energy barrier registers its cell itself.
- `art-component`: clips that are hidden while offline.
- `deploy-undeploy`: a placed fence post unfolds first; a deploy ends when a structure appears on its site.
- `placement-grid-overlay`: green cells beside the footprint of the ghost.
- `transport-passengers`: nobody gets out into a structure.

## Impact

- Code: new `EnergyBarrierComponent`, `FencePostComponent`, `FenceRun`; small hooks in `EntityFactory`, `BuildingManager`, `PlacementGridOverlay`, `SpatialHash`, `FoundationComponent`, `ProjectileController`, `MovementController`, `ArtComponent`, `WallConnections`, `MapLoader`, `DeployComponent`, `TransportComponent`, `EntityBrowser`.
- Data: `nod_laser_fence_post.tres`, `nod_laser_fence.tres`.
- Out of scope: EMP and a button to switch a structure off (neither exists yet), the infantry death `InfDeath=5` (the game has one death for all causes), runs in the map editor, the Firestorm Defense.
