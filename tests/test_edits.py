import pytest

from task_factory.edits import TextEdit, edited_files
from task_factory.storage import StoreError
from task_factory.generation import Implementation, BehavioralVariant, implementation_patch
from task_factory.patches import apply_text_patch
from pydantic import ValidationError


def test_exact_edits_preserve_unrelated_text_and_never_write_input(tmp_path):
    source = "# Keep documentation intact.\nvalue = old\nother = keep\n"
    (tmp_path / "main.py").write_text(source)
    result = edited_files(tmp_path, [TextEdit(path="main.py", old="value = old", new="value = new")], ["main.py"])
    assert result == {"main.py": source.replace("value = old", "value = new")}
    assert (tmp_path / "main.py").read_text() == source


def test_sequential_edits_are_applied_to_the_previous_result(tmp_path):
    (tmp_path / "main.py").write_text("one\n")
    result = edited_files(tmp_path, [TextEdit(path="main.py", old="one", new="two"),
                                   TextEdit(path="main.py", old="two", new="three")], ["main.py"])
    assert result["main.py"] == "three\n"


@pytest.mark.parametrize("old,new,allowed", [("absent", "new", ["main.py"]), ("same", "new", ["main.py"]),
    ("one", "one", ["main.py"]), ("one", "new", ["other.py"])])
def test_missing_ambiguous_noop_and_out_of_scope_edits_fail(tmp_path, old, new, allowed):
    (tmp_path / "main.py").write_text("one\nsame\nsame\n")
    with pytest.raises(StoreError):
        edited_files(tmp_path, [TextEdit(path="main.py", old=old, new=new)], allowed)


def test_later_edit_failure_cannot_modify_an_earlier_file(tmp_path):
    (tmp_path / "main.py").write_text("one\n")
    with pytest.raises(StoreError):
        edited_files(tmp_path, [TextEdit(path="main.py", old="one", new="two"),
                               TextEdit(path="main.py", old="missing", new="other")], ["main.py"])
    assert (tmp_path / "main.py").read_text() == "one\n"


def test_edit_implementations_flow_through_the_same_constrained_patch_boundary(tmp_path):
    path = tmp_path / "main.py"
    path.write_text("# retained docs\nvalue = 1\n")
    implementation = Implementation(edits=[TextEdit(path="main.py", old="value = 1", new="value = 2")])
    patch = implementation_patch(tmp_path, implementation.files, implementation.edits, ["main.py"])
    apply_text_patch(tmp_path, patch, ["main.py"])
    assert path.read_text() == "# retained docs\nvalue = 2\n"


def test_empty_or_ambiguous_implementation_and_invalid_variant_target_are_rejected():
    with pytest.raises(ValidationError):
        Implementation()
    with pytest.raises(ValidationError):
        BehavioralVariant(name="bad", requirement="R1", expected_failed_test="Case.test_example",
                          edits=[TextEdit(path="main.py", old="one", new="two")])
