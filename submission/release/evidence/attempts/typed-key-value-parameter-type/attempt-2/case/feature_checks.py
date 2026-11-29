import click
import pytest
from click.testing import CliRunner


def key_value_class():
    assert hasattr(click.types, "KeyValue"), "click.types.KeyValue is missing"
    cls = getattr(click.types, "KeyValue")
    assert callable(cls), "click.types.KeyValue is not callable"
    assert hasattr(click, "KeyValue"), "click.KeyValue is missing"
    exported = getattr(click, "KeyValue")
    assert callable(exported), "click.KeyValue is not callable"
    assert exported is cls
    return cls


class RecordingType(click.ParamType):
    name = "recorded"

    def __init__(self):
        self.calls = []

    def convert(self, value, param, ctx):
        self.calls.append((value, param, ctx))
        return f"converted:{value}"


class TestKeyValuePublicAPI:
    def test_public_export_and_constructor(self):
        cls = key_value_class()
        value_type = cls()
        assert isinstance(value_type, click.types.CompositeParamType)
        assert value_type.key_type is click.STRING
        assert value_type.value_type is click.STRING
        assert value_type.separator == "="
        assert value_type.allow_empty_value is True

    def test_nested_types_are_converted_and_reused(self):
        cls = key_value_class()
        key_type = RecordingType()
        value_type = RecordingType()
        pair_type = cls(key_type, value_type)
        assert pair_type.key_type is key_type
        assert pair_type.value_type is value_type

        converted = cls(int, float)
        assert converted.key_type is click.INT
        assert converted.value_type is click.FLOAT
        assert converted.convert(["7", "2.5"], None, None) == (7, 2.5)


class TestKeyValueConversion:
    def test_composite_arity_and_first_separator_split(self):
        pair_type = key_value_class()()
        assert isinstance(pair_type, click.types.CompositeParamType)
        assert pair_type.arity == 1
        assert pair_type.convert("port=8080=backup", None, None) == (
            "port",
            "8080=backup",
        )

    def test_nested_conversion_preserves_whitespace_and_context(self):
        cls = key_value_class()
        key_type = RecordingType()
        value_type = RecordingType()
        pair_type = cls(key_type, value_type, separator=":")
        param = click.Option(["--item"], type=pair_type)
        ctx = click.Context(click.Command("cli"))
        assert pair_type.convert("  name : value:tail  ", param, ctx) == (
            "converted:  name ",
            "converted: value:tail  ",
        )
        assert key_type.calls == [("  name ", param, ctx)]
        assert value_type.calls == [(" value:tail  ", param, ctx)]

    def test_two_item_sequences_are_converted_directly(self):
        pair_type = key_value_class()(int, str, separator=":")
        assert pair_type.convert(["7", "a:b"], None, None) == (7, "a:b")
        assert pair_type.convert(("8", " spaced "), None, None) == (8, " spaced ")

    def test_invalid_non_string_shapes_fail_normally(self):
        pair_type = key_value_class()()
        with pytest.raises(click.BadParameter):
            pair_type.convert(["only-one"], None, None)
        with pytest.raises(click.BadParameter):
            pair_type.convert(("a", "b", "c"), None, None)
        with pytest.raises(click.BadParameter):
            pair_type.convert(42, None, None)
        with pytest.raises(click.BadParameter):
            pair_type.convert({"key": "value"}, None, None)


class TestKeyValueValidation:
    def test_empty_separator_is_rejected(self):
        cls = key_value_class()
        with pytest.raises(ValueError):
            cls(separator="")

    def test_missing_separator_and_empty_key_are_rejected(self):
        pair_type = key_value_class()()
        with pytest.raises(click.BadParameter) as missing:
            pair_type.convert("name", None, None)
        assert "name" in str(missing.value)

        with pytest.raises(click.BadParameter) as empty_key:
            pair_type.convert("=value", None, None)
        message = str(empty_key.value).lower()
        assert "key" in message
        assert "value" in message

    def test_empty_value_policy_and_custom_conversion(self):
        cls = key_value_class()
        accepting_type = RecordingType()
        accepting = cls(value_type=accepting_type)
        assert accepting.convert("name=", None, None) == ("name", "converted:")
        assert accepting_type.calls == [("", None, None)]

        rejecting_type = RecordingType()
        rejecting = cls(value_type=rejecting_type, allow_empty_value=False)
        with pytest.raises(click.BadParameter) as error:
            rejecting.convert("name=", None, None)
        assert "empty" in str(error.value).lower()
        assert rejecting_type.calls == []

        with pytest.raises(click.BadParameter):
            rejecting.convert("=value", None, None)
        assert rejecting_type.calls == []

    def test_nested_conversion_failure_keeps_parameter_context(self):
        pair_type = key_value_class()(int, float)
        param = click.Option(["--item"], type=pair_type)
        ctx = click.Context(click.Command("cli"))

        with pytest.raises(click.BadParameter) as error:
            pair_type.convert("not-an-int=2.5", param, ctx)
        assert error.value.param is param
        assert error.value.ctx is ctx

        with pytest.raises(click.BadParameter) as error:
            pair_type.convert("7=not-a-float", param, ctx)
        assert error.value.param is param
        assert error.value.ctx is ctx


