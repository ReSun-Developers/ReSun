"""What stands in which sidebar icon. Places and sizes in metres, Blender axes (engine (x, y, z) = Blender (x, -z, y)).

parts: [folder of the model or file.blend#object, place, turn]; all parts of a building stand at its middle unless said otherwise.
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
    return {"parts": [["gdi_component_tower/body"]], "addon": [[f"{name}/turret", (0, 0, 1.28), turn]], "slot": (0, 0, 1.28), "lift": 0.95, "scale": 1.85, "at": (0.5, 0.27),
            "arrow": (0, 0, 0.26), "dim": 0.7}


def center_addon(name, *, scale=1.31, lift=1.0):
    # Keep the front socket and arrow aligned across all three icons.
    slot = (0.86, -1.62, 0.62)
    return building("gdi_upgrade_center", "dish", "tube") | {
        "addon": [[f"{name}/body", slot, 0]], "slot": slot, "lift": lift, "scale": scale,
        "at": (0.50, 0.23), "arrow": (0, 0, 0.12), "dim": 0.22,
    }


CAMEOS = {
    "gdi_construction_yard": building("gdi_construction_yard", "crane", "fans") | {"box": (0.01, 1.12, -0.06, 1.10)},
    "nod_construction_yard": building("nod_construction_yard", "crane", "fans") | {"box": (0.01, 1.12, -0.06, 1.10)},
    "gdi_power_plant": {"parts": PLANT},
    "gdi_refinery": building("gdi_refinery", "flame"),
    "gdi_barracks": building("gdi_barracks", "flag"),
    "gdi_war_factory": building("gdi_war_factory", "door") | {"box": (0.02, 1.24, -0.04, 0.95)},
    "gdi_radar": {"parts": [["gdi_radar/gdi_radar_textured.blend#gdi_radar"], ["gdi_radar/gdi_radar_textured.blend#gdi_radar_dish"]], "box": (0.03, 0.97, -0.04, 1.22)},
    "gdi_silo": building("gdi_silo", "fill", "glass"),
    "gdi_service_depot": building("gdi_service_depot", "arm") | {"frame": 48},  # end of "extend": hood open, arm out
    "gdi_helipad": building("gdi_helipad"),
    "gdi_tech_center": building("gdi_tech_center", "arc"),
    "gdi_upgrade_center": building("gdi_upgrade_center", "dish", "tube") | {"box": (0.03, 0.97, -0.02, 0.99)},
    "gdi_firestorm_generator": building("gdi_firestorm_generator", "plasma"),
    "gdi_component_tower": building("gdi_component_tower") | {"box": (0.2, 0.8, 0.08, 0.92)},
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
    "gdi_rpg_upgrade": tower_addon("gdi_rpg_upgrade", -90),
    "gdi_sam_upgrade": tower_addon("gdi_sam_upgrade", 180),
    "gdi_drop_pod_node": center_addon("gdi_drop_pod_node"),
    "gdi_seeker_control": center_addon("gdi_seeker_control"),
    "gdi_ion_cannon_uplink": center_addon("gdi_ion_cannon_uplink", scale=0.92, lift=1.23),
}
