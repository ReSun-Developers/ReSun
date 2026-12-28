## ADDED Requirements

### Requirement: Mods for a newer version of the game

A mod that is used and whose `game_version` is newer than the version of the game SHALL give one warning in the log with the name of the mod and both versions, and SHALL be loaded all the same. An older or equal version, or none, SHALL give no message. A version is one to eight whole numbers of up to nine digits with dots between them. They SHALL be compared as numbers from the first to the last, and a missing one SHALL count as 0. Any other text SHALL give one warning, and the mod SHALL be loaded. The warnings SHALL quote and shorten what the mod says, and SHALL have no control characters.

#### Scenario: Newer version
- **WHEN** a mod made for version 0.10.0 is used in version 0.9.0 of the game
- **THEN** one warning names the mod and both versions, and the mod is in effect

#### Scenario: Same version
- **WHEN** a mod made for version 0.1 is used in version 0.1.0 of the game
- **THEN** there is no message

#### Scenario: Version that cannot be read
- **WHEN** a mod has the `game_version` `"0.2-beta"`
- **THEN** one warning says so, and the mod is in effect
