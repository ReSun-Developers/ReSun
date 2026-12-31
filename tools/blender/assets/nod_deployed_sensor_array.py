"""Deployed Sensor Array of Nod: the shape, clips and damage of gdi_deployed_sensor_array.py in the paint of nod_mobile_sensor_array.py.

Needs an art file of its own in the game (see ART): NOD_DEPLOYED_SENSOR_ARRAY used GDI's."""
import gdi_deployed_sensor_array as gdi
from gdi_deployed_sensor_array import CHASE, PARTS, VARIANTS, buildup, lights, shape  # noqa: F401

NAME = "nod_deployed_sensor_array"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_sensor_array_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = gdi.BEVEL, gdi.SHARP


def paint(t, variant):
    import materials as m
    import nod_mobile_sensor_array as vehicle

    m.edge_distance(t)  # in the true axes, before they change
    real = gdi.lay_down(t)
    vehicle.livery(t, lambda t: gdi.paint_dish(t, real, ("steel_dark", -14), ("machinery", -4)))
    if variant == "damaged":
        gdi.wounded(t, real)
        m.darken(t, t["torn"], -14)  # bare edges, or the holes do not read on dark steel
        gdi.deep(t, real)
