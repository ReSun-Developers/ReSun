# Walls and fences join their neighbours (#581)

## Why

A wall cell always shows the same model. A line of walls has gaps, corners do not close, and gates and towers do not connect.

## What Changes

- `ArtData.connects_to` names the art ids a wall joins on its four sides. The wall's model consists of pieces, and each piece says in its name with which neighbours it shows.
- Building, selling or destroying something updates the walls next to it, and only those.
- The placement previews and the map editor show the joined shape. A fog ghost keeps the shape that was last seen.
- The GDI wall and the Nod wall each join their two gates and the component tower. The laser fence and its posts join only each other.

## Capabilities

### New Capabilities

- `wall-connections`: what joins what, when a wall changes its shape, and the format of the model pieces.

## Impact

- Code: new `WallConnections.gd`; a hook in `ArtComponent`; one line in each of the three placement previews and in the two places where the map editor creates entities.
- Data: `connects_to` in the art of the GDI wall, the Nod wall, the laser fence and its post.
- Out of scope: pavement (a change of the terrain), wall models, filling the gap to the next wall, placing a gate or tower over a wall, damage that spreads along a wall.
