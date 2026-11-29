"""Regenerate private, deterministic reference assets for the two fixtures.

Run with the project's Python. These authored cases test factory plumbing, not
autonomous generation quality. They are outside the source given to generation.
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

from task_factory.fixtures import tree_digest
from task_factory.models import TaskContract

ROOT = Path(__file__).resolve().parents[1]
BASES = ROOT / "src/task_factory/fixture_data"
CASES = ROOT / "tests/fixture_cases"

RECORDS = '''"""List JSON inventory records, keeping their input order."""

import argparse
import json
from pathlib import Path


def select_records(records, category=None, status=None):
    return [record for record in records
            if (category is None or record["category"] == category)
            and (status is None or record["status"] == status)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--category")
    parser.add_argument("--status", choices=("active", "archived"))
    args = parser.parse_args(argv)
    records = json.loads(args.input.read_text())
    print(json.dumps(select_records(records, category=args.category, status=args.status)))


if __name__ == "__main__":
    main()
'''

CODEC = '''"""Parse and format comma- or tab-separated rows."""

import csv
from io import StringIO


def _check(delimiter):
    if delimiter not in (",", "\\t"):
        raise ValueError("delimiter must be comma or tab")


def decode(text, *, delimiter=","):
    _check(delimiter)
    return list(csv.reader(StringIO(text), delimiter=delimiter))


def encode(rows, *, delimiter=","):
    _check(delimiter)
    stream = StringIO(newline="")
    writer = csv.writer(stream, delimiter=delimiter, lineterminator="\\n")
    writer.writerows(rows)
    return stream.getvalue()
'''


def patch(before, after, relative):
    return "".join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                        fromfile=f"a/{relative}", tofile=f"b/{relative}"))


def write_case(name, relative, reference, alternative, requirements, compatibility, variants, examples, test_map):
    base = (BASES / name / "repo" / relative).read_text()
    destination = CASES / name
    destination.mkdir(parents=True, exist_ok=True)
    for filename, before, after in (
        ("reference.patch", base, reference),
        ("alternative.patch", base, alternative),
        ("removal.patch", reference, base),
    ):
        (destination / filename).write_text(patch(before, after, relative))
    metadata = []
    for variant_name, source, requirement, test in variants:
        filename = f"variants/{variant_name}.patch"
        (destination / "variants").mkdir(exist_ok=True)
        (destination / filename).write_text(patch(reference, source, relative))
        metadata.append({"name": variant_name, "patch": filename, "requirement": requirement, "expected_failed_test": test})
    contract = TaskContract.model_validate({
        "task_id": f"{name}-extension", "revision": 1,
        "base_sha256": tree_digest(BASES / name / "repo"),
        "task_kind": "new_feature", "family": "filtering" if name == "records-cli" else "format-extension",
        "title": "Add status filtering" if name == "records-cli" else "Support explicit tab delimiters",
        "user_need": "Select inventory records by status" if name == "records-cli" else "Exchange tabular rows with tab-separated systems",
        "repository_evidence": [{"path": relative, "interface": "main/select_records" if name == "records-cli" else "decode/encode", "reason": "Extend the existing public entrypoints"}],
        "requirements": [{"id": f"R{i}", "behavior": behavior} for i, behavior in enumerate(requirements, 1)],
        "compatibility_requirements": [{"id": f"C{i}", "behavior": behavior} for i, behavior in enumerate(compatibility, 1)],
        "examples": examples,
        "edge_cases": ["Empty results", "Invalid option values", "Composition with existing behavior"],
        "allowed_change_scope": [relative], "output_contract": "Edit the existing repository implementation",
    })
    (destination / "contract.json").write_text(contract.model_dump_json(indent=2) + "\n")
    (destination / "requirement-test-map.json").write_text(json.dumps(test_map, indent=2) + "\n")
    (destination / "case.json").write_text(json.dumps({
        "fixture": name, "development_only": True, "variant_base": "reference",
        "removal_base": "reference", "alternative_base": "original", "variants": metadata,
        "expected_baseline_errors": [
            {"test_id": f"Requirements.{test}", "exception_type": "TypeError",
             "message_contains": "unexpected keyword argument 'delimiter'"}
            for test in ("test_decode_tab_rows", "test_encode_tab_rows",
                         "test_empty_and_blank_cells", "test_reject_invalid_delimiters")
        ] if name == "row-codec" else [],
    }, indent=2) + "\n")


def main():
    records_alternative = RECORDS.replace(
        '    return [record for record in records\n'
        '            if (category is None or record["category"] == category)\n'
        '            and (status is None or record["status"] == status)]',
        '    result = []\n'
        '    for record in records:\n'
        '        if category is not None and record["category"] != category:\n'
        '            continue\n'
        '        if status is not None and record["status"] != status:\n'
        '            continue\n'
        '        result.append(record)\n'
        '    return result',
    )
    write_case("records-cli", "records.py", RECORDS, records_alternative,
        ["Add optional --status active|archived; include only matching records in input order.",
         "Combine --status and the existing --category option using logical AND.",
         "An unknown status exits with usage-error code 2 and no standard output.",
         "No matches produce a JSON empty array."],
        ["Without --status, preserve all legacy outputs and record order."],
        [("ignore-status", RECORDS.replace('and (status is None or record["status"] == status)', 'and True'), "R1", "test_status_filter"),
         ("or-composition", RECORDS.replace('and (status is None or record["status"] == status)', 'or (status is None or record["status"] == status)'), "R2", "test_combined_filters_use_and"),
         ("changed-default", RECORDS.replace('parser.add_argument("--status", choices=', 'parser.add_argument("--status", default="active", choices='), "C1", "test_default_preserves_all_records")],
        [{"input": "--category tools --status archived on examples/records.json", "expected": "Only the record with id 3"}],
        {"R1": ["Requirements.test_status_filter"],
         "R2": ["Requirements.test_combined_filters_use_and"],
         "R3": ["Requirements.test_invalid_status_is_usage_error"],
         "R4": ["Requirements.test_empty_result_is_json_array"],
         "C1": ["Requirements.test_default_preserves_all_records", "LegacyBehavior.test_cli_output"]})
    codec_alternative = '''"""Row codec using CSV's registered dialects."""

