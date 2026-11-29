import pytest

import click
from click.core import ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner


def _api():
    value = getattr(click, "verbosity_option", None)
    assert callable(value)
    return value


def _invoke(command, args=(), **kwargs):
    return CliRunner().invoke(command, list(args), **kwargs)


def _values(command, args, incomplete):
    complete = ShellComplete(command, {}, command.name, "_CLI_COMPLETE")
    return [item.value for item in complete.get_completions(args, incomplete)]


def _command(**config):
    decorator = _api()

    @click.command()
    @decorator(**config)
    def cli(verbosity):
        click.echo(repr(verbosity))

    return cli


def test_verbosity_option_public_api():
    decorator = _api()

    @click.command()
    @decorator()
    def cli(verbosity):
        click.echo(f"{verbosity}:{type(verbosity).__name__}")

    result = _invoke(cli)
    assert result.exit_code == 0, result.output
    assert result.output == "0:int\n"
    exposed = [param.name for param in cli.params if param.expose_value]
    assert exposed.count("verbosity") == 1
    assert set(exposed) == {"verbosity"}


def test_custom_positive_declarations():
    decorator = _api()

    @click.command()
    @decorator("-d", "--debug-verbosity", min=-3, max=3)
    def cli(verbosity):
        click.echo(verbosity)

    result = _invoke(cli, ["-d", "--debug-verbosity"])
    assert result.exit_code == 0, result.output
    assert result.output == "2\n"
    help_result = _invoke(cli, ["--help"])
    assert help_result.exit_code == 0
    assert "-d" in help_result.output
    assert "--debug-verbosity" in help_result.output
    assert "--verbose" not in help_result.output


def test_default_quiet_declarations():
    cli = _command(min=-3, max=3)
    for spelling in ("-q", "--quiet"):
        result = _invoke(cli, [spelling])
        assert result.exit_code == 0, result.output
        assert result.output == "-1\n"


def test_custom_quiet_declarations():
    decorator = _api()

    @click.command()
    @decorator(quiet_decls="--silent", min=-3, max=3)
    def one(verbosity):
        click.echo(verbosity)

    @click.command()
    @decorator(quiet_decls=("-s", "--silent"), min=-3, max=3)
    def two(verbosity):
        click.echo(verbosity)

    assert _invoke(one, ["--silent"]).output == "-1\n"
    result = _invoke(two, ["-s", "--silent"])
    assert result.exit_code == 0, result.output
    assert result.output == "-2\n"
    help_result = _invoke(two, ["--help"])
    assert "-s" in help_result.output
    assert "--silent" in help_result.output
    assert "--quiet" not in help_result.output


def test_quiet_control_can_be_disabled():
    for quiet_decls in (None, ()):
        cli = _command(quiet_decls=quiet_decls, max=3)
        assert _invoke(cli, ["-v"]).output == "1\n"
        help_result = _invoke(cli, ["--help"])
        assert help_result.exit_code == 0
        assert "--verbose" in help_result.output
        assert "--quiet" not in help_result.output
        result = _invoke(cli, ["-q"])
        assert result.exit_code == 2
        assert "No such option" in result.output


def test_verbosity_deltas_follow_command_line_order():
    cli = _command(min=-1, max=1)
    cases = [
        (["-v", "-v", "-q"], 0),
        (["-q", "-q", "-v"], 0),
        (["-v", "-q", "-v"], 1),
        (["-q", "-v", "-q"], -1),
    ]
    for args, expected in cases:
        result = _invoke(cli, args)
        assert result.exit_code == 0, result.output
        assert result.output == f"{expected!r}\n"


def test_repeated_short_verbosity():
    cli = _command(min=-5, max=5)
    result = _invoke(cli, ["-vvv"])
    assert result.exit_code == 0, result.output
    assert result.output == "3\n"


