"""Record actual command output as asciicast v2 without environment or input capture."""

import argparse
import codecs
import json
from pathlib import Path
import shlex
import subprocess
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("recording", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    assert command
    started = time.monotonic()
    with args.recording.open("x") as stream:
        stream.write(json.dumps({"version": 2, "width": 120, "height": 32,
            "timestamp": int(time.time()), "title": "Coding Task Factory: actual submission review",
            "command": shlex.join(command), "idle_time_limit": 2.0, "env": {"TERM": "xterm-256color"}}) + "\n")
        def emit(value):
            stream.write(json.dumps([round(time.monotonic()-started, 6), "o",
                value.replace("\r\n", "\n").replace("\n", "\r\n")]) + "\n")
            stream.flush()
            print(value, end="", flush=True)
        emit("$ " + shlex.join(command) + "\n")
        child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL)
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        while chunk := child.stdout.read1(65536):
            emit(decoder.decode(chunk))
        emit(decoder.decode(b"", final=True))
        code = child.wait()
        emit(f"\nRecorded process exit code: {code}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
