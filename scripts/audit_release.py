"""Verify the complete published evidence inventory and at least five immutable packages."""

import argparse
import hashlib
import json
from pathlib import Path
import tomllib

from task_factory.harbor import check_package


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    expected = json.loads((args.release / "checksums.json").read_text())
    actual = {p.relative_to(args.release).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(args.release.rglob("*")) if p.is_file() and p != args.release / "checksums.json"}
    assert actual == expected, "release files differ from the published checksum inventory"
    packages = sorted((args.release / "tasks").iterdir())
    assert len(packages) >= 5, "the organizer guide requires at least five tasks"
    identities = set()
    for path in packages:
        manifest = check_package(path)
        assert manifest.interface_identity.endswith("cli-0.25.0")
        metadata = tomllib.loads((path / "task.toml").read_text())["metadata"]
        assert metadata["task_kind"] in {"new_feature", "behavior_change"}
        identities.add((metadata["repository"], metadata["base_commit"], metadata["license"]))
    assert identities == {("https://github.com/pallets/click", "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1", "BSD-3-Clause")}
    print(json.dumps({"status": "passed", "packages": len(packages), "verified_files": len(actual),
                      "base_commit": next(iter(identities))[1]}))


if __name__ == "__main__":
    main()
