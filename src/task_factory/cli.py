"""Machine-readable CLI for the implemented pre-release foundations."""

from __future__ import annotations

from functools import wraps
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Annotated

from pydantic import ValidationError
import typer

from task_factory import __version__
from task_factory.fixtures import FIXTURES, materialize
from task_factory.models import SCHEMA_MODELS, TaskContract, SandboxSettings
from task_factory.acceptance import validate_fixture, FixtureCase, FixtureReport, TaskCase, TaskReport
from task_factory.repository import ingest, profile
from task_factory.generation import construct, ReplayProvider, OpenAIProvider, LiveSettings
from task_factory.exporter import export_task, DEFAULT_IMAGE
from task_factory.serialization import atomic_write, canonical_bytes
from task_factory.harbor import verify_packages
from task_factory.codex_provider import CodexProvider, CodexSettings
from task_factory.repair import TestRepairProvider
from task_factory.campaign import CampaignSpec, RepairDiagnosis, run_campaign, load_campaign
from task_factory.discovery import propose_campaign
from task_factory.sandbox import DockerRunner
from task_factory.storage import RunStore, StoreError

app = typer.Typer(no_args_is_help=True, help="Construct, verify and export repository-grounded coding tasks.")
runs = typer.Typer(no_args_is_help=True, help="Create and inspect recorded runs.")
fixtures = typer.Typer(no_args_is_help=True, help="Development repositories without hidden answer assets.")
contracts = typer.Typer(no_args_is_help=True, help="Validate internal task contracts.")
sandbox = typer.Typer(no_args_is_help=True, help="Prepare the Docker execution environment.")
repos = typer.Typer(no_args_is_help=True, help="Snapshot and profile local Python/unittest repositories.")
campaigns = typer.Typer(no_args_is_help=True, help="Run and resume local batches with shared budgets and bounded repairs.")
app.add_typer(runs, name="runs")
app.add_typer(fixtures, name="fixtures")
app.add_typer(contracts, name="contracts")
app.add_typer(sandbox, name="sandbox")
app.add_typer(repos, name="repos")
app.add_typer(campaigns, name="campaign")


def emit(value):
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    typer.echo(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))


