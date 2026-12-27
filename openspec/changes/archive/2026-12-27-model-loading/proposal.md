# Model loading: failures and models beyond the body (#575, #568)

## Why

When a threaded load failed, `BatchLoader` wrote a warning and told nobody. Whoever waited for the model waited forever, so the entity existed but stayed invisible. A second request did not help either: the engine keeps a failed threaded request until somebody fetches it, and answers every later request for the path with that failure.

Three places decided which models to load ahead of time, and all of them listed only bodies. Damaged bodies, clips and turrets were loaded in the frame that needed them. The sidebar also looked only at the open tab.

## What Changes

- `BatchLoader` reports a failure with `model_failed` and fetches failed requests, so a path can be requested again.
- An entity whose model fails tries a direct load, then shows its placeholder. One error names the path.
- `EntityModels` lists every model an entity can show. `Sidebar` (all tabs), `MapLoader`, `MapEditor` and `ArtComponent` use it.
- `ArtComponent` has no threaded requests of its own anymore. It gives its missing models to `BatchLoader`, in front of the queue, and builds the entity when they are done.

## Impact

- Code: `BatchLoader.gd`, `ArtComponent.gd`, `EntityModels.gd` (new), `Sidebar.gd`, `MapLoader.gd`, `MapEditor.gd`.
- An entity with missing models appears with all its parts at once. Before, its body blocked the frame until the parts were loaded.
- Still blocking: the length of a `BUILDUP` clip that nobody loaded ahead of time. The simulation needs it at once, and it must be the same on every machine.
- Out of scope: the first draw of a material compiles its pipeline; the model of a free unit.
