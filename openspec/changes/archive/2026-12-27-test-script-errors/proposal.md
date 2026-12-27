# A script error fails the test (#556)

## Why

GDScript ends the running function at a script error. No failed assertion is recorded, so the runner counted the test as passed and nobody saw that the rest of it never ran. A full run on main printed 56 script errors in 38 tests and reported 0 failed. Three more gaps had the same effect: a test without any assertion passed, a suite that does not parse disappeared from the results, and a suite that extends `RefCounted` was missing from the printed results.

## What Changes

- The runner listens to the engine's error stream (`OS.add_logger`) and fails a test for each script error raised while it runs, with the error's text, file and line.
- A test that provokes a script error on purpose announces it with `TestHelper.expect_script_error(text)`.
- A test that ends without an assertion fails.
- A suite that does not parse fails the run.
- `push_error()` and engine errors do not count.
- The tests that were broken by this are fixed. The debug menu of a closed session no longer reacts to the next map.

## Impact

- Code: `test/run_tests.gd`, `test/test_helper.gd`, `scripts/ui/DebugMenu.gd`, and the affected tests.
- Every open branch: a test that raises a script error or asserts nothing now fails.
