## MODIFIED Requirements

### Requirement: What a wall joins
A structure or overlay whose `ArtData.connects_to` is not empty (a wall) SHALL join, on each of the four sides of its cell, a structure or wall whose art id is in that list. Diagonal cells SHALL NOT count. The owner SHALL NOT matter. A neighbour whose foundation is longer than wide, such as a gate, SHALL be joined at its two short ends only. Structures that do not block their cells SHALL be ignored. A laser fence between two posts is an exception: its sections and posts join along their run, whatever stands beside them (see `laser-fence`).

#### Scenario: Line, corner, T and crossing
- **WHEN** a wall has walls of its kind on any combination of its four sides
- **THEN** it joins exactly these sides, and each of these walls joins back

#### Scenario: Walls of different owners
- **WHEN** a wall stands between walls of an ally, an enemy and nobody
- **THEN** it joins all three

#### Scenario: Gate
- **WHEN** walls stand at both ends and along the long sides of a gate they name
- **THEN** only the walls at the ends join it

#### Scenario: Tower
- **WHEN** walls stand on all four sides of a component tower
- **THEN** each of them joins it, GDI walls and Nod walls alike

#### Scenario: Laser fence
- **WHEN** a laser fence or its post stands beside a component tower or a wall
- **THEN** neither joins the other; fences and posts join only each other

#### Scenario: Tower on a wall
- **WHEN** a map has a tower and a wall on the same cell and one of them is destroyed
- **THEN** the walls beside that cell still join the other
