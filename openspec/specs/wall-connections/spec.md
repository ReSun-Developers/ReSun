# wall-connections Specification

## Purpose
How walls and fences join what stands beside them: which neighbours count, when the shape changes, and how a wall model is divided into pieces.

## Requirements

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

### Requirement: Shape follows the neighbours
When a structure or wall enters or leaves the map, the walls beside its cells SHALL take their new shape at once, and no other wall SHALL be updated. The intact and the damaged body SHALL show the same shape. A model that loads later SHALL appear in the shape of that moment.

#### Scenario: Middle of a line is lost
- **WHEN** the middle wall of a line is sold or destroyed
- **THEN** both walls beside it end there, and the walls farther away stay as they are

#### Scenario: Map with many walls
- **WHEN** a map with several hundred wall cells loads
- **THEN** every wall has the shape of its neighbours

### Requirement: Previews and map editor
A placement preview of a wall SHALL show the shape it would have at its current cell. The walls around it SHALL NOT join the preview. In the map editor, placed and loaded walls SHALL join like those in a match, without occupying their cells.

#### Scenario: Preview beside a wall
- **WHEN** the preview of a wall moves next to a wall
- **THEN** the preview joins it and the wall does not change

#### Scenario: Map loaded over another in the editor
- **WHEN** the editor loads a map while the entities of the previous map are still being removed
- **THEN** the walls of the new map join each other

### Requirement: Fog ghosts keep their shape
A fog ghost of a wall SHALL keep the shape it was last seen with, whatever is built or lost beside it, until it is released. A wall that becomes a ghost before it was ever shown SHALL have the shape of that moment.

#### Scenario: Neighbour destroyed under fog
- **WHEN** a wall next to a ghost is destroyed under fog
- **THEN** the ghost still joins it, and shows the gap once the cell is seen again

### Requirement: Model pieces
In the models of a wall, a node whose name ends in two underscores and four hexadecimal digits SHALL be a piece. The digits are a 16-bit number: bit `m` says whether the piece shows with the neighbours `m`, where 1 is north (-Z), 2 east (+X), 4 south and 8 west. Nodes with other names SHALL always show.

#### Scenario: Corner piece
- **WHEN** a model has the piece `corner__1000` (bit 12)
- **THEN** it shows only with neighbours in the south and west and none in the north and east
