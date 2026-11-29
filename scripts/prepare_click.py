"""Reproduce the designated pristine Click snapshot and isolated pytest runtime."""

import argparse
from pathlib import Path
import subprocess

from task_factory.repository import ingest

COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
URL = "https://github.com/pallets/click"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("artifacts/upstream/click"))
    parser.add_argument("--destination", type=Path, default=Path("artifacts/click-pilot/retained-base"))
    args = parser.parse_args()
    if not args.source.exists():
        args.source.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--branch", "8.5.1", "--depth", "1", URL, str(args.source)], check=True)
    commit = subprocess.check_output(["git", "-C", str(args.source), "rev-parse", "HEAD"], text=True).strip()
    if commit != COMMIT:
        raise SystemExit("source must be the exact designated stable Click commit")
    recipe = Path(__file__).resolve().parents[1] / "tools/click-environment.Dockerfile"
    subprocess.run(["docker", "build", "--provenance=false", "--file", str(recipe), "--tag", "task-factory-click:8.5.1", str(recipe.parent)], check=True)
    image = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", "task-factory-click:8.5.1"], text=True).strip()
    subprocess.run(["docker", "tag", image, "task-factory-click:retained-" + image.split(":")[1][:16]], check=True)
    snapshot = ingest(args.source, args.destination, "click", pytest=True, runtime_image=image,
                      environment_dockerfile=recipe, repository_url=URL, license_id="BSD-3-Clause", submission=True)
    print(snapshot.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