def test_verbosity_clamps_at_bounds():
    cli = _command(default=1, min=-1, max=1)
    assert _invoke(cli, ["-v", "-v"]).output == "1\n"
    assert _invoke(cli, ["-q", "-q", "-q"]).output == "-1\n"
    fixed = _command(default=2, min=2, max=2)
    for args in ([], ["-v"], ["-q"], ["-v", "-q"]):
        result = _invoke(fixed, args)
        assert result.exit_code == 0, result.output
        assert result.output == "2\n"


def test_verbosity_baseline_precedence():
    cli = _command(default=-1, min=-2, max=2, envvar="APP_LEVEL")
    result = _invoke(
        cli, ["-v"], env={"APP_LEVEL": "1"}, default_map={"verbosity": 0}
    )
    assert result.exit_code == 0, result.output
    assert result.output == "2\n"
    result = _invoke(cli, ["-v"], default_map={"verbosity": 1})
    assert result.exit_code == 0, result.output
    assert result.output == "2\n"
    assert _invoke(cli, ["-v"]).output == "0\n"
    assert _invoke(cli, [], default_map={"verbosity": 1}).output == "1\n"


def test_verbosity_parameter_source():
    decorator = _api()

    @click.command()
    @decorator(default=-1, min=-2, max=2, envvar="APP_LEVEL")
    @click.pass_context
    def cli(ctx, verbosity):
        source = ctx.get_parameter_source("verbosity")
        click.echo(f"{verbosity}:{source.name}")

    cases = [
        ([], {}, "-1:DEFAULT\n"),
        ([], {"default_map": {"verbosity": 1}}, "1:DEFAULT_MAP\n"),
        ([], {"env": {"APP_LEVEL": "1"}}, "1:ENVIRONMENT\n"),
        (["-q"], {"env": {"APP_LEVEL": "1"}}, "0:COMMANDLINE\n"),
        (["-v"], {"default_map": {"verbosity": 1}}, "2:COMMANDLINE\n"),
    ]
    for args, kwargs, expected in cases:
        result = _invoke(cli, args, **kwargs)
        assert result.exit_code == 0, result.output
        assert result.output == expected


def test_invalid_runtime_verbosity_baseline():
    cli = _command(min=-2, max=2, envvar="APP_LEVEL")
    result = _invoke(cli, [], env={"APP_LEVEL": "not-an-integer"})
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    result = _invoke(cli, [], default_map={"verbosity": 3})
    assert result.exit_code == 2
    assert "Invalid value" in result.output


def test_verbosity_option_rejects_inverted_range():
    with pytest.raises(ValueError, match="min must be less than or equal to max"):
        _api()(min=2, max=1)


def test_verbosity_option_rejects_out_of_range_default():
    with pytest.raises(ValueError, match="default must be between min and max"):
        _api()(default=2, min=-1, max=1)


def test_verbosity_option_rejects_non_integer_default():
    with pytest.raises(ValueError, match="default must be between min and max"):
        _api()(default="not-an-integer")


def test_verbosity_help_lists_both_controls():
    cli = _command()
    result = _invoke(cli, ["--help"])
    assert result.exit_code == 0
    for text in ("-v", "--verbose", "Increase verbosity.", "-q", "--quiet", "Decrease verbosity."):
        assert text in result.output

    hidden = _command(hidden=True)
    hidden_result = _invoke(hidden, ["--help"])
    assert hidden_result.exit_code == 0
    assert "--verbose" not in hidden_result.output
    assert "--quiet" not in hidden_result.output


def test_verbosity_positive_help_override():
    cli = _command(help="Show progressively more diagnostics.")
    result = _invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Show progressively more diagnostics." in result.output
    assert "Increase verbosity." not in result.output
    assert "Decrease verbosity." in result.output


def test_verbosity_option_name_completion():
    decorator = _api()

    @click.command()
    @decorator("-d", "--debug-verbosity", quiet_decls=("-s", "--silent"))
    def cli(verbosity):
        pass

    values = _values(cli, [], "-")
    for spelling in ("-d", "--debug-verbosity", "-s", "--silent"):
        assert spelling in values
    assert _values(cli, [], "--d") == ["--debug-verbosity"]
    assert _values(cli, [], "--s") == ["--silent"]


