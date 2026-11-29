import collections.abc as cabc

import pytest

import click
from click.testing import CliRunner


class TestDelimitedListConstruction:
    def test_public_constructor_and_configuration(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int, delimiter=";", strip=False, allow_empty=True)

        assert value_type.item_type is click.INT
        assert value_type.delimiter == ";"
        assert value_type.strip is False
        assert value_type.allow_empty is True

        default_type = delimited_list_class()
        assert default_type.item_type is click.STRING
        assert default_type.delimiter == ","
        assert default_type.strip is True
        assert default_type.allow_empty is False

    def test_empty_delimiter_is_rejected(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        with pytest.raises(ValueError):
            delimited_list_class(delimiter="")


class TestDelimitedListConversion:
    def test_string_input_is_split_stripped_and_converted(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int)
        result = value_type.convert(" 1, 2 ,3 ", None, None)

        assert result == (1, 2, 3)
        assert isinstance(result, tuple)

    def test_non_string_sequence_is_not_split(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class()
        original = ["a,b", " c "]
        result = value_type.convert(original, None, None)

        assert result == ("a,b", "c")
        assert original == ["a,b", " c "]

    def test_strip_false_preserves_field_text(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(strip=False)
        result = value_type.convert(" a, b ", None, None)

        assert result == (" a", " b ")

    def test_child_conversion_receives_original_param_and_context(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        calls = []

        class RecordingType(click.ParamType):
            name = "recorded"

            def convert(self, value, param, ctx):
                calls.append((value, param, ctx))
                return value.upper()

        child = RecordingType()
        value_type = delimited_list_class(child)
        param = click.Option(["--items"])
        ctx = click.Context(click.Command("cli"))

        result = value_type.convert("a,b", param, ctx)

        assert result == ("A", "B")
        assert value_type.item_type is child
        assert calls == [("a", param, ctx), ("b", param, ctx)]
        assert all(call_param is param and call_ctx is ctx for _, call_param, call_ctx in calls)

    def test_non_sequence_input_is_rejected(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int)
        with pytest.raises(click.BadParameter):
            value_type.convert(123, None, None)

        with pytest.raises(click.BadParameter):
            value_type.convert((item for item in ["1", "2"]), None, None)


class TestDelimitedListEmptyItems:
    def test_empty_fields_are_rejected_after_stripping(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class()

        with pytest.raises(click.BadParameter, match="(?i)empty.*item|item.*empty"):
            value_type.convert(",a", None, None)
        assert value_type.convert("a,b", None, None) == ("a", "b")

        with pytest.raises(click.BadParameter, match="(?i)empty.*item|item.*empty"):
            value_type.convert("a,", None, None)
        assert value_type.convert("a,b", None, None) == ("a", "b")

        with pytest.raises(click.BadParameter, match="(?i)empty.*item|item.*empty"):
            value_type.convert("a,,b", None, None)
        assert value_type.convert("a,b", None, None) == ("a", "b")

        with pytest.raises(click.BadParameter, match="(?i)empty.*item|item.*empty"):
            value_type.convert("a,   ,b", None, None)
        assert value_type.convert("a,b", None, None) == ("a", "b")

    def test_empty_fields_are_forwarded_when_allowed(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(allow_empty=True)
        assert value_type.convert("a,,b", None, None) == ("a", "", "b")
        assert value_type.convert(["", "x"], None, None) == ("", "x")

    def test_allowed_empty_field_uses_child_type_validation(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int, allow_empty=True)
        with pytest.raises(click.BadParameter) as exc_info:
            value_type.convert("1,,3", None, None)

        assert "empty item" not in str(exc_info.value).lower()


class TestDelimitedListIntrospection:
    def test_metavar_describes_delimited_repeated_items(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int, delimiter=";")
        param = click.Option(["--numbers"], type=value_type)
        ctx = click.Context(click.Command("cli"))
        metavar = value_type.get_metavar(param, ctx)

        assert isinstance(metavar, str)
        assert "INTEGER" in metavar.upper()
        assert ";" in metavar
        assert "..." in metavar or metavar.upper().count("INTEGER") >= 2

    def test_metavar_uses_child_metavar(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        class LabeledType(click.ParamType):
            name = "fallback-name"

            def get_metavar(self, param, ctx):
                return "SPECIAL_ITEM"

        value_type = delimited_list_class(LabeledType(), delimiter="|")
        param = click.Option(["--items"], type=value_type)
        ctx = click.Context(click.Command("cli"))
        metavar = value_type.get_metavar(param, ctx)

        assert "SPECIAL_ITEM" in metavar
        assert "|" in metavar

    def test_info_dict_includes_child_and_configuration(self):
        assert hasattr(click.types, "DelimitedList")
        delimited_list_class = getattr(click.types, "DelimitedList")
        assert callable(delimited_list_class)

        value_type = delimited_list_class(int, delimiter=";", strip=False, allow_empty=True)
        info = value_type.to_info_dict()

        assert info["item_type"] == click.INT.to_info_dict()
        assert info["delimiter"] == ";"
        assert info["strip"] is False
        assert info["allow_empty"] is True
        assert "param_type" in info
        assert "name" in info


class TestDelimitedListComposition:
    def test_single_environment_value_is_split_only_by_delimited_list(self):
        assert hasattr(click, "DelimitedList")
        delimited_list_class = getattr(click, "DelimitedList")
        assert callable(delimited_list_class)

        @click.command()
        @click.option("--items", envvar="ITEMS", type=delimited_list_class(int))
        def cli(items):
            click.echo(repr(items), nl=False)

        result = CliRunner().invoke(cli, [], env={"ITEMS": "1,2,3"})

        assert result.exit_code == 0, result.output
        assert result.output == "(1, 2, 3)"

    def test_multiple_environment_value_uses_existing_outer_splitter(self):
        assert hasattr(click, "DelimitedList")
        delimited_list_class = getattr(click, "DelimitedList")
        assert callable(delimited_list_class)

        @click.command()
        @click.option(
            "--items", envvar="ITEMS", multiple=True, type=delimited_list_class(int)
        )
        def cli(items):
            click.echo(repr(items), nl=False)

        result = CliRunner().invoke(cli, [], env={"ITEMS": "1,2 3,4"})

        assert result.exit_code == 0, result.output
        assert result.output == "((1, 2), (3, 4))"

    def test_multiple_cli_values_preserve_outer_grouping(self):
        assert hasattr(click, "DelimitedList")
        delimited_list_class = getattr(click, "DelimitedList")
        assert callable(delimited_list_class)

        @click.command()
        @click.option("--items", multiple=True, type=delimited_list_class(int))
        def cli(items):
            click.echo(repr(items), nl=False)

        result = CliRunner().invoke(cli, ["--items", "1,2", "--items", "3,4"])

        assert result.exit_code == 0, result.output
        assert result.output == "((1, 2), (3, 4))"


def test_top_level_export_is_same_class():
    assert hasattr(click.types, "DelimitedList")
    assert callable(getattr(click.types, "DelimitedList"))
    assert hasattr(click, "DelimitedList")
    assert callable(getattr(click, "DelimitedList"))
    assert getattr(click, "DelimitedList") is getattr(click.types, "DelimitedList")
