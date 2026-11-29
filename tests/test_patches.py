import difflib

import pytest

from task_factory.patches import apply_text_patch


def diff(before, after, path="source.txt"):
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                        fromfile="a/" + path, tofile="b/" + path)).encode()


def test_applies_multiple_hunks_and_undo(tmp_path):
    before = "".join(f"line {n}\n" for n in range(30))
    after = before.replace("line 2\n", "replacement\n").replace("line 27\n", "extra\nline 27\n")
    path = tmp_path / "source.txt"
    path.write_text(before)
    apply_text_patch(tmp_path, diff(before, after), ["source.txt"])
    assert path.read_text() == after
    apply_text_patch(tmp_path, diff(after, before), ["source.txt"])
    assert path.read_text() == before


def test_patch_validation_does_not_partially_apply_a_bad_bundle(tmp_path):
    path = tmp_path / "source.txt"
    path.write_text("before\n")
    patch = diff("before\n", "after\n") + diff("no matching base\n", "after\n", "other.txt")
    (tmp_path / "other.txt").write_text("different\n")
    with pytest.raises(ValueError, match="does not match"):
        apply_text_patch(tmp_path, patch, ["source.txt", "other.txt"])
    assert path.read_text() == "before\n"


@pytest.mark.parametrize("path,allowed", [("../escape.txt", ["../escape.txt"]), ("source.txt", [])])
def test_rejects_path_escape_and_undeclared_changes(tmp_path, path, allowed):
    (tmp_path / "source.txt").write_text("before\n")
    with pytest.raises(ValueError):
        apply_text_patch(tmp_path, diff("before\n", "after\n", path), allowed)


def test_rejects_empty_or_truncated_patches(tmp_path):
    (tmp_path / "source.txt").write_text("before\n")
    for patch in (b"", diff("before\n", "after\n")[:-8]):
        with pytest.raises(ValueError):
            apply_text_patch(tmp_path, patch, ["source.txt"])
