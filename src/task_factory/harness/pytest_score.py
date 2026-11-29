"""Strict fractional grading for the native pytest submission interface."""


def checked(report, expected):
    if report.get("version") != 1 or report.get("discovery_error") is not None:
        raise ValueError("invalid or crashed test execution")
    tests = report["tests"]
    identities = [test["test_id"] for test in tests]
    if (not identities or report["discovered"] != len(tests) or len(set(identities)) != len(tests)
            or sorted(identities) != sorted(expected)):
        raise ValueError("missing, duplicate or changed test inventory")
    if any(test["status"] not in ("passed", "failed", "error", "skipped") for test in tests):
        raise ValueError("invalid test disposition")
    return {test["test_id"]: test["status"] for test in tests}


def score_reports(regression, requirements, inventory):
    original = checked(regression, inventory["inventories"]["regression"])
    if {key for key, status in original.items() if status == "skipped"} != set(inventory["regression_skips"]):
        raise ValueError("original skip dispositions changed")
    if any(status in ("failed", "error") for status in original.values()):
        return 0.0
    feature = checked(requirements, inventory["inventories"]["requirements"])
    if any(status == "skipped" for status in feature.values()):
        raise ValueError("feature checks cannot be skipped")
    gaps = set(inventory["fail_to_pass"])
    compatibility = set(feature) - gaps
    if not gaps or not gaps <= set(feature) or compatibility != set(inventory["pass_to_pass"]) - set(original):
        raise ValueError("grading inventories do not partition all feature checks")
    if any(feature[key] != "passed" for key in compatibility):
        return 0.0
    return sum(feature[key] == "passed" for key in gaps) / len(gaps)
