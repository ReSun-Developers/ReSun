"""What stands in which sidebar icon. Places and sizes in metres, Blender axes (engine (x, y, z) = Blender (x, -z, y)).

parts: [folder of the model or file.blend#object, place, turn, optional scale]; all parts of a building stand at its middle unless said otherwise.
wall + cells: pieces that depend on their neighbours, one per cell.
frame: picture of the clip that lies on top in the .blend; without it the parts stand as they were modelled.
box: left, right, bottom, top of the model in the picture (0..1), when it shall run out of it.
Addons: `parts` is the host, darker by `dim`; `addon` floats `lift` above `slot`, which lies at `at` in the picture (0..1)."""
import os

MODELS = os.environ.get("RESUN_MODELS", "/mnt/work2/Blender 5/ReSun/Models")


def building(name, *parts):
    return {"parts": [[f"{name}/{p}"] for p in ("body", *parts)]}


def run(*cells):
    return set(cells)


TURBINE = "gdi_power_plant/turbine"
PLANT = [["gdi_power_plant/body"], [TURBINE, (1.06, 0.92, 0.4)]]


def tower_addon(name, turn):
    # The bearing and the gun lift together. Only the gun uses the socket origin.
    slot = (0, 0, 1.28)
    return {
        "parts": [["gdi_component_tower/body"]],
        "addon": [[f"{name}/body", (0, 0, 0), turn], [f"{name}/turret", slot, turn]],
        "slot": slot, "lift": 0.95, "scale": 1.62, "at": (0.5, 0.26),
        "arrow": (0, 0, 0.20), "dim": 0.55,
    }


def center_addon(name, *, scale=1.31, lift=1.0):
    # Keep the front socket and arrow aligned across all three icons.
    slot = (0.86, -1.62, 0.62)
    return building("gdi_upgrade_center", "dish", "tube") | {
        "addon": [[f"{name}/body", slot, 0]], "slot": slot, "lift": lift, "scale": scale,
        "at": (0.50, 0.23), "arrow": (0, 0, 0.12), "dim": 0.22,
    }


def mobile(name, *mounts, backdrop="ground", box=(0.03, 0.97, 0.015, 0.985)):
    # The fronts of the vehicles and aircraft point along +Y in Blender.
    return {
        "parts": [[f"{name}/body", (0, 0, 0), 180]]
                 + [[f"{name}/{part}", pivot, 180] for part, pivot in mounts],
        "backdrop": backdrop,
        "box": box,
    }


def armed(name, pivot, turn=180):
    # Pivots from the art sockets, converted to Blender axes.
    return {"parts": [[f"{name}/body"], [f"{name}/turret", pivot, turn]]}


# Preserve tips of masts, dishes and chimneys in the sidebar.
CLEAR_TOP = {"box": (0.03, 0.97, -0.02, 0.985)}

