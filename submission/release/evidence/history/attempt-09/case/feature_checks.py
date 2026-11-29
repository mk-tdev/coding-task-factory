from datetime import datetime, timedelta
import typing as t

import pytest

import click
from click.testing import CliRunner


def _duration(**kwargs):
    assert hasattr(click.types, "Duration")
    assert callable(click.types.Duration)
    assert hasattr(click, "Duration")
    assert callable(click.Duration)
    return click.Duration(**kwargs)


def test_duration_public_api_and_constructor():
    assert hasattr(click.types, "Duration")
    assert callable(click.types.Duration)
    assert hasattr(click, "Duration")
    assert callable(click.Duration)
    assert click.Duration is click.types.Duration

    default = click.Duration()
    assert default.output == "timedelta"
    assert default.allow_negative is False

    seconds = click.Duration(output="seconds", allow_negative=True)
    assert seconds.output == "seconds"
    assert seconds.allow_negative is True

    for invalid in (None, "", "SECONDS", "second", "timedelta ", 1):
        with pytest.raises(ValueError):
            click.Duration(output=invalid)


def test_duration_string_grammar():
    duration = _duration(output="seconds")
    accepted = {
        "0s": 0.0,
        "1s": 1.0,
        "1.5s": 1.5,
        ".5s": 0.5,
        "01.25S": 1.25,
        "2D3h4M5s6MS": 183845.006,
    }
    for text, expected in accepted.items():
        assert duration.convert(text, None, None) == pytest.approx(expected)

    negative = _duration(output="seconds", allow_negative=True)
    assert negative.convert("-.5h", None, None) == pytest.approx(-1800.0)

    rejected = (
        "",
        "-",
        "+1s",
        "--1s",
        "1s-2m",
        "1",
        ".s",
        "1.s",
        "1 s",
        " 1s",
        "1s ",
        "1s\t2m",
        "1e3s",
        "１s",
        "-1s",
    )
    for text in rejected:
        with pytest.raises(click.BadParameter):
            duration.convert(text, None, None)


def test_duration_compound_units_and_order():
    duration = _duration(output="seconds")
    assert duration.convert("1h30m2.5s", None, None) == pytest.approx(5402.5)
    assert duration.convert("2s1d3h4m", None, None) == pytest.approx(97202.0)
    assert duration.convert("1h2h30m30m", None, None) == pytest.approx(14400.0)
    assert duration.convert("250ms", None, None) == pytest.approx(0.25)
    assert duration.convert("1m1ms", None, None) == pytest.approx(60.001)
    assert duration.convert("1MS1mS1Ms", None, None) == pytest.approx(0.003)


def test_duration_timedelta_output():
    duration = _duration()
    assert duration.convert("1h30m2.5s", None, None) == timedelta(seconds=5402.5)
    assert isinstance(duration.convert("250ms", None, None), timedelta)

    value = timedelta(days=2, seconds=3, microseconds=4)
    converted = duration.convert(value, None, None)
    assert converted is value


def test_duration_seconds_output():
    duration = _duration(output="seconds")
    converted = duration.convert("1d2h3m4.5s", None, None)
    assert isinstance(converted, float)
    assert converted == pytest.approx(93784.5)

    value = timedelta(days=-1, seconds=1, microseconds=500000)
    converted_value = duration.convert(value, None, None)
    assert isinstance(converted_value, float)
    assert converted_value == value.total_seconds()


def test_duration_invalid_values():
    invalid_values = (
        "",
        " ",
        "1",
        "s",
        "1y",
        "1sec",
        "1ss",
        "1m junk",
        "1m+2s",
        "1m-2s",
        "+1m",
        "--1m",
        "NaNs",
        "infs",
        "Infinitys",
        "1.2.3s",
        "0x10s",
        "1e2s",
        None,
        1,
        1.5,
        object(),
        ["1s"],
    )
    duration = _duration()
    for value in invalid_values:
        with pytest.raises(click.BadParameter) as exc_info:
            duration.convert(value, None, None)
        message = str(exc_info.value).lower()
        assert repr(value).lower() in message
        assert "duration" in message
        for unit in ("d", "h", "m", "s", "ms"):
            assert unit in message

    huge = "9" * 10000 + "d"
    for output in ("timedelta", "seconds"):
        with pytest.raises(click.BadParameter):
            _duration(output=output).convert(huge, None, None)


