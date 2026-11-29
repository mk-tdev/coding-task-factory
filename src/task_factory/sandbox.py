"""Docker-only execution. There is deliberately no host-process fallback."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import io
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import tarfile
import tempfile
import time
from uuid import uuid4

from task_factory.models import CommandSpec, SandboxSettings
from task_factory.serialization import directory_manifest
from task_factory.storage import now, StoreError


class SandboxUnavailable(StoreError):
    pass


@dataclass
class Capture:
    exit_code: int | None
    stdout: bytes = b""
    stderr: bytes = b""
    timed_out: bool = False
    output_limited: bool = False


def capture(argv: list[str], timeout: float, limit: int = 1048576, stdin: bytes | None = None,
            env: dict[str, str] | None = None) -> Capture:
    """Bound output and lifetime, including descendants of the local Docker CLI."""
    incoming = tempfile.TemporaryFile() if stdin is not None else None
    if incoming is not None:
        incoming.write(stdin)
        incoming.seek(0)
    try:
        process = subprocess.Popen(argv, stdin=incoming or subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, env=env)
    finally:
        if incoming is not None:
            incoming.close()
    output = {"stdout": bytearray(), "stderr": bytearray()}
    deadline = time.monotonic() + timeout
    timed_out = limited = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, "stdout")
            selector.register(process.stderr, selectors.EVENT_READ, "stderr")
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    timed_out = True
                    break
                for key, _ in selector.select(min(remaining, 0.1)):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    room = limit - sum(len(value) for value in output.values())
                    output[key.data].extend(chunk[:max(room, 0)])
                    if len(chunk) > room:
                        limited = True
                        break
                if limited:
                    break
        if timed_out or limited:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait(timeout=max(0.01, deadline - time.monotonic()) if not (timed_out or limited) else 3)
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=3)
        process.stdout.close()
        process.stderr.close()
    return Capture(process.returncode, bytes(output["stdout"]), bytes(output["stderr"]), timed_out, limited)


@dataclass
class SandboxExecution:
    command: CommandSpec
    image_id: str
    sandbox_id: str | None
    started_at: datetime
    elapsed_seconds: float
    capture: Capture
    report: bytes | None = None
    infrastructure_error: str | None = None
    isolation: dict | None = None


class DockerRunner:
    def __init__(self, settings: SandboxSettings | None = None, docker: str = "docker"):
        self.settings = settings or SandboxSettings()
        self.docker = docker
        self.image_id: str | None = None

    def prepare(self, *, pull: bool = False) -> str:
        image = self.settings.image
        if image.startswith("-"):
            raise SandboxUnavailable("invalid image reference")
        if pull:
            result = capture([self.docker, "pull", image], 300)
            if result.exit_code != 0 or result.timed_out or result.output_limited:
                raise SandboxUnavailable("image pull failed: " + result.stderr.decode(errors="replace")[-1000:])
        try:
            result = capture([self.docker, "image", "inspect", "--format", "{{.Id}}", image], 10)
        except OSError as exc:
            raise SandboxUnavailable("Docker executable is unavailable") from exc
        image_id = result.stdout.decode(errors="replace").strip()
        if result.exit_code != 0 or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
            raise SandboxUnavailable("Docker/image unavailable; start Docker and run task-factory sandbox prepare")
        self.image_id = image_id
        return image_id

    def run(self, repo: Path, command: CommandSpec, *, checks: Path | None = None,
            test_report: bool = False, timeout: float | None = None) -> SandboxExecution:
        # Validate upload inputs without executing repository code on the host.
        directory_manifest(repo)
        if checks is not None:
            directory_manifest(checks)
        started = now()
        beginning = time.monotonic()
        name = f"task-factory-{uuid4().hex}"
        settings = self.settings
        executable_tmpfs = ",exec" if "/work/pytest_driver.py" in command.argv else ""
        result = SandboxExecution(command, self.image_id or settings.image, None, started, 0.0, Capture(None))
        attempted = False
        try:
            image_id = self.image_id or self.prepare()
            result.image_id = image_id
            attempted = True
            launch = self._control([
                "run", "-d", "--name", name, "--label", "task-factory.sandbox=1",
                "--pull=never", "--network=none", "--read-only", "--init",
                "--cap-drop=ALL", "--security-opt", "no-new-privileges",
                "--pids-limit", str(settings.pids_limit), "--memory", f"{settings.memory_mb}m",
                "--memory-swap", f"{settings.memory_mb}m",
                "--cpus", str(settings.cpus), "--user", "65532:65532",
                "--tmpfs", "/work:rw,nosuid,nodev,size=134217728,mode=0755" + executable_tmpfs,
                "--tmpfs", "/tmp:rw,nosuid,nodev,size=67108864,mode=1777" + executable_tmpfs,
                "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONUNBUFFERED=1",
                "--workdir", "/work", "--entrypoint", "python", image_id,
                "-I", "-c", "import time; time.sleep(86400)",
            ])
            result.sandbox_id = launch.stdout.decode().strip()
            inspected = json.loads(self._control(["inspect", name]).stdout)[0]
            host = inspected["HostConfig"]
            result.isolation = {
                "network": host["NetworkMode"], "rootfs_readonly": host["ReadonlyRootfs"],
                "user": inspected["Config"]["User"], "privileged": host["Privileged"],
                "host_mounts": any(mount["Type"] in ("bind", "volume") for mount in inspected["Mounts"]),
                "capabilities_dropped": host["CapDrop"], "capabilities_added": host["CapAdd"],
                "security_options": host["SecurityOpt"], "memory_bytes": host["Memory"],
                "pids_limit": host["PidsLimit"],
            }
            if (result.isolation["network"] != "none" or not result.isolation["rootfs_readonly"]
                    or result.isolation["user"] != "65532:65532" or result.isolation["privileged"]
                    or result.isolation["host_mounts"] or "ALL" not in (host["CapDrop"] or [])
                    or host["CapAdd"] or not any(option.startswith("no-new-privileges") for option in host["SecurityOpt"] or [])):
                raise SandboxUnavailable("container isolation settings do not match runner policy")
            self._upload(name, repo, "/work/repo")
            if checks is not None:
                self._upload(name, checks, "/work/checks")
            driver = Path(__file__).parent / "harness/unittest_driver.py"
            self._upload(name, driver, "/work")
            self._upload(name, Path(__file__).parent / "harness/pytest_driver.py", "/work")
            # Fixed setup code runs as root; candidate/test execution never does.
            setup = (
                "import os; os.mkdir('/work/results'); os.chmod('/work/results',0o777); "
                "os.mkdir('/work/venv'); os.chmod('/work/venv',0o777); "
                "os.chmod('/work/repo',0o777); "
                "[os.chmod(os.path.join(p,n),os.stat(os.path.join(p,n)).st_mode | "
                "(0o777 if os.path.isdir(os.path.join(p,n)) else 0o666)) "
                "for p,ds,fs in os.walk('/work/repo') for n in ds+fs]"
            )
            self._control(["exec", "--user", "0", name, "python", "-I", "-c", setup])
            cwd = "/work/repo" + ("/" + command.cwd if command.cwd != "." else "")
            result.capture = capture(
                [self.docker, "exec", "--workdir", cwd, name, *command.argv],
                min(settings.timeout_seconds, timeout) if timeout is not None else settings.timeout_seconds,
                settings.max_output_bytes,
            )
            if test_report and not (result.capture.timed_out or result.capture.output_limited):
                read_report = (
                    "import pathlib,stat,sys; p=pathlib.Path('/work/results/report.json'); "
                    "assert stat.S_ISREG(p.lstat().st_mode), 'report must be a regular file'; "
                    "sys.stdout.buffer.write(p.read_bytes())"
                )
                copied = self._control(["exec", name, "python", "-I", "-c", read_report],
                                       limit=settings.max_output_bytes)
                result.report = copied.stdout
        except (OSError, ValueError, KeyError, IndexError, tarfile.TarError, StoreError) as exc:
            result.infrastructure_error = str(exc)
        finally:
            if attempted:
                try:
                    cleanup = capture([self.docker, "rm", "--force", name], 10)
                    if cleanup.exit_code != 0 and b"No such container" not in cleanup.stderr:
                        result.infrastructure_error = "container cleanup failed: " + cleanup.stderr.decode(errors="replace")[-1000:]
                except OSError:
                    result.infrastructure_error = "container cleanup could not be executed"
            result.elapsed_seconds = time.monotonic() - beginning
        return result

    def _upload(self, name: str, source: Path, target: str):
        # docker cp cannot upload into a read-only rootfs even when the target
        # is tmpfs. Stream regular files through a fixed receiver instead.
        files = ([{"path": source.name}] if source.is_file() else directory_manifest(source))
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w") as tar:
            for entry in files:
                path = source if source.is_file() else source / entry["path"]
                data = path.read_bytes()
                info = tarfile.TarInfo(entry["path"])
                info.size = len(data)
                info.mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
                tar.addfile(info, io.BytesIO(data))
        receiver = (
            "import pathlib,sys,tarfile; root=pathlib.Path(sys.argv[1]); root.mkdir(parents=True,exist_ok=True); "
            "archive=tarfile.open(fileobj=sys.stdin.buffer,mode='r|'); "
            "\nfor member in archive:\n"
            " p=pathlib.PurePosixPath(member.name)\n"
            " if not member.isfile() or p.is_absolute() or '..' in p.parts: raise ValueError('invalid upload')\n"
            " out=root.joinpath(*p.parts); out.parent.mkdir(parents=True,exist_ok=True)\n"
            " out.write_bytes(archive.extractfile(member).read()); out.chmod(member.mode & 0o777)\n"
        )
        self._control(["exec", "--user", "0", "-i", name, "python", "-I", "-c", receiver, target],
                      stdin=archive.getvalue())

    def _control(self, args: list[str], *, limit: int = 1048576, stdin: bytes | None = None) -> Capture:
        result = capture([self.docker, *args], 20, limit, stdin)
        if result.exit_code != 0 or result.timed_out or result.output_limited:
            message = result.stderr.decode(errors="replace")[-1000:]
            raise SandboxUnavailable(f"Docker {args[0]} failed: {message}")
        return result


def unittest_command(*, discover: str | None = None, file: str | None = None) -> CommandSpec:
    if bool(discover) == bool(file):
        raise ValueError("choose discovery or a feature file")
    return CommandSpec(argv=[
        "python", "-I", "/work/unittest_driver.py", "--repo", "/work/repo",
        "--report", "/work/results/report.json",
        *( ["--discover", discover] if discover else ["--file", "/work/checks/" + file] ),
    ])


def test_command(config, *, discover=None, file=None):
    if config.report_format != "pytest":
        return unittest_command(discover=discover, file=file)
    if bool(discover) == bool(file):
        raise ValueError("choose discovery or a feature file")
    return CommandSpec(argv=["python", "-I", "/work/pytest_driver.py", "--repo", "/work/repo",
                            "--report", "/work/results/report.json",
                            *(["--discover", discover] if discover else ["--file", "/work/checks/" + file])])
