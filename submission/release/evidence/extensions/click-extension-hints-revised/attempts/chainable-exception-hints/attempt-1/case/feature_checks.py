import io

import click
import pytest
from click.testing import CliRunner


def _require_add_hint(exc):
    add_hint = getattr(exc, "add_hint", None)
    assert callable(add_hint), "ClickException instances must provide callable add_hint"
    return add_hint


def test_add_hint_is_chainable_and_stringifies_immediately():
    class MutableHint:
        def __init__(self):
            self.value = "first"

        def __str__(self):
            return self.value

    class BrokenHint:
        def __str__(self):
            raise RuntimeError("cannot stringify")

    exc = click.ClickException("primary")
    add_hint = _require_add_hint(exc)
    hint = MutableHint()

    returned = add_hint(hint)
    assert returned is exc
    hint.value = "changed later"
    assert exc.add_hint("duplicate").add_hint("duplicate") is exc

    with pytest.raises(RuntimeError, match="cannot stringify"):
        exc.add_hint(BrokenHint())

    output = io.StringIO()
    exc.show(output)
    assert output.getvalue() == (
        "Error: primary\n"
        "Hint: first\n"
        "Hint: duplicate\n"
        "Hint: duplicate\n"
    )


def test_hints_do_not_change_primary_message():
    exc = click.ClickException("primary")
    _require_add_hint(exc)("additional detail")

    assert exc.message == "primary"
    assert str(exc) == "primary"
    assert exc.format_message() == "primary"


def test_show_renders_ordered_multiline_and_empty_hints():
    exc = click.ClickException("bad input")
    _require_add_hint(exc)("first line\nsecond line\n")
    exc.add_hint("")
    exc.add_hint("last")

    output = io.StringIO()
    exc.show(output)

    assert output.getvalue() == (
        "Error: bad input\n"
        "Hint: first line\n"
        "      second line\n"
        "      \n"
        "Hint:\n"
        "Hint: last\n"
    )


def test_hints_share_destination_and_color_policy():
    command = click.Command("tool")

    with click.Context(command, color=True):
        click_exc = click.ClickException(click.style("primary", fg="red"))
    _require_add_hint(click_exc)(click.style("detail", fg="green"))
    click_destination = io.StringIO()
    click_exc.show(click_destination)
    click_output = click_destination.getvalue()
    assert click_output == (
        f"Error: {click.style('primary', fg='red')}\n"
        f"Hint: {click.style('detail', fg='green')}\n"
    )

    usage_ctx = click.Context(command, info_name="tool", color=False)
    usage_exc = click.UsageError(click.style("invalid", fg="red"), usage_ctx)
    _require_add_hint(usage_exc)(click.style("try again", fg="green"))
    usage_destination = io.StringIO()
    usage_exc.show(usage_destination)
    usage_output = usage_destination.getvalue()
    assert "\x1b[" not in usage_output
    assert usage_output.endswith("Error: invalid\nHint: try again\n")


def test_usage_error_hints_follow_error_line():
    command = click.Command("tool")
    ctx = click.Context(command, info_name="tool")
    exc = click.UsageError("invalid", ctx)
    _require_add_hint(exc)("inspect the value")
    exc.add_hint("then retry")

    output = io.StringIO()
    exc.show(output)
    rendered = output.getvalue()

    usage_index = rendered.index("Usage: tool")
    help_index = rendered.index("Try 'tool --help' for help.")
    error_index = rendered.index("Error: invalid")
    first_hint_index = rendered.index("Hint: inspect the value")
    second_hint_index = rendered.index("Hint: then retry")
    assert usage_index < help_index < error_index < first_hint_index < second_hint_index
    assert rendered.endswith(
        "Error: invalid\nHint: inspect the value\nHint: then retry\n"
    )


