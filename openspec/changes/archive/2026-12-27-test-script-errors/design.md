# Design

## Which errors count

`Logger._log_error` gets an error type. `ERROR_TYPE_SCRIPT` counts, because a script error ends the running function and so skips assertions.

`push_error()` arrives as `ERROR_TYPE_ERROR`, the same type as the engine's own errors. The code runs on after it, so the assertions still judge the result. It is also how the project reports wrong data, and tests feed wrong data on purpose. Counting it would mean to announce several hundred engine messages that headless runs print, such as `!is_inside_tree()`.

One engine message counts: "Error calling ...". The engine prints it when a signal handler or another callable cannot be called at all, so the handler's code never runs.

## Expected errors

`expect_script_error(text)` announces one error whose text contains `text`. It is used up by the first match. A missing error fails the test, so a stale announcement is noticed.

## Threads

The engine may call the logger from any thread. The collected errors are behind a mutex, and the runner takes them after each test.

After an endless recursion the engine has no stack left to call the logger. It does report "Stack underflow" while the frames unwind, so the runner takes that as the sign of an overflow.

## Errors outside the tests

All tests run in one frame. Deferred calls and queued deletions of the tests run when it ends, so the runner takes stock in a deferred call of its own, which comes after them. It is the last frame: `_process()` of nodes that tests leave behind never runs. Until the result is known the exit code is 1.

## Runner test

Tests that must fail cannot run inside the suite. `test_runner_script_errors.gd` starts a second runner on `test/fixtures/runner/` with the new `--dir=` argument and reads its TAP output and exit code.
