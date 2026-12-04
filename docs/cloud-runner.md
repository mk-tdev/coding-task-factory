# Cloud runner on Google Cloud

Campaigns, Harbor verification, Docker integration tests and agent studies are
CPU- and Docker-heavy. This guide moves them to a Google Compute Engine VM. You
keep editing on the laptop, sync to the VM, run jobs there, and watch everything
in **mission control**, a live dashboard reached through an SSH tunnel.

```
 laptop                                   GCP VM (ctf-runner)
 ──────────────────────────               ─────────────────────────────────────
 edit code ── scripts/cloud.sh sync ───▶  ~/innodata (repo + artifacts + .factory)
 scripts/cloud.sh job NAME CMD ───────▶  nohup job → artifacts/NAME.log
 browser ◀── SSH tunnel :8765 ─────────  mission-control service (127.0.0.1 only)
 scripts/cloud.sh pull ◀─────────────── results (release, docs, artifacts)
```

Your personal values (account, project, user) live in `.env.cloud`, which is
git-ignored. Everything below uses those names.

## Costs

| Item | Approximate cost |
| --- | --- |
| `e2-standard-4` (4 vCPU, 16 GB) while **running** | about $0.15 per hour, $3.60 per day |
| 100 GB balanced disk, always | about $10 per month |
| Stopped VM | disk only |

The VM **sleeps by default**: it powers itself off after 30 minutes with no
visitors and no active job ("Wake on visit" below), and only starts when someone
opens the live app link or you run `scripts/cloud.sh up`. With the $300 trial credit that leaves room for well over a
month of normal use.

---

## Part 1 · One-time setup

Done already for this project; repeat these steps on a new machine or account.

### 1. Install and sign in to the Google Cloud CLI

```bash
# macOS: https://cloud.google.com/sdk/docs/install
gcloud auth login            # sign in with the account that has billing/credits
gcloud billing accounts list # note the OPEN billing account ID
```

### 2. Create a dedicated project and enable Compute Engine

A separate project keeps costs isolated; delete it when the hackathon ends.

```bash
export CLOUDSDK_CORE_ACCOUNT=you@example.com       # the billing account owner
PROJECT=coding-task-factory-$(date +%m%d)$(openssl rand -hex 2)
gcloud projects create "$PROJECT" --name="coding-task-factory"
gcloud billing projects link "$PROJECT" --billing-account=XXXXXX-XXXXXX-XXXXXX
gcloud services enable compute.googleapis.com --project "$PROJECT"
```

Passing `CLOUDSDK_CORE_ACCOUNT` per command leaves your default gcloud
configuration untouched.

### 3. Create the VM

```bash
gcloud compute instances create ctf-runner --project "$PROJECT" \
  --zone asia-southeast1-b --machine-type e2-standard-4 \
  --image-family ubuntu-2404-lts-amd64 --image-project ubuntu-os-cloud \
  --boot-disk-size 100GB --boot-disk-type pd-balanced --labels purpose=hackathon
```

### 4. Install the toolchain on the VM

The first `gcloud compute ssh` creates `~/.ssh/google_compute_engine` and
uploads its public key.

```bash
gcloud compute ssh ctf-runner --project "$PROJECT" --zone asia-southeast1-b --command '
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker $USER
  curl -LsSf https://astral.sh/uv/install.sh | sh
  curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
  sudo apt-get install -y nodejs git rsync
  sudo npm install -g @openai/codex@0.144.6'
```

### 5. Fill in `.env.cloud`

```bash
cp .env.cloud.example .env.cloud
chmod 600 .env.cloud
# edit: GCP_ACCOUNT, GCP_PROJECT, GCP_ZONE, VM_NAME, VM_USER (your laptop username)
scripts/cloud.sh status      # → VM ctf-runner: RUNNING  IP: …
```

### 6. Copy the project and build environments on the VM

```bash
scripts/cloud.sh sync
scripts/cloud.sh ssh 'cd ~/innodata && export PATH=$HOME/.local/bin:$PATH &&
  uv sync --locked &&
  uv venv .harbor025-venv --python 3.12 &&
  uv pip install --python .harbor025-venv/bin/python -r tools/harbor025-requirements.txt &&
  uv run task-factory sandbox prepare --pull'
```

