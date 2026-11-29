from __future__ import annotations

import datetime
import inspect
import json
import os
import subprocess
import sys

import pytest

import click
from click.testing import CliRunner


def duration_class():
    assert hasattr(click, "Duration"), "click.Duration must be publicly exported"
    cls = click.Duration
    assert callable(cls), "click.Duration must be callable"
    return cls


class TestDurationConstruction:
    def test_public_class_constructor_and_validation(self):
        cls = duration_class()
        assert issubclass(cls, click.ParamType)
        signature = inspect.signature(cls)
        assert list(signature.parameters) == ["output", "allow_negative"]
        assert signature.parameters["output"].kind is inspect.Parameter.KEYWORD_ONLY
        assert signature.parameters["output"].default == "timedelta"
        assert signature.parameters["allow_negative"].kind is inspect.Parameter.KEYWORD_ONLY
        assert signature.parameters["allow_negative"].default is False

        default = cls()
        assert default.output == "timedelta"
        assert default.allow_negative is False
        seconds = cls(output="seconds", allow_negative=True)
        assert seconds.output == "seconds"
        assert seconds.allow_negative is True

        for invalid in (None, 0, False, b"seconds", "", "float", "SECONDS"):
            with pytest.raises(ValueError):
                cls(output=invalid)

        with pytest.raises(TypeError):
            cls("seconds")


class TestDurationParsing:
    def test_compound_components_units_order_and_repetition(self):
        cls = duration_class()
        timedelta_type = cls()
        seconds_type = cls(output="seconds")

        assert timedelta_type.convert("1h30m", None, None) == datetime.timedelta(
            seconds=5400
        )
        assert timedelta_type.convert("2s1d3h4m", None, None) == datetime.timedelta(
            seconds=97442
        )
        assert timedelta_type.convert("2.5s", None, None) == datetime.timedelta(
            seconds=2.5
        )
        assert seconds_type.convert("1h30m250ms", None, None) == 5400.25
        assert seconds_type.convert("250MS", None, None) == 0.25
        assert seconds_type.convert("1D2h3M4s5ms", None, None) == 93784.005
        assert seconds_type.convert("1s500ms2s", None, None) == 3.5
        assert seconds_type.convert(".5s.25s", None, None) == 0.75
        assert seconds_type.convert("0s", None, None) == 0.0

    def test_string_grammar_rejects_invalid_inputs(self):
        value_type = duration_class()(output="seconds")
        invalid_values = (
            "",
            " ",
            "1 s",
            " 1s",
            "1s ",
            "1h 30m",
            "10",
            "1w",
            "1",
            ".s",
            "1.s",
            "1..2s",
            "ms",
            "NaNs",
            "infs",
            "1s trailing",
            "1sm",
            "1msec",
            "1e3s",
        )
        for value in invalid_values:
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)


class TestDurationNegatives:
    def test_negative_policy_for_strings_and_converted_values(self):
        cls = duration_class()
        rejecting_seconds = cls(output="seconds")
        accepting_seconds = cls(output="seconds", allow_negative=True)
        rejecting_delta = cls()
        accepting_delta = cls(allow_negative=True)

        with pytest.raises(click.BadParameter):
            rejecting_seconds.convert("-1s", None, None)
        with pytest.raises(click.BadParameter):
            rejecting_seconds.convert(-1.25, None, None)
        with pytest.raises(click.BadParameter):
            rejecting_seconds.convert(datetime.timedelta(microseconds=-1), None, None)
        with pytest.raises(click.BadParameter):
            rejecting_delta.convert(datetime.timedelta(seconds=-1), None, None)

        assert accepting_seconds.convert("-1h30m", None, None) == -5400.0
        negative_float = -1.25
        assert accepting_seconds.convert(negative_float, None, None) is negative_float
        negative_delta = datetime.timedelta(seconds=-2)
        assert accepting_delta.convert(negative_delta, None, None) is negative_delta
        assert accepting_seconds.convert(negative_delta, None, None) == -2.0

        assert rejecting_seconds.convert("0s", None, None) == 0.0
        assert rejecting_seconds.convert(0.0, None, None) == 0.0
        zero_delta = datetime.timedelta(0)
        assert rejecting_delta.convert(zero_delta, None, None) is zero_delta

    def test_sign_grammar(self):
        value_type = duration_class()(output="seconds", allow_negative=True)
        for value in ("+1s", "--1s", "-+1s", "+-1s", "1h-30m", "1s+2s"):
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)


class TestDurationOutputs:
    def test_timedelta_mode_and_identity(self):
        value_type = duration_class()()
        value = datetime.timedelta(days=2, seconds=3, microseconds=4)
        assert value_type.convert(value, None, None) is value
        converted = value_type.convert("1d3s4ms", None, None)
        assert isinstance(converted, datetime.timedelta)
        assert converted == datetime.timedelta(days=1, seconds=3, milliseconds=4)

    def test_timedelta_mode_rejects_other_non_string_values(self):
        value_type = duration_class()()
        for value in (1.0, 1, True, b"1s", object()):
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)

    def test_seconds_mode_inputs_identity_and_validation(self):
        value_type = duration_class()(output="seconds", allow_negative=True)
        existing = 1.25
        assert value_type.convert(existing, None, None) is existing
        assert value_type.convert(datetime.timedelta(milliseconds=1250), None, None) == 1.25
        parsed = value_type.convert("1.25s", None, None)
        assert isinstance(parsed, float)
        assert parsed == 1.25

        for value in (1, True, b"1s", object(), float("inf"), float("-inf"), float("nan")):
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)

    def test_strings_never_accept_unitless_seconds(self):
        value_type = duration_class()(output="seconds")
        for value in ("0", "1", "1.25", ".5", "-1.25"):
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)


