## MODIFIED Requirements

### Requirement: Select and unload lifecycle
GameContext SHALL expose `select_game(id: String)`. Selecting a game SHALL validate the definition exists, validate its rules, put the game's own GlobalRules into effect, and emit `game_changed`. Consumers SHALL react to `game_changed` by resetting their content and re-registering from the game's `data_sets` layer roots. GameContext SHALL NOT call consumers directly — the signal is the only coupling. `select_game("")` SHALL result in consumers resetting without re-registering (unload, used when exiting to a selection menu) and leave no rules in effect.

#### Scenario: Switching games reloads content
- **WHEN** `select_game("ra2")` is called after `"ts"` was active
- **THEN** consumers reset their caches, register only `ra2`'s layer roots, `ra2`'s rules are in effect, and `game_changed` was emitted

#### Scenario: Unload without re-register
- **WHEN** `select_game("")` is called
- **THEN** consumer caches are cleared, no data sets are registered, and `EntityFactory.get_entity_data` lookups return null

#### Scenario: Selecting an unknown id keeps the current game
- **WHEN** `select_game("nope")` is called and no such definition exists
- **THEN** a `push_error` names `"nope"` and the previously active game remains active

### Requirement: Rules access contract
`GameContext` SHALL expose `current: GameDefinition` and `rules: GlobalRules`, the rules in effect. It SHALL be the only place that stores them: `EntityFactory.get_global_rules()` and `GlobalRules.get_current()` SHALL return the same object at any time. `EntityFactory.set_global_rules()` SHALL replace the rules in effect for all of them. Replaced rules SHALL stay until a game is selected or unloaded, also when a selection is refused. Replacing them SHALL change neither the game definition nor the rules resource on disk or in the cache.

#### Scenario: get_current reflects the active game
- **WHEN** `select_game("ra2")` completes
- **THEN** `GlobalRules.get_current()` returns the same GlobalRules instance as `GameContext.current.rules`

#### Scenario: Test monkeypatch still works
- **WHEN** a test calls `EntityFactory.set_global_rules(custom_rules)`
- **THEN** `GlobalRules.get_current()` returns `custom_rules` until the next select or restore

#### Scenario: Replaced rules count for everybody
- **WHEN** `EntityFactory.set_global_rules(custom_rules)` is called
- **THEN** `GameContext.rules`, `EntityFactory.get_global_rules()` and `GlobalRules.get_current()` all return `custom_rules`, and a mission started now gives its players the credits and the tech level of `custom_rules`

#### Scenario: A standing structure follows the rules
- **WHEN** the rules are replaced while a refinery stands
- **THEN** it unloads at the `refinery_unload_rate` of the new rules

#### Scenario: Switching or unloading drops replaced rules
- **WHEN** the rules were replaced and `select_game` is called with a valid id or with `""`
- **THEN** the rules in effect are the selected game's own rules, or null after the unload
