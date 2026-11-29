import json
from pathlib import Path
import subprocess
import sys
import unittest

from records import select_records

ROOT = Path(__file__).resolve().parents[1]
RECORDS = json.loads((ROOT / "examples/records.json").read_text())


class LegacyBehavior(unittest.TestCase):
    def test_default_preserves_every_record_and_order(self):
        self.assertEqual(select_records(RECORDS), RECORDS)

    def test_category_filter(self):
        self.assertEqual([r["id"] for r in select_records(RECORDS, "tools")], [1, 3])

    def test_empty_category(self):
        self.assertEqual(select_records(RECORDS, "missing"), [])

    def test_cli_output(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "records.py"), str(ROOT / "examples/records.json")],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(result.stdout), RECORDS)
