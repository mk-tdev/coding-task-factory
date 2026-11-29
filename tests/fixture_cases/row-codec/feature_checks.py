"""Private fixture checks for explicit comma/tab delimiters."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(os.environ["TASK_FACTORY_FIXTURE_REPO"]) / "src"))
from rowcodec import decode, encode


class Requirements(unittest.TestCase):
    def test_decode_tab_rows(self):
        self.assertEqual(decode('alpha\t"two\tthree"\n', delimiter="\t"), [["alpha", "two\tthree"]])

    def test_encode_tab_rows(self):
        self.assertEqual(encode([["alpha", "two\tthree"]], delimiter="\t"), 'alpha\t"two\tthree"\n')

    def test_reject_invalid_delimiters(self):
        for delimiter in ("", ";", "||"):
            with self.subTest(delimiter=delimiter):
                with self.assertRaises(ValueError):
                    decode("", delimiter=delimiter)
                with self.assertRaises(ValueError):
                    encode([], delimiter=delimiter)

    def test_empty_and_blank_cells(self):
        self.assertEqual(decode("", delimiter="\t"), [])
        self.assertEqual(encode([], delimiter="\t"), "")
        rows = [["", "two"], ["three", ""]]
        self.assertEqual(decode(encode(rows, delimiter="\t"), delimiter="\t"), rows)

    def test_default_csv_unchanged(self):
        self.assertEqual(encode([["alpha", "two,three"]]), 'alpha,"two,three"\n')
        self.assertEqual(decode('alpha,"two,three"\n'), [["alpha", "two,three"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
