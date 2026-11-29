import ast
import os
from pathlib import Path

import pytest

import click
import click.decorators
from click.core import Command, Option, ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner


def _runner():
    return CliRunner()


def _invoke_value(command, args=None, **kwargs):
    result = _runner().invoke(
        command,
        args or [],
        standalone_mode=False,
        catch_exceptions=False,
        **kwargs,
    )
    assert result.exit_code == 0, result.output
    return result.return_value


def _completion_words(command, args, incomplete):
    completion = ShellComplete(command, {}, command.name, "_CLICK_COMPLETE")
    return [item.value for item in completion.get_completions(args, incomplete)]


def test_default_verbosity_option_api():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator()
    def cli(verbosity):
        return verbosity

    assert _invoke_value(cli) == 0
    assert _invoke_value(cli, ["-v"]) == 1
    assert _invoke_value(cli, ["--verbose"]) == 1
    assert [param.name for param in cli.params].count("verbosity") >= 1


def test_custom_and_disabled_quiet_declarations():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator("-d", "--debug", quiet_decls="--silent", min=-3, max=3)
    def custom(verbosity):
        return verbosity

    assert _invoke_value(custom, ["-d", "--debug", "--silent"]) == 1
    help_result = _runner().invoke(custom, ["--help"])
    assert help_result.exit_code == 0
    assert "-d" in help_result.output
    assert "--debug" in help_result.output
    assert "--silent" in help_result.output
    assert "--verbose" not in help_result.output
    assert "--quiet" not in help_result.output

    @click.command()
    @decorator(quiet_decls=())
    def no_quiet_tuple(verbosity):
        return verbosity

    @click.command()
    @decorator(quiet_decls=None)
    def no_quiet_none(verbosity):
        return verbosity

    assert _invoke_value(no_quiet_tuple, ["-v"]) == 1
    assert _invoke_value(no_quiet_none, ["--verbose"]) == 1

    for command in (no_quiet_tuple, no_quiet_none):
        result = _runner().invoke(command, ["--quiet"])
        assert result.exit_code == 2
        assert "No such option" in result.output


def test_ordered_clamped_verbosity_deltas():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator()
    def cli(verbosity):
        return verbosity

    assert _invoke_value(cli, ["-v", "-v", "-q"]) == 0
    assert _invoke_value(cli, ["-vv", "-q"]) == 0
    assert _invoke_value(cli, ["--verbose", "--quiet", "--quiet"]) == -1
    assert _invoke_value(cli, ["-q", "-v", "-v"]) == 1

    @click.command()
    @decorator(default=1, min=-1, max=1)
    def from_upper_bound(verbosity):
        return verbosity

    assert _invoke_value(from_upper_bound, ["-q", "-q", "-v"]) == 0


def test_verbosity_baselines_and_parameter_source():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator(default=0, min=-3, max=3, envvar="APP_VERBOSITY")
    @click.pass_context
    def cli(ctx, verbosity):
        return verbosity, ctx.get_parameter_source("verbosity")

    assert _invoke_value(cli) == (0, ParameterSource.DEFAULT)
    assert _invoke_value(cli, default_map={"verbosity": -2}) == (
        -2,
        ParameterSource.DEFAULT_MAP,
    )
    assert _invoke_value(
        cli,
        env={"APP_VERBOSITY": "2"},
        default_map={"verbosity": -2},
    ) == (2, ParameterSource.ENVIRONMENT)
    assert _invoke_value(
        cli,
        ["-q", "-v", "-v"],
        env={"APP_VERBOSITY": "2"},
        default_map={"verbosity": -2},
    ) == (3, ParameterSource.COMMANDLINE)

    bad = _runner().invoke(cli, [], env={"APP_VERBOSITY": "not-an-int"})
    assert bad.exit_code == 2
    assert "Invalid value" in bad.output


def test_verbosity_option_rejects_invalid_bounds_and_default():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    with pytest.raises(ValueError):
        decorator(min=2, max=1)
    with pytest.raises(ValueError):
        decorator(default=-2, min=-1, max=1)
    with pytest.raises(ValueError):
        decorator(default=2, min=-1, max=1)

    @click.command()
    @decorator(default=-1, min=-1, max=1)
    def lower(verbosity):
        return verbosity

    @click.command()
    @decorator(default=1, min=-1, max=1)
    def upper(verbosity):
        return verbosity

    assert _invoke_value(lower) == -1
    assert _invoke_value(upper) == 1


