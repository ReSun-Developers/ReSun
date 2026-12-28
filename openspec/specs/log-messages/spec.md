# log-messages Specification

## Purpose
Messages in the log that can be trusted, also when they quote files that players share.

## Requirements

### Requirement: Messages that quote a file of somebody else

A message in the log that quotes text of a mod, a tweak, a map, a campaign or a mission SHALL be one line. Control characters, line breaks and marks that are not visible, such as those for the direction of the text, SHALL each be shown as `?`. All other characters SHALL stay. A message SHALL have at most 1000 characters; a longer one SHALL lose its middle and show that with `…`. The text that the game itself uses SHALL NOT change.

#### Scenario: Control characters in a rules file
- **WHEN** an id, a key or a value of a mod, a map or a mission has an escape character and a line break followed by "WARNING: fake"
- **THEN** each mistake gives one message on one line without control characters

#### Scenario: Letters of other languages
- **WHEN** a message quotes the id "Tänk"
- **THEN** the message has "Tänk"

#### Scenario: Very long id
- **WHEN** a map changes an unknown entity whose id has 5000 characters
- **THEN** the message starts with the file, ends with "unknown id" and has at most 1000 characters

#### Scenario: Entity of a mod
- **WHEN** a mod adds an entity whose id has control characters
- **THEN** the entity is found under this id, and a message that names it has none
