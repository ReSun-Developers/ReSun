# laser-fence Specification

## Purpose
Laser fences: posts, and the free sections that appear between two posts of one owner and go with them.

## Requirements

### Requirement: Fence data
`EntityData` SHALL have `fence_section` (the entity id of the sections; a structure with one is a post), `fence_range` (cells) and `targetable` (default `true`). A structure with `energy_barrier = true` and `targetable = false` is a fence section. The Nod post SHALL have the values of the original: cost 200, strength 300, concrete armour, power -25, tech level 8, the Advanced Power Plant as prerequisite and range 10, and its owner may switch it off (`toggle_power = true`). The section SHALL cost nothing and need no power.

#### Scenario: Build menu
- **WHEN** a Nod player has an Advanced Power Plant and tech level 8
- **THEN** the post can be built, and the section never is in the menu

### Requirement: Runs appear
When a post is placed, it SHALL look along each of the four sides for the first obstacle within `fence_range` cells. If that is a post of the same type and the same owner, sections SHALL appear on all cells between; otherwise none. Posts of allies SHALL NOT connect. Every cell between SHALL be able to take a structure: other structures, sections, trees, rocks, bridges and slopes prevent the run. Units SHALL NOT prevent it, nor SHALL tiberium, which the run destroys. The posts of a map SHALL connect once the whole map is loaded, and sections listed in a map SHALL be ignored. A run SHALL NOT appear when a cell becomes free later.

#### Scenario: Range
- **WHEN** two posts stand 10 cells apart
- **THEN** there are 9 sections between them, and with 11 cells there are none

#### Scenario: Something in the way
- **WHEN** a wall, a tree, a slope or a bridge is on one of the cells
- **THEN** there is no section at all, also after it is gone

#### Scenario: Tiberium in the way
- **WHEN** tiberium grows on one of the cells
- **THEN** the run appears and the tiberium is gone

### Requirement: Runs disappear
No section SHALL exist without both of its posts. When a post is destroyed, all sections of its runs SHALL be destroyed in the same frame. When a post is sold, they SHALL be off during the sale and go with it. When a post changes its owner, they SHALL be removed, and the post SHALL connect to posts of the new owner. The other posts SHALL stay, and SHALL NOT connect with each other.

#### Scenario: Post with four runs
- **WHEN** a post with runs on all four sides is destroyed
- **THEN** all four runs are gone in the same frame, and the four other posts stay

### Requirement: On and off
The sections of a run SHALL be energy barriers. They SHALL be on while both posts are complete, online and not being sold, and off otherwise. A placed post SHALL be complete when its buildup has played (`GlobalRules.clipless_deploy_time` without one). A run SHALL NOT be switched on, not even for a moment, by a post that has no power.

#### Scenario: Power fails and returns
- **WHEN** the power of the owner becomes too low
- **THEN** the sections stay and are off, and they are on again when there is enough power

#### Scenario: One post goes off and on
- **WHEN** a post with runs in several directions goes offline
- **THEN** all its runs are off, the runs between other posts stay on, and units take the way through its runs when it is the shorter one
- **WHEN** it is online again
- **THEN** its runs are on, ground units in their cells are destroyed, and units on their way take a detour if there is one

#### Scenario: New post
- **WHEN** a second post is placed in line
- **THEN** the sections appear at once and are off until the post is finished

### Requirement: Sections are no targets
An entity with `targetable = false` SHALL have no health, hitbox or selection area, so that it cannot be selected, attacked, damaged or repaired. Fence sections SHALL NOT be registered as buildings of their owner: they cannot be sold, give no build radius and satisfy no prerequisite.

#### Scenario: Shot at the ground below
- **WHEN** a unit fires at the cell of a section
- **THEN** the section takes no damage

### Requirement: Building on a run
A player SHALL be able to place a post of the same type, or a gate, on sections of their own runs, unless a unit stands there. A gate SHALL remove the whole run. A post SHALL replace the section and leave a run on each side. No other structure SHALL be placed on a section.

#### Scenario: Post in the middle
- **WHEN** a post is placed on a section, and destroyed later
- **THEN** there are two runs with one section less in total, and then none

### Requirement: Fence preview
While a post is being placed, the preview SHALL show the sections it would get at the current cell and highlight each of their cells green, in all directions with a run. It SHALL show neither where the post cannot be placed.

#### Scenario: Moving the preview
- **WHEN** the preview moves out of line with another post
- **THEN** the previewed sections and their green cells disappear

#### Scenario: Runs in two directions
- **WHEN** the preview is in line with one post to the west and another to the north
- **THEN** all cells of both runs are green and show a section

### Requirement: Fence looks
A section SHALL join along its run only, and a post SHALL join only the sides that have a run, whatever stands beside them. A section SHALL be shown like an offline structure while it is off.

#### Scenario: Run beside another post
- **WHEN** a post without a run stands beside a section
- **THEN** neither joins the other
