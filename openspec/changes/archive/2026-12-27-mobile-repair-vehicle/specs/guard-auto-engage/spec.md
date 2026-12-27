## ADDED Requirements

### Requirement: Idle repairer looks for damaged friends
The scan of a unit with only repair weapons SHALL look for the nearest target that unit can repair instead of the nearest hostile. Range, visibility, throttle and hold-ground rules SHALL be the same as for an armed unit.

#### Scenario: Work in range
- **WHEN** an idle mobile repair vehicle has two damaged own tanks in weapon range
- **THEN** it repairs one after the other without driving, and is idle afterwards

#### Scenario: Nothing to do
- **WHEN** only enemies, whole friends, damaged infantry and damaged tanks out of range are around
- **THEN** it stays idle
