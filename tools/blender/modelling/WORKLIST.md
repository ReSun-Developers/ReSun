# Modelling work list

From the audit of all 86 models on 2026-12-29, measured on the code and the exported files, not in the game. **Nothing here is scheduled**: a model is
changed only after `MODELLING.md` is approved. Plates = thin parts laid on a larger face, share of the picture; above 10 % look again. Thinnest = thinnest free rod.

The War Factory is the measure for calm shapes. `gdi_radar`: the code builds an older model than the accepted one in the game; **do not run `make.py` with
`install.py` for it** before its Blender source is written back into the code.

## Rework (1)

| Asset | Plates | Thinnest | What to do |
|---|---|---|---|
| `gdi_barracks` | 23.5 % | 2.2 cm | 118 laid-on plates cover 24 % of the picture and 27 % of the triangles lie in pieces under 6 cm; keep the four blocks, tubes and flag, paint the plates; one steel piece hangs 2 cm in the air |

## Small fixes (41)

| Asset | Plates | Thinnest | What to do |
|---|---|---|---|
| `gdi_amphibious_apc` | 14.7 % | 4.4 cm | Hull and wheels fit; antenna 1.0 cm at the tip and hand rails 2.6 cm disappear at game size |
| `gdi_carryall` | 1.2 % | 1.8 cm | 137 % of the recommendation; landing legs 4 to 6 cm are the thinnest legs of all units |
| `gdi_construction_yard` | 9.1 % | 3.6 cm | Shape fits; 24 roof patches (9 % of the picture) can become paint; crane tractor lamps and tracks from the kit |
| `gdi_deployed_sensor_array` | 21.3 % | 1.6 cm | 29 plates (21 %), dish struts 1.6 cm; must follow the mobile version when that is changed |
| `gdi_drop_pod` | 17.0 % | 1.4 cm | 34 % of the triangles in pieces under 6 cm, bars 1.4 cm |
| `gdi_dropship` | 0 % | 2.4 cm | Nose lamp hangs 6.7 cm in front of the hull; the rest is a model for GDI aircraft (no plates, 7.7 cm chamfers) |
| `gdi_firestorm_wall` | 0 % | 12.0 cm | Fits the grid; the damaged piece has 117 cm2 of coplanar faces |
| `gdi_helipad` | 2.4 % | 2.8 cm | 23 small plates and hatches (2 % of the picture) can be painted; hoses 3.6 cm |
| `gdi_hover_mlrs` | 6.2 % | 3.6 cm | 19 plates on the rocket boxes cover 31 % of the turret; coaming can stay, faces should be painted |
| `gdi_hunter_seeker` | 2.3 % | 1.4 cm | Struts 1.4 cm, tips 0.8 cm; twin of the Nod one although the factions should differ |
| `gdi_kodiak` | 5.9 % | 2.6 cm | 46 plates, most of them hatches and windows for paint; 8 intake slats touch nothing (6.8 cm) |
| `gdi_mammoth_mk2` | 5.5 % | 4.0 cm | About 4,830 triangles with both rail pods, both rocket boxes and chin gun, 193 % of the recommendation; pistons 6 cm; the shape itself fits (thick legs) |
| `gdi_mcv` | 5.7 % | 2.0 cm | 0.74 m2 of hull, dark parts and team strips in one plane (x = +-0.6): flicker; 1,551 triangles leave room for real wheels or tracks |
| `gdi_mobile_sensor_array` | 22.6 % | 5.5 cm | 28 plates (23 %) on hull and mast box: paint them |
| `gdi_orca_bomber` | 6.7 % | 3.0 cm | 132 % of the recommendation; 23 plates and strips at the bomb doors can be painted |
| `gdi_orca_transport` | 13.1 % | 2.0 cm | Guard bars 3 to 4 cm at the nose are the smallest structure of the aircraft; 18 plates; make bars 6 cm or fewer |
| `gdi_radar` | - | - | The model in the game does not come from the code (1,852 against 3,325 triangles): save its source or write it back into assets/gdi_radar.py; masts 1.2 cm at the tip |
| `gdi_service_depot` | 0.7 % | 3.6 cm | 68 % of the crane arm's triangles are bars of 2.6 to 4.5 cm: fewer bars of 6 cm; hood has 16 strips |
| `gdi_titan` | 0.6 % | - | 20 plates on the turret; four antennas and hoses below 4 cm; legs are thick enough (20 to 47 cm) |
| `gdi_upgrade_center` | 6.1 % | 1.6 cm | 13 antennas and wires below 4 cm: keep 3 or 4 thicker ones; 6 % too wide against the sprite; damaged version 0.28 m2 coplanar |
| `nod_advanced_power_plant` | 0 % | 3.2 cm | Loose cable (2.3 cm gap), conduits of 3.2 to 4.8 cm |
| `nod_artillery` | 28.6 % | 4.8 cm | 32 plates cover 29 % of the picture, mostly the sides of the track pods: build tracks from the kit, paint the rest; 0.05 m2 coplanar |
| `nod_attack_buggy` | 4.3 % | 3.2 cm | Front wheels touch nothing (4.7 cm): add an axle; antenna tip 1.0 cm |
| `nod_construction_yard` | 1.5 % | 3.6 cm | 0.11 m2 of team strips in one plane, visible as black triangles; twin of the GDI yard except the round roof (agreed) |
| `nod_deployed_artillery` | 21.4 % | 4.8 cm | 25 plates (21 %); must follow the artillery |
| `nod_devils_tongue` | 0.8 % | 2.0 cm | 130 % of the recommendation, much of it in teeth and links; rods 2.0 cm |
| `nod_harpy` | 6.6 % | 5.2 cm | Rotor 1.5 cm thick, skids 4.8 cm, 31 % of the triangles in pieces under 6 cm |
| `nod_helipad` | 5.4 % | 1.8 cm | Hand rail along the bridge (1.8 to 2.6 cm, 26 pieces) is below one pixel in places: thicker posts or paint |
| `nod_hunter_seeker` | 15.4 % | 1.4 cm | Struts 1.4 cm; twin of the GDI one |
| `nod_icbm` | 8.3 % | 4.2 cm | Tail lamps loose (4.8 cm); 0.07 m2 coplanar at the outrigger legs; clamps 4.2 cm |
| `nod_laser_turret` | 0 % | - | Turret alone 3,014 triangles for 1.8 m, 73 % of it in round parts: fewer rings and segments |
| `nod_missile_silo` | 5.5 % | 3.4 cm | 0.08 m2 coplanar between pad and pit; vent bars 3.4 cm; 12 % wider than the sprite because of the floor |
| `nod_montauk` | 1.5 % | 5.3 cm | Head has no contact with the body (3 cm); 408 pieces, 284 of them fill less than 0.05 % of the picture each |
| `nod_power_plant` | 0 % | 4.4 cm | One loose cable (2.3 cm gap); otherwise 4 volumes make the picture |
| `nod_refinery` | 0.1 % | 3.0 cm | 20 lattice bars of 3.0 cm around the ring: painted band or 4 to 6 thick posts |
| `nod_stealth_tank` | 23.0 % | 2.6 cm | 23 plates (23 %), lids on the four pods can be painted |
| `nod_subterranean_apc` | 13.2 % | - | 20 scale plates (13 %): fewer, thicker scales (6 to 8 cm) or paint |
| `nod_tech_center` | 2.6 % | 3.3 cm | Tower cap touches nothing (3.4 cm); 12 truss bars of 3.3 cm |
| `nod_temple_of_nod` | 1.3 % | 8.0 cm | 1,452 solids, 251 needed for 80 % of the picture: roof ribs as bevelled bands of 10 cm or painted; silhouette and tail fit |
| `nod_wall` | 0 % | - | Shape fits; 0.03 m2 coplanar at the block |
| `nod_weed_eater` | 19.2 % | 4.0 cm | 29 plates (19 %): tank bands and side plates into paint |

