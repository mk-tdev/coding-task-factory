# Demo video: 3-minute script

The guidelines ask for "a video demonstration showing the pipeline operating
end-to-end." This script covers that requirement in 3:00. It uses the 3D mission
control as the visual spine, then grounds every claim in real evidence: Harbor
results, the task files, and the agent study. It replaces the 4:32 terminal
walkthrough from v0.6.0, which predates the sixth task.

Narration is about 360 words, roughly 120 words per minute, leaving room for
pauses. Read it calmly. The visuals carry the energy.

Last checked 2026-12-03: CI green (196 tests, release audit, Harbor 0.25 on all
six tasks), every public link returns 200, the live view has no console errors and
shows 16 campaigns with Codex ONLINE.

---

## Before you record (10 minutes)

### 1. Cloud runner

| Check | Command | Expect |
| --- | --- | --- |
| VM is up | `scripts/cloud.sh status` | `RUNNING  IP: 35.197.130.139` (if not: `scripts/cloud.sh up`) |
| Codex is logged in | `scripts/cloud.sh ssh codex login status` | `Logged in using ChatGPT` |
| Keep it awake while you record | `scripts/cloud.sh keepawake on` | `Keep-awake ON` (otherwise it sleeps after 30 quiet minutes) |
| Live view answers | open https://factory-gate-592877787845.asia-southeast1.run.app (or factory.pixeltrendanalytics.com once DNS is live) | boot sequence, then the island; bottom of the left rail shows `CODEX ONLINE` |

Record from the **public live URL** (the wake gate), not the `localhost:8765`
tunnel. It is exactly what judges get (no login, redacted paths). The tunnel
(`scripts/cloud.sh dash`) is only a fallback if the public URL is down.

### 2. Browser tabs, in this order

1. https://factory-gate-592877787845.asia-southeast1.run.app (live mission control; factory.pixeltrendanalytics.com once DNS is live)
2. https://mk-tdev.github.io/coding-task-factory/ (landing page)
3. https://mk-tdev.github.io/coding-task-factory/docs/dashboard.html (evidence dashboard)
4. Optional: a terminal on the VM, `scripts/cloud.sh ssh`, then `cd ~/innodata`

### 3. Screen and recorder

| Item | Setting |
| --- | --- |
| Browser | Full screen (`⌃⌘F`), 1920×1080, bookmarks bar hidden, zoom 100% |
| Terminal | Large font (18 pt+), dark theme, clear screen |
| Recorder | QuickTime or OBS, 1080p 30 fps; record the voice-over separately or live |
| Notifications | macOS Focus on, so no banners appear on screen |

### 4. Mission control controls

The replay **auto-plays from the first campaign at 2×** when the page loads.

| Action | How |
| --- | --- |
| Play / pause | `Space` or the **Pause** button |
| Speed | the **2×** button cycles 1× → 2× → 4× (click once for 4×) |
| Step through events | `←` `→` |
| Jump to a campaign | click it in the **Campaign ledger** (right rail) |
| Jump to a phase | click a segment on the timeline track at the bottom; the last one is **Release** |
| Cinema (letterbox, panels hidden) | `C`; `Esc` exits |
| Hide panels only | `H` |
| Director camera on / off | `D` (dragging or scrolling pauses it for 9 s) |
| Orbit / zoom / details | drag, scroll, hover |

Reload the page right before you hit record to capture the boot sequence
("ACCESS GRANTED") as your opening shot.

---

## Shot list

### 0:00–0:15 · Hook (15 s)

**Screen:** Reload, let the boot sequence play, then press `C` for Cinema. The
director camera orbits the night island while Codex beams arc across the factory.

**Say:**
> "This is a factory that turns a real open-source repository into verified
> coding tasks for AI agents. Every task you'll see was built, attacked and
> verified automatically, and all the evidence is public."

### 0:15–0:35 · The problem (20 s)

