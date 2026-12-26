# Design

## Context

`DeployComponent` swaps entities in a deferred call, and `BuildingManager.sell_building` frees the node in the same call. `ArtComponent` can already hide the body behind a clip for `BUILDUP`, but that clip is only a picture: the structure works from the first frame, and the end is the end of the `AnimationPlayer`.

Requirements that shaped the design:

- A building that is placed from the sidebar is usable at once. The clip is only a picture there.
- A deployed structure is usable when its clip ends, or after 0.5 s without a clip.
- The length must not depend on the frame rate or on loading, because multiplayer (#506, #507) needs the same result on every machine.
- Counts and refunds must happen once.

## What Tiberian Sun does

The TS source is not public. Three kinds of evidence were used. ModEnc documents TS itself. The Red Alert source, released by EA, is the engine TS grew from. OpenRA is a reimplementation.

| Question | Evidence | Here |
|---|---|---|
| What plays on a deploy | The structure's build-up (ModEnc, `DeploysInto`, TS) | `BUILDUP` clip, forward |
| What plays on an undeploy | The build-up in reverse, at full length (ModEnc, `UndeploysInto`, TS) | same clip, backward |
| What plays on a sale | The build-up in reverse. ModEnc says it is shorter than for an undeploy, but not by how much. RA cuts it for the construction yard only | same clip, backward, **full length (our choice)** |
| How long | `BuildupTime` minutes, whatever the frame count (ModEnc). TS value .06 | the length of the clip; 0.5 s for a deploy without one **(product decision)** |
| When a placed building works | RA: at the end of the build-up (`Grand_Opening`) | at once **(product decision)** |
| When a new structure works | Mixed. RA adds power drain and storage and recalculates the build options at the end (`Grand_Opening`), but adds power output and marks the type as owned at the start. OpenRA gates neither power nor prerequisites | tech, storage, power, radar and production for a deploy at the end **(our choice, as #438 asks)** |
| When a sale pays | RA `Mission_Deconstruction` and OpenRA `Sell`: at the end of the animation | at the end |
| When power and tech go | RA: when the structure leaves the map, after the animation | at the end |
| Can it be hit | OpenRA: the target types have no build condition. RA: an undeployed yard gives an MCV only if `Strength > 0` | yes; destroyed means no refund and no unit |
| Can it be sold or undeployed meanwhile | RA `Can_Demolish`, OpenRA `!build-incomplete`: no | no |
| Can it fire | not documented. RA: attacking is a separate mission, so a building in either state does not attack (read from the code) | no |
| Can it be cancelled | OpenRA: the undeploy is not interruptible | no; Stop still cancels the drive and the turn before it |
| Selection | not documented | it stays selected, and the unit takes the selection over |
| Health | RA, OpenRA: the ratio at the moment of the swap | the ratio at the end |

TS behaviour for power and tech during a deploy is not documented. One moment for everything is easier to explain than the split in RA. The construction yard itself has no power value in TS, so for it the choice is only about tech.

ModEnc describes a TS bug: a move order given before the sale completes yields both the vehicle and the infantry. Only one order can own a transition here, so this cannot happen.

## Decisions

### D1 — A component that only some structures carry

`StructureTransitionComponent` is attached when the art lists a `BUILDUP` clip. That is one look at the clip list, and walls and pavement stay free of it. A structure without a clip gets the component only when it is deployed, from `EntityFactory.spawn`. It is on the structure and not in `DeployComponent`, because any structure can be sold and a deploy target need not have an `undeploys_into`.

Because a deployed structure keeps the component, "has the component" does not mean "has a clip". `StructureTransitionComponent.fold_up(entity, on_closed)` hides that: it calls `on_closed` at once without a usable clip, and at the end of the clip otherwise. A sale and an undeploy both go through it.

Alternative: state in `BuildingManager`. Rejected, because the lifetime is the entity's: when the world goes away, the component goes with it.

### D2 — The length of the clip, read from the resource

The length is the animation's length divided by `speed_scale`, rounded to whole ticks. The clip is not stretched. `GlobalRules.buildup_time` has no reader, as before this change.

The danger of a clip length is that it is known only after the GLB is loaded, and that moment differs per machine. So the length does not come from the clip on display. `ArtComponent.clip_seconds` reads it from the resource, with a synchronous load if needed, before the transition starts, and keeps it per path and animation name. A headless machine gets the same number.

A clip that cannot play counts as no clip, for the timing and for the picture. Missing files still log the existing `ArtComponent` warning; a structure that lists no clip logs nothing.

The 0.5 s is `GlobalRules.clipless_deploy_time`, in seconds.

The component counts `MatchClock.tick` instead of using `MatchClock.schedule()`. `MatchClock.reset()` drops all deadlines, and a dropped deadline would leave a structure folding up for ever. Both have the same accuracy.

### D3 — The structure stays, and commits at the end

While it folds up, nothing about the structure changes in the registry, in `PrerequisiteSystem` or in `TriggerEngine`. The code that ran at the start of a sale or undeploy now runs at the end, unchanged. So each path still removes the structure once: a sale, an undeploy, or death, whichever comes first. The registry entry is the lock: the sale looks it up again at the end.

Opening is the reverse. The structure enters the registry at once, because the registry wires its death, but the tech count waits for `opened`. A structure destroyed before that is not subtracted.

`TriggerEngine` does not count deployed structures yet (#518). This change does not alter that.

### D4 — The opening starts before the entity enters the tree

`PowerGrid`, `RadarSystem` and `FactoryComponent` register on tree entry. `EntityFactory.spawn` therefore gets the key `opening`, and those three connect to `opened` instead of registering. Registering and taking it back would make the sidebar and the radar flicker.

### D5 — One clip for four actions

Placement, deploy, undeploy and sale all play the `BUILDUP` clip, as TS does. A separate `DEPLOY` clip would be a second file with the same animation. The role stays in the enum, unused.

The clip covers the body and all other clips, state changes do not show them early, and blackouts do not pause it (`ArtComponent._cover`). Door and one-shot clips are now hidden under it too; before, a door stayed visible during the buildup.

A placed building is usable at once, so it can be sold or undeployed while its buildup plays. The fold-up takes over: it starts from the complete pose and lasts the full length. Starting from the current pose would make the length depend on the render time, or leave an empty lot waiting for the refund. The end of the buildup normally shows the body again; the fold-up cancels that, or the body would flash up at the end of the sale.

A structure that unfolds after a deploy cannot be sold until it is usable.

### D6 — Late models

`ArtComponent` starts the clip at the elapsed share of the transition. If the model arrives after the end, it shows the body. Without a usable clip the body, the turrets and the other clips are visible all the time.

### D7 — Fog

A ghost keeps its body when its structure starts to fold up unseen. Hiding it would tell the player about an event in the fog. On reveal the clip shows, at its current position.

## Risks / Trade-offs

- A sale takes as long as the clip once art has one, and the credits come at the end. The artist who makes the clip therefore sets a gameplay time.
- A clip that is replaced by a longer one changes the timing. All machines in a match need the same files, as for every other resource.
- The first deploy or sale of a type reads its clip synchronously. The engine keeps a scene file only while something holds it, so this can be a second load after the one in `ArtComponent`. It happens once per clip and session, and took 7 to 12 ms in a windowed run for models of 0.2 to 1.4 MB.
- A factory that is folding up keeps its production queue until the end. A unit completed in that time waits, and is refunded with the queue when the factory goes.
- Vision works while a structure unfolds, so a deploying MCV does not go blind. The MCV had vision before.

## Verified in the engine

- Real frames, headless, with a 2 s clip: an undeploy, a deploy and a sale each took 60 ticks. Without a clip the deploy took 15 ticks and the sale completed at once.
- Rendered: a clip made in Blender 5.2.1 played on placement, unfolded on a deploy and folded up on a sale at the right share of the time. The first export showed only one part moving. Blender's *Split Animation by Object* writes one animation per object and the engine plays one. The clip must be exported as a scene with that option off.

## Sources

- ModEnc: [DeploysInto](https://modenc.renegadeprojects.com/DeploysInto), [UndeploysInto](https://modenc.renegadeprojects.com/UndeploysInto), [BuildupTime](https://modenc.renegadeprojects.com/BuildupTime), [Buildup](https://modenc.renegadeprojects.com/Buildup), [DeployTime](https://modenc.renegadeprojects.com/DeployTime)
- Red Alert source: [BUILDING.CPP](https://github.com/electronicarts/CnC_Remastered_Collection/blob/master/REDALERT/BUILDING.CPP): `Mission_Construction`, `Mission_Deconstruction`, `Grand_Opening`, `Can_Demolish`, `Sell_Back`
- OpenRA: [Transform.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Activities/Transform.cs), [Sell.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Activities/Sell.cs), [Sellable.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Traits/Sellable.cs), [WithMakeAnimation.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Traits/Render/WithMakeAnimation.cs), [TS defaults.yaml](https://github.com/OpenRA/OpenRA/blob/bleed/mods/ts/rules/defaults.yaml)
- `docs/research/deep/ts-gameplay.md`: TS-GP-010, 011, 014, 017
