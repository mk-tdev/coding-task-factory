"""List JSON inventory records, keeping their input order."""

import argparse
import json
from pathlib import Path


def select_records(records, category=None):
    return [record for record in records if category is None or record["category"] == category]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--category")
    args = parser.parse_args(argv)
    records = json.loads(args.input.read_text())
    print(json.dumps(select_records(records, category=args.category)))


if __name__ == "__main__":
    main()