`sync` never copies local virtualenvs, `.env.cloud`, or raw agent-study job
folders (they can contain mounted model credentials). It skips files that are
newer on the VM, so results produced there are never overwritten.

### 7. Sign in to Codex on the VM

Only needed for generation and agent studies, not for verification. Your laptop
credentials never leave the laptop:

```bash
scripts/cloud.sh ssh codex login --device-auth
```

Open the printed URL, enter the code, and approve. Mission control shows
"Codex · logged in" once this works.

### 8. Install mission control

```bash
scripts/cloud.sh install-dashboard
```

This installs a systemd service that starts on boot and listens on
`127.0.0.1:8765` on the VM only. It is not reachable from the internet.

### 9. Optional: stop the VM at a fixed time every night

Not used in the current setup: idle sleep (`install-idle`) already powers the VM
off after 30 quiet minutes, and a fixed nightly stop could cut off a reviewer.
Use this only without the wake gate.

```bash
scripts/cloud.sh autostop            # daily stop at 23:00 Asia/Singapore
scripts/cloud.sh autostop 22 Europe/London   # or another hour / time zone
scripts/cloud.sh status              # → Auto-stop: cron "0 23 * * *" (Asia/Singapore); auto-start: never
```

This attaches a Compute Engine *instance schedule* (resource policy
`nightly-stop`) with a stop time only. There is no start time, so the VM starts
only when you run `scripts/cloud.sh up`. The command also grants the Compute
Engine service agent permission to stop the instance, which schedules need.

A job still running at 23:00 is stopped with the VM. Its log and finished files
stay on the disk; start the VM and re-run it. Factory campaigns resume from
their saved `state.json`.

---

## Part 2 · Daily workflow

### Start and open mission control

```bash
scripts/cloud.sh up          # start the VM (IP may change; the script looks it up)
scripts/cloud.sh dash        # tunnel + opens http://localhost:8765
```

Keep the `dash` terminal open; `Ctrl-C` closes the tunnel. The VM keeps working.

### Push your edits and run a job

```bash
scripts/cloud.sh sync
scripts/cloud.sh job tests 'TASK_FACTORY_DOCKER_TESTS=1 TASK_FACTORY_HARBOR025=$PWD/.harbor025-venv/bin/harbor uv run pytest -q'
```

Jobs run detached under `nohup`, so closing the laptop does not stop them. Their
output goes to `artifacts/NAME.log`, which mission control shows live.

Common jobs:

```bash
# Verify the published collection (organizer matrix + package checks)
scripts/cloud.sh job verify 'uv run task-factory verify-package --tasks submission/release/tasks --destination artifacts/verify-$(date +%H%M) --harbor .harbor025-venv/bin/harbor'

# Fresh generation campaign (needs Codex login)
scripts/cloud.sh job campaign 'uv run python scripts/record_campaign.py --manifest configs/campaign-click.json --destination artifacts/click-run-$(date +%H%M) --harbor .harbor025-venv/bin/harbor --recording artifacts/click-run.cast'

# Agent study (needs Codex login)
scripts/cloud.sh job study 'CODEX_FORCE_AUTH_JSON=1 uv run python scripts/agent_study.py submission/release/tasks --agent codex --model gpt-5.6-sol --trials 3 --destination artifacts/agent-study/codex-$(date +%H%M)'
```

### Bring results back and stop

```bash
scripts/cloud.sh pull                         # release, docs, research, artifacts
scripts/cloud.sh pull submission/release      # or just one path
scripts/cloud.sh down                         # sleep now (it also sleeps by itself after 30 quiet minutes)
```

---

## Mission control

The main view is a **3D factory floor** (three.js), in the same night-island
style as Shift & Sip and CrisisCraft. Codex sits on an antenna and beams each
model call to the station that made it: Contract, Reference, Tests, Gates L0–L8,
Diagnose. A courier robot carries each task cube between stations. Accepted tasks
are loaded onto the Harbor ship; the rest go to Needs review or Rejected.

- **Replay** plays every campaign in order from its recorded call sequence,
  then the final release. Click a campaign or a timeline segment to jump to it.
  The controls are play/pause, previous/next step (arrow keys) and 1×/2×/4× speed.
