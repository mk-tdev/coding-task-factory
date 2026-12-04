# Demo

## Live app

**https://factory-gate-592877787845.asia-southeast1.run.app**

Open, no login, read-only. This is the factory's mission control: a 3D replay of
every recorded campaign, streamed from the cloud runner that built the tasks.

**First visit may take about 90 seconds.** To save cost, the cloud runner (a
Google Cloud VM) sleeps when nobody is watching. If it is asleep, the link shows a
terminal-style wake screen ("Runner asleep → waking → booting") with the VM's real
state and progress. It then hands over to mission control on the same address
("ACCESS GRANTED"). Keep the tab open while it wakes. Once awake it stays up while
anyone is watching and goes back to sleep after 30 quiet minutes.

Can't wait? The always-on links below need no runner.

| Link | What it is |
| --- | --- |
| [Live app](https://factory-gate-592877787845.asia-southeast1.run.app) | Live 3D mission control from the cloud runner (wakes on visit) |
| [Demo hub](https://mk-tdev.github.io/coding-task-factory/) | Landing page: release numbers and the ways in |
| [Evidence dashboard](https://mk-tdev.github.io/coding-task-factory/docs/dashboard.html) | Per-task gates, fault variants, Harbor rewards and agent trials |
| [3D replay snapshot](https://mk-tdev.github.io/coding-task-factory/docs/mission-control.html) | The same mission control, frozen, always instant |
| [Source](https://github.com/mk-tdev/coding-task-factory) | Code, tasks, release evidence and CI |

## What to look at in the live app

1. **The replay plays on its own** at 2× from the first campaign. Each beam from
   the Codex antenna is one recorded model call landing at the station that made
   it: Contract, Reference, Tests, Gates (L0–L8), Diagnose. Accepted tasks fly to
   the Harbor ship; rejected ones drop onto the Rejected or Needs-review shelves.
2. **Campaign ledger (right).** Click a campaign to jump to it. Good ones to try:
   - `click-extension-revised`: one test repaired once, then
     `help-formatter-tables` accepted; `bounded-verbosity-option` rejected because
     its tests passed even without the feature.
   - `click-extension`: the factory stops for a human when the brief and the tests
     contradict each other (hover the amber Needs-review cubes for the reason).
   - `click-utils-trial`: a 3 December run on the cloud runner. Codex wrote a test
     that crashed the test runner itself; the gates rejected it on the first check.
3. **Release** (last timeline segment): the six tasks load onto the ship.
4. **Left rail:** the typed uplink feed of each call, the raw log, and the
   runner's vitals (CPU, memory, boot cost, Codex online).

| Control | Action |
| --- | --- |
| `Space` | play / pause |
| `←` `→` | step through events |
| speed button | 1× → 2× → 4× |
| `C` / `Esc` | cinema mode (letterbox) on / off |
| `H` | hide panels |
| `D` | director camera on / off |
| drag / scroll / hover | orbit / zoom / details |
| **Classic** button | the plain 2D board |

The view is a **replay** of recorded campaigns. Call order, stage, status and
outcomes come from each campaign's `state.json`; the timing is compressed. Public
views are redacted (no home paths, e-mail addresses or tokens).

## Release at a glance

| | |
| --- | --- |
| Tasks | 6 feature tasks across 4 Click subsystems, from `pallets/click` 8.5.1 at `cf19179e` |
| Harbor 0.25.0 | 12/12 nop/oracle trials as expected (nop 0.0, oracle 1.0) |
| Fault detection | 21/21 fault variants caught across 114 isolated observations |
| Real agent | Codex `gpt-5.6-sol` solved 18/18 trials (reported as solvability, not difficulty) |
| CI | 196 tests, release audit and Harbor verification of all six tasks, [green](https://github.com/mk-tdev/coding-task-factory/actions/runs/47117849637) |

## How the live app stays available and cheap

- A small gate on Google Cloud Run (`gate/` in the repository) always answers the
  link. It scales to zero, so it costs nothing while idle.
- When the runner is asleep, the wake page's script asks the gate to start it.
  Crawlers that only fetch the page wake nothing. The gate's service account may
  only get and start this one VM.
- Once the runner answers its health check, the gate proxies every request to it,
  so visitors only ever see the gate's address.
- The VM powers itself off after 30 minutes with no visitors. It never does so
  while a factory job, container or SSH session is active. It costs about
  $0.15/hour only while awake.

Details: [docs/cloud-runner.md](../../docs/cloud-runner.md#sharing-the-demo).

## Demo video

**[Watch the 3-minute demo on YouTube](https://youtu.be/u4Z0p24rUGY)**

The current submission video is exactly **3:00**, **1920×1080 at 30 fps**, with
English narration, captions, chapter titles and a PixelTrendAnalytics closing
card. It covers the pipeline, the accepted/rejected extension campaign, human
review, the six-task release, Harbor checks, the agent study and cloud operation.

It uses actual captures of the public app and evidence dashboard. Campaigns are
explicitly labeled as **recorded, compressed replay**. The package and agent-study
graphics are derived from the release files. The generic voice is synthesized;
there is no impersonation or fabricated execution output. The older release recording
below remains available.

- [English captions](coding-task-factory-demo-3min.en.srt) (also burned into the video).
- [Narration transcript](coding-task-factory-demo-3min.transcript.md).
- [Sources, chapter timings and SHA-256](coding-task-factory-demo-3min.sources.json).
- [Production notes and rebuild commands](production/README.md).

The original storyboard is [docs/demo-video-script.md](../../docs/demo-video-script.md);
the exact recorded narration is in the transcript above.

---

## Recorded terminal walkthrough (v0.6.0)

[Download the 4 minute 32 second MP4](https://github.com/mk-tdev/coding-task-factory/releases/download/v0.6.0/coding-task-factory-demo.mp4).
It predates the sixth task and the 3D mission control.

The video renders actual CLI output from five recorded segments: fresh generation,
first recovery, the two-cycle Duration repair, stricter final verification, and
an actual zero-call resume/checksum audit. Failed attempts remain visible. No
success output is fabricated. Segments are concatenated for explanation; idle
waits are shortened to at most 1.5 seconds. The displayed timeline is the combined
recording timeline, not an unedited continuous wall-clock capture.

- `recordings/`: unmodified original per-run asciicast files with timestamps.
- `coding-task-factory-demo.cast`: concatenated terminal output.
- `coding-task-factory-demo.sources.json`: segment headers, hashes and time offsets.
- `coding-task-factory-demo.timeline.json`: video/event mapping and media hash.

The MP4 is a GitHub release asset to keep the source checkout small. A local copy
is also prepared here. There is no audio. Re-render with Pillow, ffmpeg and a
monospaced font:

```bash
uv run --with pillow python scripts/render_demo.py \
  submission/demo/coding-task-factory-demo.cast artifacts/recreated-demo.mp4 \
  --idle-limit 1.5 --font /absolute/path/to/monospace.ttf
```

`Menlo.ttc` is the default on macOS. The source recordings and public JSON reports
allow reviewing exact steps without watching the video.
