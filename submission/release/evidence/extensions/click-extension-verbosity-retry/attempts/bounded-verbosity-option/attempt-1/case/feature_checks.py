import pytest

import click
from click.core import ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner


def _runner():
    return CliRunner()


def _completion_values(command, args, incomplete):
    complete = ShellComplete(command, {}, command.name, "_CLI_COMPLETE")
    return [item.value for item in complete.get_completions(args, incomplete)]


def test_verbosity_option_public_api():
    assert hasattr(click, "verbosity_option")
    assert callable(click.verbosity_option)

    @click.command()
    @click.verbosity_option()
    def cli(verbosity):
        click.echo(f"{verbosity}:{type(verbosity).__name__}")

    result = _runner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0:int\n"

    exposed = [param for param in cli.params if param.expose_value]
    assert [param.name for param in exposed] == ["verbosity"]


def test_custom_positive_declarations():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option("-d", "--debug-verbosity")
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(cli, ["-d", "--debug-verbosity"])
    assert result.exit_code == 0, result.output
    assert result.output == "1\n"

    help_result = runner.invoke(cli, ["--help"])
    assert help_result.exit_code == 0
    assert "-d" in help_result.output
    assert "--debug-verbosity" in help_result.output
    assert "-v" not in help_result.output
    assert "--verbose" not in help_result.output


def test_default_quiet_declarations():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(min=-3, max=3)
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    short_result = runner.invoke(cli, ["-q"])
    assert short_result.exit_code == 0, short_result.output
    assert short_result.output == "-1\n"

    long_result = runner.invoke(cli, ["--quiet"])
    assert long_result.exit_code == 0, long_result.output
    assert long_result.output == "-1\n"


