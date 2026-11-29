"""Explicit, bounded ingestion of local Python/unittest repositories.

Profiling parses source data; importing or running repository code is reserved
for Docker. Source acquisition never runs Git hooks or project installers.
"""

import ast
import io
from fnmatch import fnmatch
import os
import re
from pathlib import Path
import tempfile
import tomllib

from task_factory.fixtures import tree_digest
from task_factory.models import RepositoryConfig, RepositorySnapshot, CommandSpec, relative_path
from task_factory.serialization import atomic_write, canonical_bytes, digest, directory_manifest
from task_factory.storage import StoreError, identifier, now

EXCLUDED = {".git", ".factory", ".venv", "venv", "node_modules", "__pycache__",
            ".pytest_cache", ".mypy_cache", ".ruff_cache", ".codex", ".agents", ".idea",
            ".DS_Store", "dist", "build"}
MAX_BYTES = 8 * 1024 * 1024
MAX_FILES = 256


def _commit_files(source, commit):
    """Read immutable Git blobs, excluding ignored/untracked workstation files."""
    from task_factory.sandbox import capture
    tree = capture(["git", "-C", str(source), "ls-tree", "-r", "-z", commit], 10)
    if tree.exit_code or tree.output_limited:
        raise StoreError("could not enumerate the pristine Git tree")
    entries = []
    for record in tree.stdout.split(b"\0"):
        if not record:
            continue
        metadata, filename = record.split(b"\t", 1)
        mode, kind, object_id = metadata.decode().split()
        name = relative_path(filename.decode())
        if kind != "blob" or mode not in ("100644", "100755"):
            raise StoreError("Git symlinks/submodules are unsupported")
        if fnmatch(Path(name).name, ".env*") or fnmatch(name, "*.pem") or fnmatch(name, "*.key"):
            raise StoreError("committed credential-like files require explicit source review")
        entries.append((name, mode, object_id))
    if len(entries) > MAX_FILES:
        raise StoreError("repository exceeds adapter file limit")
    result = capture(["git", "-C", str(source), "cat-file", "--batch"], 20,
                     limit=MAX_BYTES + 1048576, stdin="".join(oid + "\n" for _, _, oid in entries).encode())
    if result.exit_code or result.output_limited:
        raise StoreError("could not read bounded Git commit blobs")
    stream = io.BytesIO(result.stdout)
    files, total = [], 0
    for name, mode, expected in entries:
        identity, kind, size = stream.readline().decode().strip().split()
        size = int(size)
        total += size
        if identity != expected or kind != "blob" or total > MAX_BYTES:
            raise StoreError("Git blob identity or size limit mismatch")
        data = stream.read(size)
        if len(data) != size or stream.read(1) != b"\n":
            raise StoreError("incomplete Git blob response")
        files.append((name, data, mode == "100755"))
    return files


def is_regression_path(path: str, test_directory: str) -> bool:
    """Protect discovered root-level tests without excluding all implementation."""
    if test_directory == ".":
        return fnmatch(Path(path).name, "test*.py")
    return path == test_directory or path.startswith(test_directory + "/")