- **Live**: when a campaign is running on the VM, the view follows it as calls
  arrive ("Follow live").
- **Director cam** (`D`, on by default) cuts to whichever station is acting; a
  target reticle tracks it and the **uplink feed** types each recorded call.
  Dragging or scrolling takes the camera for 9 seconds.
- **Cinema** (`C`) letterboxes the view and hides the side rails; `H` hides
  all panels. A short boot sequence plays on load (any key skips it).
- **Classic view** (`/classic`) is the original dense board with every panel below.

| Panel | What it shows | Source on the VM |
| --- | --- | --- |
| Vitals | CPU, memory and load with live sparklines, disk, work in flight, uptime and estimated cost this boot, Codex login | `/proc`, `codex login status` |
| Campaigns | Every campaign, newest first: status, model calls against budget, active task, each task's status and attempts, and the gate's reason when a task stopped | `artifacts/*/state.json` |
| Agent studies | Solved trials and mean reward per task; running studies with scored-trial counts | `artifacts/agent-study/*` |
| Logs | Last 40 lines of the 8 newest job logs; follows the tail while you are at the bottom | `artifacts/*.log` |
| Release | Tasks, Harbor trials, observations, fault variants, agent study | `submission/release/evidence/summary.json` |
| Harbor checks | Recent `verify-package` runs with nop/oracle pass counts, including runs in progress | `artifacts/*/summary.json` |
| Processes | Running factory, Harbor, pytest and agent processes | `ps` |
| Containers | Running containers with CPU and memory | `docker ps`, `docker stats` |

It refreshes every 5 seconds (Pause stops polling) and marks the connection as
lost after 15 seconds without data. It is read-only: it never runs state-changing
commands or reads credential files. Each panel is collected separately, so one
unreadable file shows an error banner instead of blanking the page.

Run it locally against any checkout with
`uv run python scripts/mission_control.py --root .` (vitals need Linux `/proc`).

---

## Sharing the demo

There are two public entry points. Neither exposes SSH or the private tunnel view.

| Link | Always on? | What it is |
| --- | --- | --- |
| `https://<user>.github.io/<repo>/` (GitHub Pages) | Yes | Demo hub, evidence dashboard and a static mission control snapshot |
| `https://factory.<your-domain>` (wake gate on Cloud Run) | Yes, wakes the VM on visit | Live mission control, open to anyone (read-only) |

The VM is **asleep by default**. A visitor to the gate sees a terminal-style
"runner asleep, waking it" screen; the page asks the gate to start the VM, shows
the real boot progress, and hands over to mission control on the same address
after about 90 seconds. The VM powers itself off again after 30 minutes without
visitors. The raw `https://<vm-ip-with-dashes>.sslip.io` link still works while
the VM is up, but share the gate's address instead.

Both public views are **redacted**: home paths, e-mail addresses and token-like
strings are removed, and Codex shows only logged-in yes/no. The private tunnel
view (`scripts/cloud.sh dash`) stays unredacted.

### Static pages (GitHub Pages)

Pages serves the repository root (`.nojekyll`, `index.html` redirects to
`docs/`). Refresh the mission control snapshot before a demo:

```bash
scripts/cloud.sh snapshot            # writes docs/mission-control.html from the VM
git add docs/mission-control.html && git commit -m "Refresh mission control snapshot" && git push
```

### Live view (once)

```bash
scripts/cloud.sh install-demo        # Caddy + HTTPS + redacted read-only service
scripts/cloud.sh demo                # prints both links and the login
```

`install-demo` reserves the VM's current IP as static address `demo-ip` (so the
link survives stop/start; about $0.01/hour while the VM is stopped), opens ports
80/443 to the VM's `demo-web` tag only, installs Caddy, which gets a Let's
Encrypt certificate for the `sslip.io` name, and runs a second, redacted
mission control (`mission-control-public`, `127.0.0.1:8766`) behind it. It is
open by default so judges are never blocked; the public service shares one
cached snapshot every 3 seconds, so heavy traffic cannot load the VM. To require
a login instead, set `DEMO_AUTH=on` in `.env.cloud` and re-run `install-demo`
(it generates `DEMO_USER`/`DEMO_PASSWORD` there).

