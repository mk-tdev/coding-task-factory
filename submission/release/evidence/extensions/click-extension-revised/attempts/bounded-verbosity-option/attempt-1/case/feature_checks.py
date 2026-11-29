import ast
import inspect

import pytest

import click
import click.decorators
from click.core import ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner


def _verbosity_option():
    public = getattr(click, "verbosity_option", None)
    internal = getattr(click.decorators, "verbosity_option", None)
    assert callable(public), "click.verbosity_option must be a callable public API"
    assert callable(internal), "click.decorators.verbosity_option must be callable"
    assert public is internal
    return public


def _completion_words(command, args, incomplete):
    complete = ShellComplete(command, {}, command.name, "_CLI_COMPLETE")
    return [item.value for item in complete.get_completions(args, incomplete)]


def test_public_verbosity_option_api():
    verbosity_option = _verbosity_option()
    seen = []

    @click.command()
    @verbosity_option()
    def cli(verbosity):
        seen.append(verbosity)
        click.echo(verbosity)

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"
    assert seen == [0]

    option_spellings = {spelling for param in cli.params for spelling in param.opts}
    assert {"-v", "--verbose"}.issubset(option_spellings)


def test_custom_and_disabled_quiet_declarations():
    verbosity_option = _verbosity_option()

    @click.command()
    @verbosity_option("--debug-verbose", quiet_decls=("-s", "--silent"))
    def custom(verbosity):
        click.echo(verbosity)

    runner = CliRunner()
    result = runner.invoke(custom, ["--debug-verbose", "-s", "-s"])
    assert result.exit_code == 0, result.output
    assert result.output == "-1\n"
    assert {param.name for param in custom.params} == {"verbosity"}
    spellings = {spelling for param in custom.params for spelling in param.opts}
    assert spellings == {"--debug-verbose", "-s", "--silent"}

    @click.command()
    @verbosity_option(quiet_decls=())
    def positive_only(verbosity):
        click.echo(verbosity)

    spellings = {spelling for param in positive_only.params for spelling in param.opts}
    assert spellings == {"-v", "--verbose"}
    result = runner.invoke(positive_only, ["-q"])
    assert result.exit_code == 2
    assert "No such option" in result.output


def test_ordered_clamped_verbosity_deltas():
    verbosity_option = _verbosity_option()

    @click.command()
    @verbosity_option(default=0, min=-1, max=1)
    def cli(verbosity):
        click.echo(verbosity)

    runner = CliRunner()

    result = runner.invoke(cli, ["-v", "-v", "-q"])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"

    result = runner.invoke(cli, ["-q", "-q", "-v"])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"

    result = runner.invoke(cli, ["-vv"])
    assert result.exit_code == 0, result.output
    assert result.output == "1\n"

    result = runner.invoke(cli, ["-qq"])
    assert result.exit_code == 0, result.output
    assert result.output == "-1\n"

    @click.command()
    @verbosity_option(default=1, min=-1, max=1)
    def from_upper_bound(verbosity):
        click.echo(verbosity)

    result = runner.invoke(from_upper_bound, ["-qq"])
    assert result.exit_code == 0, result.output
    assert result.output == "-1\n"


