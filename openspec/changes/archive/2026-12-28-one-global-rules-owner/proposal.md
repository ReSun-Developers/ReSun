# One owner of the active global rules (#678)

## Why

The active `GlobalRules` are stored in two places: `GameContext.rules` returns the resource of the game definition, `EntityFactory` keeps its own reference that `set_global_rules()` can replace. After a replacement they disagree. `PlayerManager` asks `GameContext`, everybody else asks `EntityFactory`, so new players still get the old starting credits and tech level. #642 and later mods replace rules during play and need one place.

## What Changes

- `GameContext.rules` holds the rules in effect. Selecting a game sets them to the game's own rules, unloading clears them.
- `EntityFactory.get_global_rules()`, `EntityFactory.set_global_rules()` and `GlobalRules.get_current()` read and write that one place. `EntityFactory` stores no rules any more.
- `DockUnloadComponent` asks for the rules when it needs them instead of keeping the ones from when the structure was built.

`MovementController` still keeps the rules it was set up with. Its speed, locomotor and flight height are worked out from them once, so a unit stays consistent with itself.

## Impact

- Code: `GameContext.gd`, `EntityFactory.gd`, `GlobalRules.gd`, `DockUnloadComponent.gd`.
- Nothing changes in play: the rules are never replaced outside of tests today.