class TestKeyValueMetadata:
    def test_metavar_uses_literal_separator(self):
        cls = key_value_class()
        param = click.Option(["--item"])
        ctx = click.Context(click.Command("cli"))
        assert cls().get_metavar(param, ctx) == "KEY=VALUE"
        assert cls(separator=" => ").get_metavar(param, ctx) == "KEY => VALUE"

    def test_info_dict_describes_nested_types_and_configuration(self):
        info = key_value_class()(
            int, float, separator=":", allow_empty_value=False
        ).to_info_dict()
        assert info["param_type"] == "KeyValue"
        assert info["key_type"] == click.INT.to_info_dict()
        assert info["value_type"] == click.FLOAT.to_info_dict()
        assert info["separator"] == ":"
        assert info["allow_empty_value"] is False


class TestCompatibility:
    def test_tuple_still_uses_two_tokens_and_existing_metadata(self):
        tuple_type = click.Tuple((str, int))
        assert tuple_type.arity == 2
        assert tuple_type.convert(("name", "7"), None, None) == ("name", 7)
        assert tuple_type.to_info_dict() == {
            "param_type": "Tuple",
            "name": "<text integer>",
            "types": [click.STRING.to_info_dict(), click.INT.to_info_dict()],
        }

        option = click.Option(["--item"], type=tuple_type)
        assert option.nargs == 2
        result = CliRunner().invoke(
            click.Command("cli", params=[option], callback=lambda item: item),
            ["--item", "name", "7"],
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == ("name", 7)

    def test_option_sources_keep_single_token_semantics(self):
        pair_type = key_value_class()(str, int)
        runner = CliRunner()

        default_option = click.Option(
            ["--item"], type=pair_type, default="default=1"
        )
        assert default_option.nargs == 1
        default_cmd = click.Command(
            "default-cmd", params=[default_option], callback=lambda item: item
        )
        result = runner.invoke(default_cmd, [], standalone_mode=False)
        assert result.exception is None
        assert result.return_value == ("default", 1)

        result = runner.invoke(
            default_cmd,
            [],
            default_map={"item": "mapped=2"},
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == ("mapped", 2)

        env_option = click.Option(
            ["--item"], type=pair_type, envvar="ITEM"
        )
        assert env_option.nargs == 1
        env_cmd = click.Command(
            "env-cmd", params=[env_option], callback=lambda item: item
        )
        result = runner.invoke(
            env_cmd,
            [],
            env={"ITEM": "env=3"},
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == ("env", 3)

        prompt_option = click.Option(
            ["--item"], type=pair_type, prompt=True
        )
        assert prompt_option.nargs == 1
        prompt_cmd = click.Command(
            "prompt-cmd", params=[prompt_option], callback=lambda item: item
        )
        result = runner.invoke(
            prompt_cmd,
            [],
            input="prompt=4\n",
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == ("prompt", 4)

    def test_multiple_occurrences_produce_pairs(self):
        cls = key_value_class()
        option = click.Option(
            ["--item"], type=cls(str, int), multiple=True
        )
        assert option.nargs == 1
        command = click.Command(
            "cli", params=[option], callback=lambda item: item
        )
        runner = CliRunner()
        result = runner.invoke(
            command,
            ["--item", "a=1", "--item", "b=2"],
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == (("a", 1), ("b", 2))

        text_option = click.Option(
            ["--item"], type=cls(), multiple=True
        )
        assert text_option.nargs == 1
        text_command = click.Command(
            "cli", params=[text_option], callback=lambda item: item
        )
        result = runner.invoke(
            text_command,
            ["--item", "a=1", "--item", "b=2=tail"],
            standalone_mode=False,
        )
        assert result.exception is None
        assert result.return_value == (("a", "1"), ("b", "2=tail"))
