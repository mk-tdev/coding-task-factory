from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rowcodec import decode, encode


class LegacyBehavior(unittest.TestCase):
    def test_csv_parsing(self):
        self.assertEqual(decode('alpha,"two,three"\n'), [["alpha", "two,three"]])

    def test_csv_output(self):
        self.assertEqual(encode([["alpha", "two,three"]]), 'alpha,"two,three"\n')

    def test_roundtrip_with_empty_cells(self):
        rows = [["", "two"], ["three", ""]]
        self.assertEqual(decode(encode(rows)), rows)

    def test_empty_document(self):
        self.assertEqual(decode(""), [])
        self.assertEqual(encode([]), "")