class TestDurationFailures:
    def test_non_finite_and_unrepresentable_results_raise_bad_parameter(self):
        cls = duration_class()
        huge = "9" * 5000 + "d"
        cancellation_overflow = "-" + huge

        for value_type, value in (
            (cls(output="seconds"), huge),
            (cls(output="seconds", allow_negative=True), cancellation_overflow),
            (cls(), huge),
            (cls(allow_negative=True), cancellation_overflow),
        ):
            with pytest.raises(click.BadParameter):
                value_type.convert(value, None, None)

        for value in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(click.BadParameter):
                cls(output="seconds", allow_negative=True).convert(value, None, None)

        too_large_delta = datetime.timedelta.max
        with pytest.raises(click.BadParameter):
            cls(output="seconds").convert(too_large_delta, None, None) if not (
                float(too_large_delta.total_seconds()) < float("inf")
            ) else cls(output="seconds").convert(huge, None, None)


class TestDurationPresentation:
    def test_metadata_and_metavar(self):
        cls = duration_class()
        default = cls()
        configured = cls(output="seconds", allow_negative=True)

        default_info = default.to_info_dict()
        assert default_info == {
            "param_type": "Duration",
            "name": "duration",
            "units": ("d", "h", "m", "s", "ms"),
            "output": "timedelta",
            "allow_negative": False,
        }
        configured_info = configured.to_info_dict()
        assert configured_info["param_type"] == "Duration"
        assert configured_info["name"] == "duration"
        assert configured_info["units"] == ("d", "h", "m", "s", "ms")
        assert configured_info["output"] == "seconds"
        assert configured_info["allow_negative"] is True

        param = click.Option(["--duration"])
        ctx = click.Context(click.Command("cli"))
        assert default.get_metavar(param, ctx) == (
            "[d|h|m|s|ms; output=timedelta; negative=no]"
        )
        assert configured.get_metavar(param, ctx) == (
            "[d|h|m|s|ms; output=seconds; negative=yes]"
        )

    def test_stable_repr(self):
        cls = duration_class()
        assert repr(cls()) == "Duration(output='timedelta', allow_negative=False)"
        assert repr(cls(output="seconds", allow_negative=True)) == (
            "Duration(output='seconds', allow_negative=True)"
        )


class TestDurationCompatibility:
    def test_public_exports_and_light_import(self):
        cls = duration_class()
        assert hasattr(click.types, "Duration")
        assert click.types.Duration is cls

        code = (
            "import json, sys; import click; "
            "print(json.dumps({'math': 'math' in sys.modules, "
            "'top': callable(getattr(click, 'Duration', None)), "
            "'types': click.Duration is click.types.Duration}))"
        )
        env = os.environ.copy()
        env["HOME"] = os.path.abspath(os.path.join(os.getcwd(), ".duration-test-home"))
        result = subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        assert json.loads(result.stdout) == {"math": False, "top": True, "types": True}

    def test_duration_is_not_inferred_from_defaults(self):
        cls = duration_class()
        delta = datetime.timedelta(seconds=3)
        assert click.types.convert_type(None, delta) is click.STRING
        assert click.types.convert_type(None, 3.0) is click.FLOAT
        assert click.types.convert_type(None, "3s") is click.STRING
        assert isinstance(click.types.convert_type(cls), click.types.FuncParamType)

    def test_existing_types_and_environment_processing_remain_compatible(self):
        duration_class()
        assert click.DateTime().convert("2026-01-02", None, None) == datetime.datetime(
            2026, 1, 2
        )
        assert click.INT.convert("12", None, None) == 12
        assert click.FLOAT.convert("1.5", None, None) == 1.5
        assert click.IntRange(0, 2, clamp=True).convert(4, None, None) == 2
        with pytest.raises(TypeError):
            click.FloatRange(0, 2, min_open=True, clamp=True)

        @click.command()
        @click.option("--duration", type=click.Duration(output="seconds"), envvar="DURATION")
        def cli(duration):
            click.echo(repr(duration), nl=False)

        result = CliRunner().invoke(cli, [], env={"DURATION": "1m500ms"})
        assert result.exit_code == 0
        assert result.output == "60.5"

    def test_param_type_protocol_and_failure_context(self):
        value_type = duration_class()()
        assert value_type(None) is None

        command = click.Command("cli")
        ctx = click.Context(command)
        param = click.Option(["--duration"])
        with pytest.raises(click.BadParameter) as exc_info:
            value_type.convert("invalid", param, ctx)
        assert exc_info.value.param is param
        assert exc_info.value.ctx is ctx

    def test_prompt_pipeline_handles_repeated_conversion(self):
        cls = duration_class()

        @click.command()
        @click.option("--duration", type=cls(output="seconds"), prompt=True)
        def seconds_cli(duration):
            click.echo(f"{duration:.2f}")

        seconds_result = CliRunner().invoke(seconds_cli, input="1.25s\n")
        assert seconds_result.exit_code == 0
        assert seconds_result.output.endswith("1.25\n")

        @click.command()
        @click.option("--duration", type=cls(), prompt=True)
        def timedelta_cli(duration):
            click.echo(str(duration.total_seconds()))

        timedelta_result = CliRunner().invoke(timedelta_cli, input="250ms\n")
        assert timedelta_result.exit_code == 0
        assert timedelta_result.output.endswith("0.25\n")