def test_duration_metavar_and_info_dict():
    duration = _duration(output="seconds", allow_negative=True)
    option = click.Option(["--wait"], type=duration)
    ctx = click.Context(click.Command("cli"))
    metavar = duration.get_metavar(option, ctx)
    assert isinstance(metavar, str)
    assert metavar
    lowered = metavar.lower()
    for unit in ("d", "h", "m", "s", "ms"):
        assert unit in lowered
    assert "seconds" in lowered
    assert "negative" in lowered

    info = duration.to_info_dict()
    assert info["param_type"] == "Duration"
    assert isinstance(info["name"], str)
    assert info["name"]
    assert info["units"] == ("d", "h", "m", "s", "ms")
    assert info["output"] == "seconds"
    assert info["allow_negative"] is True

    default_metavar = _duration().get_metavar(option, ctx).lower()
    assert "timedelta" in default_metavar
    assert "negative" in default_metavar


def test_duration_python_310_compatible():
    duration_class = click.types.Duration if hasattr(click.types, "Duration") else None
    assert callable(duration_class)
    assert t.get_args(click.ParamType[int]) == (int, t.Any)
    assert t.get_args(click.ParamType[int, str]) == (int, str)

    class WholeSeconds(click.ParamType[int]):
        name = "whole seconds"

        def convert(self, value, param, ctx):
            return int(value)

    assert WholeSeconds()("3") == 3
    assert duration_class(output="seconds").convert("3s", None, None) == 3.0


def test_datetime_behavior_unchanged():
    formats = ["%d/%m/%Y", "%Y-%m-%d"]
    date_type = click.DateTime(formats=formats)
    assert date_type.formats is formats
    assert date_type.get_metavar(
        click.Option(["--date"]), click.Context(click.Command("cli"))
    ) == "[%d/%m/%Y|%Y-%m-%d]"
    assert date_type.to_info_dict() == {
        "param_type": "DateTime",
        "name": "datetime",
        "formats": formats,
    }
    assert date_type.convert("29/11/2026", None, None) == datetime(2026, 11, 29)

    existing = datetime(2026, 11, 29, 12, 30)
    assert date_type.convert(existing, None, None) is existing
    with pytest.raises(click.BadParameter):
        date_type.convert("not-a-date", None, None)


def test_numeric_and_range_types_unchanged():
    assert click.INT.convert("12", None, None) == 12
    assert click.FLOAT.convert("1.25", None, None) == 1.25
    with pytest.raises(click.BadParameter):
        click.INT.convert("no", None, None)
    with pytest.raises(click.BadParameter):
        click.FLOAT.convert("no", None, None)

    int_range = click.IntRange(1, 5, min_open=True, clamp=True)
    assert int_range.convert("0", None, None) == 2
    assert int_range.convert("4", None, None) == 4
    assert int_range.to_info_dict() == {
        "param_type": "IntRange",
        "name": "integer range",
        "min": 1,
        "max": 5,
        "min_open": True,
        "max_open": False,
        "clamp": True,
    }

    strict_range = click.IntRange(1, 5, max_open=True)
    with pytest.raises(click.BadParameter):
        strict_range.convert("5", None, None)

    float_range = click.FloatRange(0.5, 2.5, clamp=True)
    assert float_range.convert("9", None, None) == 2.5
    assert float_range.convert("-1", None, None) == 0.5
    with pytest.raises(TypeError, match="open bounds"):
        click.FloatRange(0.0, 1.0, min_open=True, clamp=True)


def test_duration_integrates_with_click_value_sources(monkeypatch):
    duration = _duration(output="seconds")
    runner = CliRunner()

    @click.command()
    @click.option("--wait", type=duration, envvar="WAIT", default="2s")
    def option_cli(wait):
        click.echo(repr(wait))

    result = runner.invoke(option_cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "2.0\n"

    result = runner.invoke(option_cli, [], env={"WAIT": "3m"})
    assert result.exit_code == 0, result.output
    assert result.output == "180.0\n"

    result = runner.invoke(option_cli, ["--wait", "4h"], env={"WAIT": "3m"})
    assert result.exit_code == 0, result.output
    assert result.output == "14400.0\n"

    @click.command()
    @click.argument("wait", type=duration, default="500ms")
    def argument_cli(wait):
        click.echo(repr(wait))

    result = runner.invoke(argument_cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0.5\n"

    @click.command()
    @click.option("--wait", type=duration, prompt=True)
    def prompt_cli(wait):
        click.echo(repr(wait))

    result = runner.invoke(prompt_cli, input="1.5s\n")
    assert result.exit_code == 0, result.output
    assert result.output.endswith("1.5\n")
