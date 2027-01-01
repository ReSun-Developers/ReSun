"""Nod's harvester at the refinery, without its container: the shape of gdi_harvester_docked.py in the paint of nod_harvester.py."""
import gdi_harvester_docked as gdi
import nod_harvester
from gdi_harvester_docked import CLIPS, JOINTS, PARTS, shape  # noqa: F401

NAME = "nod_harvester_docked"
FOLDER, ART = "vehicles/nod", "vehicles/nod_harvester_docked_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = gdi.BEVEL, gdi.SHARP


def paint(t, variant):
    nod_harvester.livery(t, gdi.paint_bed)
    gdi.spilt(t)