def guarded(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except ValidationError as exc:
            # Do not print source contents/provider responses in validation errors.
            errors = [{"field": ".".join(map(str, error["loc"])), "message": error["msg"]}
                      for error in exc.errors(include_input=False, include_context=False, include_url=False)]
            typer.echo(json.dumps({"error": "validation_failed", "details": errors}), err=True)
            raise typer.Exit(2) from None
        except (StoreError, OSError, ValueError) as exc:
            typer.echo(json.dumps({"error": str(exc)}), err=True)
            raise typer.Exit(1) from None
    return wrapper


def choose_provider(repository, replay_case, live_settings, codex_settings):
    if sum(path is not None for path in (replay_case, live_settings, codex_settings)) != 1:
        raise StoreError("choose exactly one of --replay-case, --live-settings or --codex-settings")
    if replay_case:
        return ReplayProvider(replay_case, repository)
    if live_settings:
        return OpenAIProvider(LiveSettings.model_validate_json(live_settings.read_bytes()))
    return CodexProvider(CodexSettings.model_validate_json(codex_settings.read_bytes()))


@app.callback()
def main(ctx: typer.Context, store: Annotated[Path, typer.Option(help="Run-store directory.")] = Path(".factory")):
    ctx.obj = RunStore(store)


@app.command()
@guarded
def doctor():
    """Inspect local tools. Missing future-phase tools are informational."""
    docker = shutil.which("docker")
    daemon = False
    if docker:
        try:
            daemon = subprocess.run([docker, "info", "--format", "{{.ServerVersion}}"],
                                    capture_output=True, timeout=3).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass
    emit({
        "version": __version__, "python": sys.version.split()[0],
        "dependencies": {name: version(name) for name in ("pydantic", "typer")},
        "tools": {name: shutil.which(name) is not None for name in ("uv", "docker", "harbor")},
        "docker_daemon_available": daemon,
        "disk_free_bytes": shutil.disk_usage(Path.cwd()).free,
        "implemented": ["contracts", "run_storage", "fixture_materialization", "docker_sandbox",
                        "normalized_reports", "fixture_acceptance", "local_repository_acceptance",
                        "repository_ingestion", "staged_construction", "replay_provider", "openai_provider", "codex_provider",
                        "local_campaigns", "bounded_automatic_repairs", "harbor_export"],
        "external_requirements": ["organizer_repository_and_interface", "submission_template", "live_provider_credentials"],
    })


@app.command()
@guarded
def schema(model: str):
    """Print a model's JSON Schema; names are listed in the error for unknown models."""
    models = {**SCHEMA_MODELS, "fixture-case": FixtureCase, "fixture-report": FixtureReport,
              "task-case": TaskCase, "task-report": TaskReport, "live-settings": LiveSettings,
              "codex-settings": CodexSettings, "campaign": CampaignSpec, "repair-diagnosis": RepairDiagnosis}
    if model not in models:
        raise StoreError(f"choose a schema: {', '.join(models)}")
    emit(models[model].model_json_schema())


@contracts.command("validate")
@guarded
def validate_contract(path: Path):
    """Validate and normalize a task contract, without claiming task correctness."""
    emit(TaskContract.model_validate_json(path.read_bytes()))


@fixtures.command("list")
def list_fixtures():
    emit({name: {"description": description, "development_fixture": True} for name, description in FIXTURES.items()})


@fixtures.command("init")
@guarded
def init_fixture(name: str, destination: Annotated[Path, typer.Option(help="New output directory.")]):
    snapshot = materialize(name, destination)
    emit({"destination": str(destination.resolve()), "snapshot": snapshot.model_dump(mode="json")})


@runs.command("create")
@guarded
def create_run(ctx: typer.Context, config: Annotated[Path | None, typer.Option()] = None,
               mode: Annotated[str, typer.Option(help="replay, live, or fixture; records intent only.")] = "replay"):
    emit(ctx.obj.create(config_path=config, mode=mode))


@runs.command("list")
@guarded
def list_runs(ctx: typer.Context):
    emit({"run_ids": ctx.obj.list_runs()})


@runs.command("show")
@guarded
def show_run(ctx: typer.Context, run_id: str):
    """Refresh source identities before showing stage validity."""
    emit(ctx.obj.resume(run_id))


@runs.command("input")
@guarded
def bind_input(ctx: typer.Context, run_id: str, name: str, path: Path,
               model: Annotated[str, typer.Option(help="file, directory, task_contract, repository_config, repository_snapshot.")] = "file"):
    emit(ctx.obj.bind_input(run_id, name, path, model))


@runs.command("record")
@guarded
def record_stage(
    ctx: typer.Context, run_id: str, stage: str,
    output: Annotated[list[str], typer.Option("--output", help="Named artifact: name=path; repeatable.")],
    inputs: Annotated[list[str] | None, typer.Option("--input", help="Bound input name; repeatable.")] = None,
    depends_on: Annotated[list[str] | None, typer.Option(help="Upstream stage; repeatable.")] = None,
    implementation_version: Annotated[str, typer.Option()] = "manual-v1",
    force: Annotated[bool, typer.Option(help="Append a new record even when hashes match; no work is executed.")] = False,
):
    """Record existing outputs; does not execute stages or certify task acceptance."""
    outputs = {}
    for item in output:
        name, separator, path = item.partition("=")
        if not separator or not path or name in outputs:
            raise StoreError("outputs must have unique names and use name=path")
        outputs[name] = Path(path)
    emit(ctx.obj.record_stage(run_id, stage, inputs=inputs or [], dependencies=depends_on or [],
                             outputs=outputs, implementation_version=implementation_version, force=force))


@runs.command("events")
@guarded
def run_events(ctx: typer.Context, run_id: str):
    emit([event.model_dump(mode="json") for event in ctx.obj.history(run_id)])


@app.command()
@guarded
def resume(ctx: typer.Context, run_id: Annotated[str, typer.Option()]):
    """Audit cache records and list pending work without executing it."""
    state = ctx.obj.resume(run_id)
    emit({
        "run_id": run_id, "config_status": state.config_status,
        "reusable_stages": [name for name, record in state.stages.items() if record.status == "complete"],
        "pending_stages": [name for name, record in state.stages.items() if record.status == "stale"],
        "unavailable_inputs": {name: binding.status for name, binding in state.inputs.items() if binding.status != "valid"},
        "executes_pending_work": False,
    })


@sandbox.command("prepare")
@guarded
def prepare_sandbox(image: Annotated[str, typer.Option()] = DEFAULT_IMAGE,
                    pull: Annotated[bool, typer.Option(help="Explicitly download/refresh the image.")] = False):
    runner = DockerRunner(SandboxSettings(image=image))
    emit({"image": image, "image_id": runner.prepare(pull=pull)})


@app.command("validate")
@guarded
def validate_fixture_command(
    ctx: typer.Context,
    fixture: Annotated[Path, typer.Option(help="Materialized fixture directory, containing repo/ and snapshot.json.")],
    case: Annotated[Path, typer.Option(help="Private fixture task-case directory.")],
    image: Annotated[str, typer.Option()] = DEFAULT_IMAGE,
    timeout: Annotated[float, typer.Option(help="Maximum seconds per test/build command.")] = 30.0,
    repetitions: Annotated[int, typer.Option(min=2)] = 2,
    run_id: Annotated[str | None, typer.Option()] = None,
    config: Annotated[Path | None, typer.Option()] = None,
):
    """Run the real Docker fixture matrix and persist acceptance evidence."""
    report, path = validate_fixture(ctx.obj, fixture, case, settings=SandboxSettings(image=image, timeout_seconds=timeout),
                                    run_id=run_id, config_path=config, repetitions=repetitions)
    emit({"run_id": report.run_id, "fixture": report.fixture,
          "decision": report.validation.decision, "policy": report.validation.policy,
          "scope": report.validation.scope, "executions": len(report.executions),
          "gates": {name: gate.outcome for name, gate in report.validation.gates.items()},
          "report": str(path), "summary": str(path.with_suffix(".md"))})
    if report.validation.decision != "accepted":
        raise typer.Exit(3 if report.validation.decision == "rejected" else 4)


@repos.command("ingest")
@guarded
def ingest_repository(source: Path, destination: Annotated[Path, typer.Option()],
                      repository_id: Annotated[str, typer.Option()],
                      test_directory: Annotated[str, typer.Option()] = "tests"):
    """Copy a bounded local source tree; never run its setup scripts."""
    emit(ingest(source, destination, repository_id, test_directory))


@repos.command("ingest-pytest")
@guarded
def ingest_pytest_repository(source: Path, destination: Annotated[Path, typer.Option()],
                            repository_id: Annotated[str, typer.Option()],
                            image: Annotated[str, typer.Option()], dockerfile: Annotated[Path, typer.Option()],
                            repository_url: Annotated[str, typer.Option()], license_id: Annotated[str, typer.Option()],
                            submission: Annotated[bool, typer.Option()] = False):
    """Snapshot a pristine Git repository with an offline editable pytest runtime."""
    emit(ingest(source, destination, repository_id, pytest=True, runtime_image=image,
                environment_dockerfile=dockerfile, repository_url=repository_url,
                license_id=license_id, submission=submission))


@repos.command("profile")
@guarded
def profile_repository(repository: Path):
    """Parse public interfaces without importing target code."""
    emit(profile(repository))


@app.command("generate")
@guarded
def generate_task(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
                  destination: Annotated[Path, typer.Option()], brief: Annotated[str, typer.Option()],
                  replay_case: Annotated[Path | None, typer.Option()] = None,
                  live_settings: Annotated[Path | None, typer.Option(help="JSON settings; live mode uses OPENAI_API_KEY.")] = None,
                  codex_settings: Annotated[Path | None, typer.Option(help="Live construction through an authenticated Codex CLI.")] = None,
                  config: Annotated[Path | None, typer.Option()] = None):
    """Construct one task in four recorded stages; acceptance is a separate step."""
    provider = choose_provider(repository, replay_case, live_settings, codex_settings)
    emit(construct(ctx.obj, repository, destination, provider, brief=brief, config_path=config))


@app.command("build")
@guarded
def build_task(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
               destination: Annotated[Path, typer.Option()], brief: Annotated[str, typer.Option()],
               replay_case: Annotated[Path | None, typer.Option()] = None,
               live_settings: Annotated[Path | None, typer.Option()] = None,
               codex_settings: Annotated[Path | None, typer.Option()] = None,
               config: Annotated[Path | None, typer.Option()] = None,
               image: Annotated[str, typer.Option()] = DEFAULT_IMAGE,
               export_image: Annotated[str, typer.Option()] = DEFAULT_IMAGE):
    """Construct, evaluate and export one task; failures retain their evidence."""
    if destination.exists() or destination.is_symlink():
        raise StoreError("build requires a new destination")
    provider = choose_provider(repository, replay_case, live_settings, codex_settings)
    generated = construct(ctx.obj, repository, destination / "construction", provider, brief=brief, config_path=config)
    report, path = validate_fixture(ctx.obj, repository, Path(generated["case"]), general=True,
        settings=SandboxSettings(image=image), run_id=generated["run_id"])
    result = {**generated, "acceptance": report.validation.decision, "policy": report.validation.policy,
              "report": str(path), "export": None}
    if report.validation.decision == "accepted":
        target = destination / "task"
        export_task(ctx.obj, repository, Path(generated["case"]), path, target, image=export_image)
        result["export"] = str(target.resolve())
    atomic_write(destination / "result.json", canonical_bytes(result) + b"\n")
    emit(result)
    if report.validation.decision != "accepted":
        raise typer.Exit(3 if report.validation.decision == "rejected" else 4)


@app.command("repair-tests")
@guarded
def repair_tests_command(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
                         parent: Annotated[Path, typer.Option(help="Exact committed construction.json from the failed attempt.")],
                         destination: Annotated[Path, typer.Option()], feedback: Annotated[str, typer.Option()],
                         config: Annotated[Path, typer.Option()],
                         codex_settings: Annotated[Path | None, typer.Option()] = None,
                         live_settings: Annotated[Path | None, typer.Option()] = None):
    """Repair only tests in a new attempt; retain parent contract and implementations."""
    if destination.exists() or destination.is_symlink():
        raise StoreError("test repair requires a new destination")
    base = choose_provider(repository, None, live_settings, codex_settings)
    provider = TestRepairProvider(base, ctx.obj, parent, feedback)
    generated = construct(ctx.obj, repository, destination / "construction", provider,
                          brief="Retain the parent task; apply the explicitly requested test repair only.", config_path=config)
    report, path = validate_fixture(ctx.obj, repository, Path(generated["case"]), general=True,
                                   run_id=generated["run_id"])
    result = {**generated, "acceptance": report.validation.decision, "policy": report.validation.policy,
              "report": str(path), "export": None}
    if report.validation.decision == "accepted":
        target = destination / "task"
        export_task(ctx.obj, repository, Path(generated["case"]), path, target)
        result["export"] = str(target.resolve())
    atomic_write(destination / "result.json", canonical_bytes(result) + b"\n")
    emit(result)
    if report.validation.decision != "accepted":
        raise typer.Exit(3 if report.validation.decision == "rejected" else 4)


@app.command("evaluate")
@guarded
def evaluate_task(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
                  case: Annotated[Path, typer.Option()], run_id: Annotated[str | None, typer.Option()] = None,
                  image: Annotated[str, typer.Option()] = DEFAULT_IMAGE,
                  timeout: Annotated[float, typer.Option()] = 30.0):
    """Run local-v1 acceptance (or fixture-v1 for a development repository)."""
    report, path = validate_fixture(ctx.obj, repository, case, run_id=run_id,
        settings=SandboxSettings(image=image, timeout_seconds=timeout), general=True)
    emit({"run_id": report.run_id, "decision": report.validation.decision, "policy": report.validation.policy,
          "executions": len(report.executions), "report": str(path), "summary": str(path.with_suffix(".md"))})
    if report.validation.decision != "accepted":
        raise typer.Exit(3 if report.validation.decision == "rejected" else 4)


@app.command("export")
@guarded
def export_command(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
                   case: Annotated[Path, typer.Option()], report: Annotated[Path, typer.Option()],
                   destination: Annotated[Path, typer.Option()], image: Annotated[str, typer.Option()] = DEFAULT_IMAGE):
    """Export a current accepted task using the pinned Harbor 1.4 adapter."""
    manifest = export_task(ctx.obj, repository, case, report, destination, image=image)
    emit({"task_id": manifest.task_id, "destination": str(destination.resolve()),
          "manifest": str((destination / "factory-manifest.json").resolve()), "files": len(manifest.files)})


@app.command("demo")
@guarded
def demo(ctx: typer.Context, destination: Annotated[Path, typer.Option()] = Path("artifacts/demo"),
         cases: Annotated[Path, typer.Option()] = Path("tests/fixture_cases"),
         image: Annotated[str, typer.Option()] = DEFAULT_IMAGE,
         export_image: Annotated[str, typer.Option()] = DEFAULT_IMAGE):
    """Replay, validate and export both development tasks with real containers."""
    if destination.exists() or destination.is_symlink():
        raise StoreError("demo requires a new destination")
    destination = destination.absolute()
    destination.mkdir(parents=True)
    results = []
    for name in FIXTURES:
        repository = destination / "repositories" / name
        materialize(name, repository)
        provider = ReplayProvider(cases / name, repository)
        generated = construct(ctx.obj, repository, destination / "construction" / name, provider,
                              brief="Reproduce the authored development task and record every construction stage.")
        report, path = validate_fixture(ctx.obj, repository, Path(generated["case"]), general=True,
            settings=SandboxSettings(image=image), run_id=generated["run_id"])
        result = {**generated, "acceptance": report.validation.decision, "decision": report.validation.decision, "report": str(path),
                  "policy": report.validation.policy, "executions": len(report.executions)}
        if report.validation.decision == "accepted":
            target = destination / "tasks" / report.validation.task_id
            export_task(ctx.obj, repository, Path(generated["case"]), path, target, image=export_image)
            result["export"] = str(target)
        results.append(result)
        atomic_write(destination / "results.json", canonical_bytes(results) + b"\n")
    lines = ["# Coding Task Factory demo", "", "Mode: authored fixture replay. Model calls: 0. Cost: $0.", "",
             "| Task | Decision | Policy | Observations |", "| --- | --- | --- | --- |"]
    lines += [f"| {item['task_id']} | {item['decision']} | {item['policy']} | {item['executions']} |" for item in results]
    lines += ["", "Harbor nop/oracle runs are separate from these Docker acceptance results.", ""]
    atomic_write(destination / "report.md", "\n".join(lines).encode())
    emit({"destination": str(destination), "results": results})
    if any(item["decision"] != "accepted" for item in results):
        raise typer.Exit(3)


@app.command("verify-package")
@guarded
def verify_package_command(tasks: Annotated[Path, typer.Option()], destination: Annotated[Path, typer.Option()],
                           harbor: Annotated[str, typer.Option(help="Pinned Harbor executable path.")] = "harbor",
                           timeout: Annotated[float, typer.Option(min=1.0)] = 600.0):
    """Lint and execute nop/oracle locally; verify rewards and trial health."""
    result = verify_packages(tasks, destination, executable=harbor, timeout=timeout)
    emit(result)
    if result["status"] != "passed":
        raise typer.Exit(3)


@campaigns.command("run")
@guarded
def campaign_run(ctx: typer.Context, manifest: Path, destination: Annotated[Path, typer.Option()],
                 harbor: Annotated[str, typer.Option()] = "harbor"):
    """Generate, diagnose, repair, validate and export a pinned local batch."""
    state = run_campaign(ctx.obj, manifest, destination, harbor=harbor)
    emit({"name": state["name"], "status": state["status"], "model_calls": len(state["calls"]),
          "tasks": {key: value["status"] for key, value in state["tasks"].items()},
          "report": str((destination / "report.md").resolve())})
    if state["status"] != "complete":
        raise typer.Exit(4 if state["status"] == "budget_exhausted" else 3)


@campaigns.command("propose")
@guarded
def campaign_propose(ctx: typer.Context, repository: Annotated[Path, typer.Option()],
                     codex_settings: Annotated[Path, typer.Option()], destination: Annotated[Path, typer.Option()],
                     avoid: Annotated[Path | None, typer.Option(help="Existing proposals JSON to extend without repeating")] = None,
                     take: Annotated[int, typer.Option(help="Keep the first N of five proposals in campaign.json")] = 5):
    """Propose five distinct feature briefs in one recorded, bounded live call."""
    emit(propose_campaign(ctx.obj, repository, codex_settings, destination, avoid=avoid, take=take))


@campaigns.command("resume")
@guarded
def campaign_resume(ctx: typer.Context, manifest: Path, destination: Annotated[Path, typer.Option()],
                    harbor: Annotated[str, typer.Option()] = "harbor"):
    """Resume unchanged checkpoints without replaying unknown model calls."""
    state = run_campaign(ctx.obj, manifest, destination, resume=True, harbor=harbor)
    emit({"name": state["name"], "status": state["status"], "model_calls": len(state["calls"]),
          "tasks": {key: value["status"] for key, value in state["tasks"].items()},
          "report": str((destination / "report.md").resolve())})
    if state["status"] != "complete":
        raise typer.Exit(4 if state["status"] == "budget_exhausted" else 3)


@campaigns.command("show")
@guarded
def campaign_show(destination: Path):
    """Read the latest atomic checkpoint while a local campaign is running."""
    state = load_campaign(destination)
    emit({"name": state["name"], "status": state["status"], "deadline_at": state["deadline_at"],
          "model_calls": len(state["calls"]), "active_task": state.get("active_task"),
          "tasks": {key: {"status": value["status"], "attempts": len(value["attempts"]),
                           "reason": value.get("reason")} for key, value in state["tasks"].items()}})
