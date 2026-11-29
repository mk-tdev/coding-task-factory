"""Native pytest reporting, with an offline editable install in a disposable venv.

Executed only inside the factory/Harbor container, never imported on the host.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--installed", action="store_true")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--discover")
    group.add_argument("--file")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    report = {"version": 1, "discovered": 0, "tests": [], "discovery_error": None}
    code = 2
    try:
        if not args.installed and os.environ.get("TASK_FACTORY_PYTEST_READY") != "1":
            target = Path("/work/venv")
            venv.EnvBuilder(with_pip=True, system_site_packages=True, symlinks=True).create(target)
            python = str(target / "bin/python")
            env = {**os.environ, "PIP_NO_INDEX": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
            subprocess.run([python, "-m", "pip", "install", "--no-deps", "--no-build-isolation", "-e", str(repo)],
                           check=True, timeout=45, cwd=repo, env=env)
            env["TASK_FACTORY_PYTEST_READY"] = "1"
            os.execve(python, [python, "-I", str(Path(__file__).resolve()), *sys.argv[1:]], env)
        sys.path.insert(0, str(repo / "src"))
        sys.path.insert(0, str(repo))
        os.environ.update(TASK_FACTORY_REPO=str(repo), TASK_FACTORY_FIXTURE_REPO=str(repo),
                          PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        import pytest

        records = {}
        selected = []
        discovery_errors = []

        def identity(nodeid):
            if args.file:
                return Path(args.file).name + "::" + nodeid.split("::", 1)[1] if "::" in nodeid else nodeid
            return nodeid

        class Reporter:
            def pytest_collection_finish(self, session):
                selected.extend(identity(item.nodeid) for item in session.items)

            def pytest_collectreport(self, report):
                if report.failed:
                    discovery_errors.append(str(report.longrepr))

            @pytest.hookimpl(hookwrapper=True)
            def pytest_runtest_makereport(self, item, call):
                result = yield
                outcome = result.get_result()
                key = identity(item.nodeid)
                record = records.setdefault(key, {"test_id": key, "status": "passed", "diagnostics": []})
                status = "passed"
                if outcome.failed:
                    status = "failed" if outcome.when == "call" else "error"
                elif outcome.skipped:
                    status = "skipped"
                elif hasattr(outcome, "wasxfail"):
                    status = "failed"
                rank = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}
                if rank[status] >= rank[record["status"]]:
                    record["status"] = status
                if status != "passed":
                    record["diagnostics"].append({
                        "exception_type": call.excinfo.type.__name__ if call.excinfo else "TestDisposition",
                        "message": str(call.excinfo.value) if call.excinfo else str(outcome.longrepr),
                    })

        target = args.file or str(repo / args.discover)
        code = int(pytest.main(["--rootdir", str(repo), "-q", "--tb=short", "-p", "no:cacheprovider",
                               "--basetemp", "/tmp/task-factory-pytest", target], plugins=[Reporter()]))
        report.update(discovered=len(selected), tests=list(records.values()))
        if discovery_errors:
            report["discovery_error"] = "\n".join(discovery_errors)
        elif len(selected) != len(set(selected)) or set(selected) != set(records):
            report["discovery_error"] = "duplicate or incomplete pytest inventory"
    except Exception as exc:
        report["discovery_error"] = f"{type(exc).__name__}: {exc}"
    Path(args.report).write_text(json.dumps(report))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
