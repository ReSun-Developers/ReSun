# Default lighting: colours and shadows (#663)

## Why

The game looks washed out and at the same time harsh. The Filmic tone curve with its white point at 1.0 lifts the middle: a grey painted 128 shows as 172 on a lit top face. Walls facing +X get 14 % of the light on top, cast shadows keep 31 %. SDFGI on High and Ultra changes no pixel, because the camera is 300 units from the ground and SDFGI ends at 204.8, but it costs about 0.4 ms.

## What Changes

- The look lives in the environment and sun scenes: Reinhard with white point 1.5 and exposure 1.3, colour strength 1.17, more light from the sky, sun energy 0.95, shadow strength 0.78, no SDFGI.
- Presets have the same tone curve, exposure and GI (off) and differ in cost only.
- The setting Exposure multiplies the exposure of the scene, so 1.0 is the standard look.
- Settings files from before are carried over once: tone curve and GI that are still the old default of the stored preset become the new one, values chosen by the player stay.
- The lighting controls of the debug menu start from the values of the scene. Ambient Light sets the energy of the sky, because the ambient light comes from there; Shadow Strength no longer changes the blur.

The engine applies `background_energy_multiplier` twice to light from a sky: when it renders the sky's radiance map and again in the scene shader. The experiment behind #663 raised it from 0.8 to 1.15 in the running game, after the map was rendered, which gives 0.8 x 1.15 = 0.92. The scene therefore has 0.92, not 1.15. It is stored as `energy_multiplier` of the sky material, which counts once and renders the sky again when it changes, so a value found with the debug slider looks the same when a scene stores it. `background_energy_multiplier` stays 1.0.

## Impact

- Scenes: `DefaultWorldEnvironment01.tscn`, `DefaultSunLight01.tscn`, `DebugMenu.tscn` (slider steps). Maps, Map Editor and Asset Browser all use them.
- Code: `GraphicsSettings.gd`, `LightingControls.gd`.
- Tests: `test_graphics_settings.gd`, `test_lighting_controls.gd`, `test_options_view.gd`.
