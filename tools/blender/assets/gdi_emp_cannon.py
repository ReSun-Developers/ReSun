"""GDI EMP Cannon (NAPULS). Both sides use the same gun and folding skirt.
The front plate carries a round eagle badge and the armour has a warmer olive finish.
"""
import math

import nod_emp_cannon as cannon

NAME = "gdi_emp_cannon"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_emp_cannon_art.tres"
SIZE = 2048
VARIANTS, PARTS, SOCKETS = cannon.VARIANTS, cannon.PARTS, cannon.SOCKETS
AO_IN_COLOUR, BEVEL, SHARP = cannon.AO_IN_COLOUR, cannon.BEVEL, cannon.SHARP
SOURCES = [(NAME, *source[1:]) for source in cannon.SOURCES]
buildup = cannon.buildup

# Badge outline in the same 100-unit square as the Nod shield.
DISC = tuple((50 + 50 * math.cos(i * math.tau / 16), 50 + 50 * math.sin(i * math.tau / 16)) for i in range(16))


def shape(b, variant):
    cannon.shape(b, variant, badge=DISC)


def eagle(t, s, u, v):
    import materials as m
    from paint_lib import gdi_emblem, mix, stamp

    m.coat(t, s, "machinery", -5)
    t.ao[s] = 1
    fields = stamp(gdi_emblem(), (u - 0.5) / 0.91 + 0.5, (v - 0.5) / 0.91 + 0.5)
    t.col[s] = mix(t.col[s], m.shade(m.P["gdi_pale"][None], 8)[0], fields)
    t.rough[s] = 0.78


def paint(t, variant):
    import materials as m

    cannon.paint(t, variant, badge=eagle)
    if variant == "turret":
        m.retint(t, t["cheek cheek2"], to=(89, 17), w=0.75)
        return
    m.retint(t, t["leaf leaf2 front hood"], to=(89, 22), w=0.72)
    m.darken(t, t["team"], -8)