import csv
from io import StringIO


def _dialect(delimiter):
    if delimiter == ",":
        return "excel"
    if delimiter == "\\t":
        return "excel-tab"
    raise ValueError("unsupported delimiter")


def decode(text, *, delimiter=","):
    return list(csv.reader(StringIO(text), dialect=_dialect(delimiter)))


def encode(rows, *, delimiter=","):
    stream = StringIO(newline="")
    csv.writer(stream, dialect=_dialect(delimiter), lineterminator="\\n").writerows(rows)
    return stream.getvalue()
'''
    write_case("row-codec", "src/rowcodec/__init__.py", CODEC, codec_alternative,
        ["decode(text, *, delimiter=',') accepts comma or tab and correctly parses quoted delimiter characters.",
         "encode(rows, *, delimiter=',') accepts comma or tab, quotes cells as needed, and uses a newline after each row.",
         "Both functions reject delimiters other than comma or tab with ValueError, including on empty input.",
         "Empty input and blank cells retain their existing meanings for both delimiters."],
        ["Omitting delimiter preserves the existing CSV behavior."],
        [("decode-ignores-delimiter", CODEC.replace('csv.reader(StringIO(text), delimiter=delimiter)', 'csv.reader(StringIO(text))'), "R1", "test_decode_tab_rows"),
         ("encode-ignores-delimiter", CODEC.replace('csv.writer(stream, delimiter=delimiter,', 'csv.writer(stream,'), "R2", "test_encode_tab_rows"),
         ("missing-validation", CODEC.replace('    _check(delimiter)\n', ''), "R3", "test_reject_invalid_delimiters")],
        [{"input": "decode('alpha\\tbeta\\n', delimiter='\\t')", "expected": "[['alpha', 'beta']]"}],
        {"R1": ["Requirements.test_decode_tab_rows"],
         "R2": ["Requirements.test_encode_tab_rows"],
         "R3": ["Requirements.test_reject_invalid_delimiters"],
         "R4": ["Requirements.test_empty_and_blank_cells"],
         "C1": ["Requirements.test_default_csv_unchanged", "LegacyBehavior.test_csv_output"]})


if __name__ == "__main__":
    main()
