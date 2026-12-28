# fog-rendering Specification

## Purpose

Visual shroud/fog/visible overlay (world-aligned plane + incremental grid texture) and fog-driven entity culling, driven by the ShroudSystem fog grid.

## Requirements

### Requirement: VisionComponent revealer wiring
The system SHALL attach a `VisionComponent` to every player-owned entity (EntityType INFANTRY, VEHICLE, AIRCRAFT, or BUILDING) with `sight > 0`. The component SHALL register a revealer with ShroudSystem (`register_revealer`) for its owner, and SHALL unregister it (`unregister_revealer`) when the entity leaves the scene tree. Revealer radius SHALL be the entity's `sight` value. `blocks_terrain` SHALL be false for AIRCRAFT and BUILDING and true otherwise. Viewer height SHALL be the entity's world-space position height plus an eye offset, so a unit's own plateau does not block its own sight.

#### Scenario: Unit registers a revealer on spawn
- **WHEN** a unit with `sight > 0` and an assigned player spawns
- **THEN** a revealer of radius `sight` is registered for that player at the unit's cell, and cells within radius resolve to visible

#### Scenario: Unit unregisters on death
- **WHEN** a registered unit is freed or removed from the scene tree
- **THEN** its revealer is unregistered and the cells it covered revert to fog (never shroud, if explored)

#### Scenario: Building registers permanently
- **WHEN** a building with `sight > 0` spawns
- **THEN** it registers exactly once and does not re-stamp while it remains in the tree

#### Scenario: Terrain and overlay entities are not revealers
- **WHEN** a TERRAIN or OVERLAY entity spawns with the default `sight = 1`
- **THEN** no revealer is registered for it

### Requirement: Revealer re-stamps on cell crossing
A registered dynamic unit SHALL poll its cell each physics frame and re-register its revealer (unregister at the old cell, register at the new) only when it crosses a cell boundary. A stationary unit SHALL NOT re-stamp. Registration SHALL be deferred until the entity has an assigned player (never register with `player_id` unset).

#### Scenario: Unit crosses a cell boundary
- **WHEN** a registered unit moves from cell A to cell B
- **THEN** its revealer is re-registered at cell B, cell A loses its visibility contribution, and cell B gains it with no leaked counts

#### Scenario: Stationary unit does not re-stamp
- **WHEN** a registered unit remains in the same cell for multiple physics frames
- **THEN** no re-registration occurs

#### Scenario: Deferred registration until owner assigned
- **WHEN** an entity is added to the tree before its player is assigned
- **THEN** it does not register until the first physics frame where a valid player id is present

### Requirement: Fog overlay plane
The system SHALL render a world-aligned `MeshInstance3D` plane spanning the terrain grid, positioned just above the maximum terrain height, with a spatial shader material that samples a grid-resolution `ImageTexture` built from `ShroudSystem.get_effective_state(local_player)`. Cells resolving to visible SHALL render fully transparent (fragment discarded); fog cells SHALL render dimmed (dark translucent); shroud cells SHALL render opaque black. Out-of-play cells SHALL render opaque black. L8 state bytes (0/1/2) SHALL be scaled back to their byte values when sampled in the shader so the 0.5/1.5 thresholds classify correctly.

#### Scenario: Visible cells transparent
- **WHEN** a cell resolves to visible
- **THEN** the plane fragment over that cell is discarded, leaving terrain and units fully visible

#### Scenario: Fog cells dimmed
- **WHEN** a cell resolves to fog (explored, not visible)
- **THEN** the plane draws dark translucent black over that cell

#### Scenario: Shroud cells opaque
- **WHEN** a cell resolves to shroud (unexplored)
- **THEN** the plane draws opaque black over that cell

#### Scenario: Texture rebuilt only on change
- **WHEN** ShroudSystem emits `state_changed` and the local player's effective state buffer differs from the previously built buffer
- **THEN** the texture is rebuilt; when the buffer is unchanged (e.g. only an enemy player's cells resolved), no rebuild occurs

### Requirement: Fog-driven unit culling
Enemy units SHALL be hidden, ghosted, or drawn based on their cell's state relative to the local player: cells not visible to the local player SHALL hide the unit when unexplored (shroud), SHALL freeze it at its last-known rendered position when explored (fog) so a ghost persists where it was last seen, and SHALL draw it normally when visible. Culling SHALL be visual-only (the unit's renderer instance is parked or frozen; simulation and combat remain active). Friendly units and units with no assigned player SHALL never be hidden or frozen. Culling SHALL be inert only when both `shroud_enabled` and `fog_of_war` are false; with shroud off and fog on, an unexplored-cell unit SHALL draw normally, and with shroud on and fog off, an explored-but-not-visible-cell unit SHALL draw normally.

