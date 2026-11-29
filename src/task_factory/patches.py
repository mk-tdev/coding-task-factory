"""Apply bounded, existing-file unified diffs without executing project tooling.

The fixture policy intentionally supports text edits to declared existing paths.
New-file/binary/rename support belongs to a later target-repository adapter.
"""

from pathlib import Path
import re

from task_factory.models import relative_path


def apply_text_patch(repo: Path, patch: bytes, allowed: list[str]) -> None:
    lines = patch.decode("utf-8").splitlines(keepends=True)
    index = 0
    changes = {}
    while index < len(lines):
        if not lines[index].startswith("--- a/") or index + 1 >= len(lines):
            raise ValueError("expected an existing-file unified diff")
        path = relative_path(lines[index][6:].rstrip("\n"))
        index += 1
        if lines[index] != f"+++ b/{path}\n" or path not in allowed or path in changes:
            raise ValueError("patch changes an undeclared or repeated path")
        index += 1
        target = repo / path
        if target.is_symlink() or not target.is_file():
            raise ValueError("fixture patches must modify existing regular files")
        original = target.read_text().splitlines(keepends=True)
        output, cursor, hunks = [], 0, 0
        while index < len(lines) and lines[index].startswith("@@ "):
            match = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n", lines[index])
            if not match:
                raise ValueError("invalid patch hunk")
            old_start, old_count, new_start, new_count = match.groups()
            old_count, new_count = int(old_count or 1), int(new_count or 1)
            start = int(old_start) - (1 if old_count else 0)
            if start < cursor or start > len(original):
                raise ValueError("patch hunks overlap or extend beyond the source")
            output.extend(original[cursor:start])
            cursor = start
            if int(new_start) - (1 if new_count else 0) != len(output):
                raise ValueError("new-file hunk coordinates are inconsistent")
            index += 1
            consumed = produced = 0
            while consumed < old_count or produced < new_count:
                if index >= len(lines) or lines[index][:1] not in (" ", "+", "-"):
                    raise ValueError("truncated or malformed patch hunk")
                prefix, text = lines[index][0], lines[index][1:]
                if prefix in (" ", "-"):
                    if cursor >= len(original) or original[cursor] != text:
                        raise ValueError("patch does not match its declared base")
                    cursor += 1
                    consumed += 1
                if prefix in (" ", "+"):
                    output.append(text)
                    produced += 1
                if consumed > old_count or produced > new_count:
                    raise ValueError("patch hunk counts are inconsistent")
                index += 1
            hunks += 1
        if not hunks:
            raise ValueError("empty patch section")
        output.extend(original[cursor:])
        changes[path] = "".join(output)
    if not changes:
        raise ValueError("empty patch")
    # Don't partially apply earlier files if a later section is malformed.
    for path, text in changes.items():
        (repo / path).write_text(text)
