"""Mobile Construction Vehicle of Nod: the shape of gdi_mcv.py in the paint that its Construction Yard has, with the sign on the hood.
In the first picture of its buildup the yard shows this very model (nod_construction_yard.SOURCES)."""
import gdi_mcv as mcv
import nod_construction_yard as yard
from gdi_mcv import CLIPS, JOINTS, PARTS, shape  # noqa: F401

NAME = "nod_mcv"
FOLDER, ART = "vehicles/nod", "vehicles/nod_mcv_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = mcv.BEVEL, mcv.SHARP


def paint(t, variant):
    yard.paint_mcv(t)