def test_hints_survive_nested_dispatch():
    exc = click.ClickException("nested failure")
    _require_add_hint(exc)("nested hint")

    @click.group()
    def cli():
        pass

    @cli.group()
    def middle():
        pass

    @middle.command()
    def leaf():
        raise exc

    runner = CliRunner()
    propagated = runner.invoke(cli, ["middle", "leaf"], standalone_mode=False)
    assert propagated.exception is exc
    assert propagated.exit_code == 1

    handled = runner.invoke(cli, ["middle", "leaf"])
    assert handled.exception is exc
    assert handled.exit_code == 1
    assert handled.output.endswith("Error: nested failure\nHint: nested hint\n")


def test_no_hints_preserve_click_exception_output():
    exc = click.ClickException("plain failure")
    output = io.StringIO()
    exc.show(output)

    assert exc.message == "plain failure"
    assert str(exc) == "plain failure"
    assert exc.format_message() == "plain failure"
    assert exc.exit_code == 1
    assert output.getvalue() == "Error: plain failure\n"


def test_no_hints_preserve_usage_error_output():
    command = click.Command("tool")
    ctx = click.Context(command, info_name="tool")
    exc = click.UsageError("bad arguments", ctx)
    output = io.StringIO()
    exc.show(output)

    assert exc.message == "bad arguments"
    assert exc.format_message() == "bad arguments"
    assert exc.exit_code == 2
    assert output.getvalue() == (
        "Usage: tool [OPTIONS]\n"
        "Try 'tool --help' for help.\n"
        "\n"
        "Error: bad arguments\n"
    )


def test_existing_errors_do_not_gain_automatic_hints():
    @click.command()
    @click.option("--count", type=int, required=True)
    def cli(count):
        pass

    runner = CliRunner()
    missing = runner.invoke(cli, [])
    invalid = runner.invoke(cli, ["--count", "not-an-int"])

    assert missing.exit_code == 2
    assert "Missing option '--count'" in missing.output
    assert "Hint:" not in missing.output
    assert invalid.exit_code == 2
    assert "not a valid integer" in invalid.output
    assert "Hint:" not in invalid.output


def test_standalone_handling_keeps_exit_codes_and_capture():
    click_exc = click.ClickException("application failed")
    _require_add_hint(click_exc)("check configuration")

    @click.command()
    def app_error():
        raise click_exc

    usage_exc = click.UsageError("invalid invocation")
    _require_add_hint(usage_exc)("check arguments")

    @click.command()
    def usage_error():
        raise usage_exc

    runner = CliRunner()
    app_result = runner.invoke(app_error)
    assert app_result.exit_code == 1
    assert app_result.stderr == (
        "Error: application failed\nHint: check configuration\n"
    )
    assert app_result.stdout == ""
    assert app_result.output == app_result.stderr

    usage_result = runner.invoke(usage_error)
    assert usage_result.exit_code == 2
    assert usage_result.stderr.endswith(
        "Error: invalid invocation\nHint: check arguments\n"
    )
    assert usage_result.stdout == ""
    assert usage_result.output == usage_result.stderr


def test_add_hint_api_is_available_on_exception_subclasses():
    exception_classes = (
        click.ClickException,
        click.UsageError,
        click.BadParameter,
        click.MissingParameter,
        click.NoSuchOption,
        click.NoSuchCommand,
        click.BadOptionUsage,
        click.BadArgumentUsage,
        click.FileError,
    )

    for exception_class in exception_classes:
        assert callable(getattr(exception_class, "add_hint", None)), (
            f"{exception_class.__name__} must inherit the add_hint API"
        )

    instances = (
        click.BadParameter("bad"),
        click.MissingParameter("missing"),
        click.NoSuchOption("--bad"),
        click.NoSuchCommand("bad"),
        click.BadOptionUsage("--bad", "bad usage"),
        click.BadArgumentUsage("bad argument"),
        click.FileError("missing.txt"),
    )

    for exc in instances:
        returned = exc.add_hint("detail")
        assert returned is exc
