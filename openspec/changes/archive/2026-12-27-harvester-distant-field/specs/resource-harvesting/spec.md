## ADDED Requirements

### Requirement: Harvester gives up a field only without progress
A harvester on its way to a field SHALL keep going as long as it enters new cells, whatever the distance. When it stops short of the field it SHALL try again, and after 10 seconds without entering another cell it SHALL give the field up and look for another one, skipping the area it gave up until no other field is left or the player orders a field. It SHALL collect only from its own cell or a neighbouring one.

#### Scenario: Distant field
- **WHEN** a harvester is ordered to a field 25 cells away
- **THEN** it drives there and collects at that field

#### Scenario: Field that cannot be reached
- **WHEN** a river separates the harvester from the ordered field and another field can be reached
- **THEN** it gives up at the bank and collects at the other field

#### Scenario: Held up by traffic
- **WHEN** a vehicle blocks the only way for 7 seconds and then leaves
- **THEN** the harvester goes on to the ordered field
