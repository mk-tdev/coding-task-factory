# PixelTrendAnalytics — Coding Task Factory

**Team leader:** Muthukumar Arunachalam  
**Track:** Coding Task Factory  
**Status:** Prepared for participant upload; the user handles portal submission.

## Files to submit

| Deliverable | Location |
| --- | --- |
| Source and setup | [Public GitHub repository](https://github.com/mk-tdev/coding-task-factory) |
| Six runnable Click task packages | [Task collection](release/tasks) |
| Validation, failures and model traces | [Evidence](release/evidence) · [Summary](release/evidence/summary.json) |
| Official-template slides | [PowerPoint](slides/PixelTrendAnalytics-Coding-Task-Factory.pptx) · [PDF](slides/PixelTrendAnalytics-Coding-Task-Factory.pdf) |
| Editable slide deck | [Google Slides](https://docs.google.com/presentation/d/1yf_Q5B4uPIftFpC01ZKhuRuEqAg9D52Ybbyx1T3YjNM/edit) |
| Current 3-minute demo | [Watch on YouTube](https://youtu.be/u4Z0p24rUGY) · [Captions](demo/coding-task-factory-demo-3min.en.srt) · [Video details](demo/README.md#demo-video) |
| Archived CLI walkthrough | [Original MP4](https://github.com/mk-tdev/coding-task-factory/releases/download/v0.6.0/coding-task-factory-demo.mp4) · [Original terminal output](demo/coding-task-factory-demo.cast) |
| Technical explanation and commands | [Runbook](../docs/submission-runbook.md) |
| Task catalogue and variation | [Six tasks compared](../docs/tasks.md) · [Evidence dashboard](../docs/dashboard.html) |
| Real coding-agent results | [Agent study](release/evidence/agent-study) |
| Form copy | [Copy-ready answers](form-answers.md) |

Downloadable ZIPs and media are attached to [release v0.6.0](https://github.com/mk-tdev/coding-task-factory/releases/tag/v0.6.0).
The [private archive](https://github.com/mk-tdev/coding-task-factory-evidence) retains complete historical development artifacts; public submission evidence is self-contained.

## Verified result

Six feature tasks across four Click subsystems; 114 isolated factory observations; 21 detected fault variants; twelve passing Harbor 0.25.0 nop/oracle trials. 82 logical model calls (38 original, 44 extension) including proposal and rejected attempts. Codex gpt-5.6-sol solved 18/18 agent trials.

The frozen runtime passed **196 tests** in [hosted CI](https://github.com/mk-tdev/coding-task-factory/actions/runs/47117849637), including Docker and real Harbor integration. CI separately revalidates the published six-task collection. Each submitted nop reward is 0 and oracle reward is 1, without exceptions and with separate verifiers. Deliberate diagnostic candidates separately demonstrate 4/9 partial credit, a zero regression veto and a null crash reward.

All tasks start from pristine Click 8.5.1, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause. Native baseline:
2,434 passed, 24 skipped, one expected failure; 31,000 stress tests deselected by upstream default. Execution uses Python 3.12 Linux containers; skipped/deselected cases are not counted as passing tests.

The current three-minute video uses actual public app captures, explicitly labeled recorded campaign replay, release evidence graphics, synthesized English narration and captions. Its sources sidecar records chapter timings and checksums. It is published on [YouTube](https://youtu.be/u4Z0p24rUGY). The archived CLI walkthrough retains its original timing/source sidecars. The deck retains all 11 organizer-template slides, with editable diagrams and the supplied team identity.

## Review without model credentials

```bash
# Direct organizer matrix on one task (expect 0.0 then 1.0):
# harbor run -p submission/release/tasks/<task> -a nop -k 1 -o jobs/nop --no-delete -y
# harbor run -p submission/release/tasks/<task> -a oracle -k 1 -o jobs/oracle --no-delete -y
uv sync --locked
uv venv .harbor025-venv --python 3.12
uv pip install --python .harbor025-venv/bin/python -r tools/harbor025-requirements.txt
uv run python scripts/audit_release.py submission/release
uv run task-factory verify-package --tasks submission/release/tasks \
  --destination artifacts/reviewer-harbor --harbor .harbor025-venv/bin/harbor
```

Allow network while building pinned dependencies; task execution itself has no network. Model authentication is only needed for fresh generation, not package verification.

## Upload handoff

Use the source URL, task ZIP, evidence, deck and demo linked above in the actual portal. The user will perform the upload. No portal submission or organizer acceptance is claimed. See [third-party notices](THIRD_PARTY_NOTICES.md) and the supplied original guidelines.
