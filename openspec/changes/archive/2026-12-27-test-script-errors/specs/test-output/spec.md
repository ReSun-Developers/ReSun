## ADDED Requirements

### Requirement: Script errors fail the test
The runner SHALL fail a `test_*` method for every script error raised while it runs, whether in the test or in code it calls, and SHALL report the error's text, file and line. This SHALL hold in headless runs and in every output format. Errors reported with `push_error()`, warnings, and engine errors SHALL NOT fail a test, because the code runs on after them.

#### Scenario: Error after a passed assertion
- **WHEN** a test passes one assertion and then hits a script error
- **THEN** the test is reported FAIL with the error's text, file and line, and the run exits with a non-zero code

#### Scenario: Error in called code
- **WHEN** a function called by the test hits a script error and the test runs to its end
- **THEN** the test is reported FAIL

#### Scenario: Pushed error
- **WHEN** a test makes the code call `push_error()` and all assertions pass
- **THEN** the test is reported PASS

### Requirement: Expected script errors are announced
`TestHelper.expect_script_error(text)` SHALL announce one script error whose text contains `text`. An announced error SHALL count as a passed assertion. An announced error that does not occur SHALL fail the test.

#### Scenario: Announced error occurs
- **WHEN** a test announces a script error and raises it once
- **THEN** the test is reported PASS

#### Scenario: Other or further errors
- **WHEN** a test announces one script error and raises a different one, or the same one twice
- **THEN** the test is reported FAIL

#### Scenario: Announced error is missing
- **WHEN** a test announces a script error and none is raised
- **THEN** the test is reported FAIL

### Requirement: Tests and suites that check nothing fail
The runner SHALL fail a `test_*` method that ends without an assertion. A test file that cannot be loaded or parsed SHALL fail the run and SHALL be named in the output.

#### Scenario: No assertion
- **WHEN** a test method ends without an assertion
- **THEN** it is reported FAIL with that reason

#### Scenario: File does not parse
- **WHEN** a test file has a parse error
- **THEN** the run names the file and exits with a non-zero code
