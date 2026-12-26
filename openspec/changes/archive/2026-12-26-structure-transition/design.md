# Design

## Context

`DeployComponent` swaps entities in a deferred call, and `BuildingManager.sell_building` frees the node in the same call. `ArtComponent` can already hide the body behind a clip for `BUILDUP`, but that clip is only a picture: the structure works from the first frame, and the end is the end of the `AnimationPlayer`.

Requirements that shaped the design: nothing changes without a clip; the length must not depend on the frame rate or on loading, because multiplayer (#506, #507) needs the same result on every machine; and counts and refunds must happen once.

## What Tiberian Sun does

The TS source is not public. Three kinds of evidence were used. ModEnc documents TS itself. The Red Alert source, released by EA, is the engine TS grew from. OpenRA is a reimplementation.

| Question | Evidence | Here |
|---|---|---|
| What plays on a deploy | The structure's build-up (ModEnc, `DeploysInto`, TS) | `DEPLOY` clip, forward |
| What plays on an undeploy | The build-up in reverse, at full length (ModEnc, `UndeploysInto`, TS) | same clip, backward |
| What plays on a sale | The build-up in reverse. ModEnc says it is shorter than for an undeploy, but not by how much. RA cuts it for the construction yard only | same clip, backward, **full length (our choice)** |
| How long | `BuildupTime` minutes, whatever the frame count (ModEnc). TS value .06 | `GlobalRules.buildup_time`, 108 ticks |
| When a new structure works | Mixed. RA adds power drain and storage and recalculates the build options at the end (`Grand_Opening`), but adds power output and marks the type as owned at the start. OpenRA gates neither power nor prerequisites | tech, storage, power, radar and production at the end **(our choice, as #438 asks)** |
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

### D1 — A component that exists only with a clip

`StructureTransitionComponent` is attached when the art lists a `DEPLOY` clip. Every check is "does this entity have the component", so a structure without the clip takes the old code path. It is on the structure and not in `DeployComponent`, because any structure can be sold and a deploy target need not have an `undeploys_into`.

Alternative: state in `BuildingManager`. Rejected, because the lifetime is the entity's: when the world goes away, the component goes with it.

### D2 — Logic ticks from the rules, not the clip

The length is `buildup_time` × 60 × 30, rounded. `buildup_time` was in `GlobalRules` with the TS value but had no reader. The clip is stretched to fit, as in TS, so `speed_scale` has no effect on it. Clip length was rejected as a source: it is known only after the GLB is loaded, and that moment differs per machine.

The component counts `MatchClock.tick` instead of using `MatchClock.schedule()`. `MatchClock.reset()` drops all deadlines, and a dropped deadline would leave a structure folding up for ever. Both have the same accuracy.

### D3 — The structure stays, and commits at the end

While it folds up, nothing about the structure changes in the registry, in `PrerequisiteSystem` or in `TriggerEngine`. The code that ran at the start of a sale or undeploy now runs at the end, unchanged. So each path still removes the structure once: a sale, an undeploy, or death, whichever comes first. The registry entry is the lock: the sale looks it up again at the end.

Opening is the reverse. The structure enters the registry at once, because the registry wires its death, but the tech count waits for `opened`. A structure destroyed before that is not subtracted.

`TriggerEngine` does not count deployed structures yet (#518). This change does not alter that.

### D4 — The opening starts before the entity enters the tree

`PowerGrid`, `RadarSystem` and `FactoryComponent` register on tree entry. `EntityFactory.spawn` therefore gets the key `opening`, and those three connect to `opened` instead of registering. Registering and taking it back would make the sidebar and the radar flicker.

### D5 — What BUILDUP and DEPLOY share

Shared: one clip covers the body and all other clips, state changes do not show them early, and blackouts do not pause it (`ArtComponent._cover`). Door and one-shot clips are now hidden under both; before, a door stayed visible during the buildup.

Not shared: `BUILDUP` stays a picture without a logic length, and it is not a fallback for a missing `DEPLOY`. In TS both are the same animation, but a fallback would change deploys of any structure that only has a buildup.

If a structure is sold while its buildup plays, the fold-up takes over.

### D6 — Late models

`ArtComponent` starts the clip at the elapsed share of the transition. If the model arrives after the end, it shows the body. If the clip model is missing, the body stays visible and the timing is unchanged.

### D7 — Fog

A ghost keeps its body when its structure starts to fold up unseen. Hiding it would tell the player about an event in the fog. On reveal the clip shows, at its current position.

## Risks / Trade-offs

- A sale now takes 3.6 s once art has the clip, and the credits come at the end. That is the TS behaviour, but a change for players of this build.
- A factory that is folding up keeps its production queue until the end. A unit completed in that time waits, and is refunded with the queue when the factory goes.
- Vision works while a structure unfolds, so a deploying MCV does not go blind for 3.6 s. The MCV had vision before.

## Verified in the engine

- Real frames, headless: an undeploy, a deploy and a sale each took 108 ticks with a clip and completed at once without one.
- Rendered: a clip made in Blender 5.2.1 unfolded and folded up at the right share of the time. The first export showed only one part moving. Blender's *Split Animation by Object* writes one animation per object and the engine plays one. The clip must be exported as a scene with that option off.

## Sources

- ModEnc: [DeploysInto](https://modenc.renegadeprojects.com/DeploysInto), [UndeploysInto](https://modenc.renegadeprojects.com/UndeploysInto), [BuildupTime](https://modenc.renegadeprojects.com/BuildupTime), [Buildup](https://modenc.renegadeprojects.com/Buildup), [DeployTime](https://modenc.renegadeprojects.com/DeployTime)
- Red Alert source: [BUILDING.CPP](https://github.com/electronicarts/CnC_Remastered_Collection/blob/master/REDALERT/BUILDING.CPP): `Mission_Construction`, `Mission_Deconstruction`, `Grand_Opening`, `Can_Demolish`, `Sell_Back`
- OpenRA: [Transform.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Activities/Transform.cs), [Sell.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Activities/Sell.cs), [Sellable.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Traits/Sellable.cs), [WithMakeAnimation.cs](https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Mods.Common/Traits/Render/WithMakeAnimation.cs), [TS defaults.yaml](https://github.com/OpenRA/OpenRA/blob/bleed/mods/ts/rules/defaults.yaml)
- `docs/research/deep/ts-gameplay.md`: TS-GP-010, 011, 014, 017
