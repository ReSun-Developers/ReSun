# Buildup shading

## Decisions

Keep the settings on the clip. Each player gets its own material per source material and shares the imported textures. A dedicated variant of the team colour shader lets ordinary models skip all grain sampling and keeps owner and power changes working.

Read the normalized playhead when the animation mixer applies a pose. This covers forward playback, reverse playback and seeks after a late model load. Idle structures need no extra process callback. Generate grain in UV space so it stays attached to moving surfaces.

## Trade-offs

The effect uses an extra material for each distinct opaque surface material in an enabled clip. It supports the existing opaque model contract. Transparent surfaces, custom shaders and whole-mesh overrides retain their original rendering.
