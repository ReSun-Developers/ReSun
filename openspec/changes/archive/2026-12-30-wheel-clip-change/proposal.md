# Wheels keep their size when the clip changes (#734)

## Why

A clip change blends the old and the new pose by adding bone matrices with weights. For legs that is right: they turn little, and their joints stay closed. A wheel is at a random angle, and the sum of two opposite rotations is nothing. Wheels, rotors and barrels shrank to their axles for up to four ticks.

## What Changes

- The baker finds the parts that turn on through a clip and stores them without their turning. The vertex shader adds it as an angle about the axis, after the blend of the rest.
- A wheel that turns only in the move clip stands where it stopped, and the next move clip goes on from there.
- A part that is at another angle in the new clip catches up during the blend, in the direction in which it turns.

Legs, hulls and scaled parts blend as before.

Not chosen: a blend of quaternions for every bone. It keeps the size, but parts of a limb would come apart at the joints, wheels would turn back half of the time, and it needs a centre per bone all the same.

## Impact

- Code: `PoseBaker.gd`, `UnitClipSet.gd`, `UnitPose.gdshaderinc`.
- The custom data of the instances keeps its layout. Models without turning parts take the same path as before.
