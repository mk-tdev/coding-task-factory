"""Canonical serialization and durable file primitives."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
import tomllib

from pydantic import BaseModel

from task_factory.models import FactoryConfig, INPUT_MODELS

TREE_EXCLUSIONS = ["__pycache__", ".pytest_cache", ".git", ".venv"]


def directory_manifest(root: Path) -> list[dict]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError("directory inputs must be actual directories")
    entries = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in TREE_EXCLUSIONS for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError("source snapshots do not support symlinks")
        if path.is_file():
            entries.append({"path": relative.as_posix(), "sha256": digest(path.read_bytes()),
                            "executable": bool(path.stat().st_mode & 0o111)})
        elif not path.is_dir():
            raise ValueError("source snapshots only support regular files and directories")
    return entries


def canonical_bytes(value: BaseModel | dict | list) -> bytes:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        fsync_directory(path.parent)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def fsync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def load_config(path: Path) -> FactoryConfig:
    raw = path.read_bytes()
    if path.suffix.lower() == ".toml":
        return FactoryConfig.model_validate(tomllib.loads(raw.decode()))
    return FactoryConfig.model_validate_json(raw)


def input_bytes(path: Path, kind: str) -> bytes:
    if kind == "directory":
        return canonical_bytes(directory_manifest(path))
    raw = path.read_bytes()
    if kind == "file":
        return raw
    model = INPUT_MODELS[kind]
    if path.suffix.lower() == ".toml":
        return canonical_bytes(model.model_validate(tomllib.loads(raw.decode())))
    return canonical_bytes(model.model_validate_json(raw))
