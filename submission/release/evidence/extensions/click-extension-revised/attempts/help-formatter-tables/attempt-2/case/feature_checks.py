import pytest

import click
from click._compat import strip_ansi


def _write_table(formatter, headers, rows, **kwargs):
    method = getattr(formatter, "write_table", None)
    assert callable(method), "HelpFormatter.write_table must be a public callable"
    return method(headers, rows, **kwargs)


class OneShotIterable:
    def __init__(self, values):
        self.values = values
        self.iterations = 0

    def __iter__(self):
        self.iterations += 1
        assert self.iterations == 1, "iterable was consumed more than once"
        yield from self.values


class StringCell:
    def __init__(self, value):
        self.value = value
        self.calls = 0

    def __str__(self):
        self.calls += 1
        return self.value


def test_write_table_api_and_string_conversion():
    formatter = click.HelpFormatter(width=40)
    formatter.current_indent = 1
    header = StringCell("H1")
    body = StringCell("x")

    _write_table(formatter, (item for item in (header, 2)), [(body, None)])

    assert formatter.getvalue() == " H1  2\n x   None\n"
    assert header.calls == 1
    assert body.calls == 1


def test_write_table_one_shot_iterables():
    formatter = click.HelpFormatter(width=40)
    headers = OneShotIterable(["A", "B"])
    first = OneShotIterable(["x", "one"])
    second = OneShotIterable(["yy", "two"])
    rows = OneShotIterable([first, second])

    _write_table(formatter, headers, rows)

    assert formatter.getvalue() == "A   B\nx   one\nyy  two\n"
    assert headers.iterations == 1
    assert rows.iterations == 1
    assert first.iterations == 1
    assert second.iterations == 1


def test_write_table_rejects_mismatched_row():
    formatter = click.HelpFormatter(width=40)
    formatter.write("existing\n")
    first = OneShotIterable(["ok", "row"])
    second = OneShotIterable(["short"])
    rows = OneShotIterable([first, second])

    with pytest.raises(ValueError) as exc_info:
        _write_table(formatter, ["A", "B"], rows)

    message = str(exc_info.value)
    assert "row 1" in message.lower()
    assert "2" in message
    assert "1" in message
    assert formatter.getvalue() == "existing\n"
    assert rows.iterations == 1
    assert first.iterations == 1
    assert second.iterations == 1


def test_write_table_empty_headers():
    class UnconsumableRows:
        def __iter__(self):
            pytest.fail("rows must not be consumed when headers are empty")

    formatter = click.HelpFormatter()
    formatter.write("before")

    _write_table(formatter, iter(()), UnconsumableRows())

    assert formatter.getvalue() == "before"


def test_write_table_headers_without_rows():
    formatter = click.HelpFormatter(width=40)

    _write_table(formatter, ["Name", "Description"], iter(()))

    assert formatter.getvalue() == "Name  Description\n"


def test_write_table_ansi_alignment():
    red = "\x1b[31m"
    reset = "\x1b[0m"
    formatter = click.HelpFormatter(width=40)
    formatter.current_indent = 1

    _write_table(
        formatter,
        [f"{red}A{reset}", "H"],
        [["long", f"{red}v{reset}"]],
    )

    rendered = formatter.getvalue()
    assert rendered == f" {red}A{reset}     H\n long  {red}v{reset}\n"
    assert strip_ansi(rendered) == " A     H\n long  v\n"


def test_write_table_column_spacing():
    zero = click.HelpFormatter(width=20)
    _write_table(zero, ["A", "B"], [["xx", "y"]], col_spacing=0)
    assert zero.getvalue() == "A B\nxxy\n"

    custom = click.HelpFormatter(width=20)
    _write_table(custom, ["A", "B"], [["xx", "y"]], col_spacing=3)
    assert custom.getvalue() == "A    B\nxx   y\n"

    invalid = click.HelpFormatter(width=20)
    invalid.write("unchanged")
    with pytest.raises(ValueError):
        _write_table(invalid, ["A", "B"], [["x", "y"]], col_spacing=-1)
    assert invalid.getvalue() == "unchanged"


def test_write_table_wraps_last_column():
    formatter = click.HelpFormatter(width=18)
    formatter.current_indent = 2

    _write_table(
        formatter,
        ["Key", "Details"],
        [["alpha", "12345 6789"], ["b", "  lead  middle"]],
    )

    assert formatter.getvalue() == (
        "  Key    Details\n"
        "  alpha  12345\n"
        "         6789\n"
        "  b        lead\n"
        "         middle\n"
    )


def test_write_table_single_column():
    formatter = click.HelpFormatter(width=8)
    formatter.current_indent = 2

    _write_table(formatter, ["Head"], [["alpha beta"]])

    assert formatter.getvalue() == "  Head\n  alpha\n  beta\n"


def test_write_dl_compatibility():
    formatter = click.HelpFormatter(width=30)
    formatter.current_indent = 2

    formatter.write_dl([("-a", "alpha beta"), ("--long", "second")])

    assert formatter.getvalue() == "  -a      alpha beta\n  --long  second\n"


def test_usage_rendering_compatibility():
    plain = click.HelpFormatter(width=20)
    plain.write_usage("VeryLongProgramName", "")
    assert plain.getvalue() == "Usage: VeryLongProgramName\n"

    custom = click.HelpFormatter(width=40)
    custom.current_indent = 4
    custom.write_usage("cli", "[OPTIONS]", prefix="Run: ")
    assert custom.getvalue() == "Run: cli [OPTIONS]\n"

    styled_prefix = "\x1b[31mUsage:\x1b[0m "
    styled = click.HelpFormatter(width=40)
    styled.write_usage("cli", "[OPTIONS]", prefix=styled_prefix)
    assert styled.getvalue() == f"{styled_prefix}cli [OPTIONS]\n"


def test_wrap_text_compatibility():
    text = "First paragraph words.\n\n\b\nraw first\n raw second"
    assert click.formatting.wrap_text(
        text,
        width=18,
        initial_indent="  ",
        subsequent_indent="  ",
        preserve_paragraphs=True,
    ) == "  First paragraph\n  words.\n\n  raw first\n   raw second"

    styled = "\x1b[31malpha\x1b[0m beta gamma"
    wrapped = click.formatting.wrap_text(styled, width=10)
    assert [strip_ansi(line) for line in wrapped.splitlines()] == [
        "alpha beta",
        "gamma",
    ]


def test_write_table_subclass_write_override():
    class RecordingFormatter(click.HelpFormatter):
        def __init__(self):
            super().__init__(width=30)
            self.writes = []

        def write(self, string):
            self.writes.append(string)
            super().write(string)

    formatter = RecordingFormatter()

    _write_table(formatter, ["A", "B"], [["x", "y"]])

    assert formatter.getvalue() == "A  B\nx  y\n"
    assert formatter.writes
    assert "".join(formatter.writes) == formatter.getvalue()
