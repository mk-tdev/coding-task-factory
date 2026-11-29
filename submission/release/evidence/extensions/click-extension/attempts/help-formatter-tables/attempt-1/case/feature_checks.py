import ast
import inspect
import textwrap

import pytest

from click._compat import strip_ansi
from click.formatting import HelpFormatter, wrap_text


def test_write_table_api_and_default_spacing():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=30)
    formatter.write_table(["Name", "Description"], [["foo", "A command"]])
    assert formatter.getvalue() == "Name  Description\nfoo   A command\n"

    with pytest.raises(TypeError):
        HelpFormatter(width=30).write_table(["A", "B"], [["x", "y"]], 3)


def test_write_table_one_shot_iterables():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    class OneShot:
        def __init__(self, values):
            self.values = values
            self.iterations = 0

        def __iter__(self):
            self.iterations += 1
            assert self.iterations == 1
            return iter(self.values)

    headers = OneShot(["A", "B"])
    first = OneShot(["x", "y"])
    second = OneShot(["long", "z"])
    rows = OneShot([first, second])

    formatter = HelpFormatter(width=30)
    formatter.write_table(headers, rows)

    assert headers.iterations == 1
    assert rows.iterations == 1
    assert first.iterations == 1
    assert second.iterations == 1
    assert formatter.getvalue() == "A     B\nx     y\nlong  z\n"

    untouched_rows = OneShot([["must", "not", "run"]])
    empty_headers = OneShot([])
    empty = HelpFormatter()
    empty.write_table(empty_headers, untouched_rows)
    assert empty_headers.iterations == 1
    assert untouched_rows.iterations == 0
    assert empty.getvalue() == ""


def test_write_table_rejects_mismatched_row():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter()
    formatter.write("prefix\n")

    with pytest.raises(ValueError, match=r"1"):
        formatter.write_table(["A", "B"], [[1, 2], [3]])

    assert formatter.getvalue() == "prefix\n"


def test_write_table_stringifies_and_preserves_content():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    class Cell:
        def __init__(self, rendered):
            self.rendered = rendered
            self.calls = 0

        def __str__(self):
            self.calls += 1
            assert self.calls == 1
            return self.rendered

    cells = [Cell(" H "), Cell("T "), Cell(" D "), Cell(" X ")]
    formatter = HelpFormatter(width=30)
    formatter.write_table(cells[:2], [cells[2:]])

    assert [cell.calls for cell in cells] == [1, 1, 1, 1]
    assert formatter.getvalue() == " H   T \n D   X \n"


def test_write_table_ansi_alignment():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    red_name = "\x1b[31mName\x1b[0m"
    green_x = "\x1b[32mx\x1b[0m"
    formatter = HelpFormatter(width=30)
    formatter.write_table([red_name, "Value"], [[green_x, "one"], ["long", "two"]])
    rendered = formatter.getvalue()

    assert red_name in rendered
    assert green_x in rendered
    assert strip_ansi(rendered) == "Name  Value\nx     one\nlong  two\n"


def test_write_table_empty_rows_renders_headers():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter()
    formatter.write_table(iter(["A", "B"]), iter(()))
    assert formatter.getvalue() == "A  B\n"


def test_write_table_appends_to_buffer():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=30)
    formatter.write("before\n")
    formatter.write_table(["A", "B"], [["x", "y"]])
    assert formatter.getvalue() == "before\nA  B\nx  y\n"


def test_write_table_wraps_last_column():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=20)
    formatter.write_table(
        ["Name", "Description"],
        [["a", "one two three four"], ["long", "done"]],
    )
    assert formatter.getvalue() == (
        "Name  Description\n"
        "a     one two three\n"
        "      four\n"
        "long  done\n"
    )


def test_write_table_narrow_width():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=3)
    formatter.write_table(["Long", "Z"], [["x", "abc"]])
    assert formatter.getvalue() == (
        "Long  Z\n"
        "x     a\n"
        "      b\n"
        "      c\n"
    )


def test_write_table_honors_indentation():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=30)
    with formatter.indentation():
        formatter.write_table(["A", "B"], [["x", "y"]], col_spacing=3)

    assert formatter.getvalue() == "  A   B\n  x   y\n"


def test_write_table_composes_with_section():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    formatter = HelpFormatter(width=30)
    with formatter.section("Things"):
        formatter.write_table(["A", "B"], [["x", "y"]])

    assert formatter.getvalue() == "Things:\n  A  B\n  x  y\n"


def test_write_dl_compatibility():
    formatter = HelpFormatter(width=24)
    formatter.current_indent = 2
    formatter.write_dl(
        [
            ("-a", "short"),
            ("--very-long-option", "one two three four five"),
            ("--empty", ""),
        ]
    )
    assert formatter.getvalue() == (
        "  -a                  short\n"
        "  --very-long-option  one two\n"
        "                      three four\n"
        "                      five\n"
        "  --empty\n"
    )


def test_existing_formatter_output_unchanged():
    formatter = HelpFormatter(width=30)
    formatter.write_usage("cli", "[OPTIONS] ARG")
    formatter.write_paragraph()
    formatter.write_text("First paragraph.\n\nSecond paragraph.")

    assert formatter.getvalue() == (
        "Usage: cli [OPTIONS] ARG\n"
        "\n"
        "First paragraph.\n"
        "\n"
        "Second paragraph.\n"
    )
    assert wrap_text("alpha beta gamma", width=10) == "alpha beta\ngamma"
    assert wrap_text("\x1b[31malpha\x1b[0m beta gamma", width=10) == (
        "\x1b[31malpha\x1b[0m beta\ngamma"
    )


def test_write_table_supports_formatter_subclasses():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    class RecordingFormatter(HelpFormatter):
        def __init__(self):
            super().__init__(width=30)
            self.writes = []

        def write(self, string):
            self.writes.append(string)
            super().write(string)

    inherited = RecordingFormatter()
    inherited.write_table(["A", "B"], [["x", "y"]])
    assert inherited.getvalue() == "A  B\nx  y\n"
    assert inherited.writes
    assert "".join(inherited.writes) == inherited.getvalue()

    class OverridingFormatter(HelpFormatter):
        def write_table(self, headers, rows, *, col_spacing=2):
            self.write("overridden\n")

    overridden = OverridingFormatter()
    overridden.write_table(["ignored"], [])
    assert overridden.getvalue() == "overridden\n"


def test_write_table_python_310_compatible():
    method = getattr(HelpFormatter, "write_table", None)
    assert callable(method)

    source = textwrap.dedent(inspect.getsource(method))
    ast.parse(source, feature_version=(3, 10))