## Fits (44)

`gdi_component_tower`, `gdi_disruptor`, `gdi_drop_pod_node`, `gdi_firestorm_generator`, `gdi_gate_a`, `gdi_gate_b`, `gdi_harvester`, `gdi_harvester_docked`, `gdi_ion_cannon_uplink`, `gdi_mammoth_tank`, `gdi_orca_fighter`, `gdi_pavement`, `gdi_power_plant`, `gdi_refinery`, `gdi_rpg_upgrade`, `gdi_sam_upgrade`, `gdi_sandbags`, `gdi_seeker_control`, `gdi_silo`, `gdi_tech_center`, `gdi_vulcan_cannon`, `gdi_wall`, `gdi_war_factory`, `gdi_wolverine`, `nod_attack_cycle`, `nod_banshee`, `nod_deployed_icbm`, `nod_deployed_tick_tank`, `nod_emp_cannon`, `nod_gate_a`, `nod_gate_b`, `nod_hand_of_nod`, `nod_laser_fence`, `nod_laser_fence_post`, `nod_mobile_repair_vehicle`, `nod_obelisk_of_light`, `nod_pyramid`, `nod_radar`, `nod_sam`, `nod_silo`, `nod_stealth_generator`, `nod_tiberium_waste_facility`, `nod_tick_tank`, `nod_war_factory`.
