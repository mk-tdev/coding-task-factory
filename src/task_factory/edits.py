"""Resolve exact model edits as data, preserving all unrelated source bytes."""

from pathlib import Path

from pydantic import Field, field_validator

from task_factory.models import ContractModel, relative_path
from task_factory.storage import StoreError


class TextEdit(ContractModel):
    path: str
    old: str = Field(min_length=1)
    new: str

    @field_validator("path")
    @classmethod
    def safe_path(cls, value):
        return relative_path(value)


def edited_files(root: Path, edits: list[TextEdit], allowed: list[str]) -> dict[str, str]:
    """Apply sequential exact matches in memory, never writing the input tree."""
    result = {}
    for edit in edits:
        if edit.path not in allowed:
            raise StoreError("edit changes an undeclared path")
        target = root / edit.path
        if target.is_symlink() or not target.is_file():
            raise StoreError("edits must target existing regular files")
        text = result.get(edit.path)
        if text is None:
            text = target.read_bytes().decode("utf-8")
        if edit.old == edit.new:
            raise StoreError("edit must change source text")
        if text.count(edit.old) != 1:
            raise StoreError("edit old text must match exactly once in its declared base")
        result[edit.path] = text.replace(edit.old, edit.new, 1)
    if not result:
        raise StoreError("at least one source edit is required")
    return result
