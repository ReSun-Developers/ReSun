"""Nod gate, 1x3 cells, along Y (NAGATE_B): nod_gate_a turned by a right angle."""
import nod_gate_a as gate

NAME = "nod_gate_b"
FOLDER, ART = gate.FOLDER, "structures/nod/nod_gate_b_art.tres"
SIZE, VARIANTS, PARTS, LOOPS = gate.SIZE, gate.VARIANTS, gate.PARTS, gate.LOOPS
AO_IN_COLOUR = gate.AO_IN_COLOUR
NEXT_ROLE = gate.NEXT_ROLE


def shape(b, variant):
    with b.at(rot=(0, 0, -90)):
        gate.shape(b, variant)


def paint(t, variant):
    # In the axes of the other gate.
    t.p[:, :2] = t.p[:, 1::-1] * (-1, 1)
    t.n[:, :2] = t.n[:, 1::-1] * (-1, 1)
    gate.paint(t, variant, shaded=True)
