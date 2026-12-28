# A change of a variable restarts the countdown (#721)

## Why

The spec said that an elapsed-time countdown restarts "on a linked variable change", as in the original. The engine did not do it. A trigger with "10 seconds" and "variable is set" fired at once when the variable was set later than that, and not 10 seconds after it. The spec did not say what counts as a change either.

## What Changes

- A change of a global variable, or of a local one of the trigger's owner, starts the elapsed time again of every enabled trigger with a set or a clear event for it.
- Setting the value that it already has is no change, as in the original.

One-time triggers are affected as well. No mission of the game has triggers yet.

## Impact

- Code: `TriggerEngine.gd`.