def test_custom_quiet_declarations():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(quiet_decls="--silent", min=-3, max=3)
    def one(verbosity):
        click.echo(verbosity)

    @click.command()
    @click.verbosity_option(quiet_decls=("-s", "--silent"), min=-3, max=3)
    def two(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(one, ["--silent"])
    assert result.exit_code == 0, result.output
    assert result.output == "-1\n"

    result = runner.invoke(two, ["-s", "--silent"])
    assert result.exit_code == 0, result.output
    assert result.output == "-2\n"

    help_result = runner.invoke(two, ["--help"])
    assert "-s" in help_result.output
    assert "--silent" in help_result.output
    assert "-q" not in help_result.output
    assert "--quiet" not in help_result.output


def test_quiet_control_can_be_disabled():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(quiet_decls=None, max=3)
    def none_disabled(verbosity):
        click.echo(verbosity)

    @click.command()
    @click.verbosity_option(quiet_decls=(), max=3)
    def empty_disabled(verbosity):
        click.echo(verbosity)

    runner = _runner()
    for command in (none_disabled, empty_disabled):
        result = runner.invoke(command, ["-v"])
        assert result.exit_code == 0, result.output
        assert result.output == "1\n"

        help_result = runner.invoke(command, ["--help"])
        assert help_result.exit_code == 0
        assert "--verbose" in help_result.output
        assert "--quiet" not in help_result.output
        assert "-q" not in help_result.output


def test_verbosity_deltas_follow_command_line_order():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(min=-1, max=1)
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(cli, ["-v", "-v", "-q"])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"

    result = runner.invoke(cli, ["-q", "-q", "-v"])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"

    result = runner.invoke(cli, ["-v", "-q", "-v"])
    assert result.exit_code == 0, result.output
    assert result.output == "1\n"


def test_repeated_short_verbosity():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(min=-5, max=5)
    def cli(verbosity):
        click.echo(verbosity)

    result = _runner().invoke(cli, ["-vvv"])
    assert result.exit_code == 0, result.output
    assert result.output == "3\n"


def test_verbosity_clamps_at_bounds():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(default=1, min=-1, max=1)
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(cli, ["-v", "-v"])
    assert result.exit_code == 0, result.output
    assert result.output == "1\n"

    result = runner.invoke(cli, ["-q", "-q", "-q"])
    assert result.exit_code == 0, result.output
    assert result.output == "-1\n"

    @click.command()
    @click.verbosity_option(default=2, min=2, max=2)
    def fixed(verbosity):
        click.echo(verbosity)

    for args in ([], ["-v"], ["-q"], ["-v", "-q"]):
        result = runner.invoke(fixed, args)
        assert result.exit_code == 0, result.output
        assert result.output == "2\n"


def test_verbosity_baseline_precedence():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(default=-1, min=-2, max=2, envvar="APP_LEVEL")
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(
        cli,
        ["-v"],
        env={"APP_LEVEL": "1"},
        default_map={"verbosity": 0},
    )
    assert result.exit_code == 0, result.output
    assert result.output == "2\n"

    result = runner.invoke(cli, ["-v"], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "2\n"

    result = runner.invoke(cli, ["-v"])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"

    result = runner.invoke(cli, [], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "1\n"


def test_verbosity_parameter_source():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(default=-1, min=-2, max=2, envvar="APP_LEVEL")
    @click.pass_context
    def cli(ctx, verbosity):
        source = ctx.get_parameter_source("verbosity")
        click.echo(f"{verbosity}:{source.name}")

    runner = _runner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "-1:DEFAULT\n"

    result = runner.invoke(cli, [], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "1:DEFAULT_MAP\n"

    result = runner.invoke(cli, [], env={"APP_LEVEL": "1"})
    assert result.exit_code == 0, result.output
    assert result.output == "1:ENVIRONMENT\n"

    result = runner.invoke(cli, ["-q"], env={"APP_LEVEL": "1"})
    assert result.exit_code == 0, result.output
    assert result.output == "0:COMMANDLINE\n"

    result = runner.invoke(cli, ["-v"], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "2:COMMANDLINE\n"


def test_invalid_runtime_verbosity_baseline():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(min=-2, max=2, envvar="APP_LEVEL")
    def cli(verbosity):
        click.echo(verbosity)

    runner = _runner()
    result = runner.invoke(cli, [], env={"APP_LEVEL": "not-an-integer"})
    assert result.exit_code == 2
    assert "Invalid value" in result.output

    result = runner.invoke(cli, [], default_map={"verbosity": 3})
    assert result.exit_code == 2
    assert "Invalid value" in result.output


def test_verbosity_option_rejects_inverted_range():
    assert callable(getattr(click, "verbosity_option", None))
    with pytest.raises(ValueError, match="min must be less than or equal to max"):
        click.verbosity_option(min=2, max=1)


def test_verbosity_option_rejects_out_of_range_default():
    assert callable(getattr(click, "verbosity_option", None))
    with pytest.raises(ValueError, match="default must be between min and max"):
        click.verbosity_option(default=2, min=-1, max=1)


def test_verbosity_option_rejects_non_integer_default():
    assert callable(getattr(click, "verbosity_option", None))
    with pytest.raises(ValueError, match="default must be between min and max"):
        click.verbosity_option(default="not-an-integer")


def test_verbosity_help_lists_both_controls():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option()
    def cli(verbosity):
        pass

    runner = _runner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "-v" in result.output
    assert "--verbose" in result.output
    assert "Increase verbosity." in result.output
    assert "-q" in result.output
    assert "--quiet" in result.output
    assert "Decrease verbosity." in result.output

    @click.command()
    @click.verbosity_option(hidden=True)
    def hidden(verbosity):
        pass

    hidden_result = runner.invoke(hidden, ["--help"])
    assert hidden_result.exit_code == 0
    assert "--verbose" not in hidden_result.output
    assert "--quiet" not in hidden_result.output


def test_verbosity_positive_help_override():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option(help="Show progressively more diagnostics.")
    def cli(verbosity):
        pass

    result = _runner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Show progressively more diagnostics." in result.output
    assert "Increase verbosity." not in result.output
    assert "Decrease verbosity." in result.output


def test_verbosity_option_name_completion():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option("-d", "--debug-verbosity", quiet_decls=("-s", "--silent"))
    def cli(verbosity):
        pass

    assert _completion_values(cli, [], "-") == [
        "-d",
        "--debug-verbosity",
        "-s",
        "--silent",
        "--help",
    ]
    assert _completion_values(cli, [], "--d") == ["--debug-verbosity"]
    assert _completion_values(cli, [], "--s") == ["--silent"]


def test_verbosity_completion_after_control_use():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.verbosity_option()
    def cli(verbosity):
        pass

    initial = _completion_values(cli, [], "-")
    assert "-v" in initial
    assert "--verbose" in initial
    assert "-q" in initial
    assert "--quiet" in initial

    after_verbose = _completion_values(cli, ["-v"], "-")
    assert "-v" not in after_verbose
    assert "--verbose" not in after_verbose
    assert "-q" in after_verbose
    assert "--quiet" in after_verbose

    after_quiet = _completion_values(cli, ["-q"], "-")
    assert "-q" not in after_quiet
    assert "--quiet" not in after_quiet
    assert "-v" in after_quiet
    assert "--verbose" in after_quiet


def test_ordinary_count_option_unchanged():
    events = []

    def record(ctx, param, value):
        events.append((value, ctx.get_parameter_source(param.name)))
        return value

    @click.command()
    @click.option(
        "-v",
        count=True,
        type=click.IntRange(0, 3),
        help="Verbosity",
        callback=record,
    )
    def cli(v):
        click.echo(v)

    runner = _runner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"
    assert events[-1] == (0, ParameterSource.DEFAULT)

    result = runner.invoke(cli, ["-vvv"])
    assert result.exit_code == 0, result.output
    assert result.output == "3\n"
    assert events[-1] == (3, ParameterSource.COMMANDLINE)

    result = runner.invoke(cli, ["-vvvv"])
    assert result.exit_code == 2
    assert "not in the range" in result.output

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Verbosity" in result.output


def test_feature_switch_arbitration_unchanged():
    @click.command()
    @click.option("--lower", "case", flag_value="lower")
    @click.option("--upper", "case", flag_value="upper", default=True)
    @click.pass_context
    def cli(ctx, case):
        source = ctx.get_parameter_source("case")
        click.echo(f"{case}:{source.name}")

    runner = _runner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "upper:DEFAULT\n"

    result = runner.invoke(cli, ["--lower"])
    assert result.exit_code == 0, result.output
    assert result.output == "lower:COMMANDLINE\n"

    result = runner.invoke(cli, ["--upper"], default_map={"case": "lower"})
    assert result.exit_code == 0, result.output
    assert result.output == "upper:COMMANDLINE\n"


def test_verbosity_option_decorator_stacking():
    assert callable(getattr(click, "verbosity_option", None))

    @click.command()
    @click.option("--name", default="first")
    @click.verbosity_option(min=-3, max=3)
    @click.argument("target")
    def outer(name, verbosity, target):
        click.echo(f"{name}|{verbosity}|{target}")

    @click.command()
    @click.verbosity_option(min=-3, max=3)
    @click.option("--name", default="second")
    @click.argument("target")
    def inner(verbosity, name, target):
        click.echo(f"{name}|{verbosity}|{target}")

    runner = _runner()
    result = runner.invoke(outer, ["--name", "A", "-v", "item"])
    assert result.exit_code == 0, result.output
    assert result.output == "A|1|item\n"

    result = runner.invoke(inner, ["item", "-q", "--name", "B"])
    assert result.exit_code == 0, result.output
    assert result.output == "B|-1|item\n"

    for command in (outer, inner):
        exposed_names = [param.name for param in command.params if param.expose_value]
        assert exposed_names.count("verbosity") == 1
        assert "name" in exposed_names
        assert "target" in exposed_names


def test_verbosity_option_callback_order_compatibility():
    assert callable(getattr(click, "verbosity_option", None))
    events = []

    def eager_callback(ctx, param, value):
        events.append("eager")
        return value

    def first_callback(ctx, param, value):
        events.append("first")
        return value

    def second_callback(ctx, param, value):
        events.append("second")
        return value

    @click.command()
    @click.option("--second", callback=second_callback)
    @click.verbosity_option(min=-3, max=3)
    @click.option("--first", callback=first_callback)
    @click.option("--eager", is_flag=True, is_eager=True, callback=eager_callback)
    def cli(second, verbosity, first, eager):
        click.echo(f"{first}|{verbosity}|{second}|{eager}")

    result = _runner().invoke(
        cli,
        ["--second", "B", "-v", "--first", "A", "--eager"],
    )
    assert result.exit_code == 0, result.output
    assert result.output == "A|1|B|True\n"
    assert events == ["eager", "second", "first"]