To take the live view down: `gcloud compute instances remove-tags ctf-runner --tags demo-web`.

### Wake on visit (once)

```bash
scripts/cloud.sh install-idle 30     # VM powers off after 30 quiet minutes
scripts/cloud.sh install-gate        # deploy the Cloud Run gate; prints its URL
scripts/cloud.sh map-domain factory.example.com   # after verifying the domain (below)
```

**How it works**

- `gate/` is a small standard-library Python service on Cloud Run
  (`factory-gate`, scales to zero, free tier). It runs as `ctf-gate`, a service
  account with a custom role (`ctfGateWaker`) that may only get, start and resume
  this one instance. Its image builds under its own account (`ctf-gate-builder`),
  so the VM's default account gains nothing.
- While the runner is ready (`/healthz` answers), the gate proxies every request to
  it. Otherwise browsers get the wake page and API calls get `503`.
- Only the wake page's script starts the VM (`POST /__gate/wake`, at most once per
  20 s), so crawlers fetching the link wake nothing.
- `runner-idle.timer` checks every 2 minutes. The public mission control touches
  `~/.mission-control-last-visit` on each visitor request (not on the gate's health
  probe), and the scene stops polling while its tab is hidden, so a forgotten
  background tab does not keep the VM awake. The check never powers off while a
  factory job, a Docker container or an SSH session (including the `dash` tunnel)
  is active.
- `scripts/cloud.sh keepawake on` pauses idle sleep (for recording or manual
  work); `keepawake off` resumes it; `keepawake` alone shows the current state.
  There is deliberately no fixed nightly stop, so reviewers in any time zone can
  wake it.

**Custom domain.** Cloud Run needs proof that you own the domain, once:

1. `gcloud domains verify example.com` opens Google Search Console. Sign in with the
   same Google account as `GCP_ACCOUNT`, choose the **Domain** property, and copy
   the `google-site-verification=...` TXT value.
2. At your DNS host, add a **TXT** record: name `@`, value the string above. Click
   **Verify** in Search Console (DNS can take a few minutes).
3. `scripts/cloud.sh map-domain factory.example.com` prints the record to add,
   normally a **CNAME** with name `factory` and target `ghs.googlehosted.com.`
4. Google issues the HTTPS certificate automatically, usually within 15–60 minutes
   of the CNAME going live.

**Cost.** The gate costs nothing while idle (scale to zero, free-tier requests).
The VM bills about $0.15/hour only while awake. While asleep you pay for its disk
and for the reserved `demo-ip` address (about $0.01/hour). The gate reaches the
VM through that address's `sslip.io` name; to save it, release `demo-ip` and
redeploy the gate with an upstream that follows the VM's ephemeral IP.

---

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Permission denied (publickey)` right after creating the VM | The key is still propagating; retry after 30 seconds |
| `scripts/cloud.sh: VM is TERMINATED` | `scripts/cloud.sh up` |
| `dash` opens but shows "connection lost" | `scripts/cloud.sh ssh sudo systemctl restart mission-control` |
| Port 8765 already in use on the laptop | Set `DASH_PORT=8766` in `.env.cloud` and re-run `install-dashboard` |
| Docker tests fail with "Docker/image unavailable" | Run `uv run task-factory sandbox prepare --pull` on the VM once |
| `docker: permission denied` in a new shell | Log out and back in (the `docker` group applies to new sessions) |
| Codex calls fail on the VM | `scripts/cloud.sh ssh codex login status`, then log in again |
| Live demo link times out | The VM is stopped (`scripts/cloud.sh up`); Caddy and the service start on boot |
| VM stopped by itself | Expected: idle sleep after 30 quiet minutes. Open the live link or `scripts/cloud.sh up` |
| Need a long run you won't watch | Jobs keep it awake automatically; for manual work use `scripts/cloud.sh keepawake on`, then `off` |

## Clean up after the hackathon

```bash
export CLOUDSDK_CORE_ACCOUNT=you@example.com
gcloud projects delete coding-task-factory-XXXXXXXX   # removes the VM, disk and all charges
```
