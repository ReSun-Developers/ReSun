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
| `gdi_service_depot` | **New texture** | 4 | lilac floor (C 12, h 290, 10 m2) that exists nowhere else at this size, almost no plates; bands 1-4 px too weak |
| `gdi_silo` | **New texture** | 3 | 69 % grey and 26 % dark pixels, 75 texels/m; only the gold ring reads as GDI paint |
| `gdi_tech_center` | **New texture** | 3 | reddest and darkest paint of the GDI buildings (median L 32, h 77) next to blue-grey steel; only 6 % of the wall is free of painted shadow |
| `gdi_barracks` | Small fixes | 5 | plate layout is right; blurry (71 texels per metre) and olive (L 40, C 16): recolour, double the texture size, calmer steps between plates |
| `gdi_construction_yard` | Small fixes | 1 | broad beams have no plates, seams or wear (rest without detail); floor darker and browner than the other GDI yards |
| `gdi_helipad` | Small fixes | 2 | deck greenish and flat, tower cream L 72 (lightest GDI paint of all) |
| `gdi_kodiak` | Small fixes | 3 | barcode streaks on every side; "steel" is a brown non-metal (metallic 0, L 27) |
| `gdi_power_plant` | Small fixes | 4 | lit range only 36 L (45-75 wanted), bluest metal of GDI (roof C 11, cabinets and insulators C 15); tower tones too close together |
| `gdi_radar` | Small fixes | 5 | shapes, plates and seams are right; colour too grey and dark (C 18, wanted 36): recolour from the palette, more contrast |
| `gdi_refinery` | Small fixes | 2 | round dark chips read as camouflage spots; very saturated orange stripes; density 94 |
| `gdi_upgrade_center` | Small fixes | 2 | orange (h 80) and clean; no dark at all (2 %), needs plate tones and seams on walls |
| `gdi_firestorm_generator` | Fits | 3 | plates, seams and dirt together at medium strength; range 43 L is a little low |
| `gdi_war_factory` | Fits | 1 | closest to its Westwood render, own failures only the grey share; replace its private yard and steel by shared ones |

## GDI walls, defences, add-ons, deployed units

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `gdi_ion_cannon_uplink` | **New texture** | 5 | reads as a wooden barrel (upright planks, h 81); 71 % grey, C95 22; white dish |
| `gdi_pavement` | **New texture** | 7 | blank: contrast 0.2-0.3 L in every band; lightest object of the map (L 59) |
| `gdi_wall` | **New texture** | 5 | 82 % grey (15-66 wanted); mustard inset looks like wooden boards; 77 texels/m although it is the most repeated object |
| `gdi_component_tower` | Small fixes | 2 | too dark for the wall set (L 37, 44-57 wanted); lilac lid |
| `gdi_deployed_sensor_array` | Small fixes | 6 | as mobile_sensor_array |
| `gdi_drop_pod_node` | Small fixes | 3 | same planks; highest 1-2 px contrast of the GDI set, needs a rest area |
| `gdi_firestorm_wall` | Small fixes | 5 | smooth sand frame, no seams; lilac rails |
| `gdi_gate_a` | Small fixes | 2 | slats are pinkish beige and look like wood; no transition between post and slab |
| `gdi_gate_b` | Small fixes | 6 | same paint as gate_a; lit L 33 against 50 comes from orientation only: lift the shadow side in both |
| `gdi_rpg_upgrade` | Small fixes | 2 | 71 texels/m; toy-like: two flat yellows without wear |
| `gdi_sam_upgrade` | Small fixes | 5 | 71 texels/m; pale lid against saturated base, no wear |
| `gdi_seeker_control` | Small fixes | 2 | orange planks: tones good, hue 81 and plank proportions wrong |
| `gdi_vulcan_cannon` | Small fixes | 5 | 71 texels/m; darkest of the three weapons that share one socket (L 36 against 51 and 43) |
| `gdi_sandbags` | Fits | 6 | own material, no conflict |

## Nod buildings

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `nod_missile_silo` | **New texture** | 6 | a pale concrete lid (L 43, 26-40 wanted) with almost no dark plating: does not read as Nod |
| `nod_montauk` | **New texture** | 7 | seven of eight values outside; rust blotches, roughness 0.45 (others 0.65) |
| `nod_pyramid` | **New texture** | 8 | largest dark surface of the map without plates or seams: contrast half of the target in every band; blotches of 1 m and more |
| `nod_silo` | **New texture** | 5 | nearly black disc (L 22), bands a third under target, only the red arms read |
| `nod_temple_of_nod` | **New texture** | 7 | long brown fibres read as bark, not metal; seven of eight values outside |
| `nod_advanced_power_plant` | Small fixes | 1 | as power_plant |
| `nod_construction_yard` | Small fixes | 4 | dark sheet without plates: range 34 L, all bands under target; orange-brown trusses are a one-off |
| `nod_hand_of_nod` | Small fixes | 5 | white broken edge lines alias at sprite scale; sleeve flat |
| `nod_helipad` | Small fixes | 2 | three greys without a system; concrete L 63 beside black deck |
| `nod_power_plant` | Small fixes | 1 | lilac plate C 7 L 57 with yellow stains, olive tower: two hues that no other Nod building has |
| `nod_radar` | Small fixes | 4 | mound too light (L 54), lilac-grey, no red accent (C95 22) |
| `nod_refinery` | Small fixes | 4 | cone flat and brownish; orange field too saturated; all bands under target |
| `nod_stealth_generator` | Small fixes | 4 | glossy ball against camouflage-blotched skirt: two styles in one building; 256 texels/m |
| `nod_tech_center` | Small fixes | 5 | beige-grey dome is concrete or steel, unclear; bands under target |
| `nod_tiberium_waste_facility` | Small fixes | 2 | closest Nod building in contrast; brown stains stronger than on the other yards |
| `nod_war_factory` | Small fixes | 6 | steel the lightest of Nod (L 66), base L 45 against 33 median |

