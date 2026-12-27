## ADDED Requirements

### Requirement: Extra highlight cells
The overlay SHALL accept cells beside the ghost's foundation that the placement would fill too, such as the runs of a laser fence post. They SHALL render green wherever they are, also outside the white window and on non-flat cells. The caller SHALL list only cells that will be filled. The cells under the ghost's foundation SHALL keep their own color.

#### Scenario: Extra cell far from the ghost
- **WHEN** an extra cell lies outside the white window
- **THEN** it renders green

#### Scenario: Another structure is selected
- **WHEN** the player selects another structure to place
- **THEN** the extra cells disappear
