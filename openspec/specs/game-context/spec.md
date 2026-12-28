# game-context Specification

## Purpose

Defines how the active game is resolved and driven: the GameDefinition resource shape, GameContext as the first autoload, the --game flag -> persisted setting -> default resolution order, the select/unload lifecycle through game_changed, per-game rules access and validation, and choice persistence.

## Requirements

### Requirement: GameDefinition resource
The system SHALL provide a `GameDefinition` resource class (`scripts/data/GameDefinition.gd`) with fields: `id: String`, `display_name: String`, `rules: GlobalRules` (the game's full rules resource — no override-merge machinery), `data_sets: PackedStringArray` (ordered layer roots consumed by EntityFactory, TerrainCatalog and AudioManager), and `maps_dir: String`. Each game SHALL have exactly one definition stored at `res://games/<id>/game.tres`, and the `id` SHALL match its directory name.

#### Scenario: TS game definition loads
- **WHEN** `res://games/ts/game.tres` is loaded as a GameDefinition
- **THEN** `id` is `"ts"`, `rules` is a valid GlobalRules instance, and `data_sets` contains `"res://games/ts/"` as a layer root

#### Scenario: Definition id must match directory
- **WHEN** a `game.tres` is discovered in `res://games/<dir>/` whose `id` differs from `<dir>`
- **THEN** discovery reports an error naming both and the def is skipped

### Requirement: GameContext autoload registered first
The system SHALL provide a `GameContext` autoload (`scripts/core/GameContext.gd`) registered as the **first** entry in `project.godot`'s `[autoload]` section, before every other autoload.

#### Scenario: First autoload
- **WHEN** the game boots
- **THEN** GameContext is instantiated before PlayerManager, EntityFactory, TerrainCatalog, AudioManager and all other autoloads, so consumers may read the resolved game in their `_ready()`

### Requirement: Active game resolution order
GameContext SHALL resolve the active game at startup in this order: the `--game <id>` command-line flag (recognized in both `OS.get_cmdline_args()` and `OS.get_cmdline_user_args()`), then the persisted setting (`[game] id` in `user://settings.cfg`), then the default `"ts"`. An unknown game id SHALL log a `push_error` naming the id and fall back to the next source in the order.

#### Scenario: CLI flag selects the game
- **WHEN** the game is launched with `--game ts`
- **THEN** `GameContext.current.id` is `"ts"`

#### Scenario: Persisted setting used when no flag
- **WHEN** no `--game` flag is present and `user://settings.cfg` contains `[game] id=ts`
- **THEN** `GameContext.current.id` is `"ts"`

#### Scenario: Default when nothing set
- **WHEN** no flag is present and no persisted setting exists
- **THEN** `GameContext.current.id` is `"ts"`

#### Scenario: Unknown id falls back
- **WHEN** `--game ra2` is passed but no `res://games/ra2/game.tres` exists
- **THEN** a `push_error` names `"ra2"` and the game falls back to the persisted setting or default

### Requirement: Game discovery
GameContext SHALL discover available games by scanning `res://games/*/game.tres`, exposing `list_games() -> Array[GameDefinition]`. A game directory without a `game.tres` SHALL be ignored.

#### Scenario: Enumerate games
- **WHEN** `res://games/` contains `ts/game.tres` and `empty/` (no `game.tres`)
- **THEN** `list_games()` returns exactly the `ts` definition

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

### Requirement: Consumers pull at startup
EntityFactory, TerrainCatalog and AudioManager SHALL register their data from `GameContext.current` in their own `_ready()` (not by listening for a boot-time signal, which fires before they exist), and SHALL connect to `game_changed` for runtime switches. GameContext SHALL be resolved before any consumer runs because it is the first autoload.

#### Scenario: Boot registers TS content with no hardcoded paths
- **WHEN** the game boots with the default game
- **THEN** EntityFactory, TerrainCatalog and AudioManager hold the `ts` rosters/registries, and none of their `_ready()` methods contains a hardcoded `res://games/` or `res://resources/` path

### Requirement: Active-game rules validation
On every `select_game(id)`, GameContext SHALL validate the game's rules using the existing `GlobalRules.validate_locomotor_keys()` and `validate_warhead_armor_keys()` helpers. A validation failure SHALL log a `push_error` naming the game and the offending keys, and SHALL refuse the selection.

#### Scenario: Valid rules select cleanly
- **WHEN** a game whose locomotor and warhead/armor references all resolve is selected
- **THEN** selection proceeds and `game_changed` is emitted

#### Scenario: Broken rules refuse selection
- **WHEN** a game's rules reference a locomotor id not in its registry
- **THEN** selection is refused with an error naming the game and the key, and the previous game stays active

### Requirement: Game choice persistence
GameContext SHALL read the persisted game id from `[game] id` in `user://settings.cfg` at startup and SHALL expose `save_game_choice(id: String)` that writes it back. Saving SHALL preserve all other sections and keys in the file.

#### Scenario: Save preserves other settings
- **WHEN** `save_game_choice("ra2")` is called on a settings file containing `[camera] edge_scroll_enabled=false` and keybind sections
- **THEN** the file contains `[game] id=ra2` and the camera and keybind entries are unchanged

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

### Requirement: Per-game boot smoke
For every discovered GameDefinition, the system SHALL support an in-process boot rehearsal: `select_game(id)` registers a non-empty entity roster and the game's rules validate. This SHALL be exercised per game by tests so each new game definition is verified the moment it is added.

#### Scenario: Each present game boots
- **WHEN** the smoke test iterates `list_games()` and selects each game in turn (restoring `ts` after)
- **THEN** every selection ends with a non-empty EntityFactory roster, valid rules, and a non-empty TerrainCatalog theater registry

### Requirement: Active mission tracking
GameContext SHALL expose `current_mission: Mission` and `start_mission(id: String)`. Starting a
mission SHALL resolve the mission through `CampaignCatalog`, store it as `current_mission`, and
emit a `mission_started` signal. An unknown mission id SHALL log a `push_error` and leave the
current mission unchanged. Selecting or unloading a game SHALL clear `current_mission`.

#### Scenario: Start a known mission
- **WHEN** `start_mission("gdi01")` is called and that mission is registered
- **THEN** `current_mission.id` is `"gdi01"` and exactly one `mission_started` is emitted

#### Scenario: Unknown mission refused
- **WHEN** `start_mission("nope")` is called
- **THEN** an error names `"nope"`, no `mission_started` is emitted, and `current_mission` is
  unchanged

#### Scenario: Game switch clears the mission
- **WHEN** a different game is selected while a mission is active
- **THEN** `current_mission` becomes `null`

### Requirement: GameDefinition resource includes feature toggles
The `GameDefinition` resource (`scripts/data/GameDefinition.gd`) SHALL include `features: Dictionary` (String→bool), in addition to `id`, `display_name`, `rules`, `data_sets` and `maps_dir`. The `features` dictionary SHALL default to empty, so an existing `game.tres` without the block remains valid.

#### Scenario: TS definition declares features
- **WHEN** `res://games/ts/game.tres` is loaded
- **THEN** `features` is a Dictionary and the TS game declares `breakable_ice` and `resource_tree_regrowth`

#### Scenario: Definition without features loads
- **WHEN** a `game.tres` omits the `features` block
- **THEN** the definition loads with `features == {}` and every `has_feature` query returns `false`

### Requirement: GameContext feature read-through
`GameContext` SHALL expose `has_feature(id: String) -> bool` delegating to the active definition, returning `false` when no game is loaded.

#### Scenario: Active game feature read
- **WHEN** the active definition declares `breakable_ice = true`
- **THEN** `GameContext.has_feature("breakable_ice")` returns `true`

#### Scenario: Unloaded context feature read
- **WHEN** `GameContext.current` is null
- **THEN** `GameContext.has_feature("breakable_ice")` returns `false` without error
