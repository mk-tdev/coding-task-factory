"""Standalone standard-library test driver copied into the grading container.

It emits top-level test outcomes, including subtest diagnostics, without parsing
human-readable unittest output. This file must not import the host application.
"""

import argparse
import json
import os
from pathlib import Path
import runpy
import sys
import types
import unittest


def test_id(test):
    return ".".join(test.id().split(".")[-2:])


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


class ReportingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = {}

    def startTest(self, test):
        super().startTest(test)
        self.records[test_id(test)] = {"test_id": test_id(test), "status": "passed", "diagnostics": []}

    def note(self, test, status, err=None, message=None):
        record = self.records[test_id(test)]
        priority = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}
        if priority[status] >= priority[record["status"]]:
            record["status"] = status
        if err:
            record["diagnostics"].append({"exception_type": err[0].__name__, "message": str(err[1])})
        elif message is not None:
            record["diagnostics"].append({"exception_type": "TestDisposition", "message": message})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.note(test, "failed", err)

    def addError(self, test, err):
        super().addError(test, err)
        self.note(test, "error", err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.note(test, "skipped", message=reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.note(test, "skipped", err)

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.note(test, "failed", message="unexpected success of an expected-failure test")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err:
            self.note(test, "failed" if issubclass(err[0], test.failureException) else "error", err)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--report", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--discover")
    group.add_argument("--file")
    args = parser.parse_args()
    repo = Path(args.repo)
    sys.path.insert(0, str(repo))
    os.environ["TASK_FACTORY_FIXTURE_REPO"] = str(repo)
    os.environ["TASK_FACTORY_REPO"] = str(repo)
    report = {"version": 1, "discovered": 0, "tests": [], "discovery_error": None}
    code = 2
    try:
        loader = unittest.TestLoader()
        if args.discover:
            suite = loader.discover(str(repo / args.discover))
        else:
            module = types.ModuleType("fixture_checks")
            module.__dict__.update(runpy.run_path(args.file, run_name="fixture_checks"))
            suite = loader.loadTestsFromModule(module)
        inventory = [test_id(test) for test in flatten(suite)]
        if loader.errors:
            raise ValueError("test discovery failed: " + "\n".join(loader.errors))
        if len(inventory) != len(set(inventory)):
            raise ValueError("duplicate canonical test IDs")
        report["discovered"] = len(inventory)
        result = unittest.TextTestRunner(verbosity=2, resultclass=ReportingResult).run(suite)
        report["tests"] = list(result.records.values())
        if len(result.records) != len(inventory):
            raise ValueError("not all discovered tests ran")
        code = 0 if result.wasSuccessful() else 1
    except Exception as exc:
        report["discovery_error"] = f"{type(exc).__name__}: {exc}"
    destination = Path(args.report)
    destination.write_text(json.dumps(report, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
