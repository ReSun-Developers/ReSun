# A repeating time trigger repeats (#717)

## Why

A persistent trigger whose only event is the elapsed time fired once and never again. A trigger of standing events fires when they become satisfied together, and the engine did not notice that the restarted countdown makes them unsatisfied. The spec did not say how such a trigger repeats either.

## What Changes

- When a countdown restarts, the events of its trigger count as unsatisfied, so the end of the countdown fires a persistent trigger again.
- The repetitions are exactly the given time apart. They were one tick longer.
- The spec says when a persistent trigger of standing events fires again. Events that stay satisfied do not fire it in every tick, as before. The original fires it in every frame.

One-time and semi-persistent triggers behave as before.

## Impact

- Code: `TriggerEngine.gd`.
