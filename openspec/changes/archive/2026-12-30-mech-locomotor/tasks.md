## Implementation
- [x] Add `Locomotor.steps_to_turn` and the `Mech` locomotor, and give it to the three walkers.
- [x] Walk in straight legs at one speed and turn on the spot at corners.
- [x] Count turns to aim as motion, without twitching.
- [x] Update the glossary, the model authoring contract and the research notes.

## Verification
- [x] Distance per tick, corners, turns to aim, small and steady corrections, a lost target, a taken cell, slopes, and tracked units beside them.
- [x] A walker that turns, stops and turns again goes on with its step, checked with the real shader source.
- [x] The tests of the changed behaviour fail on the old code.