**Screen:** `Esc` to leave cinema. Press `D` to stop the director camera, then
slowly hover the stations from left to right: Click 8.5.1 → Contract → Reference
→ Tests → Gates → Harbor dock.

**Say:**
> "Hand-writing benchmark tasks is slow, and a task can look right while its
> tests reward a shortcut. So we pin Click 8.5.1 at one commit, and Codex writes
> a contract, a reference patch and hidden tests, each as a separate step. No
> task ships until it survives nine gates."

### 0:35–1:10 · Watch one campaign build a task (35 s)

**Screen:** Press `D` to turn the director camera back on. Click
`click-extension-revised` in the campaign ledger, click the speed button until it
reads **4×**, and let it run: beams from the Codex antenna to Contract,
Reference, Tests and Gates, then a Diagnose call and a repaired test. The cube for
`help-formatter-tables` flies to the ship; `bounded-verbosity-option` drops into
Rejected.

**Say:**
> "This is a replay from the recorded model-call log. Each beam is one Codex
> call landing at the station that made it. Gates L0 to L8 check for a healthy
> baseline, a genuine gap, and that a removed or deliberately broken patch is
> caught. Here one test was wrong, so diagnosis repaired it once, and the task
> was accepted: aligned, ANSI-aware help tables. The other proposal's
> tests passed even without the feature, so the gates rejected it."

### 1:10–1:35 · The factory says no (25 s)

**Screen:** Click `click-extension`, step with `→` to the end, then hover the
amber cubes on the **Needs review** shelf to show the tooltip reasons.

**Say:**
> "Refusing bad work is the point. When the brief and the tests contradicted
> each other, the factory stopped and asked for a human instead of rewriting the
> contract. In this extension round only one of three proposals became a task,
> and every rejected attempt is published."

**Alternative (fresher example, same length):** click `click-utils-trial` (4/12 calls), the
cloud run from 3 December, and step to the end, where the cube drops into
Rejected. Say instead:
> "Refusing bad work is the point. In this run on our cloud VM, Codex wrote a
> test that blocked file access for the whole test process, which crashed the
> test runner itself. The gates caught it on the first check and rejected the
> task rather than shipping a fragile test. Every rejected attempt is published."

### 1:35–2:05 · Proof: Harbor and the tasks (30 s)

**Screen:** Click the last timeline segment (**Release**). The six containers
load onto the ship and the hologram lists the tasks. Switch to the **evidence
dashboard** tab: scroll the collection table (gates 9/9, nop 0.0, oracle 1.0,
Codex 3/3 per task), then open one task's `instruction.md` and `reference.patch`.

**Say:**
> "The result: six feature tasks across four Click subsystems. Each is a
> standard Harbor 0.25 package. Doing nothing scores zero, the reference scores
> one, twelve out of twelve trials. The tests caught 21 fault variants across
> 114 isolated observations."

### 2:05–2:30 · Real agents (25 s)

**Screen:** Scroll the evidence dashboard to the agent study table (18/18).
Optional cutaway: the terminal on the VM showing
`cat submission/release/evidence/agent-study/codex-followup/study.md`.

**Say:**
> "Then we pointed a real coding agent at them. Codex solved 18 of 18 trials.
> An earlier run on a less clear instruction scored nine of ten tests, which
> showed partial credit working and led us to clean that instruction up. Since
> the same model family built the tasks, we report this as solvability, not
> difficulty."

### 2:30–2:48 · Running in the cloud (18 s)

**Screen:** Back to mission control. Point at the vitals panel at the bottom of the
left rail: CPU, memory, boot cost, `CODEX ONLINE`. Then show the landing page tab
with the **live · wakes on visit** card.

**Say:**
> "Heavy runs happen on a Google Cloud VM that sleeps when nobody is watching.
> Opening the live link wakes it in about a minute and a half, so judges can always
> reach mission control, and the full replay is on GitHub Pages even while it
> sleeps."

