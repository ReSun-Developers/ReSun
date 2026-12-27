## ADDED Requirements

### Requirement: Harvester gives up a field only without progress
A harvester on its way to a field SHALL keep going as long as it enters new cells, whatever the distance. When it stops short of the field it SHALL try again, and after 10 seconds without entering another cell it SHALL give the field up and look for another one, skipping five cells around it until no other field is left or the player orders a field. When only units were in the way, it SHALL skip that area only until it collects again, and never the crystals within two cells of itself. When the terrain left no way, it SHALL skip it until the terrain changes. When another unit stands on the ordered crystal, the harvester SHALL take the nearest free crystal within five cells of it. It SHALL collect only from its own cell or a neighbouring one.

#### Scenario: Distant field
- **WHEN** a harvester is ordered to a field 25 cells away
- **THEN** it drives there and collects at that field

#### Scenario: Field that cannot be reached
- **WHEN** a river separates the harvester from the ordered field and another field can be reached
- **THEN** it gives up at the bank and collects at the other field

#### Scenario: Group ordered to one crystal
- **WHEN** twelve harvesters are ordered to one crystal in the middle of a field
- **THEN** all of them collect in that field

#### Scenario: Field given up in a jam
- **WHEN** a harvester gave up a field because of a jam, collected elsewhere and looks for a field again
- **THEN** it may take the first field again

#### Scenario: Held up by traffic
- **WHEN** a vehicle blocks the only way for 7 seconds and then leaves
- **THEN** the harvester goes on to the ordered field
