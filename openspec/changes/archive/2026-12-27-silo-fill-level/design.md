# Design

The original keeps Tiberium per building and shows four stages. Here the storage belongs to the player, so there is one level for all silos, and the clip can show any value.

The level could be written by `EconomyManager` into every silo. Instead each silo listens to the signals that exist: credits, buildings of a player, owner of the structure. A signal only wakes the component. It reads the level once in the next frame, however many signals came, and sleeps again when the clip has arrived. So a harvester that unloads causes work only while it unloads.

The pose, the damaged model and the refusal of `play_clip` come from the posed clips of #583.
