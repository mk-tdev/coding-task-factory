import os
import sys

import pytest

import click
from click.testing import CliRunner
from click.testing import Result


def make_result(
    *,
    runner=None,
    stdout_bytes=b"out\r\n",
    stderr_bytes=b"err\r\n",
    output_bytes=b"out\r\nerr\r\n",
    return_value=None,
    exit_code=0,
    exception=None,
):
    if runner is None:
        runner = CliRunner()

    return Result(
        runner=runner,
        stdout_bytes=stdout_bytes,
        stderr_bytes=stderr_bytes,
        output_bytes=output_bytes,
        return_value=return_value,
        exit_code=exit_code,
        exception=exception,
        exc_info=None,
    )


def export(result, **kwargs):
    method = getattr(result, "to_dict", None)
    assert callable(method), "Result.to_dict must be present and callable"
    return method(**kwargs)


def test_to_dict_default_fields():
    marker = ["not", "json", "required"]
    result = make_result(return_value=marker)

    exported = export(result)

    assert type(exported) is dict
    assert set(exported) == {
        "output",
        "stdout",
        "stderr",
        "exit_code",
        "return_value",
        "exception",
    }
    assert exported["output"] == result.output == "out\nerr\n"
    assert exported["stdout"] == result.stdout == "out\n"
    assert exported["stderr"] == result.stderr == "err\n"
    assert exported["exit_code"] == result.exit_code == 0
    assert exported["return_value"] is result.return_value
    assert exported["exception"] is result.exception


def test_to_dict_include_bytes_preserves_exact_streams():
    result = make_result(
        stdout_bytes=b"a\r\n\xff",
        stderr_bytes=b"b\r\n",
        output_bytes=b"a\r\n\xffb\r\n",
    )

    exported = export(result, include_bytes=True)

    assert set(exported) == {
        "output",
        "stdout",
        "stderr",
        "exit_code",
        "return_value",
        "exception",
        "output_bytes",
        "stdout_bytes",
        "stderr_bytes",
    }
    assert exported["output_bytes"] is result.output_bytes
    assert exported["stdout_bytes"] is result.stdout_bytes
    assert exported["stderr_bytes"] is result.stderr_bytes
    assert exported["output_bytes"] == b"a\r\n\xffb\r\n"
    assert exported["stdout_bytes"] == b"a\r\n\xff"
    assert exported["stderr_bytes"] == b"b\r\n"


def test_to_dict_returns_independent_top_level_dicts():
    result = make_result(return_value={"nested": "value"})

    first = export(result)
    second = export(result)
    assert first == second
    assert first is not second

    first.pop("stdout")
    first["exit_code"] = 99
    first["added"] = True

    assert second == export(result)
    assert second["stdout"] == "out\n"
    assert second["exit_code"] == 0
    assert "added" not in second
    assert result.stdout_bytes == b"out\r\n"
    assert result.exit_code == 0


def test_to_dict_text_uses_existing_decoding_and_normalization():
    runner = CliRunner(charset="ascii")
    result = make_result(
        runner=runner,
        stdout_bytes=b"left\r\n\xff",
        stderr_bytes=b"\xfe\r\nright",
        output_bytes=b"left\r\n\xff\xfe\r\nright",
    )

    exported = export(result)

    assert exported["stdout"] == result.stdout == "left\n\ufffd"
    assert exported["stderr"] == result.stderr == "\ufffd\nright"
    assert exported["output"] == result.output == "left\n\ufffd\ufffd\nright"


def test_to_dict_empty_streams():
    result = make_result(stdout_bytes=b"", stderr_bytes=b"", output_bytes=b"")

    default = export(result)
    with_bytes = export(result, include_bytes=True)

    assert default["output"] == ""
    assert default["stdout"] == ""
    assert default["stderr"] == ""
    assert with_bytes["output_bytes"] == b""
    assert with_bytes["stdout_bytes"] == b""
    assert with_bytes["stderr_bytes"] == b""


@pytest.mark.skipif(sys.platform == "win32", reason="fd capture is unsupported on Windows")
def test_to_dict_fd_capture_streams():
    @click.command()
    def cli():
        click.echo("python-out")
        click.echo("python-err", err=True)
        os.write(1, b"fd-out\r\n")
        os.write(2, b"fd-err\r\n")

    result = CliRunner(capture="fd").invoke(cli)
    assert result.exit_code == 0

    exported = export(result, include_bytes=True)

    assert exported["output"] == result.output
    assert exported["stdout"] == result.stdout
    assert exported["stderr"] == result.stderr
    assert "python-out" in exported["stdout"]
    assert "fd-out\n" in exported["stdout"]
    assert "python-err" in exported["stderr"]
    assert "fd-err\n" in exported["stderr"]
    assert exported["output_bytes"] is result.output_bytes
    assert exported["stdout_bytes"] is result.stdout_bytes
    assert exported["stderr_bytes"] is result.stderr_bytes
    assert b"fd-out\r\n" in exported["stdout_bytes"]
    assert b"fd-err\r\n" in exported["stderr_bytes"]


def test_to_dict_preserves_return_and_exception_objects():
    return_value = {"mutable": [object()]}
    exception = RuntimeError("not serialized")
    result = make_result(return_value=return_value, exit_code=1, exception=exception)

    exported = export(result)

    assert result.return_value is return_value
    assert result.exception is exception
    assert exported["return_value"] is result.return_value
    assert exported["exception"] is result.exception
    assert exported["exit_code"] == 1
    assert result.return_value == {"mutable": return_value["mutable"]}
    assert result.exception is exception


def test_to_dict_include_bytes_truth_testing():
    result = make_result()

    truthy = export(result, include_bytes=object())
    falsy = export(result, include_bytes=0)

    assert {"output_bytes", "stdout_bytes", "stderr_bytes"} <= set(truthy)
    assert "output_bytes" not in falsy
    assert "stdout_bytes" not in falsy
    assert "stderr_bytes" not in falsy


def test_to_dict_include_bytes_is_keyword_only():
    result = make_result()
    method = getattr(result, "to_dict", None)
    assert callable(method), "Result.to_dict must be present and callable"

    assert "output_bytes" not in method()
    with pytest.raises(TypeError):
        method(True)