def test_verbosity_completion_after_control_use():
    cli = _command()
    initial = _values(cli, [], "-")
    for spelling in ("-v", "--verbose", "-q", "--quiet"):
        assert spelling in initial

    after_verbose = _values(cli, ["-v"], "-")
    assert "-v" not in after_verbose
    assert "--verbose" not in after_verbose
    assert "-q" in after_verbose
    assert "--quiet" in after_verbose

    after_quiet = _values(cli, ["-q"], "-")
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
    @click.option("-v", count=True, type=click.IntRange(0, 3), help="Verbosity", callback=record)
    def cli(v):
        click.echo(v)

    result = _invoke(cli)
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"
    assert events[-1] == (0, ParameterSource.DEFAULT)
    result = _invoke(cli, ["-vvv"])
    assert result.exit_code == 0, result.output
    assert result.output == "3\n"
    assert events[-1] == (3, ParameterSource.COMMANDLINE)
    result = _invoke(cli, ["-vvvv"])
    assert result.exit_code == 2
    assert "not in the range" in result.output
    assert "Verbosity" in _invoke(cli, ["--help"]).output


def test_feature_switch_arbitration_unchanged():
    @click.command()
    @click.option("--lower", "case", flag_value="lower")
    @click.option("--upper", "case", flag_value="upper", default=True)
    @click.pass_context
    def cli(ctx, case):
        click.echo(f"{case}:{ctx.get_parameter_source('case').name}")

    result = _invoke(cli)
    assert result.exit_code == 0, result.output
    assert result.output == "upper:DEFAULT\n"
    result = _invoke(cli, ["--lower"])
    assert result.exit_code == 0, result.output
    assert result.output == "lower:COMMANDLINE\n"
    result = _invoke(cli, ["--upper"], default_map={"case": "lower"})
    assert result.exit_code == 0, result.output
    assert result.output == "upper:COMMANDLINE\n"


def test_verbosity_option_decorator_stacking():
    decorator = _api()

    @click.command()
    @click.option("--name", default="first")
    @decorator(min=-3, max=3)
    @click.argument("target")
    def outer(name, verbosity, target):
        click.echo(f"{name}|{verbosity}|{target}")

    @click.command()
    @decorator(min=-3, max=3)
    @click.option("--name", default="second")
    @click.argument("target")
    def inner(verbosity, name, target):
        click.echo(f"{name}|{verbosity}|{target}")

    result = _invoke(outer, ["--name", "A", "-v", "item"])
    assert result.exit_code == 0, result.output
    assert result.output == "A|1|item\n"
    result = _invoke(inner, ["item", "-q", "--name", "B"])
    assert result.exit_code == 0, result.output
    assert result.output == "B|-1|item\n"
    for command in (outer, inner):
        names = [param.name for param in command.params if param.expose_value]
        assert names.count("verbosity") == 1
        assert set(names) == {"name", "verbosity", "target"}


def test_verbosity_option_callback_order_compatibility():
    decorator = _api()
    events = []

    def callback(name):
        def record(ctx, param, value):
            events.append(name)
            return value
        return record

    @click.command()
    @click.option("--second", callback=callback("second"))
    @decorator(min=-3, max=3)
    @click.option("--first", callback=callback("first"))
    @click.option("--eager", is_flag=True, is_eager=True, callback=callback("eager"))
    def cli(second, verbosity, first, eager):
        click.echo(f"{first}|{verbosity}|{second}|{eager}")

    result = _invoke(cli, ["--second", "B", "-v", "--first", "A", "--eager"])
    assert result.exit_code == 0, result.output
    assert result.output == "A|1|B|True\n"
    assert events == ["eager", "second", "first"]
