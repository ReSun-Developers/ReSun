# Design

## Unloading does not wait

In the original, the unloading starts in the same step as the clip, and the harvester waits about 0.75 seconds after its last bale until the reversed clip has ended. The new clip takes 2.4 seconds. Waiting for it would add up to 4.8 seconds to a trip of 14 seconds at the dock.

So the clip runs beside the unloading, at `min(time since the start, time left)`. The time left is known: cargo divided by unload rate. The container is back on the harvester together with the last bale, and a trip takes exactly as long as before. A small load turns the container back half way.

## One container at any time

The clip has no container on its first frame. The harvester changes to the model without one only when the clip can show it, and the clip starts only when the harvester could change. If one of the two is missing, neither happens. The pose is never below 0.04 seconds while the harvester has no container, because the container grows to its size within the first frame of the clip.

`ContainerTransfer` holds this rule. `DockUnloadComponent` calls `end()` from every way in which a docker is lost. The dock host does not emit `docker_undocked` when it closes or leaves the tree, so the start of a sale and the end of the component call it too.

## A posed clip

The clip is not played but set to a share of its length, like the barrier of a gate. So it needs no state of its own, and the damaged model has the same pose at any time.

## Charge

The original's charge clip has 12 frames of 3 ticks: 36 ticks. The charge begins after the rearm time, with a target in range, and is kept when the target changes directly. It is lost when the target is, or the power. `CombatComponent` counts it per fire channel, so it works without any clip. `ArtComponent` fits the clip to the time it is told.