CAMEOS = {
    "gdi_construction_yard": building("gdi_construction_yard", "crane", "fans") | {"box": (0.01, 1.12, -0.06, 1.10)},
    "gdi_power_plant": {"parts": PLANT},
    "gdi_refinery": building("gdi_refinery", "flame") | {"box": (-0.09, 1.09, 0.035, 1.46)},
    "gdi_barracks": building("gdi_barracks", "flag") | {"box": (0.03, 0.97, 0.02, 1.065)},
    "gdi_war_factory": building("gdi_war_factory", "door") | {"box": (0.02, 1.24, -0.04, 0.95)},
    "gdi_radar": {"parts": [["gdi_radar/gdi_radar_repaint.blend#gdi_radar"], ["gdi_radar/gdi_radar_repaint.blend#gdi_radar_dish"]], "box": (0.03, 0.97, -0.01, 1.23)},
    "gdi_silo": building("gdi_silo", "fill", "glass") | {"box": (0.10, 0.90, 0.06, 0.94)},
    "gdi_service_depot": building("gdi_service_depot", "arm") | {"frame": 48},  # end of "extend": hood open, arm out
    "gdi_helipad": building("gdi_helipad"),
    "gdi_tech_center": building("gdi_tech_center", "arc"),
    "gdi_upgrade_center": building("gdi_upgrade_center", "dish", "tube") | {"box": (-0.02, 1.02, 0.035, 1.29)},
    "gdi_firestorm_generator": building("gdi_firestorm_generator", "plasma"),
    "gdi_emp_cannon": armed("gdi_emp_cannon", (0, 0, 1.56)) | CLEAR_TOP,
    "gdi_component_tower": building("gdi_component_tower") | {"box": (0.22, 0.78, 0.11, 0.89)},
    "gdi_gate_a": building("gdi_gate_a", "barrier"),
    "gdi_gate_b": building("gdi_gate_b", "barrier"),
    # Walls run out of the picture, as in the original.
    "gdi_wall": {"wall": ["gdi_wall/body"], "cells": run((0, 0), (1, 0), (2, 0), (3, 0)), "box": (0.05, 1.52, -0.42, 0.90)},
    "gdi_sandbags": {"wall": ["gdi_sandbags/body"], "cells": run((0, 0), (1, 0), (2, 0), (3, 0)), "box": (0.05, 1.52, -0.42, 0.90)},
    "gdi_firestorm_wall": {"wall": ["gdi_firestorm_wall/body", "gdi_firestorm_wall/field"], "cells": run((-1, 0), (0, 0), (1, 0), (2, 0), (2, -1), (2, -2)), "box": (-0.12, 0.95, -0.20, 1.04)},
    "gdi_pavement": {"wall": ["gdi_pavement/body"], "cells": run((0, 0), (1, 0), (0, 1), (1, 1)), "raise": 0.3, "slab": (-1, -1, 3, 3, 0.3), "box": (0.05, 0.95, 0.0, 1.0), "dim": 0.42},
    "gdi_power_turbine": {"parts": [["gdi_power_plant/body"], [TURBINE, (1.06, 0.92, 0.4)], [TURBINE, (1.05, -1.05, 0.4)]], "addon": [[TURBINE, (-1.05, -1.05, 0.4), 0]], "slot": (-1.05, -1.05, 0.4),
                          "lift": 0.95, "scale": 1.75, "at": (0.27, 0.44), "arrow": (0, 0, 0.16), "dim": 0.6},
    "gdi_vulcan_cannon": tower_addon("gdi_vulcan_cannon", 180),
    "gdi_rpg_upgrade": tower_addon("gdi_rpg_upgrade", 90),
    "gdi_sam_upgrade": tower_addon("gdi_sam_upgrade", 180),
    "gdi_drop_pod_node": center_addon("gdi_drop_pod_node"),
    "gdi_seeker_control": center_addon("gdi_seeker_control"),
    "gdi_ion_cannon_uplink": center_addon("gdi_ion_cannon_uplink", scale=0.92, lift=1.23),

    "gdi_wolverine": mobile("gdi_wolverine", box=(0.03, 0.97, 0.04, 1.14)),
    "gdi_titan": mobile("gdi_titan", ("turret", (0, 0, 1.165)), box=(0.03, 0.97, 0.035, 1.14)),
    "gdi_hover_mlrs": mobile("gdi_hover_mlrs", ("turret", (0, 0.5, 0.545)), box=(0.03, 0.97, 0.04, 1.12)),
    "gdi_mammoth_mk2": mobile(
        "gdi_mammoth_mk2",
        ("rocket", (0.915, 1.27, 2.135)), ("rocket", (-0.915, 1.27, 2.135)),
        ("chaingun", (0, -1.48, 1.12)),
        ("rail", (0.955, 0.62, 1.89)), ("rail", (-0.955, 0.62, 1.89)),
        box=(0.03, 0.97, 0.025, 1.055),
    ),
    "gdi_amphibious_apc": mobile("gdi_amphibious_apc", box=(0.03, 0.97, 0.065, 1.035)),
    "gdi_orca_fighter": mobile("gdi_orca_fighter", backdrop="clouds", box=(0.06, 0.94, 0.055, 0.945)),
    "gdi_orca_bomber": mobile("gdi_orca_bomber", backdrop="clouds", box=(0.06, 0.94, 0.055, 0.945)),
    "gdi_orca_transport": mobile("gdi_orca_transport", backdrop="clouds"),
    "gdi_carryall": mobile("gdi_carryall", backdrop="clouds"),
    "gdi_dropship": mobile("gdi_dropship", backdrop="clouds"),
    # An orthographic camera needs smaller copies to suggest distant wingmen.
    "gdi_drop_pod": {
        "frame": 10,  # Falling pose in the fire clip, with glass shut and airbrakes open.
        "backdrop": "grid", "box": (0.025, 0.975, 0.005, 0.985),
        "parts": [
            ["gdi_drop_pod/body", (0, 0, 0), 165],
            ["gdi_drop_pod/body", (-1.74, 0.64, -0.18), 165, 0.46],
            ["gdi_drop_pod/body", (-0.64, 1.76, -0.22), 168, 0.50],
        ],
    },
    "gdi_hunter_seeker_special": mobile("gdi_hunter_seeker", backdrop="grid", box=(-0.025, 0.685, -0.07, 0.90)),
    "gdi_firestorm_defense": building("gdi_firestorm_generator", "plasma") | {
        "backdrop": "grid", "box": (0.06, 0.94, -0.10, 1.14),
        "plasma_well": (1.03, 0.085, 1.63),  # center X, above the pad, crater radius
    },
    "gdi_hunter_seeker": mobile("gdi_hunter_seeker", box=(0.12, 0.88, 0.10, 0.90)),

    "nod_construction_yard": building("nod_construction_yard", "crane", "fans") | CLEAR_TOP,
    "nod_power_plant": building("nod_power_plant") | CLEAR_TOP,
    "nod_advanced_power_plant": building("nod_advanced_power_plant"),
    "nod_hand_of_nod": building("nod_hand_of_nod"),
    "nod_refinery": building("nod_refinery", "flame") | {"box": (0.02, 0.98, 0.01, 1.18)},
    "nod_war_factory": building("nod_war_factory", "door", "vents") | CLEAR_TOP,
    "nod_radar": building("nod_radar", "dish") | CLEAR_TOP,
    "nod_helipad": building("nod_helipad") | CLEAR_TOP,
    "nod_silo": building("nod_silo", "fill", "glass") | {"box": (0.03, 0.97, -0.07, 0.97)},
    "nod_gate_a": building("nod_gate_a", "barrier"),
    "nod_gate_b": building("nod_gate_b", "barrier"),
    "nod_laser_turret": armed("nod_laser_turret", (0, 0, 1.24)) | {"box": (0.03, 0.97, 0.005, 0.875)},
    "nod_sam": armed("nod_sam", (-0.14, 0.03, 0.36)) | {"box": (0.065, 0.935, 0.055, 0.945)},
    "nod_emp_cannon": armed("nod_emp_cannon", (0, 0, 1.56)) | CLEAR_TOP,
    "nod_obelisk_of_light": building("nod_obelisk_of_light") | {"box": (0.08, 0.92, 0.04, 0.93)},
    "nod_tech_center": building("nod_tech_center", "wing_lamp"),
    "nod_missile_silo": building("nod_missile_silo", "doors"),
    "nod_tiberium_waste_facility": building("nod_tiberium_waste_facility", "waste") | {"box": (0.005, 0.995, 0.0, 1.01)},
    "nod_temple_of_nod": building("nod_temple_of_nod", "beacon") | {"box": (0.03, 0.97, 0.035, 0.995)},
    "nod_stealth_generator": building("nod_stealth_generator"),
    "nod_wall": {"wall": ["nod_wall/body"], "cells": run((0, 0), (1, 0), (2, 0), (3, 0)), "box": (0.05, 1.52, -0.42, 0.90)},
    "nod_laser_fence": {"wall": ["nod_laser_fence/body", "nod_laser_fence/beams"], "cells": run((0, 0), (1, 0), (2, 0), (3, 0)), "box": (-0.13, 1.13, -0.07, 1.07)},
    "nod_laser_fence_post": {"wall": ["nod_laser_fence_post/body"], "cells": run((0, 0)), "parts": [["nod_laser_fence_post/energy"]], "frame": 4} | CLEAR_TOP,
    "nod_pyramid": building("nod_pyramid"),
    "nod_montauk": building("nod_montauk"),
    "nod_deployed_artillery": armed("nod_deployed_artillery", (0, -0.57, 1.834)) | CLEAR_TOP | {"above_ground": True},
    "nod_deployed_icbm": building("nod_deployed_icbm") | CLEAR_TOP,
    "nod_deployed_sensor_array": building("nod_deployed_sensor_array") | CLEAR_TOP,
    "nod_deployed_tick_tank": armed("nod_deployed_tick_tank", (0.39, 0, 0.745)) | CLEAR_TOP | {"above_ground": True},
    "nod_attack_buggy": mobile("nod_attack_buggy"),
    "nod_attack_cycle": mobile("nod_attack_cycle", box=(0.06, 0.94, 0.075, 0.925)),
    "nod_harvester": mobile("nod_harvester"),
    "nod_harvester_docked": mobile("nod_harvester_docked"),
    "nod_mcv": mobile("nod_mcv"),
    "nod_tick_tank": {"parts": [["nod_tick_tank/body", (0, 0, 0), 180], ["nod_tick_tank/turret", (0, -0.40, 0.615), 180]], "box": (0.085, 0.915, 0.075, 0.925)},
    "nod_artillery": {"parts": [["nod_artillery/body", (0, 0, 0), 172]], "box": (0.03, 0.97, 0.005, 0.995)},
    "nod_devils_tongue": mobile("nod_devils_tongue"),
    "nod_stealth_tank": mobile("nod_stealth_tank"),
    "nod_weed_eater": mobile("nod_weed_eater", box=(0.06, 0.94, 0.055, 0.945)),
    "nod_subterranean_apc": mobile("nod_subterranean_apc", box=(0.065, 0.935, 0.05, 0.95)),
    "nod_icbm": mobile("nod_icbm"),
    "nod_hunter_seeker_special": mobile("nod_hunter_seeker", backdrop="grid", box=(-0.025, 0.685, -0.07, 0.90)),
    "nod_hunter_seeker": mobile("nod_hunter_seeker", box=(0.12, 0.88, 0.10, 0.90)),
    "nod_mobile_repair_vehicle": mobile("nod_mobile_repair_vehicle"),
    "nod_mobile_sensor_array": mobile("nod_mobile_sensor_array"),
    "nod_harpy": mobile("nod_harpy", backdrop="clouds", box=(0.065, 0.935, 0.055, 0.945)),
    "nod_banshee": mobile("nod_banshee", backdrop="clouds", box=(0.065, 0.935, 0.055, 0.945)),
}
