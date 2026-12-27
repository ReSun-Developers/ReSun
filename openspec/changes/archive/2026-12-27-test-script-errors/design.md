# Design

## Which errors count

`Logger._log_error` gets an error type. Only `ERROR_TYPE_SCRIPT` counts, because only a script error ends the running function and so skips assertions.

`push_error()` arrives as `ERROR_TYPE_ERROR`, the same type as the engine's own errors. The code runs on after it, so the assertions still judge the result. It is also how the project reports wrong data, and tests feed wrong data on purpose. Counting it would mean to announce several hundred engine messages that headless runs print, such as `!is_inside_tree()`.

## Expected errors

`expect_script_error(text)` announces one error whose text contains `text`. It is used up by the first match. A missing error fails the test, so a stale announcement is noticed.

## Threads

The engine may call the logger from any thread. The collected errors are behind a mutex, and the runner takes them after each test.

## Runner test

Tests that must fail cannot run inside the suite. `test_runner_script_errors.gd` starts a second runner on `test/fixtures/runner/` with the new `--dir=` argument and reads its TAP output and exit code.
