from io import StringIO

import click
from click.testing import CliRunner


class TestClickExceptionHints:
    @staticmethod
    def _add_hint(exc, message):
        add_hint = getattr(exc, "add_hint", None)
        assert callable(add_hint), "ClickException.add_hint must be callable"
        return add_hint(message)

    def test_add_hint_is_chainable_and_stringifies(self):
        class ChangingValue:
            def __init__(self):
                self.value = "first"

            def __str__(self):
                return self.value

        exc = click.ClickException("broken")
        value = ChangingValue()

        returned = self._add_hint(exc, value)
        assert returned is exc
        value.value = "changed later"
        assert self._add_hint(exc, 7) is exc

        stream = StringIO()
        exc.show(file=stream)
        assert stream.getvalue() == "Error: broken\nHint: first\nHint: 7\n"
        assert exc.message == "broken"
        assert exc.format_message() == "broken"

    def test_click_exception_show_appends_hints(self):
        exc = click.ClickException("broken")
        self._add_hint(exc, "retry")
        self._add_hint(exc, "status 7")
        self._add_hint(exc, "")

        stream = StringIO()
        exc.show(file=stream)

        assert stream.getvalue() == (
            "Error: broken\n"
            "Hint: retry\n"
            "Hint: status 7\n"
            "Hint:\n"
        )

    def test_multiline_hint_alignment(self):
        exc = click.ClickException("broken")
        self._add_hint(exc, "first line\nsecond line\nthird line")

        stream = StringIO()
        exc.show(file=stream)

        assert stream.getvalue() == (
            "Error: broken\n"
            "Hint: first line\n"
            "      second line\n"
            "      third line\n"
        )

    def test_hints_share_destination_and_color(self):
        class StyledClickException(click.ClickException):
            def format_message(self):
                return click.style(self.message, fg="red")

        command = click.Command("cli")
        styled_hint = click.style("repair", fg="blue")

        with click.Context(command, color=True):
            click_exc = StyledClickException("broken")

        self._add_hint(click_exc, styled_hint)
        click_stream = StringIO()
        other_stream = StringIO()
        click_exc.show(file=click_stream)

        assert other_stream.getvalue() == ""
        assert click_stream.getvalue() == (
            f"Error: {click.style('broken', fg='red')}\n"
            f"Hint: {styled_hint}\n"
        )

        usage_ctx = click.Context(command, info_name="cli", color=True)
        usage_exc = click.UsageError(click.style("bad input", fg="red"), usage_ctx)
        self._add_hint(usage_exc, styled_hint)
        usage_stream = StringIO()
        usage_exc.show(file=usage_stream)

        output = usage_stream.getvalue()
        assert other_stream.getvalue() == ""
        assert f"Error: {click.style('bad input', fg='red')}\n" in output
        assert output.endswith(f"Hint: {styled_hint}\n")

    def test_hints_survive_nested_dispatch(self):
        runner = CliRunner()
        expected = click.UsageError("nested failure")
        self._add_hint(expected, "run the repair command")

        @click.group()
        def cli():
            pass

        @cli.group()
        def nested():
            pass

        @nested.command()
        def fail():
            raise expected

        result = runner.invoke(cli, ["nested", "fail"])

        assert result.exit_code == 2
        assert result.exception is expected
        assert result.output.endswith(
            "Error: nested failure\nHint: run the repair command\n"
        )

    def test_no_hints_preserve_existing_output(self):
        exc = click.ClickException("broken")
        stream = StringIO()
        exc.show(file=stream)

        assert stream.getvalue() == "Error: broken\n"
        assert exc.message == "broken"
        assert exc.format_message() == "broken"
        assert str(exc) == "broken"

        @click.command()
        def cli():
            raise exc

        result = CliRunner().invoke(cli)
        assert result.exit_code == 1
        assert result.exception is exc
        assert result.stdout == ""
        assert result.stderr == "Error: broken\n"
        assert result.output == "Error: broken\n"
        assert result.exc_info is not None
        assert result.exc_info[1] is exc

    def test_existing_errors_do_not_gain_hints(self):
        cli = click.Group("cli")
        result = CliRunner().invoke(cli, ["unknown"])

        assert result.exit_code == 2
        assert isinstance(result.exception, click.UsageError)
        assert "No such command 'unknown'." in result.output
        assert "Hint:" not in result.output
        assert result.exception.message == "No such command 'unknown'."

    def test_usage_error_hint_order(self):
        command = click.Command("cli")
        ctx = click.Context(command, info_name="cli")
        exc = click.UsageError("bad input", ctx)
        self._add_hint(exc, "choose another value")

        stream = StringIO()
        exc.show(file=stream)
        output = stream.getvalue()

        usage_pos = output.index("Usage: cli [OPTIONS]")
        help_pos = output.index("Try 'cli --help' for help.")
        error_pos = output.index("Error: bad input")
        hint_pos = output.index("Hint: choose another value")
        assert usage_pos < help_pos < error_pos < hint_pos
        assert output.endswith("Error: bad input\nHint: choose another value\n")