#### Scenario: Enemy unit hidden in shroud
- **WHEN** an enemy unit's cell is unexplored (shroud) by the local player
- **THEN** its rendered instance is parked off-world and not drawn

#### Scenario: Enemy unit ghosted in fog
- **WHEN** an enemy unit's cell is explored but not currently visible (fog) by the local player
- **THEN** its rendered instance is frozen at the last-known position rather than parked or hidden

#### Scenario: Ghost persists while fogged
- **WHEN** an enemy unit moves within fog of war
- **THEN** its rendered instance stays frozen at the position where it entered fog (no transform sync, no region migration)

#### Scenario: Enemy unit reappears when visible
- **WHEN** an enemy unit's cell becomes visible to the local player
- **THEN** its rendered instance snaps to its current position and resumes per-frame sync

#### Scenario: Friendly unit never hidden
- **WHEN** a friendly unit's cell is shrouded
- **THEN** its rendered instance remains drawn

#### Scenario: Culling inert only when both toggles off
- **WHEN** `shroud_enabled` and `fog_of_war` are both false
- **THEN** no unit is hidden or frozen by culling

#### Scenario: Fog off shows explored-cell units
- **WHEN** `shroud_enabled` is true and `fog_of_war` is false, and an enemy unit's cell is explored but not visible
- **THEN** the unit draws normally (no ghost) because only the shroud layer is active

### Requirement: Fog-driven building culling
Enemy buildings SHALL be shown once their cell is explored, and SHALL remain shown while the cell stays explored even when no revealer currently covers it. Enemy buildings in unexplored (shroud) cells SHALL be visually hidden. Friendly buildings SHALL never be hidden. Building visibility SHALL be maintained on the shroud state-change event and immediately when a building spawns — not by per-frame polling, since a building's revealed flag is constant between resolves.

#### Scenario: Building persists in fog
- **WHEN** an enemy building's cell is explored but a revealing unit has since left the area
- **THEN** the building remains visible (dimmed by the fog overlay)

#### Scenario: Building hidden before explored
- **WHEN** an enemy building's cell has never been explored
- **THEN** the building is visually hidden

#### Scenario: Friendly building always visible
- **WHEN** a friendly building's cell is unexplored
- **THEN** the building remains visible

#### Scenario: Visibility synced on state change
- **WHEN** ShroudSystem emits `state_changed` or a building spawns
- **THEN** the building's revealed flag is re-evaluated on that event, with no per-frame visibility poll

### Requirement: Fog-driven culling for all entity types
The visual fog/shroud gates SHALL extend beyond MultiMesh units and buildings to every entity type rendered in the world: enemy decorations (TERRAIN/OVERLAY — Tiberium, trees, rubble), node-tree-fallback units (region bucket full), and any entity not registered with `UnitMeshRenderer` or `FogRenderer` SHALL be visually hidden when their cell is unexplored (shroud) and SHALL keep a last-known visual when explored but not visible (fog). The fog freeze SHALL capture the entity's last-known transform (for moving entities) and its current visual state (harvest stage, animation, damage) at the moment its cell enters fog, and SHALL be visual-only (simulation and combat unaffected). Killable overlays (Tiberium harvest-stage visuals, trees, rubble) SHALL freeze their current visual state in fog gated by cell exploration, regardless of player ownership. Friendly entities SHALL never be hidden or frozen. The raised opaque shroud sheet (`PLANE_OFFSET`) SHALL depth-occlude ground entities in shrouded cells as the primary mechanism; per-instance visibility gates SHALL cover entities that rise above the sheet.