## Nod walls, defences, deployed units

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `nod_deployed_icbm` | **New texture** | 6 | as icbm |
| `nod_deployed_tick_tank` | **New texture** | 6 | as tick_tank; adds an earth mound no other asset has |
| `nod_deployed_artillery` | Small fixes | 5 | as artillery |
| `nod_emp_cannon` | Small fixes | 1 | olive-green skirt (h 97), hardly any red (C95 15) |
| `nod_gate_a` | Small fixes | 2 | pale grey wings L 47 and khaki stripes: a different material from nod_wall |
| `nod_gate_b` | Small fixes | 1 | as gate_a |
| `nod_laser_fence_post` | Small fixes | 2 | light glossy steel (roughness 0.48) and lilac spring |
| `nod_laser_turret` | Small fixes | 3 | flat; 285 texels/m for a small turret; brown-grey gun is a one-off |
| `nod_sam` | Small fixes | 3 | yellow-black border brighter than on any Nod asset (C 35) |
| `nod_wall` | Small fixes | 2 | black (L 24, no red); must share one concrete with nod_gate |
| `nod_laser_fence` | Fits | 4 | mostly glow, own rules |
| `nod_obelisk_of_light` | Fits | 1 | clean dark with soft highlights, only one value outside |

## GDI vehicles

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `gdi_harvester` | **New texture** | 6 | 73 % grey (19-48 wanted): white-grey body without wear beside a clean yellow cab |
| `gdi_harvester_docked` | **New texture** | 5 | as harvester (78 % grey) |
| `gdi_amphibious_apc` | Small fixes | 4 | speckles; dark round hatches look like stains |
| `gdi_disruptor` | Small fixes | 4 | speckles on a large plain deck; team colour the darkest of all (L 45) |
| `gdi_drop_pod` | Small fixes | 6 | dark (L 35) and 45 % grey; blue-green window is a one-off |
| `gdi_hover_mlrs` | Small fixes | 6 | no darks (2 %), range 43 L, medium detail missing |
| `gdi_hunter_seeker` | Small fixes | 6 | 370 texels/m; no medium-size shape (band 4-8 px 1.4), reads as noise |
| `gdi_mammoth_mk2` | Small fixes | 4 | speckles; too few darks (7 %) |
| `gdi_mcv` | Small fixes | 3 | three finishes on one hull (speckles, stripes, clean orange) |
| `gdi_mobile_sensor_array` | Small fixes | 5 | lightest hull (L 69, family 52-58) and cleanest; more seams, wear, darker tone |
| `gdi_titan` | Small fixes | 5 | speckles; Westwood's Titan has few large sharp fields instead |
| `gdi_wolverine` | Small fixes | 6 | speckles replace structure: band 2-4 px 2.9 (4.0-6.6 wanted), range 41 L |
| `gdi_mammoth_tank` | Fits | 4 | best member of the family; darks and 1-4 px bands inside the range |

## Nod vehicles

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `nod_icbm` | **New texture** | 6 | bare tube: bands 1.5-1.6 (2.1-5.3 wanted), range 25 L |
| `nod_tick_tank` | **New texture** | 6 | flattest hull with the icbm: range 23 L (41-69 wanted), bands half of target |
| `nod_artillery` | Small fixes | 4 | flat, but white barrel and red give it shape; needs plate tones |
| `nod_attack_buggy` | Small fixes | 6 | hull too dark and flat (range 26 L); brown tyre treads are good |
| `nod_attack_cycle` | Small fixes | 5 | teal fairing is a one-off; 247 texels/m |
| `nod_devils_tongue` | Small fixes | 3 | hull L 6 black, tracks L 48 khaki: both far outside the family; 99 texels/m |
| `nod_hunter_seeker` | Small fixes | 6 | 357 texels/m, 41 % metal pixels; flat |
| `nod_subterranean_apc` | Small fixes | 3 | shell L 38-50, too light for the family but plates are right |
| `nod_weed_eater` | Small fixes | 4 | hull L 49, family 23-30 |
| `nod_mobile_repair_vehicle` | Fits | 2 | only two values outside; best contrast of the Nod vehicles |
| `nod_stealth_tank` | Fits | 4 | bands nearly inside the range, clear plates |

## Aircraft

| Asset | Verdict | Values outside | What is wrong |
|---|---|---|---|
| `gdi_dropship` | **New texture** | 5 | tiger stripes along the whole hull at 80 texels/m; "steel" L 20 without metal |
| `gdi_orca_fighter` | **New texture** | 5 | darkest GDI aircraft (L 32), olive second paint, 45 % grey, light painted into the colour by normal |
| `gdi_carryall` | Small fixes | 3 | soft folds instead of plates; L 33, C95 35 |
| `gdi_orca_bomber` | Small fixes | 4 | same skin, a little lighter; too grey (39 %) |
| `gdi_orca_transport` | Small fixes | 4 | lit L 42 against 32 for the fighter in the same air group; hazard stripes on four sides |
| `nod_harpy` | Small fixes | 8 | flat: bands 0.9-2.0 (1.5-3.8 wanted); team colour carries all the shape |
| `nod_banshee` | Fits | 4 | only aircraft with sharp plates and gloss; roughness 0.43 should become the glossy-shell value |
