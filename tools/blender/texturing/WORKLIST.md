# Texture work list

State of 2026-12-29, all 86 models judged against `TEXTURING.md`: **9 fit, 58 need small fixes, 19 need a new texture.** The models themselves stay as they are.
"Values outside" counts how many of the 8 measured values lie outside the range of the originals. All pictures were Blender renders, not the game.

Order of work:

1. Library: palette, one function per material, presets for seams, vents, stripes and dirt, shadow only once.
2. Test in the game on three assets: `gdi_firestorm_generator`, `gdi_titan`, `nod_tick_tank`. Correct the palette and the guide, not the assets.
3. Small fixes, by group, so that a whole group changes at once.
4. New textures. Doing these first would only add more recipes.

"Fits" also gets step 1. The reasons are those of the audit; the verdict on `gdi_radar` and `gdi_barracks` was changed from "new texture" to "small fixes", because their plate layout is right and mostly the colour is wrong.

## GDI buildings

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `gdi_war_factory` | Fits | 1 | closest to its Westwood render, own failures only the grey share; replace its private yard and steel by shared ones |

## GDI vehicles

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `gdi_mcv` | Small fixes | 3 | three finishes on one hull (speckles, stripes, clean orange) |
