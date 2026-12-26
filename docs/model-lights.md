# Lights in structure models

Extends [`model-authoring-contract.md`](model-authoring-contract.md), which covers geometry, the material,
textures and the team mask.

Use an emission texture for windows, screens and lamps. Add a real light only where it must
light the ground or a neighbour, and at most two per structure. Units cannot have lights: only their
meshes are baked.

## Emission

- Connect the texture to Emission Color on the model's one Principled material. Emission
  Strength is kept on import.
- All emission in the model goes dark when the structure loses power. For a lamp that stays on, make it
  a separate object with the same material whose name starts with `LIGHT_ALWAYS_`.
- A custom shader must declare `instance uniform float emission_scale = 1.0;` and multiply
  `EMISSION` with it. Imported materials need nothing.

## Lights

| Object name | Behaviour |
|---|---|
| `LIGHT_<what>`, e.g. `LIGHT_door` | off while the structure has no power |
| `LIGHT_ALWAYS_<what>`, e.g. `LIGHT_ALWAYS_beacon` | always on, with all child objects |

The game reads the object name, not the light data name. Lights in an animation clip follow the clip's
`requires_power`; `LIGHT_ALWAYS_` works there too.

- Use Point or Spot. Area lights are lost on export. Never export a Sun: it would light the whole map.
- Turn on Custom Distance and set it to the reach in metres (1 m = 1 world unit, a cell is 2). Without it the
  game uses the cap of 8, which is also the maximum.
- In the glTF exporter, turn on Punctual Lights and set Lighting Mode to Unitless. The energy in
  the game is then watts / 12.57, so 12.57 W gives 1. With Standard, lights are 683 times too bright.
- Lights cast no shadows. Do not animate energy in Blender, glTF does not carry it.

## Damaged body

`ArtData.damaged_model_path` is a complete second model with the same origin, its own lights and
its own emission. Leave out the lamps that should be broken.
