extends Node

# The runner judges the cases in test/fixtures/runner/ in a process of its own,
# because a test that fails on purpose cannot run inside this suite.

const CASES_DIR := "res://test/fixtures/runner/"
const BROKEN_DIR := "user://runner_broken_suite/"


func test_script_errors_decide_the_result() -> void:
    var output: Array = []
    var exit_code := _run(CASES_DIR, output)
    var log_text: String = output[0]

    TestHelper.assert_eq(exit_code, 1, "a run with script errors exits with 1")
    var cases: GDScript = load(CASES_DIR + "test_runner_cases.gd")
    var judged := 0
    for method in cases.get_script_method_list():
        var case_name: String = method["name"]
        if case_name.begins_with("test_fails_"):
            TestHelper.assert_true(_has_result(log_text, "not ok", case_name), case_name)
        elif case_name.begins_with("test_passes_"):
            TestHelper.assert_true(_has_result(log_text, "ok", case_name), case_name)
        else:
            continue
        judged += 1
    TestHelper.assert_eq(judged, 9, "every case has a verdict")
    TestHelper.assert_true(
        log_text.contains(
            (
                "message: 'script error: Cannot call method ''get_name'' on a null value."
                + " (res://test/fixtures/runner/test_runner_cases.gd:10)'"
            )
        ),
        "the failure gives the error's text, file and line"
    )
    TestHelper.assert_true(
        log_text.contains("message: 'the test ran no assertion'"), "an empty test says why it fails"
    )


func test_unparsable_suite_fails_the_run() -> void:
    DirAccess.make_dir_recursive_absolute(BROKEN_DIR)
    var path := BROKEN_DIR + "test_broken.gd"
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string("extends RefCounted\n\n\nfunc test_x() -> void:\n    nonsense(\n")
    file.close()
    var output: Array = []
    var exit_code := _run(BROKEN_DIR, output)
    DirAccess.remove_absolute(path)
    DirAccess.remove_absolute(BROKEN_DIR)

    TestHelper.assert_eq(exit_code, 1, "a suite that does not parse fails the run")
    TestHelper.assert_true(output[0].contains("Cannot load " + path), "the suite is named")


func _run(dir: String, output: Array) -> int:
    return (
        OS
        . execute(
            OS.get_executable_path(),
            [
                "--headless",
                "--path",
                ProjectSettings.globalize_path("res://"),
                "-s",
                "res://test/run_tests.gd",
                "--",
                "--tap",
                "--dir=" + dir,
            ],
            output
        )
    )


func _has_result(log_text: String, status: String, case_name: String) -> bool:
    var pattern := "(?m)^    %s \\d+ - %s$" % [status, case_name]
    return RegEx.create_from_string(pattern).search(log_text) != null
