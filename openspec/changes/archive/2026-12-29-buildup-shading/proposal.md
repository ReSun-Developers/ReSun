# Optional buildup shading (#725)

## Why

The GDI Radar test uses a grainy grey surface while the structure rises, with colour arriving as the dish opens. An artist needs to choose this appearance separately for each structure without baking another set of textures.

## What Changes

A `BUILDUP` entry can carry a `BuildupShading` resource. Its defaults match the radar test. Existing art keeps its authored materials unless the artist opts in.

## Impact

`AnimClipData`, `ArtComponent` and the team colour shader family gain support for this effect. Playback timing, game rules and model files stay unchanged.
