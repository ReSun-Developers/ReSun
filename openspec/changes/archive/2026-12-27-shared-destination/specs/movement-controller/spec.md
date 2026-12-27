## ADDED Requirements

### Requirement: Shared destination

Of several units on their way to the same cell, the first one there SHALL keep it: a unit at its
destination SHALL NOT leave because of another unit that is still moving to that cell and can
go elsewhere. It SHALL still wait, and then look for the nearest free cell, when the cell is
occupied by a unit at rest, a unit with another destination, a unit that waits there for its way
to clear, an exact-target mover (boarding), a unit in flight, or a building that is solid for it.
Sharing units SHALL still ignore each other.

#### Scenario: Vehicles meet at one cell
- **WHEN** several vehicles are ordered to one cell and reach it at the same time
- **THEN** all come to rest, exactly one of them on the ordered cell and no two in one cell

#### Scenario: Destination taken at the last moment
- **WHEN** another vehicle is parked on the destination just before a vehicle gets there
- **THEN** the arriving vehicle comes to rest beside it