def read_repository(directory: Path):
    config = RepositoryConfig.model_validate(tomllib.loads((directory / "repository.toml").read_text()))
    if config.language != "python" or config.install or config.build or config.report_format not in ("unittest", "pytest"):
        raise StoreError("supported adapter: dependency-free Python with unittest, without install/build commands")
    argv = config.regression.argv
    if config.report_format == "pytest":
        if (argv != ["python", "-m", "pytest", "tests"] or not config.runtime_image
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", config.runtime_image) or not config.environment_dockerfile):
            raise StoreError("pytest requires a pinned runtime image, dependency Dockerfile and native tests command")
        relative_path(config.environment_dockerfile)
        if not (directory / config.environment_dockerfile).is_file():
            raise StoreError("pytest dependency Dockerfile is missing")
    elif (len(argv) != 7 or argv[:5] != ["python", "-m", "unittest", "discover", "-s"]
            or argv[6] != "-v" or config.regression.cwd != "."):
        raise StoreError("regression must be python -m unittest discover -s TEST_DIRECTORY -v")
    relative_path("tests" if config.report_format == "pytest" else argv[5], allow_root=True)
    repo = directory / relative_path(config.source)
    snapshot = RepositorySnapshot.model_validate_json((directory / "snapshot.json").read_bytes())
    if snapshot.repository_id != config.repository_id or snapshot.tree_sha256 != tree_digest(repo):
        raise StoreError("repository snapshot identity/hash mismatch; ingest the changed source again")
    return config, snapshot, repo


def ingest(source: Path, destination: Path, repository_id: str, test_directory: str = "tests", *,
           pytest: bool = False, runtime_image: str | None = None, environment_dockerfile: Path | None = None,
           repository_url: str | None = None, license_id: str | None = None, submission: bool = False):
    identifier(repository_id)
    relative_path(test_directory, allow_root=True)
    source, destination = source.resolve(), destination.absolute()
    if not source.is_dir() or not (source / test_directory).is_dir():
        raise StoreError("source and explicit unittest directory must exist")
    if destination.is_relative_to(source) or destination.exists() or destination.is_symlink():
        raise StoreError("use a new destination outside the source repository")
    commit = None
    if pytest:
        from task_factory.sandbox import capture
        identity = capture(["git", "-C", str(source), "rev-parse", "HEAD"], 10)
        status = capture(["git", "-C", str(source), "status", "--porcelain"], 10)
        commit = identity.stdout.decode().strip()
        if identity.exit_code or status.exit_code or status.stdout or len(commit) != 40:
            raise StoreError("pytest ingestion requires a pristine real Git commit")
        if (test_directory != "tests" or not runtime_image or not runtime_image.startswith("sha256:")
                or environment_dockerfile is None or not repository_url or not license_id):
            raise StoreError("pytest ingestion requires immutable image, dependency recipe, repository URL and license")
        if submission and repository_url != "https://github.com/pallets/click":
            raise StoreError("the implemented submission adapter targets pallets/click")
    files, total = (_commit_files(source, commit) if pytest else []), 0
    for root, dirs, names in ([] if pytest else os.walk(source, followlinks=False)):
        dirs[:] = sorted(name for name in dirs if name not in EXCLUDED)
        for name in dirs + sorted(names):
            path = Path(root) / name
            if path.is_symlink():
                raise StoreError("repository symlinks are unsupported")
        for name in sorted(names):
            if name in EXCLUDED or fnmatch(name, ".env*") or fnmatch(name, "*.pem") or fnmatch(name, "*.key"):
                continue
            path = Path(root) / name
            if not path.is_file():
                raise StoreError("repository contains a nonregular file")
            data = path.read_bytes()
            total += len(data)
            if total > MAX_BYTES or len(files) >= MAX_FILES:
                raise StoreError("repository exceeds adapter limit: 256 files / 8 MiB")
            files.append((path.relative_to(source).as_posix(), data, bool(path.stat().st_mode & 0o111)))
    if not any(path.endswith(".py") for path, _, _ in files):
        raise StoreError("no Python source files found")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".ingest-") as temp:
        stage = Path(temp) / "ready"
        for path, data, executable in files:
            target = stage / "repo" / relative_path(path)
            atomic_write(target, data)
            target.chmod(0o755 if executable else 0o644)
        config = RepositoryConfig(repository_id=repository_id, source="repo", language="python", source_roots=["src"] if pytest else ["."],
            regression=CommandSpec(argv=["python", "-m", "pytest", "tests"] if pytest else ["python", "-m", "unittest", "discover", "-s", test_directory, "-v"]),
            report_format="pytest" if pytest else "unittest", runtime_image=runtime_image,
            environment_dockerfile="environment.Dockerfile" if pytest else None, license_id=license_id, submission=submission)
        snapshot = RepositorySnapshot(repository_id=repository_id, origin=repository_url or str(source), source_type="local_directory", commit=commit,
            tree_sha256=tree_digest(stage / "repo"), acquired_at=now(), exclusions=[".git", "untracked and ignored files"] if pytest else sorted(EXCLUDED) + [".env*", "*.pem", "*.key"])
        # JSON strings are also valid TOML strings for these constrained values.
        import json
        q = json.dumps
        text = (f'schema_version = "1"\nrepository_id = {q(repository_id)}\nsource = "repo"\nlanguage = "python"\n'
                f'source_roots = {q(config.source_roots)}\n')
        if pytest:
            text += (f'report_format = "pytest"\nruntime_image = {q(runtime_image)}\n'
                     f'environment_dockerfile = "environment.Dockerfile"\nlicense_id = {q(license_id)}\nsubmission = {str(submission).lower()}\n')
            atomic_write(stage / "environment.Dockerfile", environment_dockerfile.read_bytes())
        text += f'[regression]\nargv = {q(config.regression.argv)}\n'
        atomic_write(stage / "repository.toml", text.encode())
        atomic_write(stage / "snapshot.json", canonical_bytes(snapshot) + b"\n")
        if destination.exists() or destination.is_symlink():
            raise StoreError("destination already exists")
        stage.rename(destination)
    return snapshot


def profile(directory: Path, context_paths: list[str] | None = None) -> dict:
    config, snapshot, repo = read_repository(directory)
    inventory = directory_manifest(repo)
    if len(inventory) > MAX_FILES or sum((repo / item["path"]).stat().st_size for item in inventory) > MAX_BYTES:
        raise StoreError("repository exceeds adapter limits")
    sources, interfaces = {}, []
    for item in inventory:
        path = item["path"]
        if context_paths and not any(path == p or path.startswith(p + "/") for p in context_paths):
            continue
        if Path(path).suffix not in (".py", ".md", ".rst", ".toml", ".json", ".txt", ".csv"):
            continue
        data = (repo / path).read_bytes()
        if digest(data) != item["sha256"]:
            raise StoreError("repository changed while profiling")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        sources[path] = text
        if path.endswith(".py"):
            try:
                tree = ast.parse(text, filename=path)
            except SyntaxError as exc:
                raise StoreError(f"invalid Python source: {path}") from exc
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                    interfaces.append({"path": path, "name": node.name, "line": node.lineno})
    if tree_digest(repo) != snapshot.tree_sha256:
        raise StoreError("repository changed while profiling")
    return {"repository_id": config.repository_id, "base_sha256": snapshot.tree_sha256,
            "adapter": "python-pytest-v1" if config.report_format == "pytest" else "python-unittest-v1",
            "report_format": config.report_format, "runtime_image": config.runtime_image,
            "base_commit": snapshot.commit, "repository_url": snapshot.origin, "license": config.license_id,
            "submission": config.submission, "development_fixture": config.development_fixture,
            "regression_directory": "tests" if config.report_format == "pytest" else config.regression.argv[5], "files": inventory,
            "public_interfaces": interfaces, "sources": sources}
