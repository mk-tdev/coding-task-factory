"""Materialize development repositories, without their private task answers."""

from __future__ import annotations

from importlib import resources
from pathlib import Path
import shutil

from task_factory.models import RepositorySnapshot
from task_factory.serialization import atomic_write, canonical_bytes, digest, directory_manifest, TREE_EXCLUSIONS
from task_factory.storage import now, StoreError

FIXTURES = {
    "records-cli": "Flat Python CLI: list records, optionally filtering by category.",
    "row-codec": "src-layout Python library: CSV row parsing and formatting.",
}


def tree_digest(root: Path) -> str:
    """Hash names, bytes, and executable bits; reject unsupported symlinks."""
    return digest(canonical_bytes(directory_manifest(root)))


def materialize(name: str, destination: Path) -> RepositorySnapshot:
    if name not in FIXTURES:
        raise StoreError(f"unknown fixture: {name}")
    if destination.exists() or destination.is_symlink():
        raise StoreError("fixture destination already exists; choose a new directory")
    directory = resources.files("task_factory").joinpath("fixture_data", name)
    # Build everything in a sibling staging directory so partial copies aren't
    # mistaken for a complete fixture. No overwrite operation is offered.
    import tempfile
    destination = destination.absolute()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".fixture-") as temp:
        staged = Path(temp) / "ready"
        with resources.as_file(directory) as source:
            shutil.copytree(source, staged, ignore=shutil.ignore_patterns(*TREE_EXCLUSIONS))
        snapshot = RepositorySnapshot(
            repository_id=name, origin=f"fixture:{name}", source_type="fixture",
            tree_sha256=tree_digest(staged / "repo"), acquired_at=now(),
            exclusions=TREE_EXCLUSIONS,
        )
        atomic_write(staged / "snapshot.json", canonical_bytes(snapshot) + b"\n")
        # rename refuses an existing nonempty destination. Recheck avoids the
        # usual accidental overwrite case without removing any user files.
        if destination.exists() or destination.is_symlink():
            raise StoreError("fixture destination was created by another writer")
        staged.rename(destination)
    return snapshot