def test_verbosity_baseline_and_parameter_source():
    verbosity_option = _verbosity_option()

    @click.command()
    @verbosity_option(default=0, envvar="VERBOSITY")
    @click.pass_context
    def cli(ctx, verbosity):
        source = ctx.get_parameter_source("verbosity")
        click.echo(f"{verbosity}:{source.name}")

    runner = CliRunner()

    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0:DEFAULT\n"

    result = runner.invoke(cli, [], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "1:DEFAULT_MAP\n"

    result = runner.invoke(cli, ["-q"], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "0:COMMANDLINE\n"

    result = runner.invoke(cli, [], env={"VERBOSITY": "-1"})
    assert result.exit_code == 0, result.output
    assert result.output == "-1:ENVIRONMENT\n"

    result = runner.invoke(
        cli,
        ["-q"],
        env={"VERBOSITY": "-1"},
        default_map={"verbosity": 1},
    )
    assert result.exit_code == 0, result.output
    assert result.output == "-1:COMMANDLINE\n"


def test_verbosity_range_validation():
    verbosity_option = _verbosity_option()

    with pytest.raises(ValueError) as inverted:
        verbosity_option(min=2, max=1)
    inverted_message = str(inverted.value)
    assert "2" in inverted_message and "1" in inverted_message

    with pytest.raises(ValueError) as bad_default:
        verbosity_option(default=3, min=-1, max=1)
    default_message = str(bad_default.value)
    assert "3" in default_message
    assert "-1" in default_message and "1" in default_message

    @click.command()
    @verbosity_option(envvar="VERBOSITY", min=-1, max=1)
    def cli(verbosity):
        click.echo(verbosity)

    runner = CliRunner()

    result = runner.invoke(cli, [], env={"VERBOSITY": "not-an-int"})
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    assert "verbose" in result.output.lower() or "verbosity" in result.output.lower()

    result = runner.invoke(cli, [], default_map={"verbosity": 2})
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    assert "verbose" in result.output.lower() or "verbosity" in result.output.lower()


def test_verbosity_help_output():
    verbosity_option = _verbosity_option()

    @click.command()
    @verbosity_option()
    def cli(verbosity):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "-v, --verbose" in result.output
    assert "Increase verbosity." in result.output
    assert "-q, --quiet" in result.output
    assert "Decrease verbosity." in result.output

    @click.command()
    @verbosity_option(quiet_decls=())
    def no_quiet(verbosity):
        pass

    result = CliRunner().invoke(no_quiet, ["--help"])
    assert result.exit_code == 0, result.output
    assert "-v, --verbose" in result.output
    assert "--quiet" not in result.output
    assert "-q" not in result.output


def test_verbosity_option_completion():
    verbosity_option = _verbosity_option()

    @click.command()
    @verbosity_option()
    def cli(verbosity):
        pass

    initial = _completion_words(cli, [], "-")
    assert "-v" in initial
    assert "--verbose" in initial
    assert "-q" in initial
    assert "--quiet" in initial

    repeated_positive = _completion_words(cli, ["-v"], "-")
    assert "-v" in repeated_positive
    assert "--verbose" in repeated_positive

    repeated_negative = _completion_words(cli, ["-q"], "--")
    assert "--quiet" in repeated_negative

    @click.command()
    @verbosity_option("--loud", quiet_decls=("--silent",))
    def custom(verbosity):
        pass

    assert _completion_words(custom, [], "--") == ["--loud", "--silent", "--help"]


def test_verbosity_option_decorator_stacking():
    verbosity_option = _verbosity_option()
    calls = []

    @click.command()
    @click.option("--name", default="world")
    @verbosity_option()
    @click.argument("item")
    def cli(item, verbosity, name):
        calls.append((item, verbosity, name))
        click.echo(f"{item}:{verbosity}:{name}")

    result = CliRunner().invoke(cli, ["thing", "-v", "--name", "Ada"])
    assert result.exit_code == 0, result.output
    assert result.output == "thing:1:Ada\n"
    assert calls == [("thing", 1, "Ada")]
    assert [param.name for param in cli.params].count("verbosity") >= 1
    assert "quiet" not in {param.name for param in cli.params}


def test_existing_option_semantics_preserved():
    events = []

    def record(ctx, param, value):
        events.append((param.name, value, ctx.get_parameter_source(param.name)))
        return value

    @click.command()
    @click.option("-v", count=True, callback=record)
    @click.option("--feature/--no-feature", default=True, callback=record)
    def cli(v, feature):
        click.echo(f"{v}:{feature}")

    result = CliRunner().invoke(cli, ["-vv", "--no-feature"])
    assert result.exit_code == 0, result.output
    assert result.output == "2:False\n"
    assert events == [
        ("v", 2, ParameterSource.COMMANDLINE),
        ("feature", False, ParameterSource.COMMANDLINE),
    ]


def test_verbosity_option_python310_compatible_api():
    verbosity_option = _verbosity_option()
    signature = inspect.signature(verbosity_option)
    assert "default" in signature.parameters
    assert "min" in signature.parameters
    assert "max" in signature.parameters
    assert signature.parameters["default"].default == 0
    assert signature.parameters["min"].default == -1
    assert signature.parameters["max"].default == 1

    source = inspect.getsource(click.decorators)
    ast.parse(source, filename="click/decorators.py", feature_version=(3, 10))


def test_undecorated_commands_are_unchanged():
    @click.command()
    @click.option("--value", default="base")
    @click.pass_context
    def cli(ctx, value):
        source = ctx.get_parameter_source("value")
        click.echo(f"{value}:{source.name}")

    assert [param.name for param in cli.params] == ["value"]

    runner = CliRunner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "base:DEFAULT\n"

    help_result = runner.invoke(cli, ["--help"])
    assert help_result.exit_code == 0, help_result.output
    assert "--value" in help_result.output
    assert "--verbose" not in help_result.output
    assert "--quiet" not in help_result.output

    completions = _completion_words(cli, [], "--")
    assert completions == ["--value", "--help"]