Optional 5-second cutaway for this line: the wake screen ("Runner asleep" →
"ACCESS GRANTED"). To capture it, run `scripts/cloud.sh keepawake off` and
`scripts/cloud.sh down` beforehand, then open the live link and record the whole
wake (about 90 seconds) and trim it.

### 2:48–3:00 · Close (12 s)

**Screen:** Landing page hero with the numbers row. Hold on the URL.

**Say:**
> "Real repository in, verified tasks out, with every decision on the record.
> Everything is at mk-tdev.github.io/coding-task-factory."

---

## Honesty notes (keep these true on screen)

- The 3D view **replays recorded campaigns**. Call order, stage, status and
  outcomes come from `artifacts/*/state.json`, but the timing is compressed.
  Say "replay" once, as in the 0:35 line. Don't call it a live run unless
  **Follow live** is showing and active (it appears only while a campaign runs).
- Harbor, fault-variant and agent numbers come from
  `submission/release/evidence/summary.json`. Don't round them.
- `click-utils-trial` is a real rejection, not a staged one. Don't imply it
  shipped or that it is one of the six tasks.
- If you show the terminal, show real output. If you speed it up, label it
  ("sped up ×8").

## Optional: a live segment instead of 2:05–2:30

Pick one. Start it before recording, then cut to it.

**A. Harbor re-verification (no model calls, about 5–8 minutes).** Time-lapse it.

```bash
scripts/cloud.sh job verify 'uv run task-factory verify-package \
  --tasks submission/release/tasks --destination artifacts/verify-video \
  --harbor .harbor025-venv/bin/harbor'
```

Mission control's **Logs** panel (Raw log toggle) and the Harbor reading update
while it runs.

**B. A live Codex campaign (uses your ChatGPT plan, at most 12 calls, about 3–6
minutes).** This shows real beams arriving as Codex works; mission control
switches to **Follow live** automatically. Edit the brief in
`configs/campaign-click-utils-trial.json` first (drop the "must not touch the
filesystem" sentence that caused the last rejection), then:

```bash
scripts/cloud.sh sync
scripts/cloud.sh job utils-live 'uv run python scripts/record_campaign.py \
  --manifest configs/campaign-click-utils-trial.json \
  --destination artifacts/click-utils-live --harbor .harbor025-venv/bin/harbor \
  --recording artifacts/click-utils-live.cast'
```

The outcome is not guaranteed: it may ship or be rejected. Both make a good
segment, so narrate whatever happens. Say "live" only for this footage.

## Troubleshooting while recording

| Symptom | Fix |
| --- | --- |
| Wake screen instead of mission control | the VM was asleep; wait about 90 seconds, or `scripts/cloud.sh up` beforehand |
| Black canvas or frozen scene | hard reload (`⌘⇧R`); the 3D libraries load from jsdelivr |
| Left rail shows `CODEX OFFLINE` | `scripts/cloud.sh ssh codex login status`; the reading refreshes within a minute of logging in |
| Camera keeps moving while you hover | press `D` to turn the director camera off |
| Panels cover the scene | `H` hides them, `C` for full cinema |
| Public URL down for good | `scripts/cloud.sh dash`, then record http://localhost:8765 (same view) |

## After recording

1. Export MP4 (H.264, 1080p) and keep it under the upload limit.
2. Upload it as a release asset or as an unlisted YouTube video, and put the link
   in `submission/demo/README.md` and the slides' results page. Your local
   `.gitignore` currently ignores `submission/`; use `git add -f` for that README
   or remove the line.
3. Let the VM sleep again: `scripts/cloud.sh keepawake off` (it then powers off
   after 30 quiet minutes and wakes when someone opens the live link). Turn the
   nightly backstop back on too: `scripts/cloud.sh autostop` (stops daily at
   23:00 Singapore time).
4. To sleep it right away: `scripts/cloud.sh down`. The live link still works:
   it wakes the VM on the next visit. The GitHub Pages snapshot stays up.
