"""Private fixture checks; never copied into the repository given to generation."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(os.environ["TASK_FACTORY_FIXTURE_REPO"])


class Requirements(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "records.py"), str(ROOT / "examples/records.json"), *args],
            capture_output=True, text=True, timeout=10,
        )

    def test_status_filter(self):
        result = self.invoke("--status", "active")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["id"] for r in json.loads(result.stdout)], [1, 4])

    def test_combined_filters_use_and(self):
        result = self.invoke("--category", "tools", "--status", "archived")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["id"] for r in json.loads(result.stdout)], [3])

    def test_invalid_status_is_usage_error(self):
        result = self.invoke("--status", "unknown")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_empty_result_is_json_array(self):
        result = self.invoke("--category", "missing", "--status", "active")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [])

    def test_default_preserves_all_records(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["id"] for r in json.loads(result.stdout)], [1, 2, 3, 4])


if __name__ == "__main__":
    unittest.main(verbosity=2)
