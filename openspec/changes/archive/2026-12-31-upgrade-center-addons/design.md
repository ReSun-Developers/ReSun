# Design

The base game scans only its own entity directory. Put the Drop Pod Node entity under `games/fs/entities/` so a Firestorm definition can layer it over Tiberian Sun. All three use the existing GDI art directory. Use `buildable = false` for the production gate and retain the original tech level, cost, drain and required buildings.

Pass health and power from the existing visual refresh on the host. A host without a damaged body still has a health state. Keep the two upgrade models under the same node so team colour, lights, placement, and fog freezing apply to both. Pause hidden players and resume the visible one only while online.
