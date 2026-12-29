# Own clip for the sale of a structure (#728)

## Why

A sale and an undeploy both play the `BUILDUP` clip backward. A construction yard folds back into its MCV that way, which is right for the undeploy. In a sale the player sees a whole MCV that then vanishes.

## What Changes

A structure's art can list a clip with the new role `SELL`. A sale plays it forward and commits when it ends. Without a usable one a sale works as before. Undeploying, deploying and placing do not change.

## Impact

`AnimClipData`, `StructureTransitionComponent`, `ArtComponent`, `BuildupShading`, `EntityFactory` and `BuildingManager.sell_building`. The role is appended to the enum, so existing art files keep their meaning.