> **STATUS — OPEN GAP (#276 hide-in-shroud).** Freeze-in-fog for all entity types and post-destruction ghosts are implemented (#275); decorations and fallback-rendered units still leak through shroud pending #276.

#### Scenario: Decoration hidden in shroud
- **WHEN** an enemy Tiberium/tree/rubble decoration's cell is unexplored by the local player
- **THEN** it is not rendered

#### Scenario: Decoration keeps last-known visual in fog
- **WHEN** a decoration's cell is explored but not visible by the local player
- **THEN** it is rendered at its last-known position (static decorations persist naturally)

#### Scenario: Tiberium harvest stage frozen in fog
- **WHEN** a Tiberium field's cell becomes fog while a harvester is depleting it
- **THEN** its harvest-stage visual stays at the stage it had when the cell left view and does not shrink while fogged

#### Scenario: Tiberium spawned into fog stays hidden
- **WHEN** a Tiberium crystal spawns (growth/spread) into a cell that is already fog and was never revealed to the local player
- **THEN** it is not rendered, even once its harvest-stage visual is built
- **AND WHEN** its cell becomes visible
- **THEN** it renders normally, and a later return to fog freezes it at the now-seen stage

#### Scenario: Building frozen in fog
- **WHEN** an enemy building's cell is explored but not visible
- **THEN** it renders at its footprint with its fog-entry appearance (no door, construction, or damage changes while fogged)

#### Scenario: Fallback-rendered unit hidden in shroud
- **WHEN** an enemy unit rendered through the node-tree fallback (region bucket full) sits in a shrouded cell
- **THEN** it is hidden, not shown unconditionally

#### Scenario: Fallback-rendered unit frozen in fog
- **WHEN** an enemy unit rendered through the node-tree fallback sits in a fog cell
- **THEN** it is frozen at its last-known position instead of following the live simulation

#### Scenario: Reveal un-freezes at real position
- **WHEN** a frozen entity's cell becomes visible
- **THEN** the frozen visual is replaced by the live entity rendered at its current simulated position

#### Scenario: Entity with no assigned player always visible
- **WHEN** a neutral entity with no player_id is in a shrouded cell
- **THEN** it remains rendered

#### Scenario: Reveal restores culled entities
- **WHEN** a shrouded cell containing culled decorations or fallback units becomes visible
- **THEN** all of them render again

### Requirement: Post-destruction fog ghosts
An entity destroyed, sold, or otherwise removed while its cell is in fog SHALL leave a static "last-known" ghost visual at its last position until the cell is revealed or reverts to shroud. Only entities with a last-known visual (i.e. that were frozen in fog, meaning previously revealed to the local player) SHALL leave a ghost; an entity that spawned in fog and was never revealed SHALL leave nothing. The ghost SHALL be visual-only: no collision, no selection, no targeting, and no effect on simulation. The ghost SHALL be released when the cell becomes visible (revealing the entity's true absence), when the cell reverts to shroud (shroud growth or cover_shroud), when fog is toggled off at runtime, on grid reinit, and on map teardown. A living entity subsequently occupying the same cell SHALL supersede any ghost there. Ghost existence SHALL be derived from cell state and entity liveness, never stored as a sticky flag.

#### Scenario: Building destroyed in fog leaves ghost
- **WHEN** an enemy building is destroyed while its cell is in fog
- **THEN** a static ghost of the building remains at its last position

#### Scenario: Tiberium killed in fog leaves ghost
- **WHEN** a Tiberium crystal that was previously revealed is destroyed while its cell is in fog
- **THEN** its last-known visual remains until the cell reveals

#### Scenario: Reveal removes the ghost
- **WHEN** a cell containing a post-destruction ghost becomes visible
- **THEN** the ghost is released and the cell shows the entity is gone

#### Scenario: Shroud revert removes the ghost
- **WHEN** a cell containing a post-destruction ghost reverts to shroud (growth or cover_shroud)
- **THEN** the ghost is released

#### Scenario: Fog toggle-off removes all ghosts
- **WHEN** fog_of_war is toggled off at runtime
- **THEN** every ghost is released and no entity is frozen

#### Scenario: Ghost is not interactive
- **WHEN** a post-destruction ghost overlaps a cursor or order
- **THEN** it is never selected, targeted, or ordered

### Requirement: Independent shroud and fog toggles
The system SHALL expose two independent master toggles via `GlobalRules`: `shroud_enabled` (default `true`) and `fog_of_war` (default `false`). Shroud governs the opaque-black unexplored layer and the hiding of entities in unexplored cells; fog of war governs the translucent dim layer over explored-but-not-visible cells and unit ghosting. When shroud is disabled, unexplored cells and their entities render normally. When fog of war is disabled, explored-but-not-visible cells and their entities render normally (no dim, no ghost). When both are disabled the fog plane is hidden and no entity culling or freezing occurs. Toggling either flag at runtime SHALL take effect immediately on the plane and on entity culling.

#### Scenario: Shroud on, fog off (defaults)
- **WHEN** `shroud_enabled` is true and `fog_of_war` is false
- **THEN** unexplored cells render opaque black and hide their entities, while explored cells and their entities render normally

#### Scenario: Shroud off, fog on
- **WHEN** `shroud_enabled` is false and `fog_of_war` is true
- **THEN** unexplored cells render normally, while explored-but-not-visible cells render dimmed and ghost their units

#### Scenario: Both disabled
- **WHEN** both toggles are false
- **THEN** the fog plane is hidden, every cell renders normally, and no entity is hidden or frozen

#### Scenario: Runtime toggle takes effect
- **WHEN** a toggle changes while the game is running
- **THEN** the plane and entity culling reflect the new configuration immediately

### Requirement: Soft-edged shroud and fog borders
The fog overlay SHALL soften the transitions between shroud, fog, and visible cells: a shroud cell SHALL be fully opaque black across its entire footprint, and a fog cell SHALL be fully dimmed at `fog_darkness` across its entire footprint, while the border between regions SHALL ramp smoothly over a tunable width (in cells) rather than a hard step. The shroud band SHALL extend its fully-opaque zone `shroud_grow` cells past the region boundary, then ramp via an S-curve to fully transparent `shroud_falloff` cells beyond that; the fog band SHALL likewise extend `fog_grow` cells past the fog boundary and ramp to transparent over `fog_falloff` cells. The two bands SHALL compose with `max()`, not a summed alpha, so a fog cell hugging a shroud edge fades through the dim floor instead of saturating to black. The soft edge SHALL be driven by two more grid-resolution L8 textures (8-neighbor Chebyshev ring distance to the nearest shroud cell, and to the nearest fog cell, `MASK_MAX_RING` for everything that far away or farther) baked on the same state-change event as the state texture, sampled with bilinear filtering so the band ramps linearly between cell centers; the L8 state texture SHALL keep nearest filtering so classification stays crisp. The opaque shroud sheet SHALL erode its footprint by one cell (discarding any shroud fragment with a non-shroud orthogonal neighbor) so its hard edge sits inside the fully-opaque band and never surfaces. Fragments outside the map square (the rim mesh, UVs outside `[0,1]`) SHALL render opaque shroud regardless. No per-frame CPU bake SHALL occur; the mask bake runs only when the effective-state buffer changes, and SHALL be incremental — recomputing only the rows within `MASK_MAX_RING` of a changed cell into persistent grid and mask textures updated in place. The cost of a bake SHALL follow the changed cells and not the distance between them, and a change of the whole map SHALL cost no more than the first build of the textures.

#### Scenario: Shroud cell fully covered
- **WHEN** a shroud cell resolves to shroud
- **THEN** the plane draws it opaque black across its entire footprint, with no partial transparency inside the cell

#### Scenario: Shroud border halo
- **WHEN** an explored or visible cell is within `shroud_grow` cells of a shroud cell's edge
- **THEN** it is drawn fully opaque black (the grown shroud fringe), and beyond that fringe up to `shroud_grow + shroud_falloff` cells it is dimmed from full opacity via an S-curve ramp to fully transparent

#### Scenario: Fog cell fully dim
- **WHEN** a fog cell resolves to fog
- **THEN** the plane dims it at `fog_darkness` across its entire footprint

#### Scenario: Fog trail halo
- **WHEN** a visible cell is within `fog_grow` cells of a fog cell's edge — a unit's receding vision edge
- **THEN** it is dimmed at `fog_darkness` across the grown fringe, then from full dim at the fringe edge via an S-curve ramp to fully transparent `fog_falloff` cells out

#### Scenario: Deep visible cells clean
- **WHEN** a visible cell carries no shroud or fog halo
- **THEN** the plane draws nothing over it (fully transparent)

#### Scenario: Opaque sheet edge hidden
- **WHEN** a shroud cell has a non-shroud orthogonal neighbor
- **THEN** the opaque shroud sheet does not draw it (eroded); the translucent band covers it at full opacity, so no crisp core line is visible

#### Scenario: Rim stays opaque shroud
- **WHEN** a fragment lies outside the map square, where the textures hold no state
- **THEN** the plane draws opaque shroud regardless of the distance texture

#### Scenario: Mask re-baked only around changed cells
- **WHEN** ShroudSystem emits `state_changed` with a local dirty cell set and at least one cell's effective state actually differs
- **THEN** the L8 grid texture and the edge-mask rows around those changed cells are updated in place on the persistent textures; when no local cell changed (e.g. an enemy-only resolve), no re-bake occurs

#### Scenario: Incremental band equals full transform
- **WHEN** the edge mask is re-baked incrementally after a state change
- **THEN** the resulting ring distances equal a full-grid computation from the definition, byte for byte, across consecutive updates, close together or far apart, and at map borders

#### Scenario: Units far apart
- **WHEN** two units at opposite ends of a large map move in the same tick
- **THEN** the bake costs about as much as for two units next to each other

### Requirement: Debug menu fog and shroud controls
The debug menu SHALL provide a dedicated section with a shroud checkbox (checked by default), a fog-of-war checkbox (unchecked by default), a reveal-shroud button, and a cover-shroud button. The checkboxes SHALL flip `GlobalRules.shroud_enabled` / `GlobalRules.fog_of_war` at runtime. The reveal button SHALL mark every in-play-area cell explored (`explore_all` for the local player, clamped to `BoundsSystem.is_in_play_area`). The cover button SHALL revert every cell of the local player and its allies to unexplored except cells currently within an active allied/own revealer's radius (`cover_shroud`), which stay explored (and visible).

#### Scenario: Reveal shroud button
- **WHEN** the reveal-shroud button is pressed
- **THEN** all in-play-area cells become explored for the local player

#### Scenario: Cover shroud button
- **WHEN** the cover-shroud button is pressed with an active revealer at cell C
- **THEN** cells in C's radius remain explored, and previously explored cells outside any active revealer revert to unexplored

#### Scenario: Checkbox initial state
- **WHEN** the debug menu opens in the first match and nobody changed the switches
- **THEN** the shroud checkbox is checked and the fog-of-war checkbox is unchecked

#### Scenario: Switches stay in the next match
- **WHEN** a match replaces another one after shroud was switched off or fog of war on
- **THEN** both stay as they are, and the checkboxes of the new debug menu show them so

### Requirement: Structure ghosts keep their last seen look

A structure's fog ghost SHALL keep its turrets, and SHALL keep the damaged state, the power state and the turret yaw it had when it was last seen. Damage, repair, power changes and aiming under fog SHALL NOT change the ghost, and neither SHALL the start of a fold-up. This SHALL also hold when only a part of the foundation was ever explored. When the structure is revealed, it SHALL show its current state.

#### Scenario: Damage under fog
- **WHEN** a ghosted enemy structure drops below 50% health
- **THEN** the ghost still shows the intact body, and the damaged body appears on reveal

#### Scenario: Repair under fog
- **WHEN** an enemy structure was last seen damaged and is repaired under fog
- **THEN** the ghost still shows the damaged body, and the intact body appears on reveal

#### Scenario: Blackout under fog
- **WHEN** a ghosted enemy structure loses power
- **THEN** the ghost's lights and emission stay on until reveal

#### Scenario: Destroyed under fog
- **WHEN** a ghosted enemy structure is damaged and then destroyed under fog
- **THEN** the remaining ghost shows the body that was last seen

#### Scenario: Partly scouted structure
- **WHEN** only a corner of an enemy structure was explored, it is damaged under fog, and the shroud changes somewhere else
- **THEN** the ghost still shows the intact body

#### Scenario: Folding up under fog
- **WHEN** a ghosted enemy structure starts to fold up for an undeploy
- **THEN** the ghost still shows the body, and the `BUILDUP` clip appears on reveal

#### Scenario: Turret aims under fog
- **WHEN** the turret of a ghosted enemy structure turns to a target
- **THEN** the ghost's turret keeps its last seen yaw, and the current yaw appears on reveal

#### Scenario: Ghost with a turret is cleared
- **WHEN** a ghosted enemy structure was destroyed or sold under fog and its cell becomes visible
- **THEN** the body and the turret are both removed

#### Scenario: Model that loads under fog
- **WHEN** the body of an enemy structure finishes loading while the structure is already fogged
- **THEN** the turret of its ghost stands at rest

#### Scenario: Model that loads with only an edge explored
- **WHEN** the body of an enemy structure finishes loading and only an edge of its foundation was explored, and is fogged
- **THEN** the structure is a ghost at once, and its turret stands at rest

#### Scenario: Structure built under fog
- **WHEN** an enemy structure whose model is already in memory is placed on fogged ground
- **THEN** its ghost, with the turret, stands at the structure