def test_verbosity_option_forwards_option_configuration():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    class CustomOption(click.Option):
        pass

    @click.command()
    @decorator(
        min=-2,
        max=2,
        help="Adjust diagnostic detail.",
        envvar="LEVEL",
        cls=CustomOption,
    )
    def cli(verbosity):
        return verbosity

    coordinated = [param for param in cli.params if param.name == "verbosity"]
    assert coordinated
    assert all(isinstance(param, CustomOption) for param in coordinated)
    assert _invoke_value(cli, env={"LEVEL": "1"}) == 1

    help_result = _runner().invoke(cli, ["--help"])
    assert help_result.exit_code == 0
    assert "Adjust diagnostic detail." in help_result.output

    @click.command()
    @decorator(hidden=True)
    def hidden(verbosity):
        return verbosity

    hidden_help = _runner().invoke(hidden, ["--help"])
    assert hidden_help.exit_code == 0
    for spelling in ("-v", "--verbose", "-q", "--quiet"):
        assert spelling not in hidden_help.output


def test_verbosity_help_and_completion():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator()
    def default_cli(verbosity):
        return verbosity

    help_result = _runner().invoke(default_cli, ["--help"])
    assert help_result.exit_code == 0
    for spelling in ("-v", "--verbose", "-q", "--quiet"):
        assert spelling in help_result.output

    words = _completion_words(default_cli, [], "-")
    for spelling in ("-v", "--verbose", "-q", "--quiet"):
        assert spelling in words

    consumed = _completion_words(default_cli, ["-v"], "-")
    assert "-v" not in consumed
    assert "--verbose" not in consumed
    assert "-q" in consumed
    assert "--quiet" in consumed

    @click.command()
    @decorator("--chatty", quiet_decls=("--silent",))
    def custom_cli(verbosity):
        return verbosity

    custom_help = _runner().invoke(custom_cli, ["--help"])
    assert custom_help.exit_code == 0
    assert "--chatty" in custom_help.output
    assert "--silent" in custom_help.output
    assert "--verbose" not in custom_help.output
    assert "--quiet" not in custom_help.output
    assert "--chatty" in _completion_words(custom_cli, [], "--")
    assert "--silent" in _completion_words(custom_cli, [], "--")


def test_verbosity_option_public_exports():
    top_level = getattr(click, "verbosity_option", None)
    direct = getattr(click.decorators, "verbosity_option", None)
    assert callable(top_level)
    assert callable(direct)
    assert top_level is direct


def test_existing_option_behaviors_remain_unchanged():
    @click.command()
    @click.option("-v", count=True, type=click.IntRange(0, 3))
    def counted(v):
        return v

    assert _invoke_value(counted) == 0
    assert _invoke_value(counted, ["-vvv"]) == 3
    too_many = _runner().invoke(counted, ["-vvvv"])
    assert too_many.exit_code == 2
    assert "range" in too_many.output

    @click.command()
    @click.option("--upper", "case", flag_value="upper", default=True)
    @click.option("--lower", "case", flag_value="lower")
    def switches(case):
        return case

    assert _invoke_value(switches) == "upper"
    assert _invoke_value(switches, ["--lower"]) == "lower"
    assert _invoke_value(switches, ["--lower", "--upper"]) == "upper"


def test_verbosity_option_composes_with_other_decorators():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    seen = []

    def record(ctx, param, value):
        seen.append(param.name)
        return value

    @click.command()
    @click.option("--name", default="first", callback=record)
    @decorator()
    @click.argument("target")
    def outer(name, verbosity, target):
        return name, verbosity, target

    assert _invoke_value(outer, ["--name", "value", "-v", "dest"]) == (
        "value",
        1,
        "dest",
    )
    assert seen == ["name"]

    @click.command()
    @decorator()
    @click.option("--enabled", is_flag=True)
    def inner(verbosity, enabled):
        return verbosity, enabled

    assert _invoke_value(inner, ["-q", "--enabled"]) == (-1, True)
    assert set(param.name for param in inner.params) == {"verbosity", "enabled"}


def test_verbosity_source_precedence():
    decorator = getattr(click, "verbosity_option", None)
    assert callable(decorator)

    @click.command()
    @decorator(default=-1, min=-3, max=3, envvar="VERBOSITY")
    @click.pass_context
    def cli(ctx, verbosity):
        return verbosity, ctx.get_parameter_source("verbosity")

    assert _invoke_value(cli, default_map={"verbosity": 1}) == (
        1,
        ParameterSource.DEFAULT_MAP,
    )
    assert _invoke_value(
        cli,
        env={"VERBOSITY": "2"},
        default_map={"verbosity": 1},
    ) == (2, ParameterSource.ENVIRONMENT)
    assert _invoke_value(
        cli,
        ["-q"],
        env={"VERBOSITY": "2"},
        default_map={"verbosity": 1},
    ) == (1, ParameterSource.COMMANDLINE)


def test_verbosity_option_python310_compatible():
    repo_value = os.environ.get("TASK_FACTORY_REPO") or os.environ.get(
        "TASK_FACTORY_FIXTURE_REPO"
    )
    assert repo_value, "TASK_FACTORY_REPO or TASK_FACTORY_FIXTURE_REPO must be set"
    repo = Path(repo_value)

    for relative in ("src/click/decorators.py", "src/click/__init__.py"):
        source = (repo / relative).read_text(encoding="utf-8")
        ast.parse(source, filename=relative, feature_version=(3, 10))
